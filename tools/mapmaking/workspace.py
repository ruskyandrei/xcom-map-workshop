"""An agent's workspace: a folder of the user's own, outside the editor, where an agent makes maps (the agent map
making plan, sections 2 and 3).

    <workspace>/
      AGENTS.md  CLAUDE.md  README.md       instructions for the agent and its user        (managed)
      mapmaker.cmd and mapmaker.sh          run this editor's mapmaker here                (managed)
      .agents/skills/                       map-making and map-review, for Codex          (managed)
      .claude/skills/                       the same files, for Claude Code                (managed)
      LESSONS.md                            what this user's maps taught                   (the user's)
      maps/<key>/                           one map each: brief, generator, sources, runs  (the user's)
      .mapmaker/
        workspace.json                      the format, the editor and what it manages (each file's SHA-256)
        settings.json                       the settings its test server reads (XCOM_MAP_WORKSHOP_SETTINGS)
        cache/ projects/ builds/ prefabs/ imported/ assets/ install/ logs/ squad.json     the test server's own stores
        server.json  server.lock            its running test server (workspace_server.py)

A managed file is the editor's: `skill update` (and `init` again) replaces it only while it is as the editor wrote
it. One changed by hand is kept, and the editor's newer text is put beside the state in `.mapmaker/incoming/` for the
user to compare. Nothing else in the workspace is ever written by an update: not the lessons, not a map's folder.

The workspace keeps stores of its own, so nothing an agent tries reaches the user's projects, builds or prefabs: only
the commands that take --editor do, one project at a time (project_patch.py).

`init` makes a workspace or finds one. Given no folder it takes the default, `XCOM map workspace` in the user's
Documents, so a session that starts from the installed editor alone (its AGENTS.md) finds the same one each time. It
never writes inside the editor's installation, and makes a workspace only of a folder that is new or empty (or holds
no more than an agent client leaves in a folder it is opened in), or that an earlier init began and did not finish.
"""
import hashlib
import json
import os
import shlex
from pathlib import Path
import shutil
import sys

import paths
paths.use('viewer')
import atomic_files  # noqa: E402
import settings as editor_settings  # noqa: E402
from version import NAME, VERSION  # noqa: E402

from command_results import CONFLICT, UNAVAILABLE, USAGE, Result, Stop

FORMAT = 1                      # raised when a workspace's layout changes so that an older mapmaker would misread it
STATE = '.mapmaker'
HERE = Path(__file__).resolve().parent
SKILL = HERE / 'skill'
REVIEW_SKILL = HERE / 'map-review'
TEMPLATES = HERE / 'templates'
EXAMPLES = HERE / 'examples'
AGENT_SKILLS = ('.agents/skills', '.claude/skills')
SKILL_HOMES = tuple(home + '/map-making' for home in AGENT_SKILLS)
REVIEW_HOMES = tuple(home + '/map-review' for home in AGENT_SKILLS)
INSTRUCTIONS = ('AGENTS.md', 'CLAUDE.md', 'README.md')
LAUNCHER = 'mapmaker.cmd'
BASH_LAUNCHER = 'mapmaker.sh'
LESSONS = 'LESSONS.md'
STORES = ('cache', 'projects', 'builds', 'prefabs', 'imported', 'assets', 'install', 'logs')
SETTING_OF = {'cache': 'cache', 'projects': 'projects', 'builds': 'output', 'prefabs': 'prefabs', 'imported': 'imported',
              'assets': 'assets'}
