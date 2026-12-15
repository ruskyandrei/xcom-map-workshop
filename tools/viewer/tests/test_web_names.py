"""Exercise the manual page check when its pinned tools are present. Never run npm install here."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import web_names as names


class PageNames(unittest.TestCase):
    def test_rules(self):
        folder = names.REPO / '.scratch' / 'eslint'
        if not (all(shutil.which(tool) for tool in ('node', 'npm', 'npx'))
                and names.installed(folder, 'eslint') == names.ESLINT and names.installed(folder, 'globals') == names.GLOBALS):
            self.skipTest('run web_names.py once to prepare the pinned tools')
        with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
            source = Path(tmp) / 'sample.js'
            source.write_text('''import './effects.js';
import { live, unused } from './state.js';
import { other } from './state.js';
export function use(parameter) {
  const local = missing + screen.width;
  const { omit, ...rest } = other;
  try { live = rest; return live; } catch (error) {}
}
''', encoding='utf-8', newline='\n')
            run = subprocess.run([sys.executable, '-B', names.__file__, source], capture_output=True, text=True)
        self.assertEqual(run.returncode, 1, run.stderr)
        for word in ('missing (no-undef', 'screen (no-undef', 'unused (no-unused-vars', 'local (no-unused-vars',
                     'no-duplicate-imports', 'no-import-assign'):
            self.assertIn(word, run.stdout)
        self.assertIn('1 files, 6 findings', run.stdout)
