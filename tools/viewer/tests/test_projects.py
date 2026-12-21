"""Project storage, its HTTP routes, and the settings/doctor (first-editor plan E1)."""
from functools import partial
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest import mock
from urllib.error import HTTPError
from urllib.request import Request, urlopen
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from catalogue import load_catalogue
from projects import SCHEMA_VERSION, ProjectError, ProjectStore, file_stem
import settings as settings_module
from viewer import Handler, LocalServer
from viewer_fixtures import ID, OTHER, document  # noqa: F401  (the records the viewer suite shares)

# page sessions (the id each page makes as it loads)
PAGE_A, PAGE_B, PAGE_C = ('aaaaaaaa-0000-4000-8000-00000000000a', 'bbbbbbbb-0000-4000-8000-00000000000b',
                          'cccccccc-0000-4000-8000-00000000000c')


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'projects'
        self.store = ProjectStore(self.root)

    def files(self):
        return sorted(p.name for p in self.root.iterdir() if p.is_file())

    def test_durability_on_overrides_and_added_pieces(self):
        source = dict(package='URB_Bar', level='base', actor='TheWorld.PersistentLevel.XComDestructibleActor_20')
        doc = document(overrides=[dict(target=source, durability=120)],
                       added=[dict(id='e1', actor=source['actor'] + '_copy1', components=['Mesh'], location=[0, 0, 0],
                                   rotation=[0, 0, 0], durability='indestructible', **{'from': source})])
        self.store.save(ID, doc, 0)
        saved = self.store.load(ID)
        for key in ('overrides', 'added'):
            self.assertEqual(saved[key], doc[key])
            for value in (0, -1, True, 2**31, '150', 1.5, None):
                with self.subTest(key=key, hp=value), self.assertRaises(ProjectError):
                    self.store.save(ID, dict(doc, **{key: [dict(doc[key][0], durability=value)]}), 1)

    def test_loadout_area_labels_fall_back_when_local_text_is_missing(self):
        import loadout_areas
        fallback = loadout_areas.choices(self.root)
        self.assertEqual([c['id'] for c in fallback], list(range(10)))
        self.assertEqual(fallback[8], dict(id=8, key='railway', label='Railway'))
        path = self.root / 'XEW/XComGame/Localization/INT/XComStrategyGame.int'
        path.parent.mkdir(parents=True)
        path.write_bytes(('[XGChooseSquadUI]\nm_strLabelSimMission[8]="Railway test"\n'
                          'm_strLabelSimMission[10]="Special"\n[Other]\nm_strLabelSimMission[8]="Other"')
                         .encode('utf-16'))
        expected = fallback.copy()
        expected[8] = dict(fallback[8], text='Railway test')
        self.assertEqual(loadout_areas.choices(self.root), expected)

    def test_loadout_area_zero_is_a_choice_and_part_of_the_build_binding(self):
        import map_identity
        for options in ({}, dict(mapIdentity=dict(mode='independent'))):
            doc = document(output=dict(shipAs='Bridge'), loadoutArea=0, **options)
            built = dict(project=dict(id=ID), source=doc['source'], variant='Bridge', loadoutArea=0, **options)
            self.assertIsNone(map_identity.document_problem(doc))
            self.assertIsNone(map_identity.document_problem(dict(doc, schemaVersion=21)))
            self.assertTrue(map_identity.same_binding(doc, built))
            self.assertFalse(map_identity.same_binding(dict(doc, loadoutArea=1), built))
            self.assertTrue(map_identity.document_problem(dict(doc, schemaVersion=20)))
            for bad in (False, True, 0.0, -1, 10, None, '0'):
                with self.subTest(bad=bad, options=options):
                    self.assertTrue(map_identity.document_problem(dict(doc, loadoutArea=bad)))
                    self.assertFalse(map_identity.same_binding(doc, dict(built, loadoutArea=bad)))
            del doc['loadoutArea']
            self.assertFalse(map_identity.same_binding(doc, built))
            del built['loadoutArea']
            self.assertTrue(map_identity.same_binding(doc, built))

    def test_loadout_area_on_an_ordinary_variant_can_be_saved_and_removed(self):
        doc = document(loadoutArea=0)
        self.store.save(ID, doc, 0)
        self.assertEqual(self.store.load(ID)['loadoutArea'], 0)
        for value in (True, False, None, 10, -1, 0.0):
            with self.assertRaisesRegex(ProjectError, 'Area of Operations'):
                self.store.save(ID, dict(doc, loadoutArea=value), 1)
        doc.pop('loadoutArea')
        self.store.save(ID, doc, 1)
        self.assertNotIn('loadoutArea', self.store.load(ID))

    def test_project_identity_is_optional_reversible_and_independent_of_mission_eligibility(self):
        first = self.store.save(ID, document(), 0)
        path = self.store.path(ID)
        saved = dict(self.store.load(ID), schemaVersion=20)
        blob = json.dumps(saved).encode()
        path.write_bytes(blob)
        self.assertNotIn('mapIdentity', self.store.load(ID))
        self.assertEqual(path.read_bytes(), blob)
        with self.assertRaisesRegex(ProjectError, 'older than the editor'):
            self.store.save(ID, saved, first['revision'])
        policy = dict(mode='independent', title='Dock 7', includeMiniMods=True)
        current = dict(saved, schemaVersion=SCHEMA_VERSION, mapIdentity=policy, missions=[dict(kind='Special/Bomb')])
        # An incompatible mission stops Build. Saving must remain possible while it is under review.
        self.store.save(ID, current, 1)
        self.assertEqual(self.store.load(ID)['mapIdentity'], policy)
        for value in (None, False, {'mode': 'variant'}, dict(policy, family='MyFamily'),
                      dict(policy, title='Dock |0'), dict(policy, borrowPicture=1)):
            with self.subTest(value=value), self.assertRaises(ProjectError):
                self.store.save(ID, dict(current, mapIdentity=value), 2)
        self.assertEqual(self.store.load(ID)['revision'], 2)
        self.store.save_recovery(ID, dict(owner=PAGE_A, baseRevision=2, mapIdentity=None))
        self.assertIsNone(self.store.recovery(ID)['mapIdentity'])
        current.pop('mapIdentity')
        self.store.save(ID, current, 2)
        self.assertNotIn('mapIdentity', self.store.load(ID))

    def test_project_identity_blank_source_requires_its_matching_recipe_even_on_a_later_save(self):
        import new_map
        recipe = dict(version=1, game='lwr', grid=[54, 45, 12], ground='flat', mission='Abduction',
                      inputs={key: 'b' * 64 for key in new_map.INPUTS})
        name = new_map.source_name(recipe)
        doc = document(blankBase=recipe, mapIdentity=dict(mode='independent'),
                       source=dict(map=name, package=name + '.upk', sha256='a' * 64), overrides=[])
        with self.assertRaisesRegex(ProjectError, 'original recipe'):
            self.store.save(ID, dict(doc, blankBase=dict(recipe, grid=[45, 54, 12])), 0)
        self.store.save(ID, doc, 0)
        doc.pop('mapIdentity')
        with self.assertRaisesRegex(ProjectError, 'independent'):
            self.store.save(ID, doc, 1)
        doc.pop('blankBase')
        with self.assertRaisesRegex(ProjectError, 'starting map'):
            self.store.save(ID, doc, 1)
        self.assertEqual(self.store.load(ID)['blankBase'], recipe)

    def test_new_map_saved_missions_and_identity_preview_use_the_same_abduction_template(self):
        from types import SimpleNamespace
        import map_sources
        import new_map
        import viewer
        from viewer_fixtures import game_folder
        game, library = self.root.parent / 'game', self.root.parent / 'imports'
        game_folder(game, b'Maps=(MapFamily="CB2_MP_Blank",Name="CB2_MP_Blank",DisplayName="Blank",'
                          b'MissionType=eMission_MPDeathmatch,bInRotation=False,TimeOfDay=eMissionTime_Day)')
        recipe = dict(version=2, game='lwr', grid=[54, 54, 12], ground='flat', mission='Abduction',
                      inputs={key: 'b' * 64 for key in new_map.INPUTS})
        name = new_map.source_name(recipe)
        folder = map_sources.generated_folder(library) / name
        folder.mkdir(parents=True)
        package = folder / (name + '.upk')
        package.write_bytes(b'starter')
        digest = viewer.PackageDigests().digest(package)[0]
        (folder / map_sources.MAP_FILE).write_bytes(json.dumps(new_map._metadata(game, recipe, digest)).encode())
        imports = SimpleNamespace(game=lambda: game, imported=library, projects=self.store,
                                  live=SimpleNamespace(exports=SimpleNamespace()))
        doc = document(source=new_map._source(name, digest), overrides=[], blankBase=recipe, missions=[dict(record=0)],
                       output=dict(shipAs='Bridge', patch='patch_bridge'), mapIdentity=dict(mode='independent'))
        self.store.save(ID, doc, 0)
        for revision, ids in enumerate(([0, 'TerrorSite'], ['TerrorSite'], [0]), 1):
            draft = dict(self.store.load(ID), missions=[dict(kind=k) if k else dict(record=0) for k in ids])
            plan = viewer.identity_preview(imports, dict(document=draft))
            self.assertTrue(plan['ok'], plan['errors'])
            self.assertEqual([r['id'] for r in plan['rows']], ids)
            self.assertTrue(all(r['streams'] == ['CIN_DropshipIntros'] for r in plan['rows']))
            self.store.save(ID, draft, revision)
            saved = self.store.load(ID)
            self.assertEqual(saved['missions'], draft['missions'])
            self.assertEqual(saved['blankBase'], recipe)
        special = [dict(kind='Special/Bomb'), dict(kind='Crash', ship='eShip_UFOLargeScout'),
                   dict(kind='LandedUFO', ship='eShip_UFOSupply')]
        draft = dict(saved, missions=special)
        plan = viewer.identity_preview(imports, dict(document=draft))
        self.assertTrue(plan['ok'], plan['errors'])
        self.assertEqual([row['display'] for row in plan['rows']], [
            'Bridge_Bomb (Council bomb) |0', 'Bridge (Site, Crashed Destroyer Ship UFO) |0',
            'Bridge (Site, Landed Supply Ship UFO) |0'])
        self.store.save(ID, draft, saved['revision'])
        self.assertEqual(self.store.load(ID)['missions'], special)
        rated = dict(self.store.load(ID), loadoutArea=9)
        rated_plan = viewer.identity_preview(imports, dict(document=rated))
        self.assertTrue(rated_plan['ok'], rated_plan['errors'])
        self.assertEqual([row['suffix'] for row in rated_plan['rows']], [' |9'] * 3)
        self.assertEqual([row['sourceDisplay'] for row in rated_plan['rows']],
                         [row['sourceDisplay'] for row in plan['rows']])

    def test_identity_preview_checks_saved_revision_output_and_base_without_writing(self):
        from types import SimpleNamespace
        import viewer
        from viewer_fixtures import record
        package = self.root.parent / 'bar.upk'
        package.write_bytes(b'original')
        doc = document(output=dict(shipAs='Bridge', patch='patch_bridge'))
        doc['source']['sha256'] = viewer.PackageDigests().digest(package)[0]
        self.store.save(ID, doc, 0)
        draft = dict(self.store.load(ID), mapIdentity=dict(mode='independent', title='Canal'))
        imports = SimpleNamespace(game=lambda: package.parent, imported=None, projects=self.store,
                                  live=SimpleNamespace(exports=None))
        before = self.store.path(ID).read_bytes()
        with (mock.patch.object(viewer.map_sources, 'package_of', return_value=package),
              mock.patch.object(viewer.map_sources, 'records_of', return_value=[record('bar')]),
              mock.patch('installs.maps_text', return_value=record('bar').decode('latin-1'))):
            def check(doc, provisional=False):
                return viewer.identity_preview(imports, dict(document=doc, provisional=provisional))
            result = check(draft)
            self.assertTrue(result['ok'], result)
            self.assertEqual(result['rows'][0]['display'], 'Bridge (Canal, Abduction) |0')
            self.assertTrue(check(dict(source=dict(map='URB_Bar')), True)['provisional'])
            self.assertFalse(check(dict(draft, missions=[dict(record=100)]))['ok'])
            for change in (dict(revision=2), dict(output=dict(shipAs='Other')),
                           dict(source=dict(draft['source'], sha256='b' * 64))):
                with self.assertRaisesRegex(ProjectError, 'saved project has changed'):
                    check(dict(draft, **change))
            with self.assertRaisesRegex(ProjectError, 'source map'):
                check(dict(source=dict(map='../other')), True)
            package.write_bytes(b'changed')
            with self.assertRaisesRegex(ProjectError, 'base package changed'):
                check(draft)
        self.assertEqual(self.store.path(ID).read_bytes(), before)

    def test_save_numbers_revisions_keeps_the_previous_and_lists(self):
        first = self.store.save(ID, document(), 0)
        self.assertEqual((first['revision'], first['file']), (1, 'Bar remix.json'))
        self.assertEqual(self.store.load(ID)['revision'], 1)
        # One file per project, named after it; nothing else beside it but the hidden state folder.
        self.assertEqual([p.name for p in self.root.iterdir()], ['Bar remix.json'])
        # The page carries a project's created time in what it saves (only a new project goes without one).
        second = self.store.save(ID, dict(document(name='Bar remix 2'), created=first['created']), 1)
        self.assertEqual(second['revision'], 2)
        self.assertEqual(second['created'], first['created'])
        # A new name renames the file; the revision before is kept in .workshop\<id>.
        self.assertEqual(self.files(), ['Bar remix 2.json'])
        previous = json.loads((self.root / '.workshop' / ID / 'project.prev.json').read_text(encoding='utf8'))
        self.assertEqual((previous['revision'], previous['name']), (1, 'Bar remix'))
        self.assertFalse(list(self.root.rglob('*.tmp')))
        self.assertEqual([(p['id'], p['name'], p['revision'], p['map'], p['file']) for p in self.store.list()],
                         [(ID, 'Bar remix 2', 2, 'URB_Bar', 'Bar remix 2.json')])
        self.assertEqual(self.store.path(ID), self.root / 'Bar remix 2.json')
        # Saved as written: LF line endings, UTF-8, readable JSON.
        self.assertNotIn(b'\r\n', (self.root / 'Bar remix 2.json').read_bytes())
        # Groups are optional, and kept as saved.
        group = dict(id='g1', locked=True, breakTogether=True, members=[dict(added='TheWorld.PersistentLevel.A_copy1'),
                                                                          dict(package='URB_Bar', level='base', actor='TheWorld.PersistentLevel.B')])
        self.store.save(ID, document(name='Bar remix 2', groups=[group]), 2)
        self.assertEqual(self.store.load(ID)['groups'], [group])

    def test_file_names_follow_the_name_safely_and_never_clash(self):
        self.assertEqual(file_stem('Bar: remix?/2*'), 'Bar_ remix__2_')
        self.assertEqual(file_stem('  .dots and spaces. '), 'dots and spaces')
        self.assertEqual(file_stem('con'), '_con')
        self.assertEqual(file_stem('NUL.backup'), '_NUL.backup')
        self.assertEqual(file_stem('...'), 'project')
        self.store.save(ID, document(name='Bar: remix'), 0)
        # Another project whose name gives the same file name gets " (2)", and keeps it while the first holds the name.
        saved = self.store.save(OTHER, document(OTHER, name='Bar_ remix'), 0)
        self.assertEqual(saved['file'], 'Bar_ remix (2).json')
        self.assertEqual(self.store.save(OTHER, document(OTHER, name='Bar_ remix'), 1)['file'], 'Bar_ remix (2).json')
        self.assertEqual(self.files(), ['Bar_ remix (2).json', 'Bar_ remix.json'])
        self.assertEqual(self.store.load(ID)['name'], 'Bar: remix')
        self.assertEqual(self.store.load(OTHER)['name'], 'Bar_ remix')
        # Only the case changes: the same file, showing the new case.
        self.assertEqual(self.store.save(ID, document(name='BAR: Remix'), 1)['file'], 'BAR_ Remix.json')
        self.assertEqual(self.files(), ['BAR_ Remix.json', 'Bar_ remix (2).json'])

    def test_a_file_renamed_moved_in_or_copied_beside(self):
        self.store.save(ID, document(), 0)
        self.store.save_recovery(ID, dict(baseRevision=1, overrides=[], added=[]))
        # Renamed outside the editor: still found by its id, with its recovery; the next save names it again.
        (self.root / 'Bar remix.json').rename(self.root / 'shared by me.json')
        self.assertEqual(self.store.load(ID)['revision'], 1)
        self.assertTrue(self.store.list()[0]['recovery'])
        self.assertEqual(self.store.save(ID, document(), 1)['file'], 'Bar remix.json')
        self.assertEqual(self.files(), ['Bar remix.json'])
        # A file someone shared, dropped in under any name, is listed and opens.
        (self.root / 'from a friend.json').write_text(json.dumps(document(OTHER, name='Their remix', revision=4)), encoding='utf8')
        self.assertEqual(self.store.load(OTHER)['name'], 'Their remix')
        # A copy beside a project (one id in two files): the newest revision is the project, the copy is listed greyed.
        (self.root / 'Bar remix - Copy.json').write_bytes((self.root / 'Bar remix.json').read_bytes())
        self.store.save(ID, document(), 2)
        listed = {p['file']: p for p in self.store.list()}
        self.assertEqual(listed['Bar remix.json']['revision'], 3)
        self.assertIn('A copy of the project in “Bar remix.json”', listed['Bar remix - Copy.json']['error'])
        # Files that are not projects are listed as unreadable; other files and folders are left alone.
        (self.root / 'notes.json').write_text('{"hello": 1}', encoding='utf8')
        (self.root / 'readme.txt').write_text('hi', encoding='utf8')
        self.assertIn('not an XCOM Map Workshop project', {p['file']: p for p in self.store.list()}['notes.json']['error'])
        self.assertEqual(len(self.store.list()), 4)

    def test_a_malformed_shared_project_is_listed_with_its_reason_and_the_rest_open(self):
        """Review finding 9: a file of the project schema whose shape the editor can't read (its base map a string,
        its edits not lists, its revision not a number) is a row of its own with the reason; the others list, open
        and capture as before, schema 1 among them."""
        self.store.save(ID, document(), 0)
        old = dict(document(OTHER, name='Old one', revision=3), schemaVersion=1)
        (self.root / 'old.json').write_text(json.dumps(old), encoding='utf8', newline='\n')
        bad = {'source string.json': dict(source='URB_Bar'), 'edits object.json': dict(overrides={'a': 1}),
               'added numbers.json': dict(added=[1, 2]), 'revision text.json': dict(revision='3'),
               'no hash.json': dict(source=dict(map='URB_Bar')), 'name list.json': dict(name=['x'])}
        ids = {}
        for k, (file, change) in enumerate(bad.items()):
            ids[file] = f'00000000-0000-4000-8000-0000000000{k:02d}'
            (self.root / file).write_text(json.dumps(document(ids[file], **change)), encoding='utf8', newline='\n')
        listed = {p['file']: p for p in self.store.list()}
        self.assertEqual((listed['Bar remix.json']['revision'], listed['old.json']['revision']), (1, 3))
        for file in bad:
            self.assertIn('can\'t be read', listed[file]['error'], file)
            with self.assertRaises(ProjectError) as error: self.store.load(ids[file])
            self.assertEqual(error.exception.status, 422)
            with self.assertRaises(ProjectError): self.store.capture(ids[file])
        self.assertIn('base map', listed['source string.json']['error'])
        self.assertIn('"overrides"', listed['edits object.json']['error'])
        self.assertEqual(self.store.load(OTHER)['schemaVersion'], 1)
        self.assertEqual(self.store.capture(ID)[0]['revision'], 1)
        # a copy that can be read is the project before a newer one that can't
        (self.root / 'Bar remix - broken.json').write_text(json.dumps(document(revision=9, overrides='x')), encoding='utf8', newline='\n')
        self.assertEqual(self.store.load(ID)['revision'], 1)
        self.assertIn('copy', {p['file']: p for p in self.store.list()}['Bar remix - broken.json']['error'])

    def test_malformed_output_cannot_displace_a_readable_copy_or_free_a_claim(self):
        from outputnames import Claims

        self.store.save(ID, document(), 0)
        bad = self.root / 'newer copy.json'
        bad.write_text(json.dumps(document(revision=9, output=dict(shipAs='Reserved', patch='bad patch'))),
                       encoding='utf8', newline='\n')
        before = bad.read_bytes()
        listed = {p['file']: p for p in self.store.list()}
        self.assertEqual(listed['Bar remix.json']['revision'], 1)
        self.assertIn('copy', listed[bad.name]['error'])
        self.assertEqual(self.store.load(ID)['revision'], 1)
        self.assertEqual(self.store.capture(ID)[0]['revision'], 1)
        self.assertTrue(Claims(self.store).taken(['Reserved']))
        self.assertEqual(bad.read_bytes(), before)

    def test_output_names_on_read_do_not_need_new_project_allocation(self):
        from projects import READ_VERSIONS, valid_output

        for version in READ_VERSIONS:
            with self.subTest(version=version):
                self.store.check(document(schemaVersion=version))
        legacy = dict(shipAs='URB_Bar_UnusuallyLongProjectName_0f8b', patch='OlderPatch')
        for output in (legacy, dict(shipAs='Bridge'), dict(legacy, extra=True)):
            self.store.check(document(schemaVersion=1, output=output))
        self.assertTrue(valid_output(legacy))
        self.assertFalse(valid_output(dict(shipAs='Bridge')))
        self.assertFalse(valid_output(dict(legacy, extra=True)))

    def test_each_project_file_is_read_once_until_it_changes(self):
        """Review finding 20: a listing reads each project file once; the next reads only what changed; the polled
        lookups (the build status, the queue view, the map names) read nothing new; the project manager's listing
        reads each project once, its summary from the document it gives; a file renamed or changed outside the
        editor is seen at the next listing."""
        ids = [ID, OTHER, '2b3c4d5e-6f7a-4b8c-9d0e-1f2a3b4c5d6e']
        for k, project_id in enumerate(ids):
            self.store.save(project_id, document(project_id, name=f'Project {k}', output=dict(shipAs=f'Ship{k}', patch=f'patch_ship{k}')), 0)
        store = ProjectStore(self.root)
        store.list()
        self.assertEqual(store.reads, 3)
        store.list()
        self.assertEqual(store.reads, 3)
        for project_id in ids:
            self.assertEqual(store.cached(project_id)['output']['shipAs'], f'Ship{ids.index(project_id)}')
            store.path(project_id)
        self.assertEqual(len(store.claimed()), 3)
        self.assertEqual(store.reads, 3)
        rows = store.listing()
        self.assertEqual(store.reads, 6)
        self.assertEqual({s['id']: (s['revision'], d['revision']) for s, d in rows}, {i: (1, 1) for i in ids})
        store.load(ID)
        self.assertEqual(store.reads, 7)
        # renamed outside the editor: found under its new name at the next listing
        (self.root / 'Project 1.json').rename(self.root / 'renamed by hand.json')
        self.assertIn('renamed by hand.json', [p['file'] for p in store.list()])
        self.assertEqual(store.path(OTHER).name, 'renamed by hand.json')
        # changed outside the editor: that one read again, and its summary is the new one
        path = self.root / 'Project 0.json'
        changed = dict(json.loads(path.read_text(encoding='utf8')), revision=5, name='Project 0 by hand')
        path.write_text(json.dumps(changed), encoding='utf8', newline='\n')
        before = store.reads
        listed = {p['id']: p for p in store.list()}
        self.assertEqual((listed[ID]['revision'], listed[ID]['name'], store.reads - before), (5, 'Project 0 by hand', 1))
        self.assertEqual(store.cached(ID)['revision'], 5)

    def test_listing_reads_each_document_once_and_checks_drafts_once_per_row(self):
        ids = [ID, OTHER, '2b3c4d5e-6f7a-4b8c-9d0e-1f2a3b4c5d6e']
        self.root.mkdir()
        for k, pid in enumerate(ids):
            doc = document(pid, name=f'Ship {k}', revision=1, savedAt=f'2026-01-0{k + 1}',
                           output=dict(shipAs=f'Ship{k}', patch=f'patch_ship{k}'))
            (self.root / f'Ship {k}.json').write_text(json.dumps(doc), encoding='utf8', newline='\n')
        managers, summaries = ProjectStore(self.root), ProjectStore(self.root)

        def compare(step, expected, reads, with_draft=False):
            with self.subTest(step=step):
                before = managers.reads, summaries.reads
                with mock.patch.object(managers, '_drafts', wraps=managers._drafts) as drafts:
                    rows = managers.listing()
                with mock.patch.object(summaries, '_drafts', wraps=summaries._drafts) as checks:
                    listed = summaries.list()
                self.assertEqual(listed, [s for s, _ in rows])
                self.assertEqual([s['id'] for s in listed], expected)
                for summary, doc in rows:
                    for field in ('id', 'name', 'revision', 'savedAt'):
                        self.assertEqual(summary[field], doc[field])
                    self.assertEqual(summary['recovery'], with_draft and doc['id'] == ID)
                self.assertEqual((managers.reads - before[0], summaries.reads - before[1]), (len(expected), reads))
                for queries in (drafts, checks):
                    self.assertCountEqual(queries.call_args_list, [mock.call(pid) for pid in expected])

        order = ids[::-1]
        compare('cold', order, 3)
        compare('warm', order, 0)
        self.store.save_recovery(ID, dict(owner=PAGE_A, baseRevision=1))
        compare('draft added', order, 0, with_draft=True)
        self.store.drop_recovery(ID, PAGE_A)
        compare('draft removed', order, 0)
        path = self.root / 'Ship 0.json'
        changed = document(name='Updated', revision=2, savedAt='2026-01-04', output=dict(shipAs='New', patch='patch_new'))
        path.write_text(json.dumps(changed), encoding='utf8', newline='\n')
        order = [ID, ids[2], OTHER]
        compare('one changed', order, 1)
        self.assertEqual(managers.cached(ID)['output']['shipAs'], 'New')
        renamed = path.rename(self.root / 'Renamed.json')
        compare('one renamed', order, 1)
        self.assertEqual(managers.path(ID), renamed)
        renamed.unlink()
        compare('one removed', order[1:], 0)
        self.assertNotIn(ID, managers.paths)

    def test_listing_detects_a_file_replaced_during_the_read(self):
        self.store.save(ID, document(), 0)
        path = self.store.path(ID)
        replacement = document(OTHER, name='Different', revision=9, output=dict(shipAs='Other', patch='patch_other'))
        read = self.store._read
        def replace_after_read(file):
            doc = read(file)
            if doc['id'] == ID:
                path.write_text(json.dumps(replacement), encoding='utf8', newline='\n')
            return doc

        for warm in (False, True):
            with self.subTest(warm=warm):
                path.write_text(json.dumps(document(revision=1)), encoding='utf8', newline='\n')
                store = ProjectStore(self.root)
                if warm:
                    store.list()
                with mock.patch.object(store, '_read', replace_after_read):
                    [(summary, doc)] = store.listing()
                if doc is None:
                    self.assertIn('error', summary)
                else:
                    self.assertEqual((summary['id'], summary['name'], doc), (OTHER, 'Different', replacement))
                [(summary, doc)] = store.listing()
                self.assertEqual((summary['id'], doc['output']['shipAs']), (OTHER, 'Other'))
                self.assertNotIn(ID, store.paths)

    def test_listing_releases_the_documents_even_when_a_neighbour_is_damaged(self):
        import gc
        import weakref

        self.store.save(ID, document(), 0)
        broken = self.root / 'Damaged.json'
        broken.write_text(json.dumps(document(OTHER, output='broken')), encoding='utf8')
        (self.root / 'Truncated.json').write_text('{', encoding='utf8')
        seen = []
        class Document(dict):
            pass
        class TrackingStore(ProjectStore):
            def _read(self, path):
                doc = Document(super()._read(path))
                seen.append(weakref.ref(doc))
                return doc

        store = TrackingStore(self.root)
        self.assertEqual(len(store.listing()), 3)
        self.assertEqual(len(seen), 2)
        gc.collect()
        self.assertTrue(all(ref() is None for ref in seen))

    def test_a_save_that_cant_be_written_says_why(self):
        """Review finding 46: a full disk, a locked file or a read-only folder is a ProjectError with the reason, and
        the revision before stays the project."""
        import errno
        self.store.save(ID, document(), 0)
        full = OSError(errno.ENOSPC, 'No space left on device')
        with mock.patch('projects.os.fsync', side_effect=full):
            with self.assertRaises(ProjectError) as error: self.store.save(ID, document(name='Bar remix'), 1)
        self.assertEqual(error.exception.status, 500)
        self.assertIn('the disk is full', error.exception.message)
        self.assertFalse(list(self.root.glob('*.tmp')))
        locked = PermissionError(errno.EACCES, 'Access is denied')
        with mock.patch('projects.shutil.copyfile', side_effect=locked):
            with self.assertRaises(ProjectError) as error: self.store.save(ID, document(), 1)
        self.assertIn('access was refused', error.exception.message)
        self.assertEqual(self.store.load(ID)['revision'], 1)
        with mock.patch('projects.os.replace', side_effect=locked):
            with self.assertRaises(ProjectError) as error: self.store.save_recovery(ID, dict(owner=PAGE_A, baseRevision=1))
        self.assertIn('could not be written', error.exception.message)
        self.assertEqual(self.store.save(ID, document(), 1)['revision'], 2)

    def test_a_save_based_on_an_older_revision_is_a_conflict(self):
        self.store.save(ID, document(), 0)
        self.store.save(ID, document(), 1)
        with self.assertRaises(ProjectError) as error: self.store.save(ID, document(name='stale'), 1)
        self.assertEqual((error.exception.status, error.exception.extra), (409, dict(revision=2)))
        with self.assertRaises(ProjectError) as error: self.store.save(OTHER, document(OTHER), 3)
        self.assertEqual(error.exception.status, 409)
        self.assertEqual(self.store.load(ID)['name'], 'Bar remix')

    def test_schema_1_is_read_and_a_stale_page_cant_save_it(self):
        # schema 2 adds pieces' flags (piece flags plan): a schema 1 project opens; a page that still saves schema 1
        # (older than the server: it would drop the flags) is refused, so it can't write over a newer document
        self.store.save(ID, document(), 0)
        old = dict(self.store.load(ID), schemaVersion=1)
        path = next(self.root.glob('*.json'))
        path.write_text(json.dumps(old), encoding='utf8', newline='\n')
        self.assertEqual(self.store.load(ID)['schemaVersion'], 1)
        with self.assertRaises(ProjectError) as error: self.store.save(ID, dict(old), old['revision'])
        self.assertEqual(error.exception.status, 409)
        self.assertIn('older than the editor', error.exception.message)
        self.assertTrue(error.exception.extra.get('stale'))
        self.store.save(ID, dict(old, schemaVersion=SCHEMA_VERSION), old['revision'])
        self.assertEqual(self.store.load(ID)['schemaVersion'], SCHEMA_VERSION)
        # schema 3 adds effects' and sounds' records (the effects and sounds plan): a schema 2 project opens, and a
        # page that saves schema 2 is as stale
        with self.assertRaises(ProjectError) as error:
            self.store.save(ID, dict(old, schemaVersion=2), self.store.load(ID)['revision'])
        self.assertTrue(error.exception.extra.get('stale'))
        # schema 4 adds the spawns plan's records (spawnRules, SP8): a schema 3 project opens, and a page that saves
        # schema 3 is as stale
        with self.assertRaises(ProjectError) as error:
            self.store.save(ID, dict(old, schemaVersion=3), self.store.load(ID)['revision'])
        self.assertTrue(error.exception.extra.get('stale'))
        # schema 5 adds the background sound and a clear that keeps the triggers: a page that saves schema 4 is as stale
        with self.assertRaises(ProjectError) as error:
            self.store.save(ID, dict(old, schemaVersion=4), self.store.load(ID)['revision'])
        self.assertTrue(error.exception.extra.get('stale'))
        # schema 6 adds what Long War Rebalance is told of the map: a page that saves schema 5 is as stale
        with self.assertRaises(ProjectError) as error:
            self.store.save(ID, dict(old, schemaVersion=5), self.store.load(ID)['revision'])
        self.assertTrue(error.exception.extra.get('stale'))
        # schema 7 adds the diagonal cover the project marks: a page that saves schema 6 is as stale
        with self.assertRaises(ProjectError) as error:
            self.store.save(ID, dict(old, schemaVersion=6), self.store.load(ID)['revision'])
        self.assertTrue(error.exception.extra.get('stale'))
        # schema 9 makes the clear a set of parts: a page that saves schema 8 is as stale
        with self.assertRaises(ProjectError) as error:
            self.store.save(ID, dict(old, schemaVersion=8), self.store.load(ID)['revision'])
        self.assertTrue(error.exception.extra.get('stale'))
        # schema 10 adds the map's fog and colour: a page that saves schema 9 is as stale
        with self.assertRaises(ProjectError) as error:
            self.store.save(ID, dict(old, schemaVersion=9), self.store.load(ID)['revision'])
        self.assertTrue(error.exception.extra.get('stale'))
        # schema 13 adds Long War's patch levels to the clear's parts: a page that saves schema 12 is as stale
        with self.assertRaises(ProjectError) as error:
            self.store.save(ID, dict(old, schemaVersion=12), self.store.load(ID)['revision'])
        self.assertTrue(error.exception.extra.get('stale'))
        # schema 14 adds a piece's size (`sizeBy`): a page that saves schema 13 is as stale
        with self.assertRaises(ProjectError) as error:
            self.store.save(ID, dict(old, schemaVersion=13), self.store.load(ID)['revision'])
        self.assertTrue(error.exception.extra.get('stale'))
        # schema 15 adds the invisible ladder: a page that saves schema 14 is as stale
        with self.assertRaises(ProjectError) as error:
            self.store.save(ID, dict(old, schemaVersion=14), self.store.load(ID)['revision'])
        self.assertTrue(error.exception.extra.get('stale'))
        # the diagonal cover is carried as the document has it (the compiler checks each mark); another frame is refused
        marks = dict(marks=[dict(at=[48.0, 48.0, 32.0], toward=[[1, 1]])], removed=[[144.0, 48.0, 32.0]])
        self.store.save(ID, dict(old, schemaVersion=SCHEMA_VERSION, diagonalCover=marks), self.store.load(ID)['revision'])
        self.assertEqual(self.store.load(ID)['diagonalCover'], marks)
        for bad in ([], dict(marks=[1]), dict(marks=[], extra=1), dict(removed='x')):
            with self.assertRaises(ProjectError) as error:
                self.store.save(ID, dict(old, schemaVersion=SCHEMA_VERSION, diagonalCover=bad), self.store.load(ID)['revision'])
            self.assertEqual(error.exception.status, 422, bad)
        # the time of day (schema 10) is carried as the document has it (the compiler holds it to its shape); not a
        # record is refused
        sun = dict(time=13, heading=313.0, timeOfDay='auto', light=dict(rotation=[-10194, 24213, 0], color=[255, 245, 215], brightness=1.1))
        self.store.save(ID, dict(old, schemaVersion=SCHEMA_VERSION, sun=sun), self.store.load(ID)['revision'])
        self.assertEqual(self.store.load(ID)['sun'], sun)
        with self.assertRaises(ProjectError) as error:
            self.store.save(ID, dict(old, schemaVersion=SCHEMA_VERSION, sun=[13]), self.store.load(ID)['revision'])
        self.assertEqual(error.exception.status, 422)
        self.store.save(ID, dict(old, schemaVersion=SCHEMA_VERSION, spawnRules=dict(dropIns='placed')), self.store.load(ID)['revision'])
        self.assertEqual(self.store.load(ID)['spawnRules'], dict(dropIns='placed'))
        # the map info is carried as the document has it (the compiler checks its keys and values); another shape is refused
        info = dict(alienDensity='Moderate', holdTheLine='No')
        self.store.save(ID, dict(old, schemaVersion=SCHEMA_VERSION, lwrMapInfo=info), self.store.load(ID)['revision'])
        self.assertEqual(self.store.load(ID)['lwrMapInfo'], info)
        for bad in ('Moderate', ['Moderate'], dict(alienDensity=3)):
            with self.assertRaises(ProjectError) as error:
                self.store.save(ID, dict(old, schemaVersion=SCHEMA_VERSION, lwrMapInfo=bad), self.store.load(ID)['revision'])
            self.assertEqual(error.exception.status, 422, bad)
        # a flags-only override and an added piece's flags are carried as the document has them
        flags = dict(overrides=[dict(target=dict(package='URB_Bar', level='base', actor='TheWorld.PersistentLevel.XComLevelActor_1'),
                                     flags=dict(walking=False, cover=False))])
        self.store.save(ID, document(**flags), self.store.load(ID)['revision'])
        self.assertEqual(self.store.load(ID)['overrides'], flags['overrides'])
        # (schema 11) a piece listed with its building's floor, an override's and an added piece's, carried the same
        listed = dict(overrides=[dict(flags['overrides'][0], hidesWithFloor=True)],
                      added=[dict(id='e1', actor='TheWorld.PersistentLevel.XComLevelActor_1_copy1', hidesWithFloor=True,
                                  location=[0, 0, 0], rotation=[0, 0, 0])])
        self.store.save(ID, document(**listed), self.store.load(ID)['revision'])
        self.assertEqual((self.store.load(ID)['overrides'], self.store.load(ID)['added']), (listed['overrides'], listed['added']))
        # (schema 12) a prop built already broken, an override's with no pose and an added piece's, carried the same
        broken = dict(overrides=[dict(target=flags['overrides'][0]['target'], state='destroyed')],
                      added=[dict(id='e2', actor='TheWorld.PersistentLevel.XComDestructibleActor_4_copy1', state='damaged',
                                  location=[0, 0, 0], rotation=[0, 0, 0])])
        self.store.save(ID, document(**broken), self.store.load(ID)['revision'])
        self.assertEqual((self.store.load(ID)['overrides'], self.store.load(ID)['added']), (broken['overrides'], broken['added']))

    def test_exalt_cleanup_round_trip_and_validation(self):
        cases = json.loads(Path(__file__).with_name('exalt_cleanup_cases.json').read_bytes())
        rev = 0
        for value, _ in (case for case_set in cases['sets'] for case in case_set['cases']):
            self.store.save(ID, document(exaltCleanup=value), rev)
            saved = self.store.load(ID)
            self.assertEqual(saved.get('exaltCleanup'), value)
            rev = saved['revision']
        for value in cases['bad']:
            with self.assertRaises(ProjectError) as error:
                self.store.save(ID, document(exaltCleanup=value), rev)
            self.assertEqual(error.exception.status, 422)

    def test_other_schema_versions_and_bad_documents_are_refused(self):
        with self.assertRaises(ProjectError) as error: self.store.save(ID, document(schemaVersion=SCHEMA_VERSION + 1), 0)
        self.assertEqual(error.exception.status, 409)
        self.assertIn(f'schema {SCHEMA_VERSION + 1}', error.exception.message)
        self.root.mkdir(parents=True)
        (self.root / 'Bar remix.json').write_text(json.dumps(document(schemaVersion=0)), encoding='utf8', newline='\n')
        with self.assertRaises(ProjectError) as error: self.store.load(ID)
        self.assertIn('schema 0', error.exception.message)
        self.assertIn('schema 0', self.store.list()[0]['error'])
        with self.assertRaises(ProjectError) as error: self.store.save(ID, document(), 0)
        self.assertEqual(error.exception.status, 409)          # never written over
        (self.root / 'Bar remix.json').unlink()
        with self.assertRaises(ProjectError) as error: self.store.save(OTHER, document(), 0)
        self.assertIn('another project', error.exception.message)
        for bad in (document(name=''), document(mode='blank'), document(source=dict(map='URB_Bar', sha256='x')),
                    document(overrides='none'), document(added=[1]), document(groups='none'), document(groups=[1]),
                    document(cleared='yes'), document(clearKeepsOutside=1), document(landingZones='none'), document(landingZones=[1]),
                    # schema 9's parts: a part this editor doesn't know, a part that isn't a record, a keepOutside not
                    # true or false, another key
                    document(cleared={'roofs': {}}), document(cleared={'lights': True}),
                    document(cleared={'lights': {'keepOutside': 1}}), document(cleared={'lights': {'keep': True}}), [], None):
            with self.assertRaises(ProjectError) as error: self.store.save(ID, bad, 0)
            self.assertEqual(error.exception.status, 422)
        # a cleared map with its landing zones is saved as it is (the compiler checks the zones)
        zones = [dict(id='a', location=[719, -1681, 64], direction='north', kind='normal')]
        self.store.save(ID, document(cleared=True, clearKeepsOutside=True, landingZones=zones), 0)
        self.assertEqual(self.store.load(ID)['landingZones'], zones)
        self.assertIs(self.store.load(ID)['cleared'], True)
        self.assertIs(self.store.load(ID)['clearKeepsOutside'], True)
        # the parts the project cleared (schema 9), saved as they are
        parts = {'pieces': {'keepOutside': True}, 'lights': {}, 'triggers': {}}
        self.store.save(ID, document(cleared=parts), self.store.load(ID)['revision'])
        self.assertEqual(self.store.load(ID)['cleared'], parts)
        # (schema 13, KB-39) Long War's patch levels, alone or with the others
        for parts in ({'patches': {}}, {'lights': {}, 'patches': {}}):
            self.store.save(ID, document(cleared=parts), self.store.load(ID)['revision'])
            self.assertEqual(self.store.load(ID)['cleared'], parts)
        for project_id in ('../escape', 'ABC', '', ID.upper()):
            with self.assertRaises(ProjectError) as error: self.store.load(project_id)
            self.assertEqual(error.exception.status, 404)

    def test_a_capture_is_the_saved_file_whole_and_later_saves_change_nothing_of_it(self):
        """Build queue plan, 9.1: what a queued build reads is captured under the store's lock, bytes and digest; a
        save or a rename after it leaves the captured bytes as they were."""
        import hashlib
        self.store.save(ID, document(), 0)
        doc, data, digest, path = self.store.capture(ID)
        self.assertEqual((doc['revision'], digest, path.name), (1, hashlib.sha256(data).hexdigest(), 'Bar remix.json'))
        self.assertEqual(json.loads(data), doc)
        self.store.save(ID, document(name='Renamed'), 1)        # renames the file
        self.assertEqual(json.loads(data)['revision'], 1)
        self.assertFalse(path.exists())
        self.assertEqual(self.store.capture(ID)[0]['revision'], 2)
        with self.assertRaises(ProjectError) as error: self.store.capture(OTHER)
        self.assertEqual(error.exception.status, 404)
        (self.root / 'Renamed.json').write_text('{', encoding='utf8')            # torn by hand
        with self.assertRaises(ProjectError): self.store.capture(ID)

    def test_recovery_is_kept_until_the_next_save(self):
        with self.assertRaises(ProjectError): self.store.save_recovery(ID, dict(baseRevision=0))
        self.store.save(ID, document(), 0)
        self.assertEqual(self.store.save_recovery(ID, dict(owner=PAGE_A, baseRevision=1, overrides=[], added=[])),
                         dict(ok=True, revision=1, stale=False))
        self.assertEqual(self.store.recovery(ID)['baseRevision'], 1)
        self.assertTrue(self.store.list()[0]['recovery'])
        self.store.save(ID, document(), 1, owner=PAGE_A)
        self.assertIsNone(self.store.recovery(ID))
        self.store.save_recovery(ID, dict(owner=PAGE_A, baseRevision=2))
        self.store.drop_recovery(ID, PAGE_A)
        self.assertIsNone(self.store.recovery(ID))

    def test_each_page_session_keeps_its_own_draft(self):
        """Review finding 3: two pages editing one project keep a draft each; a save, a discard or a clean page's
        leaving deletes its own draft only, and a draft the user was shown goes only while it is still that one."""
        self.store.save(ID, document(), 0)
        self.store.save_recovery(ID, dict(owner=PAGE_A, baseRevision=1, note='a'))
        self.store.save_recovery(ID, dict(owner=PAGE_B, baseRevision=1, note='b'))
        newest = self.store.recovery(ID)
        self.assertEqual((newest['others'], newest['owner'] in (PAGE_A, PAGE_B)), (1, True))
        # a third page, clean, leaves: nothing of the two goes
        self.assertEqual(self.store.drop_recovery(ID, PAGE_C), dict(dropped=False))
        self.assertEqual(len(self.store._drafts(ID)), 2)
        # A saves: its draft goes, B's stays (and is stale now: based on revision 1, the project at 2)
        self.store.save(ID, document(), 1, owner=PAGE_A)
        kept = self.store.recovery(ID)
        self.assertEqual((kept['owner'], kept['note'], kept['others']), (PAGE_B, 'b', 0))
        self.assertEqual(self.store.save_recovery(ID, dict(owner=PAGE_B, baseRevision=1, note='b2')),
                         dict(ok=True, revision=2, stale=True))
        # a draft based on a revision the project never had is refused
        with self.assertRaises(ProjectError) as error: self.store.save_recovery(ID, dict(owner=PAGE_B, baseRevision=7))
        self.assertEqual((error.exception.status, error.exception.extra), (409, dict(revision=2)))
        # the user discards B's draft from another page, as it was shown: refused once B kept it again since
        shown = self.store.recovery(ID)
        self.store.save_recovery(ID, dict(owner=PAGE_B, baseRevision=1, note='b3'))
        with mock.patch('projects.now', lambda: 'later'):
            self.store.save_recovery(ID, dict(owner=PAGE_B, baseRevision=1, note='b4'))
        self.assertEqual(self.store.drop_recovery(ID, PAGE_B, shown['savedAt']), dict(dropped=False))
        self.assertEqual(self.store.drop_recovery(ID, PAGE_B, 'later'), dict(dropped=True))
        self.assertIsNone(self.store.recovery(ID))
        # an older editor's owner-less draft is listed, and goes by its own name only
        self.store.save_recovery(ID, dict(baseRevision=2, note='old'))
        self.assertEqual(self.store.recovery(ID)['owner'], None)
        self.assertEqual(self.store.drop_recovery(ID, PAGE_A), dict(dropped=False))
        self.assertEqual(self.store.drop_recovery(ID, None), dict(dropped=True))
        # owners are page session ids: nothing else names a file
        for bad in ('../x', 'ABC', 3):
            with self.assertRaises(ProjectError): self.store.save_recovery(ID, dict(owner=bad, baseRevision=2))
            with self.assertRaises(ProjectError): self.store.drop_recovery(ID, bad)
        with self.assertRaises(ProjectError): self.store.save(ID, document(), 2, owner='../x')
        self.assertEqual(self.store.load(ID)['revision'], 2)


