"""The editor log: what was done in the editor, what went wrong and how long things took, kept on this computer for a
bug report (editor log plan; its form is research/editor-contracts.md section 18).

The server keeps one file per start, `editor-<YYYYMMDD-HHMMSS>.jsonl` in the logs folder (beside the settings file:
`default_folder`), each line one event as JSON: its time `t`, the milliseconds since the session began `ms`, its source
`src` (server or page, with the page's `tab`), its `kind` and its fields. The page posts its own events (POST /log,
`Log.page`); the server writes its requests (`Log.request`), its jobs, its errors and what it prints. Every text goes
through the folder scrubber as it is written (folder_scrub.py), so no folder of this computer is in the file. Nothing
is ever sent anywhere: bug_report.py zips the files when the user asks.

`start` makes the server's one log (`LOG`), copies what the server prints into it (`Tee`) and logs a thread's failure;
the module's `write`, `request` and `server_error` write to it, and do nothing when there is none (a command line run,
a test). Writing never raises: a log that can't be written is not a reason for the editor to stop.

The reader for us (`read`): `python tools/viewer/editor_log.py read <log.jsonl or bug report.zip> [--all]
[--around <HH:MM:SS>]` prints the system, the user's words, each error with what led to it, the slowest steps and the
frame times through the session.
"""
import argparse
from datetime import datetime
import io
import json
import os
from pathlib import Path
import platform
import sys
import threading
import time
import traceback
from urllib.parse import urlsplit
import zipfile

import folder_scrub

LOG_VERSION = 1
# What the server writes, and what the page may send (Log.page refuses any other kind).
SERVER_KINDS = {'session', 'job', 'request', 'requests', 'error', 'console', 'detail', 'capped', 'mark', 'asset'}
PAGE_KINDS = {'page', 'open', 'save', 'edit', 'select', 'view', 'window', 'slow', 'freeze', 'frames', 'notice', 'error'}
# Past FILE_CAP only these are written: what a report can't do without.
ALWAYS = {'session', 'job', 'error', 'mark', 'capped', 'detail', 'asset'}
KEEP_FILES, KEEP_DAYS, KEEP_BYTES, FILE_CAP = 20, 30, 200 << 20, 50 << 20
PAGE_EVENTS, PAGE_BYTES = 500, 1 << 20       # one post of the page's: at most this many events and bytes
TEXT_MAX, FIELDS_MAX = 8000, 60              # a page event's texts are cut to this, its fields to this many
SLOW_REQUEST_MS = 500                        # a quick read is counted (requests), a slower one written
SUMMARY_SECONDS = 60
PREFIX = 'editor-'


def default_folder():
    """The logs folder: beside the settings file, so a test given a settings file of its own
    (XCOM_MAP_WORKSHOP_SETTINGS) never writes into the user's logs."""
    from settings import settings_path
    return settings_path().parent / 'logs'


def roots(settings, **more):
    """The folders a log and a bug report write as placeholders: the settings' folders (<projects>, <builds>, <cache>,
    <game>, ...), the folder beside the settings file (<workshop>), the editor's own folder (<editor>), and `more`."""
    from settings import settings_path
    names = dict(projects='projects', output='builds', cache='cache', game='game', install='install', udk='udk', lab='lab',
                 prefabs='prefabs', imported='imported', assets='assets')
    out = {name: settings.get(key) for key, name in names.items()}
    out.update(workshop=settings_path().parent, editor=Path(__file__).resolve().parents[2])
    out.update(more)
    return out


def stamp(seconds):
    """A time as the log writes it: local, to the millisecond."""
    return datetime.fromtimestamp(seconds).isoformat(timespec='milliseconds')


def route_group(method, path):
    """The counted reads' key: the method and the path's first part (`GET /cache`, `GET /maps.json`); the page's own
    files by their kind (`GET /*.js`)."""
    parts = urlsplit(path).path.strip('/').split('/')
    if len(parts) == 1 and '.' in parts[0] and not parts[0].endswith('.json'):
        return f'{method} /*.{parts[0].rsplit(".", 1)[1]}'
    return f'{method} /{parts[0]}' if parts and parts[0] else f'{method} /'


def process_memory():
    """This process's working set in MB, or None where Windows can't be asked."""
    if sys.platform != 'win32': return None
    try:
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
                (name, ctypes.c_size_t) for name in ('PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage',
                                                     'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
                                                     'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')]
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        kernel = ctypes.windll.kernel32
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        kernel.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        if not kernel.K32GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb): return None
        return round(counters.WorkingSetSize / (1 << 20))
    except (OSError, AttributeError, ValueError):
        return None


