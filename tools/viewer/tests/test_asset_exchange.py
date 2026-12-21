"""Passing the user's assets on (asset_reimport.py, asset_bundles.py, asset_exchange.py, AssetStore.reimport and
commit_many, publication.swap_many; the asset library plan, 4.2 and 5): a model reimported from a changed file keeping
what was set on it, a slot renamed (matched by its place) and one removed (named), a refused file and a stale revision
leaving the asset as it was, a reimport cut short settled whole; a model's bundle the same bytes for the same content and
holding nothing of the computer it was made on; a clean second library taking a prefab with its model, its mesh built
to the same bytes as the first library's; a conflict kept both ways, a replace, the same content reused; a bundle with a
path outside itself, a file larger than it may be, cut short, or whose digests differ, each refused whole with a reason
and a remedy; a multi-asset import failing between assets, or stopped there, leaving the library exactly as it was.
Every model is made by the test."""
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import shared_fixtures as sf  # noqa: E402
import asset_bundles  # noqa: E402
import asset_exchange  # noqa: E402
import asset_reimport  # noqa: E402
import asset_store  # noqa: E402
from asset_store import AssetStore  # noqa: E402
import prefabs  # noqa: E402
from prefabs import PrefabStore  # noqa: E402
from projects import ProjectError  # noqa: E402

PL = 'TheWorld.PersistentLevel.'
PREFAB = '0f8b2c4e-1d2a-4b6c-8e9f-123456789abc'


class Kill(BaseException):
    """A write stopped at one of its steps, as if the program ended there (nothing catches it)."""


class Fail(OSError):
    """A step of a write refused by the computer (a file held open elsewhere)."""


def slotted(names, size=(1.0, 1.0, 1.0)):
    """A .glb of one box a material, each material named."""
    g = sf.Glb()
    roots = []
    for k, name in enumerate(names):
        pos, nrm, uv, idx = sf.box_arrays(size)
        roots.append(g.node(g.mesh(pos, idx, nrm, uv, g.material(name)), name='Part%d' % k, translation=[k * 1.5, 0, 0]))
    g.scene(roots)
    return g.data()


def files_of(root):
    root = Path(root)
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob('*')) if p.is_file()} if root.exists() else {}


def library_of(root):
    """What a library holds that an import may change: its assets and their previous revisions, not its bookkeeping."""
    root = Path(root)
    return {k: v for k, v in files_of(root).items() if not k.startswith(('.workshop/uploads', '.workshop/journal', '.workshop/staging'))
            and not k.endswith('store.lock')}


def prefab_doc(asset='crate', revision=1, name='Yard', pid=PREFAB):
    return dict(schema=prefabs.SCHEMA, schemaVersion=prefabs.SCHEMA_VERSION, id=pid, name=name, floor=dict(tiles=[4, 4]),
                pieces=[{'actor': PL + 'Crate_copy1', 'from': dict(package='URB_Bar', level='base', actor=PL + 'Wall_1'),
                         'components': [PL + 'Wall_1.StaticMeshComponent_3'], 'location': [96, 48, 0], 'rotation': [0, 0, 0],
                         'prefab': None, 'partner': None,
                         'generated': dict(kind='model', version=1, model=dict(asset=asset, revision=revision))}],
                groups=[], buildings=[], donors=[], mission=None)


def bare(record):
    return {k: v for k, v in record.items() if k != 'files'}


class Exchange(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp(prefix='asset-exchange-'))
        self.addCleanup(shutil.rmtree, self.temp, ignore_errors=True)
        self.a = AssetStore(self.temp / 'a' / 'assets')
        self.pa = PrefabStore(self.temp / 'a' / 'prefabs')
        self.b = AssetStore(self.temp / 'b' / 'assets')
        self.pb = PrefabStore(self.temp / 'b' / 'prefabs')
        self.cache = self.temp / 'cache'

    def refused(self, status, code, call, *args, **kwargs):
        with self.assertRaises(ProjectError) as caught:
            call(*args, **kwargs)
        self.assertEqual((caught.exception.status, caught.exception.extra.get('code')), (status, code), caught.exception.message)
        return caught.exception

    def bundle(self, data, name='bundle.zip'):
        path = self.temp / name
        path.write_bytes(data)
        return path

    def taken(self, path, store, prefab_store=None, choices=None, boundary=None):
        """A bundle imported as the window does it: checked, judged, written as `choices` answer each conflict."""
        checked = asset_bundles.read(path)
        judged = asset_exchange.plan(checked, store, prefab_store)
        seen = asset_exchange.seen_of(judged)
        items, prefab, outcome, look = asset_exchange.resolve(checked, judged, store, prefab_store, choices or {}, seen)
        if items or prefab or look:
            store.commit_many(items, prefab, boundary, look=look)
        return judged, outcome


