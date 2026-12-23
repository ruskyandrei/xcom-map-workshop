"""`mapmaker doctor`: what a workspace needs, checked by trying each thing in this session, with the evidence that
tells one cause from another.

- the workspace's record, the editor its launcher runs and the files the editor manages (workspace.py);
- the game it reads (its settings);
- this computer's own address: a listener opened on 127.0.0.1 and reached, as the workspace's test server and every
  command that talks to it must (loopback_check);
- the workspace's files: each read, and a file made and removed in each folder the map maker writes in, so that a
  file another session wrote and this one may not read is named (file_access);
- the browser (page_runner.probe): its driver, an available browser, a page, WebGL2;
- the workspace's test server (workspace_server.status).

What it cannot tell apart it reports as it saw it. An agent that runs its commands in a sandbox can be kept from
starting a program, from this computer's addresses, from the graphics card or from files another session wrote; where
that could be the cause, the finding says to check the agent's permissions before reinstalling anything. The doctor
changes no setting, of the sandbox, the browser or anything else.
"""
import errno
import os
from pathlib import Path
import socket
import time

import paths
paths.use('viewer')
import publication  # noqa: E402
import settings as editor_settings  # noqa: E402
from version import NAME, VERSION  # noqa: E402

from command_results import Result, Stop
import workspace

# variables an agent client sets in the environment of a command it runs in a sandbox (Codex's)
SANDBOX_MARKS = ('CODEX_SANDBOX', 'CODEX_SANDBOX_NETWORK_DISABLED')
READ_FILES = 50000          # the most files one check reads (a workspace's cache can hold many)
READ_SECONDS = 30           # and for how long
WRITTEN = ('projects', 'builds', 'prefabs', 'imported', 'cache', 'logs')     # the stores the server writes in
SHARING_VIOLATION = 32      # Windows: the file is open in another program for a moment; not a permission
BROWSER_COMMANDS = ('new, prefab from-building, settings time, shots, upgrade and any prefab paste need a browser. '
                    'Use review --no-pictures for text comparisons. The other commands can run without a browser')
# what a sandbox may keep the session from, for each browser failure whose cause the probe can't be sure of
UNCERTAIN = {'driver-failed': 'start programs (the browser driver)',
             'no-browser': 'start a browser',
             'page-failed': 'start a browser and open a page in it',
             'no-webgl2': 'use WebGL2 in a browser'}


def sandbox_first(what, otherwise):
    """A next step for a failure a sandbox could cause: its permissions checked before anything is reinstalled."""
    return ('if this agent runs its commands in a sandbox, check first that it may %s: a sandbox can stop that, and '
            'reinstalling then changes nothing. Otherwise: %s' % (what, otherwise))


def loopback_check(timeout=5):
    """Whether this session can open a listener on this computer's own address (127.0.0.1) and reach it, as the
    workspace's test server and the commands that talk to it must: {ok, detail, [step]} (step: listen, connect or
    accept, where it failed). The listener takes a port the system gives for a moment, and is closed."""
    step = 'listen'
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.bind(('127.0.0.1', 0))
            listener.listen(1)
            listener.settimeout(timeout)
            port = listener.getsockname()[1]
            step = 'connect'
            with socket.create_connection(('127.0.0.1', port), timeout=timeout):
                step = 'accept'
                accepted, _ = listener.accept()
                accepted.close()
        return dict(ok=True, detail='a listener on 127.0.0.1 was opened and reached')
    except OSError as error:
        return dict(ok=False, step=step, detail='%s on 127.0.0.1 failed: %s' % (
            {'listen': 'opening a listener', 'connect': 'reaching a listener', 'accept': 'taking a connection'}[step], error))


def _said(error):
    return '%s: %s' % (type(error).__name__, getattr(error, 'strerror', None) or error)


def read_past_lock(stream, error):
    """Whether a file whose first byte this session could not read is only locked (F-983): on Windows a handle that
    holds a byte-range lock, as the workspace's own server holds its build queue's and its stores' locks
    (publication.FileLock locks the first byte), makes another handle's read of that byte fail with errno 13 and no
    winerror, though the file opened. The read is tried past the locked byte: where it reads, this session may read
    the file. A file the session may not open fails at its opening, and one no byte of which reads is still named.
    (Elsewhere FileLock's lock is advisory, flock: a read passes it, and this is never asked.)"""
    if getattr(error, 'errno', None) != errno.EACCES or getattr(error, 'winerror', None) is not None:
        return False
    try:
        stream.seek(publication.LOCK_BYTES)
        stream.read(1)
    except OSError:
        return False
    return True


