"""Resolve editor selectors locally. Never accept an output path or a package name from the page."""
import hashlib
import json
from pathlib import Path

import installs
import pictures
import publication
import settings
from projects import ProjectError


def stale(message='The saved document or package changed. Prepare the preview again.'):
    return ProjectError(409, message, code='stale-preview')


def stamp(path):
    s = path.stat()
    return (s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def identity(manifest, mission=None, placement=None):
    return dict(rules=1, project=manifest.get('project'), source=manifest.get('source'),
                variant=manifest['variant'], buildId=manifest['buildId'], attempt=manifest.get('attempt'),
                mode='quick' if manifest.get('quick') else 'baked', builtAt=manifest.get('builtAt'),
                files=manifest['files'], mission=mission, placement=placement,
                omissions=manifest.get('leftOut') or [], current=True, gameTested=False,
                coordinates='stage' if placement else 'map', missionVerdict='unknown',
                exclusions=['Base package only. Mission scripts, cleanup, streamed levels and battle changes are excluded.'])


class Source:
    def __init__(self, projects, output, tests, request):
        self.projects, self.tests = projects, tests
        self.request = request
        if not isinstance(request, dict) or set(request) - {'project', 'revision', 'mission', 'test', 'prefab'}:
            raise ValueError('Expected a saved project or prefab test.')
        self.key = request.get('project') or request.get('prefab')
        if (not isinstance(self.key, str) or not 0 < len(self.key) <= 128 or
                type(request.get('revision')) is not int or
                not isinstance(request.get('mission', ''), str) or len(request.get('mission', '')) > 128 or
                bool(request.get('project')) == bool(request.get('prefab')) or
                'test' in request and not isinstance(request['test'], str)):
            raise ValueError('Invalid preview selector.')
        self.placement = self.job = None
        if request.get('prefab'):
            self.job = self.ready()
            self.placement = self.job['placement']
            self.variant = self.job['variant']
            self.output = tests.folder(self.job['id']) / 'artifacts'
            self.digest = self.job['snapshotHash']
        else:
            self.doc, _, self.digest, self.path = projects.capture(self.key)
            if self.doc.get('revision') != request['revision']:
                raise stale('The saved revision changed. Reopen the project.')
            self.variant = (self.doc.get('output') or {}).get('shipAs')
            self.output = Path(output)
        if not isinstance(self.variant, str) or not publication.VARIANT.fullmatch(self.variant):
            raise ValueError('Set a valid build name first.')
        self.folder = self.output / self.variant
        self.paths = [self.folder / 'manifest.json']
        self.token = None

    def ready(self):
        if self.tests:
            with self.tests.lock:
                jobs = [j for j in self.tests.jobs.values() if j['phase'] == 'ready' and not j.get('unsaved')
                        and (j.get('source') or {}).get('id') == self.key
                        and j['source']['revision'] == self.request['revision']]
                if jobs:
                    job = max(jobs, key=lambda j: j['createdAt'])
                    if self.request.get('test', job['id']) != job['id']:
                        raise stale()
                    return dict(job)
        raise ProjectError(404, 'Prepare a matching saved prefab stage with Test in game.', code='no-stage')

    def read(self, dest=None):
        if not self.paths[0].is_file():
            raise ProjectError(404, 'No matching package. A quick build is enough.', code='no-build')
        with publication.guard(self.output, self.variant):
            if self.folder.resolve() != self.output.resolve() / self.variant:
                raise stale()
            if self.job:
                manifest = self.tests._package(self.job, self.job['buildId'])
            else:
                manifest, _ = installs.read_package(self.folder)
                project, source = manifest.get('project') or {}, manifest.get('source') or {}
                base = self.doc['source']
                if (project.get('id') != self.key or project.get('revision') != self.request['revision']
                        or project.get('sha256') != self.digest or manifest.get('variant') != self.variant
                        or not manifest.get('buildId') or source.get('map') != base.get('map')
                        or not source.get('sha256') or source['sha256'] != base.get('sha256')
                        or not source.get('exporterVersion')
                        or (manifest.get('picture') and manifest['picture'].get('sha256') != pictures.named(self.doc))):
                    raise stale('This build does not match the saved project. A quick build is enough.')
            rel = settings.COOKED + '/' + self.variant + '.upk'
            paths = [self.paths[0]] + [self.folder / name for name in manifest['files']]
            if rel not in manifest['files'] or any(p.resolve().parent != self.folder.resolve() / settings.COOKED for p in paths[1:]):
                raise stale('Missing or invalid built map package.')
            self.paths = paths
            before = self.stamps()
            if dest is not None:
                data = (self.folder / rel).read_bytes()
                if hashlib.sha256(data).hexdigest() != manifest['files'][rel]:
                    raise stale()
                dest.write_bytes(data)
            if before != self.stamps() or self.token is not None and self.token != before:
                raise stale()
            self.token = before
            self.info = identity(manifest, self.request.get('mission'), self.placement)
            if self.job:
                self.info.update(test=self.job['id'], snapshotHash=self.digest)
        self.check()

    def stamps(self):
        return tuple(stamp(p) for p in self.paths)

    def check(self):
        try:
            if self.job:
                if self.ready() != self.job:
                    raise stale()
            elif self.projects.capture(self.key)[2] != self.digest:
                raise stale()
            if self.token != self.stamps():
                raise stale()
        except OSError:
            raise stale() from None

    def cache_key(self):
        return json.dumps([self.request, self.digest, self.token], sort_keys=True)
