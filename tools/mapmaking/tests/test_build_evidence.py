"""What a check of a map's build examined (KB-81): every build attempt keeps a run of its own, and its package is
proven to be that attempt's build of the saved bytes field by field. Against a stand-in editor whose project routes
keep the project in the workspace's own store and whose builds write made-up packages into the workspace's builds
folder, as the editor's capture and manifest name them. No game install is read."""
import unittest
import uuid

import mapmaking_fixtures as fx
import spine_fixtures as sf
from command_results import CONFLICT, OK, UNAVAILABLE, Result, Stop
import map_runs
import project_checks


class Evidence(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = sf.Stand(self, self.ws, sf.Library())
        self.folder, self.base = sf.make_map(self.ws, store=self.stand.projects)
        self.id = self.base['id']
        self.store = self.stand.projects.store
        self.routes = self.stand.editor.routes
        self.attempts = 0

    # ---- the stand-in's builds, as the editor's: the saved file captured, its package published, the job named ----
    def captured(self, quick, edit):
        """The saved file captured and its package written as the Build writes one (the picture it names in it); `edit`
        then changes the manifest. (revision, sha, attempt, the build's id as the editor names it to the job)."""
        import pictures
        document, data, sha, _ = self.store.capture(self.id)
        self.attempts += 1
        attempt = 'att-%d' % self.attempts
        sf.write_package(self.ws.builds, self.id, document['revision'], attempt, quick=quick, project_sha=sha,
                         picture=pictures.named(document), edit=edit)
        return document['revision'], sha, attempt, '%s-%s' % (sf.VARIANT, attempt[:8])

    def quick_route(self, edit=None):
        def start(body):
            revision, sha, attempt, build_id = self.captured(True, edit)
            job = dict(attempt=attempt, state='built', revision=revision, digest=sha, buildId=build_id, lines=['built %s' % build_id])
            self.routes[('GET', '/projects/%s/build.json' % self.id)] = lambda body: dict(state='built', job=job)
            return 202, dict(state='running', job=dict(job, state='running'))
        self.routes[('POST', '/projects/%s/build' % self.id)] = start

    def queue_route(self, edit=None):
        rows = []

        def add(body):
            revision, sha, attempt, build_id = self.captured(False, edit)
            rows[:] = [dict(itemId='item-%d' % self.attempts, project=self.id, name='Spine Yard', state='built', attempt=attempt,
                            revision=revision, result=dict(buildId=build_id, revision=revision))]
            return 202, dict(appended=[self.id], alreadyQueued=[], reset=[])
        self.routes[('POST', '/manager/queue')] = add
        self.routes[('GET', '/manager/queue.json')] = lambda body: dict(
            available=True, state='finished' if rows else 'idle', queueId='q-1' if rows else None, revision=4 + len(rows), items=list(rows))

    def build(self, quick=True):
        with self.stand.serving():
            return map_runs.build_saved(self.ws, 'yard', self.stand.client, quick=quick)

    def page_edit(self):
        """A save made in the page (no run of the workspace's records it): the camera moved."""
        document = self.store.load(self.id)
        document['view'] = dict(document['view'], camera=[96, 3000, 0])
        return self.store.save(self.id, document, document['revision'])

    # ---- the failures --------------------------------------------------------------------------------------------
    def test_a_baked_attempt_of_the_same_save_starts_unchecked(self):
        self.quick_route()
        quick = self.build()
        run = project_checks.BuiltRun(self.ws, 'yard')
        run.run.note_check('cover', Result('check cover', 'yard'))
        self.queue_route()
        baked = self.build(quick=False)
        self.assertNotEqual(baked.run, quick.run)
        self.assertNotIn('checks', self.folder.run(baked.run).record)
        self.assertEqual(self.folder.run(quick.run).record['checks']['cover']['status'], OK)
        self.assertEqual(project_checks.BuiltRun(self.ws, 'yard').run.name, baked.run)

    def test_a_package_naming_other_bytes_is_not_the_build(self):
        for field, edit in (('project', lambda m: m['project'].update(sha256='0' * 64)),
                            ('source', lambda m: m['source'].update(sha256='1' * 64))):
            with self.subTest(field):
                self.quick_route(edit)
                with self.assertRaises(Stop) as stop:
                    self.build()
                self.assertEqual((stop.exception.status, stop.exception.code), (CONFLICT, 'stale-build'))

    # ---- the identity, field by field -------------------------------------------------------------------------------
    def test_each_field_of_the_identity_alone(self):
        other = 'f' * 64
        changed = dict(project=lambda m: m['project'].update(id=str(uuid.uuid4())),
                       revision=lambda m: m['project'].update(revision=m['project']['revision'] + 1),
                       sha256=lambda m: m['project'].update(sha256=other),
                       map=lambda m: m['source'].update(map=sf.OTHER),
                       sourceSha256=lambda m: m['source'].update(sha256=sf.OTHER_SHA),
                       variant=lambda m: m.update(variant='Other_Yard'),
                       attempt=lambda m: m.update(attempt='att-other'),
                       mode=lambda m: m.update(quick=not m['quick']),
                       buildId=lambda m: m.update(buildId='Spine_Yard-other'),
                       picture=lambda m: m.update(picture=dict(sha256=other, format='DXT1')))
        self.assertEqual(sorted(changed), sorted(field for field, _ in map_runs.IDENTITY))
        for field, change in changed.items():
            with self.subTest(changed=field):
                self.quick_route(change)
                with self.assertRaises(Stop) as stop:
                    self.build()
                self.assertEqual((stop.exception.status, stop.exception.code), (CONFLICT, 'stale-build'))
                build = self.folder.run().record['build']
                self.assertEqual((build['state'], [p['field'] for p in build['problems']]), ('mismatch', [field]))
        # a field the proof needs and the manifest does not name: the package is unverified, never taken
        dropped = dict(project=lambda m: m['project'].pop('id'), revision=lambda m: m['project'].pop('revision'),
                       sha256=lambda m: m['project'].pop('sha256'), map=lambda m: m['source'].pop('map'),
                       sourceSha256=lambda m: m['source'].pop('sha256'), variant=lambda m: m.pop('variant'),
                       attempt=lambda m: m.pop('attempt'))
        self.assertEqual(sorted(dropped), sorted(map_runs.REQUIRED))
        for field, drop in dropped.items():
            with self.subTest(dropped=field):
                self.quick_route(drop)
                with self.assertRaises(Stop) as stop:
                    self.build()
                self.assertEqual((stop.exception.status, stop.exception.code), (UNAVAILABLE, 'unverified-build'))
                build = self.folder.run().record['build']
                self.assertEqual((build['state'], [p['field'] for p in build['problems']]), ('unverified', [field]))
        # the passing case names each field right, and the attempt is recorded by it
        self.quick_route()
        result = self.build()
        identity = self.folder.run(result.run).record['build']['identity']
        self.assertEqual(identity, dict(project=self.id, revision=1, sha256=result.data['sha256'], map=sf.MAP, sourceSha256=sf.SHA,
                                        variant=sf.VARIANT, attempt=result.data['attempt'], mode='quick', buildId=result.data['buildId'],
                                        picture=None))

    def test_the_map_picture_the_project_names(self):
        document = self.store.load(self.id)
        document['picture'] = dict(sha256='a' * 64)
        self.store.save(self.id, document, document['revision'])
        self.quick_route()
        result = self.build()
        self.assertEqual(self.folder.run(result.run).record['build']['identity']['picture'], 'a' * 64)
        self.assertNotIn('picture-left-out', [f['code'] for f in result.findings])
        # the Build may leave a picture out (it says why): still this build, said as a warning
        self.quick_route(lambda m: (m.pop('picture'), m.update(pictureNote='the map picture a1b2 is not kept')))
        result = self.build()
        self.assertEqual(result.outcome(), OK)
        [left] = [f for f in result.findings if f['code'] == 'picture-left-out']
        self.assertIn('the map picture a1b2 is not kept', left['message'])
        # a baked build's identity is proven the same way, its build id the queue row's
        self.queue_route(lambda m: m.update(buildId='Spine_Yard-other'))
        with self.assertRaises(Stop) as stop:
            self.build(quick=False)
        self.assertEqual([p['field'] for p in self.folder.run().record['build']['problems']], ['buildId'])


if __name__ == '__main__':
    unittest.main()
