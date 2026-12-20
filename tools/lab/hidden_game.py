"""Runs the lab copy's game where nobody sees it and works through a list of steps: a game check without a person.

  python tools/lab/hidden_game.py --map URB_Bar --step "waitlog 240 m_bTacticalIntroDone" --step "wait 45" --step "shot start"
  python tools/lab/hidden_game.py --steps <steps file> [--map <Map> | --play-file <commands file>] [--out <folder>]
  python tools/lab/hidden_game.py --map URB_Bar --out <folder> --step "waitlog 240 m_bTacticalIntroDone" --serve 600
  python tools/lab/hidden_game.py send <folder> "console getall XComHumanPawn Location" "shot now"

The game runs on a private Windows desktop (HiddenRun.cs), so no window, sound focus or keyboard is taken from the
user. There DirectX 9 finds no hardware and the game has no working DirectX 11 (findings register T-43), so for the run
DXVK's 32-bit d3d9.dll (DirectX 9 over Vulkan) stands beside XComEW.exe and is taken away after. GameRemote.cs starts
the game there and does the steps (its header lists them: wait, waitlog, console, type, shot, key; no mouse).

- Which game: the lab copy --game names, by its copy's name (lab: LWR 2.x, lab3: LWR v3 beta) or its folder; with no
  --game the folder Steam runs (<Steam common>\\XCom-Enemy-Unknown), only while it is a lab copy: else the run stops
  and says which copies there are (labpaths.lab_copy; the user's own copy is taken only by its folder, with a note).
  The run writes its copy into <out>\\game.txt, so send, goto, aim and listen need no --game. Steam must be
  running, this copy's game must not be.
  Another copy's game (the user's own play) may run beside the run when it was started by XComSideBySide.exe
  (XComSideBySide.cs): the game allows one instance per Windows session by a named mutex, and a game started that
  way never makes it (T-52). One started the usual way stops the run before it starts, with the reason.
- Mouse and keyboard: the game asks DirectInput for the system mouse as it starts and crashes without one (T-45).
  When Windows has no mouse or no keyboard (switched to another computer, asleep, unplugged), the stand-in
  dinput8.dll (StandInInput.c, built into <lab>\\bin by build_stand_in_input.py) stands beside the game for the run:
  Windows' own devices where it has them, a still mouse or keyboard for the missing one. It writes what the game asked
  for and got to <out>\\input.log. Without it, no mouse stops the run. --stand-in-input gives the stand-ins anyway.
  --crash-log puts it there in any case for its crash log (T-46): a crash on a thread of the game's own leaves no
  word in Launch.log, and the DLL's log names the module, offset, registers and the stack's module addresses.
- Started as XComEW.exe -FROMLAUNCHER itself, with SteamAppId and SteamGameId set (F-84), -nohomedir (settings, saves
  and logs stay inside the copy), -windowed at --res, and -EXEC of a commands file when a map is asked for:
  --map writes Play in game's commands (gamelaunch.play_text; --squad <file> for the squad, without it the game's
  own, whose soldiers stand but can't walk; --no-aliens for none),
  --play-file takes a commands file as it is. With neither the game stops at its main menu.
- DXVK: unpack a release of github.com/doitsujin/dxvk into <lab>\\dxvk (so that <lab>\\dxvk\\<version>\\x32\\d3d9.dll
  exists); the newest one there is used. A d3d9.dll already beside the game is left alone when it is that one, and
  stops the run when it is another. Its settings are the run's <out>\\dxvk.conf (DXVK_CONFIG_FILE): the texture
  memory budget is off (T-46: with it, every load of a save with aliens in the battle crashed).
- What the game writes is put back: every .ini of XEW\\XComGame\\Config that the run changed or made (`set` saves the
  class's config, F-73), the commands files, the DLL.
- A session: --serve <idle seconds> keeps the game running after the steps and takes more from `send`, which hands
  its steps to the run with that out folder, waits until they are done and prints what the game's log gained
  meanwhile (a console command's answer, `getall` lines), so a later step can go by an earlier one's answer. The run
  ends at `send <folder> quit`, or after <idle seconds> without a send. Start it in the background.
- Playing in a session, without a mouse (the game takes none on a private desktop):
    hidden_game.py goto <folder> <x> <y>            the active soldier walks to that tile (world units, 96 a tile)
    hidden_game.py aim <folder> <x> <y> [steps...]   the game's 3D cursor on that tile, the steps done there (a
                                                     console command that works at the cursor: DropSectoid,
                                                     TeleportToCursor), the camera put back
  Both turn the camera straight down on the active soldier with a field of view and a yaw that put the picture's
  top left corner, where the game's mouse stands, over the tile. For a distant tile they raise the camera and
  use the HUD's hit before snapping to centre the ray. goto then runs the game's own right-click functions.
  --floor <n> first sets the storey the cursor picks on (the mouse wheel's count): 0 is the ground and
  the inside of a building with its roof cut away, a roof or an upper storey needs a higher one (URB_Bar's roof: 3),
  and a move there takes the ladder or stairs by itself. A tile nobody can stand on (a table, a counter) gives no
  path and goto says he did not move; after a move the game goes on to the next soldier, and one without moves left
  is no longer in Tab's round. A shot goes by its ability key and Enter (`key 1`, `key RETURN`), the next soldier by `key TAB`, the
  turn's end by `console EndTurn`. A grenade's aim follows the same corner while its view is open: set the camera by
  hand then (aim_camera gives the field of view and yaw). What a soldier sees and his cover come back from `getall`
  (XGUnit m_bInCover, m_iCurrentCoverValue, Location).
- Sounds: `hidden_game.py listen <folder> <x> <y> <z> [--distance <d>]` puts the camera <d> world units from that
  place and prints the game's own list of what it is playing (ListWaves: volume, wave, the actor it belongs to).
  The game hears from the camera, so whether an ambient sound is heard goes by the camera's distance from it and
  the sound's radii (getall SoundNodeAmbient RadiusMin / RadiusMax / SoundSlots).
- No sound comes out: GameRemote mutes the game's audio session in Windows for the run and unmutes it before the
  game ends (Windows keeps an application's mute for its next start). The game still plays its sounds, so `listen`
  works. XCOM_HIDDEN_SOUND=1 in the environment leaves the sound on.
- Saving: a battle opened by -EXEC can't be saved (the game never logged in, F-89). --saving starts the game at its
  main menu with a file that binds F5 to the battle's commands, waits for the login and presses F5, as the editor's
  Enable saving does; the steps given come after. `key F10` then quicksaves, and a save is loaded from the pause
  menu by keys. The saves and profile.bin are put back after the run with the config, so a run's saves do not stay.
- Out folder (default <lab>\\hidden-runs\\<time>): the shots as <name>.png, steps.txt, Launch.log, DXVK's log,
  run.log (what GameRemote printed).
- Exit code: GameRemote's (0, 1 the game ended, 3 a waitlog or shot ran out of time), 124 when --timeout ended the
  run, 2 when the run could not start.
"""
import argparse
import math
from datetime import datetime
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'viewer')]
import gamelaunch  # noqa: E402
import labpaths  # noqa: E402
import settings  # noqa: E402