DEFAULT_NAME = 'XCOM map workspace'     # the default workspace's folder, in the user's Documents
# what an agent client or Windows leaves in a folder it is opened in, which leaves the folder empty for init: Claude
# Code's settings for that folder (its .claude folder holding only them), a folder's desktop.ini and thumbnails
CLIENT_FILES = {'.claude': ('settings.json', 'settings.local.json')}
SYSTEM_FILES = ('desktop.ini', 'thumbs.db')


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class Workspace:
    """The folders and files of one workspace; `load()` reads what it records."""

    def __init__(self, root):
        self.root = Path(root).resolve()
        self.state = self.root / STATE
        self.manifest_file = self.state / 'workspace.json'
        self.settings_file = self.state / 'settings.json'
        self.server_record = self.state / 'server.json'
        self.server_lock = self.state / 'server.lock'
        self.server_users = self.state / 'server-users'
        self.squad = self.state / 'squad.json'
        self.maps = self.root / 'maps'
        for name in STORES:
            setattr(self, name, self.state / name)

    def exists(self):
        return self.manifest_file.is_file()

    def load(self):
        try:
            manifest = json.loads(self.manifest_file.read_text(encoding='utf-8'))
        except PermissionError as error:
            # (a file another session wrote, closed to this one: a sandbox's, most often; making it again won't help)
            raise Stop(UNAVAILABLE, 'this session may not read the workspace\'s record (%s)' % error, code='unreadable',
                       next='check that this session may read and write %s (an agent\'s sandbox can keep it from files '
                       'another session or its server wrote), then mapmaker doctor' % self.root)
        except (OSError, ValueError) as error:
            raise Stop(UNAVAILABLE, '%s is not a workspace this mapmaker can read (%s)' % (self.root, error),
                       next=('Keep the maps and stores. Restore %s from a known good backup or repair the JSON, '
                             'then run mapmaker doctor.' % self.manifest_file if self.manifest_file.exists() else
                             'mapmaker init "%s"' % self.root))
        if not isinstance(manifest, dict) or not isinstance(manifest.get('format'), int):
            raise Stop(UNAVAILABLE, '%s does not hold a workspace record' % self.manifest_file)
        if manifest['format'] > FORMAT:
            raise Stop(UNAVAILABLE, 'the workspace %s was made by a newer editor (%s, workspace format %d; this is %s, '
                       'format %d)' % (self.root, manifest.get('editor'), manifest['format'], VERSION, FORMAT),
                       next='run the mapmaker.cmd of the newer editor, or install it')
        return manifest

    def settings(self):
        """The workspace's settings, as its test server reads them. A store its file does not name is the workspace's
        own folder (as the server's command line names each store the server reads: workspace_server.command), never
        the editor's default: a workspace made before the asset library has no `assets` in its file, and that default
        is the user's own library in Documents."""
        settings = editor_settings.load_settings(self.settings_file)
        named = json.loads(self.settings_file.read_text(encoding='utf-8')) if self.settings_file.is_file() else {}
        for name, key in SETTING_OF.items():
            if named.get(key) is None:
                settings[key] = getattr(self, name)
        return settings

    def environment(self, base=None):
        """The environment a tool of this workspace runs in: its settings file in place of the user's."""
        return dict(base if base is not None else os.environ, XCOM_MAP_WORKSHOP_SETTINGS=str(self.settings_file))

    def map_folder(self, key):
        return self.maps / check_key(key)


def check_key(key):
    """A map's local key: a folder name of letters, digits, - and _ (so it is a safe path on its own)."""
    if not isinstance(key, str) or not key or len(key) > 64 or not all(c.isalnum() and c.isascii() or c in '-_' for c in key):
        raise Stop(USAGE, 'a map\'s key is 1 to 64 letters, digits, - or _ (it names its folder under maps/): %r' % (key,))
    return key


def find(start=None):
    """The workspace the folder `start` (default: the current one) is in, or None."""
    here = Path(start or os.getcwd()).resolve()
    for folder in (here, *here.parents):
        if (folder / STATE / 'workspace.json').is_file():
            return Workspace(folder)
    return None


def located(args=None):
    """The workspace a command works in, its record not read yet: its --workspace, else the one the current folder is
    in. Stop when there is none."""
    given = getattr(args, 'workspace', None)
    ws = Workspace(given) if given is not None else find()
    if ws is None or not ws.exists():
        raise Stop(UNAVAILABLE, '%s is not in a workspace' % (given or Path.cwd()), code='no-workspace',
                   next='mapmaker init [<folder>] makes or finds one (with no folder: %s in Documents); then read its '
                   'AGENTS.md and run its own mapmaker.cmd there (or pass --workspace <folder>)' % DEFAULT_NAME)
    return ws


def current(args=None):
    """The workspace a command works in (located), its record read. Stop when there is none or it can't be read."""
    ws = located(args)
    ws.load()
    return ws


# ---- what the editor manages in a workspace ------------------------------------------------------------------------

def launcher_command(python=None, script=None):
    """What a workspace's launcher runs: this Python and this mapmaker (a release's bundled one, or a checkout's)."""
    return dict(python=str(Path(python or sys.executable).resolve()), script=str(Path(script or HERE / 'mapmaker.py').resolve()))