def physical_memory():
    """The computer's memory in MB, or None where Windows can't be asked."""
    if sys.platform != 'win32': return None
    try:
        import ctypes

        class Status(ctypes.Structure):
            _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong)] + [
                (name, ctypes.c_ulonglong) for name in ('ullTotalPhys', 'ullAvailPhys', 'ullTotalPageFile',
                                                        'ullAvailPageFile', 'ullTotalVirtual', 'ullAvailVirtual',
                                                        'ullAvailExtendedVirtual')]
        status = Status()
        status.dwLength = ctypes.sizeof(status)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)): return None
        return round(status.ullTotalPhys / (1 << 20))
    except (OSError, AttributeError, ValueError):
        return None


def trimmed(value, depth=0):
    """A page event's value kept to a size: texts cut to TEXT_MAX, objects to FIELDS_MAX fields, lists to 200
    entries, four levels deep."""
    if isinstance(value, str): return value if len(value) <= TEXT_MAX else value[:TEXT_MAX] + '…'
    if isinstance(value, bool) or value is None or isinstance(value, (int, float)): return value
    if depth >= 4: return None
    if isinstance(value, list): return [trimmed(v, depth + 1) for v in value[:200]]
    if isinstance(value, dict):
        return {str(k)[:80]: trimmed(v, depth + 1) for k, v in list(value.items())[:FIELDS_MAX]}
    return str(value)[:TEXT_MAX]


