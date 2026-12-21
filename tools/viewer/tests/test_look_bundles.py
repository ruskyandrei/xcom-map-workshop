"""Saved looks passed on (asset_bundles.of_look, asset_exchange's looks, AssetStore.commit_many's `look`; the asset
library plan, 5 and 12.4; stage M6): a look exported with the materials from pictures it names (the game's by name) the
same bytes for the same content, nothing of this computer in it; a clean second library taking it, then judging it the
same; a conflict kept both ways or replaced, a material of its own kept both pointing the look's zone at its new id;
several looks in version 2 and never with a prefab; an import failing or stopped part way leaving the library as it was or
settled whole; a prefab or project with walls given a look needing nothing of the look. Looks and materials are made by
the test."""
import io
import json
from pathlib import Path
import sys
import unittest
import zipfile
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import shared_fixtures as sf  # noqa: E402
import asset_bundles  # noqa: E402
import asset_exchange  # noqa: E402
import asset_writes  # noqa: E402
from asset_store import AssetStore  # noqa: E402
import publication  # noqa: E402
from prefabs import PrefabStore  # noqa: E402
from projects import ProjectError  # noqa: E402
import saved_looks  # noqa: E402
from test_asset_exchange import PREFAB, Exchange, Fail, Kill, library_of, prefab_doc  # noqa: E402

BAR_B = 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED'
BAR_A = 'URB_Bar_FRAC.Meshes.URB_BarIntWallA_FRACTURED'


def choices(material='sand', revision=1):
    return dict(look=dict(mesh=BAR_B, measure=1),
                sides={'A': {'surface': {'material': {'asset': material, 'revision': revision}}},
                       'B': {'look': {'mesh': BAR_A, 'measure': 1}, 'side': 'B'}},
                materials={'trim': {'material': {'game': 'URB_Bar.Materials.Bar_Trim'}}})


def save_look(store, aid, name='Sand wall', expected=0, **record):
    fields = dict(name=name, tags=[], origin=dict(how='made'), licence='CC0', credits=None, piece='wall', setting='Urban',
                  choices=choices())
    fields.update(record)
    return store.save('look', aid, fields, expected=expected)


