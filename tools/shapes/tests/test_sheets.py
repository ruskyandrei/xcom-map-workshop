"""The shape checks' pictures (sheets.py) on a made-up room: cameras and their projection, backs drawn magenta, the
battle camera's numbers and turns (A5), the cutaway, the rigs, sheets."""
import math
from pathlib import Path
import sys
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shapes_fixtures as fx  # noqa: E402
import geometry  # noqa: E402
import sheets  # noqa: E402


class Cameras(unittest.TestCase):
    def test_a_point_ahead_projects_to_the_middle_and_rays_agree(self):
        cam = sheets.Camera((0, -500, 100), (0, 0, 100), fov=90, size=(101, 51))
        xy, ahead = cam.project([[0, 0, 100], [0, -1000, 100], [500, 0, 100]])
        np.testing.assert_allclose(xy[0], [50.5, 25.5])
        self.assertEqual(ahead.tolist(), [True, False, True])
        self.assertAlmostEqual(xy[2][0], 101.0)                 # 45 degrees right: the picture's edge
        origins, dirs = cam.rays()
        self.assertEqual(dirs.shape, (101 * 51, 3))
        np.testing.assert_allclose(dirs[25 * 101 + 50], [0, 1, 0], atol=1e-9)

    def test_an_aimed_camera_looks_at_the_place_from_the_side_given(self):
        cam = sheets.aimed((100, 100, 0), (100, 100, 1000), distance=300)
        np.testing.assert_allclose(cam.eye, [100, 100, 300])
        np.testing.assert_allclose(cam.forward, [0, 0, -1], atol=1e-9)


class Render(unittest.TestCase):
    def test_a_back_is_drawn_magenta_and_a_front_is_not(self):
        parts = fx.room()
        parts['wall -y'] = parts['wall -y'][:, ::-1].copy()
        scene = geometry.Scene.made_up(parts)
        look_back = sheets.Camera((240, 240, 120), (240, 0, 120), fov=40, size=(20, 12))
        img, hits = sheets.render(scene, look_back, 'pieces')
        self.assertTrue((hits['piece'] == scene.index('wall -y')).all())
        self.assertFalse(hits['front'].any())
        px = img[6, 10].astype(float)
        self.assertTrue(px[1] == 0 and px[0] == px[2] and px[0] >= 0.38 * 255 - 1, px)   # magenta, shaded
        look_front = sheets.Camera((240, 240, 120), (240, 480, 120), fov=40, size=(20, 12))
        img, hits = sheets.render(scene, look_front, 'pieces')
        self.assertTrue(hits['front'].all())

    def test_hidden_pieces_are_left_out_and_keep_their_numbers(self):
        scene = geometry.Scene.made_up(fx.room())
        cam = sheets.Camera((240, 240, 120), (240, 240, 1000), fov=30, size=(8, 8))
        _, hits = sheets.render(scene, cam, 'shade')
        self.assertTrue((hits['piece'] == scene.index('roof')).all())
        _, hits = sheets.render(scene, cam, 'shade', hide={scene.index('roof')})
        self.assertTrue((hits['piece'] == -1).all())


class BattleCamera(unittest.TestCase):
    """A5: XGCameraView's direction, field of view and distance; turns of 45 degrees, eight of them."""

    def test_the_numbers_read_from_the_game(self):
        self.assertAlmostEqual(sheets.GAME_PITCH, 38.25, places=1)
        self.assertAlmostEqual(sheets.GAME_YAW, 138.6, places=1)
        self.assertEqual((sheets.GAME_FOV, sheets.GAME_DISTANCE, sheets.GAME_TURN, sheets.GAME_TURNS),
                         (70.0, 1256.0, 45.0, 8))
        d0 = sheets.game_direction(0)
        np.testing.assert_allclose(d0, sheets.GAME_DIRECTION / np.linalg.norm(sheets.GAME_DIRECTION), atol=1e-9)

    def test_turns_go_round_at_one_pitch(self):
        dirs = np.array([sheets.game_direction(k) for k in range(8)])
        np.testing.assert_allclose(dirs[:, 2], dirs[0, 2])
        turns = [math.degrees(math.acos(np.clip(dirs[k, :2] @ dirs[(k + 1) % 8, :2] / (dirs[k, :2] @ dirs[k, :2]),
                                                -1, 1))) for k in range(8)]
        np.testing.assert_allclose(turns, 45.0, atol=1e-6)
        np.testing.assert_allclose(sheets.game_direction(8), dirs[0], atol=1e-9)
        cams = sheets.game_cameras((0, 0, 0), size=(32, 18), zoom=10)
        self.assertEqual(len(cams), 8)
        self.assertAlmostEqual(float(np.linalg.norm(cams[0].eye)), sheets.GAME_DISTANCE * sheets.GAME_ZOOM[1])

    def test_the_cutaway_hides_upper_floors_but_not_a_piece_two_floors_list(self):
        floors = [dict(pieces={1, 2, 5}), dict(pieces={3, 5}), dict(pieces={4})]
        self.assertEqual(sheets.cutaway(floors, 0), {3, 4})
        self.assertEqual(sheets.cutaway(floors, 1), {4})
        self.assertEqual(sheets.cutaway(floors, 2), set())

    def test_the_cursor_cuts_only_the_building_it_is_in(self):
        import check
        from unittest.mock import patch
        scene = geometry.Scene.made_up(fx.room())
        lists = [(0, {0, 2}), (0, {1, 2}), (1, {0, 3}), (2, {4}), (2, {5})]
        floors = [dict(boxes=[(fx.LO, fx.HI)], building='Hall', buildingIndex=n, pieces=pieces)
                  for n, pieces in lists]
        self.assertEqual([sheets.cutaway(floors, k) for k in range(5)], [{1}, set(), set(), {5}, set()])
        target = geometry.Target(None, scene, range(6), floors)
        expected = [set()]*8 + [{1}]*8 + [{5}]*8
        _, views = check.views_for(target, scene)
        self.assertEqual([hide for _, hide in views], expected)
        with patch.object(sheets, 'render', return_value=(np.zeros((8, 8, 3), np.uint8), None)) as render:
            sheets.game_views_sheet(target, size=(8, 8))
        self.assertEqual([call.kwargs['hide'] for call in render.call_args_list], expected)


class Rigs(unittest.TestCase):
    def test_the_turntable_goes_round_at_three_heights_and_frames_the_sphere(self):
        cams = sheets.turntable(np.zeros(3), 100.0, size=(40, 25))
        self.assertEqual(len(cams), 48)
        dist = {round(float(np.linalg.norm(c.eye)), 6) for c in cams}
        self.assertEqual(len(dist), 1)
        xy, _ = cams[0].project([[0, 0, 100.0]])
        self.assertTrue(0 <= xy[0][1] <= 25)

    def test_a_sheet_puts_pictures_in_columns_with_captions(self):
        pics = [np.full((10, 20, 3), 100 + k, np.uint8) for k in range(5)]
        out = sheets.sheet(pics, ['p%d' % k for k in range(5)], columns=2, title='test')
        self.assertGreaterEqual(out.size[0], 40)
        self.assertGreaterEqual(out.size[1], 3 * 10)


if __name__ == '__main__':
    unittest.main()