class Log:
    """One session's file, written behind one lock. `roots` ({name: folder}) are the folders the scrubber puts a
    placeholder for; `detailed` writes every request and asks the page for more (Record in detail)."""

    def __init__(self, folder, roots=None, *, detailed=False, keep=KEEP_FILES, days=KEEP_DAYS, total=KEEP_BYTES,
                 cap=FILE_CAP, clock=time.time):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.clock = clock
        self.began, self.wall = time.monotonic(), clock()
        self.detailed = detailed
        self.cap = cap
        self.size = 0              # bytes written to the file (write)
        self.capped = False        # past `cap`: only ALWAYS kinds (write)
        self.failed = 0            # writes that could not be made (a full disk): counted, never raised
        self.counts = {}           # the quick reads since the last summary: {group: [count, ms]} (request)
        self.summarised = time.monotonic()
        name = PREFIX + datetime.fromtimestamp(self.wall).strftime('%Y%m%d-%H%M%S')
        path, n = self.folder / f'{name}.jsonl', 2
        while path.exists():
            path, n = self.folder / f'{name}-{n}.jsonl', n + 1
        self.path = path
        self.tidy(keep, days, total)
        self.file = open(self.path, 'a', encoding='utf-8', newline='\n')
        self.set_roots(roots or {})

    def set_roots(self, roots):
        """The folders put as placeholders from now on (another game install chosen: gamesetup.py)."""
        with self.lock:
            self.scrub = folder_scrub.scrubber({k: v for k, v in roots.items() if v})

    def tidy(self, keep, days, total):
        """The older sessions' files beyond `keep` (this one counted), older than `days` or past `total` bytes
        together, deleted, the oldest first."""
        files = sorted((p for p in self.folder.glob(PREFIX + '*.jsonl') if p != self.path), key=lambda p: p.name, reverse=True)
        cutoff, kept = self.clock() - days * 86400, []
        for path in files:
            try:
                if path.stat().st_mtime < cutoff or len(kept) >= keep - 1: path.unlink()
                else: kept.append(path)
            except OSError:
                pass
        size = 0
        for path in kept:
            try:
                size += path.stat().st_size
                if size > total: path.unlink()
            except OSError:
                pass

    def line(self, kind, src, fields, at=None, tab=None):
        """The event as a JSON line, scrubbed."""
        at = self.clock() if at is None else at
        event = dict(t=stamp(at), ms=round((at - self.wall) * 1000), src=src, **({'tab': tab} if tab else {}), kind=kind)
        event.update((k, v) for k, v in fields.items() if k not in event)
        return json.dumps(folder_scrub.scrubbed(event, self.scrub), ensure_ascii=False, default=str) + '\n'

    def write(self, kind, src='server', at=None, tab=None, **fields):
        try:
            with self.lock:
                self._summary_due()
                self._write(self.line(kind, src, fields, at, tab), kind)
                if kind in ('error', 'mark', 'session', 'job', 'asset'): self.file.flush()
        except (OSError, ValueError, TypeError):
            self.failed += 1

    def _write(self, text, kind):
        if self.capped and kind not in ALWAYS: return
        if not self.capped and self.size + len(text) > self.cap:
            self.capped = True
            note = self.line('capped', 'server', dict(words=f'The log reached {self.cap >> 20} MB: from here only errors, '
                                                             'jobs and marks are written.'))
            self.file.write(note)
            self.size += len(note.encode('utf-8'))
            if kind not in ALWAYS: return
        self.file.write(text)
        self.size += len(text.encode('utf-8'))

    def request(self, method, path, status, ms, size=None, error=None):
        """A request the server answered: written when it changed something, failed or was slow (or Record in detail
        is on), else counted for the minute's summary. The page's own posts of the log are left out."""
        route = urlsplit(path).path
        if route == '/log' and (status or 0) < 400: return
        if self.detailed or method not in ('GET', 'HEAD') or (status or 0) >= 400 or ms >= SLOW_REQUEST_MS:
            self.write('request', method=method, route=route, status=status, took=round(ms),
                       **({'bytes': size} if size is not None else {}), **({'error': error} if error else {}))
            return
        with self.lock:
            entry = self.counts.setdefault(route_group(method, path), [0, 0.0])
            entry[0] += 1
            entry[1] += ms
            self._summary_due()

    def _summary_due(self, force=False):
        if not (force or time.monotonic() - self.summarised >= SUMMARY_SECONDS): return
        counts, self.counts = self.counts, {}
        seconds, self.summarised = time.monotonic() - self.summarised, time.monotonic()
        if not counts and not force: return
        times = os.times()
        self._write(self.line('requests', 'server', dict(
            seconds=round(seconds), routes={k: dict(n=n, ms=round(ms)) for k, (n, ms) in sorted(counts.items())},
            memoryMb=process_memory(), cpuSeconds=round(times.user + times.system, 1))), 'requests')
        self.file.flush()

    def page(self, body, tab=None):
        """A post of the page's events ({tab, events: [{kind, at, ...}]}): each known kind written with the page's
        time, the rest dropped and counted. {written, dropped}."""
        if not isinstance(body, dict) or not isinstance(body.get('events'), list):
            raise ValueError('Send {tab, events: [...]}.')
        events = body['events']
        if len(events) > PAGE_EVENTS: raise ValueError(f'At most {PAGE_EVENTS} events in one post.')
        tab = str(body.get('tab') or tab or '')[:16] or None
        written = dropped = 0
        now = self.clock()
        for event in events:
            if not isinstance(event, dict) or event.get('kind') not in PAGE_KINDS:
                dropped += 1
                continue
            at = event.get('at')
            at = at / 1000 if isinstance(at, (int, float)) and not isinstance(at, bool) and abs(at / 1000 - now) < 7 * 86400 else now
            fields = trimmed({k: v for k, v in event.items() if k not in ('kind', 'at', 't', 'ms', 'src', 'tab')})
            self.write(event['kind'], 'page', at=at, tab=tab, **fields)
            written += 1
        if body.get('lost'):
            self.write('error', 'page', tab=tab, where='log', words=f'The page dropped {int(body["lost"])} events it could not send.')
        with self.lock:
            try: self.file.flush()
            except (OSError, ValueError): self.failed += 1
        return dict(written=written, dropped=dropped)

    def set_detailed(self, on):
        with self.lock:
            self.detailed = bool(on)
        self.write('detail', on=self.detailed)

    def status(self):
        """What the page shows of the log: whether Record in detail is on, the session's file and the folder."""
        with self.lock:
            return dict(detailed=self.detailed, file=self.path.name, folder=str(self.folder), bytes=self.size,
                        capped=self.capped)

    def sessions(self):
        """The sessions' files, this one first, then the older ones newest first."""
        others = sorted((p for p in self.folder.glob(PREFIX + '*.jsonl') if p != self.path), key=lambda p: p.name, reverse=True)
        return [self.path] + others

    def flush(self):
        with self.lock:
            try:
                self._summary_due(force=bool(self.counts))
                self.file.flush()
            except (OSError, ValueError):
                self.failed += 1

    def close(self):
        with self.lock:
            try:
                self._summary_due(force=bool(self.counts))
                self.file.close()
            except (OSError, ValueError):
                pass