def file_access(ws, limit=READ_FILES, seconds=READ_SECONDS, opener=open):
    """What of the workspace this session can't read or write: {checked, complete, unreadable: [[path, error]],
    unwritable: [[folder, error]]}. Every file is opened and a byte of it read (on Windows the one test of a file's
    permissions that holds: os.access looks at the read-only flag alone), every folder listed, and a file made and
    removed in the workspace's folder, its state, its maps, each map's folder and each store its server writes in.
    A file another program holds open for a moment is passed over, and so is one whose first byte another handle
    locks but whose next reads (read_past_lock: the server's own locks); links are not followed."""
    unreadable, checked, complete = [], 0, True
    end = time.monotonic() + seconds
    todo = [Path(ws.root)]
    while todo and complete:
        folder = todo.pop()
        try:
            entries = list(os.scandir(folder))
        except OSError as error:
            unreadable.append([str(folder), _said(error)])
            continue
        for entry in entries:
            try:
                if entry.is_dir(follow_symlinks=False):
                    todo.append(Path(entry.path))
                    continue
                if not entry.is_file(follow_symlinks=False):
                    continue
            except OSError as error:
                unreadable.append([entry.path, _said(error)])
                continue
            if checked >= limit or time.monotonic() > end:
                complete = False
                break
            checked += 1
            try:
                with opener(entry.path, 'rb') as stream:
                    try:
                        stream.read(1)
                    except OSError as error:
                        if not read_past_lock(stream, error):
                            raise
            except OSError as error:
                if getattr(error, 'winerror', None) != SHARING_VIOLATION:
                    unreadable.append([entry.path, _said(error)])
    folders = [ws.root, ws.state, ws.maps] + [getattr(ws, name) for name in WRITTEN]
    try:
        folders += sorted(p for p in ws.maps.iterdir() if p.is_dir())
    except OSError:
        pass        # (an unlisted maps folder is named above)
    unwritable = []
    for folder in folders:
        if not folder.is_dir(): continue
        probe = folder / ('.doctor-%d.tmp' % os.getpid())
        try:
            probe.write_bytes(b'')
            probe.unlink()
        except OSError as error:
            unwritable.append([str(folder), _said(error)])
    return dict(checked=checked, complete=complete, unreadable=unreadable, unwritable=unwritable)


def _bound_editor(result, ws, manifest):
    """The editor the workspace's launcher runs, and its managed files against this editor's."""
    command = manifest.get('launcher') or {}
    here = workspace.launcher_command()
    if not Path(command.get('script', '')).is_file() or not Path(command.get('python', '')).is_file():
        result.error('editor-moved', 'the launcher runs an editor that is no longer there (%s)' % command.get('script'),
                     next='run the new editor\'s mapmaker.cmd init "%s"' % ws.root)
    elif command != here:
        result.note('other-editor', 'this workspace\'s launcher runs %s; this command ran from %s' % (command.get('script'), here['script']))
    plan = workspace.plan_update(ws, workspace.managed_files(command if command else here), dict(manifest.get('managed') or {}))
    stale = [n for n, a in plan.items() if a in ('add', 'update', 'restore', 'remove')]
    if manifest.get('editor') != VERSION or stale:
        result.warn('skill-outdated', 'the skills and instructions here are from %s %s; this is %s (%d file(s) differ)'
                    % (NAME, manifest.get('editor'), VERSION, len(stale)), next='mapmaker skill update')
    for name in (n for n, a in plan.items() if a in ('kept', 'conflict')):
        result.note('changed-by-hand', '%s was changed here (kept by updates)' % name, name)


def _game(result, ws):
    try:
        settings = ws.settings()
        game, note = editor_settings.game_install(settings)
        if game is None:
            result.error('no-game', 'the game install: %s. Every command that reads a map needs it' % note,
                         next='mapmaker init "%s" --game <the game folder>' % ws.root)
        else:
            result.note('game', 'the game: %s' % note)
        for name, key in workspace.SETTING_OF.items():
            if not workspace._inside(settings[key], ws.state):
                result.error('stores', 'the %s setting leaves the workspace (%s): its server would write there' % (key, settings[key]))
    except PermissionError as error:
        result.error('settings', 'this session may not read the workspace\'s settings (%s)' % error,
                     next=sandbox_first('read and write %s' % ws.root, 'give your own account access to it again'))
    except (OSError, ValueError) as error:
        result.error('settings', 'the workspace\'s settings can\'t be read (%s)' % error)