def launcher_text(command):
    """mapmaker.cmd for a workspace: the editor's Python and mapmaker, the workspace named by the launcher's own
    folder, the caller's folder and arguments as they are, and the command's exit status passed on. Paths with
    characters outside ASCII are written as UTF-8 under code page 65001, which is put back before it ends."""
    line = '"%s" -B "%s" --workspace "%%~dp0." %%*' % (command['python'], command['script'])
    plain = all(ord(c) < 128 for c in line)
    lines = ['@echo off', 'rem XCOM Map Workshop: the map maker\'s commands for this workspace (written by mapmaker init;',
             'rem  run it again from the editor\'s folder if the editor moved).']
    if plain:
        lines += [line, 'exit /b %ERRORLEVEL%']
    else:
        lines += ['setlocal', 'for /f "tokens=2 delims=:." %%a in (\'chcp\') do set "MAPMAKER_CP=%%a"', 'chcp 65001 >nul', line,
                  'set "MAPMAKER_RC=%ERRORLEVEL%"', 'chcp %MAPMAKER_CP% >nul', 'exit /b %MAPMAKER_RC%']
    return '\r\n'.join(lines) + '\r\n'


def bash_launcher(command):
    """Git Bash can lose quotes before a .cmd file even starts (F-655). Invoke Python directly."""
    python, script = (shlex.quote(Path(command[key]).as_posix()) for key in ('python', 'script'))
    return ('#!/usr/bin/env bash\n'
            'workspace=$(CDPATH= cd -P -- "$(dirname -- "$0")" && pwd -P) || exit 4\n'
            'if command -v cygpath >/dev/null; then workspace=$(cygpath -w "$workspace") || exit 4; fi\n'
            f'exec {python} -B {script} --workspace "$workspace" "$@"\n')


def skill_files(skill=SKILL):
    """The skill's files, {path under the skill: bytes}; SKILL.md must be among them."""
    files = {p.relative_to(skill).as_posix(): p.read_bytes() for p in sorted(skill.rglob('*')) if p.is_file()}
    if 'SKILL.md' not in files:
        name = 'map-making' if skill.name == 'skill' else skill.name
        raise Stop(UNAVAILABLE, 'this editor has no %s skill (%s is missing): install it again' % (name, skill / 'SKILL.md'))
    return files


def skill_version(files):
    """One name for a skill's text: the first 12 digits of the hash of its files' names and bytes."""
    digest = hashlib.sha256()
    for name in sorted(files):
        digest.update(name.encode('utf-8') + b'\0' + sha256(files[name]).encode('ascii') + b'\0')
    return digest.hexdigest()[:12]


def example_files(examples=None):
    """The worked examples a workspace gets, {path under the examples folder: bytes}: what EXAMPLES.txt there lists
    (one path a line, a file or a folder of the examples folder; # starts a comment). None listed, or no list: none."""
    examples = EXAMPLES if examples is None else examples
    listed = examples / 'EXAMPLES.txt'
    if not listed.is_file():
        return {}
    out = {}
    for line in listed.read_text(encoding='utf-8').splitlines():
        name = line.split('#')[0].strip()
        if not name: continue
        path = (examples / name).resolve()
        if examples.resolve() not in path.parents or not path.exists():
            raise Stop(UNAVAILABLE, 'this editor\'s examples list names %r, which is not among them: install it again' % name)
        for file in ([path] if path.is_file() else sorted(path.rglob('*'))):
            if file.is_file() and '__pycache__' not in file.parts and file.suffix != '.pyc':
                out[file.relative_to(examples.resolve()).as_posix()] = file.read_bytes()
    return out


def managed_files(command, skill=SKILL, templates=TEMPLATES, examples=None, review=REVIEW_SKILL):
    """Every file the editor manages in a workspace, {path under the workspace: bytes}: both skills for each
    agent, the instructions, the launcher and the worked examples."""
    out = {'examples/%s' % name: data for name, data in example_files(examples).items()}
    for source, homes in ((skill, SKILL_HOMES), (review, REVIEW_HOMES)):
        files = skill_files(source)
        for home in homes:
            for name, data in files.items():
                out['%s/%s' % (home, name)] = data
    for name in INSTRUCTIONS:
        out[name] = (templates / name).read_bytes()
    out[LAUNCHER] = launcher_text(command).encode('utf-8')
    out[BASH_LAUNCHER] = bash_launcher(command).encode('utf-8')
    return out