class Tee(io.TextIOBase):
    """A stream that writes through to the one it stands for and copies each whole line into the log (`console`,
    with its stream's name). What a library prints to the server's window is in the log too."""

    def __init__(self, raw, name):
        super().__init__()
        self.raw, self.name = raw, name
        self.held = ''
        self.lock = threading.Lock()

    def write(self, text):
        if self.raw is not None:
            try: self.raw.write(text)
            except (OSError, ValueError): pass
        with self.lock:
            self.held += text
            *lines, self.held = self.held.split('\n')
        for line in lines:
            if line.strip() and LOG is not None: LOG.write('console', stream=self.name, words=line.rstrip())
        return len(text)

    def flush(self):
        if self.raw is not None:
            try: self.raw.flush()
            except (OSError, ValueError): pass

    @property
    def encoding(self): return getattr(self.raw, 'encoding', 'utf-8')

    def __getattr__(self, name):
        # what else a caller asks of the stream (its buffer, reconfigure) is the raw stream's
        if name == 'raw': raise AttributeError(name)
        return getattr(self.raw, name)

    def isatty(self): return bool(self.raw is not None and self.raw.isatty())

    def fileno(self):
        if self.raw is None: raise OSError('no stream')
        return self.raw.fileno()


# ---------------------------------------------------------------------------------------------------------- the server's
LOG = None        # the serving server's log (start), else None: the functions below then do nothing


def start(folder, roots=None, **session):
    """The server's log made, what it prints copied into it, a thread's failure logged, and the session's line
    written with `session`'s fields besides the system's."""
    global LOG
    LOG = Log(folder, roots)
    if not isinstance(sys.stdout, Tee): sys.stdout = Tee(sys.stdout, 'out')
    if not isinstance(sys.stderr, Tee): sys.stderr = Tee(sys.stderr, 'err')
    threading.excepthook = thread_failed
    from version import VERSION
    offset = datetime.now().astimezone().utcoffset()
    LOG.write('session', logVersion=LOG_VERSION, version=VERSION, python=sys.version.split()[0],
              os=platform.platform(), cpus=os.cpu_count(), memoryMb=physical_memory(),
              utcOffsetMinutes=round(offset.total_seconds() / 60) if offset is not None else None, **session)
    return LOG


def stop():
    """The log flushed and closed, the streams given back (the server stopping, or a test)."""
    global LOG
    log, LOG = LOG, None
    for name in ('stdout', 'stderr'):
        stream = getattr(sys, name)
        if isinstance(stream, Tee) and stream.raw is not None: setattr(sys, name, stream.raw)
    if threading.excepthook is thread_failed: threading.excepthook = threading.__excepthook__
    if log is not None: log.close()


def write(kind, **fields):
    if LOG is not None: LOG.write(kind, **fields)


def request(method, path, status, ms, size=None, error=None):
    if LOG is not None: LOG.request(method, path, status, ms, size, error)


def set_roots(roots):
    if LOG is not None: LOG.set_roots(roots)


def raw_stderr():
    """The server's window: stderr without the copy into the log (a failure written once, as an `error`)."""
    return sys.stderr.raw if isinstance(sys.stderr, Tee) else sys.stderr


def server_error(route, error):
    """A route's failure (viewer.py answer): an `error` with its traceback, and the traceback in the server's window
    as before."""
    text = traceback.format_exc()
    write('error', where='server', route=route, words=str(error) or type(error).__name__, stack=text)
    try: print(text, end='', file=raw_stderr(), flush=True)
    except (OSError, ValueError, AttributeError): pass


def thread_failed(args):
    """threading.excepthook: a thread of the server's that failed (a job's follower), logged and shown."""
    if args.exc_type is SystemExit: return
    text = ''.join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback))
    write('error', where='thread', thread=getattr(args.thread, 'name', None), words=str(args.exc_value), stack=text)
    try: print(f'Exception in thread {getattr(args.thread, "name", "?")}:\n{text}', end='', file=raw_stderr(), flush=True)
    except (OSError, ValueError, AttributeError): pass


# ----------------------------------------------------------------------------------------------------------- the reader
def events_of(text):
    """The events of a log's text, a line that is not JSON passed over."""
    out = []
    for line in text.splitlines():
        try: event = json.loads(line)
        except ValueError: continue
        if isinstance(event, dict): out.append(event)
    return out


