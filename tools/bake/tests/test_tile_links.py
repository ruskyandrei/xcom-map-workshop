"""The ladders' climb points of the bake's link predictor (tile_links.ladder_points): the same as the editor's
(tools/viewer/ladders.py points) for a ladder at any yaw and any size of its mesh component (where the Build puts a
ladder's size, its actor unscaled, as the game takes the points through the actor's frame): the facing unscaled and up
the world's."""
import math
from pathlib import Path
import sys
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
import ladders  # noqa: E402
import tile_links  # noqa: E402


def matrix(location, yaw, size):
    """A world matrix turned by `yaw` (rotator units) about z, sized `size` on its own axes, at `location`."""
    a = yaw * 2 * math.pi / 65536
    rot = np.array([[math.cos(a), -math.sin(a), 0.0], [math.sin(a), math.cos(a), 0.0], [0.0, 0.0, 1.0]])
    m = np.eye(4)
    m[:3, :3] = rot @ np.diag(size)
    m[:3, 3] = location
    return m


class LadderPoints(unittest.TestCase):
    def test_as_the_editor_at_any_size(self):
        for loc, yaw, size in (([-1680.0, 336.0, 16.0], 0, (1.0, 1.0, 1.0)),
                               ([-1680.0, 336.0, 16.0], 0, (1.0, 1.0, 0.8)),
                               ([432.0, 1296.0, 16.0], -16384, (0.5, 1.0, 1.0)),
                               ([100.0, -50.0, 0.0], 8192, (2.0, 1.5, 1.25)),
                               ([0.0, 0.0, 0.0], 16384, (1.0, -1.0, 1.0))):
            with self.subTest(yaw=yaw, size=size):
                h = 400.0 * size[2]
                top, foot = tile_links.ladder_points(matrix(loc, yaw, size), h)
                want_top, want_foot = ladders.points(loc, [0, yaw, 0], h)
                np.testing.assert_allclose(top, want_top, atol=1e-6)
                np.testing.assert_allclose(foot, want_foot, atol=1e-6)

    def test_the_run_s_ladders(self):
        """EXP-119's two sized ladders: the 76 along the facing and the 8 not scaled by the component's size (scaled,
        the west one's top would fall a level short and the north one's over the alley)."""
        top, _ = tile_links.ladder_points(matrix([-1680.0, 336.0, 16.0], 0, (1.0, 1.0, 0.8)), 381.886)
        self.assertAlmostEqual(top[0], -1604.0, places=6)
        self.assertAlmostEqual(top[2], 16.0 + 381.886 + 8.0, places=6)
        top, _ = tile_links.ladder_points(matrix([432.0, 1296.0, 16.0], -16384, (0.5, 1.0, 1.0)), 476.857)
        self.assertAlmostEqual(top[1], 1220.0, places=6)


if __name__ == '__main__':
    unittest.main()
