"""Existing users' documents (the asset library plan, 4.2 and 17.4; stage M5): a project of schema 22 and 23 and a prefab
of schema 10 and 11, written as the editors that wrote those schemas wrote them (the store's own file form, every
field of theirs, none of the later ones), open in this editor as they are (the file not written, the record read the
one written), save as the schemas of now with nothing else of theirs changed, and compile and build the same before
and after the save. The wall texture correction below is the only difference from the older editors.

Their pieces: a free wall in another map's look (URB_Slaughterhouse's, on URB_Bar) with a face showing a side of the
Bar's own look and a doorway, a slab in an older look by id, a ground block, a made shape whose skin names a game
material by its path (a skin as the made shells plan wrote it), a base piece's durability, and (schema 23 and 11) a
placed model. OLDER holds the compile record and geometry of each made piece and model, worked
out by the same steps on the tools of the editors that wrote them (the 22 and 10 of the main line at 5fd5115a, the 23
and 11 of the asset library at 098cac09, the last before schema 24), and equal there for every piece both have.
The wall mesh now matches main at c03a40d1. A separate check reproduces the earlier bytes by restoring only
the first texture coordinates of the face using the scaled material. A
model's mesh is compared without its GUID: it is made from its variant's key, which made_model.MESH_VERSION names, and
that was raised to 3 since (its bounds hold its collision solids, F-694), so a Build names the same mesh anew.

What the recorded build inputs (tools/editor/tests/build_outputs.py, a tool run on a stage's base and head with the
install) cover already: a Build's every file and record, byte for byte, of sixteen projects made by today's example
generators at the schema of now, made walls (one free form with faces) among them. What they miss and this holds: a
document an older editor wrote, opened and saved here; a prefab of an older schema; a made wall in another map's look;
a made shape; a base piece's durability; a placed model."""
import copy
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import shared_fixtures as sf  # noqa: E402
import asset_pins  # noqa: E402
import compiler  # noqa: E402
import prefabs  # noqa: E402
import projects  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from prefabs import PrefabStore  # noqa: E402
from projects import ProjectStore  # noqa: E402

PL = 'TheWorld.PersistentLevel.'
PROJECT = '5005037f-f7ac-4287-97f6-d1cab95360f9'
PREFAB = '0f8b2c4e-1d2a-4b6c-8e9f-123456789abc'
BAR_A = 'URB_Bar_FRAC.Meshes.URB_BarIntWallA_FRACTURED'
FOREIGN = 'URB_Slaughterhouse_FRAC.Meshes.SLHPlantWallINTA_FRACTURED'
SKIN = dict(look=dict(mesh='Pkg.Donor', material='Pkg.Materials.Hull'), map=dict(mode='run', repeat=256))
VAULT = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [480, 0, 0]]),
             profile=dict(closed=False, points=[[200, 0], [200, 150, dict(arc=0.41421356)], [-200, 150], [-200, 0]]))
# The original wall and the corrected build of the same numbers (see the module's notes).
WALL_BEFORE_ALIGNMENT = '21c3f38d6ffd20be63b917cbece41f445b82a86b52e6a0d9407c12547dd0cc08'
OLDER = {
    'Wall_copy1': dict(record='06f8b43f70a817733a97a15c6824a71a71e7fdb46edb05bd57fa425d5e062fc2',
                       mesh='f5e0805a79bd5931434cba996922d9c150ce01d71572c7d7398825158d284d71',
                       solids='23da8535df1d86c2eeaa9f3d6250c15a2b6ea7af505948b07e8c60a5c26b14d9'),
    'Slab_copy2': dict(record='8814ec75425e0636e24e6417771d116f362add6533fdcd31effaa8e53f12c723',
                       mesh='0aca6ed5ca5af4bbb38837a79cc450ca1d2cf4f6518747adfdd2456ac1281514',
                       solids='33ab8c2d32525f87b11a110c1e13b5357dc76a02166ce85eef53bb5967a72120'),
    'Ground_copy3': dict(record='3650754278d7205326f163e0e05a1119b7dfebb7d36ec4bbcb185b0819d70b70',
                         mesh='bd2d11bd311a86236acb65744a2b97a59a92af99b912a41342470cab96f06668',
                         solids='e2bff46fd23a88ad49b577bea458fe83c435c54002553ce60957eb253f2de515'),
    'Shape_copy4': dict(record='423d804cbb1c735dc3716f1ef1f3b4c87d5a9bc466d5b5a6e30438a211cd86f6',
                        mesh='ad1552b83e5a1e0bbc9ec3d6d710b584fcee0c6c12bf21fd641b9f2325046fe8',
                        solids='7b396c6ed91ec3a17f036c83c979437046ae1e0337adc3b9fc5a1ea094408880'),
    'Kiosk_copy5': dict(record='be37adb8625de033e2959a034722770543d7e6df53f60e309289273d320dfcea',
                        mesh='e189a58e984bb658652d5a0057cf8982742974a79e26a737a09515a6c7c5c2d0',
                        solids='d118ace8f87df77da094f91e53b174363b8b5e31f3ad4f99c9c5e83340e85f9b'),
}


