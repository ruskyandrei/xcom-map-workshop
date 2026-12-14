"""An agent's workspace: a folder of the user's own, outside the editor, where an agent makes maps (the agent map
making plan, sections 2 and 3).

    <workspace>/
      AGENTS.md  CLAUDE.md  README.md       instructions for the agent and its user        (managed)
      mapmaker.cmd                          runs this editor's mapmaker here               (managed)
      .agents/skills/map-making/            the skill, for Codex                           (managed)
      .claude/skills/map-making/            the same files, for Claude Code                (managed)
      LESSONS.md                            what this user's maps taught                   (the user's)
      maps/<key>/                           one map each: brief, generator, sources, runs  (the user's)
      .mapmaker/
        workspace.json                      the format, the editor and what it manages (each file's SHA-256)
        settings.json                       the settings its test server reads (XCOM_MAP_WORKSHOP_SETTINGS)
        cache/ projects/ builds/ prefabs/ imported/ install/ logs/ squad.json     the test server's own stores
        server.json  server.lock            its running test server (workspace_server.py)

A managed file is the editor's: `skill update` (and `init` again) replaces it only while it is as the editor wrote
it. One changed by hand is kept, and the editor's newer text is put beside the state in `.mapmaker/incoming/` for the
user to compare. Nothing else in the workspace is ever written by an update: not the lessons, not a map's folder.

The workspace keeps stores of its own, so nothing an agent tries reaches the user's projects, builds or prefabs: only
the commands that take --editor do, one project at a time (project_patch.py).
"""
import hashlib
import json
import os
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
TEMPLATES = HERE / 'templates'
EXAMPLES = HERE / 'examples'
SKILL_HOMES = ('.agents/skills/map-making', '.claude/skills/map-making')    # Codex's and Claude Code's project skills
INSTRUCTIONS = ('AGENTS.md', 'CLAUDE.md', 'README.md')
LAUNCHER = 'mapmaker.cmd'
LESSONS = 'LESSONS.md'
STORES = ('cache', 'projects', 'builds', 'prefabs', 'imported', 'install', 'logs')
SETTING_OF = {'cache': 'cache', 'projects': 'projects', 'builds': 'output', 'prefabs': 'prefabs', 'imported': 'imported'}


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
        except (OSError, ValueError) as error:
            raise Stop(UNAVAILABLE, '%s is not a workspace this mapmaker can read (%s)' % (self.root, error),
                       next='mapmaker init "%s"' % self.root)
        if not isinstance(manifest, dict) or not isinstance(manifest.get('format'), int):
            raise Stop(UNAVAILABLE, '%s does not hold a workspace record' % self.manifest_file)
        if manifest['format'] > FORMAT:
            raise Stop(UNAVAILABLE, 'the workspace %s was made by a newer editor (%s, workspace format %d; this is %s, '
                       'format %d)' % (self.root, manifest.get('editor'), manifest['format'], VERSION, FORMAT),
                       next='run the mapmaker.cmd of the newer editor, or install it')
        return manifest

    def settings(self):
        """The workspace's settings, as its test server reads them."""
        return editor_settings.load_settings(self.settings_file)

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


def current(args=None):
    """The workspace a command works in: its --workspace, else the one the current folder is in. Stop when there is
    none."""
    given = getattr(args, 'workspace', None)
    ws = Workspace(given) if given is not None else find()
    if ws is None or not ws.exists():
        raise Stop(UNAVAILABLE, '%s is not in a workspace' % (given or Path.cwd()), code='no-workspace',
                   next='mapmaker init <a new folder>, then run commands there (or pass --workspace <folder>)')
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


def skill_files(skill=SKILL):
    """The skill's files, {path under the skill: bytes}; SKILL.md must be among them."""
    files = {p.relative_to(skill).as_posix(): p.read_bytes() for p in sorted(skill.rglob('*')) if p.is_file()}
    if 'SKILL.md' not in files:
        raise Stop(UNAVAILABLE, 'this editor has no map-making skill (%s is missing): install it again' % (skill / 'SKILL.md'))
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


def managed_files(command, skill=SKILL, templates=TEMPLATES, examples=None):
    """Every file the editor manages in a workspace, {path under the workspace: bytes}: the skill once for each
    agent, the instructions, the launcher and the worked examples."""
    out = {'examples/%s' % name: data for name, data in example_files(examples).items()}
    files = skill_files(skill)
    for home in SKILL_HOMES:
        for name, data in files.items():
            out['%s/%s' % (home, name)] = data
    for name in INSTRUCTIONS:
        out[name] = (templates / name).read_bytes()
    out[LAUNCHER] = launcher_text(command).encode('utf-8')
    return out


# ---- init ----------------------------------------------------------------------------------------------------------

def _inside(path, folder):
    try:
        Path(path).resolve().relative_to(Path(folder).resolve())
        return True
    except ValueError:
        return False


def user_stores():
    """The user's own folders a workspace must stay clear of, {what: folder}: the editor's stores as the user's
    settings name them, and the editor's own folder. Unreadable settings name none."""
    out = {'the editor\'s own folder': HERE.parents[1]}
    try:
        settings = editor_settings.load_settings()
    except (OSError, ValueError):
        return out
    for key, what in (('projects', 'projects'), ('output', 'builds'), ('prefabs', 'prefab library'),
                      ('imported', 'imported maps'), ('cache', 'cache')):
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


