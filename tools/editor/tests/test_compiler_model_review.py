"""The review's cases of a placed model in the compiler and an offline Build, each test under the known bug it holds
fixed: a model whose own box is a hundred thousand units a side compiles at once, its tile forecast refused with the
limit said in a note (KB-163); a model that asks for backs on a slot only another detail level draws compiles and
builds the level chosen (KB-173). Every model is made by the test."""
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import editor_fixtures as fx  # noqa: E402
import shared_fixtures as sf  # noqa: E402
import compiler  # noqa: E402
import asset_pins  # noqa: E402
from asset_store import AssetStore  # noqa: E402

PL = fx.PL
HUGE = dict(centre=[0, 0, 50000], size=[100000, 100000, 100000])


def placed(name, asset='crate', revision=1, hint='XComLevelActor_2', **extra):
    g = dict(kind='model', version=1, model=dict(asset=asset, revision=revision))
    rec = dict(id='m-' + name, actor=PL + name, location=[480.0, 480.0, 0.0], rotation=[0, 0, 0], generated=g,
               **{'from': fx.target(hint)}, components=[PL + hint + '.StaticMeshComponent_0'])
    rec.update(extra)
    return rec


def levels_model():
    """A crate at two levels of detail, Wood for level 0 and Sheet (double-sided) for level 1."""
    g = sf.Glb()
    wood, sheet = g.material('Wood'), g.material('Sheet', extra=dict(doubleSided=True))
    nodes = []
    for name, m, size in (('Crate_LOD0', wood, (1.0, 1.0, 1.0)), ('Crate_LOD1', sheet, (1.0, 0.9, 1.0))):
        pos, nrm, uv, idx = sf.box_arrays(size)
        nodes.append(g.node(g.mesh(pos, idx, nrm, uv, m), name=name))
    g.scene(nodes)
    return g.data()


class Review(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='model-review-'))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.store = AssetStore(self.root / 'assets')

    def compile(self, added):
        doc = fx.document(added=added)
        pins = asset_pins.capture(self.store, doc, self.root / ('pins%d' % len(list(self.root.iterdir()))))
        return compiler.compile_project(doc, fx.scene(), assets=pins), pins

    def saved(self, aid, **changes):
        record = self.store.load('model', aid)
        self.store.save('model', aid, dict(record, **changes), expected=record['revision'])
        return self.store.load('model', aid)['revision']

    def test_a_box_of_its_own_past_the_forecasts_bound_compiles_at_once_and_says_so(self):
        self.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        revision = self.saved('crate', collision=dict(mode='own', boxes=[HUGE]))
        start = time.perf_counter()
        (spec, report), _ = self.compile([placed('Crate_copy1', revision=revision)])
        self.assertLess(time.perf_counter() - start, 20.0)
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(fx.left_out(report), [])
        note = next(n for n in report['notes'] if n['code'] == 'limit-forecast-tiles')
        self.assertIn('Crate_copy1', note['message'])
        self.assertIn('131,072', note['message'])
        self.assertNotIn('cover-gap', fx.warned(report))

    def test_backs_on_a_slot_only_another_level_draws_compile_and_build(self):
        self.store.import_model(levels_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        record = self.store.load('model', 'crate')
        self.assertEqual(record['detail'], dict(level=0))
        slots = [dict(s, backs=s['name'] == 'Sheet') for s in record['slots']]
        revision = self.saved('crate', slots=slots)
        (spec, report), pins = self.compile([placed('Crate_copy1', revision=revision)])
        self.assertTrue(report['ok'], report['errors'])
        _, native = compiler.native_split(spec)
        gen = next(c['generated'] for c in native['copies'] if (c.get('generated') or {}).get('kind') == 'model')
        self.assertEqual([p['backs'] for p in gen['build']['slots']], [False, True])
        built = sf.built_offline(spec, pins, self.root / 'cache')
        self.assertEqual(len(built['meshes']), 1)


if __name__ == '__main__':
    unittest.main()
