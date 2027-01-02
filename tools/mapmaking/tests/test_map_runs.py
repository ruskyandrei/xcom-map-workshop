"""A map's folder and its runs (map_runs.py): runs named and found, the saved project a run is about, a built package
read under its guard and proven to be a run's (or refused as stale), and the compile and build commands against a
stand-in editor: a quick build followed to its very attempt, a full build through the queue with one request id kept
for a retry, and every way they end without a package that is theirs. No game install is read."""
import datetime as real_datetime
import json
import re
from pathlib import Path
import unittest
from unittest import mock

import mapmaking_fixtures as fx
import spine_fixtures as sf
from command_results import CONFLICT, FAILED, OK, UNAVAILABLE, USAGE, Result, Stop
from editor_client import EditorError
import compiler
import map_runs


def clock(*when):
    """map_runs' datetime with its clock stopped at one moment."""
    class Stopped(real_datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return real_datetime.datetime(*when, tzinfo=tz)

    class Module:
        datetime, timezone = Stopped, real_datetime.timezone
    return mock.patch.object(map_runs, 'datetime', Module)


class PackageOptions(unittest.TestCase):
    def test_help_explains_each_choice_and_conflicting_limits_are_refused(self):
        import io
        import mapmaker
        parser = mapmaker.parser()
        for command, phrases in [('build', ['--no-paint-256', '--paint-256', '256 pixels', '512 pixels',
                                            'default for full builds', 'default for Quick builds']),
                                 ('validate', ['quick build with 512 px', 'baked build with 256 px'])]:
            with mock.patch('sys.stdout', new_callable=io.StringIO) as out, self.assertRaises(SystemExit) as shown:
                parser.parse_args([command, '--help'])
            self.assertEqual(shown.exception.code, 0)
            help_text = ' '.join(out.getvalue().split())
            self.assertIn('Quick and full builds apply lossless compression automatically', help_text)
            self.assertNotIn('--compact', help_text)
            self.assertNotIn('--no-compact', help_text)
            for phrase in phrases:
                self.assertIn(phrase, help_text)
        with mock.patch('sys.stderr', new_callable=io.StringIO), self.assertRaises(SystemExit) as stopped:
            parser.parse_args(['build', 'yard', '--paint-256', '--no-paint-256'])
        self.assertEqual(stopped.exception.code, 2)

    def test_legacy_runs_retry_with_their_own_compression_and_page_size(self):
        import mapmaker
        parser = mapmaker.parser()
        for mode in ('baked', 'quick'):
            for options in ({}, {'compact': True}, {'paint256': True}, {'compact': True, 'paint256': True}):
                build = dict(mode=mode)
                if options:
                    build['packageOptions'] = options
                args = parser.parse_args(map_runs.build_again('yard', build).split()[1:])
                self.assertIs(args.quick, mode == 'quick')
                self.assertIs(args.compact, 'compact' in options)
                self.assertIs(args.paint256, options.get('paint256', None if args.quick else False))


class Folders(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.folder, self.base = sf.make_map(self.ws)

    def test_a_maps_folder(self):
        self.assertEqual(self.folder.record()['id'], self.base['id'])
        self.assertEqual(self.folder.base()['revision'], 1)
        with self.assertRaises(Stop) as stop:
            map_runs.map_of(self.ws, 'quarry')
        self.assertEqual(stop.exception.status, UNAVAILABLE)
        self.assertIn("no map 'quarry' (it has: yard)", stop.exception.message)
        self.assertIn('--key quarry', stop.exception.next)
        self.assertEqual(map_runs.map_of(self.ws, 'yard').key, 'yard')
        with self.assertRaises(Stop) as stop:
            map_runs.MapFolder(self.ws, '../yard')
        self.assertEqual(stop.exception.status, USAGE)
        empty = map_runs.MapFolder(self.ws, 'empty')
        empty.write_record(name='Empty')
        with self.assertRaises(Stop) as stop:
            empty.base()
        self.assertEqual(stop.exception.status, UNAVAILABLE)

    def test_runs_named_for_their_start_and_found(self):
        with self.assertRaises(Stop) as stop:
            self.folder.run()
        self.assertEqual((stop.exception.status, stop.exception.next), (UNAVAILABLE, 'mapmaker generate yard'))
        with clock(2026, 12, 14, 10, 0, 0):
            runs = [self.folder.new_run() for _ in range(3)]
        self.assertEqual([r.name for r in runs], ['20261214-100000', '20261214-100000-2', '20261214-100000-3'])
        self.assertEqual(runs[0].record, dict(run='20261214-100000', key='yard', started='2026-12-14T10:00:00Z'))
        self.assertEqual(self.folder.run().name, '20261214-100000-3')
        with clock(2026, 12, 14, 10, 0, 1):
            later = self.folder.new_run()
        self.assertEqual(self.folder.run().name, later.name)
        self.assertEqual(self.folder.run('20261214-100000-2').record['run'], '20261214-100000-2')
        with self.assertRaises(Stop) as stop:
            self.folder.run('20991231-000000')
        self.assertEqual((stop.exception.status, stop.exception.next), (UNAVAILABLE, 'mapmaker runs yard'))
        # the newest that has a part
        runs[1].record['build'] = dict(mode='quick')
        runs[1].save()
        self.assertEqual(self.folder.run(having='build').name, runs[1].name)
        with self.assertRaises(Stop) as stop:
            self.folder.run(having='compile')
        self.assertEqual(stop.exception.next, 'mapmaker compile yard')

    def test_a_runs_generator_files_fall_back_to_the_generation_it_stands_on(self):
        # a generation writes tags, boxes and its intent; a save made since (settings, a paste) keeps the project alone
        with clock(2026, 12, 14, 10, 0, 0):
            old, generation, saved = [self.folder.new_run() for _ in range(3)]
        old.keep_json('tags.json', {'a': 'old crate'})
        old.keep_json('intent.json', {'rooms': ['old']})
        generation.keep_json('tags.json', {'a': 'crate'})
        generation.keep_json('boxes.json', {'a': [0, 1, 0, 1, 0, 1]})
        generation.keep_json('intent.json', {'rooms': ['shed']})
        self.assertEqual(map_runs.generator_file(saved, 'intent.json'), ({'rooms': ['shed']}, generation.name))
        self.assertEqual(map_runs.generator_file(saved, 'tags.json'), ({'a': 'crate'}, generation.name))
        self.assertEqual(map_runs.generator_file(generation, 'boxes.json')[1], generation.name)
        self.assertEqual(map_runs.generator_run(saved).name, generation.name)
        # an earlier run asks of the generation before it, never of a later one
        self.assertEqual(map_runs.generator_file(old, 'intent.json'), ({'rooms': ['old']}, old.name))
        # a generation that declared no intent has none, though an older one had: its own layout is what was built
        generation.path('intent.json').unlink()
        self.assertEqual(map_runs.generator_file(saved, 'intent.json'), (None, None))
        # no generation before a run: nothing
        with clock(2026, 12, 14, 9, 0, 0):
            first = self.folder.new_run()
        self.assertEqual(map_runs.generator_file(first, 'tags.json'), (None, None))
        self.assertIsNone(map_runs.generator_run(first))

    def test_ten_runs_in_one_second_keep_their_order(self):
        with clock(2026, 12, 14, 10, 0, 0):
            runs = [self.folder.new_run() for _ in range(11)]
        self.assertEqual(runs[-1].name, '20261214-100000-11')
        self.assertEqual(self.folder.run().name, runs[-1].name)

    def test_the_saved_project_a_run_is_about(self):
        run = self.folder.new_run()
        with self.assertRaises(Stop) as stop:
            run.project()
        self.assertEqual(stop.exception.status, UNAVAILABLE)
        data = json.dumps(self.base, indent=1).encode('utf-8')
        run.keep_project(self.base, data)
        self.assertEqual(run.record['project'], dict(id=self.base['id'], revision=1, file='project.json', sha256=sf.sha256(data)))
        self.assertEqual(self.folder.run(run.name).project(), self.base)
        check = Result('check cover')
        check.warn('side', 'a crate gives no cover to the east')
        check.skip('breakables', 'no group')
        run.note_check('cover', check, run.path('cover-report.json'))
        self.assertEqual({k: v for k, v in self.folder.run(run.name).record['checks']['cover'].items() if k != 'at'},
                         dict(status=OK, complete=False, report='cover-report.json', counts=dict(warning=1, skipped=1)))
        # what ran with nothing skipped covered all it was asked to; a check whose save or package changed meanwhile
        # is no pass, whatever it found
        run.note_check('build', Result('check build'), historical=True)
        run.note_check('play', Result('check play'), stale=True)
        checks = self.folder.run(run.name).record['checks']
        self.assertEqual((checks['build']['status'], checks['build']['complete'], checks['build']['historical']), (OK, True, True))
        self.assertEqual(checks['play']['status'], 'stale')

    def test_a_snapshot_is_the_saved_bytes_themselves(self):
        data = json.dumps(self.base, indent=1).encode('utf-8') + b'\n'
        run = self.folder.new_run().keep_saved(data)
        self.assertEqual(run.path('project.json').read_bytes(), data)
        self.assertEqual(run.record['project'], dict(id=self.base['id'], revision=1, file='project.json', sha256=sf.sha256(data), raw=True))
        self.assertEqual((run.saved_bytes(), run.project()), (data, self.base))
        self.assertIsNone(self.folder.new_run().keep_project(self.base, data).saved_bytes())    # (a document written again)

    def test_run_for_takes_the_newest_run_only_for_the_same_bytes(self):
        data = b'{"id": "p", "revision": 1}'
        first = map_runs.run_for(self.folder, dict(id='p', revision=1), data)
        self.assertEqual(map_runs.run_for(self.folder, dict(id='p', revision=1), data).name, first.name)
        with clock(2099, 1, 1, 0, 0, 0):
            other = map_runs.run_for(self.folder, dict(id='p', revision=2), b'{"id": "p", "revision": 2}')
        self.assertNotEqual(other.name, first.name)
        self.assertEqual(other.record['project']['revision'], 2)
        # an older run of the same bytes is not the newest: a new run is made
        with clock(2099, 1, 1, 0, 0, 1):
            again = map_runs.run_for(self.folder, dict(id='p', revision=1), data)
        self.assertNotIn(again.name, (first.name, other.name))
        # a build attempt's run, newer still, is never a save's: the save's own run is found past it
        with clock(2099, 1, 1, 0, 0, 2):
            attempt = map_runs.attempt_run(self.folder, again, data, quick=True)
        self.assertEqual((attempt.record['input'], attempt.saved_bytes()), (again.name, data))
        self.assertEqual(map_runs.run_for(self.folder, dict(id='p', revision=1), data).name, again.name)
        self.assertEqual(self.folder.newest_save().name, again.name)
        self.assertEqual([(r.name, r.record['build']['state']) for r in self.folder.attempts()], [(attempt.name, 'requested')])


class Packages(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.folder, self.base = sf.make_map(self.ws)
        self.data = json.dumps(self.base, indent=1).encode('utf-8')
        self.sha = sf.sha256(self.data)
        self.run = map_runs.attempt_run(self.folder, self.folder.new_run().keep_saved(self.data), self.data, quick=True)

    def built(self, attempt='a-1', revision=1, quick=True):
        """The run's attempt recorded as built of the package written for it, as build_saved records one it proved."""
        sf.write_package(self.ws.builds, self.base['id'], revision, attempt, quick=quick, project_sha=self.sha)
        manifest, files, folder = map_runs.read_package(self.ws.builds, sf.VARIANT)
        expected = map_runs.expected_identity(self.data, attempt, quick, manifest['buildId'])
        self.assertEqual(map_runs.identity_problems(expected, manifest), [])
        self.run.record['build'] = dict(state='built', **map_runs.build_record(manifest, files, folder, self.sha, expected))
        self.run.save()
        return manifest, files

    def stale(self):
        with self.assertRaises(Stop) as stop:
            map_runs.package_of(self.run)
        self.assertEqual((stop.exception.status, stop.exception.code), (CONFLICT, 'stale-build'))
        quick = self.run.record['build']['mode'] == 'quick'
        flags = '--quick --no-compact' if quick else '--no-compact --no-paint-256'
        self.assertEqual(stop.exception.next, 'mapmaker build yard %s, then the checks again' % flags)

    def test_a_package_is_read_and_recorded(self):
        manifest, files = self.built()
        self.assertEqual(files, {'Spine_Yard.upk': manifest['files']['CookedPCConsole/Spine_Yard.upk']})
        build = self.run.record['build']
        self.assertEqual({k: build[k] for k in ('mode', 'attempt', 'buildId', 'variant', 'revision', 'sha256', 'sourceDigest')},
                         dict(mode='quick', attempt='a-1', buildId=manifest['buildId'], variant=sf.VARIANT, revision=1, sha256=self.sha,
                              sourceDigest=sf.SHA))
        self.assertEqual(build['identity'], dict(project=self.base['id'], revision=1, sha256=self.sha, map=sf.MAP, sourceSha256=sf.SHA,
                                                 variant=sf.VARIANT, attempt='a-1', mode='quick', buildId=manifest['buildId'], picture=None))
        folder, again = map_runs.package_of(self.folder.run(self.run.name))
        self.assertEqual((folder.name, again), (sf.VARIANT, manifest))

    def test_a_build_recorded_before_builds_were_proven_is_unverified(self):
        # (a run.json from before: the build on the save's run, with no identity; its reports stay readable)
        self.built()
        legacy = self.folder.new_run().keep_project(self.base, self.data)
        legacy.record['build'] = {k: v for k, v in self.run.record['build'].items() if k not in ('identity', 'state')}
        legacy.record['checks'] = dict(cover=dict(status=OK, report='cover-check-report.json'))
        legacy.save()
        with self.assertRaises(Stop) as stop:
            map_runs.package_of(self.folder.run(legacy.name))
        self.assertEqual((stop.exception.status, stop.exception.code, stop.exception.next),
                         (UNAVAILABLE, 'unverified-build', 'mapmaker build yard --quick --no-compact'))
        self.assertEqual(self.folder.run(legacy.name).record['checks']['cover']['status'], OK)
        # an attempt that did not end built has no package to read
        self.run.record['build'].update(state='failed', error='patchtool stopped')
        self.run.save()
        with self.assertRaises(Stop) as stop:
            map_runs.package_of(self.run)
        self.assertEqual(stop.exception.code, 'no-package')
        self.assertIn('did not end built (failed: patchtool stopped)', stop.exception.message)

    def test_a_file_changed_after_its_manifest_is_no_package(self):
        self.built()
        (self.ws.builds / sf.VARIANT / 'CookedPCConsole' / 'Spine_Yard.upk').write_bytes(b'changed since')
        with self.assertRaises(Stop) as stop:
            map_runs.package_of(self.run)
        self.assertEqual((stop.exception.status, stop.exception.code), (UNAVAILABLE, 'no-package'))
        with self.assertRaises(Stop) as stop:
            map_runs.read_package(self.ws.builds, 'Not_Built')
        self.assertEqual(stop.exception.code, 'no-package')

    def test_a_later_build_makes_the_runs_evidence_stale(self):
        self.built()
        sf.write_package(self.ws.builds, self.base['id'], 1, 'a-2', project_sha=self.sha)       # another attempt of the same bytes
        self.stale()
        self.built()
        sf.write_package(self.ws.builds, self.base['id'], 2, 'a-1', project_sha=self.sha)       # the same attempt's name, another revision
        self.stale()
        self.built()
        sf.write_package(self.ws.builds, self.base['id'], 1, 'a-1', quick=False, project_sha=self.sha,
                         data=(self.ws.builds / sf.VARIANT / 'CookedPCConsole' / 'Spine_Yard.upk').read_bytes())
        self.stale()            # a full build where the quick one was, its files alike
        self.built(quick=False)
        self.assertEqual(self.run.record['build']['mode'], 'baked')
        sf.write_package(self.ws.builds, self.base['id'], 1, 'a-1', quick=False, project_sha=self.sha, data=b'baked again')
        with self.assertRaises(Stop) as stop:
            map_runs.package_of(self.run)
        self.assertEqual((stop.exception.code, stop.exception.next),
                         ('stale-build', 'mapmaker build yard --no-compact --no-paint-256, then the checks again'))

    def test_a_timed_out_attempt_is_settled_from_its_package(self):
        self.run.record['build'].update(state='timed-out', attempt='a-7')
        self.run.save()
        self.assertFalse(map_runs.settle(self.run))                         # (no package yet)
        sf.write_package(self.ws.builds, self.base['id'], 1, 'a-8', project_sha=self.sha)
        self.assertFalse(map_runs.settle(self.run))                         # another attempt's
        sf.write_package(self.ws.builds, self.base['id'], 1, 'a-7', project_sha='0' * 64)
        self.assertFalse(map_runs.settle(self.run))                         # its attempt's name, other bytes
        self.assertEqual(self.run.record['build']['state'], 'timed-out')
        _, manifest = sf.write_package(self.ws.builds, self.base['id'], 1, 'a-7', project_sha=self.sha)
        self.assertTrue(map_runs.settle(self.run))
        build = self.folder.run(self.run.name).record['build']
        self.assertEqual((build['state'], build['identity']['attempt'], build['buildId']), ('built', 'a-7', manifest['buildId']))
        self.assertEqual(map_runs.package_of(self.run)[1], manifest)
        self.assertFalse(map_runs.settle(self.run))                         # (once built, nothing to settle)

    def test_a_run_with_no_build(self):
        with self.assertRaises(Stop) as stop:
            map_runs.package_of(self.folder.new_run())
        self.assertEqual((stop.exception.status, stop.exception.next), (UNAVAILABLE, 'mapmaker build yard --quick'))

    def test_a_pending_quick_attempt_keeps_its_original_compression(self):
        with self.assertRaises(Stop) as stop:
            map_runs.package_of(self.run)
        self.assertEqual((stop.exception.status, stop.exception.next), (UNAVAILABLE, 'mapmaker build yard --quick --no-compact'))


class Building(fx.Computer):
    """build_saved and compile_saved against a stand-in editor whose project routes keep the project in the
    workspace's own store; the builds folder is the workspace's."""

    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = sf.Stand(self, self.ws, sf.Library())
        self.folder, self.base = sf.make_map(self.ws, store=self.stand.projects)
        self.id = self.base['id']
        self.routes = self.stand.editor.routes

    def project_bytes(self):
        return (self.ws.projects / 'Spine Yard.json').read_bytes()

    def build(self, quick=True, **more):
        with self.stand.serving():
            return map_runs.build_saved(self.ws, 'yard', self.stand.client, quick=quick, **more)

    def package(self, revision, attempt, quick=True):
        """The package a build of the saved file writes: its manifest names the SHA-256 of the bytes it captured."""
        return sf.write_package(self.ws.builds, self.id, revision, attempt, quick=quick, project_sha=sf.sha256(self.project_bytes()),
                                edit=lambda m: m.update(packageOptions=dict(compact=True)))

    # ---- quick ----------------------------------------------------------------------------------------------------
    def quick(self, states, attempt='att-1', package=True, post=None):
        def start(body):
            if package:
                self.package(1, attempt)
            return 202, dict(state='running', job=dict(attempt=attempt, state='running', revision=1, lines=[]))
        self.routes[('POST', '/projects/%s/build' % self.id)] = post or start
        self.routes[('GET', '/projects/%s/build.json' % self.id)] = sf.scripted(
            [dict(state=s.get('state', 'running'), job=dict(dict(attempt=attempt, state='running', revision=1, lines=[], stage='building'), **s))
             for s in states])

    def test_a_quick_build_is_followed_to_its_attempt_and_recorded(self):
        self.quick([dict(), dict(stage='lighting'), dict(state='built', lines=['built Spine_Yard'])])
        result = self.build()
        self.assertEqual((result.outcome(), result.revision, result.data['mode'], result.data['attempt']), (OK, 1, 'quick', 'att-1'))
        self.assertEqual(self.stand.asked('POST', '/projects/%s/build' % self.id)[0][2],
                         dict(quick=True, packageOptions=dict(compact=True, paint256=False)))
        run = self.folder.run(result.run)
        build = run.record['build']
        sha = sf.sha256(self.project_bytes())
        self.assertEqual((build['state'], build['mode'], build['attempt'], build['revision'], build['sha256']), ('built', 'quick', 'att-1', 1, sha))
        self.assertEqual((run.record['project']['sha256'], run.saved_bytes()), (sha, self.project_bytes()))
        self.assertEqual(map_runs.read_json(run.path('manifest.json'))['attempt'], 'att-1')
        self.assertEqual(map_runs.package_of(run)[1]['attempt'], 'att-1')
        self.assertEqual(result.data['input'], run.record['input'])
        self.assertEqual(self.folder.run(run.record['input']).record['project']['sha256'], sha)     # (the save's run)
        self.assertIn('unlit', result.summary)
        # the same saved file built again: a run of its own, of the same input; the first keeps its manifest and build
        self.quick([dict(state='built')], attempt='att-2')
        again = self.build()
        self.assertNotEqual(again.run, result.run)
        self.assertEqual(self.folder.run(again.run).record['input'], run.record['input'])
        self.assertEqual((self.folder.run(again.run).record['build']['attempt'], self.folder.run(result.run).record['build']['attempt']),
                         ('att-2', 'att-1'))
        self.assertEqual(map_runs.read_json(run.path('manifest.json'))['attempt'], 'att-1')
        with self.assertRaises(Stop) as stop:
            map_runs.package_of(self.folder.run(result.run))       # (its package is the second's now)
        self.assertEqual(stop.exception.code, 'stale-build')

    def test_another_builds_attempt_in_its_place_is_a_conflict(self):
        self.quick([dict(), dict(attempt='someone-elses')])
        with self.assertRaises(Stop) as stop:
            self.build()
        self.assertEqual(stop.exception.status, CONFLICT)
        build = self.folder.run().record['build']
        self.assertEqual((build['state'], build['attempt']), ('replaced', 'att-1'))
        self.assertNotIn('identity', build)

    def test_a_failed_build_keeps_its_last_lines(self):
        self.quick([dict(), dict(state='failed', error='patchtool stopped', lines=['reading', 'copying', 'patchtool stopped'])], package=False)
        with self.assertRaises(Stop) as stop:
            self.build()
        self.assertEqual(stop.exception.status, FAILED)
        self.assertIn('the quick build failed: patchtool stopped', stop.exception.message)
        run = self.folder.run()
        self.assertEqual(run.path('build-failed.txt').read_text(encoding='utf-8'), 'reading\ncopying\npatchtool stopped\n')
        self.assertEqual((run.record['build']['state'], run.record['build']['error']), ('failed', 'patchtool stopped'))
        self.assertNotIn('identity', run.record['build'])

    def test_a_package_of_another_attempt_or_revision_is_stale(self):
        for attempt, revision in (('att-9', 1), ('att-1', 2)):
            def start(body, attempt=attempt, revision=revision):
                self.package(revision, attempt)
                return 202, dict(job=dict(attempt='att-1', state='running'))
            self.quick([dict(state='built')], post=start)
            with self.assertRaises(Stop, msg=(attempt, revision)) as stop:
                self.build()
            self.assertEqual((stop.exception.status, stop.exception.code), (CONFLICT, 'stale-build'))
            build = self.folder.run().record['build']
            self.assertEqual(build['state'], 'mismatch')
            self.assertEqual([p['field'] for p in build['problems']], ['revision'] if revision == 2 else ['attempt'])

    def test_a_build_of_bytes_saved_after_the_command_read_them_is_stale(self):
        # the job says what it captured: another save came between this command's read and the build's capture
        self.quick([dict(state='built', digest='0' * 64)])
        with self.assertRaises(Stop) as stop:
            self.build()
        self.assertEqual((stop.exception.status, stop.exception.code), (CONFLICT, 'stale-build'))
        self.assertEqual(self.folder.run().record['build']['state'], 'mismatch')

    def test_a_package_that_names_no_hash_is_unverified(self):
        def start(body):
            sf.write_package(self.ws.builds, self.id, 1, 'att-1',       # (a manifest of no SHA-256 of the project)
                             edit=lambda m: m.update(packageOptions=dict(compact=True)))
            return 202, dict(job=dict(attempt='att-1', state='running'))
        self.quick([dict(state='built')], post=start)
        with self.assertRaises(Stop) as stop:
            self.build()
        self.assertEqual((stop.exception.status, stop.exception.code), (UNAVAILABLE, 'unverified-build'))
        self.assertIn('does not name the SHA-256 of the project file\'s bytes', stop.exception.message)
        self.assertEqual(self.folder.run().record['build']['state'], 'unverified')

    def test_a_busy_server_is_a_conflict(self):
        self.routes[('POST', '/projects/%s/build' % self.id)] = lambda body: (409, dict(error='Not built: URB_Bar is building.', building='p2'))
        with self.assertRaises(Stop) as stop:
            self.build()
        self.assertEqual(stop.exception.status, CONFLICT)
        self.assertIn('URB_Bar is building', stop.exception.message)

    def test_a_build_that_does_not_end_is_waited_for_a_bounded_time(self):
        self.quick([dict()])
        with self.assertRaises(Stop) as stop:
            self.build(wait=30)
        self.assertEqual(stop.exception.status, FAILED)
        self.assertLess(len(self.stand.asked('GET', '/projects/%s/build.json' % self.id)), 40)

    # ---- baked, through the queue ---------------------------------------------------------------------------------
    def queue(self, views, attempt='att-q', revision=1, post=None):
        def add(body):
            options = {k: v for k, v in body['packageOptions'].items() if v}
            sf.write_package(self.ws.builds, self.id, revision, attempt, quick=False, project_sha=sf.sha256(self.project_bytes()),
                             edit=lambda m: m.update(packageOptions=options) if options else None)
            return 202, dict(appended=body['projects'], alreadyQueued=[], reset=[])
        self.routes[('POST', '/manager/queue')] = post or add
        self.routes[('GET', '/manager/queue.json')] = sf.scripted(views)

    def row(self, state, **more):
        return dict(itemId='i-1', project=self.id, name='Spine Yard', state=state, **more)

    def idle(self):
        return dict(available=True, state='idle', queueId=None, revision=4, items=[])

    def test_packaging_choices_are_bound_to_the_saved_run_and_verified_on_read(self):
        options = dict(compact=True, paint256=True)

        def add(body):
            self.assertEqual(body['packageOptions'], options)
            sf.write_package(self.ws.builds, self.id, 1, 'att-q', quick=False, project_sha=sf.sha256(self.project_bytes()),
                             edit=lambda m: m.update(packageOptions=options, compressed=dict(after=1234, savedBytes=222)))
            return 202, dict(appended=body['projects'], alreadyQueued=[], reset=[])

        self.queue([self.idle(), dict(state='finished', queueId='q-1', revision=5,
                                      items=[self.row('built', attempt='att-q', revision=1)])], post=add)
        result = self.build(quick=False, **options)
        self.assertEqual(result.data['savedBytes'], 222)
        self.assertEqual(result.data['packageBytes'], len(b'a full build of revision 1, attempt att-q'))
        self.assertEqual(result.data['folderBytes'], result.data['packageBytes'] + result.data['metadataBytes'])
        self.assertEqual(result.data['metadataBytes'], (Path(result.data['folder']) / 'manifest.json').stat().st_size)
        self.assertEqual(result.data['megabytes'], 0.0)
        run = self.folder.run(result.run)
        self.assertEqual(run.record['build']['identity']['packageOptions'], options)
        map_runs.package_of(run)
        self.package(1, 'att-q', quick=False)
        with self.assertRaises(Stop) as stop:
            map_runs.package_of(run)
        self.assertEqual(stop.exception.code, 'stale-build')
        self.assertEqual(stop.exception.next, 'mapmaker build yard --compact --paint-256, then the checks again')

    def test_quick_build_cannot_silently_ignore_the_paint_option(self):
        self.quick([dict(state='built')])
        with self.assertRaises(Stop) as stop:
            self.build(paint256=True)
        self.assertEqual(stop.exception.code, 'stale-build')
        self.assertEqual(stop.exception.next, 'mapmaker build yard --quick --compact --paint-256')
        request = self.stand.asked('POST', '/projects/%s/build' % self.id)[0][2]
        self.assertEqual(request, dict(quick=True, packageOptions=dict(compact=True, paint256=True)))

    def test_full_builds_keep_independent_overrides_on_the_queue_and_retry(self):
        for compact, paint in ((False, True), (True, False), (False, False)):
            self.queue([self.idle(), dict(state='finished', queueId='q', revision=5,
                                          items=[self.row('built', attempt='att-q', revision=1)])])
            result = self.build(quick=False, compact=compact, paint256=paint)
            wire = self.stand.asked('POST', '/manager/queue')[-1][2]['packageOptions']
            self.assertEqual(wire, dict(compact=compact, paint256=paint))
            enabled = {k: True for k, v in wire.items() if v}
            self.assertEqual(result.data['packageOptions'], enabled)
            run = self.folder.run(result.run)
            map_runs.package_of(run)
            self.assertEqual(run.record['build']['identity'].get('packageOptions'), enabled or None)
            retry = 'mapmaker build yard %s %s' % ('--compact' if compact else '--no-compact',
                                                   '--paint-256' if paint else '--no-paint-256')
            self.assertEqual(map_runs.build_again('yard', run.record['build']), retry)

    def test_a_full_build_through_the_queue(self):
        self.queue([self.idle(), dict(state='running', queueId='q-1', revision=5, items=[self.row('waiting')]),
                    dict(state='running', queueId='q-1', revision=6, items=[self.row('building', attempt='att-q', revision=1)]),
                    dict(state='finished', queueId='q-1', revision=7, items=[self.row('built', attempt='att-q', revision=1)])])
        result = self.build(quick=False)
        self.assertEqual((result.outcome(), result.data['mode'], result.data['attempt']), (OK, 'baked', 'att-q'))
        self.assertEqual(result.data['packageOptions'], {'compact': True, 'paint256': True})
        self.assertIn('Compact compression', result.summary)
        self.assertIn('256 pixels', result.summary)
        [request] = [c[2] for c in self.stand.asked('POST', '/manager/queue')]
        self.assertEqual({k: request[k] for k in ('projects', 'queueId', 'expectedRevision')}, dict(projects=[self.id], queueId=None, expectedRevision=4))
        self.assertTrue(re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}', request['requestId']))
        build = self.folder.run(result.run).record['build']
        self.assertEqual((build['mode'], build['attempt']), ('baked', 'att-q'))
        # the request, the queue it went to and the row it was given are kept with the attempt
        self.assertEqual(build['request'], dict(requestId=request['requestId'], queueId=None, expectedRevision=4, itemId='i-1'))
        self.assertNotIn('unlit', result.summary)
        # a second build asks with a fresh request id
        self.queue([self.idle(), dict(state='finished', queueId='q-2', revision=9, items=[self.row('built', attempt='att-r', revision=1)])],
                   attempt='att-r')
        self.build(quick=False)
        ids = [c[2]['requestId'] for c in self.stand.asked('POST', '/manager/queue')]
        self.assertEqual(len(set(ids)), 2)

    def test_a_storage_fault_after_publication_preserves_the_verified_attempt(self):
        self.queue([self.idle(), dict(state='stopped', fault='Disk full', items=[
            self.row('built', attempt='att-q', revision=1)])])
        result = self.build(quick=False)
        self.assertEqual((result.outcome(), result.data['attempt']), (OK, 'att-q'))
        self.assertEqual(len(self.stand.asked('POST', '/manager/queue')), 1)

    def test_a_lost_answer_is_asked_again_with_the_same_request(self):
        self.queue([self.idle(), dict(state='finished', queueId='q-1', revision=7, items=[self.row('built', attempt='att-q', revision=1)])])
        real, lost = self.stand.client.post, []

        def post(path, body=None, **more):
            answer = real(path, body, **more)
            if path == '/manager/queue' and not lost:
                lost.append(body)       # the request arrived; its answer did not
                raise EditorError(0, 'no answer from the editor', None, 'POST', path)
            return answer
        self.stand.client.post = post
        self.assertEqual(self.build(quick=False).outcome(), OK)
        first, second = [c[2] for c in self.stand.asked('POST', '/manager/queue')]
        self.assertEqual(first, second)

    def test_two_lost_queue_replies_require_the_exact_request(self):
        from unittest.mock import patch
        for exact in (False, True):
            row = self.row('built', attempt='att-q', revision=1)
            view = dict(state='finished', queueId='q-1', revision=7, items=[row])
            self.queue([self.idle(), view, view])
            real = self.stand.client.post
            requests = []

            def lost(path, body=None, **more):
                real(path, body, **more)
                requests.append(body)
                row['requestId'] = body['requestId'] if exact else 'other'
                raise EditorError(0, 'no reply', None, 'POST', path)
            with patch.object(self.stand.client, 'post', lost):
                if exact:
                    self.assertEqual(self.build(quick=False).outcome(), OK)
                else:
                    with self.assertRaises(Stop) as stop:
                        self.build(quick=False)
                    self.assertEqual(stop.exception.code, 'queue-unconfirmed')
            self.assertEqual(requests, [requests[0]] * 2)

    def test_an_unreadable_queue_is_reported_before_submitting(self):
        self.queue([dict(self.idle(), state='unreadable', error='The attempt is malformed.')])
        with self.assertRaises(Stop) as stop:
            self.build(quick=False)
        self.assertEqual(stop.exception.status, CONFLICT)
        self.assertIn('attempt is malformed', str(stop.exception))
        self.assertEqual(self.stand.asked('POST', '/manager/queue'), [])

    def test_a_stopped_queue_is_a_conflict(self):
        stopped = dict(self.idle(), state='stopped', notice='Stopped by the user.', items=[self.row('waiting')])
        self.queue([stopped])
        with self.assertRaises(Stop) as stop:
            self.build(quick=False)
        self.assertEqual(stop.exception.status, CONFLICT)
        self.assertEqual(self.stand.asked('POST', '/manager/queue'), [])
        # stopped while this project waits
        self.queue([self.idle(), dict(state='running', queueId='q', revision=5, items=[self.row('waiting')]),
                    dict(state='stopped', queueId='q', revision=6, notice='Stopped.', items=[self.row('waiting')])])
        with self.assertRaises(Stop) as stop:
            self.build(quick=False)
        self.assertEqual(stop.exception.status, CONFLICT)
        # left the queue
        self.queue([self.idle(), dict(state='running', queueId='q', revision=5, items=[])])
        with self.assertRaises(Stop) as stop:
            self.build(quick=False)
        self.assertEqual(stop.exception.status, CONFLICT)

    def test_a_row_put_in_its_place_or_started_again(self):
        # another row of the project put where the one this request was given stood: another build, not this one's
        self.queue([self.idle(), dict(state='running', queueId='q', revision=5, items=[self.row('waiting')]),
                    dict(state='running', queueId='q', revision=6, items=[dict(self.row('building', attempt='att-x', revision=1), itemId='i-2')])])
        with self.assertRaises(Stop) as stop:
            self.build(quick=False)
        self.assertEqual(stop.exception.status, CONFLICT)
        self.assertIn('item i-1, now i-2', stop.exception.message)
        self.assertEqual(self.folder.run().record['build']['state'], 'replaced')
        # the queue started the row again (its first attempt was interrupted): the build is its last attempt's, proven
        # by that attempt's package
        self.queue([self.idle(), dict(state='running', queueId='q', revision=5, items=[self.row('building', attempt='att-1st', revision=1)]),
                    dict(state='finished', queueId='q', revision=7, items=[self.row('built', attempt='att-2nd', revision=1)])],
                   attempt='att-2nd')
        result = self.build(quick=False)
        build = self.folder.run(result.run).record['build']
        self.assertEqual((build['state'], build['attempt'], build['earlier']), ('built', 'att-2nd', ['att-1st']))

    def test_a_queue_row_that_fails_or_a_queue_not_there(self):
        self.queue([self.idle(), dict(state='finished', queueId='q', revision=5, items=[self.row('failed', error='the bake stopped', attempt='att-q')])])
        with self.assertRaises(Stop) as stop:
            self.build(quick=False)
        self.assertEqual(stop.exception.status, FAILED)
        self.assertIn('the full build failed: the bake stopped', stop.exception.message)
        self.queue([dict(available=False, reason='no UDK is set', state='unavailable', items=[])])
        with self.assertRaises(Stop) as stop:
            self.build(quick=False)
        self.assertEqual(stop.exception.status, UNAVAILABLE)
        self.queue([self.idle()], post=lambda body: (409, dict(error='The queue is stopping.', code='queue-stopping')))
        with self.assertRaises(Stop) as stop:
            self.build(quick=False)
        self.assertEqual(stop.exception.status, CONFLICT)

    # ---- compile, and the runs command ----------------------------------------------------------------------------
    def test_compile_reports_the_quarry_height_without_lowering_it(self):
        self.compile_grid([86, 80, 21], 'stage-levels-tall')

    def test_compile_reports_wide_grids_and_preserves_the_saved_size(self):
        self.compile_grid([128, 128, 12], 'stage-grid-volume')

    def compile_grid(self, grid, warning):
        path = game_scene_path(self.ws)
        scene = map_runs.read_json(path)
        map_runs.write_json(path, dict(scene, lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[]))
        self.stand.projects.store.save(self.id, dict(self.base, stage=dict(grid=grid)), self.base['revision'])
        with self.stand.serving():
            code, answer, _ = sf.run_main('compile', 'yard', '--workspace', self.ws.root)
        self.assertIn(warning, [f['code'] for f in answer['findings'] if f['level'] == 'warning'], answer)
        self.assertEqual(json.loads(self.project_bytes())['stage']['grid'], grid)

    def test_compile_reports_generated_pose_without_donor_scale(self):
        from export_math import transform
        path = game_scene_path(self.ws)
        scene = map_runs.read_json(path)
        donor = sf.placed('XComLevelActor_601', '10', 'XComLevelActor', [100, 2600, 0], layer='base', sourcePackage=sf.MAP,
                          scale=[2, 3, 4], componentTransform=transform([7, 11, 13], [0, 0, 0], [3, 2, 1.5]))
        scene['objects'].append(donor)
        map_runs.write_json(path, dict(scene, lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[]))
        block = dict(id='00000000-0000-4000-8000-000000000001', actor=donor['actor'] + '_copy1',
                     generated=dict(kind='ground', version=1, ground=dict(shape='block', x0=0, x1=192, y0=0, y1=96, height=64)),
                     components=[donor['component']], location=[0, 2600, 0.5], rotation=[0, 0, 0],
                     **{'from': dict(package=sf.MAP, level='base', actor=donor['actor'])})
        self.stand.projects.store.save(self.id, dict(self.base, added=[block]), self.base['revision'])
        before = self.project_bytes()
        with self.stand.serving():
            code, answer, _ = sf.run_main('compile', 'yard', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        report = map_runs.read_json(self.folder.run().path('compile-report.json'))
        entry, = [e for e in report['entities'] if e.get('entity') == block['actor']]
        self.assertEqual(entry['newBox'], [7, 199, 2611, 2707, 13.5, 77.5])
        self.assertEqual(self.project_bytes(), before)

    def test_compile_names_the_block_that_has_only_a_drawn_wall(self):
        path = game_scene_path(self.ws)
        scene = map_runs.read_json(path)
        loc = scene['objects'][1]['location']
        donor = sf.placed('XComFracLevelActor_601', '10', 'XComFracLevelActor', loc, layer='base', sourcePackage=sf.MAP)
        scene['objects'].append(donor)
        map_runs.write_json(path, dict(scene, lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[]))
        wall = dict(id='00000000-0000-4000-8000-000000000001', actor=donor['actor'] + '_copy1',
                    generated=dict(kind='fracWall', version=1, wall=dict(x0=0, x1=384, openings=[], seed=5)),
                    components=[donor['component']], location=loc, rotation=[0, 0, 0],
                    **{'from': dict(package=sf.MAP, level='base', actor=donor['actor'])})
        block = dict(id='00000000-0000-4000-8000-000000000002', actor=sf.P + 'CoverBlock_copy2',
                     template=dict(kind='cover', version=1), cover=dict(width=1, length=1, type='high', height=1),
                     location=loc, rotation=[0, 0, 0])
        group = dict(id='panel', locked=True, breakTogether=True, members=[dict(added=p['actor']) for p in (wall, block)])
        doc = dict(self.base, added=[wall, block], groups=[group])
        self.stand.projects.store.save(self.id, doc, self.base['revision'])
        with self.stand.serving():
            code, answer, _ = sf.run_main('compile', 'yard', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        warning, = [i for i in answer['findings'] if i['code'] == 'group-block-no-parent']
        self.assertEqual(warning['level'], 'warning')
        self.assertIn('CoverBlock_copy2', warning['message'])
        self.assertIn('panel', warning['message'])
        self.assertEqual(json.loads(self.project_bytes())['groups'], [group])

    def test_compile_warns_on_a_deleted_frame_and_a_backdrop_fence(self):
        path = game_scene_path(self.ws)
        scene = map_runs.read_json(path)
        loc = scene['objects'][1]['location']
        frame = sf.placed('XComLevelActor_601', '10', 'XComLevelActor', loc, layer='base', sourcePackage=sf.MAP,
                          archetype='DGN_DropShipSoldierSpawn.Prefabs.SoldierSpawns_DrpshipVol_12Arc0')
        fence = dict(frame, actor=sf.P + 'XComLevelActor_602', archetype='', component=sf.P + 'Fence.Mesh',
                     pieceFlags=dict(collides=False, bodySetup=True, roles=dict(walking='on')))
        scene['objects'].extend([frame, fence])
        map_runs.write_json(path, dict(scene, lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[]))
        target = lambda o: dict(package=sf.MAP, level='base', actor=o['actor'])
        zone = dict(id='start-1', location=loc, kind='inside', direction='east', ew=True)
        copy = dict(id='00000000-0000-4000-8000-000000000001', actor=fence['actor'] + '_copy1',
                    components=[fence['component']], location=loc, rotation=[0, 0, 0], **{'from': target(fence)})
        doc = dict(self.base, added=[copy], overrides=[dict(target=target(frame), deleted=True)], landingZones=[zone])
        self.stand.projects.store.save(self.id, doc, self.base['revision'])
        with self.stand.serving():
            code, answer, _ = sf.run_main('compile', 'yard', '--workspace', self.ws.root)
        warnings = {f['code'] for f in answer['findings'] if f['level'] == 'warning'}
        self.assertTrue({'landing-zone', 'flags-walking-risk'} <= warnings, answer['findings'])
        self.assertEqual(code, 0, answer['findings'])

    def test_compile_keeps_the_evac_frame_out_of_the_story_removal(self):
        path = game_scene_path(self.ws)
        scene = map_runs.read_json(path)
        level = 'URB_PoliceStation_CNH'
        frame = dict(role='frame', path=sf.P+'XComLevelActor_105', tag='None', actorClass='XComLevelActor',
                     location=[0, 3000, 0], rotation=[0, 0, 0], savesRotation=True)
        start = dict(frame, role='soldier1', path=sf.P+'XComSpawnPoint_1', tag='deleteme', actorClass='XComSpawnPoint')
        landing = dict(prefab='PrefabInstance_0', group='deleteme', actors=[frame, start])
        donor = dict(stream=level, landings=[dict(actors=[dict(frame, path=sf.P+'XComLevelActor_5')])],
                     missionObjects=[dict(actor=sf.P+'XComLevelActor_5', kind='landing', location=frame['location'])])
        scene.update(lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[], landings=[landing],
                     missions=[dict(type='Special', label='Story', group='story', streams=[])],
                     donors=dict(CaptureAndHold=donor))
        map_runs.write_json(path, scene)
        zone = dict(id='start-1', location=[0, 3200, 40], direction='east', mission=[level], lwr=False)
        doc = dict(self.base, landingZones=[zone], missions=[dict(record=0), dict(kind='CaptureAndHold')])
        doc.pop('cleared', None)
        self.stand.projects.store.save(self.id, doc, self.base['revision'])
        before = self.project_bytes()
        with self.stand.serving():
            code, answer, _ = sf.run_main('compile', 'yard', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        report = map_runs.read_json(self.folder.run().path('compile-report.json'))
        note, = [n for n in report['notes'] if n['code'] == 'mission-donor-landing']
        self.assertEqual((note['actors'], note['tags']), (1, ['deleteme_MapWorkshopLanding']))
        self.assertEqual(self.project_bytes(), before)

    def test_compile_checks_the_saved_hold_against_a_decoration_and_a_real_floor(self):
        path = game_scene_path(self.ws)
        scene = map_runs.read_json(path)
        x, y, z = [sf.ORIGIN[i] + [432, 432, 128][i] for i in range(3)]
        donor = sf.placed('StaticMeshActor_601', '601', 'StaticMeshActor', [x, y, z-128],
                          layer='base', sourcePackage=sf.MAP, pieceFlags=dict(collides=False, roles=dict(floor='off')))
        scene['objects'].append(donor)
        scene['meshes']['601'] = dict(name='Plants.Meshes.Bush', bounds=[0, 0, -18, 40, 40, 18, 60])
        level = sf.MAP + '_CNH'
        area = dict(actor=sf.P+'Hold_0', actorClass='XComCapturePointVolume', kind='capturePoint', role='volume',
                    location=[x, y, z], rotation=[0, 0, 0], group='capture:Hold_0', referencedBy=[],
                    box=dict(min=[x-48, y-48, z-128], max=[x+48, y+48, z]))
        mission = dict(type='CaptureAndHold', label='Data recovery', group='exalt', display='', streams=[level])
        map_runs.write_json(path, dict(scene, lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[],
                                       tactical=dict(floorTiles=[]), missions=[mission],
                                       streams={level: dict(kind='mission', objects=[], lights=[], missionObjects=[area])}))
        box = [x-48, y-48, z, x+48, y+48, z+128]
        edit = dict(target=dict(package=level, level='stream', actor=area['actor']), box=box)
        bush = dict(id='00000000-0000-4000-8000-000000000001', actor=donor['actor']+'_copy1', components=[donor['component']],
                    location=[x, y, z], rotation=[0, 0, 0], **{'from': dict(package=sf.MAP, level='base', actor=donor['actor'])})
        plate = dict(id='00000000-0000-4000-8000-000000000002', actor=sf.P+'Cover_copy2',
                     template=dict(kind='cover', version=1), cover=dict(type='floor', size=[96, 96]),
                     location=[x-48, y-48, z], rotation=[0, 0, 0])
        for added, warns in (([bush], True), ([bush, plate], False)):
            doc = dict(self.base, overrides=[edit], added=added, missions=[dict(record=0)])
            doc.pop('cleared', None)
            store = self.stand.projects.store
            store.save(self.id, doc, store.load(self.id)['revision'])
            with self.stand.serving():
                code, info, _ = sf.run_main('features', 'yard', 'exalt', '--workspace', self.ws.root)
                self.assertEqual(code, 0, info)
                self.assertEqual(info['data']['exalt'][level]['parts'][0]['edit']['box'], box)
                code, answer, _ = sf.run_main('compile', 'yard', '--workspace', self.ws.root)
            self.assertEqual(code, 0, answer)
            self.assertEqual('mission-capture' in [i['code'] for i in answer['findings']], warns, answer)
            self.assertEqual(answer['data']['counts']['flags']['requested'], 0)

    def test_compile_report_names_only_the_copy_outside_the_hut(self):
        path = game_scene_path(self.ws)
        scene = map_runs.read_json(path)
        for index, b in enumerate(scene['buildings']):
            b['id'] = str(index)
        donor = scene['objects'][1]
        donor.update(layer='base', sourcePackage=sf.MAP, floors=[dict(building='0', floor=0, cutdownFloor=0)])
        map_runs.write_json(path, dict(scene, lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[]))
        copies = [dict(id='00000000-0000-4000-8000-%012d' % i, actor=donor['actor'] + '_copy%d' % i,
                       components=[donor['component']], location=[300, y, -32], rotation=[0, 0, 0],
                       **{'from': dict(package=sf.MAP, level='base', actor=donor['actor'])})
                  for i, y in enumerate([3200, 3600], 1)]
        hut = dict(id='hut', name='Hut', kind='building', floors=[dict(boxes=[[200, 3100, -32, 600, 3300, 160]])])
        self.stand.projects.store.save(self.id, dict(self.base, added=copies, buildings=[hut]), self.base['revision'])
        with self.stand.serving():
            code, answer, _ = sf.run_main('compile', 'yard', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        report = map_runs.read_json(self.folder.run(answer['run']).path('compile-report.json'))
        self.assertEqual(report['counts']['added'], 2)
        note, = [n for n in report['notes'] if n['code'] == 'building-floor']
        self.assertIn('copy2', note['message'])

    def test_compile_keeps_its_report_and_an_error_fails_it(self):
        calls = []
        report = dict(errors=[dict(code='missing-piece', message='a piece has no source', entity='Crate_copy3')],
                      warnings=[dict(code='tight', message='a gap of 40 units', target='Crate_copy4')],
                      leftOut=[dict(code='no-family', message='a ladder', entity='Ladder_copy1')],
                      notes=[dict(code='n'), dict(code='n')], counts=dict(added=5, moved=0, deleted=2))

        def compiled(spec):
            def compile_project(doc, scene, enable=(), library=None, foreign=(), assets=None):
                calls.append((doc, scene, library))
                self.assertIsNone(assets)          # (a project that places no model captures no asset)
                return spec, json.loads(json.dumps(report))
            return compile_project
        with mock.patch.object(compiler, 'compile_project', compiled(None)), self.stand.serving():
            code, answer, _ = sf.run_main('compile', 'yard', '--workspace', self.ws.root)
        self.assertEqual((code, answer['status']), (1, FAILED))
        self.assertEqual(sorted((f['level'], f['code']) for f in answer['findings']),
                         [('error', 'missing-piece'), ('warning', 'no-family'), ('warning', 'tight')])
        self.assertIn('Not compiled', answer['summary'])
        doc, scene, library = calls[0]
        self.assertEqual((doc, scene['name']), (json.loads(self.project_bytes()), sf.MAP))
        self.assertIsInstance(library, compiler.Library)
        run = self.folder.run(answer['run'])
        self.assertEqual({k: v for k, v in run.record['compile'].items() if k != 'at'},
                         dict(report='compile-report.json', errors=1, warnings=1, compiled=False))
        self.assertEqual(map_runs.read_json(run.path('compile-report.json'))['export'], str(game_scene_path(self.ws)))
        report['errors'] = []
        with mock.patch.object(compiler, 'compile_project', compiled({})), self.stand.serving():
            code, answer, _ = sf.run_main('compile', 'yard', '--workspace', self.ws.root)
        self.assertEqual(code, 0)
        self.assertEqual(answer['summary'], 'Compiled: 5 added, 0 moved, 2 deleted; 2 note(s).')
        # the base's own records the project moves are counted too (a pod moved in place is no piece moved)
        report['counts'].update(spawns=dict(moved=10, valued=0, added=0, deleted=3), effects=dict(moved=1, deleted=0),
                                lights=dict(deleted=0, added=2, changed=0, area=0))
        with mock.patch.object(compiler, 'compile_project', compiled({})), self.stand.serving():
            code, answer, _ = sf.run_main('compile', 'yard', '--workspace', self.ws.root)
        self.assertEqual(answer['summary'], 'Compiled: 5 added, 0 moved, 2 deleted; the base\'s spawn points: 10 moved, 3 deleted; '
                                            'effects: 1 moved; lights: 2 added; 2 note(s).')
        self.assertEqual(answer['next'], 'mapmaker build yard --quick')
        self.assertEqual(answer['run'], run.name)          # the same saved file: the same run
        # the runs command lists what each run did: the save's run, and the build attempt made from it
        self.quick([dict(state='built')])
        built = self.build()
        code, answer, _ = sf.run_main('runs', 'yard', '--workspace', self.ws.root)
        self.assertEqual(code, 0)
        keys = ('run', 'kind', 'revision', 'compile', 'build', 'state', 'attempt', 'input', 'current', 'checks')
        self.assertEqual([{k: r[k] for k in keys} for r in answer['data']['runs']],
                         [dict(run=built.run, kind='attempt', revision=1, compile=0, build='quick', state='built', attempt='att-1',
                               input=run.name, current=True, checks={}),
                          dict(run=run.name, kind='save', revision=1, compile=0, build=None, state=None, attempt=None, input=None,
                               current=True, checks={})])
        self.assertEqual(answer['data']['newest'], dict(quick=built.run))
        self.assertIn('compiled, 0 error(s)', answer['summary'])
        self.assertIn('Newest quick build: %s, built, current; unchecked.' % built.run, answer['summary'])
        self.assertIn('Newest baked build: none.', answer['summary'])


def game_scene_path(ws):
    import game_scene
    return game_scene.scene_of(ws, map_runs.read_json(map_runs.MapFolder(ws, 'yard').base_file)).path


if __name__ == '__main__':
    unittest.main()