def pieces(model):
    """The pieces an older editor wrote (the module's notes); with the placed model where `model`."""
    wall = dict(kind='fracWall', version=5, wall=dict(free=1, x0=0.0, x1=384.0, y0=-8.0, y1=8.0, z0=-16.0, z1=384.0,
                                                      tall='repeat', openings=[dict(x0=96.0, x1=192.0, z0=0.0, z1=200.0)],
                                                      seed=2, look=dict(mesh=FOREIGN, measure=1),
                                                      sides=dict(B=dict(look=dict(mesh=BAR_A, measure=1), side='A'))))
    slab = dict(kind='fracSlab', version=1, slab=dict(x0=0.0, x1=384.0, y0=0.0, y1=288.0, seed=4, holes=[], look='floor'))
    block = dict(kind='ground', version=1, ground=dict(shape='block', x0=0.0, x1=192.0, y0=0.0, y1=96.0, height=64.0))
    shell = dict(kind='shell', version=1, shell=dict(skins=[SKIN], parts=[VAULT]))
    made = [(wall, 'Wall_copy1', 'XComFracLevelActor_11'), (slab, 'Slab_copy2', 'XComFracLevelActor_11'),
            (block, 'Ground_copy3', 'XComLevelActor_2'), (shell, 'Shape_copy4', 'XComLevelActor_1')]
    out = [dict(id='00000000-0000-4000-8000-%012d' % (k + 1), actor=PL + name, generated=g,
                **{'from': dict(package='URB_Bar', level='base', actor=PL + donor)},
                components=[PL + donor + '.StaticMeshComponent_0'], location=[480.0 + 600.0 * k, 480.0, 0.0], rotation=[0, 0, 0])
           for k, (g, name, donor) in enumerate(made)]
    if model:
        out.append(dict(id='00000000-0000-4000-8000-%012d' % 9, actor=PL + 'Kiosk_copy5',
                        generated=dict(kind='model', version=1, model=dict(asset='kiosk', revision=1)),
                        **{'from': dict(package='URB_Bar', level='base', actor=PL + 'XComLevelActor_1')},
                        components=[PL + 'XComLevelActor_1.StaticMeshComponent_0'], location=[3480.0, 480.0, 0.0],
                        rotation=[0, 16384, 0]))
    return out


def project(version):
    """A project as the editor of schema `version` (22 or 23) saved it."""
    return dict(schema=projects.SCHEMA, schemaVersion=version, id=PROJECT, name='Bar remix', mode='edit', revision=3,
                created='2026-12-10T09:00:00Z', savedAt='2026-12-12T10:00:00Z',
                source=dict(map='URB_Bar', package='URB_Bar.upk', sha256='a' * 64, exporterVersion=12),
                output=dict(shipAs='URB_Bar_BarRemix_5005', patch='patch_urb_bar_barremix_5005'),
                overrides=[dict(actor=PL + 'XComDestructibleActor_4', durability=40)],
                added=pieces(version >= 23), nextSerial=9)


def prefab(version):
    """A prefab as the editor of schema `version` (10 or 11) saved it."""
    return dict(schema=prefabs.SCHEMA, schemaVersion=version, id=PREFAB, name='Bar corner', revision=3,
                created='2026-12-10T09:00:00Z', savedAt='2026-12-12T10:00:00Z', floor=dict(tiles=[40, 8]),
                pieces=[dict(p, prefab=None, partner=None) for p in pieces(version >= 11)], groups=[], buildings=[],
                donors=[], mission=None)


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


