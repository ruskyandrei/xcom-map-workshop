"""The `assets` setting (the asset library plan, 4.2 and 22.1): the folder of the user's own models, materials and saved
looks, beside the projects unless set, found again under Documents by a portable copy unpacked somewhere new, checked
by the doctor, listed by `viewer.py settings`, and kept out of the logs' folders by its placeholder."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import editor_log  # noqa: E402
import settings as settings_module  # noqa: E402


class AssetsSetting(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / 'settings.json'

    def test_it_is_a_setting_beside_the_projects_unless_set(self):
        self.assertIn('assets', settings_module.KEYS)
        loaded = settings_module.load_settings(self.path)
        self.assertEqual(loaded['assets'], loaded['projects'].parent / 'assets')
        moved = settings_module.save_settings({'projects': self.root / 'mine' / 'projects'}, self.path)
        self.assertEqual(moved['assets'], (self.root / 'mine' / 'assets').resolve())
        chosen = settings_module.save_settings({'assets': self.root / 'shared assets'}, self.path)
        self.assertEqual(chosen['assets'], (self.root / 'shared assets').resolve())
        cleared = settings_module.save_settings({'assets': None}, self.path)
        self.assertEqual(cleared['assets'], (self.root / 'mine' / 'assets').resolve())
        self.assertNotIn('assets', json.loads(self.path.read_text(encoding='utf-8')))

    def test_a_portable_copy_unpacked_somewhere_new_finds_the_library_in_documents(self):
        docs, kit = self.root / 'Documents', self.root / 'portable'
        old = docs / settings_module.APP / 'assets'
        (old / 'models' / 'crate').mkdir(parents=True)
        (old / 'models' / 'crate' / 'asset.json').write_text('{}', encoding='utf-8')
        kit.mkdir()
        with patch.object(settings_module, 'documents', return_value=docs), \
                patch.object(settings_module, 'editor_folder', return_value=kit):
            loaded = settings_module.load_settings(self.path)
            self.assertEqual(loaded['projects'], kit / 'projects')
            self.assertEqual(loaded['assets'], old)
            # one of its own beside its projects, holding something, is the one it takes from then on
            (kit / 'assets' / 'looks').mkdir(parents=True)
            (kit / 'assets' / 'looks' / 'mine.json').write_text('{}', encoding='utf-8')
            self.assertEqual(settings_module.load_settings(self.path)['assets'], kit / 'assets')
            # settings that name their projects take the assets beside them
            (kit / 'assets' / 'looks' / 'mine.json').unlink()
            settings_module.save_settings({'projects': self.root / 'set' / 'projects'}, self.path)
            self.assertEqual(settings_module.load_settings(self.path)['assets'], (self.root / 'set' / 'assets').resolve())

    def test_the_doctor_checks_it_and_the_settings_command_lists_it(self):
        settings_module.save_settings({'assets': self.root / 'assets'}, self.path)
        loaded = settings_module.load_settings(self.path)
        with patch.object(settings_module, 'settings_path', return_value=self.path):
            checks = {c['name']: c for c in settings_module.doctor(loaded)}
        self.assertEqual(checks['assets']['status'], 'ok')
        blocked = self.root / 'a file'
        blocked.write_text('not a folder', encoding='utf-8')
        self.assertEqual(settings_module._writable_folder('assets', blocked / 'assets')['status'], 'wrong')
        import viewer
        out = io.StringIO()
        with patch.dict('os.environ', {'XCOM_MAP_WORKSHOP_SETTINGS': str(self.path)}), redirect_stdout(out), \
                patch.object(sys, 'argv', ['viewer.py', 'settings']):
            viewer.main()
        self.assertIn('assets', out.getvalue())
        self.assertIn(str((self.root / 'assets').resolve()), out.getvalue())

    def test_the_logs_write_it_as_a_placeholder(self):
        roots = editor_log.roots(dict(assets=self.root / 'assets'))
        self.assertEqual(roots['assets'], self.root / 'assets')


if __name__ == '__main__':
    unittest.main()
