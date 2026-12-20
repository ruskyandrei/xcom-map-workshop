"""hidden_game.py's own parts, without the game: the steps check, the DXVK pick, and what a run puts in the lab copy
and takes out again (on a made-up game folder)."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hidden_game  # noqa: E402
from hidden_game import Prepared, RunError  # noqa: E402


def make_game(root, marker=True):
    game = Path(root) / 'game'
    hidden_game.win32(game).mkdir(parents=True)
    (hidden_game.win32(game) / 'XComEW.exe').write_bytes(b'exe')
    hidden_game.config_folder(game).mkdir(parents=True)
    (hidden_game.config_folder(game) / 'XComContent.ini').write_bytes(b'[content]\r\n')
    (hidden_game.config_folder(game) / 'XComEngine.ini').write_bytes(b'[engine]\r\n')
    if marker: (game / hidden_game.settings.LAB_MARKER).write_text('lab', newline='\n')
    return game


def make_dxvk(root, *versions):
    for version in versions:
        folder = Path(root) / 'lab' / 'dxvk' / version / 'x32'
        folder.mkdir(parents=True)
        (folder / 'd3d9.dll').write_bytes(version.encode())
    return Path(root) / 'lab'


class GamesRunning(unittest.TestCase):
    """games_running asks tools/viewer/procs.py, the one home of the question (KB-7: a renamed copy of the game's exe
    is the game too): this copy's game, and another copy's beside it (T-52)."""
    def test_this_copy_s_and_another_s(self):
        import procs
        from unittest import mock
        with tempfile.TemporaryDirectory() as root:
            game, other = make_game(Path(root) / 'a'), make_game(Path(root) / 'b')
            (hidden_game.win32(game) / 'XCOMLauncher.exe').write_bytes(b'exe')       # a renamed copy of its game
            rows = {}
            with mock.patch.object(procs, 'WINDOWS', True), \
                    mock.patch.object(procs, '_processes', side_effect=lambda: {pid: (1, Path(p).name) for pid, p in rows.items()}), \
                    mock.patch.object(procs, 'exe_path', side_effect=lambda pid: rows.get(pid)):
                self.assertEqual(hidden_game.games_running(game), (False, False))
                rows[5] = str(hidden_game.win32(game) / 'XCOMLauncher.exe')
                self.assertEqual(hidden_game.games_running(game), (True, False))
                self.assertEqual(hidden_game.games_running(other), (False, True))
                rows.clear(); rows[6] = str(hidden_game.win32(other) / 'XComEW.exe')
                self.assertEqual(hidden_game.games_running(game), (False, True))


class Steps(unittest.TestCase):
    def test_comments_and_blank_lines_dropped(self):
        self.assertEqual(hidden_game.check_steps(['# first', '', '  wait 5 ', 'SHOT start']), ['wait 5', 'SHOT start'])

    def test_none_and_unknown_refused(self):
        with self.assertRaises(RunError): hidden_game.check_steps(['# nothing'])
        with self.assertRaisesRegex(RunError, 'press'): hidden_game.check_steps(['wait 1', 'press A'])


class Dxvk(unittest.TestCase):
    def test_newest_by_number(self):
        with tempfile.TemporaryDirectory() as root:
            lab = make_dxvk(root, 'dxvk-2.9', 'dxvk-3.1.1', 'dxvk-3.0')
            self.assertEqual(hidden_game.dxvk_dll(lab).parents[1].name, 'dxvk-3.1.1')

    def test_missing_says_where(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaisesRegex(RunError, 'x32'): hidden_game.dxvk_dll(Path(root) / 'lab')


class PreparedCopy(unittest.TestCase):
    def test_everything_put_back(self):
        with tempfile.TemporaryDirectory() as root:
            game, dll = make_game(root), hidden_game.dxvk_dll(make_dxvk(root, 'dxvk-3.1.1'))
            prepared = Prepared(game, dll, 'set A b C\nopen URB_Bar\n')
            target = hidden_game.win32(game) / 'd3d9.dll'
            play = game / 'XEW' / 'Binaries' / hidden_game.PLAY_FILE
            self.assertEqual(target.read_bytes(), dll.read_bytes())
            self.assertEqual(play.read_bytes(), b'set A b C\r\nopen URB_Bar\r\n')
            # what a run does: a config rewritten, one made, one deleted, a console step's file left behind
            config = hidden_game.config_folder(game)
            (config / 'XComContent.ini').write_bytes(b'[content]\r\nbAllowJITLoad=True\r\n')
            (config / 'XComNew.ini').write_bytes(b'new')
            (config / 'XComEngine.ini').unlink()
            (play.parent / 'xmwh1.txt').write_bytes(b'shot')
            self.assertEqual(sorted(prepared.restore()), ['XComContent.ini', 'XComEngine.ini', 'XComNew.ini'])
            self.assertEqual((config / 'XComContent.ini').read_bytes(), b'[content]\r\n')
            self.assertEqual((config / 'XComEngine.ini').read_bytes(), b'[engine]\r\n')
            self.assertFalse((config / 'XComNew.ini').exists())
            self.assertFalse(target.exists())
            self.assertEqual(list(play.parent.glob('*.txt')), [])

    def test_saving_starts_by_the_key_and_puts_saves_back(self):
        with tempfile.TemporaryDirectory() as root:
            game, dll = make_game(root), hidden_game.dxvk_dll(make_dxvk(root, 'dxvk-3.1.1'))
            saves = game / 'XEW' / 'XComGame' / 'SaveData'
            saves.mkdir()
            (saves / 'profile.bin').write_bytes(b'profile')
            (saves / 'save8').write_bytes(b'the user\'s quicksave')
            prepared = Prepared(game, dll, 'open URB_Bar\n', saving=True)
            self.assertEqual(prepared.exec_file, hidden_game.START_FILE)
            start = game / 'XEW' / 'Binaries' / hidden_game.START_FILE
            self.assertEqual(start.read_bytes(), b'setbind F5 exec ' + hidden_game.PLAY_FILE.encode() + b'\r\n')
            # the logged-in game writes its profile, a quicksave takes the user's slot, another save is new
            (saves / 'profile.bin').write_bytes(b'the run\'s profile')
            (saves / 'save8').write_bytes(b'the run\'s quicksave')
            (saves / 'save9').write_bytes(b'new')
            self.assertEqual(sorted(prepared.restore()), ['profile.bin', 'save8', 'save9'])
            self.assertEqual((saves / 'profile.bin').read_bytes(), b'profile')
            self.assertEqual((saves / 'save8').read_bytes(), b'the user\'s quicksave')
            self.assertFalse((saves / 'save9').exists())
            self.assertFalse(start.exists())

    def test_without_saving_the_saves_are_not_touched(self):
        with tempfile.TemporaryDirectory() as root:
            game, dll = make_game(root), hidden_game.dxvk_dll(make_dxvk(root, 'dxvk-3.1.1'))
            saves = game / 'XEW' / 'XComGame' / 'SaveData'
            saves.mkdir()
            prepared = Prepared(game, dll, 'open URB_Bar\n')
            self.assertEqual(prepared.exec_file, hidden_game.PLAY_FILE)
            (saves / 'save9').write_bytes(b'someone else\'s')
            self.assertEqual(prepared.restore(), [])
            self.assertTrue((saves / 'save9').exists())

    def test_saving_needs_a_battle(self):
        with tempfile.TemporaryDirectory() as root:
            game, dll = make_game(root), hidden_game.dxvk_dll(make_dxvk(root, 'dxvk-3.1.1'))
            with self.assertRaisesRegex(RunError, 'needs a battle'): Prepared(game, dll, None, saving=True)

    def test_same_dll_already_there_is_left(self):
        with tempfile.TemporaryDirectory() as root:
            game, dll = make_game(root), hidden_game.dxvk_dll(make_dxvk(root, 'dxvk-3.1.1'))
            target = hidden_game.win32(game) / 'd3d9.dll'
            target.write_bytes(dll.read_bytes())
            prepared = Prepared(game, dll)
            self.assertEqual(prepared.restore(), [])
            self.assertTrue(target.exists())

    def test_another_dll_stops_the_run(self):
        with tempfile.TemporaryDirectory() as root:
            game, dll = make_game(root), hidden_game.dxvk_dll(make_dxvk(root, 'dxvk-3.1.1'))
            (hidden_game.win32(game) / 'd3d9.dll').write_bytes(b'someone else\'s')
            with self.assertRaisesRegex(RunError, 'another d3d9.dll'): Prepared(game, dll)

    def test_only_the_lab_copy(self):
        with tempfile.TemporaryDirectory() as root:
            game, dll = make_game(root, marker=False), hidden_game.dxvk_dll(make_dxvk(root, 'dxvk-3.1.1'))
            with self.assertRaisesRegex(RunError, 'not the lab copy'): Prepared(game, dll)
            self.assertFalse((hidden_game.win32(game) / 'd3d9.dll').exists())


class Pointing(unittest.TestCase):
    """The camera that puts the picture's corner over a tile, against what the game answered (17 November 2026, a
    soldier at 1583,911, field of view 20: yaw 0 gave the tile 96,288 from him, yaw 90 the tile -288,96)."""

    def corner(self, fov, yaw):
        import math
        reach = hidden_game.AIM_REACH * math.tan(math.radians(fov / 2))
        angle = math.radians(yaw + hidden_game.AIM_ANGLE)
        return reach * math.cos(angle), reach * math.sin(angle)

    def test_measured_yaws_fall_on_their_tiles(self):
        for yaw, tile in ((0, (96, 288)), (90, (-288, 96)), (180, (-96, -288)), (270, (288, -96))):
            x, y = self.corner(20, yaw)
            self.assertTrue(hidden_game.on_tile((x, y), tile), (yaw, x, y))

    def test_camera_for_a_target_points_back_at_it(self):
        unit = (1583.0, 911.0)
        for target in ((1391.0, 1103.0), (1583.0, 719.0), (2543.0, 911.0), (1487.0, 911.0)):
            fov, yaw = hidden_game.aim_camera(unit, target)
            x, y = self.corner(fov, yaw)
            self.assertAlmostEqual(unit[0] + x, target[0], places=3)
            self.assertAlmostEqual(unit[1] + y, target[1], places=3)

    def test_own_tile_refused(self):
        with self.assertRaisesRegex(RunError, 'stands on'): hidden_game.aim_camera((0, 0), (10, 10))

    def test_pullback_keeps_the_target_and_limits_reach(self):
        unit = (0, 0)
        for target in ((-96, 0), (192, 0), (576, -192), (0, 1920)):
            fov, distance, yaw = hidden_game.aim_view(unit, target)
            dx, dy = self.corner(fov, yaw)
            self.assertAlmostEqual(dx * distance / hidden_game.AIM_DISTANCE, target[0])
            self.assertAlmostEqual(dy * distance / hidden_game.AIM_DISTANCE, target[1])
            if abs(target[0]) + abs(target[1]) <= 192:
                self.assertEqual(distance, hidden_game.AIM_DISTANCE)
            self.assertLessEqual(distance, 5024)
        with self.assertRaisesRegex(RunError, 'too far'):
            hidden_game.aim_view(unit, (6000, 0))

    def test_distant_deck_pick_uses_the_hit_and_centres_the_last_ray(self):
        """Replay EXP-208's upper pick through aim. Whole-tile corrections missed the deck."""
        from unittest import mock
        hits = iter([((-721, 719, 64), (-767.414490, 680.036377, 0.986328)),
                     ((-817, 623, 248), (-841.074219, 621.079041, 184.986328)),
                     ((-817, 623, 248), (-817.230896, 625.507813, 184.986572))])
        views = []

        def read(out, log, steps):
            if steps[0].startswith('console SetOverheadCameraParameters'):
                views.append(steps[0])
                cursor, hit = next(hits)
                reply[:] = ['0) Cursor World.Cursor_0.Location = (X=%s,Y=%s,Z=%s)' % cursor,
                            '0) HUD World.HUD_0.CachedHitLocation = (X=%s,Y=%s,Z=%s)' % hit]
                return []
            self.assertIn('getall XComHUD CachedHitLocation', steps[-1])
            return reply

        reply = []
        unit = ('XGUnit_2', (-1393.024048, 815.023193, 67.177635))
        with mock.patch.object(hidden_game, 'active_unit', return_value=unit), mock.patch.object(hidden_game, 'ask', read):
            _, _, cursor = hidden_game.aim(None, None, (-817, 623), echo=lambda _: None)
        self.assertEqual(cursor, (-817, 623, 248))
        self.assertEqual(views, [
            'console SetOverheadCameraParameters 15.19 3972 -89 | SetCameraYaw 269.56',
            'console SetOverheadCameraParameters 15.19 3810 -89 | SetCameraYaw 262.68',
            'console SetOverheadCameraParameters 15.19 3948 -89 | SetCameraYaw 263.82'])

    def test_missing_or_stale_hud_hit_uses_snapped_cursor(self):
        cursor = (-817, 623, 64)
        self.assertEqual(hidden_game.aim_hit([], cursor), cursor)
        stale = ['0) HUD World.HUD_0.CachedHitLocation = (X=-721,Y=623,Z=0)']
        self.assertEqual(hidden_game.aim_hit(stale, cursor), cursor)