def written(folder, doc):
    """The document's file as the store writes it (projects.py _write: indent 1, a newline), under `folder`."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / ('%s.json' % doc['name'])
    path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
    return path


class OlderDocuments(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='older-documents-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.assets = AssetStore(self.root / 'assets')
        self.assets.import_model(sf.box_model(size=(1.0, 2.5, 1.0)), name='Kiosk', asset_id='kiosk', file_name='kiosk.glb')

    def numbers(self, doc, added=None):
        """Each made piece's and model's compile record and geometry (OLDER's form) for `doc` (a project; a prefab's
        pieces as its added records, `added`)."""
        import frac_slab
        import frac_wall
        import gen_mesh
        import ground
        import looks
        import made_shell
        import model_writer
        doc = sf.compile_document(pieces=added) if added is not None else doc
        pins = asset_pins.capture(self.assets, doc, self.root / ('pins-%s' % sha(json.dumps(doc, sort_keys=True))[:8]))
        spec, report = compiler.compile_project(doc, sf.compile_scene(), assets=pins)
        self.assertTrue(report['ok'], report['errors'])
        _, native = compiler.native_split(spec)
        out, models = {}, None
        for c in native['copies']:
            g = c.get('generated')
            if not g:
                continue
            kind = g['kind']
            if kind == 'model':
                if models is None:
                    models = model_writer.Models(pins)
                    models.donor_mesh = None
                mesh, _ = models.mesh(g)
            elif kind == 'shell':
                mesh = made_shell.build(g['shell'])
            else:
                gen = looks.resolved(g)
                mesh = (frac_wall.build(gen['wall']) if kind == 'fracWall' else frac_slab.build(gen['slab'])
                        if kind == 'fracSlab' else ground.build(gen['ground'], None))
            m = dict(mesh['mesh'], bodySetup=0, tail=dict(mesh['mesh']['tail'], guid=bytes(16)))
            out[c.get('label') or c.get('actor')] = dict(record=sha(json.dumps({k: v for k, v in g.items() if k != 'build'}, sort_keys=True)),
                                                         mesh=sha(gen_mesh.write(m, 0)), solids=sha(repr(mesh.get('solids'))))
        return out, spec

    def opened_and_saved(self, store_of, doc, key, now):
        """The document written as its editor wrote it, opened, saved and opened again: (opened, saved)."""
        folder = self.root / ('docs-%d' % doc['schemaVersion'])
        path = written(folder, doc)
        before = path.read_bytes()
        store = store_of(folder)
        opened = store.load(doc['id'])
        self.assertEqual(opened, doc, 'read as it was written')
        self.assertEqual(path.read_bytes(), before, 'opening writes nothing')
        # (saved as the page saves it: its document with the schema of now, document_session.js and prefabs.js)
        answer = store.save(doc['id'], dict(copy.deepcopy(opened), schemaVersion=now), doc['revision'])
        self.assertEqual(answer['revision'], doc['revision'] + 1)
        saved = store_of(folder).load(doc['id'])
        self.assertEqual(saved['schemaVersion'], now)
        same = ('schemaVersion', 'revision', 'savedAt')
        self.assertEqual({k: v for k, v in saved.items() if k not in same}, {k: v for k, v in doc.items() if k not in same},
                         'nothing else of it changed')
        self.assertEqual(saved[key], doc[key])
        return opened, saved

    def check_project(self, version):
        doc = project(version)
        opened, saved = self.opened_and_saved(ProjectStore, doc, 'added', projects.SCHEMA_VERSION)
        before, spec = self.numbers(opened)
        after, spec_after = self.numbers(saved)
        self.assertEqual(after, before, 'built the same after the save')
        self.assertEqual(json.dumps(compiler.native_split(spec_after)[1], sort_keys=True, default=str),
                         json.dumps(compiler.native_split(spec)[1], sort_keys=True, default=str))
        self.assertEqual(before, {label: OLDER[label] for label in before}, 'older document build changed')
        self.assertEqual(sorted(before), sorted(k for k in OLDER if version >= 23 or not k.startswith('Kiosk')))
        # (the base piece's durability, as it was)
        self.assertEqual([o.get('durability') for o in saved['overrides']], [40])

    def check_prefab(self, version):
        doc = prefab(version)
        opened, saved = self.opened_and_saved(PrefabStore, doc, 'pieces', prefabs.SCHEMA_VERSION)
        strip = lambda p: [{k: v for k, v in x.items() if k not in ('id', 'prefab', 'partner')} for x in p]  # noqa: E731
        before, _ = self.numbers(None, strip(opened['pieces']))
        after, _ = self.numbers(None, strip(saved['pieces']))
        self.assertEqual(after, before)
        self.assertEqual(before, {label: OLDER[label] for label in before})
        self.assertEqual(len(before), 5 if version >= 11 else 4)

    def test_only_the_scaled_materials_first_uv_changed_since_schema_22(self):
        import frac_wall
        import free_form
        import gen_mesh
        import looks
        _, spec = self.numbers(project(22))
        wall, = [looks.resolved(c['generated'])['wall'] for c in compiler.native_split(spec)[1]['copies']
                 if (c.get('generated') or {}).get('kind') == 'fracWall']
        self.assertEqual(frac_wall.shaped(wall)['uvPeriods'], {'6': 4})
        mesh = frac_wall.build(wall)['mesh']
        lod = mesh['lods'][0]
        section, = [s for s in lod['sections'] if s['slot'] == 6]
        start = section['first']
        _, indices = lod['indices']
        allowed = set(indices[start:start + section['triangles'] * 3])
        # Before the alignment fix all slots used a one-unit repeat, including this four-unit one.
        held = free_form.held
        with patch.object(free_form, 'held', lambda uv, what, period=1: held(uv, what)):
            old = frac_wall.build(wall)['mesh']['lods'][0]['vertices']
        changed = {i for i, v in enumerate(lod['vertices']) if v[2][0] != old[i][2][0]}
        self.assertTrue(changed and changed <= allowed, changed - allowed)
        for i in changed:
            lod['vertices'][i][2][0] = old[i][2][0]
        restored = dict(mesh, bodySetup=0, tail=dict(mesh['tail'], guid=bytes(16)))
        self.assertEqual(sha(gen_mesh.write(restored, 0)), WALL_BEFORE_ALIGNMENT)

    def test_a_project_of_schema_22(self):
        self.check_project(22)

    def test_a_project_of_schema_23(self):
        self.check_project(23)

    def test_a_prefab_of_schema_10(self):
        self.check_prefab(10)

    def test_a_prefab_of_schema_11(self):
        self.check_prefab(11)


if __name__ == '__main__':
    unittest.main()
