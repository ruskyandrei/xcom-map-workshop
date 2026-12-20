"""The texels a triangle owning no texel centre reads (lightmap_texels.reach, F-886), and a fresh piece's light
written there (relight.absolute_images): a chart narrower than a texel, laid between texel centres and far from any
other chart, read the black of the unwritten texels round it (the arch's dark line on the closing test map, F-878).
Every mesh is made by the test."""
from pathlib import Path
import sys
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import lightmap_encode as codec  # noqa: E402
import lightmap_texels  # noqa: E402
import relight  # noqa: E402

SIZE = [32, 32]
FIELDS = dict(coordinateScale=[1.0, 1.0], coordinateBias=[0.0, 0.0])        # the rectangle the whole atlas


def quad(x0, x1, z0, z1, u0, u1, v0, v1):
    """A quad standing on the line y = 0 from x0 to x1, z0 to z1 in the world, laid over the texels u0..u1, v0..v1
    (atlas texel space, centres at whole numbers): (its world corners, its texel corners)."""
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def mesh_of(quads):
    """A mesh (component_mesh's arrays) of the quads [(world corners, texel corners)], each facing -y."""
    pos, uv, tris = [], [], []
    for corners, texels in quads:
        base = len(pos)
        for (x, z), (u, v) in zip(corners, texels):
            pos.append((x, 0.0, z))
            # texel space to the 0..1 coordinates the lightmap record maps (rasterise takes off half a texel)
            uv.append(((u + 0.5) / SIZE[0], (v + 0.5) / SIZE[1]))
        tris += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    n = len(pos)
    return dict(mesh='test', channel=1, positions=np.asarray(pos, float), normals=np.tile([0.0, -1.0, 0.0], (n, 1)),
                tangents=np.tile([1.0, 0.0, 0.0], (n, 1)), signs=np.ones(n), uv=np.asarray(uv, float),
                triangles=np.asarray(tris, np.int64), sections=[])


# a face over texels 2..9 by 2..9 (it owns its texels), and a strip 0.3 texels wide at u 20.1 to 20.4, v 5.2 to 13.2,
# more than four texels from the face: no texel centre lies in it
FACE = quad(0.0, 70.0, 0.0, 70.0, 2.0, 9.0, 2.0, 9.0)
STRIP = quad(100.0, 101.5, 0.0, 80.0, 20.1, 20.4, 5.2, 13.2)


def bilinear(img, x, y):
    """img (h, w) read at texel-space (x, y) as the GPU reads a lightmap (centres at whole numbers)."""
    x0, y0 = int(np.floor(x)), int(np.floor(y))
    fx, fy = x - x0, y - y0
    return ((img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx) * (1 - fy)
            + (img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx) * fy)