def _files(result, ws, found):
    def listed(rows):
        return '; '.join('%s (%s)' % (path, why) for path, why in rows[:3]) + (' and %d more' % (len(rows) - 3) if len(rows) > 3 else '')
    fix = sandbox_first('read and write everything in %s, files another session or its test server wrote included'
                        % ws.root, 'give your own account access to them again (icacls "<file>" shows who may read one)')
    if found['unreadable']:
        result.error('unreadable', '%d file(s) or folder(s) of the workspace can\'t be read by this session: %s'
                     % (len(found['unreadable']), listed(found['unreadable'])), next=fix,
                     paths=[path for path, _ in found['unreadable']])
    if found['unwritable']:
        result.error('unwritable', 'this session can\'t write in %d folder(s) of the workspace: %s'
                     % (len(found['unwritable']), listed(found['unwritable'])), next=fix,
                     paths=[path for path, _ in found['unwritable']])
    if not found['unreadable'] and not found['unwritable']:
        result.note('files', 'this session reads every file of the workspace it looked at (%d) and writes in its folders%s'
                    % (found['checked'], '' if found['complete'] else ' (it stopped looking after %d files)' % found['checked']))


def _loopback(result, found):
    if found['ok']:
        result.note('loopback', 'this computer\'s own address works: %s' % found['detail'])
        return
    result.error('loopback-blocked', 'this session can\'t use this computer\'s own address (%s): the workspace\'s test '
                 'server and every command that talks to it can\'t run' % found['detail'],
                 next=sandbox_first('reach addresses on this computer (in Codex: network access on)',
                                    'look for what blocks 127.0.0.1 here, such as a firewall rule'))


def _browser(result, probe):
    if probe.get('ok'):
        result.note('browser', 'the headless browser works (%s)' % probe['detail'])
        return
    code = probe.get('code') or 'no-browser'
    next_step = probe.get('next')
    if code in UNCERTAIN:
        next_step = sandbox_first(UNCERTAIN[code], next_step or 'check the browser installation')
    result.warn(code, '%s. Without it: %s' % (probe.get('detail'), BROWSER_COMMANDS), next=next_step)


def doctor(ws, browser=None, server=None, loopback=None, files=None, env=None):
    """What a workspace needs, checked (the module's list): `browser` the probe (page_runner.probe, or None to leave
    it out), `server` workspace_server.status (or None), `loopback` and `files` the checks (default: loopback_check,
    file_access), `env` the environment read for a sandbox's marks. Says which commands each missing thing takes
    away, and where a sandbox could be the cause."""
    result = Result('doctor', str(ws.root))
    env = os.environ if env is None else env
    marks = ['%s=%s' % (name, env[name]) for name in SANDBOX_MARKS if env.get(name)]
    if marks:
        result.note('sandbox', 'this session runs in a sandbox, by its environment: %s' % ', '.join(marks))
    try:
        manifest = ws.load()
    except Stop as stop:
        result.error('record', stop.message, next=stop.next)        # (the files' check below names what it can't read)
        manifest = None
    if manifest is not None:
        _bound_editor(result, ws, manifest)
    _game(result, ws)
    near = (loopback or loopback_check)()
    _loopback(result, near)
    found = (files or file_access)(ws)
    _files(result, ws, found)
    result.data.update(loopback=near, files=dict(checked=found['checked'], complete=found['complete']))
    if browser is not None:
        probe = browser()
        result.data['browser'] = probe
        _browser(result, probe)
    if server is not None:
        state = server(ws)
        (result.note if state['state'] in ('running', 'stopped') else result.warn)(
            'server-' + state['state'], state['detail'], next=state.get('next'))
    result.summary = ('The workspace needs attention.' if result.count('error') else
                      'The workspace can be used; see the warning%s below.' % ('' if result.count('warning') == 1 else 's')
                      if result.count('warning') else 'The workspace is ready.')
    return result
