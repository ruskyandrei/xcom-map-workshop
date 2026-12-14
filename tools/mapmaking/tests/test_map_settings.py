"""The map's settings (map_settings.py): the time bar and the dial driven as the page's (a drag let go where the page
shows the minute asked, then its arrow keys; the dial dragged round and read back), the saved time held to what was
asked, the background sound's record as the Map settings window writes it (the cases checked against the page itself),
saved with its revision, and what the project sets beside the base map's own. On a scratch computer with a stand-in
editor; no game install is read."""
import math
import unittest

import mapmaking_fixtures as fx
import prefab_fixtures as pfx
from command_results import CONFLICT, FAILED, UNAVAILABLE, USAGE, Result, Stop
import game_scene
import map_settings


class Hours(unittest.TestCase):
    def test_hours_and_clock(self):
        self.assertEqual(map_settings.parse_hours('19.5'), 19.5)
        self.assertEqual(map_settings.parse_hours('07:45'), 7.75)
        self.assertEqual(map_settings.parse_hours('0'), 0)
        for bad in ('24', '-1', '19:75', 'dusk', 'nan'):
            with self.assertRaises(Stop, msg=bad):
                map_settings.parse_hours(bad)
        self.assertEqual((map_settings.clock(19.5), map_settings.clock(23.999)), ('19:30', '00:00'))
        self.assertEqual(map_settings.wrap180(350), -10)


class Controls(unittest.TestCase):
    """The page's controls, as a stand-in page has them (prefab_fixtures.BarPage)."""

    def test_a_drag_reaches_the_minute_on_a_coarse_bar(self):
        for width in (420.0, 333.0, 1440.0, 2000.0):
            for minutes in (0, 7, 1170, 1171, 1439, 613):
                page = pfx.BarPage(width=width)
                got = map_settings.drag_bar(page, minutes)
                if got != minutes:
                    got = map_settings.step_keys(page, minutes, got)
                self.assertEqual(got, minutes, (width, minutes, page.presses))

    def test_the_keys_alone_step_five_minutes_and_an_hour_with_shift(self):
        page = pfx.BarPage(time=1.0)
        self.assertEqual(map_settings.step_keys(page, 19 * 60 + 35, 60), 19 * 60 + 35)
        self.assertEqual(page.presses.count('Shift+ArrowRight'), 18)
        self.assertEqual(page.presses.count('ArrowRight'), 7)
        self.assertEqual(page.focus_on, '#mapTimeBar')

    def test_the_dial_is_turned_to_the_heading_and_read_back(self):
        for start, heading in ((40.0, 265.0), (359.0, 1.0), (180.0, 180.0), (10.0, 123.45)):
            page = pfx.BarPage(heading=start)
            got = map_settings.drag_dial(page, heading)
            self.assertLess(abs(map_settings.wrap180(got - heading)), 0.1, (start, heading, got))


def sun(time, heading=265.0, time_of_day='auto', marks=True):
    out = dict(time=time, heading=heading, timeOfDay=time_of_day, light=dict(rotation=[-3326, 4005, 0], color=[255, 150, 59], brightness=1))
    if marks:
        out['atmosphere'] = dict(fog=dict(LightInscatteringColor=[0.31, 0.27, 0.31, 1]), postProcess=dict(Scene_Colorize=[1.17, 1, 1.11]))
    return out


class SavedTime(unittest.TestCase):
    def findings(self, document, asked, **more):
        result = Result('settings time')
        map_settings.time_findings(result, document, asked, **more)
        return {(f['level'], f['code']) for f in result.findings}, result

    def test_the_saved_time_is_held_to_what_was_asked(self):
        hour = dict(fog=dict(LightInscatteringColor=[0.31, 0.27, 0.31, 1]), postProcess=dict(Scene_Colorize=[1.2, 1, 1.1]))
        codes, result = self.findings(dict(sun=sun(19.5), atmosphere=hour), 1170, heading=265, time_of_day='auto')
        self.assertEqual(codes, {('note', 'time'), ('note', 'hour'), ('note', 'hour-kept')})
        words = ' '.join(f['message'] for f in result.findings)
        self.assertIn('fog.LightInscatteringColor', words)
        self.assertIn('kept as it was: postProcess.Scene_Colorize', words)       # (changed by hand: not the hour's)
        self.assertEqual(self.findings(dict(sun=sun(19.5 + 1 / 60)), 1170)[0], {('note', 'time')})
        self.assertEqual(self.findings(dict(sun=sun(19.5 + 2 / 60)), 1170)[0], {('warning', 'bar-step')})
        self.assertEqual(self.findings(dict(sun=sun(20.0)), 1170)[0], {('error', 'time')})
        self.assertEqual(self.findings(dict(sun=sun(23.99)), 0)[0], {('note', 'time')})          # (across midnight)
        self.assertIn(('error', 'heading'), self.findings(dict(sun=sun(19.5, heading=200)), 1170, heading=265)[0])
        self.assertIn(('error', 'time-of-day'), self.findings(dict(sun=sun(19.5)), 1170, time_of_day='night')[0])
        self.assertEqual(self.findings(dict(sun=None), 600)[0], {('note', 'own-time')})

    def test_the_game_time_in_words(self):
        self.assertEqual(map_settings.game_time(sun(19.5, time_of_day='night', marks=False)), 'night (set)')
        self.assertIn('follows the light', map_settings.game_time(sun(12, marks=False)))
        self.assertEqual(map_settings.game_time(None), 'as the map has it')


