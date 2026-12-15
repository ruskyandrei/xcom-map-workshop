"""Check the smoke schedule without a cache, server or browser."""
import unittest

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