class Looks(Exchange):
    def test_a_look_travels_with_its_materials_and_the_same_bytes(self):
        sf.save_material(self.a, 'sand', name='Sand')
        save_look(self.a, 'sand-wall')
        data, manifest = asset_bundles.of_look(self.a, 'sand-wall')
        self.assertEqual(data, asset_bundles.of_look(self.a, 'sand-wall')[0])
        self.assertEqual([(c['kind'], c['id']) for c in manifest['contents']], [('material', 'sand'), ('look', 'sand-wall')])
        self.assertEqual([f['path'] for f in manifest['contents'][1]['files']], ['looks/sand-wall/look.json'])
        self.assertNotIn(str(self.temp).encode(), data)
        self.assertIn(b'look sand-wall, "Sand wall"', data)
        checked = asset_bundles.read(self.bundle(data))
        self.assertEqual([m['id'] for m in checked['looks']], ['sand-wall'])
        judged, outcome = self.taken(self.bundle(data), self.b)
        self.assertEqual([(r['kind'], r['state']) for r in judged['materials'] + judged['looks']], [('material', 'add'), ('look', 'add')])
        self.assertEqual(self.b.load('look', 'sand-wall')['choices'], self.a.load('look', 'sand-wall')['choices'])
        self.assertEqual([(o['kind'], o['action']) for o in outcome], [('material', 'add'), ('look', 'add')])
        judged, _ = self.taken(self.bundle(data), self.b)
        self.assertEqual([r['state'] for r in judged['materials'] + judged['looks']], ['same', 'same'])
        # (the same look under another id here: reused, nothing written)
        c = AssetStore(self.temp / 'c' / 'assets')
        sf.save_material(c, 'sand', name='Sand')
        save_look(c, 'my-wall', name='Sand wall')
        judged, _ = self.taken(self.bundle(data), c)
        self.assertEqual((judged['looks'][0]['state'], judged['looks'][0]['reuse']), ('reuse', 'my-wall'))
        self.assertEqual([r['id'] for r in c.list('look')], ['my-wall'])

    def test_a_material_it_does_not_carry_is_named_and_the_look_still_comes(self):
        save_look(self.a, 'sand-wall')            # (its material is in no library here)
        data, manifest = asset_bundles.of_look(self.a, 'sand-wall')
        self.assertEqual([(m['kind'], m['id']) for m in manifest['missing']], [('material', 'sand')])
        judged, _ = self.taken(self.bundle(data), self.b)
        self.assertEqual([(m['kind'], m['id'], m['by']) for m in judged['missing']], [('material', 'sand', 'sand-wall')])
        self.assertIn('look\'s own', judged['missing'][0]['words'])
        self.assertEqual(self.b.load('look', 'sand-wall')['revision'], 1)

    def test_a_conflict_kept_both_or_replaced_and_its_materials_new_id_taken(self):
        sf.save_material(self.a, 'sand', colour=(200, 180, 120))
        save_look(self.a, 'sand-wall')
        path = self.bundle(asset_bundles.of_look(self.a, 'sand-wall')[0])
        sf.save_material(self.b, 'sand', colour=(20, 20, 20))         # another material of that id here
        save_look(self.b, 'sand-wall', name='Mine', choices=dict(plain=True))
        judged = asset_exchange.plan(asset_bundles.read(path), self.b)
        self.assertEqual([(r['kind'], r['state'], r['keepAs']) for r in judged['materials'] + judged['looks']],
                         [('material', 'conflict', 'sand-2'), ('look', 'conflict', 'sand-wall-2')])
        self.refused(400, 'choice', self.taken, path, self.b)
        _, outcome = self.taken(path, self.b, None, {'material/sand': 'keep', 'look/sand-wall': 'keep'})
        self.assertEqual(self.b.load('look', 'sand-wall')['name'], 'Mine')
        kept = self.b.load('look', 'sand-wall-2')
        self.assertEqual(kept['choices']['sides']['A']['surface']['material'], dict(asset='sand-2', revision=1))
        self.assertEqual(sorted((o['kind'], o['action']) for o in outcome), [('look', 'kept both'), ('material', 'kept both')])
        # (replace: the look's next revision, the one before kept)
        c = AssetStore(self.temp / 'c' / 'assets')
        save_look(c, 'sand-wall', name='Mine', choices=dict(plain=True))
        self.taken(path, c, None, {'look/sand-wall': 'replace'})
        self.assertEqual((c.load('look', 'sand-wall')['revision'], c.load('look', 'sand-wall')['name']), (2, 'Sand wall'))
        self.assertTrue(c.previous('look', 'sand-wall').is_file())

    def test_one_look_in_version_one_and_never_with_a_prefab(self):
        sf.save_material(self.a, 'sand')
        save_look(self.a, 'sand-wall')
        save_look(self.a, 'other', name='Other', choices=dict(plain=True))
        one = asset_bundles.look_content(self.a, 'sand-wall')
        two = asset_bundles.look_content(self.a, 'other')
        self.assertEqual(asset_bundles.of_look(self.a, 'sand-wall')[1]['bundleVersion'], 1)
        data, manifest = asset_bundles.write([one, two])
        self.assertEqual(manifest['bundleVersion'], 2)
        with mock.patch.object(asset_bundles, 'BUNDLE_VERSION', 1):
            with self.assertRaises(asset_bundles.BundleRefused) as caught:
                asset_bundles.read(self.bundle(data))
            self.assertEqual(caught.exception.extra['code'], 'bundle-newer')
        # A v1 manifest claiming several looks is malformed.
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = [(name, archive.read(name)) for name in archive.namelist() if name != 'bundle.json']
        data = asset_bundles.stored_zip(entries + [('bundle.json', json.dumps(dict(manifest, bundleVersion=1)).encode())])
        with self.assertRaises(asset_bundles.BundleRefused) as caught:
            asset_bundles.read(self.bundle(data))
        self.assertEqual(caught.exception.extra['code'], 'bundle-looks')
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        data, _ = asset_bundles.write([asset_bundles.model_content(self.a, 'crate'), one, dict(kind='prefab', id=PREFAB, document=dict(
            prefab_doc(), revision=1))])
        with self.assertRaises(asset_bundles.BundleRefused) as caught:
            asset_bundles.read(self.bundle(data))
        self.assertEqual(caught.exception.extra['code'], 'bundle-looks')
        with self.assertRaises(ProjectError):
            self.b.commit_many([], dict(store=PrefabStore(self.temp / 'p'), id=PREFAB, document=prefab_doc(), expected=0),
                               look=dict(id='x', record=self.a.load('look', 'other'), expected=0))

    def test_a_look_import_failing_or_stopped_part_way_is_all_or_nothing(self):
        sf.save_material(self.a, 'sand', colour=(200, 180, 120))
        save_look(self.a, 'sand-wall')
        path = self.bundle(asset_bundles.of_look(self.a, 'sand-wall')[0])
        sf.save_material(self.b, 'sand', colour=(20, 20, 20))
        before = library_of(self.b.root)
        for step in ('in-0', 'placed'):
            with self.subTest(step):
                def fail(name, at=step):
                    if name == at:
                        raise Fail('held open elsewhere')
                with self.assertRaises(ProjectError):
                    self.taken(path, self.b, None, {'material/sand': 'replace'}, boundary=fail)
                self.assertEqual(library_of(self.b.root), before)
        for step, whole in (('in-1', False), ('placed', False), ('committed', True)):
            with self.subTest(step):
                b = AssetStore(self.temp / ('b-' + step) / 'assets')
                sf.save_material(b, 'sand', colour=(20, 20, 20))

                def stop(name, at=step):
                    if name == at:
                        raise Kill(name)
                with self.assertRaises(Kill):
                    self.taken(path, b, None, {'material/sand': 'replace'}, boundary=stop)
                again = AssetStore(b.root)
                self.assertEqual([r['id'] for r in again.list('look')], ['sand-wall'] if whole else [])
                self.assertEqual(again.load('material', 'sand')['revision'], 2 if whole else 1)
                self.assertEqual(again.recovered[0]['state'], 'committed' if whole else 'restored')

    def two_looks(self):
        sf.save_material(self.a, 'sand', colour=(200, 180, 120))
        save_look(self.a, 'sand-wall')
        save_look(self.a, 'trimmed', name='Trimmed wall', choices=dict(choices(), fragments='larger'))
        selected = ['look/sand-wall', 'look/trimmed']
        contents = [asset_bundles.look_content(self.a, aid) for aid in ('sand-wall', 'trimmed')]
        contents.append(asset_bundles.material_content(self.a, 'sand'))
        data, manifest = asset_bundles.write(contents, selected=selected)
        self.assertEqual((manifest['bundleVersion'], manifest['selected']), (2, selected))
        self.assertEqual(asset_bundles.write(contents, selected=selected)[0], data)
        return data

    def test_a_pack_import_counts_and_remaps_both_looks_even_when_a_later_import_reuses_one(self):
        data = self.two_looks()
        sf.save_material(self.b, 'sand', colour=(20, 20, 20))
        save_look(self.b, 'trimmed', name='Original', choices=dict(plain=True))

        def take(answers):
            with mock.patch('editor_log.write'):
                token = asset_writes.receive(self.b, io.BytesIO(data), len(data), 'walls.zip',
                                             most=asset_exchange.IMPORT_BYTES)['upload']
                check = asset_exchange.check_bundle(self.b, self.cache, self.pb, None, token)
                self.assertTrue(check['ok'], check)
                return asset_exchange.import_bundle(self.b, self.pb, None, token, dict(
                    choices=answers, seen=asset_exchange.seen_of(check['plan'])))
        result = take({'material/sand': 'keep', 'look/trimmed': 'replace'})
        self.assertEqual(result['written'], 3)
        self.assertEqual(self.b.load('look', 'trimmed')['revision'], 2)
        self.assertEqual(json.loads(self.b.previous('look', 'trimmed').read_text(encoding='utf-8'))['name'], 'Original')
        for aid in ('sand-wall', 'trimmed'):
            self.assertEqual(saved_looks.assets_of(self.b.load('look', aid)['choices']), {'sand-2': [1]})
        before = library_of(self.b.root)
        self.assertEqual(take({})['written'], 0)
        self.assertEqual(library_of(self.b.root), before)
        self.b.delete('look', 'sand-wall')
        self.assertEqual(take({})['written'], 1)
        self.assertEqual(self.b.load('look', 'sand-wall')['name'], 'Sand wall')

    def test_two_looks_and_a_material_survive_failed_swaps_and_interrupted_replacement_together(self):
        path = self.bundle(self.two_looks())
        answers = {'material/sand': 'replace', 'look/trimmed': 'replace'}
        for error in (Fail, Kill):
            for step in ('journal', 'in-0', 'in-1', 'aside-2', 'in-2', 'placed', 'committed', 'kept'):
                if step in ('committed', 'kept') and error is Fail:
                    continue
                with self.subTest(error=error.__name__, step=step):
                    b = AssetStore(self.temp / error.__name__ / step / 'assets')
                    sf.save_material(b, 'sand', colour=(20, 20, 20))
                    save_look(b, 'trimmed', name='First', choices=dict(plain=True))
                    save_look(b, 'trimmed', name='Mine', expected=1, choices=dict(plain=True))
                    before = library_of(b.root)

                    def stop(name, at=step, exception=error):
                        if name == at:
                            raise exception(name)

                    with self.assertRaises(Kill if error is Kill else ProjectError):
                        self.taken(path, b, choices=answers, boundary=stop)
                    again = AssetStore(b.root)
                    again.recover()
                    if step in ('committed', 'kept'):
                        self.assertEqual(again.load('material', 'sand')['revision'], 2)
                        for aid in ('sand-wall', 'trimmed'):
                            self.assertEqual(saved_looks.assets_of(again.load('look', aid)['choices']), {'sand': [2]})
                        previous = again.previous('look', 'trimmed')
                        self.assertEqual(json.loads(previous.read_text(encoding='utf-8'))['name'], 'Mine')
                    else:
                        self.assertEqual(library_of(again.root), before)
                    self.assertEqual(list(again.state('journal').iterdir()), [])
                    self.assertEqual(list(again.state('staging').iterdir()), [])

    def test_a_stale_replacement_of_the_second_look_leaves_the_first_and_its_material_unwritten(self):
        checked = asset_bundles.read(self.bundle(self.two_looks()))
        save_look(self.b, 'trimmed', choices=dict(plain=True))
        plan = asset_exchange.plan(checked, self.b)
        items, prefab, _, looks = asset_exchange.resolve(checked, plan, self.b, None, {'look/trimmed': 'replace'},
                                                          asset_exchange.seen_of(plan))
        self.b.delete('look', 'trimmed')
        save_look(self.b, 'trimmed', name='A different wall', choices=dict(fragments='smaller'))
        before = library_of(self.b.root)
        error = self.refused(409, 'conflict', self.b.commit_many, items, prefab, look=looks)
        self.assertEqual((error.extra['kind'], error.extra['id']), ('look', 'trimmed'))
        self.assertEqual(library_of(self.b.root), before)
        self.assertEqual(list(self.b.state('staging').iterdir()), [])

    def test_a_journal_from_an_older_editor_can_still_identify_the_last_look_write(self):
        saved = save_look(self.b, 'plain', choices=dict(plain=True))
        after = dict(kind='look', root=str(self.b.root), id='plain', revision=1, digest=saved['digest'])
        journal = self.b.state('journal', 'many-legacy.json')

        def stop(name):
            if name == 'then':
                raise Kill(name)

        with self.assertRaises(Kill):
            publication.swap_many(journal, [], [self.b.root], stop, after=after, then=lambda: None)
        again = AssetStore(self.b.root)
        self.assertEqual(again.recover()[0]['state'], 'committed')
        self.assertEqual(again.load('look', 'plain')['name'], 'Sand wall')

    def test_a_prefab_with_walls_given_a_look_needs_nothing_of_the_look(self):
        sf.save_material(self.a, 'sand')
        save_look(self.a, 'sand-wall')
        look = self.a.load('look', 'sand-wall')
        wall = dict(kind='fracWall', version=5, wall=dict(free=1, x0=0, x1=192, y0=-8, y1=8, z0=-16, z1=256, tall='repeat',
                                                          openings=[], seed=4, look=dict(mesh=BAR_B, measure=1)))
        given, _ = saved_looks.applied(wall, look['choices'], least=None)
        doc = prefab_doc()
        piece = dict(doc['pieces'][0], actor=doc['pieces'][0]['actor'] + 'W', generated=given)
        doc['pieces'] = [piece]
        self.pa.save(PREFAB, doc, 0)
        data, manifest = asset_bundles.of_prefab(self.pa, self.a, PREFAB)
        self.assertEqual([(c['kind'], c['id']) for c in manifest['contents']], [('material', 'sand'), ('prefab', PREFAB)])
        self.assertNotIn(b'sand-wall', data)
        self.taken(self.bundle(data), self.b, self.pb)
        self.assertEqual(self.pb.load(PREFAB)['pieces'][0]['generated']['wall']['sides'], given['wall']['sides'])
        self.assertEqual(self.b.list('look'), [])


if __name__ == '__main__':
    unittest.main()
