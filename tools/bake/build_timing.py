"""One CLI tool's non-overlapping phase times, counts and rate-limited editor progress.

The copy tool and its relight child have separate clocks. Process CPU excludes children.
Library calls and spawned workers stay quiet unless the CLI has started a recording.
"""
from contextlib import contextmanager
import json
import time


class Clock:
    def __init__(self, tool):
        self.tool = tool
        self.phases = {}
        self.counts = {}
        self.start = self.last = (time.perf_counter(), time.process_time())
        self.active = 'other'
        self.message = None
        self.sent = 0

    def switch(self, name):
        now = time.perf_counter(), time.process_time()
        pair = self.phases.setdefault(self.active, [0., 0.])
        for i in (0, 1):
            pair[i] += now[i] - self.last[i]
        self.last, self.active = now, name

    def report(self, complete):
        self.switch('other')
        return dict(tool=self.tool, complete=complete, wall=round(self.last[0] - self.start[0], 4),
                    cpu=round(self.last[1] - self.start[1], 4), counts=self.counts,
                    phases={k: dict(wall=round(w, 4), cpu=round(c, 4)) for k, (w, c) in self.phases.items()})


_clock = None


@contextmanager
def recording(tool):
    """Print one record even on a normal exception. The parent keeps it with its attempt."""
    global _clock
    previous = _clock
    clock = _clock = Clock(tool)
    complete = False
    try:
        yield
        complete = True
    finally:
        _clock = previous
        print('build-timing: ' + json.dumps(clock.report(complete), separators=(',', ':')), flush=True)


def phase(name, message=None):
    if _clock is not None:
        _clock.switch(name)
        if message:
            progress(message)


@contextmanager
def measure(name):
    if _clock is None:
        yield
        return
    previous = _clock.active
    _clock.switch(name)
    try:
        yield
    finally:
        _clock.switch(previous)


def count(name, n=1):
    if _clock is not None:
        _clock.counts[name] = _clock.counts.get(name, 0) + n


def progress(message, done=0, total=None):
    if _clock is None:
        return
    now = time.perf_counter()
    key = message, total
    if key == _clock.message and done != total and now - _clock.sent < .5:
        return
    _clock.message, _clock.sent = key, now
    print('progress: ' + message + (f' {done}/{total}' if total else ''), flush=True)
