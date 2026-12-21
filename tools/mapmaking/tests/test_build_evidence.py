"""What a check of a map's build examined: every build attempt keeps a run of its own, its package is proven to be
that attempt's build of the saved bytes field by field, and every reader of a build reads the project as it is saved
now and refuses a build of an earlier save (whichever way that save was made), reads a copy of the package proven
under its guard, proves the save and the package again as it ends, and keeps its report on the attempt it read. An
earlier save's build is read as historical only when named and while its package is still in place. Against a
stand-in editor whose project routes keep the project in the workspace's own store and whose builds write made-up
packages into the workspace's builds folder, as the editor's capture and manifest name them; the cover check's reading
of a package is made up. No game install is read."""
import contextlib
import json
from pathlib import Path
import unittest
from unittest import mock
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
            revision, sha, attempt, build_id = self.captured(True, self.choices(body, edit))
            job = dict(attempt=attempt, state='built', revision=revision, digest=sha, buildId=build_id, lines=['built %s' % build_id])
            self.routes[('GET', '/projects/%s/build.json' % self.id)] = lambda body: dict(state='built', job=job)
            return 202, dict(state='running', job=dict(job, state='running'))
        self.routes[('POST', '/projects/%s/build' % self.id)] = start

    @staticmethod
    def choices(body, edit):
        def apply(m):
            enabled = {k: v for k, v in body.get('packageOptions', {}).items() if v}
            if enabled:
                m.update(packageOptions=enabled)
            if edit:
                edit(m)
        return apply

    def queue_route(self, edit=None):
        rows = []
        def add(body):
            revision, sha, attempt, build_id = self.captured(False, self.choices(body, edit))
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
        document['view'] = dict(document['view'], camera=[96 * document['revision'], 3000, 0])
        return self.store.save(self.id, document, document['revision'])

    # ---- the three failures -------------------------------------------------------------------------------------
    def test_build_commands_and_validate_resolve_defaults_by_mode(self):
        import map_validation as mv
        self.queue_route()
        self.quick_route()
        both = dict(compact=True, paint256=True)
        for args, options in [([], both), (['--no-compact'], {'paint256': True}),
                              (['--no-paint-256'], {'compact': True}), (['--no-compact', '--no-paint-256'], {}),
                              (['--quick'], {'compact': True}), (['--quick', '--compact'], {'compact': True}),
                              (['--quick', '--paint-256'], both), (['--quick', '--no-compact'], {}),
                              (['--quick', '--no-compact', '--paint-256'], {'paint256': True}),
                              (['--quick', '--compact', '--paint-256'], both)]:
            code, result = self.mapmaker('build', 'yard', *args)
            self.assertEqual(code, 0, result)
            self.assertEqual(result['data']['packageOptions'], options)
            self.assertIn('256 pixels' if options.get('paint256') else '512 pixels', result['summary'])
            endpoint = '/projects/%s/build' % self.id if '--quick' in args else '/manager/queue'
            wire = self.stand.asked('POST', endpoint)[-1][2]['packageOptions']
            self.assertEqual(wire, dict(compact='compact' in options, paint256='paint256' in options))
            build = self.folder.run(result['run']).record['build']
            self.assertEqual(build['identity'].get('packageOptions'), options or None)
        with contextlib.ExitStack() as stack:
            for module, func in [(mv.map_runs, 'run_compile'), (mv.project_checks, 'run_check_project'),
                                 (mv.build_checks, 'run_check_build'), (mv.cover_checks, 'run_check_cover'),
                                 (mv.play_checks_map, 'run_check_play'), (mv.weight_checks, 'run_check_size')]:
                stack.enter_context(mock.patch.object(module, func, return_value=Result(func)))
            for mode, options in [('--quick', {'compact': True}), ('--baked', both)]:
                code, result = self.mapmaker('validate', 'yard', mode)
                self.assertEqual(code, 0, result)
                self.assertEqual(result['data']['steps']['make']['data']['packageOptions'], options)

    def test_validate_retains_failures_skips_and_attempt(self):
        import map_validation as mv
        self.quick_route()
        attempt = self.build()
        play = Result('check play')
        play.skip('no-intent', 'no route claims')
        with contextlib.ExitStack() as stack:
            for module, func in [(mv.map_runs, 'run_compile'), (mv.project_checks, 'run_check_project'),
                                 (mv.build_checks, 'run_check_build'), (mv.cover_checks, 'run_check_cover'),
                                 (mv.weight_checks, 'run_check_size')]:
                stack.enter_context(mock.patch.object(module, func, return_value=Result(func)))
            stack.enter_context(mock.patch.object(mv.play_checks_map, 'run_check_play', return_value=play))
            code, result = self.mapmaker('validate', 'yard', '--existing')
            self.assertEqual((code, result['run'], result['data']['complete']), (0, attempt.run, False), result)
            self.assertEqual(result['data']['steps']['play']['counts'], dict(skipped=1))
            self.assertTrue(self.folder.run(attempt.run).path('validation.json').is_file())
            self.assertEqual(self.mapmaker('validate', 'yard', '--strict')[0], 1)
            play.error('route-none', 'sealed')
            self.assertEqual(self.mapmaker('validate', 'yard')[0], 1)
            self.page_edit()
            self.assertEqual(self.mapmaker('validate', 'yard', '--existing')[0], 3)

    def test_runs_keeps_skipped_counts(self):
        self.quick_route()
        attempt = self.build()
        play = Result('check play', 'yard')
        play.skip('no-intent', 'no routes')
        self.folder.run(attempt.run).note_check('play', play)
        code, answer = self.mapmaker('runs', 'yard')
        detail = answer['data']['runs'][0]['checkDetails']['play']
        self.assertEqual((code, detail['complete'], detail['counts']['skipped']), (0, False, 1))
        self.assertIn('incomplete, 1 skipped', answer['summary'])

    def test_a_save_after_the_build_leaves_no_current_check_of_it(self):
        self.quick_route()
        self.build()
        self.page_edit()
        with self.assertRaises(Stop) as stop:
            project_checks.BuiltRun(self.ws, 'yard')
        self.assertEqual((stop.exception.status, stop.exception.code), (CONFLICT, 'stale-save'))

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
                       packageOptions=lambda m: m.pop('packageOptions'),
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
                                        picture=None, packageOptions={'compact': True}))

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


    # ---- saves made after a build, each way the workspace's copy changes --------------------------------------------
    def settings_save(self):
        """A settings command's save (through the project route, as map_settings saves), with the run it records."""
        document = self.store.load(self.id)
        body = {k: v for k, v in document.items() if k not in ('revision', 'savedAt')}
        body['backgroundSound'] = dict(cue='SoundAmbience.Forest_Cue')
        self.stand.client.save_project(self.id, body, document['revision'])
        map_runs.run_for(self.folder, *map_runs.saved_file(self.ws, None, self.id))

    def placed(self, document):
        """The editor's copy of the project put in the workspace as its file, as a fetch or a put leaves it: its bytes
        as that editor saved them, written over the workspace's file in one piece."""
        import atomic_files
        _, _, _, path = self.store.capture(self.id)
        atomic_files.write_bytes(path, (json.dumps(document, indent=1, ensure_ascii=False) + '\n').encode('utf-8'))

    def fetched(self):
        """A fetch of the user's copy, saved there at the same revision number as the build's (another store's count):
        equal revisions, other bytes."""
        document = self.store.load(self.id)
        document.update(savedAt='2026-12-14T11:00:00Z', view=dict(document['view'], target=[96, 0, 0]))
        self.placed(document)
        self.assertEqual(self.store.load(self.id)['revision'], document['revision'])

    def put_back(self):
        """A put: the user's editor saved the copy as its next revision, and that save came back as the working copy."""
        document = self.store.load(self.id)
        document.update(revision=document['revision'] + 1, savedAt='2026-12-14T12:00:00Z', name=document['name'])
        self.placed(document)

    READERS = (('check', 'build', 'yard'), ('check', 'cover', 'yard'), ('cover', 'map', 'yard'), ('cover', 'why', 'yard', '1', '1', '0'),
               ('check', 'play', 'yard'), ('shapes', 'check', 'yard'), ('check', 'light', 'yard', 'crate'), ('check', 'size', 'yard'))

    def mapmaker(self, *argv):
        with self.stand.serving():
            code, answer, _ = sf.run_main(*argv, '--workspace', self.ws.root)
        return code, answer

    def test_each_way_of_saving_after_a_build_leaves_every_reader_refusing_it(self):
        for way, save in (('settings', self.settings_save), ('fetch', self.fetched), ('put', self.put_back), ('page', self.page_edit)):
            with self.subTest(way=way):
                self.quick_route()
                built = self.build()
                self.assertEqual(project_checks.BuiltRun(self.ws, 'yard').run.name, built.run)     # (current until the save)
                save()
                for argv in self.READERS:
                    code, answer = self.mapmaker(*argv)
                    self.assertEqual((code, answer['status'], answer['data'].get('code')), (3, 'conflict', 'stale-save'), (way, argv))
                    self.assertEqual(answer['next'], 'mapmaker build yard --quick --compact, then the checks again')
                self.assertNotIn('checks', self.folder.run(built.run).record)

    # ---- the checks of one save's attempts, apart -----------------------------------------------------------------------
    @contextlib.contextmanager
    def cover_reading(self, meanwhile=None):
        """check cover's reading of the build made up (no game package is read): it notes where it read the package from,
        and `meanwhile()` runs while it reads."""
        import cover_checks
        self.read_from = []

        def built(upk, *, ws):
            self.assertEqual(ws.root, self.ws.root)
            self.read_from.append(Path(upk))
            return object()

        def audit(result, *args, **more):
            result.data['coverage'] = dict(rule=dict(judged=0, blocks=0, sideTiles=0, lacking=0), blocks=dict(offLines=0),
                                           breakables=dict(fault=0))
            if meanwhile:
                meanwhile()
        with mock.patch.object(cover_checks, 'Built', built), mock.patch.object(cover_checks, 'check_cover', audit), \
                mock.patch.object(cover_checks, 'keep_words', lambda *args: None):
            yield

    def test_play_control_has_an_independent_failure_report(self):
        import play_checks_map as checks
        self.quick_route()
        attempt = self.build()
        run = self.folder.run(attempt.run)
        run.note_check('play', Result('play'))
        def fail(result, *args, **kwargs):
            result.error('blocked', 'closed as expected')
            return {}
        with mock.patch('tile_links.Map'), mock.patch('cover_checks.Built'), \
                mock.patch('cover_checks.built_names', return_value={}), mock.patch.object(checks, 'PlayMap'), \
                mock.patch.object(checks, 'check_play', fail):
            code, answer = self.mapmaker('check', 'play', 'yard', '--control')
        self.assertEqual(code, 1, answer)
        statuses = self.folder.run(attempt.run).record['checks']
        self.assertEqual(statuses['play']['status'], 'ok')
        self.assertEqual(statuses['play-control']['status'], 'failed')
        self.assertTrue(run.path('play-control-report.json').is_file())

    def test_quick_cover_then_baked_on_one_save_keep_their_own_reports(self):
        self.quick_route()
        quick = self.build()
        with self.cover_reading():
            code, answer = self.mapmaker('check', 'cover', 'yard')
        self.assertEqual((code, answer['run'], answer['data']['complete']), (0, quick.run, True))
        inspected = answer['data']['inspected']
        self.assertEqual({k: inspected[k] for k in ('run', 'input', 'attempt', 'mode', 'revision', 'sha256', 'buildId', 'current', 'historical')},
                         dict(run=quick.run, input=self.folder.run(quick.run).record['input'], attempt=quick.data['attempt'], mode='quick',
                              revision=1, sha256=quick.data['sha256'], buildId=quick.data['buildId'], current=True, historical=False))
        # the package was read from a copy of its own, proven and gone once the check ended
        [read] = self.read_from
        self.assertIn(self.ws.state / 'checking', read.parents)
        self.assertFalse(read.exists())
        quick_report = self.folder.run(quick.run).path('cover-check-report.json')
        kept = quick_report.read_bytes()
        self.assertEqual(json.loads(kept)['data']['inspected']['attempt'], quick.data['attempt'])
        # a baked build of the same save: an attempt of its own, unchecked
        self.queue_route()
        baked = self.build(quick=False)
        code, answer = self.mapmaker('runs', 'yard')
        rows = {r['run']: r for r in answer['data']['runs']}
        self.assertEqual((rows[quick.run]['checks'], rows[baked.run]['checks']), (dict(cover=OK), {}))
        self.assertEqual(answer['data']['newest'], dict(quick=quick.run, baked=baked.run))
        self.assertTrue(rows[baked.run]['current'])
        self.assertFalse(rows[quick.run]['current'])           # (its package is the baked build's now)
        self.assertIn('Newest baked build: %s, built, current; unchecked.' % baked.run, answer['summary'])
        with self.cover_reading():
            code, answer = self.mapmaker('check', 'cover', 'yard')
        self.assertEqual((code, answer['run'], answer['data']['inspected']['mode']), (0, baked.run, 'baked'))
        self.assertTrue(self.folder.run(baked.run).path('cover-check-report.json').is_file())
        self.assertEqual(quick_report.read_bytes(), kept)
        # the quick attempt named: its package is the baked build's, so it is not read
        code, answer = self.mapmaker('check', 'cover', 'yard', '--build-run', quick.run)
        self.assertEqual((code, answer['data']['code']), (3, 'stale-build'))

    def test_a_package_replaced_or_a_save_made_while_a_check_reads_leaves_no_pass(self):
        self.quick_route()
        first = self.build()
        later = []
        with self.cover_reading(lambda: later.append(self.build())):
            code, answer = self.mapmaker('check', 'cover', 'yard')
        self.assertEqual((code, answer['status'], answer['data']['code']), (3, 'conflict', 'stale-build'))
        self.assertEqual(self.folder.run(first.run).record['checks']['cover']['status'], 'stale')
        self.assertNotIn('checks', self.folder.run(later[0].run).record)
        self.assertEqual(json.loads(self.folder.run(first.run).path('cover-check-report.json').read_text(encoding='utf-8'))['status'], CONFLICT)
        # a save while it reads the build of the save before
        with self.cover_reading(self.page_edit):
            code, answer = self.mapmaker('check', 'cover', 'yard')
        self.assertEqual((code, answer['data']['code']), (3, 'stale-save'))
        self.assertEqual(self.folder.run(later[0].run).record['checks']['cover']['status'], 'stale')

    def test_an_earlier_save_is_read_as_historical_while_its_package_verifies(self):
        self.quick_route()
        first = self.build()
        self.page_edit()
        with self.cover_reading():
            code, answer = self.mapmaker('check', 'cover', 'yard', '--build-run', first.run)
        self.assertEqual((code, answer['run']), (0, first.run))
        self.assertEqual((answer['data']['inspected']['historical'], answer['data']['inspected']['current']), (True, False))
        [said] = [f for f in answer['findings'] if f['code'] == 'historical-build']
        self.assertEqual(said['level'], 'warning')
        self.assertIn('revision 2 now', said['message'])
        cover = self.folder.run(first.run).record['checks']['cover']
        self.assertEqual((cover['status'], cover['historical']), (OK, True))
        code, answer = self.mapmaker('runs', 'yard')
        row = next(r for r in answer['data']['runs'] if r['run'] == first.run)
        self.assertEqual((row['current'], row['historical']), (False, ['cover']))
        self.assertIn('cover: ok (historical)', answer['summary'])
        # a build of the save as it is now replaces that package: the earlier one can't be read any more
        self.quick_route()
        self.build()
        code, answer = self.mapmaker('check', 'cover', 'yard', '--build-run', first.run)
        self.assertEqual((code, answer['data']['code']), (3, 'stale-build'))

    def test_a_build_recorded_before_builds_were_proven_is_unverified(self):
        data = self.store.capture(self.id)[1]
        legacy = self.folder.new_run().keep_project(json.loads(data), data)
        _, manifest = sf.write_package(self.ws.builds, self.id, 1, 'att-old', project_sha=sf.sha256(data))
        files = {'%s.upk' % sf.VARIANT: manifest['files']['CookedPCConsole/%s.upk' % sf.VARIANT]}
        legacy.record['build'] = dict(mode='quick', attempt='att-old', buildId=manifest['buildId'], variant=sf.VARIANT, revision=1,
                                      sha256=sf.sha256(data), files=files)
        legacy.save()
        code, answer = self.mapmaker('check', 'build', 'yard')
        self.assertEqual((code, answer['data']['code'], answer['next']),
                         (4, 'unverified-build', 'mapmaker build yard --quick --no-compact'))
        code, answer = self.mapmaker('runs', 'yard')
        self.assertIn('quick build, unverified', answer['summary'])

if __name__ == '__main__':
    unittest.main()