class Reach(unittest.TestCase):
    def setUp(self):
        self.mesh = mesh_of([FACE, STRIP])
        self.geo = lightmap_texels.rasterise(self.mesh, np.eye(4), FIELDS, SIZE)

    def test_a_chart_narrower_than_a_texel_owns_no_texel_and_takes_those_its_points_read(self):
        self.assertFalse(np.isin([2, 3], self.geo['triangle']).any())
        more = lightmap_texels.reach(self.mesh, np.eye(4), FIELDS, SIZE, self.geo)
        # the texels within one of a point of it on each axis: columns 20 and 21, rows 5 to 14
        got = sorted(zip(more['px'].tolist(), more['py'].tolist()))
        self.assertEqual(got, sorted((x, y) for x in (20, 21) for y in range(5, 15)))
        self.assertTrue(np.isin(more['triangle'], [2, 3]).all())
        # each at its triangle's point nearest the texel's centre: on the strip in the world, its frame the strip's
        w = more['world']
        self.assertTrue(((w[:, 0] >= 100.0 - 1e-9) & (w[:, 0] <= 101.5 + 1e-9)).all())
        self.assertTrue(((w[:, 2] >= -1e-9) & (w[:, 2] <= 80.0 + 1e-9)).all())
        np.testing.assert_allclose(w[:, 1], 0.0, atol=1e-9)
        np.testing.assert_allclose(more['frames'][:, 2], np.tile([0.0, -1.0, 0.0], (len(w), 1)), atol=1e-12)
        # (rows past the strip's ends take its end, its height there)
        low = more['py'] == 5
        np.testing.assert_allclose(w[low, 2], 0.0, atol=1e-9)

    def test_no_texel_rasterise_gives_nor_one_round_a_chart_that_owns_texels_is_taken(self):
        more = lightmap_texels.reach(self.mesh, np.eye(4), FIELDS, SIZE, self.geo)
        own = set(zip(self.geo['px'].tolist(), self.geo['py'].tolist()))
        self.assertFalse(own & set(zip(more['px'].tolist(), more['py'].tolist())))
        # the face's ring (row 1, column 10) is the dilation's, as before
        self.assertFalse(((more['px'] <= 10) & (more['py'] <= 10)).any())
        # a mesh whose every triangle owns a texel gives none
        face = mesh_of([FACE])
        self.assertEqual(len(lightmap_texels.reach(face, np.eye(4), FIELDS, SIZE,
                                                   lightmap_texels.rasterise(face, np.eye(4), FIELDS, SIZE))['px']), 0)

    def test_two_thin_charts_side_by_side_each_take_their_nearest(self):
        # a second strip a little to the right (u 21.45 to 21.75): the texel between goes to the nearer
        other = quad(110.0, 111.5, 0.0, 80.0, 21.45, 21.75, 5.2, 13.2)
        mesh = mesh_of([FACE, STRIP, other])
        geo = lightmap_texels.rasterise(mesh, np.eye(4), FIELDS, SIZE)
        self.assertFalse(np.isin([2, 3, 4, 5], geo['triangle']).any())
        more = lightmap_texels.reach(mesh, np.eye(4), FIELDS, SIZE, geo)
        at = dict(zip(zip(more['px'].tolist(), more['py'].tolist()), more['triangle'].tolist()))
        self.assertIn(at[(20, 8)], (2, 3))           # 0.1 from the first; the second past reach
        self.assertIn(at[(21, 8)], (4, 5))           # 0.6 from the first, 0.45 from the second
        self.assertIn(at[(22, 8)], (4, 5))
        self.assertNotIn((23, 8), at)


class WrittenLight(unittest.TestCase):
    """A fresh piece's images as the relight writes them (absolute_images on a black texture): our light on our
    texels, dilated four texels. The strip, lit four times the face, read black where nothing was written for it."""

    def images(self, with_reach):
        mesh = mesh_of([FACE, STRIP])
        geo = lightmap_texels.rasterise(mesh, np.eye(4), FIELDS, SIZE)
        if with_reach:
            more = lightmap_texels.reach(mesh, np.eye(4), FIELDS, SIZE, geo)
            geo = dict(geo, **{k: np.concatenate([geo[k], more[k]]) for k in relight.TEXEL_KEYS})
        # each texel's light: one directional light along its normal, the strip's four times the face's
        level = np.where(np.isin(geo['triangle'], [2, 3]), 4.0, 1.0)
        coef = np.zeros((len(level), 3, 3))
        coef[:, 2, :] = level[:, None]
        x0, y0, x1, y1 = geo['rect']
        covered = np.zeros((y1 - y0, x1 - x0), bool)
        covered[geo['py'] - y0, geo['px'] - x0] = True
        black = np.zeros((y1 - y0, x1 - x0, 3))
        images, scale, _, _ = relight.absolute_images(coef, geo, covered, black, black, [1.0, 1.0, 1.0], None,
                                                      np.ones(len(level), bool))
        colour, directional = codec.decode(images['nac'], images['dmc'], scale)
        return (colour * directional.sum(-1, keepdims=True)).sum(-1)

    def strip_reads(self, flat):
        u, v = np.meshgrid(np.linspace(20.12, 20.38, 4), np.linspace(5.3, 13.1, 9))
        return np.array([bilinear(flat, x, y) for x, y in zip(u.ravel(), v.ravel())])

    def test_the_strip_reads_its_own_light(self):
        flat = self.images(True)
        face = flat[5, 5]
        reads = self.strip_reads(flat)
        self.assertGreater(reads.min(), 3.0 * face, reads)
        # (before, black: no texel within the dilation's reach of it was written)
        self.assertLess(self.strip_reads(self.images(False)).max(), 1e-6)


if __name__ == '__main__':
    unittest.main()
