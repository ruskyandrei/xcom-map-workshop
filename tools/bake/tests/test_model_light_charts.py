"""A placed model's light on its own charts (stage C1, KB-139): the sun's shadow field of a model is searched within
each of its lightmap's charts alone, so a lit face keeps its full light up to its edges whatever chart the packing puts
beside it (the trial's box on its own second unwrap read 0.6 at a corner of its sunlit top); and `auto` passes over a
file's own unwrap in pieces too thin to be lit at the light density, saying so, while `second` asked for is kept and
said. The relight is told which fresh copies are models. Every model is made by the test."""
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import paths  # noqa: E402,F401
import made_model  # noqa: E402
import model_charts  # noqa: E402
import shared_fixtures as sf  # noqa: E402

SUN = np.array([-0.424, -0.647, 0.634])      # toward the trial's sun


def box_geo(size=(1.0, 1.0, 1.0), own=True):
    """A box's geometry as asset_model makes it (game axes, units), with the trial's own second unwrap: each face in a
    cell of a 3 by 2 grid."""
    pos, nrm, uv, idx = sf.box_arrays(size)
    swap = [0, 2, 1]
    corners = np.asarray(pos, float)[:, swap] * 64.0
    normals = np.asarray(nrm, float)[:, swap]
    tri = np.asarray(idx).reshape(-1, 3)
    lm = []
    for k in range(6):
        u0, v0 = (k % 3) / 3 + 0.01, (k // 3) / 2 + 0.01
        lm += [(u0, v0), (u0 + 0.31, v0), (u0 + 0.31, v0 + 0.47), (u0, v0 + 0.47)]
    n = len(tri)
    # (the game's frame turns the winding: as model_file does, the corners taken the other way round)
    order = [0, 2, 1]
    return dict(positions=corners[tri][:, order], normals=normals[tri][:, order], uvs=np.asarray(uv, float)[tri][:, order],
                uv2=np.asarray(lm, float)[tri][:, order] if own else None, tangents=None,
                given=dict(uv2=np.full(n, own)), part=np.zeros(n, np.int64), parts=['Box'], slots=[0],
                material=np.zeros(n, np.int64))


def strip_geo(quads=32, side=128.0):
    """A flat square of `quads` by `quads` small quads: its texture one island, its own second unwrap each quad an
    island of its own (as a lightmap pack of every face apart lays it)."""
    pos, uv, uv2 = [], [], []
    step = side / quads
    cell = 1.0 / quads
    for i in range(quads):
        for j in range(quads):
            x0, y0 = i * step, j * step
            quad = [(x0, y0), (x0 + step, y0), (x0 + step, y0 + step), (x0, y0 + step)]
            q0, q1 = (i * cell + cell * 0.1, j * cell + cell * 0.1), (i * cell + cell * 0.9, j * cell + cell * 0.9)
            own = [(q0[0], q0[1]), (q1[0], q0[1]), (q1[0], q1[1]), (q0[0], q1[1])]
            for a, b, c in ((0, 1, 2), (0, 2, 3)):
                pos.append([(quad[k][0], quad[k][1], 0.0) for k in (a, b, c)])
                uv.append([(quad[k][0] / side, quad[k][1] / side) for k in (a, b, c)])
                uv2.append([own[k] for k in (a, b, c)])
    n = len(pos)
    return dict(positions=np.asarray(pos, float), normals=np.tile([0.0, 0.0, 1.0], (n, 3, 1)), uvs=np.asarray(uv, float),
                uv2=np.asarray(uv2, float), tangents=None, given=dict(uv2=np.ones(n, bool)), part=np.zeros(n, np.int64),
                parts=['Ground'], slots=[0], material=np.zeros(n, np.int64))


class ThinUnwraps(unittest.TestCase):
    def test_auto_passes_over_an_unwrap_too_thin_to_light_and_says_so(self):
        p = made_model.placed(strip_geo(), [1.0, 1.0, 1.0])
        made = model_charts.make(p, 'auto', 0.2)
        self.assertEqual(made['method'], 'first')
        self.assertEqual(made['tried'][0][0], 'second')
        note, = [n for n in made['notes'] if n['code'] == 'light-charts-thin']
        self.assertIn('100% of its surface in light charts under 2 texels across at density 0.2', note['words'])
        self.assertIn('its texture\'s islands 0%', note['words'])
        self.assertEqual(made['tried'][0][1], note['words'].split(', so ')[0])
        # (asked for, its own unwrap is kept, and the same said)
        asked = model_charts.make(p, 'second', 0.2)
        self.assertEqual(asked['method'], 'second')
        self.assertIn('blotches', ' '.join(n['words'] for n in asked['notes'] if n['code'] == 'light-charts-thin'))
        # (at a density where its pieces are wide enough, its own unwrap serves)
        self.assertEqual(model_charts.make(p, 'auto', 4.0)['method'], 'second')

    def test_auto_keeps_a_thin_unwrap_where_its_texture_is_as_thin_and_says_so(self):
        geo = strip_geo()
        geo['uvs'] = geo['uv2'].copy()             # (its texture's islands the same pieces apart)
        p = made_model.placed(geo, [1.0, 1.0, 1.0])
        made = model_charts.make(p, 'auto', 0.2)
        self.assertEqual((made['method'], made['tried']), ('second', []))
        note, = [n for n in made['notes'] if n['code'] == 'light-charts-thin']
        self.assertIn('its texture\'s islands 100%: its baked light may show blotches; a higher light density', note['words'])

    def test_an_unwrap_in_good_pieces_is_taken_as_before(self):
        p = made_model.placed(box_geo(), [1.0, 1.0, 1.0])
        made = model_charts.make(p, 'auto', 0.2)
        self.assertEqual((made['method'], made['count'], made['notes']), ('second', 6, []))
        self.assertLess(model_charts.thin_share(p['positions'], made['island'], made['cuv'], made['count'], 0.2), 0.01)


class ChartedField(unittest.TestCase):
    """The box on its own unwrap, its lightmap rasterised as the relight does, lit by the trial's sun where its faces
    face it: the whole window's field darkens its lit faces near charts packed beside them; each chart alone, none."""

    def field(self, own):
        import lightmap_texels
        import shadowmaps
        geo = box_geo(own=own)
        lay = made_model.layout(geo, [1.0, 1.0, 1.0], 0.2)
        cut = made_model.cut_light(lay, 0, 0.2)
        placed = lay['placed']
        tris = cut['tris']
        n = len(tris)
        mesh = dict(mesh='box', uv=np.asarray(cut['lm'], float).reshape(-1, 2),
                    positions=placed['positions'][tris].reshape(-1, 3), normals=placed['normals'][tris].reshape(-1, 3),
                    triangles=np.arange(3 * n).reshape(-1, 3))
        w, h = cut['rect']
        U = shadowmaps.UPSAMPLE
        size = [w * U, h * U]
        geo_s = lightmap_texels.rasterise(mesh, np.eye(4), dict(coordinateScale=[1, 1], coordinateBias=[0, 0]), size,
                                          normals_only=True)
        seen = geo_s['normals'] @ SUN > 0
        face = np.abs(geo_s['normals']).argmax(1) * 2 + (np.take_along_axis(
            geo_s['normals'], np.abs(geo_s['normals']).argmax(1)[:, None], 1)[:, 0] < 0)
        texel = (geo_s['py'] // U, geo_s['px'] // U)
        counts = np.zeros((h, w, 6), int)
        np.add.at(counts, (*texel, face), 1)
        whole = counts.max(2) == U * U
        lit_face = np.zeros(6, bool)
        lit_face[np.unique(face[seen])] = True
        lit = whole & lit_face[counts.argmax(2)]
        dark = whole & ~lit_face[counts.argmax(2)]
        out = {}
        for label, charts in (('window', None), ('charts', shadowmaps.chart_labels(mesh)[geo_s['triangle']])):
            values, _, _ = shadowmaps.field(geo_s, seen, size, charts=charts)
            out[label] = (values[:h, :w][lit], values[:h, :w][dark])
        self.assertEqual(len(np.unique(shadowmaps.chart_labels(mesh))), 6)
        return out

    def test_a_lit_face_keeps_its_light_up_to_its_edges_on_its_own_chart(self):
        for own in (True, False):
            with self.subTest(own=own):
                got = self.field(own)
                lit, dark = got['charts']
                self.assertGreaterEqual(lit.min(), 0.999, own)
                self.assertLessEqual(dark.max(), 0.001, own)
        # (the whole window, as the map's own pieces keep it: the trial's own unwrap darkened its sunlit faces)
        lit, _ = self.field(True)['window']
        self.assertLess(lit.min(), 0.9)


class RelightCommand(unittest.TestCase):
    def test_a_placed_model_is_named_to_the_relight_as_a_charted_copy(self):
        import native_copy
        import relight
        sections = [dict(copy='TheWorld.PersistentLevel.XComLevelActor_9001', actor='-', generated='model'),
                    dict(copy='TheWorld.PersistentLevel.XComFracLevelActor_9002', actor='-', generated='wall'),
                    dict(copy='TheWorld.PersistentLevel.XComLevelActor_9003', actor='XComLevelActor_3')]
        with tempfile.TemporaryDirectory() as d, mock.patch.object(native_copy, 'sky_dome', lambda p, i: False), \
                mock.patch.object(native_copy, 'has_mesh', lambda p, i: True), \
                mock.patch.object(native_copy, 'cleared_lights', lambda st: []):
            st = native_copy.BuildState('src.upk', d, 'Variant', [], bake=True)
            st.p = types.SimpleNamespace(by_name={})
            st.sections, st.hidden, st.landing_record, st.state_record = sections, [], None, None
            cmd = native_copy.relight_command(st, Path(d) / 'grown.upk', Path(d), 'Variant', 'Variant_Lighting', 600.0,
                                              None, None, None, None)
            a = relight.arguments().parse_args([str(c) for c in cmd[4:]])
        self.assertEqual(a.fresh_copy, ['XComLevelActor_9001', 'XComFracLevelActor_9002'])
        self.assertEqual(a.charted_copy, ['XComLevelActor_9001'])


if __name__ == '__main__':
    unittest.main()
