"""A bug report from a project that places the user's models (bug_report.py with asset_report.py; the asset library plan,
section 5's last item): project/assets.json summarises each model (ids, revisions, digests, sizes, triangles, slots,
collision mode) as the library holds it and as the last build took it, with no name of a file of the user's computer;
the build's manifest in it names its source files by their places; the models' original files are offered named with
their sizes and off unless ticked, each taken whole or left out and named (an oversized .glb left out, never cut), the
zip kept under REPORT_MAX."""
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import zipfile

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import shared_fixtures as sf  # noqa: E402
import bug_report  # noqa: E402
from bug_report import BugReports  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from editor_log import Log  # noqa: E402
from projects import ProjectError  # noqa: E402

ID = '0f8b1234-1d2a-4b6c-8e9f-123456789abc'
PL = 'TheWorld.PersistentLevel.'


def noise_glb(side=2048):
    """A .glb whose one picture is noise (it packs as it is: about 12 MB, more than a report may hold)."""
    from PIL import Image
    out = io.BytesIO()
    Image.fromarray(np.random.default_rng(7).integers(0, 255, (side, side, 3), dtype=np.uint8), 'RGB').save(out, 'PNG', compress_level=1)
    g = sf.Glb()
    pos, nrm, uv, idx = sf.box_arrays((1.0, 1.0, 1.0))
    g.scene([g.node(g.mesh(pos, idx, nrm, uv, g.material('Noise', base=g.picture(out.getvalue(), 'noise'))), name='Box')])
    return g.data()


class Projects:
    def __init__(self, root, models):
        self.file = root / 'Bar remix.json'
        added = [dict(actor=PL + f'M_{k}', generated=dict(kind='model', version=1, model=dict(asset=a, revision=r)))
                 for k, (a, r) in enumerate(models)]
        self.file.write_text(json.dumps(dict(id=ID, name='Bar remix', added=added)), encoding='utf-8')

    def load(self, project_id):
        if project_id != ID: raise ProjectError(404, 'No such project.')
        return json.loads(self.file.read_text(encoding='utf-8'))

    def path(self, project_id):
        self.load(project_id)
        return self.file

    def recovery(self, project_id):
        return None


class Builds:
    def __init__(self, root, table):
        self.package = root / 'builds' / 'URB_Bar_Remix'
        self.package.mkdir(parents=True)
        (self.package / 'manifest.json').write_text(json.dumps(dict(variant='URB_Bar_Remix', assets=table)), encoding='utf-8')
        self.cache = root / 'cache'

    def report_files(self, project_id):
        return dict(files=[(self.package / 'manifest.json', 'package/manifest.json')], build=dict(state='built'), lines=[],
                    variant='URB_Bar_Remix')