class Reimporting(Exchange):
    def set_on(self, aid, **changes):
        record = self.a.load('model', aid)
        record.update(changes)
        return self.a.save('model', aid, bare(record), expected=record['revision'])

    def test_a_changed_file_keeps_what_was_set_on_the_model(self):
        self.a.import_model(slotted(['Wood', 'Metal']), name='Crate', asset_id='crate', file_name='crate.glb')
        record = self.a.load('model', 'crate')
        slots = [dict(record['slots'][0], glow=2.5), dict(record['slots'][1], glow=4)]
        self.set_on('crate', size=2, pivot=[12, -6, 0], collision={'mode': 'boxes', 'cell': 12},
                    flags={'cover': False}, light={'density': 0.4}, slots=slots)
        new = slotted(['Wood', 'Metal'], size=(3.0, 1.0, 1.0))
        preview = asset_reimport.preview_of(self.a, self.cache, 'crate', new, file_name='crate v2.glb')
        self.assertEqual([(s['state'], s['name'], s['kept']) for s in preview['slots']],
                         [('kept', 'Wood', ['glow']), ('kept', 'Metal', ['glow'])])
        self.assertGreater(preview['after']['size'][0], preview['before']['size'][0])
        self.assertEqual(preview['revision'], 2)
        before = files_of(self.a.root / 'models' / 'crate')
        answer = self.a.reimport('crate', new, 2, file_name='crate v2.glb')
        self.assertEqual(answer['revision'], 3)
        got = self.a.load('model', 'crate')
        self.assertEqual((got['size'], got['pivot'], got['collision'], got['flags'], got['light']),
                         (2, [12, -6, 0], {'mode': 'boxes', 'cell': 12}, {'cover': False}, {'density': 0.4}))
        self.assertEqual([(s['name'], s.get('glow')) for s in got['slots']], [('Wood', 2.5), ('Metal', 4)])
        self.assertEqual(got['origin']['file'], 'crate v2.glb')
        self.assertEqual(self.a.read_file('model', 'crate', 'model.glb'), new)
        # (the revision before is kept whole, as any save keeps it)
        self.assertEqual(files_of(self.a.previous('model', 'crate')), before)

    def test_a_renamed_slot_is_matched_by_its_place_and_a_removed_one_named(self):
        self.a.import_model(slotted(['Wood', 'Metal', 'Rope']), name='Crate', asset_id='crate', file_name='crate.glb')
        record = self.a.load('model', 'crate')
        self.set_on('crate', slots=[dict(s, glow=k + 1.0) for k, s in enumerate(record['slots'])])
        new = slotted(['Wood', 'Steel'])
        preview = asset_reimport.preview_of(self.a, self.cache, 'crate', new)
        self.assertEqual([(s['state'], s['name'], s.get('was')) for s in preview['slots']],
                         [('kept', 'Wood', None), ('renamed', 'Steel', 'Metal'), ('removed', 'Rope', None)])
        self.assertEqual(preview['slots'][2]['lost'], ['glow'])
        self.assertTrue(any(n['code'] == 'slot-gone' and 'Rope' in n['words'] for n in preview['notes']))
        self.a.reimport('crate', new, 2)
        got = self.a.load('model', 'crate')
        self.assertEqual([(s['name'], s['source'], s.get('glow')) for s in got['slots']], [('Wood', 0, 1.0), ('Steel', 1, 2.0)])

    def test_a_slot_kept_by_name_moves_with_its_name_and_a_new_one_is_added(self):
        self.a.import_model(slotted(['Wood', 'Metal']), name='Crate', asset_id='crate', file_name='crate.glb')
        record = self.a.load('model', 'crate')
        self.set_on('crate', slots=[dict(record['slots'][0], glow=1.5), record['slots'][1]])
        self.a.reimport('crate', slotted(['Glass', 'Metal', 'Wood']), 2)
        got = self.a.load('model', 'crate')
        self.assertEqual([(s['name'], s['source'], s.get('glow')) for s in got['slots']],
                         [('Glass', 0, None), ('Metal', 1, None), ('Wood', 2, 1.5)])

    def test_a_refused_file_or_a_stale_revision_leaves_the_model_as_it_was(self):
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        before = library_of(self.a.root)
        refused = self.refused(422, 'skin', self.a.reimport, 'crate', sf.rigged_model(), 1)
        self.assertIn('Armature', refused.message)
        self.refused(409, 'conflict', self.a.reimport, 'crate', sf.box_model(size=(1, 1, 1)), 7)
        self.assertEqual(library_of(self.a.root), before)

    def test_a_reimport_cut_short_is_settled_whole(self):
        for step, revision in (('journal', 1), ('old-aside', 1), ('new-in-place', 2), ('committed', 2)):
            with self.subTest(step):
                root = self.temp / ('cut-' + step)
                store = AssetStore(root)
                store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
                first = files_of(root / 'models' / 'crate')
                new = sf.box_model(size=(1.0, 1.0, 1.0))

                def stop(name, at=step):
                    if name == at:
                        raise Kill(name)
                with self.assertRaises(Kill):
                    store.reimport('crate', new, 1, boundary=stop)
                again = AssetStore(root)
                self.assertEqual([(r['id'], r['revision']) for r in again.list()], [('crate', revision)])
                now = files_of(root / 'models' / 'crate')
                self.assertEqual(now if revision == 1 else now['model.glb'], first if revision == 1 else new)
                self.assertEqual(list((root / '.workshop' / 'journal').iterdir()), [])
                self.assertEqual(list((root / '.workshop' / 'staging').iterdir()), [])

    def test_the_preview_says_a_model_far_larger_or_standing_elsewhere_and_refuses_nothing(self):
        self.a.import_model(sf.box_model(size=(1.0, 1.0, 1.0)), name='Crate', asset_id='crate', file_name='crate.glb')
        far = sf.box_model(size=(6.0, 1.0, 6.0))
        preview = asset_reimport.preview_of(self.a, self.cache, 'crate', far)
        self.assertIn('larger', [n['code'] for n in preview['notes']])
        moved = sf.box_model(size=(1.0, 1.0, 1.0), translation=[4.0, 0.0, 0.0])
        preview = asset_reimport.preview_of(self.a, self.cache, 'crate', moved)
        self.assertIn('moved', [n['code'] for n in preview['notes']])
        self.assertEqual(self.a.reimport('crate', moved, 1)['revision'], 2)