# ---- init ----------------------------------------------------------------------------------------------------------

def _inside(path, folder):
    try:
        Path(path).resolve().relative_to(Path(folder).resolve())
        return True
    except ValueError:
        return False


def installation():
    """The editor's own folder: a release's installed folder (the one holding mapmaker.cmd and python), or a
    checkout. Nothing is written inside it: an update of the editor replaces it."""
    return HERE.parents[1]


def default_folder():
    """The folder `init` takes when it is given none: DEFAULT_NAME in the user's Documents (as Windows names that
    folder), outside the editor and its stores."""
    return editor_settings.documents() / DEFAULT_NAME


def check_outside_installation(root, install=None):
    """Stop unless `root` is clear of the editor's installation: neither inside it nor holding it."""
    install = installation() if install is None else Path(install)
    if _inside(root, install) or _inside(install, root):
        raise Stop(USAGE, '%s is in, or holds, the editor\'s installation (%s), where nothing is written: an update of '
                   'the editor replaces that folder. A workspace is a folder of the user\'s own, outside it' % (root, install),
                   code='inside-installation', next='mapmaker init "%s" (the default workspace), or name another folder '
                   'outside %s' % (default_folder(), install))


def client_only(entry):
    """Whether a folder's entry is one that an agent client or Windows leaves in any folder it is opened in."""
    if entry.name.lower() in SYSTEM_FILES and entry.is_file():
        return True
    allowed = CLIENT_FILES.get(entry.name)
    if allowed is None or not entry.is_dir():
        return False
    return all(p.is_file() and p.name in allowed for p in entry.iterdir())


def unfinished(root):
    """Whether `root` is a workspace an earlier init began and did not finish: its settings written, its record not
    yet, no map in it, and nothing beside what init writes."""
    if not (root / STATE / 'settings.json').is_file() or (root / STATE / 'workspace.json').exists():
        return False
    ours = {STATE, 'maps', 'examples', '.agents', '.claude', LESSONS, LAUNCHER, BASH_LAUNCHER, *INSTRUCTIONS}
    if (root / 'maps').is_dir() and any((root / 'maps').iterdir()):
        return False
    return all(entry.name in ours or client_only(entry) for entry in root.iterdir())


def folder_state(root):
    """What `root` is to init: 'workspace', 'new' (not there), 'empty' (nothing in it but what client_only allows),
    'unfinished' (an init cut short) or 'other' (anything else: never made a workspace)."""
    ws = Workspace(root)
    if ws.exists(): return 'workspace'
    if not ws.root.exists(): return 'new'
    if not ws.root.is_dir(): return 'other'
    if all(client_only(entry) for entry in ws.root.iterdir()): return 'empty'
    return 'unfinished' if unfinished(ws.root) else 'other'


def user_stores():
    """The user's own folders a workspace must stay clear of, {what: folder}: the editor's stores as the user's
    settings name them, and the editor's own folder. Unreadable settings name none."""
    out = {'the editor\'s own folder': installation()}
    try:
        settings = editor_settings.load_settings()
    except (OSError, ValueError):
        return out
    for key, what in (('projects', 'projects'), ('output', 'builds'), ('prefabs', 'prefab library'),
                      ('imported', 'imported maps'), ('assets', 'assets library'), ('cache', 'cache')):
        if settings.get(key): out['the editor\'s %s folder' % what] = settings[key]
    return out


def check_place(root, stores=None):
    """Stop unless `root` is clear of the user's stores: neither inside one nor holding one."""
    for what, folder in (user_stores() if stores is None else stores).items():
        if _inside(root, folder) or _inside(folder, root):
            raise Stop(USAGE, 'a workspace is a folder of its own: %s is in, or holds, %s (%s)' % (root, what, folder),
                       next='choose a new folder elsewhere, such as one under Documents')


