"""A workspace's own test server: started, told apart from every other listener, and stopped (the agent map making
plan, section 5.1).

The server is the editor's own (`viewer.py serve`) on a free test port (8790-8799), given the workspace's settings
file and every store by argument: its cache, projects, builds, prefabs, imported maps, assets, squad file and logs
are the workspace's, and Play in game is switched off twice over (--dry-play, and an empty folder as its install).
Nothing it does reaches the user's editor or game.

    with session(ws) as client:        # the running server, or one started for this command and stopped after it
        client.get('/maps.json')

Commands run side by side share one server: a second command waits while the first starts it, then uses it, and the
server a command started for itself is stopped by the last command still using it (each session leaves a file
naming its process in the workspace's server-users folder for as long as it runs). A server started with
`mapmaker server start` stays until `mapmaker server stop`.

`mapmaker open <key>` (reopening) says how a person, or a later session, opens a map of the workspace on this server
again: the server started by name, the address of the map's project on it, and when to stop it.

A server is this workspace's only when three things agree: the process the record names is still that process (its
id and creation time), the listener on the record's port says its settings file is the workspace's, and its projects
folder is the workspace's. A record whose process is gone is stale and is dropped; a listener that answers as another
editor is never used, restarted or stopped. Stopping asks the server itself (POST /server/stop with the token it was
started with), after its jobs have ended; only a server that no longer answers is ended as a process, and then only
the very process the record names.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
from urllib.parse import urlencode

import paths
paths.use('viewer')
import atomic_files  # noqa: E402
import procs  # noqa: E402
import settings as editor_settings  # noqa: E402

from command_results import CONFLICT, FAILED, UNAVAILABLE, Result, Stop, progress
from editor_client import TEST_PORTS, EditorClient, EditorError

VIEWER = paths.TOOLS / 'viewer' / 'viewer.py'
START_SECONDS = 240         # a first start hashes the install's maps before it serves
LOCK_SECONDS = 300          # how long a command waits for another that is starting or stopping the server
BUSY_STATES = ('running', 'starting', 'building')


def _same(a, b):
    return a is not None and b is not None and os.path.normcase(os.path.abspath(str(a))) == os.path.normcase(os.path.abspath(str(b)))


def command(ws, port, token, python=None):
    """The server's command line: every store named, so none falls back on the user's."""
    return [python or sys.executable, '-B', str(VIEWER), 'serve', str(ws.cache), '--port', str(port), '--no-open',
            '--projects', str(ws.projects), '--builds', str(ws.builds), '--prefabs', str(ws.prefabs),
            '--imported', str(ws.imported), '--assets', str(ws.settings()['assets']), '--squad', str(ws.squad),
            '--logs', str(ws.logs),
            '--dry-play', '--install', str(ws.install), '--stop-token', token]


def port_taken(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(('127.0.0.1', port)) == 0


def read_record(ws):
    try:
        record = json.loads(ws.server_record.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return record if isinstance(record, dict) and isinstance(record.get('pid'), int) else None


def owns(ws, client):
    """Whether the editor `client` reaches is this workspace's: its settings file and its projects folder."""
    try:
        identity = client.identity()
    except EditorError:
        return None
    return _same(identity.get('settingsFile'), ws.settings_file) and _same(identity.get('projects'), ws.projects)


def status(ws):
    """The workspace's server: {state, detail, [port, url, pid], [next]}.
    stopped      no record
    running      the record's process lives and its port answers as this workspace's server
    stale        the record's process is gone
    unanswering  the process lives but its port does not answer
    foreign      the port answers as another editor
    """
    record = read_record(ws)
    if record is None:
        return dict(state='stopped', detail='no test server is running for this workspace')
    out = dict(port=record.get('port'), url=record.get('url'), pid=record['pid'])
    if procs.identity(record['pid']) != record.get('created'):
        return dict(out, state='stale', detail='the test server recorded on port %s is gone' % record.get('port'),
                    next='mapmaker server start')
    mine = owns(ws, EditorClient(record['url'], timeout=10))
    if mine is None:
        return dict(out, state='unanswering', detail='the test server (process %d) does not answer on port %s'
                    % (record['pid'], record.get('port')), next='mapmaker server stop')
    if not mine:
        return dict(out, state='foreign', detail='port %s answers as another editor: it is not used' % record.get('port'),
                    next='mapmaker server stop, then mapmaker server start')
    return dict(out, state='running', detail='the test server runs at %s (process %d)' % (record['url'], record['pid']))


