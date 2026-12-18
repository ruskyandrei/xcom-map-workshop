"""The `assets` setting (the asset library plan, 4.2 and 22.1): the folder of the user's own models, materials and saved
looks, Documents\\XCOM Map Workshop\\assets unless the settings name one, for every copy of the editor wherever its
projects are (a release whose own folder can be written or not, the repository), a library beside the projects that
an earlier build of the asset library left taken while Documents holds none, checked by the doctor, listed by
`viewer.py settings`, and kept out of the logs' folders by its placeholder. Documents is a scratch folder throughout."""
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


def files_of(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(Path(root).rglob('*')) if p.is_file()}


class AssetsSetting(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / 'settings.json'
        self.docs = self.root / 'Documents'
        self.library = self.docs / settings_module.APP / 'assets'
        self.kit = self.root / 'portable'
        self.kit.mkdir()
        for name, value in (('documents', self.docs), ('editor_folder', None)):
            started = patch.object(settings_module, name, return_value=value)
            started.start()
            self.addCleanup(started.stop)

    def release(self, writable=True):
        """The settings read by a release in self.kit, whose folder can be written or not (installed for all users)."""
        with patch.object(settings_module, 'editor_folder', return_value=self.kit), \
                patch.object(settings_module, '_writable', return_value=writable):
            return settings_module.load_settings(self.path)

    def test_it_is_a_setting_in_documents_unless_set(self):
        self.assertIn('assets', settings_module.KEYS)
        loaded = settings_module.load_settings(self.path)
        self.assertEqual(loaded['assets'], self.library)
        # projects named elsewhere take their prefabs beside them, never the assets
        moved = settings_module.save_settings({'projects': self.root / 'mine' / 'projects'}, self.path)
        self.assertEqual(moved['prefabs'], (self.root / 'mine' / 'prefabs').resolve())
        self.assertEqual(moved['assets'], self.library)
        # a folder the settings name wins, and clearing it takes Documents again
        chosen = settings_module.save_settings({'assets': self.root / 'shared assets'}, self.path)
        self.assertEqual(chosen['assets'], (self.root / 'shared assets').resolve())
        cleared = settings_module.save_settings({'assets': None}, self.path)
        self.assertEqual(cleared['assets'], self.library)
        self.assertNotIn('assets', json.loads(self.path.read_text(encoding='utf-8')))
        self.assertFalse(self.library.exists())         # (found, not made: the store makes it on its first write)

    def test_a_release_keeps_it_in_documents_whether_or_not_its_folder_can_be_written(self):
        mine = self.release(writable=True)
        self.assertEqual((mine['projects'], mine['prefabs'], mine['assets']),
                         (self.kit / 'projects', self.kit / 'prefabs', self.library))
        everyones = self.release(writable=False)
        self.assertEqual((everyones['projects'], everyones['assets']),
                         (self.docs / settings_module.APP / 'projects', self.library))
        # the folder the settings name wins in a release too
        settings_module.save_settings({'assets': self.root / 'shared assets'}, self.path)
        self.assertEqual(self.release()['assets'], (self.root / 'shared assets').resolve())

    def test_a_library_beside_the_projects_from_an_earlier_build_stays_in_use(self):
        """(an earlier build of the asset library kept it beside the projects) Taken while Documents holds no assets,
        never moved or copied; once Documents holds some, or the settings name a folder, that one is taken."""
        earlier = self.kit / 'assets'
        (earlier / 'looks').mkdir(parents=True)
        (earlier / 'looks' / 'mine.json').write_text('{}', encoding='utf-8', newline='\n')
        before = files_of(earlier)
        self.assertEqual(self.release()['assets'], earlier)
        self.assertEqual(self.release(writable=False)['assets'], self.library)      # (its projects are in Documents)
        self.assertEqual(files_of(earlier), before)
        self.assertFalse(self.library.exists())
        # the same beside projects the settings name
        named = self.root / 'set' / 'projects'
        (named.parent / 'assets' / 'models').mkdir(parents=True)
        (named.parent / 'assets' / 'models' / 'asset.json').write_text('{}', encoding='utf-8', newline='\n')
        settings_module.save_settings({'projects': named}, self.path)
        self.assertEqual(self.release()['assets'], (self.root / 'set' / 'assets').resolve())
        # an empty folder beside the projects is no library
        (named.parent / 'assets' / 'models' / 'asset.json').unlink()
        (named.parent / 'assets' / 'models').rmdir()
        self.assertEqual(self.release()['assets'], self.library)
        settings_module.save_settings({'projects': None}, self.path)
        # Documents holding the user's assets is the library from then on
        (self.library / 'looks').mkdir(parents=True)
        (self.library / 'looks' / 'brick.json').write_text('{}', encoding='utf-8', newline='\n')
        self.assertEqual(self.release()['assets'], self.library)
        self.assertEqual(files_of(earlier), before)
        settings_module.save_settings({'assets': earlier}, self.path)
        self.assertEqual(self.release()['assets'], earlier.resolve())

    def test_the_doctor_checks_it_and_the_settings_command_lists_it(self):
        import viewer

        def listed():
            out = io.StringIO()
            with patch.dict('os.environ', {'XCOM_MAP_WORKSHOP_SETTINGS': str(self.path)}), redirect_stdout(out), \
                    patch.object(sys, 'argv', ['viewer.py', 'settings']):
                viewer.main()
            return next(line.split(None, 1)[1] for line in out.getvalue().splitlines() if line.split()[:1] == ['assets'])
        self.assertEqual(listed(), str(self.library))
        settings_module.save_settings({'assets': self.root / 'assets'}, self.path)
        loaded = settings_module.load_settings(self.path)
        with patch.object(settings_module, 'settings_path', return_value=self.path):
            checks = {c['name']: c for c in settings_module.doctor(loaded)}
        self.assertEqual(checks['assets']['status'], 'ok')
        blocked = self.root / 'a file'
        blocked.write_text('not a folder', encoding='utf-8')
        self.assertEqual(settings_module._writable_folder('assets', blocked / 'assets')['status'], 'wrong')
        self.assertEqual(listed(), str((self.root / 'assets').resolve()))

    def test_the_logs_write_it_as_a_placeholder(self):
        roots = editor_log.roots(dict(assets=self.root / 'assets'))
        self.assertEqual(roots['assets'], self.root / 'assets')


if __name__ == '__main__':
    unittest.main()