def game_setting(given=None):
    """The game install a new workspace reads: `given`, else the one the user's editor is set to. Stop when there is
    none or it is not a game folder."""
    if given is None:
        try:
            given = editor_settings.game_setting(editor_settings.load_settings())
        except (OSError, ValueError) as error:
            raise Stop(UNAVAILABLE, 'the editor\'s settings can\'t be read (%s)' % error, next='pass --game <the game folder>')
        if given is None:
            raise Stop(UNAVAILABLE, 'the editor has no game install set yet', code='no-game',
                       next='start the editor once and choose the game folder, or pass --game <the game folder>')
    game, note = editor_settings.resolve_game(given)
    if game is None:
        raise Stop(UNAVAILABLE, 'not a game install: %s' % note, code='no-game', next='pass --game <the game folder>')
    return Path(given).resolve(), game


def where_to_read(ws):
    """Keep the original map-making paths in skills. List optional review paths separately."""
    return dict(workspace=str(ws.root), instructions=str(ws.root / 'AGENTS.md'),
                skills=[str(ws.root / home / 'SKILL.md') for home in SKILL_HOMES],
                reviewSkills=[str(ws.root / home / 'SKILL.md') for home in REVIEW_HOMES],
                launcher=str(ws.root / LAUNCHER), bashLauncher=str(ws.root / BASH_LAUNCHER))


def init(folder=None, game=None, command=None, stores=None, install=None):
    """Make `folder` (default: default_folder()) a workspace, or find the workspace that is there and bring it up to
    date with this editor (its launcher bound to it again). Gives a Result whose data says what to read next. Never
    writes inside the editor's installation (`install`: installation()); a folder that holds anything else is left
    alone."""
    ws = Workspace(default_folder() if folder is None else folder)
    result = Result('init', str(ws.root))
    command = command or launcher_command()
    check_outside_installation(ws.root, install)
    try:
        state = folder_state(ws.root)
    except OSError as error:
        raise Stop(UNAVAILABLE, '%s can\'t be read by this session (%s): nothing was written there' % (ws.root, error),
                   code='unreadable', next='check that this session may read and write there (an agent\'s sandbox '
                   'may keep it out), or name another folder')
    result.data.update(where_to_read(ws), found=state)
    read_next = ('read %s and the appropriate SKILL.md (map-making for map work, map-review only on request), '
                 'then run the workspace\'s own %s from that folder' % (ws.root / 'AGENTS.md', LAUNCHER))
    if state == 'workspace':
        manifest = ws.load()
        if game is not None:
            setting, _ = game_setting(game)
            editor_settings.save_settings({'game': setting}, ws.settings_file)
        report = update(ws, apply=True, command=command)
        result.merge(report)
        result.summary = 'The workspace was there already: brought up to date with %s %s.' % (NAME, VERSION)
        if manifest.get('launcher') != command:
            result.note('rebound', 'the launcher now runs %s' % command['script'])
        result.next = read_next
        return result
    if state == 'other':
        raise Stop(CONFLICT, '%s is not empty and is not a workspace: nothing was written there' % ws.root,
                   code='not-empty', next='name a new or empty folder%s' % (
                       ', such as "%s"' % default_folder() if ws.root != default_folder().resolve() else ' (this is the '
                       'default workspace\'s place, taken by something else)'))
    check_place(ws.root, stores)
    setting, found = game_setting(game)
    if state == 'unfinished':
        result.note('finished', 'an earlier init of this folder stopped before it ended: it is finished now')
    for name in STORES:
        getattr(ws, name).mkdir(parents=True, exist_ok=True)
    ws.maps.mkdir(exist_ok=True)
    atomic_files.write_text(ws.settings_file, json.dumps(
        {'game': str(setting), **{key: str(getattr(ws, name)) for name, key in SETTING_OF.items()}}, indent=2) + '\n')
    lessons = ws.root / LESSONS
    if not lessons.exists():
        atomic_files.write_bytes(lessons, (TEMPLATES / LESSONS).read_bytes())
    report = update(ws, apply=True, command=command, fresh=True)
    result.merge(report)
    result.summary = 'A workspace for %s %s, reading the game at %s.' % (NAME, VERSION, found)
    result.next = '%s (a person: open an agent in %s and describe the map you want)' % (read_next, ws.root)
    return result


# ---- updates -------------------------------------------------------------------------------------------------------

