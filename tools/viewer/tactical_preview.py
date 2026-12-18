"""One bounded preview worker per viewer. Request leases are independent across tabs."""
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import threading
import time
import uuid

import paths
paths.use('shapes', 'bake', 'upk', 'editor')
from projects import ProjectError
from tactical_source import Original, Source, stale
from tactical_grid import Grid
from tactical_queries import query


def token():
    return uuid.uuid4().hex


class Preview:
    IDLE = 180
    MAX_JOBS = 32
    MAX_CELLS = 400000

    def __init__(self, projects, output, tests, prefabs=None, live=None, assets=None):
        self.live = live
        self.prefabs = prefabs
        self.inputs = projects, output, tests
        self.assets = assets        # the user's assets folder, which a build's assets are checked against (asset_pins)
        self.lock = threading.RLock()
        self.worker = ThreadPoolExecutor(1, thread_name_prefix='preview')
        self.jobs = {}
        self.snapshots = OrderedDict()
        self.timer = None
        self.answers = OrderedDict()

    def expire(self):
        with self.lock:
            self.timer = None
            for job, state in list(self.jobs.items()):
                if time.monotonic() - state['at'] > self.IDLE:
                    self.release(job)
            self.schedule()

    def schedule(self):
        if self.jobs and not self.timer:
            self.timer = threading.Timer(30, self.expire)
            self.timer.daemon = True
            self.timer.start()

    def release(self, job):
        with self.lock:
            state = self.jobs.pop(job, {})
            key = state.get('snapshot')
            if key in self.snapshots and self.snapshots[key][2] == job:
                self.drop(key)
            if not self.jobs and self.timer:
                self.timer.cancel()
                self.timer = None
        return dict(job=job, state='cancelled')

    def drop(self, key):
        self.snapshots.pop(key, None)
        for entry in list(self.answers):
            if entry[0] == key:
                del self.answers[entry]

    def submit(self, request, scan=False):
        with self.lock:
            if len(self.jobs) >= self.MAX_JOBS:
                raise ProjectError(429, 'Too many open previews. Close one and retry.', code='busy')
            job = token()
            self.jobs[job] = dict(at=time.monotonic(), state='scanning' if scan else 'verifying')
            self.schedule()
            self.worker.submit(self.run, job, request, scan)
            return self.status(job)

    def status(self, job):
        with self.lock:
            if job not in self.jobs:
                raise ProjectError(404, 'Preview request expired.', code='missing-job')
            state = self.jobs[job]
            state['at'] = time.monotonic()
            answer = dict(job=job, **{k: v for k, v in state.items() if k != 'at'})
        if answer.get('snapshot') and answer['state'] == 'ready':
            self.current(answer['snapshot'])
        return answer

    def run(self, job, request, scan):
        try:
            if job not in self.jobs:
                return
            if scan:
                result = self.answer(request, lambda: job not in self.jobs or request['snapshot'] not in self.snapshots)
            else:
                result = self.prepare(job, request)
            with self.lock:
                if job in self.jobs:
                    self.jobs[job].update(state='ready', **result)
        except Exception as exc:
            with self.lock:
                if job in self.jobs:
                    self.jobs[job].update(state='failed', error=str(exc), status=getattr(exc, 'status', 422),
                                          code=getattr(exc, 'extra', {}).get('code', 'unavailable'))

    def prepare(self, job, request):
        source = Original(self.live, request) if 'original' in request else Source(*self.inputs, request, self.prefabs, assets=self.assets)
        with TemporaryDirectory(prefix='preview-') as tmp:
            path = Path(tmp) / 'map.upk'
            source.read(path)
            with self.lock:
                if job not in self.jobs:
                    return {}
                self.jobs[job]['state'] = 'reading'
                grid = next((g for s, g, _ in self.snapshots.values() if s.cache_key() == source.cache_key()), None)
            if grid is None:
                grid = Grid.read(path)
                if len(grid.flags) + len(grid.floors) > self.MAX_CELLS:
                    raise ValueError('This grid exceeds the preview memory limit.')
                if job not in self.jobs:
                    return {}
                source.read()
        with self.lock:
            if job not in self.jobs:
                return {}
            for key, (old, _, _) in list(self.snapshots.items()):
                if old.key == source.key and old.token != source.token:
                    self.drop(key)
            snapshot = token()
            self.snapshots[snapshot] = (source, grid, job)
            self.jobs[job]['snapshot'] = snapshot
            while self.over_limit():
                self.drop(next(iter(self.snapshots)))
            return dict(source=source.info, grid=grid.summary(), snapshot=snapshot)

    def over_limit(self):
        grids = {id(g): g for _, g, _ in self.snapshots.values()}
        return len(grids) > 2 or sum(len(g.flags) + len(g.floors) for g in grids.values()) > self.MAX_CELLS

    def current(self, key):
        if not isinstance(key, str):
            raise ValueError('Missing snapshot.')
        with self.lock:
            if key not in self.snapshots:
                raise stale()
            source, grid, job = self.snapshots[key]
            self.snapshots.move_to_end(key)
            self.jobs[job]['at'] = time.monotonic()
        try:
            source.check()
        except ProjectError:
            with self.lock:
                self.drop(key)
            raise
        return source, grid

    def answer(self, request, cancelled=lambda: False):
        key = request.get('snapshot')
        source, grid = self.current(key)
        # Only small, repeatable answers. The snapshot already fixes every package and mission input.
        cache = None
        if request.get('op') in ('pair','tile') and not request.get('explain'):
            args = {k:v for k,v in request.items() if k not in ('snapshot','requestId')}
            encoded = json.dumps(args, sort_keys=True)
            if len(encoded) <= 512:
                cache = (key, encoded)
        with self.lock:
            result = self.answers.get(cache)
        if result is None:
            result = query(grid, request, cancelled)
            self.current(key)
            if cache:
                with self.lock:
                    if key in self.snapshots:
                        self.answers[cache] = result
                        if len(self.answers) > 128:
                            self.answers.popitem(last=False)
        return dict(snapshot=key, requestId=request.get('requestId'), source=source.info, result=result)

    def handle(self, method, parts, body):
        if method == 'GET':
            if len(parts) == 2 and parts[0] == 'jobs':
                return self.status(parts[1])
            if len(parts) == 4 and parts[0] == 'snapshots' and parts[2] == 'levels':
                source, grid = self.current(parts[1])
                return dict(snapshot=parts[1], source=source.info, rows=grid.level(int(parts[3])))
        elif method == 'POST' and isinstance(body, dict):
            if parts == ['prepare']:
                return self.submit(body)
            if parts == ['query']:
                if body.get('op') == 'scan':
                    self.current(body.get('snapshot'))
                    return self.submit(body, True)
                if body.get('explain') or body.get('basis') == 'predicted':
                    return self.worker.submit(self.answer, body).result()
                return self.answer(body)
            if len(parts) == 3 and parts[0] == 'jobs' and parts[2] == 'cancel':
                return self.release(parts[1])
        raise ValueError('Invalid preview operation.')