def read_source(path):
    """What a log or a bug report holds: {sessions: [(name, events)], words, report}."""
    path = Path(path)
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            sessions = [(n, events_of(z.read(n).decode('utf-8', 'replace'))) for n in sorted(names)
                        if n.startswith('logs/') and n.endswith('.jsonl')]
            words = z.read('what-happened.txt').decode('utf-8', 'replace') if 'what-happened.txt' in names else ''
            report = json.loads(z.read('report.json')) if 'report.json' in names else {}
        return dict(sessions=sessions, words=words, report=report)
    return dict(sessions=[(path.name, events_of(path.read_text(encoding='utf-8', errors='replace')))], words='', report={})


def clock_of(event):
    return str(event.get('t', ''))[11:23]


def said(event):
    """An event in one line, for the reader."""
    kind = event.get('kind')
    skip = {'t', 'ms', 'src', 'tab', 'kind', 'stack'}
    parts = [f'{k}={json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v}' for k, v in event.items() if k not in skip]
    who = event.get('src', '?') + (f':{event["tab"]}' if event.get('tab') else '')
    return f'{clock_of(event)} {who:13} {kind:9} ' + ' '.join(parts)[:300]


def summary(source, everything=False, around=None):
    """The reader's lines for a log or a report (read_source's)."""
    out = []
    report = source.get('report') or {}
    if report: out.append(f'Bug report made {report.get("madeAt")} by editor {report.get("editorVersion")}'
                          + (f'; left out: {", ".join(report["leftOut"])}' if report.get('leftOut') else ''))
    if source.get('words', '').strip(): out += ['', 'What happened:', *('  ' + l for l in source['words'].strip().splitlines())]
    for name, events in source['sessions']:
        out += ['', f'== {name}: {len(events)} events']
        for e in events:
            if e.get('kind') in ('session', 'page'): out.append('  ' + said(e))
        errors = [i for i, e in enumerate(events) if e.get('kind') == 'error']
        if errors:
            out += ['', f'Errors ({len(errors)}):']
            for i in errors[:30]:
                out.append('  ' + said(events[i]))
                if events[i].get('stack'): out += ['      ' + l for l in str(events[i]['stack']).strip().splitlines()[-8:]]
                before = [e for e in events[max(0, i - 20):i] if e.get('kind') not in ('frames', 'requests', 'console')]
                out += ['      before: ' + said(e) for e in before[-8:]]
        timed = [(t, e) for e in events if isinstance(t := took(e), (int, float)) and not isinstance(t, bool)]
        if timed:
            out += ['', 'Slowest:']
            out += [f'  {t / 1000:8.1f} s  ' + said(e) for t, e in sorted(timed, key=lambda p: -p[0])[:15]]
        frames = [e for e in events if e.get('kind') in ('frames', 'requests')]
        if frames:
            out += ['', 'Frames and memory, minute by minute:']
            out += ['  ' + said(e) for e in frames[:120]]
        if around:
            near = [e for e in events if abs(seconds_of(e) - seconds_of(dict(t='0000-00-00T' + around))) <= 60]
            out += ['', f'Around {around}:'] + ['  ' + said(e) for e in near]
        if everything:
            out += ['', 'Every event:'] + ['  ' + said(e) for e in events]
    return out


def took(event):
    """How long an event's step took, in ms (a job's seconds too), or None."""
    if event.get('kind') == 'job' and isinstance(event.get('seconds'), (int, float)): return event['seconds'] * 1000
    return event.get('took') if event.get('kind') in ('slow', 'freeze', 'request', 'open', 'save') else None


def seconds_of(event):
    try:
        h, m, s = str(event.get('t', ''))[11:23].split(':')
        return int(h) * 3600 + int(m) * 60 + float(s)
    except ValueError:
        return -1e9


def main(argv=None):
    ap = argparse.ArgumentParser(description='Read an editor log or a bug report: the system, the user\'s words, '
                                             'each error with what led to it, the slowest steps, the frame times.')
    sub = ap.add_subparsers(dest='command', required=True)
    rd = sub.add_parser('read', help='Print what a log (.jsonl) or a bug report (.zip) says')
    rd.add_argument('source', type=Path)
    rd.add_argument('--all', action='store_true', help='Every event too, as a timeline')
    rd.add_argument('--around', help='The events a minute either side of this time (HH:MM:SS)')
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            try: stream.reconfigure(errors='backslashreplace')
            except (OSError, ValueError): pass
    print('\n'.join(summary(read_source(args.source), everything=args.all, around=args.around)))


if __name__ == '__main__': main()