class Bundles(Exchange):
    def test_a_models_bundle_is_the_same_bytes_for_the_same_content_and_holds_nothing_of_this_computer(self):
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb', licence='CC0',
                            credits='A maker')
        first, manifest = asset_bundles.of_model(self.a, 'crate')
        again, _ = asset_bundles.of_model(self.a, 'crate')
        self.assertEqual(first, again)
        with zipfile.ZipFile(io.BytesIO(first)) as z:
            names = z.namelist()
            self.assertEqual(names, sorted(names))
            self.assertEqual(names, ['README.txt', 'bundle.json', 'models/crate/asset.json', 'models/crate/model.glb'])
            self.assertTrue(all(i.compress_type == zipfile.ZIP_STORED and i.date_time == asset_bundles.DATE for i in z.infolist()))
            readme = z.read('README.txt').decode('utf-8')
        self.assertIn('licence: CC0', readme)
        self.assertNotIn(str(self.temp).encode('utf-8'), first)
        self.assertNotIn(str(self.temp.name).encode('utf-8'), first)
        row = manifest['contents'][0]
        self.assertEqual((manifest['schema'], manifest['bundleVersion'], row['kind'], row['id'], row['revision'], row['licence']),
                         (asset_bundles.SCHEMA, 1, 'model', 'crate', 1, 'CC0'))
        self.assertEqual(row['digest'], self.a.capture('model', 'crate')[2])
        self.assertEqual([f['role'] for f in row['files']], ['record', 'model'])
        # (a bundle of an agent's offer is made by the same writer: tools/mapmaking's asset_transfers.bundle_of)
        sys.path.insert(0, str(HERE.parents[1] / 'mapmaking'))
        import asset_transfers
        record, files, _ = self.a.capture('model', 'crate')
        self.assertEqual(asset_transfers.bundle_of(record, files)[:4], b'PK\x03\x04')

    def test_prefab_bundle_preserves_its_ground_paint(self):
        piece = json.loads(Path(__file__).with_name('surface_paint_cases.json').read_bytes())['piece']
        doc = prefab_doc()
        doc['pieces'].append(piece)
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        self.pa.save(PREFAB, doc, 0)
        data, _ = asset_bundles.of_prefab(self.pa, self.a, PREFAB)
        self.taken(self.bundle(data), self.b, self.pb)
        self.assertEqual(self.pb.load(PREFAB)['pieces'][1], piece)

    def test_a_clean_second_library_takes_a_prefab_with_its_model_and_builds_it_alike(self):
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        self.pa.save(PREFAB, prefab_doc(), 0)
        data, manifest = asset_bundles.of_prefab(self.pa, self.a, PREFAB)
        self.assertEqual([c['kind'] for c in manifest['contents']], ['model', 'prefab'])
        self.assertEqual(manifest['contents'][1]['uses'], [dict(kind='model', id='crate', revision=1)])
        judged, outcome = self.taken(self.bundle(data), self.b, self.pb)
        self.assertEqual([(r['id'], r['state']) for r in judged['models']] + [(judged['prefab']['id'], judged['prefab']['state'])],
                         [('crate', 'add'), (PREFAB, 'add')])
        self.assertEqual(self.b.capture('model', 'crate')[2], self.a.capture('model', 'crate')[2])
        self.assertEqual(self.pb.load(PREFAB)['pieces'][0]['generated']['model'], dict(asset='crate', revision=1))
        self.assertEqual(self.built(self.b, self.pb.load(PREFAB)), self.built(self.a, self.pa.load(PREFAB)))
        # (taken again: the same, nothing written)
        before = library_of(self.b.root)
        judged, _ = self.taken(self.bundle(data), self.b, self.pb)
        self.assertEqual([r['state'] for r in judged['models']] + [judged['prefab']['state']], ['same', 'same'])
        self.assertEqual(library_of(self.b.root), before)

    def built(self, store, document):
        """The built mesh of every model the prefab places, as the Build makes it from the library's pinned copy."""
        import asset_pins
        sys.path.insert(0, str(HERE.parents[1] / 'bake'))
        import made_model
        doc = dict(added=document['pieces'])
        pins = asset_pins.capture(store, doc, self.temp / ('pins-' + store.root.parent.name))
        pins.cache = self.temp / ('cache-' + store.root.parent.name)
        out = []
        for piece in document['pieces']:
            aid = piece['generated']['model']['asset']
            digest = pins.row('model', aid)['digest']
            key = made_model.variant_key(digest, (1.0, 1.0, 1.0), 'boxes', 0.2)
            made = made_model.build(pins.geometry(aid), (1.0, 1.0, 1.0), 0.2, 'boxes', key=key, cell=24)
            out.append(made['mesh'])
        return out

    def test_a_conflict_is_kept_both_ways(self):
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        self.pa.save(PREFAB, prefab_doc(), 0)
        data, _ = asset_bundles.of_prefab(self.pa, self.a, PREFAB)
        # the second library has another crate, and the prefab changed
        self.b.import_model(sf.box_model(size=(1.0, 1.0, 1.0)), name='Other crate', asset_id='crate', file_name='other.glb')
        self.pb.save(PREFAB, prefab_doc(name='Yard, mine'), 0)
        mine = library_of(self.b.root)
        path = self.bundle(data)
        judged = asset_exchange.plan(asset_bundles.read(path), self.b, self.pb)
        self.assertEqual([(r['state'], r['keepAs'], r['choices']) for r in judged['models']], [('conflict', 'crate-2', ['keep', 'replace'])])
        self.assertEqual((judged['prefab']['state'], judged['prefab']['choices']), ('conflict', ['keep', 'replace']))
        # nothing chosen: refused, naming each
        self.refused(400, 'choice', self.taken, path, self.b, self.pb)
        _, outcome = self.taken(path, self.b, self.pb, {'model/crate': 'keep', 'prefab/%s' % PREFAB: 'keep'})
        self.assertEqual({k: v for k, v in library_of(self.b.root).items() if k in mine}, mine)
        self.assertEqual(self.b.capture('model', 'crate-2')[2], self.a.capture('model', 'crate')[2])
        kept = [p for p in self.pb.list() if p['id'] != PREFAB]
        self.assertEqual(len(kept), 1)
        doc = self.pb.load(kept[0]['id'])
        self.assertEqual((doc['name'], doc['pieces'][0]['generated']['model']), ('Yard (imported)', dict(asset='crate-2', revision=1)))
        self.assertEqual(self.pb.load(PREFAB)['name'], 'Yard, mine')
        self.assertEqual([r['action'] for r in outcome], ['kept both', 'kept both'])

    def test_a_replace_is_the_next_revision_and_says_what_it_changes(self):
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        data, _ = asset_bundles.of_model(self.a, 'crate')
        self.b.import_model(sf.box_model(size=(1.0, 1.0, 1.0)), name='Other crate', asset_id='crate', file_name='other.glb')
        self.pb.save(PREFAB, prefab_doc(), 0)
        path = self.bundle(data)
        judged = asset_exchange.plan(asset_bundles.read(path), self.b, self.pb)
        self.assertEqual(judged['models'][0]['uses']['prefabs'], [dict(id=PREFAB, name='Yard', placements=1)])
        self.taken(path, self.b, self.pb, {'model/crate': 'replace'})
        got = self.b.load('model', 'crate')
        self.assertEqual((got['revision'], got['name']), (2, 'Crate'))
        self.assertEqual(self.b.capture('model', 'crate')[2], self.a.capture('model', 'crate')[2])
        self.assertTrue(files_of(self.b.previous('model', 'crate')))

    def test_a_larger_revision_number_replaces_nothing_and_the_same_content_is_reused(self):
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        for _ in range(3):
            record = self.a.load('model', 'crate')
            self.a.save('model', 'crate', dict(bare(record), tags=['t%d' % record['revision']]), expected=record['revision'])
        data, manifest = asset_bundles.of_model(self.a, 'crate')
        self.assertEqual(manifest['contents'][0]['revision'], 4)
        self.b.import_model(sf.box_model(size=(1, 1, 1)), name='Other', asset_id='crate', file_name='o.glb')
        judged = asset_exchange.plan(asset_bundles.read(self.bundle(data)), self.b)
        self.assertEqual(judged['models'][0]['state'], 'conflict')
        # (the same content under another id here: used, not written)
        c = AssetStore(self.temp / 'c' / 'assets')
        c.import_model(sf.box_model(), name='Crate', asset_id='box', file_name='crate.glb')
        self.pa.save(PREFAB, prefab_doc(revision=4), 0)
        data, _ = asset_bundles.of_prefab(self.pa, self.a, PREFAB)
        pc = PrefabStore(self.temp / 'c' / 'prefabs')
        judged, _ = self.taken(self.bundle(data), c, pc)
        self.assertEqual((judged['models'][0]['state'], judged['models'][0]['reuse']), ('reuse', 'box'))
        self.assertEqual([r['id'] for r in c.list('model')], ['box'])
        self.assertEqual(pc.load(PREFAB)['pieces'][0]['generated']['model'], dict(asset='box', revision=1))

    def test_a_prefab_without_its_models_names_them_as_missing(self):
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        self.pa.save(PREFAB, prefab_doc(), 0)
        data, manifest = asset_bundles.of_prefab(self.pa, self.a, PREFAB, with_models=False)
        self.assertEqual([c['kind'] for c in manifest['contents']], ['prefab'])
        self.assertEqual([m['id'] for m in manifest['missing']], ['crate'])
        judged = asset_exchange.plan(asset_bundles.read(self.bundle(data)), self.b, self.pb)
        self.assertEqual([m['id'] for m in judged['missing']], ['crate'])
        self.assertIn('missing boxes', judged['missing'][0]['words'])
        # (a model the first library lacks is named as missing too, and the export goes on)
        self.pa.save(PREFAB, prefab_doc(asset='gone'), 1)
        _, manifest = asset_bundles.of_prefab(self.pa, self.a, PREFAB)
        self.assertEqual([(m['id'], m['placements']) for m in manifest['missing']], [('gone', 1)])
        self.assertEqual(asset_exchange.missing_models(prefab_doc(asset='gone'), self.b.root), ['gone'])