class PatchCases(unittest.TestCase):
    """A project's Long War patch level records (schema 19; the patch levels plan, Part D): valid_patches, patch_problem
    and valid_area on project_patches_cases.json, the cases the page's project.js passes too (project_patches_test.mjs),
    and the store saving and refusing them."""
    CASES = json.loads((Path(__file__).with_name('project_patches_cases.json')).read_text(encoding='utf-8'))

    def test_the_cases(self):
        import projects
        self.assertGreaterEqual(len(self.CASES['patches']), 15)
        for c in self.CASES['patches']:
            self.assertEqual(projects.valid_patches(c['value']), c['valid'], c['value'])
        for c in self.CASES['levels']:
            self.assertEqual(projects.patch_problem(c['name'], c['record']) is None, c['valid'], c)
        for c in self.CASES['overrides']:
            if 'area' in c['record']:
                ok = projects.valid_area(c['record']['area']) and set(c['record']) == {'target', 'area'} \
                    and c['record']['target'].get('level') == 'stream'
                self.assertEqual(ok, c['valid'], c['record'])

    def test_the_store_keeps_them_and_refuses_another_shape(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ProjectStore(Path(temp) / 'projects')
            patches = dict(patch_bar=dict(off=True), patch_hide_randomized_objects=dict(skip=['SeqAct_ToggleHide_3']))
            store.save(ID, document(patches=patches), 0)
            self.assertEqual(store.load(ID)['patches'], patches)
            for c in self.CASES['patches']:
                if c['valid']:
                    continue
                with self.assertRaises(ProjectError) as error:
                    store.save(ID, document(patches=c['value']), store.load(ID)['revision'])
                self.assertEqual(error.exception.status, 422, c['value'])
                self.assertIn('"patches"', error.exception.message)


class RouteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        scene = root / 'cache' / 'URB_Bar' / 'current'; scene.mkdir(parents=True)
        (scene / 'scene.json').write_text(json.dumps(dict(schemaVersion=1, exporterVersion=12, name='URB_Bar', scope='map')), encoding='utf8', newline='\n')
        self.store = ProjectStore(root / 'projects')
        self.server = LocalServer(('127.0.0.1', 0), partial(Handler, catalogue=load_catalogue(root / 'cache'), projects=self.store))
        thread = threading.Thread(target=self.server.serve_forever, daemon=True); thread.start()
        self.base = f'http://127.0.0.1:{self.server.server_port}'
        self.addCleanup(lambda: (self.server.shutdown(), self.server.server_close(), thread.join(timeout=5)))

    def call(self, method, path, body=None, headers=None):
        data = None if body is None else json.dumps(body).encode()
        request = Request(self.base + path, data=data, method=method,
                          headers={'Content-Type': 'application/json', **(headers or {})})
        try:
            with urlopen(request) as response: return response.status, json.load(response)
        except HTTPError as error: return error.code, json.load(error)

    def test_save_open_list_and_recovery_over_http(self):
        self.assertEqual(self.call('GET', '/projects.json'), (200, dict(folder=str(self.store.root), projects=[],
                                                                       folders=[], folderWarnings=[],
                                                                       conditions=['revision', 'picture', 'drafts'])))
        status, saved = self.call('PUT', f'/projects/{ID}/project.json', dict(expectedRevision=0, document=document()))
        self.assertEqual((status, saved['revision']), (200, 1))
        status, opened = self.call('GET', f'/projects/{ID}/project.json')
        self.assertEqual((status, opened['name'], opened['revision']), (200, 'Bar remix', 1))
        status, conflict = self.call('PUT', f'/projects/{ID}/project.json', dict(expectedRevision=0, document=document()))
        self.assertEqual((status, conflict['revision']), (409, 1))
        self.assertEqual(self.call('GET', f'/projects/{ID}/recovery.json'), (200, None))
        self.assertEqual(self.call('PUT', f'/projects/{ID}/recovery.json', dict(owner=PAGE_A, baseRevision=1)),
                         (200, dict(ok=True, revision=1, stale=False)))
        self.assertEqual(self.call('GET', f'/projects/{ID}/recovery.json')[1]['baseRevision'], 1)
        # a DELETE names whose draft (and, for one shown, its time): another page's goes with nothing of it
        self.assertEqual(self.call('DELETE', f'/projects/{ID}/recovery.json')[0], 400)
        self.assertEqual(self.call('DELETE', f'/projects/{ID}/recovery.json?owner={PAGE_B}'), (200, dict(dropped=False)))
        self.assertEqual(self.call('DELETE', f'/projects/{ID}/recovery.json?owner={PAGE_A}&savedAt=2000-01-01T00:00:00Z'),
                         (200, dict(dropped=False)))
        self.assertEqual(self.call('DELETE', f'/projects/{ID}/recovery.json?owner={PAGE_A}'), (200, dict(dropped=True)))
        self.assertEqual(self.call('GET', f'/projects/{ID}/recovery.json'), (200, None))
        # a save names the page saving: its draft goes, another page's stays
        self.call('PUT', f'/projects/{ID}/recovery.json', dict(owner=PAGE_A, baseRevision=1))
        self.call('PUT', f'/projects/{ID}/recovery.json', dict(owner=PAGE_B, baseRevision=1))
        self.assertEqual(self.call('PUT', f'/projects/{ID}/project.json', dict(expectedRevision=1, document=document(), owner=PAGE_A))[0], 200)
        self.assertEqual(self.call('GET', f'/projects/{ID}/recovery.json')[1]['owner'], PAGE_B)
        self.assertEqual(self.call('DELETE', f'/projects/{ID}/recovery.json?owner={PAGE_B}'), (200, dict(dropped=True)))
        self.assertEqual(self.call('GET', f'/projects/{OTHER}/recovery.json')[0], 404)
        self.assertEqual(self.call('GET', '/projects.json')[1]['projects'][0]['id'], ID)

    def test_changes_from_other_pages_or_hosts_and_non_json_are_refused(self):
        body = dict(expectedRevision=0, document=document())
        self.assertEqual(self.call('PUT', f'/projects/{ID}/project.json', body, {'Origin': 'http://evil.example'})[0], 403)
        self.assertEqual(self.call('PUT', f'/projects/{ID}/project.json', body, {'Host': 'evil.example'})[0], 403)
        self.assertEqual(self.call('PUT', f'/projects/{ID}/project.json', body, {'Content-Type': 'text/plain'})[0], 415)
        self.assertEqual(self.call('PUT', '/projects/../project.json', body)[0], 404)
        self.assertEqual(self.call('GET', '/projects/not-an-id/project.json')[0], 404)
        self.assertFalse(self.store.root.exists())
        same = {'Origin': f'http://127.0.0.1:{self.server.server_port}'}
        self.assertEqual(self.call('PUT', f'/projects/{ID}/project.json', body, same)[0], 200)


class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / 'settings.json'
        patcher = mock.patch.dict(os.environ, {'XCOM_MAP_WORKSHOP_SETTINGS': str(self.path)})
        patcher.start(); self.addCleanup(patcher.stop)

    def test_defaults_set_and_clear(self):
        loaded = settings_module.load_settings()
        self.assertEqual(loaded['projects'].parts[-2:], (settings_module.APP, 'projects'))
        self.assertIsNone(loaded['lwr'])
        updated = settings_module.save_settings({'lwr': self.root, 'projects': self.root / 'p'})
        self.assertEqual((updated['lwr'], updated['projects']), (self.root.resolve(), (self.root / 'p').resolve()))
        self.assertEqual(settings_module.save_settings({'lwr': None})['lwr'], None)
        with self.assertRaises(ValueError): settings_module.save_settings({'nope': self.root})
        self.path.write_text('{"lwr": 3}', encoding='utf8', newline='\n')
        with self.assertRaises(ValueError): settings_module.load_settings()

    def test_a_release_keeps_projects_and_builds_in_its_own_folder(self):
        home, app = self.root / 'Documents' / settings_module.APP, self.root / 'Programs' / 'XCOM Map Workshop'
        app.mkdir(parents=True)
        d = settings_module.default_folders(root=app, home=home)
        self.assertEqual((d['projects'], d['output'], d['cache']), (app / 'projects', app / 'builds', home / 'cache'))
        # run from the repository (no release folder): all under Documents, as before
        self.assertIsNone(settings_module.editor_folder())
        d = settings_module.default_folders(home=home)
        self.assertEqual((d['projects'], d['output']), (home / 'projects', home / 'builds'))
        # an earlier release's projects in Documents stay in sight there; builds, with none there, go to the editor's
        (home / 'projects').mkdir(parents=True)
        (home / 'projects' / 'Bar remix.json').write_text('{}', encoding='utf8')
        d = settings_module.default_folders(root=app, home=home)
        self.assertEqual((d['projects'], d['output']), (home / 'projects', app / 'builds'))
        # an editor folder that can't be written (installed for all users): Documents
        with mock.patch.object(settings_module, '_writable', lambda folder: False):
            self.assertEqual(settings_module.default_folders(root=app, home=home)['output'], home / 'builds')
        # a setting wins over either
        with mock.patch.object(settings_module, 'editor_folder', lambda: app):
            self.path.write_text(json.dumps({'output': str(self.root / 'mine')}), encoding='utf8', newline='\n')
            loaded = settings_module.load_settings()
            self.assertEqual(loaded['output'], self.root / 'mine')

    def test_the_game_setting_reads_and_replaces_the_older_lwr(self):
        self.path.write_text(json.dumps({'lwr': str(self.root)}), encoding='utf8', newline='\n')
        loaded = settings_module.load_settings()
        self.assertEqual((loaded['game'], loaded['lwr']), (self.root, self.root))
        settings_module.save_settings({'game': self.root / 'g'})
        stored = json.loads(self.path.read_text(encoding='utf8'))
        self.assertEqual((stored.get('game'), 'lwr' in stored), (str((self.root / 'g').resolve()), False))
        self.assertEqual(settings_module.save_settings({'lwr': self.root})['game'], self.root.resolve())

    def test_the_kind_of_game_install(self):
        def game(name, *config):
            folder = self.root / name; (folder / 'XEW' / 'XComGame' / 'CookedPCConsole').mkdir(parents=True)
            (folder / 'XEW' / 'XComGame' / 'Config').mkdir()
            for f in config: (folder / 'XEW' / 'XComGame' / 'Config' / f).write_text('', encoding='utf8')
            return folder
        self.assertEqual(settings_module.game_kind(game('lwr', 'DefaultLZMutator.ini', 'DefaultLWRebalance.ini')), 'lwr')
        self.assertEqual(settings_module.game_kind(game('lw', 'DefaultLZMutator.ini')), 'longwar')
        plain = game('ew', 'DefaultMaps.ini')
        self.assertEqual(settings_module.game_kind(plain), 'ew')
        self.assertIsNone(settings_module.game_kind(self.root / 'nothing'))
        self.assertIn('Enemy Within', settings_module.resolve_game(plain)[1])
        checks = {c['name']: c for c in settings_module.doctor(dict(projects=self.root / 'p', output=self.root / 'o',
                                                                   cache=self.root / 'c', game=plain, install=None, udk=None, lab=None))}
        self.assertEqual(checks['game']['status'], 'ok')
        checks = {c['name']: c for c in settings_module.doctor(dict(projects=self.root / 'p', output=self.root / 'o',
                                                                   cache=self.root / 'c', game=self.root / 'lw', install=None, udk=None, lab=None))}
        self.assertEqual(checks['game']['status'], 'ok')        # (no "not tried" warning since 16 November 2026)

    def test_doctor_reports_missing_wrong_and_matching_maps(self):
        game = self.root / 'game'; cooked = game / 'XEW' / 'XComGame' / 'CookedPCConsole'; cooked.mkdir(parents=True)
        (cooked / 'URB_Bar.upk').write_bytes(b'bar')
        import hashlib
        bar = dict(name='URB_Bar', sha256=hashlib.sha256(b'bar').hexdigest())
        temple = dict(name='TempleShip', sha256='0' * 64)
        udk = self.root / 'udk'; (udk / 'Binaries' / 'Win32').mkdir(parents=True); (udk / 'Binaries' / 'Win32' / 'UDK.com').write_bytes(b'')
        conf = dict(projects=self.root / 'p', output=self.root / 'o', cache=self.root / 'c', lwr=game, install=self.root,
                    udk=udk, lab=self.root / 'no-lab')
        checks = {c['name']: c for c in settings_module.doctor(conf, [bar, temple])}
        self.assertEqual(checks['cache']['status'], 'ok')
        self.assertEqual(checks['install']['status'], 'wrong')            # not a game folder
        conf['install'] = game
        self.assertEqual({c['name']: c for c in settings_module.doctor(conf)}['install']['status'], 'ok')
        self.assertEqual(checks['game']['status'], 'ok')
        self.assertEqual(checks['map URB_Bar']['status'], 'ok')
        self.assertEqual(checks['map TempleShip']['status'], 'missing')
        self.assertEqual(checks['udk']['status'], 'warn')                # optional: only a patch needs it
        self.assertIn('XComGame stubs', checks['udk']['detail'])
        conf['udk'] = None
        self.assertEqual({c['name']: c for c in settings_module.doctor(conf)}['udk']['status'], 'ok')
        self.assertEqual(checks['lab']['status'], 'wrong')
        (game / 'XComLab-copy.txt').write_text('', encoding='utf8')
        self.assertEqual({c['name']: c for c in settings_module.doctor(conf)}['game']['status'], 'wrong')
        conf['lwr'] = None
        self.assertEqual({c['name']: c for c in settings_module.doctor(conf)}['game']['status'], 'missing')

    def test_lwr_is_the_game_folder_or_found_beside_the_lab_copy(self):
        def game(name, lab=False):
            folder = self.root / 'common' / name; (folder / 'XEW' / 'XComGame' / 'CookedPCConsole').mkdir(parents=True)
            if lab: (folder / 'XComLab-copy.txt').write_text('', encoding='utf8')
            return folder
        resolve = settings_module.resolve_lwr
        common = self.root / 'common'
        lab = game('XCom-Enemy-Unknown', lab=True)
        self.assertEqual(resolve(common)[0], None)
        self.assertIn('only the lab copy', resolve(common)[1])
        parked = game('XCom-Enemy-Unknown.LWR')
        self.assertEqual(resolve(common)[0], parked)
        # switch_install lwr: LWR becomes the active folder, the lab copy is parked as .Lab.
        lab.rename(common / 'XCom-Enemy-Unknown.Lab'); parked.rename(common / 'XCom-Enemy-Unknown')
        self.assertEqual(resolve(common)[0], common / 'XCom-Enemy-Unknown')
        # Set directly: the install itself anywhere, never the lab copy.
        self.assertEqual(resolve(common / 'XCom-Enemy-Unknown')[0], common / 'XCom-Enemy-Unknown')
        self.assertEqual(resolve(common / 'XCom-Enemy-Unknown.Lab')[0], None)
        elsewhere = game('../My LWR')
        self.assertEqual(resolve(elsewhere)[0], elsewhere)
        # Two installs under names that are not Steam's: ambiguous, so it must be set directly.
        other = self.root / 'games'; (other / 'A' / 'XEW' / 'XComGame' / 'CookedPCConsole').mkdir(parents=True)
        (other / 'B' / 'XEW' / 'XComGame' / 'CookedPCConsole').mkdir(parents=True)
        self.assertEqual(resolve(other)[0], None)
        self.assertIn('several', resolve(other)[1])
        self.assertEqual(resolve(self.root / 'nowhere')[0], None)
        checks = {c['name']: c for c in settings_module.doctor(dict(projects=self.root / 'p', output=self.root / 'o', cache=self.root / 'c', lwr=common,
                                                                  install=None, udk=None, lab=None))}
        self.assertEqual(checks['game']['status'], 'ok')
        self.assertIn('XCom-Enemy-Unknown', checks['game']['detail'])


if __name__ == '__main__': unittest.main()
