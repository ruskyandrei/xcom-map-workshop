"""The folders of this computer that the lab tools use, from the editor settings (tools/viewer/settings.py).

No checked-in file names a folder of one computer: the lab tools take theirs from the settings file
(<Documents>\\XCOM Map Workshop\\settings.json, or the file XCOM_MAP_WORKSHOP_SETTINGS names), set with
`python tools/viewer/viewer.py settings --lab <folder> --udk <folder> --lwr <folder>`:

- lab: our lab's working folder (logs, bake fixtures, patchtool work, snapshots, compiled helpers in bin, re);
- udk: UDK 2011-09 with the XComGame stubs;
- lwr: the LWR install, or the folder holding the game folders (Steam's steamapps\\common), where
  tools/lab/switch_install.ps1 swaps the lab copy and LWR in and out of XCom-Enemy-Unknown.

Each function reads the settings when it is called, never at import, and raises ValueError saying how to set a
missing one; configured() and lwr_cooked() give None instead, for defaults that may be absent (the unit tests).
tools/lab/LabSettings.ps1 does the same for the PowerShell scripts.

It is also the one home of the game copies side by side in <Steam common> (copy_kind, copies, lab_copy): which one
a lab tool works on. A tool given no copy takes the folder Steam runs only while that is a lab copy; the user's own
copies (their LWR, their LWR v3) are never taken by a default.
"""
import os
from pathlib import Path
import re
import sys

VIEWER = Path(__file__).resolve().parents[1] / 'viewer'
if str(VIEWER) not in sys.path:
    sys.path.append(str(VIEWER))
import settings  # noqa: E402


def lab_root():
    """Our lab's working folder (the lab setting)."""
    return settings.require(settings.load_settings(), 'lab')


def udk():
    """UDK 2011-09 (the udk setting)."""
    return settings.require(settings.load_settings(), 'udk')


def steam_common():
    """The folder holding the installs side by side: the lwr setting when it holds game folders, else the parent of
    the game folder it names."""
    lwr = settings.require(settings.load_settings(), 'lwr')
    return lwr.parent if settings.is_game(lwr) else lwr


def active_game():
    """The game folder Steam runs, <Steam common>\\XCom-Enemy-Unknown: the lab copy while its root holds the marker
    XComLab-copy.txt (switch_install.ps1 lab), else LWR itself."""
    return steam_common() / settings.STEAM_NAME


# The copies (switch_install.ps1's Kind): a game folder with no marker is 'lwr' (the live install), one whose marker
# has no copy= line 'lab' (the LWR 2.x lab copy), else the marker's copy= value: 'lab3' the LWR v3 lab copy, 'lwr3'
# the user's own LWR v3 copy. LAB_KINDS are the ones that are ours to run, stage into and change.
LAB_KINDS = ('lab', 'lab3')


def copy_kind(folder):
    """A game folder's copy: 'lwr' with no XComLab-copy.txt, else its `copy=` line's value (lower case), else 'lab'."""
    marker = Path(folder) / settings.LAB_MARKER
    if not marker.is_file():
        return 'lwr'
    for line in marker.read_text(encoding='utf-8', errors='replace').splitlines():
        found = re.match(r'\s*copy\s*=(.*)', line, re.I)      # (PowerShell's -match, as switch_install.ps1 reads it)
        if found:
            return found.group(1).strip().lower()
    return 'lab'


def copies(common=None):
    """{folder: kind} of the game folders XCom-Enemy-Unknown* side by side in <Steam common> (the active one and the
    parked ones), in name order."""
    common = steam_common() if common is None else Path(common)
    return {p: copy_kind(p) for p in sorted(common.glob(settings.STEAM_NAME + '*')) if p.is_dir() and settings.is_game(p)}


def _listed(found):
    return ', '.join(f'{kind} ({folder.name})' for folder, kind in found.items())