DESKTOP = 'XComLab-Game'
PLAY_FILE = 'XComMapWorkshop-hidden.txt'
START_FILE = 'XComMapWorkshop-hidden-start.txt'
HELPERS = {'HiddenRun.exe': ('HiddenRun.cs', ()), 'GameRemote.exe': ('GameRemote.cs', ('/r:System.Drawing.dll',))}
VERBS = ('wait', 'waitlog', 'console', 'type', 'shot', 'key', 'serve', 'quit')


class RunError(Exception):
    pass


def check_steps(lines):
    """The steps as GameRemote will read them, or RunError naming the first line it would refuse outright (an unknown
    step or none at all); GameRemote checks each step's arguments itself before it starts the game."""
    steps = [line.strip() for line in lines if line.strip() and not line.strip().startswith('#')]
    if not steps: raise RunError('No steps: give --step or --steps')
    for step in steps:
        if step.split()[0].lower() not in VERBS:
            raise RunError(f'Unknown step {step!r} (one of {", ".join(VERBS)})')
    return steps


def version_key(folder):
    return [int(n) for n in re.findall(r'\d+', folder.name)]


def dxvk_dll(lab):
    """The newest unpacked DXVK's 32-bit d3d9.dll under <lab>\\dxvk."""
    found = sorted((p for p in (Path(lab) / 'dxvk').glob('*/x32/d3d9.dll')), key=lambda p: version_key(p.parents[1]))
    if not found:
        raise RunError(f'No DXVK under {Path(lab) / "dxvk"}: unpack a release of github.com/doitsujin/dxvk there, '
                       'so that <version>\\x32\\d3d9.dll exists')
    return found[-1]


# DXVK's settings for a run (written to <out>\dxvk.conf, DXVK_CONFIG_FILE). In a 32-bit game DXVK keeps only so much
# texture memory mapped (d3d9.textureMemory, 100 MB by default) and unmaps the rest; with it, every load of a save
# with aliens in the battle crashed on a thread of the game's own reading memory that was gone (T-46), and with it
# off the loads went through.
DXVK_CONF = 'd3d9.textureMemory = 0\n'


def dxvk_config(out):
    """Writes the run's DXVK settings into the out folder; returns the file."""
    path = Path(out) / 'dxvk.conf'
    path.write_text(DXVK_CONF, encoding='ascii', newline='\n')
    return path


def win32(game):
    return Path(game) / 'XEW' / 'Binaries' / 'Win32'


def config_folder(game):
    return Path(game) / 'XEW' / 'XComGame' / 'Config'


def kept_files(game, saving):
    """The files of the game a run may write and restore() puts back: its config, and with saving on its saves and
    profile too (the logged-in game writes profile.bin, a save takes a slot)."""
    game = Path(game)
    files = list(config_folder(game).glob('*.ini')) if config_folder(game).is_dir() else []
    saves = game / 'XEW' / 'XComGame' / 'SaveData'
    if saving and saves.is_dir(): files += [p for p in saves.iterdir() if p.is_file()]
    return sorted(files)


