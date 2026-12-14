"""Whose a map is and whether its saved project is a known state (map_ownership.py), read from made-up map folders
alone: a map `new` made; the user's by each record that says so, alone (as an older workspace wrote them) or together;
records that disagree; and the saved file held to the generation's, the settings save's and the base's by its bytes,
never by its revision. No server and no game install."""
import json
import unittest
import uuid

import mapmaking_fixtures as fx
import spine_fixtures as sf
from command_results import CONFLICT, UNAVAILABLE, Stop
import map_ownership as mo
import map_runs


class Classify(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.folder, self.base = sf.make_map(self.ws)
        self.record = self.folder.record()

    def kind(self):
        return mo.classify(self.folder).kind

    def test_a_map_new_made_is_the_generators(self):
        owner = mo.classify(self.folder)
        self.assertEqual((owner.kind, owner.base, owner.record['id']), (mo.GENERATOR, self.base, self.base['id']))
        self.assertEqual(mo.expect(self.folder, 'generate').kind, mo.GENERATOR)

    def test_each_record_of_the_editor_alone_makes_it_the_users(self):
        for name, make in (('copy', lambda: self.folder.write_record(copy=dict(sha256='0' * 64, base=3))),
                           ('publishing', lambda: self.folder.write_record(publishing=dict(id=self.base['id']))),
                           ('editor', lambda: self.folder.write_record(editor='http://127.0.0.1:8795')),
                           ('published folder', lambda: self.folder.published.mkdir()),
                           ('a pending transfer', lambda: map_runs.write_json(self.folder.published / 'pending' / 'a.json', {}))):
            with self.subTest(name):
                map_runs.write_json(self.folder.record_file, self.record)
                if self.folder.published.exists():
                    for path in sorted(self.folder.published.rglob('*'), reverse=True):
                        path.unlink() if path.is_file() else path.rmdir()
                    self.folder.published.rmdir()
                make()
                owner = mo.classify(self.folder)
                self.assertEqual(owner.kind, mo.USER)
                self.assertEqual(owner.base, self.base)     # (a published generated map keeps its base: still the user's)
                with self.assertRaises(Stop) as stop:
                    mo.expect(self.folder, 'generate')
                self.assertEqual((stop.exception.status, stop.exception.code), (CONFLICT, 'user-project'))
                self.assertIn('mapmaker fetch --from-key yard --editor http://127.0.0.1:8795' if name == 'editor' else
                              'mapmaker fetch %s --editor --key yard' % self.base['id'], stop.exception.next)
                self.assertEqual(stop.exception.data['owner']['kind'], 'user')
        # a publish the editor refused, nothing made there, leaves the map the generator's; one that made something,
        # one still under way and one whose end can't be read do not
        map_runs.write_json(self.folder.record_file, self.record)
        for path in sorted(self.folder.published.rglob('*'), reverse=True):
            path.unlink() if path.is_file() else path.rmdir()
        transfers = self.folder.published / 'transfers'
        map_runs.write_json(transfers / 'a' / 'outcome.json', dict(outcome='not-made'))
        map_runs.write_json(transfers / 'b' / 'outcome.json', dict(outcome='refused'))
        self.assertEqual(self.kind(), mo.GENERATOR)
        (transfers / 'c').mkdir()
        self.assertEqual(self.kind(), mo.USER)
        (transfers / 'c' / 'outcome.json').write_text('{', encoding='utf-8')
        self.assertEqual(self.kind(), mo.USER)
        map_runs.write_json(transfers / 'c' / 'outcome.json', dict(outcome='made'))
        self.assertEqual(self.kind(), mo.USER)
        map_runs.write_json(transfers / 'c' / 'outcome.json', dict(outcome='not-made'))
        self.assertEqual(self.kind(), mo.GENERATOR)
        map_runs.write_json(self.folder.published / 'pending.json', {})
        self.assertEqual(self.kind(), mo.USER)
        # a fetched map with no base at all: the user's too
        self.folder.base_file.unlink()
        self.assertEqual(self.kind(), mo.USER)

    def test_records_that_disagree_are_unknown(self):
        cases = (('no base', lambda: self.folder.base_file.unlink()),
                 ('another project\'s base', lambda: map_runs.write_json(self.folder.base_file, dict(self.base, id=str(uuid.uuid4())))),
                 ('a base that can\'t be read', lambda: self.folder.base_file.write_text('[', encoding='utf-8')),
                 ('a record that can\'t be read', lambda: self.folder.record_file.write_text('{', encoding='utf-8')),
                 ('a record that is no record', lambda: self.folder.record_file.write_text('[]', encoding='utf-8')))
        for name, make in cases:
            with self.subTest(name):
                map_runs.write_json(self.folder.record_file, self.record)
                map_runs.write_json(self.folder.base_file, self.base)
                make()
                self.assertEqual(self.kind(), mo.UNKNOWN)
                with self.assertRaises(Stop) as stop:
                    mo.expect(self.folder, 'settings sound')
                self.assertEqual((stop.exception.status, stop.exception.code), (CONFLICT, 'owner-unknown'))
                self.assertIn('mapmaker runs yard', stop.exception.next)

    def test_no_such_map(self):
        with self.assertRaises(Stop) as stop:
            mo.classify(map_runs.MapFolder(self.ws, 'nowhere'))
        self.assertEqual(stop.exception.status, UNAVAILABLE)


class SavedState(fx.Computer):
    """The saved file against the states the workspace's commands left, by its bytes."""

    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.folder, self.base = sf.make_map(self.ws)

    def state(self, document):
        data = json.dumps(document).encode('utf-8')
        return mo.saved_state(self.folder, mo.classify(self.folder), document, sf.sha256(data))

    def generated(self, revision=2, **more):
        doc = dict(self.base, revision=revision, savedAt='2026-12-14T11:00:00Z', added=[dict(actor='A_copy1', location=[1, 2, 3])],
                   nextSerial=1, **more)
        data = json.dumps(doc).encode('utf-8')
        run = self.folder.new_run().keep_project(doc, data)
        return doc, data, run

    def test_the_base_untouched(self):
        self.assertEqual(self.state(self.base), 'base')
        self.assertIsNone(self.state(dict(self.base, name='Renamed')))
        self.assertIsNone(self.state(dict(self.base, revision=self.base['revision'] + 1)))

    def test_the_generation_by_its_bytes_not_its_revision(self):
        doc, data, run = self.generated()
        self.folder.write_record(generated=dict(revision=2, run=run.name, layout='x', sha256=sf.sha256(data), complete=True))
        self.assertEqual(self.state(doc), 'generation')
        moved = json.loads(data)
        moved['added'][0]['location'][0] += 15.625          # the same revision, other bytes
        self.assertIsNone(self.state(moved))
        # a record from before map.json kept the hash: the generation's run kept it
        self.folder.write_record(generated=dict(revision=2, run=run.name, layout='x'))
        self.assertEqual(self.state(doc), 'generation')
        self.assertIsNone(self.state(moved))
        self.folder.write_record(generated=dict(revision=2, run='20000101-000000', layout='x'))       # (a run that is gone)
        self.assertIsNone(self.state(doc))

    def test_a_settings_save_by_its_bytes_or_as_an_older_record_said_it(self):
        doc, data, run = self.generated()
        self.folder.write_record(generated=dict(revision=2, run=run.name, layout='x', sha256=sf.sha256(data), complete=True))
        later = dict(doc, revision=3, savedAt='2026-12-14T12:00:00Z', sun=dict(time=19.5), view=dict(camera=[1, 1, 1]))
        self.folder.write_record(settingsSaved=dict(revision=3, fields=['sun'], sha256=sf.sha256(json.dumps(later).encode('utf-8'))))
        self.assertEqual(self.state(later), 'settings')
        # an older record has no hash: the save is the generation's project with the base's settings over it
        self.folder.write_record(settingsSaved=dict(revision=3, fields=['sun']))
        self.assertIsNone(self.state(later))                # (the base has no such sun: not a settings save)
        map_runs.write_json(self.folder.base_file, dict(self.base, sun=dict(time=19.5)))
        self.assertEqual(self.state(later), 'settings')
        moved = json.loads(json.dumps(later))
        moved['added'][0]['location'][0] += 1
        self.assertIsNone(self.state(moved))
        self.assertIsNone(self.state(dict(later, sun=dict(time=7.0))))      # a setting of the hand's
        self.assertIsNone(self.state(dict(later, revision=4)))


if __name__ == '__main__':
    unittest.main()