class Answers(unittest.TestCase):
    LOG = ("[0134.67] Log: 2) XGUnit URB_Bar.TheWorld:PersistentLevel.XGUnit_2.Location = (X=1582.961426,Y=911.033325,Z=67.178223)\n"
           "[0134.67] ScriptWarning: Accessed None 'm_kInventory'\n"
           "\tFunction LWRebalance.LWRGfx_UnitFlag:SetOWDamage:00E2\n"
           "[0134.68] Log: Execing ..\\..\\Binaries\\xmwh3.txt\n"
           "[0134.68] ExecWarning: Unrecognized property m_iMovesLeft\n")

    def test_log_gain_keeps_answers_only(self):
        lines = hidden_game.log_gain(self.LOG)
        self.assertEqual(len(lines), 2)
        self.assertIn('XGUnit_2.Location', lines[0])
        self.assertIn('Unrecognized property', lines[1])

    def test_vectors_by_object(self):
        self.assertEqual(hidden_game.vectors(hidden_game.log_gain(self.LOG)), {'XGUnit_2': (1582.961426, 911.033325, 67.178223)})


class Sessions(unittest.TestCase):
    """A session's commands talk to the copy the run played (<out>/game.txt) unless --game names one, and send says when
    the log it read gave nothing and is not the run's."""
    def test_the_copy_is_the_one_the_run_wrote(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / 'run'
            out.mkdir()
            (out / hidden_game.GAME_FILE).write_text(str(Path(root) / 'lab3') + '\n', encoding='utf-8', newline='\n')
            self.assertEqual(hidden_game.session_game(out), Path(root) / 'lab3')
            with mock.patch.object(hidden_game.labpaths, 'lab_copy', return_value=Path(root) / 'named') as named:
                self.assertEqual(hidden_game.session_game(out, 'lab'), Path(root) / 'named')
                named.assert_called_once_with('lab')
                (out / hidden_game.GAME_FILE).unlink()
                self.assertEqual(hidden_game.session_game(out), Path(root) / 'named')       # the default's rule
                self.assertEqual(named.call_args_list[-1], mock.call())

    def test_send_says_when_the_log_read_is_not_the_run_s(self):
        import os
        import threading
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / 'run'
            (out / 'inbox').mkdir(parents=True)
            (out / 'steps.txt').write_text('wait 1\n', encoding='utf-8', newline='\n')
            stop = threading.Event()

            def serve():        # the run's side: every step file answered 'ok'
                while not stop.is_set():
                    for f in (out / 'inbox').glob('*.txt'):
                        f.with_suffix('.done').write_text('ok', encoding='utf-8')
                        f.unlink()
                    stop.wait(0.05)
            server = threading.Thread(target=serve, daemon=True)
            server.start()
            self.addCleanup(server.join)
            self.addCleanup(stop.set)
            log, said = Path(root) / 'Launch.log', []
            log.write_text('[0001.00] Log: an old line\n', encoding='utf-8')
            began = (out / 'steps.txt').stat().st_mtime
            os.utime(log, (began - 100, began - 100))          # another copy's log, not written since the run began
            self.assertEqual(hidden_game.send(out, ['wait 1'], log, wait=10, echo=said.append), 0)
            self.assertEqual(len(said), 2)
            self.assertTrue(said[0].startswith('note: no line read from') and '--game' in said[0], said)
            self.assertEqual(said[1], 'ok')
            # the run's own log: its answer printed, no note; a step with nothing to say prints ok alone
            said.clear()
            os.utime(log, None)
            self.assertEqual(hidden_game.send(out, ['wait 1'], log, wait=10, echo=said.append), 0)
            self.assertEqual(said, ['ok'])
            missing, said = Path(root) / 'none.log', []
            hidden_game.send(out, ['wait 1'], missing, wait=10, echo=said.append)
            self.assertTrue(said[0].startswith('note: no line read from'), said)


class Sounds(unittest.TestCase):
    def test_waves_of_the_games_list(self):
        lines = ['[0178.75] Log:    0.    Yes 178.75   0.18  SoundAmbience-NorthAmerica.FlyingPaperLoop   XComTacticalSoundManager_0',
                 '[0178.75] Log:    2.    Yes 178.75   0.60  SoundBarMuzak.BarMuzakStereo   AmbientSoundSimple_2',
                 '[0178.75] Log: Total: 4']
        self.assertEqual(hidden_game.waves(lines), [(0.18, 'SoundAmbience-NorthAmerica.FlyingPaperLoop', 'XComTacticalSoundManager_0'),
                                                    (0.6, 'SoundBarMuzak.BarMuzakStereo', 'AmbientSoundSimple_2')])


class Input(unittest.TestCase):
    """T-45: with no mouse in Windows the game crashes as it starts (DirectInput's system mouse). A run then takes the
    stand-in dinput8.dll when it is built, and stops when it isn't."""
    DLL = Path('lab/bin/dinput8.dll')

    def test_devices_there_need_nothing(self):
        self.assertEqual(hidden_game.input_plan((1, 1), self.DLL), (None, None))
        self.assertEqual(hidden_game.input_plan(None, None), (None, None))

    def test_a_missing_device_takes_the_stand_in(self):
        for devices, words in (((0, 1), 'no mouse'), ((1, 0), 'no keyboard'), ((0, 0), 'no mouse and no keyboard')):
            dll, note = hidden_game.input_plan(devices, self.DLL)
            self.assertEqual(dll, self.DLL)
            self.assertIn(words, note)

    def test_without_the_stand_in_no_mouse_stops_the_run(self):
        with self.assertRaisesRegex(RunError, 'no mouse.*build_stand_in_input'): hidden_game.input_plan((0, 1), None)
        self.assertEqual(hidden_game.input_plan((2, 0), None)[0], None)
        self.assertIn('no keyboard', hidden_game.input_plan((2, 0), None)[1])

    def test_asked_for_stand_ins(self):
        self.assertEqual(hidden_game.input_plan((1, 1), self.DLL, force=True)[0], self.DLL)
        with self.assertRaisesRegex(RunError, 'No stand-in'): hidden_game.input_plan((1, 1), None, force=True)

    def test_the_devices_are_counted(self):
        devices = hidden_game.input_devices()
        if devices is not None: self.assertTrue(all(isinstance(n, int) and n >= 0 for n in devices))

    def test_the_stand_in_is_put_beside_the_game_and_taken_away(self):
        with tempfile.TemporaryDirectory() as root:
            game, dll = make_game(root), hidden_game.dxvk_dll(make_dxvk(root, 'dxvk-3.1.1'))
            stand_in = Path(root) / 'lab' / 'bin' / 'dinput8.dll'
            stand_in.parent.mkdir(parents=True)
            stand_in.write_bytes(b'stand-in')
            self.assertEqual(hidden_game.stand_in_dll(Path(root) / 'lab'), stand_in)
            prepared = Prepared(game, dll, 'open URB_Bar\n', stand_in=stand_in)
            target = hidden_game.win32(game) / 'dinput8.dll'
            self.assertEqual(target.read_bytes(), b'stand-in')
            prepared.restore()
            self.assertFalse(target.exists() or (hidden_game.win32(game) / 'd3d9.dll').exists())
            # another dinput8.dll beside the game (a mod's) stops the run before anything is placed
            target.write_bytes(b'a mod\'s')
            with self.assertRaisesRegex(RunError, 'another dinput8.dll'): Prepared(game, dll, stand_in=stand_in)
            self.assertFalse((hidden_game.win32(game) / 'd3d9.dll').exists())
            self.assertEqual(target.read_bytes(), b'a mod\'s')


class HeldFiles(unittest.TestCase):
    """A game that has just crashed can hold its DLLs a moment longer (EXP-72 run 13): the put-back waits for them."""

    @unittest.skipUnless(sys.platform == 'win32', 'Windows keeps an open file from being deleted')
    def test_a_file_let_go_soon_goes_and_one_held_is_reported(self):
        import threading
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'd3d9.dll'
            path.write_bytes(b'dll')
            held = open(path, 'rb')
            threading.Timer(0.6, held.close).start()
            self.assertTrue(hidden_game.remove_held(path, wait=5, every=0.1))
            self.assertFalse(path.exists())
            path.write_bytes(b'dll')
            with open(path, 'rb'):
                self.assertFalse(hidden_game.remove_held(path, wait=0.3, every=0.1))
            self.assertTrue(hidden_game.remove_held(path, wait=0.3))
            self.assertTrue(hidden_game.remove_held(path))           # (already gone)


class DxvkSettings(unittest.TestCase):
    def test_the_run_turns_dxvks_texture_budget_off(self):
        with tempfile.TemporaryDirectory() as work:
            path = hidden_game.dxvk_config(work)
            self.assertEqual(path, Path(work) / 'dxvk.conf')
            self.assertEqual(path.read_bytes(), b'd3d9.textureMemory = 0\n')


class CrashLogPlan(unittest.TestCase):
    def test_the_crash_log_puts_the_dll_beside_the_game_with_both_devices_there(self):
        dll = Path('dinput8.dll')
        got, note = hidden_game.input_plan((1, 1), dll, crash_log=True)
        self.assertEqual(got, dll)
        self.assertIn('crash log', note)
        self.assertEqual(hidden_game.input_plan((0, 1), dll, crash_log=True)[0], dll)
        with self.assertRaises(hidden_game.RunError): hidden_game.input_plan((1, 1), None, crash_log=True)


class StandInDll(unittest.TestCase):
    """The built stand-in (<lab>\\bin\\dinput8.dll, build_stand_in_input.py) in a 32-bit process outside the game: the
    calls the game makes on the system mouse and keyboard answer as a still device (StandInInputCheck.cs)."""

    def test_the_built_dll_answers_as_a_stand_in(self):
        import os
        import subprocess
        try: lab = hidden_game.labpaths.lab_root()
        except Exception: self.skipTest('no lab folder in the settings')
        dll = hidden_game.stand_in_dll(lab)
        if not dll or sys.platform != 'win32': self.skipTest('the stand-in is not built (build_stand_in_input.py)')
        import build_stand_in_input
        machine, names = build_stand_in_input.exports(dll.read_bytes())
        self.assertEqual((machine, sorted(names)), (0x14c, sorted(build_stand_in_input.EXPORTS)))
        with tempfile.TemporaryDirectory() as work:
            exe, log = Path(work) / 'check.exe', Path(work) / 'input.log'
            source = Path(__file__).resolve().parent / 'StandInInputCheck.cs'
            done = subprocess.run([str(hidden_game.csc()), '/nologo', '/platform:x86', f'/out:{exe}', str(source)],
                                  capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout)
            env = dict(os.environ, XCOM_STAND_IN_INPUT='always', XCOM_STAND_IN_INPUT_LOG=str(log))
            done = subprocess.run([str(exe), str(dll)], capture_output=True, text=True, env=env)
            self.assertEqual(done.returncode, 0, done.stdout)
            self.assertIn('ok   mouse GetDeviceState: all zero', done.stdout)
            self.assertEqual(log.read_text().splitlines(), ['system mouse: the stand-in (asked for)',
                                                            'system keyboard: the stand-in (asked for)'])
            # the crash log (T-46): a fault on another thread is named, with its module, what it read and the stack
            log.unlink()
            env = dict(os.environ, XCOM_STAND_IN_INPUT_LOG=str(log), XCOM_STAND_IN_CRASH_LOG='1',
                       XCOM_STAND_IN_CHECK_FAULT='1')
            subprocess.run([str(exe), str(dll)], capture_output=True, text=True, env=env)
            lines = log.read_text().splitlines()
            self.assertEqual(lines[0], 'crash log: on')
            fault = next(line for line in lines if line.startswith('crash: thread'))
            self.assertRegex(fault, r'^crash: thread \d+ \(another\) code 0xc0000005 at \S+\+0x[0-9a-f]+ reading 0x10$')
            self.assertTrue(any(line.startswith('crash: edi=') for line in lines), lines)
            self.assertTrue(any(line.startswith('crash: stack ') for line in lines), lines)


class Arguments(unittest.TestCase):
    def test_exec_only_with_a_commands_file(self):
        self.assertEqual(hidden_game.game_arguments((1280, 720)),
                         ['-FROMLAUNCHER', '-nostartupmovies', '-nohomedir', '-forcelogflush', '-windowed', '-ResX=1280', '-ResY=720'])
        self.assertIn('-EXEC=' + hidden_game.PLAY_FILE, hidden_game.game_arguments((800, 600), hidden_game.PLAY_FILE))


if __name__ == '__main__':
    unittest.main()