class Prepared:
    """The lab copy made ready for a hidden run, and put back by restore(): DXVK's DLL beside the game, the commands
    files, and the config files as they were; with `saving` the saves and the profile too, and the game is started
    with a file that binds SAVE_KEY to the commands instead of running them (gamelaunch.start_text, F-89)."""

    def __init__(self, game, dll, play_text=None, saving=False, stand_in=None):
        self.game, self.placed, self.play, self.saving, self.start, self.left = Path(game), [], None, saving, None, []
        if saving and play_text is None: raise RunError('Saving needs a battle: give --map or --play-file')
        if not (self.game / settings.LAB_MARKER).is_file():
            raise RunError(f'{self.game} is not the lab copy (no {settings.LAB_MARKER}): hidden runs are for the lab copy')
        if not (win32(self.game) / 'XComEW.exe').is_file():
            raise RunError(f'No XComEW.exe in {win32(self.game)}')
        # DXVK's d3d9.dll, and the stand-in dinput8.dll when the run needs it (input_plan); one already there is left
        # when it is the same file, and stops the run when it is another
        wanted = [(win32(self.game) / 'd3d9.dll', Path(dll))] + ([(win32(self.game) / STAND_IN, Path(stand_in))] if stand_in else [])
        for target, source in wanted:
            if target.exists() and target.read_bytes() != source.read_bytes():
                raise RunError(f'{target} is another {target.name} than {source}: take it away first')
        for target, source in wanted:
            if not target.exists():
                shutil.copyfile(source, target)
                self.placed.append(target)
        self.config = {p: p.read_bytes() for p in kept_files(self.game, saving)}
        if play_text is not None:
            self.play = self.game / 'XEW' / 'Binaries' / PLAY_FILE
            self.play.write_bytes(play_text.replace('\n', '\r\n').encode('ascii'))
        if saving:
            self.start = self.game / 'XEW' / 'Binaries' / START_FILE
            self.start.write_bytes(gamelaunch.start_text(PLAY_FILE).replace('\n', '\r\n').encode('ascii'))

    @property
    def exec_file(self):
        """The commands file the game starts with, or None for the main menu."""
        return START_FILE if self.start else PLAY_FILE if self.play else None

    def restore(self):
        """Puts everything back; returns the names of the files the run changed or made."""
        changed = []
        for path in kept_files(self.game, self.saving):
            if path not in self.config:
                path.unlink(); changed.append(path.name)
            elif path.read_bytes() != self.config[path]:
                path.write_bytes(self.config[path]); changed.append(path.name)
        for path in self.config:
            if not path.exists():
                path.write_bytes(self.config[path]); changed.append(path.name)
        binaries = self.game / 'XEW' / 'Binaries'
        for path in list(binaries.glob('XComMapWorkshop-hidden*.txt')) + list(binaries.glob('xmwh*.txt')): path.unlink()
        # (a game that has just crashed can hold its DLLs a moment longer: EXP-72 run 13 left both behind)
        self.left = [path.name for path in self.placed if not remove_held(path)]
        return changed


def remove_held(path, wait=20.0, every=0.5):
    """Takes a file away that a game which has just ended, or crashed, may still hold open for a moment: tries again
    until `wait` seconds have gone by. Returns whether it is gone."""
    until = time.monotonic() + wait
    while True:
        try:
            if path.exists(): path.unlink()
            return True
        except PermissionError:
            if time.monotonic() >= until: return False
            time.sleep(every)


def game_arguments(res, play_file=None):
    width, height = res
    out = ['-FROMLAUNCHER']
    if play_file: out.append(f'-EXEC={play_file}')
    return out + ['-nostartupmovies', '-nohomedir', '-forcelogflush', '-windowed', f'-ResX={width}', f'-ResY={height}']


def running(name):
    """Whether a process of this exe name runs (tools/viewer/procs.py: one look at the process table)."""
    import procs
    return procs.running(name)


GAME_EXE = 'XComEW.exe'
ONE_INSTANCE_MUTEX = 'UnrealEngine3_8'      # the game makes it as it starts and quits at once when it exists (T-52)
SIDE_BY_SIDE = '<lab>\\bin\\XComSideBySide.exe (tools/lab/XComSideBySide.cs)'


def games_running(game):
    """(this copy's game runs, another copy's game runs), from the process table (tools/viewer/procs.py, the one home of
    the question: XComEW.exe or a renamed copy of it, KB-7), told apart by their exe's folder. A game of another copy
    (the user's own play) may run beside a hidden run (T-52); an XComEW.exe whose path can't be read counts as this
    copy's."""
    import procs
    return procs.game_running(game), procs.game_running_elsewhere(game)


def one_instance_mutex_held():
    """Whether the game's one-instance mutex exists in this Windows session: a game started the usual way holds it,
    one started by XComSideBySide never makes it (T-52)."""
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel32.OpenMutexW.restype = wintypes.HANDLE
    kernel32.OpenMutexW.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR)
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel32.OpenMutexW(0x00100000, False, ONE_INSTANCE_MUTEX)      # SYNCHRONIZE
    if handle: kernel32.CloseHandle(handle)
    return bool(handle)


def check_no_game_in_the_way(game):
    """Raises RunError when a running game stops this run: this copy's own, or another copy's started the usual way
    (it holds the one-instance mutex, so this run's game would quit about 0.1 s in with exit code 1 and no log)."""
    here, other = games_running(game)
    if here: raise RunError('The game of this copy is running: close it first')
    if other and one_instance_mutex_held():
        raise RunError('Another copy of XCOM is running that was started the usual way: it holds the game\'s '
                       'one-instance mutex, and this run\'s game would quit at once (T-52). Close it, or start it with '
                       f'{SIDE_BY_SIDE}, which lets both run')


