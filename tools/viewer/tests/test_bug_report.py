"""Save a bug report (bug_report.py): the parts the window offers, the zip with the user's words, the logs, the setup,
the project and its build, no folder of this computer in any file of it, kept under its size by cutting the logs and
leaving out the largest build files, and shown only where the reports go."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bug_report  # noqa: E402
from bug_report import BugReports, tail_to_fit  # noqa: E402
from editor_log import Log  # noqa: E402
from projects import ProjectError  # noqa: E402

ID = '0f8b1234-1d2a-4b6c-8e9f-123456789abc'


class Projects:
    def __init__(self, root):
        self.root = root
        self.file = root / 'Bar remix.json'
        self.file.write_text(json.dumps(dict(id=ID, name='Bar remix', note=str(root / 'x'))), encoding='utf-8')

    def load(self, project_id):
        if project_id != ID: raise ProjectError(404, 'No such project.')
        return json.loads(self.file.read_text(encoding='utf-8'))

    def path(self, project_id):
        self.load(project_id)
        return self.file

    def recovery(self, project_id):
        return dict(baseRevision=1, document=dict(id=ID, name='Bar remix, changed'))


class Builds:
    def __init__(self, root):
        self.work = root / 'builds' / '.work' / 'URB_Bar_Remix-20261129-120000'
        (self.work / 'logs').mkdir(parents=True)
        (self.work / 'logs' / 'native-copy.log').write_text(f'read {root}\\game\\URB_Bar.upk\n', encoding='utf-8')
        (self.work / 'logs' / 'relight.log').write_text('relit 3 components\n', encoding='utf-8')
        self.built = True

    def report_files(self, project_id):
        if not self.built or project_id != ID: raise ProjectError(409, 'The project has not been built yet.')
        return dict(files=[(p, f'work/{self.work.name}/logs/{p.name}') for p in sorted((self.work / 'logs').iterdir())],
                    build=dict(state='built'), lines=['stage: light'], variant='URB_Bar_Remix')


class Reports(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        logs = self.root / 'logs'
        logs.mkdir()
        (logs / 'editor-20261128-090000.jsonl').write_text('{"kind": "session"}\n{"kind": "edit"}\n', encoding='utf-8')
        self.log = Log(logs, dict(projects=self.root))
        self.addCleanup(self.log.close)
        self.log.write('session', version='0.8.2')
        self.log.write('edit', 'page', step='Delete 3 pieces')
        self.projects, self.builds = Projects(self.root), Builds(self.root)
        self.reports = BugReports(self.root / 'bug reports', log=self.log, projects=self.projects, builds=self.builds,
                                  settings=lambda: dict(projects=self.root, game=self.root / 'game'),
                                  roots=lambda: dict(projects=self.root),
                                  doctor=lambda settings: [dict(name='game', status='ok', detail=str(settings['game']))],
                                  reveal_with=None)

    def test_the_parts_offered_say_what_can_be_had_and_how_large(self):
        parts = {p['key']: p for p in self.reports.parts(ID)['parts']}
        self.assertTrue(all(parts[k]['available'] for k in bug_report.PARTS))
        self.assertEqual((parts['project']['name'], parts['build']['name']), ('Bar remix', 'URB_Bar_Remix'))
        self.assertEqual(parts['previous']['name'], 'editor-20261128-090000.jsonl')
        self.assertGreater(parts['build']['bytes'], 0)
        parts = {p['key']: p for p in self.reports.parts(None)['parts']}
        self.assertFalse(parts['project']['available'] or parts['build']['available'])
        self.builds.built = False
        self.assertFalse({p['key']: p for p in self.reports.parts(ID)['parts']}['build']['available'])

    def test_the_zip_holds_the_words_logs_setup_project_and_build_with_no_folder_of_the_computer(self):
        answer = self.reports.make(dict(words='It froze when I pasted.', parts=list(bug_report.PARTS), project=ID))
        z = zipfile.ZipFile(answer['zip'])
        names = z.namelist()
        self.assertTrue(Path(answer['zip']).name.startswith('bug-report-'))
        self.assertEqual(Path(answer['zip']).parent, self.root / 'bug reports')
        for name in ('README.txt', 'what-happened.txt', 'setup.json', 'report.json', f'logs/{self.log.path.name}',
                     'logs/editor-20261128-090000.jsonl', 'project/Bar remix.json', 'project/draft.json',
                     f'build/work/{self.builds.work.name}/logs/native-copy.log', 'build/build-output.txt'):
            self.assertIn(name, names)
        self.assertEqual(sorted(answer['files']), sorted(names))
        self.assertEqual(z.read('what-happened.txt').decode(), 'It froze when I pasted.')
        for name in names:
            text = z.read(name).decode('utf-8')
            self.assertNotIn(self.temp.name, text, name)
            self.assertNotIn(self.temp.name.replace('\\', '\\\\'), text, name)
        report = json.loads(z.read('report.json'))
        self.assertEqual((report['project']['name'], report['build']['state']), ('Bar remix', 'built'))
        self.assertIn('<projects>', z.read('setup.json').decode())
        # the log has the report's mark, written before it was read
        current = z.read(f'logs/{self.log.path.name}').decode()
        self.assertIn('"kind": "mark"', current)
        # only what was asked for
        answer = self.reports.make(dict(words='', parts=['setup'], project=ID))
        self.assertEqual(sorted(answer['files']), ['README.txt', 'report.json', 'setup.json'])

    def test_it_stays_under_its_size_by_cutting_the_logs_and_leaving_out_the_largest(self):
        import random
        rng = random.Random(1)
        noise = lambda n: ''.join(rng.choice('abcdefghijklmnopqrstuvwxyz0123456789') for _ in range(n))  # noqa: E731
        for k in range(3000): self.log.write('console', stream='out', words=noise(60))
        (self.builds.work / 'logs' / 'relight.log').write_text(noise(200000), encoding='utf-8')
        with mock.patch.object(bug_report, 'REPORT_MAX', 150000):
            answer = self.reports.make(dict(words='slow', parts=list(bug_report.PARTS), project=ID))
        self.assertLess(Path(answer['zip']).stat().st_size, 150000)
        relight = f'build/work/{self.builds.work.name}/logs/relight.log'
        self.assertIn(relight, answer['leftOut'])
        self.assertIn(f'logs/{self.log.path.name}', answer['trimmed'])
        z = zipfile.ZipFile(answer['zip'])
        current = z.read(f'logs/{self.log.path.name}').decode().splitlines()
        self.assertEqual(json.loads(current[0])['kind'], 'session')             # its first line kept
        self.assertEqual(json.loads(current[-1])['kind'], 'mark')               # and its newest
        self.assertEqual(json.loads(z.read('report.json'))['leftOut'], answer['leftOut'])

    def test_a_log_cut_to_fit_keeps_its_first_line_and_its_newest(self):
        data = b'{"kind": "session"}\n' + b''.join(b'{"n": %d, "x": "%s"}\n' % (k, b'%x' % (k * 7919) * 8) for k in range(20000))
        cut, trimmed = tail_to_fit(data, 20000)
        self.assertTrue(trimmed)
        self.assertLessEqual(bug_report.packed(cut), 20000)
        lines = cut.splitlines()
        self.assertEqual(lines[0], b'{"kind": "session"}')
        self.assertTrue(lines[-1].startswith(b'{"n": 19999'))
        self.assertEqual(tail_to_fit(b'small\n', 20000), (b'small\n', False))

    def test_a_request_out_of_shape_is_refused(self):
        for request in (None, dict(parts='all'), dict(parts=['everything']), dict(parts=[], words=3),
                        dict(parts=[], project=5)):
            with self.assertRaises(ProjectError) as caught: self.reports.make(request)
            self.assertEqual(caught.exception.status, 400)

    def test_only_a_bug_report_is_shown_in_explorer(self):
        shown = []
        self.reports.reveal_with = shown.append
        answer = self.reports.make(dict(words='', parts=['setup']))
        self.reports.reveal(answer['zip'])
        self.assertEqual(shown, [f'/select,"{Path(answer["zip"]).resolve()}"'])
        for path in (str(self.root / 'Bar remix.json'), str(self.log.path), str(self.root / 'bug reports')):
            with self.assertRaises(ProjectError) as caught: self.reports.reveal(path)
            self.assertEqual(caught.exception.status, 403)


if __name__ == '__main__':
    unittest.main()
