"""The game copies side by side and which one a lab tool works on (labpaths.py copy_kind, copies, lab_copy), on a
made-up Steam folder with four copies, the settings pointed at it: a tool given no copy takes the folder Steam runs only
while that is a lab copy, and never the user's own copy by itself."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import labpaths  # noqa: E402
import settings  # noqa: E402

LAB_TEXT = 'This folder is the XCOM lab copy.\r\nIts presence tells the lab tools.\r\n'


def make_copy(common, name, marker):
    """A made-up game folder (its EW CookedPCConsole) with XComLab-copy.txt holding `marker` (None: no marker)."""
    folder = Path(common) / name
    settings.game_cooked(folder).mkdir(parents=True)
    if marker is not None:
        (folder / settings.LAB_MARKER).write_text(marker, encoding='utf-8', newline='')
    return folder


class Copies(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.common = Path(self.tmp.name) / 'common'
        self.active = make_copy(self.common, 'XCom-Enemy-Unknown', 'The user\'s own LWR v3 copy.\r\ncopy=lwr3\r\n')
        self.lab = make_copy(self.common, 'XCom-Enemy-Unknown.Lab', LAB_TEXT)
        self.lab3 = make_copy(self.common, 'XCom-Enemy-Unknown.Lab3', 'The LWR v3 lab copy.\r\n  Copy = Lab3 \r\n')
        self.lwr = make_copy(self.common, 'XCom-Enemy-Unknown.LWR', None)
        (self.common / 'Other Game').mkdir()
        self.use(self.common)

    def use(self, common):
        """The settings file names `common` as the game folder setting (Steam's common folder)."""
        path = Path(self.tmp.name) / f'settings-{common.name}.json'
        path.write_text(json.dumps(dict(game=str(common))), encoding='utf-8', newline='\n')
        patcher = mock.patch.dict(os.environ, {'XCOM_MAP_WORKSHOP_SETTINGS': str(path)})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_each_copy_s_kind(self):
        self.assertEqual([labpaths.copy_kind(f) for f in (self.active, self.lab, self.lab3, self.lwr)], ['lwr3', 'lab', 'lab3', 'lwr'])
        self.assertEqual(labpaths.copies(), {self.active: 'lwr3', self.lab: 'lab', self.lab3: 'lab3', self.lwr: 'lwr'})

    def test_no_default_with_the_user_s_copy_active(self):
        with self.assertRaises(ValueError) as said:
            labpaths.lab_copy()
        words = str(said.exception)
        for part in ('Steam runs XCom-Enemy-Unknown, which is the copy lwr3, not a lab copy',
                     'lab (XCom-Enemy-Unknown.Lab)', 'lab3 (XCom-Enemy-Unknown.Lab3)', '--game lab or --game lab3'):
            self.assertIn(part, words)

    def test_by_name_active_or_parked(self):
        self.assertEqual(labpaths.lab_copy('lab3'), self.lab3)
        self.assertEqual(labpaths.lab_copy('LAB'), self.lab)
        with self.assertRaisesRegex(ValueError, r'lwr3 \(XCom-Enemy-Unknown\) is not a lab copy: a lab tool takes it only by its folder'):
            labpaths.lab_copy('lwr3')
        with self.assertRaisesRegex(ValueError, r'No copy named lab4 under .*: there are lwr3 \(XCom-Enemy-Unknown\), lab \('):
            labpaths.lab_copy('lab4')

    def test_by_folder(self):
        self.assertEqual(labpaths.lab_copy(str(self.lab)), self.lab)
        self.assertIsNone(labpaths.copy_note(self.lab))
        # the user's own copy only by its folder, with a note
        self.assertEqual(labpaths.lab_copy(str(self.active)), self.active)
        self.assertEqual(labpaths.copy_note(self.active), f'note: {self.active} is the copy lwr3, not a lab copy')
        with self.assertRaisesRegex(ValueError, 'has no XComLab-copy.txt: it is no lab copy'):
            labpaths.lab_copy(str(self.lwr))
        with self.assertRaisesRegex(ValueError, 'No folder'):
            labpaths.lab_copy(str(self.common / 'XCom-Enemy-Unknown.Nowhere'))

    def test_the_active_lab_copy_by_default(self):
        common = Path(self.tmp.name) / 'second'
        active = make_copy(common, 'XCom-Enemy-Unknown', LAB_TEXT)
        make_copy(common, 'XCom-Enemy-Unknown.LWR', None)
        self.use(common)
        self.assertEqual(labpaths.lab_copy(), active)
        self.assertEqual(labpaths.lab_copy('lab'), active)

    def test_no_lab_copy_at_all(self):
        common = Path(self.tmp.name) / 'third'
        make_copy(common, 'XCom-Enemy-Unknown', None)
        self.use(common)
        with self.assertRaisesRegex(ValueError, r'Steam runs XCom-Enemy-Unknown, which is the copy lwr, not a lab copy, and .* '
                                                r'has no lab copy .*SETUP.md section 4.4'):
            labpaths.lab_copy()


if __name__ == '__main__':
    unittest.main()