def input_devices():
    """(mice, keyboards) Windows has now, from its raw input device list, or None off Windows."""
    if sys.platform != 'win32': return None
    import ctypes
    from ctypes import wintypes

    class Device(ctypes.Structure):
        _fields_ = [('handle', wintypes.HANDLE), ('kind', wintypes.DWORD)]
    user32, count = ctypes.windll.user32, wintypes.UINT(0)
    user32.GetRawInputDeviceList(None, ctypes.byref(count), ctypes.sizeof(Device))
    devices = (Device * count.value)()
    got = user32.GetRawInputDeviceList(devices, ctypes.byref(count), ctypes.sizeof(Device))
    kinds = [d.kind for d in devices[:max(got, 0)]]
    return kinds.count(0), kinds.count(1)      # RIM_TYPEMOUSE, RIM_TYPEKEYBOARD


STAND_IN = 'dinput8.dll'
BUILD_STAND_IN = 'tools/lab/build_stand_in_input.py --llvm <LLVM bin folder>'


def stand_in_dll(lab):
    """<lab>\\bin\\dinput8.dll, the stand-in input DLL (build_stand_in_input.py), or None when it isn't built."""
    path = Path(lab) / 'bin' / STAND_IN
    return path if path.is_file() else None


def input_plan(devices, stand_in, force=False, crash_log=False):
    """What a run does about the mouse and keyboard: (the stand-in DLL to put beside the game or None, a note or
    None). The game asks DirectInput for the system mouse as it starts, and with none in Windows it crashed about 3
    seconds in (T-45). With a device missing the stand-in DLL goes beside the game (StandInInput.c: Windows' own
    devices where it has them, a stand-in for the missing one); without the DLL, no mouse stops the run and no keyboard
    is a note. `force`: the stand-ins whatever Windows has (to check them). `crash_log`: the DLL goes beside the game
    in any case, for its crash log (T-46)."""
    missing = [] if devices is None else [name for name, n in zip(('mouse', 'keyboard'), devices) if not n]
    if (force or crash_log) and not stand_in:
        raise RunError(f'No stand-in input DLL in <lab>\\bin: build it with {BUILD_STAND_IN}')
    if force: return stand_in, 'the game gets the stand-in mouse and keyboard (asked for)'
    if crash_log and not missing: return stand_in, f'{STAND_IN} beside the game for its crash log (Windows\' own mouse and keyboard)'
    if not missing: return None, None
    gone = ' and no '.join(missing)
    if stand_in: return stand_in, f'Windows sees no {gone}: the game gets a stand-in ({STAND_IN} beside it, T-45)'
    if 'mouse' in missing:
        raise RunError(f'Windows sees no {gone} (switched to another computer, asleep or unplugged): the game asks for '
                       f'the system mouse as it starts and crashes without one (T-45). Connect or wake a mouse, or '
                       f'build the stand-in with {BUILD_STAND_IN}')
    return None, 'Windows sees no keyboard: the game may stop at its start as it does without a mouse'


def csc():
    path = Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Microsoft.NET' / 'Framework64' / 'v4.0.30319' / 'csc.exe'
    if not path.is_file(): raise RunError(f'No C# compiler at {path}')
    return path


def helper(lab, name):
    """<lab>\\bin\\<name>, compiled when it is missing or older than its source."""
    source, extra = HELPERS[name]
    exe, src = Path(lab) / 'bin' / name, HERE / source
    if not exe.is_file() or exe.stat().st_mtime < src.stat().st_mtime:
        exe.parent.mkdir(parents=True, exist_ok=True)
        done = subprocess.run([str(csc()), '/nologo', '/target:exe', '/platform:anycpu', *extra, f'/out:{exe}', str(src)],
                              capture_output=True, text=True)
        if done.returncode: raise RunError(f'Could not compile {src}:\n{done.stdout}{done.stderr}')
    return exe


# With saving on the game stands at its main menu, logs in there (the log's line), and the key opens the battle.
SAVING_STEPS = ('waitlog 120 Obtained steam user stats', 'wait 3', f'key {gamelaunch.SAVE_KEY}')