class SoundRecords(unittest.TestCase):
    """background_sound_rules.js soundRecord's cases, each checked against the page's own Map settings window on a real
    map (the page's saved record and this one's were the same in all six)."""
    OWN = dict(cue='SoundTrainyard.TrainyardAmbienceCue', volume=None)

    def test_the_windows_record_for_each_choice(self):
        r = map_settings.sound_record
        self.assertEqual(r('SoundAmbience.RooftopWind01Cue', 0.9, self.OWN), dict(cue='SoundAmbience.RooftopWind01Cue', volume=0.9))
        self.assertEqual(r('SoundAmbience.RooftopWind02Cue', 1.0, self.OWN), dict(cue='SoundAmbience.RooftopWind02Cue'))
        self.assertEqual(r(None, 1.0, self.OWN), dict(cue=None))
        self.assertIsNone(r(self.OWN['cue'], 1.0, self.OWN))                          # (the map's own at its own volume)
        self.assertIsNone(r(self.OWN['cue'], 1.004, self.OWN))
        self.assertEqual(r(self.OWN['cue'], 0.5, self.OWN), dict(cue=self.OWN['cue'], volume=0.5))
        self.assertEqual(r('SoundAmbience.RooftopWind01Cue', 1.35, dict(cue='X', volume=1.35)), dict(cue='SoundAmbience.RooftopWind01Cue'))
        self.assertEqual(r('SoundAmbience.RooftopWind01Cue', 1 / 3, self.OWN)['volume'], 0.3333)

    def test_what_plays_now(self):
        self.assertEqual(map_settings.sound_now(None, self.OWN), (self.OWN['cue'], 1))
        self.assertEqual(map_settings.sound_now(dict(cue='B', volume=0.7), self.OWN), ('B', 0.7))
        self.assertEqual(map_settings.sound_now(dict(cue=None), dict(cue='A', volume=1.5)), (None, 1.5))

    def test_choices_volumes_and_words(self):
        own = dict(cue=pfx.OWN_SOUND)
        rows = map_settings.choices(own)
        self.assertTrue(rows[0]['own'] and rows[0]['label'] == 'PlazaAmbience (this map\'s)')
        self.assertEqual(map_settings.choose(own, ['rooftop', 'wind'])['label'], 'Rooftop wind')        # (exact before words)
        self.assertEqual(map_settings.choose(own, ['plazaambience'])['cue'], pfx.OWN_SOUND)
        for words in (['wind'], ['no such bed']):
            with self.assertRaises(Stop):
                map_settings.choose(own, words)
        self.assertEqual(map_settings.sound_volume(90), 0.9)
        for bad in (92, 250, -5):
            with self.assertRaises(Stop):
                map_settings.sound_volume(bad)


