"""The user's library read safely (editor_reads.py), run as an agent runs mapmaker against two stand-in editors (two
real editor servers with stores of their own, on one made-up game): `prefab list --editor` and `prefab fetch`, a
fetched prefab pasted by a generator, the maps a prefab's or a fetched project's pieces come from matched against the
workspace, and a map the user imported into the editor read by its hash (`fetch-map`). Each case
is judged by what the workspace's library and records hold afterwards, and by the user's stores (projects, prefabs,
imported maps: every file's name and bytes) compared whole before and after. Nothing is sent to the main editor's port."""
import contextlib
import copy
import hashlib
import io
import json
import sys
import uuid
from unittest import mock

import mapmaking_fixtures as fx  # noqa: F401  (puts tools/ and the suite's folders on the path)
import patch_fixtures as pf
import spine_fixtures as sf
from editor_client import EditorError
from map_runs import MapFolder, read_json, write_json
import catalogue
import map_sources
import page_runner
import page_steps
import prefabs

P = pf.PL
EMPTY_LIBRARY = dict(entries=[], donors=[])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def crate_prefab(prefab_id, name, donors):
    """A prefab of the schema the editor writes: a copy of a crate from each map of `donors` ({package: the SHA-256 it
    names, or None}), on a 3 x 2 floor."""
    pieces = []
    for k, package in enumerate(sorted(donors), 1):
        actor = P + 'XComDestructibleActor_%d' % (10 + k)
        pieces.append({'actor': '%s_copy%d' % (actor, k), 'from': dict(package=package, level='base', actor=actor),
                       'components': [actor + '.StaticMeshComponent_0'], 'location': [48.0 + 96 * k, 48.0, 0.0],
                       'rotation': [0, 16384 * k, 0], 'prefab': None, 'partner': None})
    return dict(schema=prefabs.SCHEMA, schemaVersion=prefabs.SCHEMA_VERSION, id=prefab_id, name=name, floor=dict(tiles=[3, 2]),
                pieces=pieces, groups=[], buildings=[], mission=None,
                donors=[dict(package=p, **({'sha256': d} if d else {})) for p, d in sorted(donors.items())])


class ServerPage:
    """A page_runner.PageSession stand-in on the workspace's real server: its paste finds a prefab as the page's own
    paste does (page_steps.PASTE: by id or exact name in GET /prefabs.json, then GET /prefabs/<id>/prefab.json), copies
    its pieces to where the paste puts the prefab's corner (unturned), groups them under the prefab's label and saves
    the project through the server on the revision it read."""

    def __init__(self, client):
        self.client, self.project = client, None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def open(self, map_id, project=None, **more):
        self.project = project
        return 0

    def run(self, body, arg=None):
        if 'tileGrid.origin' in body:
            return list(sf.ORIGIN)
        assert body is page_steps.PASTE, 'a step this page does not know'
        pastes, base = arg
        listed = self.client.get('/prefabs.json')['prefabs']
        doc = self.client.project(self.project)
        out = []
        for p in pastes:
            found = [x for x in listed if x.get('id') == p['prefab'] or x.get('name') == p['prefab']]
            if len(found) != 1:
                return dict(refused='%d prefabs are called %s' % (len(found), p['prefab']))
            prefab = self.client.get('/prefabs/%s/prefab.json' % found[0]['id'])
            # (the clip stands with the prefab's corner on the map's grid corner, `base`, and is moved by the target's
            # distance from it: each piece lands at the target plus its place in the prefab)
            serial, actors = doc.get('nextSerial', 0), []
            for piece in prefab['pieces']:
                serial += 1
                record = dict(copy.deepcopy(piece), id=str(uuid.uuid4()), actor='%s_copy%d' % (piece['from']['actor'], serial),
                              location=[base[k] + piece['location'][k] + (p['target'][k] - base[k]) for k in range(3)])
                doc['added'].append(record)
                actors.append(record['actor'])
            doc['groups'].append(dict(id=str(uuid.uuid4()), locked=True, breakTogether=False, members=[dict(added=a) for a in actors],
                                      prefab=dict(id=prefab['id'], name=prefab['name'], revision=prefab['revision'])))
            doc['nextSerial'] = serial
            out.append(dict(prefab=prefab['name'], id=prefab['id'], pasted=len(actors), of=len(prefab['pieces']), buildings=0,
                            groups=1, actors=actors, offset=[0, 0]))
        saved = self.client.save_project(self.project, {k: v for k, v in doc.items() if k not in ('revision', 'savedAt')},
                                         doc['revision'])
        return dict(out=out, revision=saved['revision'])