ground_piece = sf.ground_piece


class Materials(Exchange):
    """Materials made from pictures in bundles (stage L4a): one exported alone the same bytes for the same content,
    carried by the model bound to it and by the prefab whose zones name it, judged as a model is, and on keep both its
    new id taken by the model's slot and the prefab's zone alike; a picture the reader refuses refuses the bundle."""

    def bound(self, store, material='sand'):
        store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        record = store.load('model', 'crate')
        slots = [dict(s, material=dict(asset=material, revision=1)) for s in record['slots']]
        store.save('model', 'crate', dict(bare(record), slots=slots), expected=1)

    def test_a_picture_named_only_by_paint_is_pinned_checked_and_remapped(self):
        import asset_pins
        import made_materials
        import surface_paint
        sf.save_material(self.a, 'sand', colour=(200, 180, 120))
        sf.save_material(self.b, 'sand', colour=(20, 20, 20))
        piece = ground_piece('sand')
        g = piece['generated']['ground']
        g.pop('materials')
        g['look'] = dict(mesh=surface_paint.ROCK_MESH, material=surface_paint.ROCK, measure=1)
        source = dict(asset='sand', revision=1)
        piece['surfacePaint'] = surface_paint.record(
            [dict(op='fill', layer='grass', clip=dict(bounds=[0, 0, 96, 96]))], material=surface_paint.ROCK,
            sources=dict(earth=source, leaves=source))
        doc = dict(prefab_doc(), pieces=[piece])
        self.assertEqual(made_materials.document_assets(doc), {'sand': [1]})
        pins = asset_pins.capture(self.a, doc, self.temp / 'pins')
        self.assertEqual(len(pins.rows), 1)
        self.assertEqual(asset_pins.changes(pins.table(), self.a), [])
        # A different store holds the same ID and revision, but different image bytes.
        self.assertTrue(asset_pins.changes(pins.table(), self.b))
        self.pa.save(PREFAB, doc, 0)
        data, manifest = asset_bundles.of_prefab(self.pa, self.a, PREFAB)
        self.assertEqual(sorted(c['kind'] for c in manifest['contents']), ['material', 'prefab'])
        incomplete, _ = asset_bundles.of_prefab(self.pa, self.a, PREFAB, with_models=False)
        empty = AssetStore(self.temp / 'c' / 'assets')
        result = asset_exchange.plan(asset_bundles.read(self.bundle(incomplete)), empty, self.pb)
        self.assertIn('paint material sand', result['missing'][0]['words'])
        self.taken(self.bundle(data), self.b, self.pb, {'material/sand': 'keep'})
        rebuilt = self.pb.load(PREFAB)['pieces'][0]
        self.assertEqual(list(made_materials.paint_sources(rebuilt)), [dict(asset='sand-2', revision=1)] * 2)
        self.assertEqual(list(made_materials.paint_sources(piece)), [source] * 2)

    def test_texture_paint_remaps_the_base_zone_and_palette_together(self):
        import baked_paint
        import surface_paint
        sf.save_material(self.a, 'sand', colour=(221, 190, 103))
        sf.save_material(self.b, 'sand', colour=(10, 20, 50))
        piece = ground_piece('sand')
        base = baked_paint.base_source(piece['generated'])
        wood = dict(game='TexLibrary_Floor.Materials.FloorWood_ADark')
        paint = surface_paint.record([dict(op='fill', layer='paint1', clip=dict(bounds=[0, 0, 96, 96]))])
        paint['surfaces'][0]['palette'] = baked_paint.texture_palette(
            base, [dict(id='base', source=base), dict(id='paint1', source=wood)])
        piece['surfacePaint'] = paint
        self.pa.save(PREFAB, dict(prefab_doc(), pieces=[piece]), 0)
        data, _ = asset_bundles.of_prefab(self.pa, self.a, PREFAB)
        self.taken(self.bundle(data), self.b, self.pb, {'material/sand': 'keep'})
        doc = self.pb.load(PREFAB)
        surface_paint.validate_document(doc)
        copy = doc['pieces'][0]
        new = baked_paint.base_source(copy['generated'])
        self.assertEqual(new, dict(asset='sand-2', revision=1))
        palette = copy['surfacePaint']['surfaces'][0]['palette']
        self.assertEqual(palette['material'], new)
        self.assertEqual([l['source'] for l in palette['layers']], [new, wood])

    def test_a_material_alone_travels_whole_and_the_same_bytes(self):
        sf.save_material(self.a, 'sand', name='Sand', surface='sand')
        data, manifest = asset_bundles.of_material(self.a, 'sand')
        self.assertEqual(data, asset_bundles.of_material(self.a, 'sand')[0])
        self.assertEqual([(c['kind'], c['id']) for c in manifest['contents']], [('material', 'sand')])
        self.assertEqual(sorted(f['path'] for f in manifest['contents'][0]['files']),
                         ['materials/sand/colour.png', 'materials/sand/material.json', 'materials/sand/normal.png'])
        self.assertNotIn(str(self.temp).encode(), data)
        checked = asset_bundles.read(self.bundle(data))
        self.assertEqual([m['id'] for m in checked['materials']], ['sand'])
        judged, outcome = self.taken(self.bundle(data), self.b)
        self.assertEqual([(r['id'], r['state']) for r in judged['materials']], [('sand', 'add')])
        self.assertEqual(self.b.capture('material', 'sand')[2], self.a.capture('material', 'sand')[2])
        self.assertEqual(outcome, [dict(kind='material', id='sand', source='sand', revision=1, action='add')])
        judged, _ = self.taken(self.bundle(data), self.b)
        self.assertEqual(judged['materials'][0]['state'], 'same')

    def test_a_model_and_a_prefab_carry_the_materials_they_name(self):
        sf.save_material(self.a, 'sand')
        self.bound(self.a)
        data, manifest = asset_bundles.of_model(self.a, 'crate')
        self.assertEqual([(c['kind'], c['id']) for c in manifest['contents']], [('model', 'crate'), ('material', 'sand')])
        judged, _ = self.taken(self.bundle(data), self.b)
        self.assertEqual([r['state'] for r in judged['models'] + judged['materials']], ['add', 'add'])
        self.assertEqual(judged['missing'], [])
        self.assertEqual(self.b.load('model', 'crate')['slots'][0]['material'], dict(asset='sand', revision=1))
        # a prefab: the material its zone names and its model's slot, once
        sf.save_material(self.a, 'dune')
        doc = prefab_doc()
        doc['pieces'].append(ground_piece('dune'))
        self.pa.save(PREFAB, doc, 0)
        data, manifest = asset_bundles.of_prefab(self.pa, self.a, PREFAB)
        self.assertEqual([(c['kind'], c['id']) for c in manifest['contents']],
                         [('model', 'crate'), ('material', 'dune'), ('material', 'sand'), ('prefab', PREFAB)])
        _, manifest = asset_bundles.of_prefab(self.pa, self.a, PREFAB, with_models=False)
        self.assertEqual([(m['kind'], m['id']) for m in manifest['missing']], [('model', 'crate'), ('material', 'dune')])
        # (a material the bundle does not carry is named, with what a Build then draws)
        judged = asset_exchange.plan(asset_bundles.read(self.bundle(manifest and asset_bundles.of_prefab(
            self.pa, self.a, PREFAB, with_models=False)[0])), AssetStore(self.temp / 'c' / 'assets'), self.pb)
        words = {m['id']: m['words'] for m in judged['missing'] if m['kind'] == 'material'}
        self.assertIn('look\'s own', words['dune'])

    def test_keep_both_points_the_slot_and_the_zone_at_the_new_id(self):
        sf.save_material(self.a, 'sand', colour=(200, 180, 120))
        self.bound(self.a)
        doc = prefab_doc()
        doc['pieces'].append(ground_piece('sand'))
        self.pa.save(PREFAB, doc, 0)
        data, _ = asset_bundles.of_prefab(self.pa, self.a, PREFAB)
        sf.save_material(self.b, 'sand', colour=(20, 20, 20))        # another material of that id here
        mine = self.b.capture('material', 'sand')[2]
        path = self.bundle(data)
        judged = asset_exchange.plan(asset_bundles.read(path), self.b, self.pb)
        self.assertEqual([(r['state'], r['keepAs']) for r in judged['materials']], [('conflict', 'sand-2')])
        self.refused(400, 'choice', self.taken, path, self.b, self.pb)
        _, outcome = self.taken(path, self.b, self.pb, {'material/sand': 'keep'})
        self.assertEqual(self.b.capture('material', 'sand')[2], mine)
        self.assertEqual(self.b.capture('material', 'sand-2')[2], self.a.capture('material', 'sand')[2])
        self.assertEqual(self.b.load('model', 'crate')['slots'][0]['material'], dict(asset='sand-2', revision=1))
        import made_materials
        zones = [made_materials.asset_of(e) for p in self.pb.load(PREFAB)['pieces'] if p['generated']['kind'] == 'ground'
                 for _, e in made_materials.named(p['generated'])]
        self.assertEqual(zones, [dict(asset='sand-2', revision=1)])
        self.assertEqual(sorted((o['kind'], o['action']) for o in outcome),
                         [('material', 'kept both'), ('model', 'add'), ('prefab', 'add')])
        # (replace: the next revision of the one here, the slot and the zone naming it)
        c, pc = AssetStore(self.temp / 'c' / 'assets'), PrefabStore(self.temp / 'c' / 'prefabs')
        sf.save_material(c, 'sand', colour=(20, 20, 20))
        self.taken(path, c, pc, {'material/sand': 'replace'})
        self.assertEqual(c.load('material', 'sand')['revision'], 2)
        self.assertEqual(c.load('model', 'crate')['slots'][0]['material'], dict(asset='sand', revision=2))

    def test_a_prefabs_breaking_model_comes_with_its_wreck_and_the_materials_both_name(self):
        # (stages B1 and L4a together: the wreck before its model, the materials their slots name with them, and
        # every reference right in a clean library, then on keep both)
        sf.save_material(self.a, 'sand', colour=(200, 180, 120))
        sf.save_material(self.a, 'soot', colour=(30, 30, 30))
        self.a.import_model(sf.box_model(size=(1.0, 1.0, 0.5)), name='Crate wreck', asset_id='crate-wreck',
                            file_name='wreck.glb')
        w = self.a.load('model', 'crate-wreck')
        self.a.save('model', 'crate-wreck', dict(bare(w), slots=[dict(s, material=dict(asset='soot', revision=1))
                                                                  for s in w['slots']]), expected=1)
        self.bound(self.a)
        crate = self.a.load('model', 'crate')
        self.a.save('model', 'crate', dict(bare(crate), breaks=dict(hitPoints=20, wreck=dict(asset='crate-wreck',
                                                                                             revision=2))), expected=2)
        self.pa.save(PREFAB, prefab_doc(revision=3), 0)
        data, manifest = asset_bundles.of_prefab(self.pa, self.a, PREFAB)
        self.assertEqual([(c['kind'], c['id']) for c in manifest['contents']],
                         [('model', 'crate-wreck'), ('model', 'crate'), ('material', 'sand'), ('material', 'soot'),
                          ('prefab', PREFAB)])
        self.assertEqual(manifest['missing'], [])
        path = self.bundle(data)
        judged, outcome = self.taken(path, self.b, self.pb)
        self.assertEqual(judged['missing'], [])
        self.assertEqual({r['id']: r['state'] for r in judged['models'] + judged['materials']},
                         {'crate-wreck': 'add', 'crate': 'add', 'sand': 'add', 'soot': 'add'})
        self.assertEqual([o['id'] for o in outcome], ['sand', 'soot', 'crate-wreck', 'crate', PREFAB])
        got = self.b.load('model', 'crate')
        self.assertEqual((got['breaks']['wreck'], got['slots'][0]['material']),
                         (dict(asset='crate-wreck', revision=1), dict(asset='sand', revision=1)))
        self.assertEqual(self.b.load('model', 'crate-wreck')['slots'][0]['material'], dict(asset='soot', revision=1))
        self.assertEqual(self.pb.load(PREFAB)['pieces'][0]['generated']['model'], dict(asset='crate', revision=1))
        judged, _ = self.taken(path, self.b, self.pb)
        self.assertEqual({r['state'] for r in judged['models'] + judged['materials'] + [judged['prefab']]}, {'same'})
        # (keep both, a library holding another wreck and another soot of those ids: the model's wreck and the wreck's
        # slot point at the new ids)
        c, pc = AssetStore(self.temp / 'c' / 'assets'), PrefabStore(self.temp / 'c' / 'prefabs')
        sf.save_material(c, 'soot', colour=(240, 10, 10))
        c.import_model(sf.box_model(size=(3.0, 3.0, 3.0)), name='Other', asset_id='crate-wreck', file_name='o.glb')
        self.taken(path, c, pc, {'material/soot': 'keep', 'model/crate-wreck': 'keep'})
        got = c.load('model', 'crate')
        self.assertEqual((got['breaks']['wreck'], got['slots'][0]['material']),
                         (dict(asset='crate-wreck-2', revision=1), dict(asset='sand', revision=1)))
        self.assertEqual(c.load('model', 'crate-wreck-2')['slots'][0]['material'], dict(asset='soot-2', revision=1))
        self.assertEqual(c.load('model', 'crate-wreck')['name'], 'Other')

    def test_a_picture_the_reader_refuses_refuses_the_bundle(self):
        sf.save_material(self.a, 'sand')
        good, manifest = asset_bundles.of_material(self.a, 'sand')
        bad = b'GIF89a' + b'\0' * 64
        with zipfile.ZipFile(io.BytesIO(good)) as z:
            entries = [(i.filename, z.read(i)) for i in z.infolist() if i.filename != 'bundle.json']
        manifest = json.loads(json.dumps(manifest))
        record = json.loads(dict(entries)['materials/sand/material.json'])
        record['files']['colour.png'].update(bytes=len(bad), sha256=hashlib.sha256(bad).hexdigest())
        text = asset_bundles.record_bytes(record)
        for f in manifest['contents'][0]['files']:
            if f['path'].endswith('colour.png'):
                f.update(bytes=len(bad), sha256=hashlib.sha256(bad).hexdigest())
            if f['path'].endswith('material.json'):
                f.update(bytes=len(text), sha256=hashlib.sha256(text).hexdigest())
        entries = [(n, bad if n.endswith('colour.png') else text if n.endswith('material.json') else d) for n, d in entries]
        out = io.BytesIO()
        with zipfile.ZipFile(out, 'w') as z:
            for name, data in entries + [('bundle.json', json.dumps(manifest).encode('utf-8'))]:
                z.writestr(name, data)
        before = library_of(self.b.root)
        with self.assertRaises(asset_bundles.BundleRefused) as caught:
            asset_bundles.read(self.bundle(out.getvalue()))
        self.assertEqual(caught.exception.extra['code'], 'picture-kind', caught.exception.message)
        self.assertIn('colour.png', caught.exception.message)
        self.assertEqual(library_of(self.b.root), before)