class Sound(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = pfx.Stand(self, self.ws)

    def make(self, **more):
        self.folder, self.base = pfx.make_map(self.ws, self.stand, **more)

    def sound(self, *words, **more):
        return map_settings.set_sound(self.ws, self.stand.client, 'plaza', list(words), **more)

    def test_a_bed_then_none_then_the_maps_own(self):
        self.make()
        result = self.sound('Rooftop wind', percent=90)
        self.assertEqual(result.outcome(), 'ok', result.lines())
        saved = self.stand.projects.load(self.base['id'])
        self.assertEqual((saved['backgroundSound'], saved['revision']), (dict(cue='SoundAmbience.RooftopWind01Cue', volume=0.9), 2))
        self.assertEqual(self.stand.asked('PUT', '/projects/')[-1][2]['expectedRevision'], 1)
        self.sound('Rooftop wind 2')                    # (the volume it plays at now goes with the choice, as the window's)
        self.assertEqual(self.stand.projects.load(self.base['id'])['backgroundSound'], dict(cue='SoundAmbience.RooftopWind02Cue', volume=0.9))
        self.sound(none=True)
        self.assertEqual(self.stand.projects.load(self.base['id'])['backgroundSound'], dict(cue=None))
        self.sound('PlazaAmbience', percent=100)
        saved = self.stand.projects.load(self.base['id'])
        self.assertNotIn('backgroundSound', saved)       # (the map's own: left out, as the page leaves it)
        again = self.sound('PlazaAmbience')
        self.assertIn('nothing changed', again.summary)
        self.assertEqual(self.stand.projects.load(self.base['id'])['revision'], saved['revision'])

    def test_a_revision_moved_since_the_read_is_a_conflict(self):
        self.make()
        real = self.stand.client.project

        def saved_meanwhile(project_id):
            doc = real(project_id)
            self.stand.projects.save(project_id, {k: v for k, v in doc.items() if k not in ('revision', 'savedAt')}, doc['revision'])
            return doc
        self.stand.client.project = saved_meanwhile
        with self.assertRaises(Stop) as caught:
            self.sound('Rooftop wind')
        self.assertEqual(caught.exception.status, CONFLICT)
        self.stand.client.project = real
        self.assertNotIn('backgroundSound', self.stand.projects.load(self.base['id']))

    def test_a_map_with_no_sound_and_an_old_export(self):
        self.make(scene=pfx.scene_data(sound=False))
        with self.assertRaises(Stop) as caught:
            self.sound('Rooftop wind')
        self.assertEqual((caught.exception.status, caught.exception.code), (FAILED, 'no-sound'))
        scene = game_scene.Scene(dict(pfx.scene_data(exporter=38), backgroundSound=None))
        del scene.s['backgroundSound']
        with self.assertRaises(Stop) as caught:
            map_settings.own_sound(scene)
        self.assertEqual(caught.exception.status, UNAVAILABLE)

    def test_none_takes_no_volume(self):
        self.make()
        with self.assertRaises(Stop) as caught:
            self.sound(none=True, percent=50)
        self.assertEqual(caught.exception.status, USAGE)


class Shown(fx.Computer):
    def test_what_the_project_sets_beside_the_maps_own(self):
        ws = self.workspace()
        stand = pfx.Stand(self, ws)
        folder, base = pfx.make_map(ws, stand, sun=sun(19.5, time_of_day='night'),
                                    atmosphere=dict(fog=dict(LightInscatteringColor=[0.31, 0.27, 0.31, 1])),
                                    backgroundSound=dict(cue='SoundAmbience.RooftopWind01Cue', volume=0.9),
                                    missions=[dict(record=1), dict(kind='LandedUFO', ship='eShip_UFOSmallScout')],
                                    spawnRules=dict(dropIns='placed'), lwrMapInfo=dict(alienDensity='Moderate'))
        document = map_settings.saved_project(ws, base['id'])
        s = map_settings.settings_of(document, game_scene.scene_of(ws, document))
        self.assertEqual((s['time']['clock'], s['time']['game'], s['time']['own']['color']), ('19:30', 'night', [255, 128, 51]))
        self.assertEqual(s['atmosphere']['members'], [dict(member='fog.LightInscatteringColor', value=[0.31, 0.27, 0.31, 1],
                                                           own=[0.3, 0.26, 0.31, 1.0])])
        self.assertEqual(s['atmosphere']['hour']['time'], ['fog.LightInscatteringColor'])
        self.assertEqual((s['sound']['label'], s['sound']['volume'], s['sound']['own']['volume']), ('Rooftop wind', 0.9, 1))
        self.assertEqual(s['missions']['missions'], ['Terror', 'LandedUFO (eShip_UFOSmallScout)'])
        self.assertEqual(s['missions']['own'], ['Abduction', 'Terror'])
        self.assertEqual((len(s['landingZones']['zones']), s['landingZones']['own']), (1, 2))
        text = '\n'.join(map_settings.settings_lines(s))
        for words in ('Time of day: 19:30', 'in the game: night (set)', 'the map\'s own: PlazaAmbience at 100%',
                      'Rooftop wind at 90%', 'scripted drop-ins land where placed', 'alienDensity Moderate', 'Missions: Terror'):
            self.assertIn(words, text)

    def test_a_project_that_sets_nothing(self):
        ws = self.workspace()
        stand = pfx.Stand(self, ws)
        folder, base = pfx.make_map(ws, stand)
        document = map_settings.saved_project(ws, base['id'])
        text = '\n'.join(map_settings.settings_lines(map_settings.settings_of(document, game_scene.scene_of(ws, document))))
        for words in ('Time of day: the map\'s own', 'Fog and colour: the map\'s own', '(the map\'s own)', 'nothing told'):
            self.assertIn(words, text)
        with self.assertRaises(Stop):
            map_settings.saved_project(ws, '0b5e7a3c-9a49-4d43-8a43-1f6b1d0c8e00')
        self.assertTrue(math.isfinite(base['revision']))