class UsersLibrary(pf.Steps, pf.TwoEditors):
    # ---- helpers ------------------------------------------------------------------------------------------------------
    def run_in(self, ws, *argv):
        """mapmaker run in another workspace than the class's: (exit status, its JSON answer)."""
        import mapmaker
        out, real = io.StringIO(), (sys.stdout, sys.stderr)
        sys.stdout, sys.stderr = out, io.StringIO()
        try: code = mapmaker.main(['--json', '--workspace', str(ws.root)] + [str(a) for a in argv])
        finally: sys.stdout, sys.stderr = real
        return code, json.loads(out.getvalue())

    def fresh(self):
        """A new workspace on the same game: an empty cache, no piece library read, no prefab."""
        return self._workspace('fresh %s' % uuid.uuid4().hex[:8])

    def game_map(self, name, data):
        """A package of the made-up game: its SHA-256."""
        (self.game / 'XEW' / 'XComGame' / 'CookedPCConsole' / ('%s.upk' % name)).write_bytes(data)
        return sha(data)

    def users_prefab(self, name, donors=None, preview=True):
        """A prefab the user keeps in the editor's library (imported there, as a file from elsewhere is), its preview
        drawn: the saved document."""
        document = crate_prefab(str(uuid.uuid4()), name, donors or {'URB_Bar': 'a' * 64})
        self.editor.post('/prefabs/import', dict(document=document, clash=None))
        if preview:
            self.editor.put_bytes('/prefabs/%s/picture.png' % document['id'], pf.png((90, 120, 40)))
        return self.editor.get('/prefabs/%s/prefab.json' % document['id'])

    def users_save(self, prefab_id, change):
        """The user's prefab saved again with a change, as the builder's save gives its next revision."""
        doc = self.editor.get('/prefabs/%s/prefab.json' % prefab_id)
        change(doc)
        self.editor.post('/prefabs/import', dict(document=doc, clash='replace', expectedRevision=doc['revision']))
        return self.editor.get('/prefabs/%s/prefab.json' % prefab_id)

    def stores(self):
        """Every file of the user's projects, prefabs and imported maps, by its path: its bytes."""
        out = {}
        for store in (self.user_ws.projects, self.user_ws.prefabs, self.user_ws.imported):
            for path in sorted(store.rglob('*')):
                if path.is_file(): out[str(path)] = path.read_bytes()
        return out

    def files_of(self, ws, prefab_id):
        return [p for p in sorted(ws.prefabs.glob('*.json')) if json.loads(p.read_bytes()).get('id') == prefab_id]

    def library_files(self, ws):
        return {str(p): p.read_bytes() for p in sorted(ws.prefabs.rglob('*')) if p.is_file()}

    def users_file(self, prefab_id):
        return self.files_of(self.user_ws, prefab_id)[0]

    # ---- prefab list --editor -------------------------------------------------------------------------------------------
    def test_prefab_list_tracks_a_reimport_without_a_piece_scan(self):
        records = self.game / 'XEW/XComGame/Config/DefaultMaps.ini'
        records.write_bytes(b'[XComGame.XComMapManager]\r\n')
        self.addCleanup(records.unlink)
        name = 'EU_Place_' + uuid.uuid4().hex[:6]
        digest = self.users_import(name)
        kit = self.users_prefab('Pumps ' + name, {name.lower(): digest, 'Imp_Absent': None})

        def missing():
            code, answer = self.mm('prefab', 'list', '--editor', self.editor_url)
            self.assertEqual(code, 0, answer)
            row = next(p for p in answer['data']['prefabs'] if p['id'] == kit['id'])
            self.assertEqual(row['revision'], kit['revision'])
            return row['missingMaps']

        self.assertEqual(missing(), ['Imp_Absent'])
        self.editor.post('/maps/%s/remove' % name, {})
        self.assertCountEqual(missing(), ['Imp_Absent', name.lower()])
        self.users_import(name)
        self.assertEqual(missing(), ['Imp_Absent'])

    def test_the_users_library_is_listed_and_nothing_is_written(self):
        tag = uuid.uuid4().hex[:6]
        dock = self.users_prefab('Dock %s' % tag)
        twin = self.users_prefab('DOCK %s' % tag)                      # the same name in another case
        shed = self.users_prefab('Shed %s' % tag, preview=False)
        draft = {k: v for k, v in shed.items() if k not in ('revision', 'savedAt', 'created')}
        self.editor.put('/prefabs/%s/recovery.json' % shed['id'], dict(baseRevision=shed['revision'], document=draft, envelope=None,
                                                                         nextSerial=0, owner=str(uuid.uuid4())))
        broken = self.user_ws.prefabs / ('Broken %s.json' % tag)
        broken.write_text('{"id": ', encoding='utf-8')
        self.addCleanup(broken.unlink)
        before = self.stores()
        code, answer = self.mm('prefab', 'list', '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        rows = {p['id']: p for p in answer['data']['prefabs']}
        self.assertEqual([rows[p['id']]['sameName'] for p in (dock, twin, shed)], [2, 2, 1])
        self.assertEqual([rows[p['id']]['drafts'] for p in (dock, twin, shed)], [0, 0, 1])
        self.assertEqual([rows[p['id']]['preview'] for p in (dock, shed)], [True, False])
        self.assertEqual((rows[dock['id']]['name'], rows[dock['id']]['revision'], rows[dock['id']]['tiles']), (dock['name'], 1, [3, 2]))
        # a file the editor can't read is said apart, by its file, never as a prefab
        self.assertIn(broken.name, [e['file'] for e in answer['data']['unreadable']])
        self.assertNotIn(broken.name, list(rows) + [p['name'] for p in rows.values()])
        self.assertIn('unreadable', self.codes(answer))
        self.assertEqual(self.stores(), before)
        # an id the library lacks is told apart from that file: no prefab, with how many files can't be read
        code, answer = self.mm('prefab', 'fetch', str(uuid.uuid4()), '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (4, 'no-prefab'), answer)
        self.assertIn('can\'t be read', answer['summary'])
        # without --editor the list is the workspace's own
        code, answer = self.mm('prefab', 'list')
        self.assertNotIn(dock['id'], [p['id'] for p in answer['data']['prefabs']])

    def test_the_help_says_which_way_each_goes(self):
        import mapmaker
        said = {}
        for words in (('prefab', 'import'), ('prefab', 'fetch'), ('prefab', 'list')):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
                mapmaker.main(list(words) + ['--help'])
            said[words[1]] = ' '.join(out.getvalue().split())
        self.assertIn('the workspace to the editor', said['import'])
        self.assertIn('the editor to the workspace', said['fetch'])
        self.assertIn('only reading there and copying nothing', said['list'])

    # ---- prefab fetch -------------------------------------------------------------------------------------------------
    def test_a_fetch_copies_the_prefab_as_saved_and_never_writes_over(self):
        tag = uuid.uuid4().hex[:6]
        depot = 'URB_Depot_%s' % tag
        made = self.users_prefab('Loading Dock %s' % tag, {depot: self.game_map(depot, b'depot ' + tag.encode())})
        theirs, before = self.users_file(made['id']).read_bytes(), self.stores()
        code, answer = self.mm('prefab', 'fetch', made['id'], '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        [mine] = self.files_of(self.ws, made['id'])
        sent = self.editor.request('GET', '/prefabs/%s/prefab.json' % made['id'])[0]
        self.assertEqual(mine.read_bytes(), sent)                              # exactly as the editor sends it
        self.assertEqual(json.loads(mine.read_bytes()), json.loads(theirs))   # the user's prefab, revision and all
        store = prefabs.PrefabStore(self.ws.prefabs)
        self.assertEqual(store.picture_path(made['id']).read_bytes(), self.editor.bytes('/prefabs/%s/picture.png' % made['id']))
        home = self.ws.state / 'fetched-prefabs' / made['id']
        record = read_json(home / 'record.json')
        self.assertEqual((record['revision'], record['sha256'], record['file'], record['editor']['url']),
                         (1, sha(sent), mine.name, self.editor_url))
        self.assertEqual(record['preview'], sha(store.picture_path(made['id']).read_bytes()))
        self.assertEqual((home / 'baseline.json').read_bytes(), sent)
        [need] = answer['data']['needs']
        self.assertEqual((need['package'], need['state'], need['next']), (depot, 'missing', 'mapmaker prepare'))
        self.assertEqual(self.stores(), before)
        # the next step names both ways it is pasted, each for its case
        self.assertIn('mapmaker prefab check %s; then in a generator (a map made here): ctx.paste(%r, d.x(i), d.y(j), z); on a map '
                      'fetched or published (no generator runs over it): a change list\'s paste, {"op": "paste", "prefab": %s, '
                      '"tile": [i, j], "z": z}' % (made['id'], made['name'], json.dumps(made['name'])), answer['next'])
        # the workspace's server lists it as a prefab of its library, by its name
        listed = {p['id']: p for p in self.work.get('/prefabs.json')['prefabs']}
        self.assertEqual((listed[made['id']]['name'], listed[made['id']]['revision']), (made['name'], 1))
        # fetched again unchanged: nothing written
        kept = self.library_files(self.ws)
        code, answer = self.mm('prefab', 'fetch', made['id'], '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        self.assertIn('current', self.codes(answer))
        self.assertEqual(self.library_files(self.ws), kept)
        # saved again by the user: the earlier copy is never written over
        self.users_save(made['id'], lambda d: d.update(name='Loading Dock %s, rebuilt' % tag))
        code, answer = self.mm('prefab', 'fetch', made['id'], '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (3, 'fetched-before'), answer)
        self.assertEqual(self.library_files(self.ws), kept)
        self.assertIn('mapmaker prefab delete %s' % made['id'], answer['next'])
        # taken out of the workspace's library as the answer says, it is fetched anew; the earlier fetch is kept
        self.assertEqual(self.mm('prefab', 'delete', made['id'])[0], 0)
        code, answer = self.mm('prefab', 'fetch', made['id'], '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        self.assertEqual(read_json(home / 'record.json')['revision'], 2)
        self.assertEqual(read_json(home / 'record-1.json')['revision'], 1)
        self.assertEqual((home / 'baseline-1.json').read_bytes(), sent)
        self.assertEqual(json.loads(self.files_of(self.ws, made['id'])[0].read_bytes()), json.loads(self.users_file(made['id']).read_bytes()))

    def test_a_prefab_of_its_id_or_its_name_in_the_workspace_stops_it(self):
        tag = uuid.uuid4().hex[:6]
        theirs = self.users_prefab('Crane %s' % tag)
        # a prefab of the same id made here (not fetched): never written over
        mine = crate_prefab(theirs['id'], 'My crane %s' % tag, {'URB_Bar': 'a' * 64})
        self.work.post('/prefabs/import', dict(document=mine, clash=None))
        kept = self.library_files(self.ws)
        code, answer = self.mm('prefab', 'fetch', theirs['id'], '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (3, 'id-taken'), answer)
        self.assertEqual(self.library_files(self.ws), kept)
        self.assertFalse((self.ws.state / 'fetched-prefabs' / theirs['id']).exists())
        self.assertEqual(self.mm('prefab', 'delete', theirs['id'])[0], 0)
        # another prefab of its name, in another case: a paste by name could take either
        other = crate_prefab(str(uuid.uuid4()), 'CRANE %s' % tag.upper(), {'URB_Bar': 'a' * 64})
        self.work.post('/prefabs/import', dict(document=other, clash=None))
        kept = self.library_files(self.ws)
        code, answer = self.mm('prefab', 'fetch', theirs['id'], '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (3, 'name-taken'), answer)
        self.assertEqual(self.library_files(self.ws), kept)
        self.assertEqual(self.mm('prefab', 'delete', other['id'])[0], 0)
        # named by its exact name: two of one name are refused, one is fetched
        twin = self.users_prefab(theirs['name'])
        code, answer = self.mm('prefab', 'fetch', theirs['name'], '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (2, 'ambiguous'), answer)
        self.assertIn(twin['id'], answer['summary'])
        alone = self.users_prefab('Gantry %s' % tag)
        code, answer = self.mm('prefab', 'fetch', alone['name'], '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['id']), (0, alone['id']), answer)

    def test_the_maps_its_pieces_come_from_against_an_empty_cache(self):
        tag = uuid.uuid4().hex[:6]
        same, changed, gone = 'URB_Same_%s' % tag, 'URB_Changed_%s' % tag, 'URB_Gone_%s' % tag
        here = self.game_map(same, b'the same file ' + tag.encode())
        self.game_map(changed, b'the game\'s file now ' + tag.encode())
        older = sha(b'the file the prefab was saved from')
        made = self.users_prefab('Yard Kit %s' % tag, {same: here, changed: older, gone: sha(b'gone')})
        ws = self.fresh()
        code, answer = self.run_in(ws, 'prefab', 'fetch', made['id'], '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        rows = {r['package']: r for r in answer['data']['needs']}
        self.assertEqual((rows[same]['state'], rows[same]['next']), ('missing', 'mapmaker prepare'))
        self.assertIn('never read', rows[same]['why'])
        self.assertEqual((rows[changed]['state'], rows[changed]['next']), ('changed', None))
        self.assertIn('a changed donor', rows[changed]['why'])
        self.assertEqual((rows[gone]['state'], rows[gone]['next'], rows[gone]['have']), ('unavailable', None, None))
        self.assertLessEqual({'need-missing', 'need-changed', 'need-unavailable'}, set(self.codes(answer)))
        self.assertIn('mapmaker prepare', answer['next'])
        # the workspace's piece library read the same file: present; read from an earlier one: changed, read again
        import library
        for listed, state, step in ((here, 'present', None), ('9' * 64, 'changed', 'mapmaker prepare')):
            write_json(library.index_path(ws.cache), dict(EMPTY_LIBRARY, version=library.INDEX_VERSION,
                                                          donors=[dict(package=same, sha256=listed)]))
            code, answer = self.run_in(ws, 'prefab', 'fetch', made['id'], '--editor', self.editor_url)
            self.assertEqual(code, 0, answer)
            row = next(r for r in answer['data']['needs'] if r['package'] == same)
            self.assertEqual((row['state'], row['next']), (state, step))

    # ---- what a fetched project needs ------------------------------------------------------------------------------------
    def users_project(self, name, **changes):
        """A project the user made in the editor (never in a workspace): patch_fixtures' project with `changes` over it,
        under the map names the editor offers its name. Its id."""
        project_id = str(uuid.uuid4())
        source = changes.get('source') or pf.SOURCE
        output = self.editor.post('/projects/output-names', dict(name=name, map=source['map'], target=None))['output']
        self.save_new(self.editor, pf.project(project_id, name, output=output, **changes))
        return project_id

    def test_a_fetch_lists_what_the_project_needs(self):
        tag = uuid.uuid4().hex[:6]
        base, donor, changed, gone = ('URB_Base_%s' % tag, 'URB_Donor_%s' % tag, 'URB_Changed_%s' % tag, 'URB_Gone_%s' % tag)
        base_sha = self.game_map(base, b'the base ' + tag.encode())
        self.game_map(donor, b'a donor ' + tag.encode())
        self.game_map(changed, b'the game\'s file now ' + tag.encode())
        kit = self.users_prefab('Kit %s' % tag, {changed: sha(b'the file the kit was saved from')})

        def copied(serial, package, actor):
            return dict(pf.piece(serial, actor, [96 * serial, 192, 0]), **{'from': dict(package=package, level='base', actor=P + actor)})
        added = [copied(1, base, 'XComDestructibleActor_20'), copied(2, donor, 'Crate_1'), copied(3, changed, 'Crate_2'),
                 copied(4, gone, 'Crate_3')]
        groups = [dict(id=str(uuid.uuid4()), locked=True, breakTogether=False,
                       members=[dict(added=added[2]['actor']), dict(added=added[3]['actor'])],
                       prefab=dict(id=kit['id'], name=kit['name'], revision=kit['revision']))]
        project_id = self.users_project('Needs %s' % tag, source=dict(pf.SOURCE, map=base, package=base + '.upk', sha256=base_sha),
                                        added=added, groups=groups, nextSerial=4)
        ws, before = self.fresh(), self.stores()
        code, answer = self.run_in(ws, 'fetch', project_id, '--editor', self.editor_url, '--key', 'needs')
        self.assertEqual(code, 0, answer)
        rows = {r['package']: r for r in answer['data']['needs']}
        self.assertEqual(list(rows), [base, changed, donor, gone])
        self.assertEqual((rows[base]['role'], rows[base]['state'], rows[base]['next'], rows[base]['origin']),
                         ('base', 'missing', 'mapmaker prepare %s' % base, 'game'))
        self.assertEqual((rows[donor]['role'], rows[donor]['state'], rows[donor]['next']), ('donor', 'missing', 'mapmaker prepare'))
        self.assertEqual((rows[changed]['state'], rows[changed]['next'], rows[changed]['prefabs']), ('changed', None, [kit['name']]))
        self.assertIn('a changed donor', rows[changed]['why'])
        self.assertEqual((rows[gone]['state'], rows[gone]['next'], rows[gone]['have']), ('unavailable', None, None))
        self.assertTrue(answer['next'].startswith('make what it needs first: mapmaker prepare %s; mapmaker prepare; mapmaker needs '
                                                  'needs (asks again, fetching nothing); then change it' % base), answer['next'])
        self.assertIn('needs 4 map(s): 2 missing, 1 changed, 1 unavailable', answer['summary'])
        self.assertEqual(self.stores(), before)
        # asked again without fetching: with --editor as the fetch judged it; from the workspace alone, the prefab the
        # project pasted is not here, so its donor is judged by its map alone, and that is said
        kept = {str(p): p.read_bytes() for p in sorted((ws.maps / 'needs').rglob('*')) if p.is_file()}
        code, again = self.run_in(ws, 'needs', 'needs', '--editor', self.editor_url)
        self.assertEqual(code, 0, again)
        self.assertEqual(again['data']['needs'], answer['data']['needs'])
        self.assertEqual((again['data']['settled'], again['next']), (False, 'mapmaker prepare %s; mapmaker prepare; then mapmaker '
                                                                            'needs needs again' % base))
        self.assertIn('Nothing was written', again['summary'])
        code, alone = self.run_in(ws, 'needs', 'needs')
        self.assertEqual(code, 0, alone)
        self.assertIn('prefab-not-here', self.codes(alone))
        self.assertEqual({r['package']: r['state'] for r in alone['data']['needs']}[base], 'missing')
        self.assertEqual({str(p): p.read_bytes() for p in sorted((ws.maps / 'needs').rglob('*')) if p.is_file()}, kept)
        self.assertEqual(self.stores(), before)
        # its base prepared (an export of the project's file in the cache): present, said again on a fetch by its key
        sf.write_scene(ws.cache, sf.scene_data(name=base, sha=base_sha))
        code, again = self.run_in(ws, 'needs', 'needs', '--editor', self.editor_url)
        self.assertEqual({r['package']: r['state'] for r in again['data']['needs']}[base], 'present')
        code, answer = self.run_in(ws, 'fetch', '--from-key', 'needs', '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        row = next(r for r in answer['data']['needs'] if r['package'] == base)
        self.assertEqual((row['state'], row['have']), ('present', base_sha))
        # the game's file of the base changed since: the export compiles, a build would read another file
        self.game_map(base, b'the base, patched since ' + tag.encode())
        code, answer = self.run_in(ws, 'fetch', '--from-key', 'needs', '--editor', self.editor_url)
        row = next(r for r in answer['data']['needs'] if r['package'] == base)
        self.assertEqual((row['state'], row['next']), ('changed', None))
        self.assertIn('the base map changed', row['why'])
        # a prefab the project pasted that the user's library no longer has is said; its pieces keep their maps
        self.files_of(self.user_ws, kit['id'])[0].unlink()
        code, answer = self.run_in(ws, 'fetch', '--from-key', 'needs', '--editor', self.editor_url)
        self.assertIn('prefab-gone', self.codes(answer))
        row = next(r for r in answer['data']['needs'] if r['package'] == changed)
        self.assertEqual((row['state'], row['prefabs']), ('missing', []))

    # ---- a map the user imported into the editor ----------------------------------------------------------------------
    def users_import(self, name):
        """A map the user imported into the editor: its folder in the user's imported maps as the import leaves it (the
        package, a landing copy and a texture cache of its own beside it, map.json naming them). Its package's SHA-256."""
        folder = self.user_ws.imported / name
        folder.mkdir(parents=True)
        package = ('the package of %s' % name).encode()
        (folder / ('%s.upk' % name)).write_bytes(package)
        streams, caches = ['CIN_DropshipIntros_%s.upk' % name], ['%s_Textures.tfc' % name]
        (folder / streams[0]).write_bytes(('the landing copy of %s' % name).encode())
        (folder / caches[0]).write_bytes(('the textures of %s' % name).encode())
        record = dict(schema=map_sources.SCHEMA, schemaVersion=map_sources.SCHEMA_VERSION, name=name, label=name.replace('_', ' '),
                      records=[], landingZones=[], miniMods=[], licensee=64, sha256=sha(package), notes=[], streams=streams,
                      caches=caches, source=dict(file='%s.upk' % name, size=len(package), sha256=sha(package),
                                                 importedAt='2026-12-14T10:00:00'))
        (folder / 'map.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8', newline='\n')
        return sha(package)

    def folder_files(self, folder):
        return {p.name: p.read_bytes() for p in sorted(folder.iterdir()) if p.is_file()}

    def project_on(self, name, digest, tag):
        def copied(serial, actor):
            return dict(pf.piece(serial, actor, [96 * serial, 192, 0]), **{'from': dict(package=name, level='base', actor=P + actor)})
        return self.users_project('On %s' % tag, source=dict(pf.SOURCE, map=name, package='%s.upk' % name, sha256=digest),
                                  added=[copied(1, 'XComLevelActor_3')], groups=[], nextSerial=1)

    def test_a_project_on_an_imported_map(self):
        tag = uuid.uuid4().hex[:6]
        name = 'Imp_Yard_%s' % tag
        digest = self.users_import(name)
        project_id = self.project_on(name, digest, tag)
        ws, before = self.fresh(), self.stores()
        # (the whole way an agent goes, from finding the project to the map it is on, leaves the user's stores as they were)
        for words in (('projects', '--editor', self.editor_url), ('prefab', 'list', '--editor', self.editor_url)):
            self.assertEqual(self.run_in(ws, *words)[0], 0, words)
        code, answer = self.run_in(ws, 'fetch', project_id, '--editor', self.editor_url, '--key', 'on-import')
        self.assertEqual(code, 0, answer)
        [base] = answer['data']['needs']
        fetch = 'mapmaker fetch-map %s --sha256 %s --editor %s' % (name, digest, self.editor_url)
        self.assertEqual((base['role'], base['origin'], base['state'], base['next']),
                         ('base', 'imported', 'missing', '%s, then mapmaker prepare %s' % (fetch, name)))
        self.assertEqual(base['files'], ['%s.upk' % name, 'CIN_DropshipIntros_%s.upk' % name, '%s_Textures.tfc' % name, 'map.json'])
        # asked again: from the workspace alone a map only the user's editor has is not known, and the step that asks it
        # names the editor the map is tied to; with it, the step that copies the map
        code, again = self.run_in(ws, 'needs', 'on-import')
        self.assertEqual((code, again['data']['needs'][0]['state']), (0, 'unavailable'), again)
        self.assertIn('editor-not-asked', self.codes(again))
        self.assertEqual(again['next'], 'mapmaker needs on-import --editor %s; then mapmaker needs on-import again' % self.editor_url)
        code, again = self.run_in(ws, 'needs', 'on-import', '--editor', self.editor_url)
        self.assertEqual(again['data']['needs'][0]['next'], '%s, then mapmaker prepare %s' % (fetch, name))
        # the step its answer names copies the map whole, under its own names, and nothing else
        code, answer = self.run_in(ws, *fetch.split()[1:])
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.folder_files(ws.imported / name), self.folder_files(self.user_ws.imported / name))
        self.assertEqual([p.name for p in ws.imported.iterdir()], [name])                    # no scratch left
        entry = map_sources.library_entry(ws.imported, name)
        self.assertEqual(entry['package'].name, '%s.upk' % name)
        kept = read_json(ws.state / 'fetched-maps' / ('%s.json' % name))
        self.assertEqual((kept['sha256'], sorted(kept['files'])), (digest, sorted(self.folder_files(ws.imported / name))))
        self.assertEqual(answer['next'], 'mapmaker prepare %s' % name)
        self.assertEqual(self.stores(), before)
        # The local copy needs preparation until the export covers the current companion files too.
        code, answer = self.run_in(ws, 'fetch', '--from-key', 'on-import', '--editor', self.editor_url)
        self.assertEqual(answer['data']['needs'][0]['next'], 'mapmaker prepare %s' % name)
        scene = sf.write_scene(ws.cache, sf.scene_data(name=name, sha=digest))
        code, answer = self.run_in(ws, 'needs', 'on-import')
        self.assertEqual((code, answer['data']['needs'][0]['state']), (0, 'missing'), answer)
        key = catalogue.import_key((entry['package'], entry['records'], self.game))
        (scene.parent / catalogue.IMPORT_RECEIPT).write_text(key, encoding='ascii', newline='\n')
        code, answer = self.run_in(ws, 'fetch', '--from-key', 'on-import', '--editor', self.editor_url)
        self.assertEqual(answer['data']['needs'][0]['state'], 'present')
        # settled: asked again, all of it is here, and nothing more is to be made
        code, again = self.run_in(ws, 'needs', 'on-import')
        self.assertEqual((code, again['data']['settled'], again.get('next')), (0, True, None), again)
        self.assertIn('All of it is here', again['summary'])
        # copied again: nothing to do, nothing written
        held = self.folder_files(ws.imported / name)
        code, answer = self.run_in(ws, *fetch.split()[1:])
        self.assertEqual(code, 0, answer)
        self.assertIn('nothing was copied', answer['summary'])
        self.assertEqual(self.folder_files(ws.imported / name), held)
        self.assertEqual(self.stores(), before)

    def test_an_imported_map_is_read_by_its_hash_and_whole_or_not_at_all(self):
        tag = uuid.uuid4().hex[:6]
        name = 'Imp_Pier_%s' % tag
        digest = self.users_import(name)
        ws = self.fresh()

        def nothing_copied():
            self.assertEqual(sorted(p.name for p in ws.imported.iterdir()) if ws.imported.exists() else [], [])
            self.assertFalse((ws.state / 'fetched-maps').exists())
        before = self.stores()
        # another hash than the map's: refused
        code, answer = self.run_in(ws, 'fetch-map', name, '--sha256', '0' * 64, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code'], answer['data']['found']), (3, 'import-changed', digest), answer)
        nothing_copied()
        # a name that is no map's, a hash that is no hash, a map of the game: refused before anything is asked
        for words, code_word in (((('../%s' % name), '--sha256', digest), 'not-a-map'), ((name, '--sha256', 'abc'), 'not-a-hash')):
            code, answer = self.run_in(ws, 'fetch-map', *words, '--editor', self.editor_url)
            self.assertEqual((code, answer['data']['code']), (2, code_word), answer)
        game = 'URB_Game_%s' % tag
        game_sha = self.game_map(game, b'a map of the game ' + tag.encode())
        code, answer = self.run_in(ws, 'fetch-map', game, '--sha256', game_sha, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code'], answer['next']), (2, 'game-map', 'mapmaker prepare %s' % game), answer)
        # the editor serves no other path, and no file by another hash
        (self.user_ws.imported / name / 'notes.txt').write_text('beside it', encoding='utf-8')
        for path in ('/maps/%s/imported/notes.txt' % name, '/maps/%s/imported/..%%2F..%%2Fsettings.json' % name):
            with self.assertRaises(EditorError) as refused:
                self.editor.request('GET', path, query={'sha256': digest})
            self.assertEqual((refused.exception.status, refused.exception.body['code']), (404, 'import-file'), path)
        (self.user_ws.imported / name / 'notes.txt').unlink()
        # a file changed while it is copied: refused by the editor, and nothing is kept
        package = self.user_ws.imported / name / ('%s.upk' % name)
        proxy = self.proxy()
        proxy.rule('GET', '/maps/%s/imported/%s.upk' % (name, name), 'pass',
                   before=lambda: package.write_bytes(b'rewritten as it is copied'))
        code, answer = self.run_in(ws, 'fetch-map', name, '--sha256', digest, '--editor', proxy.url)
        self.assertEqual((code, answer['data']['code']), (3, 'import-changed'), answer)
        nothing_copied()
        package.write_bytes(('the package of %s' % name).encode())
        # an editor that serves no imported map (an older one) is said so; nothing is taken for an empty map
        older = self.proxy()
        older.rule('GET', '/maps/%s/imported.json' % name, 'refuse', status=404, words='File not found', times=9)
        code, answer = self.run_in(ws, 'fetch-map', name, '--sha256', digest, '--editor', older.url)
        self.assertEqual((code, answer['data']['code']), (4, 'old-editor'), answer)
        self.assertIn('can\'t run', answer['summary'])
        nothing_copied()
        project_id = self.project_on(name, digest, tag)
        code, answer = self.run_in(ws, 'fetch', project_id, '--editor', older.url, '--key', 'pier')
        [base] = answer['data']['needs']
        self.assertEqual((base['state'], base['have'], base['next']), ('unavailable', None, None))
        self.assertIn('could not say', base['why'])
        # a companion file its record names is gone: never copied in part, and the answer says what and how
        (self.user_ws.imported / name / ('CIN_DropshipIntros_%s.upk' % name)).unlink()
        before = self.stores()
        code, answer = self.run_in(ws, 'fetch-map', name, '--sha256', digest, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (4, 'import-incomplete'), answer)
        self.assertEqual(answer['data']['missing'], [dict(file='CIN_DropshipIntros_%s.upk' % name, role='stream')])
        self.assertIn('imports %s again' % name, answer['data']['provide'])
        self.assertIn('compile, build', answer['data']['blocked'])
        nothing_copied()
        code, answer = self.run_in(ws, 'fetch', '--from-key', 'pier', '--editor', self.editor_url)
        [base] = answer['data']['needs']
        self.assertEqual((base['state'], base['next']), ('unavailable', None))
        self.assertIn('CIN_DropshipIntros_%s.upk' % name, base['provide'])
        # one the user's editor has no imported map of
        code, answer = self.run_in(ws, 'fetch-map', 'Imp_None_%s' % tag, '--sha256', digest, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (4, 'no-import'), answer)
        nothing_copied()
        self.assertEqual(self.stores(), before)

    def test_an_imported_map_of_another_file_in_the_workspace_is_never_written_over(self):
        tag = uuid.uuid4().hex[:6]
        name = 'Imp_Dock_%s' % tag
        digest = self.users_import(name)
        ws = self.fresh()
        mine = ws.imported / name
        mine.mkdir(parents=True)
        (mine / ('%s.upk' % name)).write_bytes(b'the workspace\'s own file of that name')
        held = self.folder_files(mine)
        code, answer = self.run_in(ws, 'fetch-map', name, '--sha256', digest, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (3, 'import-taken'), answer)
        self.assertEqual(self.folder_files(mine), held)

    # ---- a generator pastes a fetched prefab -----------------------------------------------------------------------------
    def test_a_generator_pastes_a_fetched_prefab(self):
        tag = uuid.uuid4().hex[:6]
        made = self.users_prefab('Freight Car %s' % tag, {'URB_Bar': 'a' * 64, 'URB_Depot': 'b' * 64})
        code, answer = self.mm('prefab', 'fetch', made['id'], '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        # a map of the workspace as mapmaker new leaves one: the base's export, its cleared project saved, its folder
        sf.write_scene(self.ws.cache)
        project_id, name = str(uuid.uuid4()), 'Paste Yard %s' % tag
        output = self.work.post('/projects/output-names', dict(name=name, map=sf.MAP, target=None))['output']
        self.work.save_project(project_id, sf.project_document(project_id, name, output=output), 0)
        base = self.work.project(project_id)
        folder = MapFolder(self.ws, 'paste-' + tag)
        write_json(folder.base_file, base)
        folder.write_record(id=project_id, name=name, map=sf.MAP, sha256=sf.SHA, output=output)
        folder.generator.write_text('def generate(ctx):\n    d = ctx.doc\n    ctx.paste(%r, d.x(4), d.y(5), d.z(0))\n' % made['name'],
                                    encoding='utf-8', newline='\n')
        with mock.patch.object(page_runner, 'PageSession', ServerPage):
            code, answer = self.mm('generate', folder.key)
        self.assertEqual(code, 0, answer)
        [pasted] = answer['data']['pasted']
        self.assertEqual((pasted['prefab'], pasted['id'], pasted['pasted'], pasted['of']), (made['name'], made['id'], 2, 2))
        saved = self.work.project(project_id)
        copies = [a for a in saved['added'] if a['actor'] in pasted['actors']]
        self.assertEqual(sorted(a['from']['package'] for a in copies), ['URB_Bar', 'URB_Depot'])
        corner = [sf.ORIGIN[0] + 96 * 4, sf.ORIGIN[1] + 96 * 5]
        self.assertEqual(sorted(a['location'][:2] for a in copies),
                         sorted([corner[0] + p['location'][0], corner[1] + p['location'][1]] for p in made['pieces']))
        [group] = [g for g in saved['groups'] if g.get('prefab')]
        self.assertEqual(group['prefab'], dict(id=made['id'], name=made['name'], revision=1))


if __name__ == '__main__':
    import unittest
    unittest.main()
