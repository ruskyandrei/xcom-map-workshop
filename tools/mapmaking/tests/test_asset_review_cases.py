"""The review's cases of reading a model through mapmaker, each test under the known bug it holds fixed: a box of a
model's own a hundred thousand units a side is saved, asset set and asset show answer at once with its tile forecast
refused and the limit said, and the project check skips the placement's forecast saying why (KB-163); a cube drawn in
a material a face gives one hull for its node (KB-169); a cut-out cut at zero imports, and one cut below zero is
refused saying why (KB-174). Every model and file is made by the test; the user's own asset library is never read or
written."""
import io
import json
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path

import mapmaking_fixtures as fx
import spine_fixtures as spf
from mapmaking_fixtures import Glb, box_model
import mapmaker

HUGE = {'box': [-50000, 50000, -50000, 50000, 0, 100000]}


def main_json(*argv):
    out, real = io.StringIO(), sys.stdout
    sys.stdout = out
    try:
        code = mapmaker.main([str(a) for a in argv] + ['--json'])
    finally:
        sys.stdout = real
    return code, json.loads(out.getvalue())


def faces_cube():
    """A .glb of one cube node whose mesh draws each face in a primitive and material of its own."""
    from shared_fixtures import box_arrays
    g = Glb()
    mats = [g.material('Face%d' % k) for k in range(6)]
    pos, nrm, uv, idx = box_arrays((1.0, 1.0, 1.0))
    prims = []
    for k in range(6):
        m = g.mesh(pos[4 * k:4 * k + 4], [i - 4 * k for i in idx[6 * k:6 * k + 6]], nrm[4 * k:4 * k + 4],
                   uv[4 * k:4 * k + 4], mats[k])
        prims.append(g.doc['meshes'][m]['primitives'][0])
    g.doc['meshes'] = [dict(primitives=prims)]
    g.scene([g.node(0, name='Cube')])
    return g.data()


def cutout_model(cutoff):
    """A thin panel in one MASK material at `cutoff`, its colour a grille's picture (alpha 1 on its bars, 0 between)."""
    from shared_fixtures import box_arrays, mask_png
    g = Glb()
    m = g.material('Fence', base=g.picture(mask_png(), 'grille'), extra=dict(alphaMode='MASK', alphaCutoff=cutoff))
    pos, nrm, uv, idx = box_arrays((1.5, 1.5, 0.1))
    g.scene([g.node(g.mesh(pos, idx, nrm, uv, m), name='Fence')])
    return g.data()


class Assets(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.downloads = self.home / 'downloads'
        self.downloads.mkdir()

    def asset(self, *argv):
        return main_json('asset', *argv, '--workspace', self.ws.root)

    def model(self, name, data):
        path = self.downloads / name
        path.write_bytes(data)
        return path

    def test_a_box_of_its_own_past_the_forecasts_bound_is_said_at_once(self):
        self.asset('import', self.model('Market Stall.glb', box_model()))
        solids = self.home / 'huge.json'
        solids.write_text(json.dumps([HUGE]), encoding='utf-8', newline='\n')
        start = time.perf_counter()
        code, answer = self.asset('set', 'market-stall', '--solids', solids)
        self.assertEqual(answer['revision'], 2, answer)
        refused = [f for f in answer['findings'] if f['code'] == 'limit-forecast-tiles']
        self.assertEqual(len(refused), 1, answer['findings'])
        self.assertIn('131,072', refused[0]['message'])
        code, answer = self.asset('show', 'market-stall')
        self.assertIn('limit-forecast-tiles', [f['code'] for f in answer['findings']])
        self.assertNotIn('tiles', answer['data'])
        self.assertLess(time.perf_counter() - start, 30.0)

    def test_a_node_in_six_materials_has_one_hull(self):
        self.asset('import', self.model('Cube.glb', faces_cube()))
        code, answer = self.asset('set', 'cube', '--collision', 'hulls')
        self.assertEqual(code, 0, answer)
        code, answer = self.asset('show', 'cube')
        self.assertEqual(code, 0, answer)
        self.assertEqual((answer['data']['collision']['mode'], answer['data']['collision']['pieces']), ('hulls', 1))
        self.assertNotIn('collision-part-flat', [f['code'] for f in answer['findings']])
        self.assertEqual(answer['data']['facts']['parts'], 1)

    def test_a_cut_out_cut_at_zero_imports_and_one_below_zero_is_refused_saying_why(self):
        code, answer = self.asset('import', self.model('Fence.glb', cutout_model(0.0)))
        self.assertEqual(code, 0, answer)
        code, answer = self.asset('show', 'fence')
        row, = answer['data']['materials']
        self.assertEqual((row['alpha'], row['built'], row['cutoff']), ('MASK', 'MASK', 0.0))
        code, answer = self.asset('import', self.model('Bent fence.glb', cutout_model(-0.25)), '--preview')
        self.assertNotEqual(code, 0, answer)
        self.assertIn('alphaCutoff', json.dumps(answer))
        self.assertFalse((self.ws.assets / 'models' / 'bent-fence').exists())


class ProjectCheck(unittest.TestCase):
    def test_the_check_skips_a_placements_forecast_past_the_bound_saying_why(self):
        import asset_store
        import command_results
        import game_scene
        import model_assets
        import project_checks
        from map_doc import Doc
        root = Path(tempfile.mkdtemp(prefix='models-'))
        self.addCleanup(shutil.rmtree, root, True)
        store = asset_store.AssetStore(root / 'assets')
        store.import_model(box_model(), name='Market Stall', asset_id='market-stall', file_name='market-stall.glb')
        record = store.load('model', 'market-stall')
        store.save('model', 'market-stall', dict(record, collision=dict(mode='own', boxes=[
            dict(centre=[0, 0, 50000], size=[100000, 100000, 100000])])), expected=record['revision'])
        assets = model_assets.Assets(root / 'assets', root / 'cache')
        doc = Doc(dict(spf.project_document('6c0a3f52-91d2-4b8e-9d55-2f3c1e7a0b11'), revision=3,
                       savedAt='2026-12-14T10:00:00Z', created='2026-12-14T09:00:00Z', file='Spine Yard.json'),
                  game_scene.Scene(spf.scene_data()), spf.kept_sources(), assets=assets)
        doc.model('market-stall', 0, 0, 0, tag='stall')
        result = command_results.Result('check project', 'yard')
        start = time.perf_counter()
        counts = project_checks.check_models(result, project_checks.Pieces(doc.document(), None, None, doc.tags,
                                                                           assets=assets), [0, 0, 0])
        self.assertLess(time.perf_counter() - start, 10.0)
        self.assertEqual(counts, dict(models=1, forecast=0, gaps=0))
        skipped, = [f for f in result.findings if f['code'] == 'model-forecast']
        self.assertIn('131,072', skipped['message'])


if __name__ == '__main__':
    unittest.main()