def lab_copy(name=None):
    """The game folder a lab tool works on: `name` a folder (it must hold XComLab-copy.txt; a copy that is not a lab
    copy is taken only this way, and copy_note says so), or a copy's name (lab, lab3: that copy, active or parked); with
    none, the folder Steam runs, only while it is a lab copy. Raises ValueError with one sentence saying what is there
    and how to name a copy: a tool never picks another copy by itself."""
    if name is not None and (Path(name).is_dir() or any(c in str(name) for c in '\\/:')):
        folder = Path(name)
        if not folder.is_dir():
            raise ValueError(f'No folder {folder}')
        if not (folder / settings.LAB_MARKER).is_file():
            raise ValueError(f'{folder} has no {settings.LAB_MARKER}: it is no lab copy, and the lab tools work only on one')
        return folder
    common = steam_common()
    found = copies(common)
    labs = {f: k for f, k in found.items() if k in LAB_KINDS}
    if name is None:
        active = common / settings.STEAM_NAME
        if found.get(active) in LAB_KINDS:
            return active
        runs = (f'Steam runs {active.name}, which is the copy {found[active]}, not a lab copy' if active in found
                else f'{common} has no {active.name} now')
        if not labs:
            raise ValueError(f'No lab copy to use: {runs}, and {common} has no lab copy (a game folder with '
                             f'{settings.LAB_MARKER}): see .claude/skills/game-test/SETUP.md section 4.4.')
        raise ValueError(f'No lab copy to use: {runs}. Lab copies here: {_listed(labs)}. Name one with '
                         + ' or '.join(f'--game {k}' for k in dict.fromkeys(labs.values())) + '.')
    kind = str(name).lower()
    if kind not in LAB_KINDS:
        there = [f for f, k in found.items() if k == kind]
        if there:
            raise ValueError(f'{kind} ({there[0].name}) is not a lab copy: a lab tool takes it only by its folder')
        raise ValueError(f'No copy named {name} under {common}: there are {_listed(found) or "none"}.')
    mine = [f for f, k in labs.items() if k == kind]
    if not mine:
        raise ValueError(f'No copy named {name} under {common}: there are {_listed(found) or "none"}.')
    active = common / settings.STEAM_NAME
    return active if active in mine else mine[0]


def copy_note(folder):
    """A line to print when `folder` is a copy that is not a lab copy (taken by its folder), else None."""
    kind = copy_kind(folder)
    return None if kind in LAB_KINDS else f'note: {folder} is the copy {kind}, not a lab copy'


def lwr_game():
    """The LWR install's game folder, never the lab copy (settings.lwr_game)."""
    game, note = settings.lwr_game(settings.load_settings())
    if game is None:
        raise ValueError(note)
    return game


def configured(key, *parts):
    """A setting's folder joined with `parts`, or None when it is unset or the settings can't be read."""
    folder = settings.configured(key)
    return None if folder is None else folder.joinpath(*parts)


COOKED_ENV = 'XCOM_COOKED'      # one variable for one folder (review finding 58)


def cooked_override():
    """The CookedPCConsole folder XCOM_COOKED names in place of the settings', or None."""
    folder = os.environ.get(COOKED_ENV)
    return Path(folder) if folder else None


def lwr_cooked(name=None):
    """The CookedPCConsole the tests and the catalogue builders read (or the file `name` in it): the folder XCOM_COOKED
    names, else the LWR install's EW one from the settings; None when neither is there."""
    folder = cooked_override() or settings.lwr_cooked()
    return folder if folder is None or name is None else folder / name


def test_file(env, default, what):
    """For the unit tests: (the file or None, why a test without it skips). The file is the one the environment
    variable `env` names, else `default` (from configured() or lwr_cooked(), None when the settings lack it). Tests
    skip with @unittest.skipUnless(path and path.exists(), reason)."""
    if os.environ.get(env):
        path = Path(os.environ[env])
        return path, f'{what} not found at {path} (from {env})'
    if default is None:
        name = env or 'XCOM_COOKED'
        return None, f'{what} not configured: set {name}, or the settings (python tools/viewer/viewer.py settings)'
    return Path(default), f'{what} not found at {default}'


def install_map(name):
    """For the unit tests: the package `name` (a map or stream, no extension) of the configured install, as
    test_file gives it: (the file or None, why a test without it skips). XCOM_COOKED names another CookedPCConsole
    folder to take it from."""
    if cooked_override():
        path = cooked_override() / (name + '.upk')
        return path, f'{name}.upk not found at {path} (from {COOKED_ENV})'
    return test_file('', lwr_cooked(name + '.upk'), name + '.upk')
