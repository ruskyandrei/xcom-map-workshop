"""Buried grass at a corner, including differently scaled neighbours and missing tiles."""
from pathlib import Path
import sys
import unittest

import numpy as np

TOOLS = Path(__file__).resolve().parents[2]
for area in ('bake', 'viewer', 'upk'):
    sys.path.insert(0, str(TOOLS / area))

import starter_joins as joins  # noqa: E402
import starter_surface  # noqa: E402


def plane(x, y, value, scale=1., z=0):
    pose = np.eye(4)
    pose[:3, 3] = starter_surface.centre((x, y))
    pose[0, 3] += x * .000244
    pose[1, 3] += y * .000122
    pose[2, 3] = z
    corners = np.array([[1.5, 11.5], [11.5, 11.5], [11.5, 1.5], [1.5, 1.5]])
    light = np.full((14, 14, 3), float(value))
    images = dict(nac=np.ones_like(light) if value else np.zeros_like(light), dmc=light.copy())
    scales = [scale]*3
    return dict(images=images, scale=scales, grass=joins.capture(
        pose, corners, np.ones((14, 14), bool), images, scales))


def decoded(piece):
    images = piece['images']
    return joins.codec.decode(images['nac'], images['dmc'], piece['scale'])[1]


class GrassJoins(unittest.TestCase):
    def test_one_shadow_across_four_planes_including_an_unobserved_corner(self):
        # One plane has filled the missing corner from its bright side. The other
        # three have real, dark samples where their edges touch that corner.
        a, b, c, d = [plane(i, j, v) for i, j, v in
                      [(0, 0, 1.), (1, 0, .2), (0, 1, .2), (1, 1, .2)]]
        a['grass']['valid'][:4, -4:] = False
        joins.join([b, a, d, c])
        for key in ('nac', 'dmc'):
            for p, r, col in [(a, 2, 11), (b, 11, 11), (c, 2, 2), (d, 11, 2)]:
                np.testing.assert_allclose(p['images'][key][r, col], .2 if key == 'dmc' else 1.)
            top = a['images'][key]
            np.testing.assert_allclose(top[1:4, 10:13], .2 if key == 'dmc' else 1.)  # includes the gutter
            np.testing.assert_allclose(top[8, 5], 1)
            np.testing.assert_allclose(top[0, 11], 1)        # the neighbouring side chart

    def test_share_in_linear_light_with_different_scales_and_preserve_the_sides(self):
        a, b = plane(0, 0, 1., 1.), plane(1, 0, 1., 5.)
        joins.join([a, b])
        np.testing.assert_allclose(decoded(a)[2, 2:12], 3.)
        np.testing.assert_allclose(decoded(b)[11, 2:12], 3.)
        np.testing.assert_allclose(decoded(a)[0], 1.)
        np.testing.assert_allclose(decoded(b)[0], 5.)

    def test_unlit_sample_does_not_halve_the_light_twice(self):
        a, b = plane(0, 0, 1.), plane(1, 0, 0.)
        joins.join([a, b])
        for p, edge in [(a, 2), (b, 11)]:
            np.testing.assert_allclose(p['images']['nac'][edge, 5], 1.)
            np.testing.assert_allclose(decoded(p)[edge, 5], .5)

    def test_preserve_existing_fill_beyond_an_adjacent_edge(self):
        a, b = plane(0, 0, 1.), plane(1, 0, 1.)
        a['grass']['valid'][6, 4] = False
        a['images']['dmc'][8, 6] = .5
        joins.join([a, b])
        np.testing.assert_allclose(a['images']['dmc'][8, 6], .5)

    def test_do_not_borrow_across_gaps_levels_or_turned_meshes(self):
        a, b, c = plane(0, 0, 1.), plane(0, 2, .1), plane(1, 0, .1, z=1)
        self.assertIsNone(c['grass'])
        joins.join([a, b])
        np.testing.assert_array_equal(decoded(a), np.ones((14, 14, 3)))
        pose = np.diag([-1., -1., 1., 1.])
        self.assertIsNone(joins.capture(pose, None, None, None, None))