# ---- the lock: one starter or stopper at a time ---------------------------------------------------------------------

def _alive(holder):
    """Whether the process a lock or a user file names ({pid, created}) is still that process."""
    return isinstance(holder, dict) and isinstance(holder.get('pid'), int) and procs.identity(holder['pid']) == holder.get('created')


def _read(path):
    try: return json.loads(Path(path).read_text(encoding='ascii'))
    except (OSError, ValueError): return {}


@contextmanager
def locked(ws, wait=0):
    """The workspace's server lock held: a file made anew, naming this process. A lock whose process is gone is
    taken over; one held by a live process is waited for, for `wait` seconds, and is a conflict after that."""
    ws.state.mkdir(parents=True, exist_ok=True)
    mine = json.dumps(dict(pid=os.getpid(), created=procs.identity(os.getpid()))).encode('ascii')
    end = time.monotonic() + wait
    said = False
    while True:
        try:
            handle = os.open(ws.server_lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            holder = _read(ws.server_lock)
            if not _alive(holder):
                # (gone, or read while its holder was writing it: looked at once more before it is taken over)
                time.sleep(0.2)
                if _read(ws.server_lock) == holder:
                    try: ws.server_lock.unlink()
                    except OSError: pass
                continue
            if time.monotonic() >= end:
                raise Stop(CONFLICT, 'another mapmaker command is starting or stopping this workspace\'s test server',
                           next='wait for it, then run the command again')
            if not said:
                progress('waiting for another mapmaker command that is starting or stopping the test server')
                said = True
            time.sleep(0.5)
            continue
        except PermissionError:
            # (Windows, while the holder deletes it)
            if time.monotonic() >= end + 5:
                raise
            time.sleep(0.2)
            continue
        os.write(handle, mine)
        os.close(handle)
        break
    try:
        yield
    finally:
        try: ws.server_lock.unlink()
        except OSError: pass


# ---- start ---------------------------------------------------------------------------------------------------------

def _spawn(argv, env, log):
    flags = 0
    if sys.platform == 'win32':
        flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    with open(log, 'ab') as out:
        return subprocess.Popen(argv, env=procs.utf8_env(env), stdin=subprocess.DEVNULL, stdout=out,
                                stderr=subprocess.STDOUT, creationflags=flags, close_fds=True)


def _tail(log, lines=12):
    try:
        return '\n'.join(Path(log).read_text(encoding='utf-8', errors='replace').splitlines()[-lines:])
    except OSError:
        return ''


def start(ws, python=None, ports=TEST_PORTS, wait=START_SECONDS, spawn=_spawn, lock=LOCK_SECONDS):
    """Start the workspace's server, or say the one already running, which then stays until it is stopped by
    `server stop` (a command that started it for itself no longer stops it). Gives a Result whose data names its
    url."""
    with locked(ws, lock):
        return _start(ws, python, ports, wait, spawn)


def _start(ws, python=None, ports=TEST_PORTS, wait=START_SECONDS, spawn=_spawn, own=False):
    """start, with the lock held. `own`: started by a command for itself (session), to be stopped by the last
    command using it."""
    result = Result('server start', str(ws.root))
    ws.load()
    game, note = editor_settings.game_install(ws.settings())
    if game is None:
        raise Stop(UNAVAILABLE, 'the game install: %s' % note, code='no-game', next='mapmaker init "%s" --game <the game folder>' % ws.root)
    now = status(ws)
    if now['state'] == 'running':
        record = read_record(ws)
        if not own and record and record.get('session'):
            # (asked for by name: it stays, whichever command started it)
            atomic_files.write_text(ws.server_record, json.dumps(dict(record, session=False), indent=2) + '\n')
        result.summary = now['detail']
        result.data.update(url=now['url'], port=now['port'], started=False)
        return result
    if now['state'] in ('unanswering', 'foreign'):
        raise Stop(CONFLICT, now['detail'], next=now.get('next'))
    if now['state'] == 'stale':
        ws.server_record.unlink(missing_ok=True)
    for name in ('cache', 'projects', 'builds', 'prefabs', 'imported', 'assets', 'install', 'logs'):
        getattr(ws, name).mkdir(parents=True, exist_ok=True)
    log = ws.logs / 'server.out.txt'
    last = None
    busy = []
    for port in ports:
        if port_taken(port):
            busy.append(port)
            continue
        token = secrets.token_hex(16)
        child = spawn(command(ws, port, token, python), ws.environment(), log)
        created = procs.identity(child.pid)
        client = EditorClient('http://127.0.0.1:%d' % port, timeout=10)
        end = time.monotonic() + wait
        ready = False
        while time.monotonic() < end:
            if child.poll() is not None: break         # it lost the port to another listener, or failed
            if owns(ws, client):
                ready = True
                break
            time.sleep(0.5)
        if ready:
            record = dict(pid=child.pid, created=created, port=port, url=client.base, token=token,
                          started=time.strftime('%Y-%m-%dT%H:%M:%S'), settingsFile=str(ws.settings_file),
                          projects=str(ws.projects), log=str(log), session=bool(own))
            atomic_files.write_text(ws.server_record, json.dumps(record, indent=2) + '\n')
            result.summary = 'The test server runs at %s (process %d).' % (client.base, child.pid)
            result.data.update(url=client.base, port=port, started=True)
            if busy:
                result.data['occupied'] = busy
                result.note('occupied-ports', 'Left occupied ports %s alone. This workspace uses %s.' %
                            (', '.join(map(str, busy)), client.base))
            result.keep(log, 'server output')
            return result
        if child.poll() is None:            # it runs but never answered as ours: ended, since nothing else knows it
            child.kill()
            child.wait(timeout=30)
            raise Stop(FAILED, 'the test server did not answer within %d seconds:\n%s' % (wait, _tail(log)))
        last = _tail(log)
        if 'already in use' not in last:
            raise Stop(FAILED, 'the test server stopped as it started:\n%s' % last)
    raise Stop(UNAVAILABLE, 'no test port is free (%d-%d)%s' % (ports[0], ports[-1], ': ' + last.splitlines()[-1] if last else ''),
               next='stop a test server that is no longer needed (mapmaker server stop in its workspace)')


# ---- stop ----------------------------------------------------------------------------------------------------------

def busy(client):
    """What the server is doing that a stop would cut short: a list of words, empty when it is idle."""
    doing = []
    queue = client.get('/manager/queue.json')
    counts = queue.get('counts') or {}
    if queue.get('state') in BUSY_STATES or counts.get('building') or counts.get('starting'):
        doing.append('its build queue is working')
    for project in client.get('/projects.json').get('projects') or []:
        build = client.get('/projects/%s/build.json' % project['id'])
        if build.get('state') == 'running':
            doing.append('%s is building' % (project.get('name') or project['id']))
    scan = client.get('/library/scan.json')
    if scan.get('state') == 'running': doing.append('the piece library is being read')
    precache = client.get('/precache.json')
    if precache.get('state') == 'running': doing.append('the cache is being filled')
    try:
        materials = client.get('/materials/scan.json')
    except EditorError as error:
        if not error.missing: raise         # (an editor from before the index of the game's materials)
        materials = {}
    if materials.get('state') == 'running': doing.append("the game's materials are being read")
    maps = client.get('/maps.json')
    probe = maps.get('defaultMap') or next((m['id'] for m in maps.get('maps') or []), None)
    if probe:
        try:
            export = client.get('/maps/%s/export.json' % probe)
        except EditorError as error:
            # (a server whose game's map list can't be read lists its cache's maps and exports none: it prepares none)
            if not error.missing: raise
            export = {}
        if export.get('exporting'): doing.append('%s is being prepared' % export['exporting'])
    return doing


def stop(ws, wait=0, lock=LOCK_SECONDS):
    """Stop the workspace's server once its jobs have ended (`wait`: for how many seconds to wait for them)."""
    with locked(ws, lock):
        return _stop(ws, wait)


def _stop(ws, wait=0):
    """stop, with the lock held."""
    result = Result('server stop', str(ws.root))
    now = status(ws)
    record = read_record(ws)
    if now['state'] == 'stopped':
        result.summary = now['detail']
        return result
    if now['state'] == 'stale':
        ws.server_record.unlink(missing_ok=True)
        result.summary = 'The test server was gone already; its record is cleared.'
        return result
    if now['state'] == 'foreign':
        ws.server_record.unlink(missing_ok=True)
        raise Stop(CONFLICT, 'port %s answers as another editor, which is left alone; this workspace\'s record of '
                   'it is cleared' % now['port'], next='mapmaker server start')
    if now['state'] == 'running':
        client = EditorClient(record['url'], timeout=20)
        end = time.monotonic() + wait
        while True:
            doing = busy(client)
            if not doing: break
            if time.monotonic() >= end:
                raise Stop(CONFLICT, 'the test server is still working (%s): not stopped' % '; '.join(doing),
                           next='wait for it, or mapmaker server stop --wait <seconds>')
            time.sleep(2)
        try:
            client.post('/server/stop', {'token': record.get('token')})
        except EditorError as error:
            if not error.unanswered:
                raise Stop(FAILED, 'the test server refused to stop: %s' % error.message)
    end = time.monotonic() + 30
    while time.monotonic() < end and procs.identity(record['pid']) == record.get('created'):
        time.sleep(0.2)
    if procs.identity(record['pid']) == record.get('created'):
        # it did not answer, or did not end: the one process the record names (asked again just now) is ended
        _end_process(record['pid'], record.get('created'))
        result.warn('ended', 'the test server did not stop when asked and was ended as a process')
    ws.server_record.unlink(missing_ok=True)
    result.summary = 'The test server on port %s is stopped.' % record.get('port')
    return result


def _end_process(pid, created):
    if procs.identity(pid) != created: return
    try:
        os.kill(pid, 15)
    except OSError:
        pass
    end = time.monotonic() + 15
    while time.monotonic() < end and procs.identity(pid) == created:
        time.sleep(0.2)


# ---- use -----------------------------------------------------------------------------------------------------------

def client_of(ws, timeout=60):
    """A client of the workspace's running server; Stop when there is none that is certainly its own."""
    now = status(ws)
    if now['state'] != 'running':
        raise Stop(UNAVAILABLE if now['state'] in ('stopped', 'stale') else CONFLICT, now['detail'],
                   next=now.get('next') or 'mapmaker server start', code='server-' + now['state'])
    return EditorClient(now['url'], timeout=timeout)


def users(ws):
    """The commands using the workspace's server now: the user files whose process still lives ([path]); a file
    whose process is gone is taken away."""
    live = []
    for path in sorted(ws.server_users.glob('*.json')) if ws.server_users.is_dir() else []:
        if _alive(_read(path)):
            live.append(path)
        else:
            try: path.unlink()
            except OSError: pass
    return live


@contextmanager
def session(ws, timeout=60, lock=LOCK_SECONDS):
    """The workspace's server for one command: the running one, or one started here. A server a command started
    for itself is stopped when the last command using it ends, however it ends; commands run side by side share it
    (one starts it while the others wait)."""
    mine = ws.server_users / ('%d-%s.json' % (os.getpid(), secrets.token_hex(4)))
    with locked(ws, lock):
        now = status(ws)
        if now['state'] != 'running':
            if now['state'] in ('unanswering', 'foreign'):
                raise Stop(CONFLICT, now['detail'], next=now.get('next'))
            _start(ws, own=True)
        ws.server_users.mkdir(parents=True, exist_ok=True)
        mine.write_text(json.dumps(dict(pid=os.getpid(), created=procs.identity(os.getpid()))), encoding='ascii')
    try:
        yield client_of(ws, timeout)
    finally:
        try:
            with locked(ws, lock):
                try: mine.unlink()
                except OSError: pass
                if (read_record(ws) or {}).get('session') and not users(ws):
                    _stop(ws, wait=600)
        except Stop:
            pass        # (left running with its record: `server status` says so, `server stop` ends it)


# ---- reopening a map ------------------------------------------------------------------------------------------------

def project_address(url, record):
    """The address that opens a map's project (its record: map.json) on the server at `url`."""
    return '%s/?%s' % (url.rstrip('/'), urlencode(dict(map=record['map'], project=record['id'])))


def reopening(ws, key, start_server=False, starter=None):
    """`mapmaker open <key>`: the reopening recipe for a map of the workspace, a draft above all, said so that a person
    can follow it and a later session can too (every path whole): the workspace, the key, the project's name and id,
    the command that starts the workspace's test server, the address of the project on it and when to stop it. Reads
    only; with `start_server` the test server is started by name (`starter`: start), and stays until server stop."""
    import map_runs
    from projects import ProjectError, ProjectStore
    record = map_runs.map_of(ws, key).record()
    if not record.get('id') or not record.get('map'):
        raise Stop(UNAVAILABLE, 'the map %r has no project yet (maps/%s/map.json names none)' % (key, key),
                   next='mapmaker new <base map> "<name>" --key %s' % key)
    result = Result('open', key)
    try:
        document = ProjectStore(ws.projects).load(record['id'])
    except ProjectError as error:
        document = None
        result.warn('not-saved-here', 'the workspace\'s test server holds no project %s (%s): the address opens the '
                    'map without it' % (record['id'], error.message))
    if start_server:
        (starter or start)(ws)
    now = status(ws)
    if now['state'] in ('unanswering', 'foreign'):
        result.warn('server-' + now['state'], now['detail'], next=now.get('next'))
    launcher = ws.root / 'mapmaker.cmd'
    name = (document or {}).get('name') or record.get('name') or key
    revision = (document or {}).get('revision')
    running = now['state'] == 'running'
    where = project_address(now['url'], record) if running else '<the address it prints>/?%s' % urlencode(
        dict(map=record['map'], project=record['id']))
    published = record.get('editor')
    lines = ['"%s" (project %s, on the game map %s; key %s%s) is %s in the workspace %s.' % (
                 name, record['id'], record['map'], key, ', saved revision %s' % revision if revision is not None else '',
                 'a copy' if published else 'a draft', ws.root),
             'To open it again, now or in a later session:',
             '  1. Start the workspace\'s test server%s: & "%s" server start (PowerShell; in the workspace folder, '
             '.\\mapmaker.cmd server start).' % (' (it runs now, at %s)' % now['url'] if running else '', launcher),
             '  2. Open %s in a browser.' % where,
             '  3. When done looking, stop it: & "%s" server stop. It runs until then, on a test port (8790-8799), '
             'apart from the editor you keep open.' % launcher,
             ('Your editor (%s) has the project as it was last fetched or published; this opens the workspace\'s copy.'
              % published) if published else
             'Nothing of it is in your editor or the game: it stays a draft until you ask for it to be published.']
    result.summary = '\n'.join(lines)
    result.revision = revision
    result.data.update(workspace=str(ws.root), key=key, name=name, id=record['id'], map=record['map'], revision=revision,
                       draft=not published, editor=published, server=now['state'], url=now.get('url') if running else None,
                       address=where if running else None, start='& "%s" server start' % launcher,
                       stop='& "%s" server stop' % launcher, recipe=lines)
    if not running:
        result.next = 'mapmaker open %s --start starts the test server and gives the whole address' % key
    return result
