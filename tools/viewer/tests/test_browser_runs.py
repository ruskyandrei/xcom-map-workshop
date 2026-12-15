"""Check the smoke schedule without a cache, server or browser."""
from contextlib import nullcontext, redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import browser_smoke as smoke


class BrowserRuns(unittest.TestCase):
    def test_registration(self):
        self.assertEqual(len(smoke.CHECKS), len(smoke.CHECK), 'duplicate check name')
        self.assertEqual(len(smoke.ALL_RUNS), len({r['name'] for r in smoke.ALL_RUNS}))
        self.assertEqual(smoke.all_covered(), [])

    def test_selectors_and_server_flags(self):
        for run in smoke.ALL_RUNS:
            if 'script' in run:
                continue
            with self.subTest(run=run['name']):
                args = run['smoke']
                # The default run skips Play. Only its dedicated run has a disposable install.
                names = (args[args.index('--only') + 1].split(',') if '--only' in args
                         else [c.name for c in smoke.CHECKS if c.full and 'play' not in c.needs])
                self.assertTrue(names)
                self.assertEqual(len(names), len(set(names)))
                for name in names:
                    self.assertIn(name, smoke.CHECK)
                    for need in smoke.CHECK[name].needs:
                        flag = smoke.NEEDS[need][0]
                        if flag:
                            self.assertIn('--' + flag, args, name)
                self.assertEqual('--play' in args, bool(run.get('play')))


class Reports(unittest.TestCase):
    def run_cases(self, only, error=None):
        # A new browser process normally owns these collections for one run.
        self.addCleanup(smoke.SKIPPED.clear)
        self.addCleanup(smoke.SERVER_ERRORS.clear)
        self.addCleanup(smoke.CURRENT.update, check=None)
        browser = mock.Mock()
        page = browser.new_page.return_value
        page.locator.return_value.is_visible.return_value = False
        page.evaluate.side_effect = ['Bar', 'urb_bar.upk', 59, 'map', True, 'full', True, dict(objects=1)]
        responses = []
        page.on.side_effect = lambda event, fn: responses.append(fn) if event == 'response' else None

        def broken(ctx):
            for send in responses:
                send(SimpleNamespace(status=503, request=SimpleNamespace(method='GET'), url='/sample'))
            raise AssertionError('deliberate failure')

        cases = (smoke.Check('pass', lambda ctx: 12, 'works'),
                 smoke.Check('omit', lambda ctx: smoke.skip('omit', 'no sample', whole=True), 'skip'),
                 smoke.Check('broken', broken, 'error', full=False))
        driver = SimpleNamespace(sync_playwright=nullcontext)
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(sys.modules, {'playwright.sync_api': driver}), \
                mock.patch.object(smoke.browser_choice, 'launch', return_value=browser), \
                mock.patch.object(smoke, 'CHECKS', cases), redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            shot = Path(folder) / 'check.png'
            with self.assertRaisesRegex(*error) if error else nullcontext():
                smoke.smoke(SimpleNamespace(url='about:blank', screenshot=shot, only=only))
            self.assertEqual(page.screenshot.called, only != 'broken')
            return json.loads(shot.with_suffix('.json').read_text(encoding='utf-8'))

    def test_default_report_distinguishes_a_whole_skip(self):
        report = self.run_cases(None)
        self.assertEqual(report['ran'], ['pass'])
        self.assertEqual(report['results'], {'pass': 12})
        self.assertEqual(report['skipped'], [dict(check='omit', reason='no sample')])
        self.assertNotIn('failed', report)

    def test_requested_skip_fails_even_when_nothing_ran(self):
        report = self.run_cases('omit', (SystemExit, 'asked for and skipped: omit: no sample'))
        self.assertEqual(report['ran'], [])

    def test_failure_and_http_answer_are_attributed_to_the_case(self):
        report = self.run_cases('broken', (AssertionError, 'deliberate failure'))
        self.assertEqual(report['failed'], dict(check='broken', error='deliberate failure'))
        self.assertEqual(report['serverErrors'], [dict(check='broken', method='GET', status=503, url='/sample')])