def init(folder, game=None, command=None, stores=None):
    """Make `folder` a workspace, or bring a workspace up to date with this editor (its launcher bound to it again).
    Gives a Result. A folder that holds anything else is left alone."""
    ws = Workspace(folder)
    result = Result('init', str(ws.root))
    command = command or launcher_command()
    if ws.exists():
        manifest = ws.load()
        if game is not None:
            setting, _ = game_setting(game)
            editor_settings.save_settings({'game': setting}, ws.settings_file)
        report = update(ws, apply=True, command=command)
        result.merge(report)
        result.summary = 'The workspace was there already: brought up to date with %s %s.' % (NAME, VERSION)
        if manifest.get('launcher') != command:
            result.note('rebound', 'the launcher now runs %s' % command['script'])
        return result
    if ws.root.exists() and (not ws.root.is_dir() or any(ws.root.iterdir())):
        raise Stop(CONFLICT, '%s is not empty and is not a workspace: nothing was written there' % ws.root,
                   next='name a new or empty folder')
    check_place(ws.root, stores)
    setting, found = game_setting(game)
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
    result.next = 'open an agent in %s and describe the map you want' % ws.root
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


def update(ws, apply=False, command=None, skill=SKILL, templates=TEMPLATES, fresh=False):
    """`skill update`: bring the managed files up to this editor's. Without `apply` it only says what it would do.
    The new files are all written to .mapmaker/staged first and then moved into place one by one, the record last:
    an update cut short is finished by running it again."""
    result = Result('skill update', str(ws.root))
    manifest = {} if fresh else ws.load()
    command = command or launcher_command()
    files = managed_files(command, skill, templates)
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
    result.data.update(skill=skill_version(skill_files(skill)), editor=VERSION, applied=bool(apply),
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
        format=FORMAT, editor=VERSION, skill=result.data['skill'], launcher=command,
        created=manifest.get('created') or _now(), updated=_now(), managed=recorded), indent=2, sort_keys=True) + '\n')
    result.summary = ('Up to date.' if not changes else '%d file(s) changed.' % len(changes))
    return result


def _now():
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ---- doctor --------------------------------------------------------------------------------------------------------

def doctor(ws, browser=None, server=None):
    """What a workspace needs, checked: its record and files, the editor it is bound to, the game, the browser (the
    `browser` probe: page_runner.probe) and its test server (`server`: workspace_server.status). Says which commands
    each missing thing takes away."""
    result = Result('doctor', str(ws.root))
    manifest = ws.load()
    command = manifest.get('launcher') or {}
    here = launcher_command()
    if not Path(command.get('script', '')).is_file() or not Path(command.get('python', '')).is_file():
        result.error('editor-moved', 'the launcher runs an editor that is no longer there (%s)' % command.get('script'),
                     next='run the new editor\'s mapmaker.cmd init "%s"' % ws.root)
    elif command != here:
        result.note('other-editor', 'this workspace\'s launcher runs %s; this command ran from %s' % (command.get('script'), here['script']))
    plan = plan_update(ws, managed_files(command if command else here), dict(manifest.get('managed') or {}))
    stale = [n for n, a in plan.items() if a in ('add', 'update', 'restore', 'remove')]
    if manifest.get('editor') != VERSION or stale:
        result.warn('skill-outdated', 'the skill and instructions here are from %s %s; this is %s (%d file(s) differ)'
                    % (NAME, manifest.get('editor'), VERSION, len(stale)), next='mapmaker skill update')
    for name in (n for n, a in plan.items() if a in ('kept', 'conflict')):
        result.note('changed-by-hand', '%s was changed here (kept by updates)' % name, name)
    try:
        settings = ws.settings()
        game, note = editor_settings.game_install(settings)
        if game is None:
            result.error('no-game', 'the game install: %s. Every command that reads a map needs it' % note,
                         next='mapmaker init "%s" --game <the game folder>' % ws.root)
        else:
            result.note('game', 'the game: %s' % note)
        for name, key in SETTING_OF.items():
            if not _inside(settings[key], ws.state):
                result.error('stores', 'the %s setting leaves the workspace (%s): its server would write there' % (key, settings[key]))
    except (OSError, ValueError) as error:
        result.error('settings', 'the workspace\'s settings can\'t be read (%s)' % error)
    if browser is not None:
        probe = browser()
        if probe['ok']:
            result.note('browser', 'the headless browser works (%s)' % probe['detail'])
        else:
            result.warn(probe['code'], '%s. Without it: new, generate with pasted buildings, prefab from-building and '
                        'paste, shots and upgrade can\'t run; the other commands can' % probe['detail'], next=probe.get('next'))
    if server is not None:
        state = server(ws)
        (result.note if state['state'] in ('running', 'stopped') else result.warn)(
            'server-' + state['state'], state['detail'], next=state.get('next'))
    result.summary = ('The workspace needs attention.' if result.count('error') else
                      'The workspace can be used; see the warning%s below.' % ('' if result.count('warning') == 1 else 's')
                      if result.count('warning') else 'The workspace is ready.')
    return result