def run(game, lab, steps, out, play_text=None, res=(1280, 720), timeout=900, echo=print, saving=False,
        stand_in_input=False, crash_log=False):
    """One hidden run; returns (exit code, the config files put back). Raises RunError when it can't start.
    stand_in_input: the stand-in mouse and keyboard even where Windows has them (input_plan). crash_log: the stand-in
    DLL logs the run's first faults to <out>\\input.log (module, offset, registers, the stack's module addresses)."""
    steps = check_steps((list(SAVING_STEPS) if saving else []) + list(steps))
    if not running('steam.exe'): raise RunError('Steam is not running: the game ends at once without it')
    check_no_game_in_the_way(game)
    stand_in, note = input_plan(input_devices(), stand_in_dll(lab), stand_in_input, crash_log)
    if note: echo(f'note: {note}')
    hidden_run, remote = helper(lab, 'HiddenRun.exe'), helper(lab, 'GameRemote.exe')
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    steps_file = out / 'steps.txt'
    steps_file.write_text('\n'.join(steps) + '\n', encoding='utf-8', newline='\n')
    # (the copy this run plays: the session's commands read its log without being told)
    (out / GAME_FILE).write_text(str(Path(game)) + '\n', encoding='utf-8', newline='\n')
    log = Path(game) / 'XEW' / 'XComGame' / 'Logs' / 'Launch.log'
    prepared = Prepared(game, dxvk_dll(lab), play_text, saving, stand_in)
    try:
        cmd = [str(hidden_run), '--desktop', DESKTOP, '--timeout', str(timeout), '--', str(remote),
               str(win32(game) / 'XComEW.exe'), str(steps_file), str(out), str(log),
               *game_arguments(res, prepared.exec_file)]
        env = dict(os.environ, SteamAppId=gamelaunch.APP_ID, SteamGameId=gamelaunch.APP_ID, DXVK_LOG_PATH=str(out),
                   DXVK_CONFIG_FILE=str(dxvk_config(out)))
        for name in ('XCOM_STAND_IN_INPUT', 'XCOM_STAND_IN_CRASH_LOG'): env.pop(name, None)
        if stand_in:        # the stand-in writes what the game asked for and got to <out>\input.log
            env['XCOM_STAND_IN_INPUT_LOG'] = str(out / 'input.log')
            if stand_in_input: env['XCOM_STAND_IN_INPUT'] = 'always'
            if crash_log: env['XCOM_STAND_IN_CRASH_LOG'] = '1'
        lines = []
        with subprocess.Popen(cmd, cwd=win32(game), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, encoding='utf-8', errors='replace') as proc:
            for line in proc.stdout:
                line = line.rstrip('\n')
                lines.append(line)
                # the game's own chatter goes to run.log only; GameRemote's lines start with its clock
                if line.startswith('[') or line.startswith('HiddenRun'): echo(line)
            code = proc.wait()
        (out / 'run.log').write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
    finally:
        try: changed = prepared.restore()
        finally:
            if log.is_file(): shutil.copyfile(log, out / 'Launch.log')
    crashes = out / 'input.log'
    if crash_log and crashes.is_file():
        for line in crashes.read_text(encoding='ascii', errors='replace').splitlines():
            if line.startswith('crash: '): echo(line)
    if prepared.left:
        echo(f'FAIL: the game still holds {", ".join(prepared.left)} in {win32(game)}: take {"it" if len(prepared.left) == 1 else "them"} '
             'away before the next run')
    return code, changed


GAME_FILE = 'game.txt'
LOG_LINE = re.compile(r'^\[[\d.]+\] (Log|ExecWarning|Warning|ScriptLog|Error|Cmd): ')


def log_gain(text):
    """The lines of a piece of the game's log that answer a console command: its Log, warning and error lines,
    without the script warnings' call stacks and the note that a commands file ran."""
    return [line for line in text.splitlines() if LOG_LINE.match(line) and 'Execing ' not in line]


def send(out, steps, log, wait=300, echo=print):
    """Hands steps to the serving run of `out` and waits for them; returns 0 when they were done, 3 when the run
    said one failed, 1 when no answer came in `wait` seconds (no run serving there)."""
    steps = check_steps(steps)
    inbox = Path(out) / 'inbox'
    if not inbox.is_dir(): raise RunError(f'No run is serving {out} (no inbox there yet)')
    start = Path(log).stat().st_size if Path(log).is_file() else 0
    name = datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    part = inbox / (name + '.part')
    part.write_text('\n'.join(steps) + '\n', encoding='utf-8', newline='\n')
    part.rename(inbox / (name + '.txt'))
    done, until = inbox / (name + '.done'), time.monotonic() + wait
    while not done.is_file():
        if time.monotonic() > until:
            echo(f'FAIL: no answer in {wait} s; is the run still going?')
            return 1
        time.sleep(0.2)
    result = done.read_text(encoding='utf-8').strip()
    done.unlink()
    gained = []
    if Path(log).is_file():
        with open(log, 'rb') as stream:
            stream.seek(start)
            gained = log_gain(stream.read().decode('utf-8', errors='replace'))
        for line in gained: echo(line)
    # a log not written since the run began is another copy's: say so, rather than print 'ok' alone
    began = Path(out) / 'steps.txt'
    if not gained and (not Path(log).is_file() or (began.is_file() and Path(log).stat().st_mtime < began.stat().st_mtime)):
        echo(f'note: no line read from {log}: is that the run\'s copy? Name it with --game')
    echo(result)
    return 0 if result == 'ok' else 3


# Pointing without a mouse (findings register T-43). On a private desktop the game's mouse stands at the top left
# corner of the picture, and the tile under that corner is where its 3D cursor is. Looking straight down at the
# active soldier, that corner's tile is a fixed way from him: its distance goes by the field of view, its direction
# by the camera's yaw. So a field of view and a yaw put the cursor on any tile, and the game's own right-click
# functions order the move there.
AIM_DISTANCE, AIM_PITCH = 1256, -89     # the camera of the game's F2 preset: straight down
AIM_REACH = 1440.0      # world units from the view's centre to the corner's tile, per unit of tan(field of view / 2)
AIM_ANGLE = 72.0        # the direction of that tile from the centre (degrees, atan2(y, x)) less the camera's yaw
PLAY_CAMERA = 'SetOverheadCameraParameters 70 1256 -45'      # the game's F4 preset, put back after aiming
VECTOR = re.compile(r'\(X=(-?[\d.]+),Y=(-?[\d.]+),Z=(-?[\d.]+)\)')
TILE = 96


