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


def same_prefab(saved, snapshot):
    """Allow the builder to sort pieces and omit server file metadata."""
    def content(doc):
        return dict({k: v for k, v in doc.items() if k != 'file'},
                    pieces=sorted(doc.get('pieces', []), key=lambda p: p['actor']))
    return content(saved) == content(snapshot)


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
    def __init__(self, projects, output, tests, request, prefabs=None, assets=None):
        self.projects, self.tests = projects, tests
        self.assets = assets        # the user's assets folder: a build made of other assets is stale (asset_pins)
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
        self.prefabs = prefabs
        if request.get('prefab'):
            self.job = self.ready()
            self.placement = self.job['placement']
            self.variant = self.job['variant']
            self.output = tests.folder(self.job['id']) / 'artifacts'
            self.digest = self.job['snapshotHash']
            if not prefabs:
                raise stale('No prefab library for this stage.')
            self.doc, _, self.saved, self.path = prefabs.capture(self.key)
            snapshot = json.loads((tests.folder(self.job['id']) / 'snapshot.json').read_bytes())
            if self.doc.get('revision') != request['revision'] or not same_prefab(self.doc, snapshot):
                raise stale('The stage was built for another prefab snapshot. Prepare it again.')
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
                from export import EXPORT_VERSION
                manifest, _ = installs.read_package(self.folder)
                project, source = manifest.get('project') or {}, manifest.get('source') or {}
                base = self.doc['source']
                if (project.get('id') != self.key or project.get('revision') != self.request['revision']
                        or project.get('sha256') != self.digest or manifest.get('variant') != self.variant
                        or not manifest.get('buildId') or source.get('map') != base.get('map')
                        or not source.get('sha256') or source['sha256'] != base.get('sha256')
                        or source.get('exporterVersion') != EXPORT_VERSION
                        or (manifest.get('picture') and manifest['picture'].get('sha256') != pictures.named(self.doc))):
                    raise stale('This build does not match the saved project. A quick build is enough.')
                # (an asset it was made from changed, was deleted or came back since: asset_pins.build_changes)
                import asset_pins
                if found := asset_pins.build_changes(manifest, self.assets):
                    raise stale(asset_pins.stale_words(found) + ' A quick build is enough.')
            rel = settings.COOKED + '/' + self.variant + '.upk'
            paths = [self.paths[0]] + [self.folder / name for name in manifest['files']]
            if rel not in manifest['files'] or any(p.resolve().parent != self.folder.resolve() / settings.COOKED for p in paths[1:]):
                raise stale('Missing or invalid built map package.')
            if self.job:
                folder = self.tests.folder(self.job['id'])
                paths.extend(folder / name for name in ('snapshot.json','project.json','test.json'))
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
                self.info.update(test=self.job['id'], snapshotHash=self.digest,
                                 omissions=[i for i in self.job.get('issues', []) if i.get('leftOut')])
        self.check()

    def stamps(self):
        return tuple(stamp(p) for p in self.paths)

    def check(self):
        try:
            if self.job:
                if self.ready() != self.job or self.prefabs.capture(self.key)[2] != self.saved:
                    raise stale()
            elif self.projects.capture(self.key)[2] != self.digest:
                raise stale()
            if self.token != self.stamps():
                raise stale()
        except OSError:
            raise stale() from None

    def cache_key(self):
        return json.dumps([self.request, self.digest, self.token, self.info], sort_keys=True)


class Original:
    """Only the exact package behind an exported catalogue entry may stand for an untouched map."""
    def __init__(self, live, request):
        from export import EXPORT_VERSION
        self.live = live
        name, mission = request.get('original'), request.get('mission')
        if (not isinstance(name, str) or not isinstance(mission, str) or len(mission) > 128 or
                set(request) != {'original','sha256','mission'}):
            raise ValueError('Invalid original map selector.')
        entry = live and live.catalogue['maps'].get(name)
        self.digest = request['sha256']
        if (not entry or not live.exports or not entry.get('root') or entry.get('scope') != 'map' or
                not self.digest or self.digest != entry.get('sha256') or entry['priority'][0] != EXPORT_VERSION):
            raise stale('Prepare the current original map export first.')
        self.key = name
        self.path = Path(live.exports.package(name))
        self.token = stamp(self.path)
        self.info = dict(rules=1, original=True, mode='original', variant=name, source=dict(map=name, sha256=self.digest),
                         mission=mission, buildId=self.digest, omissions=[], current=True, gameTested=False,
                         coordinates='map', missionVerdict='unknown', exclusions=['Original package only. Streams and mission scripts are excluded.'])

    def check(self):
        entry = self.live.catalogue['maps'].get(self.key)
        try:
            if (not entry or entry.get('sha256') != self.digest or self.token != stamp(self.path) or
                    Path(self.live.exports.package(self.key)) != self.path):
                raise stale()
        except OSError:
            raise stale() from None

    def read(self, dest=None):
        self.check()
        if dest:
            data = self.path.read_bytes()
            if hashlib.sha256(data).hexdigest() != self.digest:
                raise stale('Original package changed. Prepare this map again.')
            dest.write_bytes(data)
        elif installs.sha256(self.path) != self.digest:
            raise stale()
        self.check()

    def cache_key(self):
        return json.dumps([self.key, self.digest, self.info['mission'], self.token])