class Refusals(Exchange):
    def setUp(self):
        super().setUp()
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        self.good, self.manifest = asset_bundles.of_model(self.a, 'crate')

    def entries(self, data=None):
        with zipfile.ZipFile(io.BytesIO(data or self.good)) as z:
            return [(i.filename, z.read(i)) for i in z.infolist()]

    def remade(self, change):
        """The good bundle with its manifest and entries as `change(manifest, entries)` leaves them."""
        manifest = json.loads(json.dumps(self.manifest))
        entries = [e for e in self.entries() if e[0] != 'bundle.json']
        entries = change(manifest, entries) or entries
        out = io.BytesIO()
        with zipfile.ZipFile(out, 'w') as z:
            for name, data in entries + [('bundle.json', json.dumps(manifest).encode('utf-8'))]:
                z.writestr(name, data)
        return out.getvalue()

    def assert_refused(self, data, code):
        before = library_of(self.b.root)
        with self.assertRaises(asset_bundles.BundleRefused) as caught:
            asset_bundles.read(self.bundle(data))
        error = caught.exception
        self.assertEqual((error.status, error.extra['code']), (422, code), error.message)
        self.assertTrue(error.extra.get('remedy'))
        self.assertTrue(error.message.startswith('This bundle can\'t be imported: '))
        self.assertEqual(library_of(self.b.root), before)
        return error

    def test_a_path_outside_the_bundle_is_refused(self):
        def outside(manifest, entries):
            f = manifest['contents'][0]['files'][1]
            data = dict(entries)[f['path']]
            f['path'] = 'models/crate/../../../escaped.glb'
            return [e for e in entries if e[0] != 'models/crate/model.glb'] + [(f['path'], data)]
        error = self.assert_refused(self.remade(outside), 'bundle-name')
        self.assertIn('escaped.glb', error.message)
        # (an entry the manifest does not name: refused as well, whatever its name)
        self.assert_refused(self.remade(lambda m, e: e + [('C:/Windows/evil.dll', b'x')]), 'bundle-undeclared')
        self.assertFalse((self.temp / 'escaped.glb').exists())

    def test_a_file_larger_than_it_may_be_is_refused_before_it_is_read(self):
        with mock.patch.object(asset_bundles.model_file, 'FILE_BYTES', 1000):
            self.assert_refused(self.good, 'bundle-manifest')

        def lying(manifest, entries):
            # (an entry larger than the manifest says: stopped as soon as it passes it)
            for f in manifest['contents'][0]['files']:
                if f['path'].endswith('model.glb'):
                    f['bytes'] = 10
            return None
        self.assert_refused(self.remade(lying), 'bundle-size')
        with mock.patch.object(asset_bundles, 'EXPANDED', 100):
            self.assert_refused(self.good, 'bundle-size')

    def test_a_bundle_cut_short_is_refused(self):
        error = self.assert_refused(self.good[:len(self.good) // 2], 'bundle-zip')
        self.assertIn('again', error.extra['remedy'])

    def test_a_pack_with_duplicate_assets_a_missing_record_or_a_damaged_manifest_is_refused(self):
        def duplicate(manifest, entries):
            manifest['selected'] = ['model/crate']
            manifest['contents'].append(manifest['contents'][0])
        self.assert_refused(self.remade(duplicate), 'bundle-twice')

        def missing(manifest, entries):
            manifest['selected'] = ['model/crate']
            files = manifest['contents'][0]['files']
            files[:] = [f for f in files if f['path'] != 'models/crate/asset.json']
            return [e for e in entries if e[0] != 'models/crate/asset.json']
        self.assert_refused(self.remade(missing), 'bundle-lacks')

        # Change the manifest bytes without updating the ZIP entry's CRC.
        damaged = self.good.replace(b'"bundleVersion": 1', b'"bundleVersion": 2')
        self.assertNotEqual(damaged, self.good)
        self.assert_refused(damaged, 'bundle-zip')

    def test_a_manifest_whose_digests_differ_is_refused(self):
        def other(manifest, entries):
            return [(n, (d[:-1] + bytes([d[-1] ^ 1])) if n.endswith('model.glb') else d) for n, d in entries]
        self.assert_refused(self.remade(other), 'bundle-digest')

        def digest(manifest, entries):
            manifest['contents'][0]['digest'] = '0' * 64
        self.assert_refused(self.remade(digest), 'bundle-digest')

    def test_an_unknown_kind_a_newer_bundle_and_no_manifest_are_refused_by_name(self):
        def kind(manifest, entries):
            manifest['contents'][0]['kind'] = 'sound'
        self.assertIn("'sound'", self.assert_refused(self.remade(kind), 'bundle-kind').message)

        def newer(manifest, entries):
            manifest['bundleVersion'] = 9
        self.assertIn('Update', self.assert_refused(self.remade(newer), 'bundle-newer').extra['remedy'])
        out = io.BytesIO()
        with zipfile.ZipFile(out, 'w') as z:
            z.writestr('model.glb', sf.box_model())
        self.assert_refused(out.getvalue(), 'bundle-manifest')


class AllOrNone(Exchange):
    def two_models_and_a_prefab(self):
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        self.a.import_model(sf.box_model(size=(1, 1, 1)), name='Post', asset_id='post', file_name='post.glb')
        doc = prefab_doc()
        doc['pieces'].append(dict(doc['pieces'][0], actor=PL + 'Post_copy2',
                                  generated=dict(kind='model', version=1, model=dict(asset='post', revision=1))))
        self.pa.save(PREFAB, doc, 0)
        return self.bundle(asset_bundles.of_prefab(self.pa, self.a, PREFAB)[0])

    def test_an_import_failing_between_assets_leaves_the_library_exactly_as_it_was(self):
        path = self.two_models_and_a_prefab()
        self.b.import_model(sf.box_model(size=(3, 1, 1)), name='Mine', asset_id='crate', file_name='m.glb')
        before, prefabs_before = library_of(self.b.root), files_of(self.pb.root)
        for step in ('in-0', 'aside-0', 'in-1', 'placed'):
            with self.subTest(step):
                def fail(name, at=step):
                    if name == at:
                        raise Fail('held open elsewhere')
                with self.assertRaises(ProjectError):
                    self.taken(path, self.b, self.pb, {'model/crate': 'replace'}, boundary=fail)
                self.assertEqual(library_of(self.b.root), before)
                self.assertEqual(files_of(self.pb.root), prefabs_before)
                self.assertEqual(list((self.b.root / '.workshop' / 'journal').iterdir()), [])
        # (the prefab refused by its own store, the last write: every asset rolled back too)
        with mock.patch.object(PrefabStore, 'save', side_effect=ProjectError(409, 'refused', code='conflict')):
            self.refused(409, 'conflict', self.taken, path, self.b, self.pb, {'model/crate': 'replace'})
        self.assertEqual(library_of(self.b.root), before)

    def test_an_import_stopped_part_way_is_settled_whole_by_the_next_recovery(self):
        path = self.two_models_and_a_prefab()
        for step, whole in (('journal', False), ('in-0', False), ('aside-1', False), ('in-1', False), ('placed', False),
                            ('then', True), ('committed', True)):
            with self.subTest(step):
                b = AssetStore(self.temp / ('b-' + step) / 'assets')
                pb = PrefabStore(self.temp / ('b-' + step) / 'prefabs')
                b.import_model(sf.box_model(size=(3, 1, 1)), name='Mine', asset_id='post', file_name='m.glb')
                before = library_of(b.root)

                def stop(name, at=step):
                    if name == at:
                        raise Kill(name)
                with self.assertRaises(Kill):
                    self.taken(path, b, pb, {'model/post': 'replace'}, boundary=stop)
                again = AssetStore(b.root)
                rows = [(r['id'], r['revision']) for r in again.list('model')]
                if whole:
                    self.assertEqual(rows, [('crate', 1), ('post', 2)])
                    self.assertEqual(pb.load(PREFAB)['revision'], 1)
                    self.assertEqual(again.recovered[0]['state'], 'committed')
                else:
                    self.assertEqual(rows, [('post', 1)])
                    self.assertEqual(library_of(b.root), before)
                    self.assertEqual(pb.list(), [])
                    self.assertEqual(again.recovered[0]['state'], 'restored')
                self.assertEqual(list((b.root / '.workshop' / 'journal').iterdir()), [])
                self.assertEqual(list((b.root / '.workshop' / 'staging').iterdir()), [])

    def test_the_library_changed_since_the_check_is_said_and_nothing_written(self):
        path = self.two_models_and_a_prefab()
        checked = asset_bundles.read(path)
        judged = asset_exchange.plan(checked, self.b, self.pb)
        seen = {r['key']: dict(state=r['state'], revision=None) for r in judged['models'] + [judged['prefab']]}
        self.b.import_model(sf.box_model(size=(3, 1, 1)), name='Mine', asset_id='post', file_name='m.glb')
        judged = asset_exchange.plan(checked, self.b, self.pb)
        error = self.refused(409, 'changed', asset_exchange.resolve, checked, judged, self.b, self.pb, {}, seen)
        self.assertEqual(error.extra['plan']['models'][1]['state'], 'conflict')


if __name__ == '__main__':
    unittest.main()