def aim_view(unit, target, *, pull_back=True):
    """Field of view, distance and yaw that put the picture's top left corner over the target."""
    dx, dy = target[0] - unit[0], target[1] - unit[1]
    reach = math.hypot(dx, dy)
    if reach < TILE / 2: raise RunError('The target is the tile the soldier stands on')
    if reach > AIM_REACH * math.tan(math.radians(75)):  # the old 150 degree field-of-view limit
        raise RunError(f'The target is {reach / TILE:.0f} tiles away, too far to point at')
    # At the normal distance a ray aimed six tiles away shifts nearly a tile sideways in one storey.
    # Pull back and narrow the lens together, up to the distance tested in EXP-208. A pick within
    # two tiles keeps its usual camera.
    distance = round(AIM_DISTANCE * min(4, max(1, reach / (2 * TILE)))) if pull_back else AIM_DISTANCE
    fov = 2 * math.degrees(math.atan(reach * AIM_DISTANCE / (AIM_REACH * distance)))
    return fov, distance, (math.degrees(math.atan2(dy, dx)) - AIM_ANGLE) % 360


def aim_camera(unit, target):
    """Field of view and yaw for the fixed-distance camera, used to aim a grenade."""
    fov, _, yaw = aim_view(unit, target, pull_back=False)
    return fov, yaw


def ask(out, log, steps, wait=120):
    """send() without printing; the log lines it gained. RunError when the steps were not done."""
    lines = []
    if send(out, steps, log, wait, lines.append) != 0: raise RunError(lines[-1] if lines else 'no answer')
    return lines[:-1]


def vectors(lines, prop='Location'):
    """{object name: (x, y, z)} of getall's lines for a vector property."""
    out = {}
    for line in lines:
        found = re.search(r'\) \S+ \S*?([A-Za-z0-9_]+)\.' + prop + ' = ', line)
        vector = VECTOR.search(line)
        if found and vector: out[found[1]] = tuple(float(n) for n in vector.groups())
    return out


def active_unit(out, log):
    """(name, (x, y, z)) of the soldier whose turn it is."""
    lines = ask(out, log, ['console getall XComTacticalController m_kActiveUnit | getall XGUnit Location'])
    named = next((re.search(r"m_kActiveUnit = XGUnit'\S*?(XGUnit_\d+)'", line) for line in lines if 'm_kActiveUnit' in line), None)
    places = vectors(lines)
    if not named or named[1] not in places: raise RunError('No soldier is active (is it the squad\'s turn?)')
    return named[1], places[named[1]]


def on_tile(a, b):
    return abs(a[0] - b[0]) < TILE / 2 and abs(a[1] - b[1]) < TILE / 2


def aim_hit(lines, cursor):
    """The mouse ray's hit before the game snaps it to a tile. Ignore a stale or missing HUD answer."""
    hit = next(iter(vectors(lines, 'CachedHitLocation').values()), None)
    return hit if hit and on_tile(hit, cursor) else cursor


def aim(out, log, target, echo=print):
    """Puts the game's 3D cursor on the tile of `target` (x, y in world units) and leaves the camera so; returns the
    cursor's place. The cursor is read back and the aim corrected, up to five times: a roof or a prop under the
    corner moves the tile it picks."""
    name, unit = active_unit(out, log)
    point = target
    centred = False
    for attempt in range(6):
        fov, distance, yaw = aim_view(unit, point)
        ask(out, log, [f'console SetOverheadCameraParameters {fov:.2f} {distance} {AIM_PITCH} | SetCameraYaw {yaw:.2f}'])
        cursor = None
        for _ in range(10):         # the camera turns over a second or two: wait until the cursor stays
            lines = ask(out, log, ['wait 1', 'console getall XCom3DCursor Location | getall XComHUD CachedHitLocation'])
            before, cursor = cursor, next(iter(vectors(lines).values()), None)
            if cursor is None: raise RunError('The cursor\'s place did not come back')
            if before and math.dist(before, cursor) < 1: break
        hit = aim_hit(lines, cursor)
        if on_tile(cursor, target):
            # The right tile's edge can be ground beside a raised deck. Centre the ray once before accepting it.
            at_edge = max(abs(hit[i] - cursor[i]) for i in (0, 1)) > TILE / 4
            if not centred and attempt < 5 and distance > AIM_DISTANCE and at_edge:
                point = (point[0] + cursor[0] - hit[0], point[1] + cursor[1] - hit[1])
                centred = True
                continue
            echo(f'{name} at {unit[0]:.0f},{unit[1]:.0f}; cursor on {cursor[0]:.0f},{cursor[1]:.0f},{cursor[2]:.0f}')
            return name, unit, cursor
        point = (point[0] + target[0] - hit[0], point[1] + target[1] - hit[1])
    ask(out, log, ['console ' + PLAY_CAMERA])
    raise RunError(f'The cursor lands on {cursor[0]:.0f},{cursor[1]:.0f}, not on {target[0]:.0f},{target[1]:.0f}')