def plan_update(ws, fresh_files, recorded):
    """What an update would do to each managed file, {path: action}:
    current   as the editor has it now
    add       not there, and never written before
    update    as an earlier editor wrote it: replaced
    restore   written before and gone since: put back
    remove    as written, and the editor has it no more: taken away
    kept      changed by hand, and the editor's text is as it was: nothing to do
    conflict  changed by hand (or someone else's file), and the editor's text differs: kept, the editor's put in
              .mapmaker/incoming for comparing
    """
    plan = {}
    for name in sorted(set(fresh_files) | set(recorded)):
        path = ws.root / name
        disk = sha256(path.read_bytes()) if path.is_file() else None
        new = sha256(fresh_files[name]) if name in fresh_files else None
        old = recorded.get(name)
        if new is None:
            plan[name] = 'remove' if disk == old else 'kept' if disk is not None else 'current'
        elif disk == new: plan[name] = 'current'
        elif disk is None: plan[name] = 'restore' if old is not None else 'add'
        elif disk == old: plan[name] = 'update'
        else: plan[name] = 'kept' if new == old else 'conflict'
    return plan


def update(ws, apply=False, command=None, skill=SKILL, templates=TEMPLATES, fresh=False, review=REVIEW_SKILL):
    """`skill update`: bring the managed files up to this editor's. Without `apply` it only says what it would do.
    The new files are all written to .mapmaker/staged first and then moved into place one by one, the record last:
    an update cut short is finished by running it again."""
    result = Result('skill update', str(ws.root))
    manifest = {} if fresh else ws.load()
    command = command or launcher_command()
    files = managed_files(command, skill, templates, review=review)
    recorded = dict(manifest.get('managed') or {})
    plan = plan_update(ws, files, recorded)
    words = {'add': 'new', 'update': 'updated', 'restore': 'put back', 'remove': 'removed', 'kept': 'yours, kept',
             'conflict': 'yours, kept; the editor\'s is in %s/incoming' % STATE}
    for name, action in plan.items():
        if action == 'current': continue
        if action == 'conflict':
            result.warn('changed-by-hand', '%s was changed here and the editor has a newer text: yours is kept' % name, name)
        elif action == 'kept':
            result.note('changed-by-hand', '%s was changed here: kept' % name, name)
        else:
            result.note(action, '%s: %s' % (name, words[action] if apply else 'would be ' + words[action]), name)
    changes = [n for n, a in plan.items() if a not in ('current', 'kept')]
    result.data.update(skill=skill_version(skill_files(skill)), reviewSkill=skill_version(skill_files(review)),
                       editor=VERSION, applied=bool(apply),
                       actions={a: sum(1 for v in plan.values() if v == a) for a in sorted(set(plan.values()))})
    if not apply:
        result.summary = ('Nothing to update.' if not changes else '%d file(s) would change.' % len(changes))
        if changes: result.next = 'mapmaker skill update --apply'
        return result
    staged = ws.state / 'staged'
    incoming = ws.state / 'incoming'
    shutil.rmtree(staged, ignore_errors=True)
    shutil.rmtree(incoming, ignore_errors=True)
    for name, action in plan.items():           # staged whole before anything in the workspace changes
        if action in ('add', 'update', 'restore', 'conflict'):
            target = (incoming if action == 'conflict' else staged) / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(files[name])
    for name, action in plan.items():
        path = ws.root / name
        if action in ('add', 'update', 'restore'):
            path.parent.mkdir(parents=True, exist_ok=True)
            atomic_files.replace(staged / name, path)
            recorded[name] = sha256(files[name])
        elif action == 'remove':
            path.unlink(missing_ok=True)
            recorded.pop(name, None)
        elif action == 'current':
            if name in files: recorded[name] = sha256(files[name])
            else: recorded.pop(name, None)
        # kept, conflict: the record still says what the editor last wrote, so a later update knows it was changed
    shutil.rmtree(staged, ignore_errors=True)
    ws.state.mkdir(parents=True, exist_ok=True)
    atomic_files.write_text(ws.manifest_file, json.dumps(dict(
        format=FORMAT, editor=VERSION, skill=result.data['skill'], reviewSkill=result.data['reviewSkill'], launcher=command,
        created=manifest.get('created') or _now(), updated=_now(), managed=recorded), indent=2, sort_keys=True) + '\n')
    result.summary = ('Up to date.' if not changes else '%d file(s) changed.' % len(changes))
    return result


def _now():
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