class AssetReports(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='bug-report-assets-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.store = AssetStore(self.root / 'assets')
        # (the crate imported from a file of the user's own name; its last build's table names a source file so too)
        self.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='my crate (final).glb')
        self.store.import_model(sf.parts_model([('A', (1, 1, 1), (0.5, 0.5, 0.5))]), name='Post', asset_id='post', file_name='post.glb')
        record = self.store.load('model', 'crate')
        files = {n: e['sha256'] for n, e in record['files'].items()}
        table = [dict(kind='model', id='crate', state='ok', named=[1], revision=1, digest='0' * 64,
                      files=dict(files, **{'source/Secret Crate.bin': 'a' * 64}))]
        logs = self.root / 'logs'
        logs.mkdir()
        self.log = Log(logs, dict(projects=self.root))
        self.addCleanup(self.log.close)
        self.log.write('session', version='0.12.0')
        self.projects, self.builds = Projects(self.root, [('crate', 1), ('crate', 1), ('post', 1)]), Builds(self.root, table)
        self.reports = BugReports(self.root / 'bug reports', log=self.log, projects=self.projects, builds=self.builds,
                                  settings=lambda: {}, roots=lambda: dict(projects=self.root), doctor=lambda s: [],
                                  reveal_with=None, assets=lambda: self.store.root)

    def test_the_summary_says_each_model_and_its_build_with_no_file_name(self):
        answer = self.reports.make(dict(words='', parts=['project', 'build'], project=ID))
        z = zipfile.ZipFile(answer['zip'])
        summary = json.loads(z.read('project/assets.json'))
        crate = next(m for m in summary['models'] if m['id'] == 'crate')
        self.assertEqual((crate['placements'], crate['named']), (2, [1]))
        lib = crate['library']
        self.assertEqual((lib['state'], lib['revision'], lib['files'], lib['triangles'], lib['slots'], lib['collision']),
                         ('ok', 1, 1, 12, dict(count=1, names=['Baked']), {'mode': 'boxes', 'cell': 24}))
        self.assertEqual(lib['digest'], self.store.capture('model', 'crate')[2])
        self.assertEqual(summary['build'], [dict(id='crate', state='ok', revision=1, digest='0' * 64, files=2, sameAsLibrary=False)])
        for name in z.namelist():
            text = z.read(name).decode('utf-8', 'replace')
            self.assertNotIn('my crate (final)', text, name)
            self.assertNotIn('Secret Crate', text, name)
        manifest = json.loads(z.read('build/package/manifest.json'))
        self.assertEqual(sorted(manifest['assets'][0]['files']), ['model.glb', 'source/1'])
        self.assertNotIn('originals', answer.get('files', []))

    def test_readme_describes_redacted_diagnostics_and_unchanged_attachments(self):
        self.reports.settings = lambda: dict(projects=self.root)
        words = f'I opened a project in {self.root}.'
        answer = self.reports.make(dict(words=words, parts=['setup', 'originals'], project=ID))
        with zipfile.ZipFile(answer['zip']) as z:
            readme = ' '.join(z.read('README.txt').decode('utf-8').split())
            self.assertIn('replaces local folder paths in its diagnostics', readme)
            self.assertIn('Paths in the text you enter are kept.', readme)
            self.assertIn('copies those files unchanged, including any embedded metadata', readme)
            self.assertEqual(json.loads(z.read('setup.json'))['settings']['projects'], '<projects>')
            self.assertEqual(z.read('what-happened.txt').decode('utf-8'), words)
            self.assertEqual(z.read('assets/post/model.glb'), self.store.read_file('model', 'post', 'model.glb'))

    def test_the_original_files_are_offered_off_and_an_oversized_one_is_left_out_whole(self):
        parts = {p['key']: p for p in self.reports.parts(ID)['parts']}
        offered = parts['originals']
        self.assertEqual((offered['available'], offered['checked']), (True, False))
        self.assertEqual(sorted(f['name'] for f in offered['files']), ['crate: model.glb', 'post: model.glb'])
        self.assertEqual(offered['bytes'], sum(f['bytes'] for f in offered['files']))
        # (the crate's file is now a .glb of noise past the report's size)
        record = self.store.load('model', 'crate')
        big = noise_glb()
        self.assertGreater(len(big), bug_report.REPORT_MAX)
        self.store.reimport('crate', big, record['revision'])
        answer = self.reports.make(dict(words='', parts=['project', 'originals'], project=ID))
        self.assertLess(Path(answer['zip']).stat().st_size, bug_report.REPORT_MAX)
        z = zipfile.ZipFile(answer['zip'])
        self.assertIn('assets/post/model.glb', z.namelist())
        self.assertEqual(z.read('assets/post/model.glb'), self.store.read_file('model', 'post', 'model.glb'))
        self.assertNotIn('assets/crate/model.glb', z.namelist())
        self.assertIn('assets/crate/model.glb', answer['leftOut'])
        self.assertEqual(json.loads(z.read('report.json'))['leftOut'], answer['leftOut'])
        # not asked: none of them
        answer = self.reports.make(dict(words='', parts=['project'], project=ID))
        self.assertFalse(any(n.startswith('assets/') for n in zipfile.ZipFile(answer['zip']).namelist()))

    def test_a_project_that_places_no_model_and_built_none_has_neither(self):
        self.projects = Projects(self.root, [])
        self.reports.projects, self.reports.builds = self.projects, None
        self.assertNotIn('originals', {p['key'] for p in self.reports.parts(ID)['parts']})
        answer = self.reports.make(dict(words='', parts=['project'], project=ID))
        self.assertNotIn('project/assets.json', answer['files'])


if __name__ == '__main__':
    unittest.main()