def goto(out, log, target, wait=40, echo=print):
    """Orders the active soldier to the tile of `target` and waits until he stands; 0 when he is there, else 3."""
    name, start, _ = aim(out, log, target, echo)
    # press and release in two frames: the game counts a right click by the time the button was down
    ask(out, log, ['console Right_Mouse_Button_Press', 'console Right_Mouse_Button_Release'])
    last, until = None, time.monotonic() + wait
    while True:
        lines = ask(out, log, ['wait 1.5', 'console getall XGUnit Location'])
        here = vectors(lines).get(name)
        for line in lines:
            if 'Combat Log Message' in line: echo(re.sub(r'<[^>]+>', '', line.split('Combat Log Message: ', 1)[1]))
        if here and last and on_tile(here, last) and math.dist(here, last) < 1: break
        if time.monotonic() > until: break
        last = here
    ask(out, log, ['console ' + PLAY_CAMERA])
    arrived = bool(here) and on_tile(here, target)
    echo(f'{name} {"stands on" if arrived else "is at"} {here[0]:.0f},{here[1]:.0f},{here[2]:.0f}'
         + ('' if arrived else f', not on {target[0]:.0f},{target[1]:.0f}' + (' (he did not move)' if on_tile(here, start) else '')))
    return 0 if arrived else 3


def set_floor(out, log, floor, echo=print):
    """Sets the storey the game's cursor picks on: 0 the ground (and the inside of a building, its roof cut away),
    higher ones the storeys and roofs above. It is the mouse wheel's count (m_iRequestedFloor), one notch a frame,
    and it stays until it is set again."""
    for _ in range(8):
        lines = ask(out, log, ['console getall XCom3DCursor m_iRequestedFloor'])
        found = next((re.search(r'm_iRequestedFloor = (-?\d+)', line) for line in lines if 'm_iRequestedFloor' in line), None)
        if not found: raise RunError('The cursor\'s floor did not come back')
        now = int(found[1])
        if now == floor:
            echo(f'cursor floor {now}')
            return
        ask(out, log, ['console ' + ('Mouse_Scroll_Up' if now < floor else 'Mouse_Scroll_Down'), 'wait 1'])
    raise RunError(f'The cursor\'s floor stays at {now}, not {floor} (the map has no such storey here?)')


WAVE = re.compile(r'Log:\s+\d+\.\s+(Yes|No)\s+[\d.]+\s+([\d.]+)\s+(\S+)\s+(\S+)\s*$')


def waves(lines):
    """[(volume, wave, owner)] of ListWaves' lines: the sounds the game is playing now."""
    return [(float(m[2]), m[3], m[4]) for m in map(WAVE.search, lines) if m]


def listen(out, log, place, distance=None, echo=print):
    """What the game plays with the camera looking at `place` (x, y, z) from `distance` world units (default: the
    play camera's 1256): [(volume, wave, owner)], loudest first. The game hears from the camera itself, not from
    the place it looks at, so an ambient sound with a reach shorter than the distance is not heard."""
    x, y, z = place
    camera = PLAY_CAMERA if distance is None else f'SetOverheadCameraParameters 70 {distance:g} -45'
    lines = ask(out, log, [f'console ViewLocation {x:g} {y:g} {z:g} | {camera}', 'wait 5', 'console ListWaves',
                           'console RemoveLookAt | ' + PLAY_CAMERA])
    heard = sorted(waves(lines), reverse=True)
    if not any('Total:' in line for line in lines): raise RunError('ListWaves did not answer')
    for volume, wave, owner in heard: echo(f'{volume:.2f}  {wave}  ({owner})')
    echo(f'{len(heard)} sounds playing')
    return heard


def session_game(out, name=None):
    """The copy a session's command talks to: the one named (labpaths.lab_copy), else the one the run wrote into
    <out>\\game.txt, else the folder Steam runs while it is a lab copy."""
    if name is not None: return labpaths.lab_copy(name)
    kept = Path(out) / GAME_FILE
    if kept.is_file(): return Path(kept.read_text(encoding='utf-8').strip())
    return labpaths.lab_copy()


