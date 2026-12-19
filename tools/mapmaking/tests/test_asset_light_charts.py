"""A model's light charts through mapmaker (asset_commands.py show; model_charts.py; the asset library's stage C1): an
agent who imports a model whose own second unwrap is in pieces too thin to light at its light density reads from
asset show that the Build laid its light charts out itself and why, or, where its texture's islands are as thin and
its own are kept, that its baked light may show blotches; at a higher density its own serve. Every model is made by
the test; the user's own asset library is never read or written."""
import unittest

import mapmaking_fixtures as fx
from mapmaking_fixtures import Glb
from test_asset_commands import main_json


def strip_model(texture_in_pieces=False, quads=24, side=2.0):
    """A .glb of a flat square `side` metres across in `quads` by `quads` small quads, its second texture coordinates
    each quad apart (an island of its own); its texture one island, or with `texture_in_pieces` the same pieces."""
    pos, nrm, uv, uv2 = [], [], [], []
    step, cell = side / quads, 1.0 / quads
    for i in range(quads):
        for j in range(quads):
            x0, z0 = i * step, j * step
            quad = [(x0, 0.0, z0), (x0, 0.0, z0 + step), (x0 + step, 0.0, z0 + step), (x0 + step, 0.0, z0)]
            own = [(i * cell + cell * f, j * cell + cell * g) for f, g in ((0.1, 0.1), (0.1, 0.9), (0.9, 0.9), (0.9, 0.1))]
            whole = [(p[0] / side, p[2] / side) for p in quad]
            for a, b, c in ((0, 1, 2), (0, 2, 3)):
                pos += [quad[k] for k in (a, b, c)]
                nrm += [(0.0, 1.0, 0.0)] * 3
                uv += [(own if texture_in_pieces else whole)[k] for k in (a, b, c)]
                uv2 += [own[k] for k in (a, b, c)]
    g = Glb()
    mesh = g.mesh(pos, None, nrm, uv, more=dict(TEXCOORD_1=g.accessor(uv2, 'VEC2')))
    g.scene([g.node(mesh, name='Ground')])
    return g.data()


class LightCharts(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()

    def asset(self, *argv):
        return main_json('asset', *argv, '--workspace', self.ws.root)

    def imported(self, name, data):
        path = self.home / 'downloads' / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data)
        code, answer = self.asset('import', path)
        self.assertEqual(code, 0, answer)
        return answer['data']['id']

    def notes(self, answer, code):
        return [f['message'] for f in answer['findings'] if f['code'] == code]

    def test_an_unwrap_too_thin_to_light_is_passed_over_and_said(self):
        aid = self.imported('Thin Ground.glb', strip_model())
        code, answer = self.asset('show', aid)
        self.assertEqual((code, answer['data']['mesh']['method']), (0, 'first'), answer)
        tried, = self.notes(answer, 'light-charts-tried')
        self.assertIn('could not serve: its own second texture coordinates leave 100% of its surface in light charts '
                      'under 2 texels across at density 0.2, its texture\'s islands 0%', tried)
        self.assertEqual(self.notes(answer, 'light-charts-thin'), [])
        # (at a density where its pieces are wide enough, its own serve)
        code, answer = self.asset('set', aid, '--density', '4')
        self.assertEqual(code, 0, answer)
        code, answer = self.asset('show', aid)
        self.assertEqual((answer['data']['mesh']['method'], self.notes(answer, 'light-charts-tried')), ('second', []))

    def test_a_thin_unwrap_kept_where_its_texture_is_as_thin_is_said(self):
        aid = self.imported('Thin Both.glb', strip_model(texture_in_pieces=True))
        code, answer = self.asset('show', aid)
        self.assertEqual((code, answer['data']['mesh']['method']), (0, 'second'), answer)
        thin, = self.notes(answer, 'light-charts-thin')
        self.assertIn('its texture\'s islands 100%: its baked light may show blotches; a higher light density', thin)


if __name__ == '__main__':
    unittest.main()