def session_command(argv):
    """send, aim and goto: the commands that talk to a serving run."""
    verb = argv[0]
    ap = argparse.ArgumentParser(prog=f'hidden_game.py {verb}')
    ap.add_argument('out', type=Path, help="the serving run's out folder")
    if verb == 'send':
        ap.description = 'Hand steps to a serving run and wait for them.'
        ap.add_argument('steps', nargs='+', help='the steps (GameRemote.cs lists them)')
    elif verb == 'listen':
        ap.description = 'List the sounds the game plays with the camera looking at a place.'
        ap.add_argument('x', type=float, help='the place the camera looks at, in world units')
        ap.add_argument('y', type=float)
        ap.add_argument('z', type=float)
        ap.add_argument('--distance', type=float, help='how far the camera is from the place (default 1256, the '
                        'play camera; the game hears from the camera)')
    else:
        ap.description = ('Order the active soldier to a tile and wait until he stands there.' if verb == 'goto' else
                          'Put the game\'s 3D cursor on a tile (for a console command that works at the cursor), do '
                          'the steps, and put the camera back.')
        ap.add_argument('x', type=float, help='the tile\'s place in world units (a tile is 96 wide)')
        ap.add_argument('y', type=float)
        if verb == 'aim': ap.add_argument('steps', nargs='*', help='steps to do while the cursor is there')
        ap.add_argument('--floor', type=int, help='the storey to pick on first: 0 the ground and the inside of a '
                        'building, higher ones the storeys and roofs above (it stays set). For a distant deck '
                        'the camera pulls back. Check the reported cursor height before assuming a floor was hit.')
    ap.add_argument('--game', help='the lab copy: its copy\'s name (lab, lab3) or its folder (default: the one the run '
                    'wrote into <out>\\game.txt, else the folder Steam runs when it is a lab copy)')
    ap.add_argument('--wait', type=int, default=300 if verb == 'send' else 40, help='seconds to wait')
    args = ap.parse_args(argv[1:])
    try:
        log = session_game(args.out, args.game) / 'XEW' / 'XComGame' / 'Logs' / 'Launch.log'
        if verb == 'send': return send(args.out, args.steps, log, args.wait)
        if verb == 'listen':
            listen(args.out, log, (args.x, args.y, args.z), args.distance)
            return 0
        if getattr(args, 'floor', None) is not None: set_floor(args.out, log, args.floor)
        if verb == 'goto': return goto(args.out, log, (args.x, args.y), args.wait)
        aim(args.out, log, (args.x, args.y))
        code = send(args.out, args.steps, log, 300) if args.steps else 0
        ask(args.out, log, ['console ' + PLAY_CAMERA])
        return code
    except (RunError, ValueError, OSError) as error:
        print(f'FAIL: {error}')
        return 2


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    if argv[:1] in (['send'], ['aim'], ['goto'], ['listen']): return session_command(argv)
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--map', help='start a battle on this map (Play in game\'s commands, the game\'s own squad)')
    ap.add_argument('--squad', type=Path, help='with --map: a file holding the squad to land, the value of m_aSoldiers '
                    '(squadrecords.squad_text; tools/viewer/tests/squad_default_lwr.txt is the default test squad '
                    "for LWR). The game's own squad for this path can't walk (T-43)")
    ap.add_argument('--saving', action='store_true', help='a battle that can be saved and loaded: the game starts at '
                    'its main menu, logs in, and the first steps open the battle there by a key (F-89)')
    ap.add_argument('--no-aliens', action='store_true', help='with --map: a battle without aliens')
    ap.add_argument('--stand-in-input', action='store_true', help='give the game the stand-in mouse and keyboard even '
                    'where Windows has them, to check the stand-in (it is given by itself when Windows has none; T-45)')
    ap.add_argument('--crash-log', action='store_true', help='put the stand-in DLL beside the game to log the run\'s '
                    'first faults to <out>\\input.log, printed at the end: the module and offset, the registers and the '
                    'stack\'s module addresses (a crash on a thread of the game\'s own leaves no word in its log; T-46)')
    ap.add_argument('--play-file', type=Path, help='a commands file to start with, as it is, instead of --map')
    ap.add_argument('--step', action='append', default=[], help='a step (GameRemote.cs lists them); may be repeated')
    ap.add_argument('--steps', type=Path, help='a file of steps, one a line, done before any --step')
    ap.add_argument('--serve', type=int, metavar='IDLE', help='after the steps, take more from `send` until a quit '
                    'step or IDLE seconds without one')
    ap.add_argument('--out', type=Path, help='the folder for shots and logs (default <lab>\\hidden-runs\\<time>)')
    ap.add_argument('--res', default='1280x720', help='the size the game renders at (default 1280x720)')
    ap.add_argument('--timeout', type=int, default=900, help='seconds after which the run is ended (default 900)')
    ap.add_argument('--game', help='the lab copy: its copy\'s name (lab: LWR 2.x, lab3: LWR v3 beta) or its folder '
                    '(default: the folder Steam runs, only while it is a lab copy)')
    args = ap.parse_args(argv)
    try:
        if args.map and args.play_file: raise RunError('Give --map or --play-file, not both')
        size = re.fullmatch(r'(\d{3,5})x(\d{3,5})', args.res)
        if not size: raise RunError(f'{args.res!r} is not a size such as 1280x720')
        lines = (args.steps.read_text(encoding='utf-8').splitlines() if args.steps else []) + args.step
        if args.serve: lines.append(f'serve {args.serve}')
        play = None
        squad = args.squad.read_text(encoding='ascii').strip() if args.squad else None
        if args.map: play = gamelaunch.play_text(args.map, squad=squad, aliens=not args.no_aliens)
        elif args.play_file: play = args.play_file.read_text(encoding='ascii')
        lab = labpaths.lab_root()
        game = labpaths.lab_copy(args.game)
        note = labpaths.copy_note(game)
        if note: print(note)
        out = args.out or Path(lab) / 'hidden-runs' / datetime.now().strftime('%Y%m%d-%H%M%S')
        code, changed = run(game, lab, lines, out, play, (int(size[1]), int(size[2])), args.timeout, saving=args.saving,
                            stand_in_input=args.stand_in_input, crash_log=args.crash_log)
    except (RunError, gamelaunch.LaunchError, ValueError, OSError) as error:
        print(f'FAIL: {error}')
        return 2
    if changed: print('put back: ' + ', '.join(changed))
    if code == 124: print(f'FAIL: the run did not finish in {args.timeout} s and was ended')
    print(f'{"done" if code == 0 else f"FAIL (exit {code})"}: {out}')
    return code


if __name__ == '__main__':
    sys.exit(main())
