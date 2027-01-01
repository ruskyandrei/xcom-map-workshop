"""The map's settings (map_settings.py): the time bar and the dial driven as the page's (a drag let go where the page
shows the minute asked, then its arrow keys; the dial dragged round and read back), the saved time held to what was
asked, the background sound's record as the Map settings window writes it (the cases checked against the page itself),
saved with its revision, and what the project sets beside the base map's own. On a scratch computer with a stand-in
editor; no game install is read."""
import copy
import math
import unittest
import uuid

import mapmaking_fixtures as fx
import prefab_fixtures as pfx
import spine_fixtures as sf
from command_results import CONFLICT, FAILED, UNAVAILABLE, USAGE, Result, Stop
import game_scene
import map_runs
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

    def test_the_saved_sky_is_held_to_the_choice(self):
        follows = dict(sun(11, marks=False), dome=dict(map='URB_TruckStop_EWI', actor='XComLevelActor_46', follows=True))
        codes, result = self.findings(dict(sun=follows), 660, sky='follow')
        self.assertIn(('note', 'sky'), codes)
        self.assertIn('follows the light (now XComLevelActor_46 of URB_TruckStop_EWI)', ' '.join(f['message'] for f in result.findings))
        self.assertIn(('error', 'sky'), self.findings(dict(sun=sun(11, marks=False)), 660, sky='follow')[0])
        self.assertIn(('note', 'sky'), self.findings(dict(sun=sun(11, marks=False)), 660, sky='own')[0])
        chosen = dict(sun(11, marks=False), dome=dict(map='URB_Bar', actor='SkyDome_2'))
        self.assertIn(('note', 'sky'), self.findings(dict(sun=chosen), 660, sky='URB_Bar|SkyDome_2')[0])
        self.assertIn(('error', 'sky'), self.findings(dict(sun=chosen), 660, sky='follow')[0])
        # the map's own time kept: its own sky too, so any other sky asked is not what was saved
        self.assertIn(('error', 'sky'), self.findings(dict(sun=None), 660, sky='follow')[0])
        self.assertNotIn(('error', 'sky'), self.findings(dict(sun=None), 660, sky='own')[0])
        # at the time asked already, the sky asked decides too
        self.assertTrue(map_settings.at_time(dict(sun=follows), 660, sky='follow'))
        self.assertFalse(map_settings.at_time(dict(sun=sun(11, marks=False)), 660, sky='follow'))
        self.assertTrue(map_settings.at_time(dict(sun=sun(11, marks=False)), 660, sky='own'))

    def test_the_game_time_in_words(self):
        self.assertEqual(map_settings.game_time(sun(19.5, time_of_day='night', marks=False)), 'night (set)')
        self.assertIn('follows the light', map_settings.game_time(sun(12, marks=False)))
        self.assertEqual(map_settings.game_time(None), 'as the map has it')


class SkyPage:
    """A stand-in for the Map settings window's Sky row (sun_settings.js fillSky): `run` answers map_settings.SKY_NOW,
    and a pick in its list (Playwright's select_option) sets its value."""
    OPTIONS = [dict(value='own', label='The map\'s own sky', group=None),
               dict(value='follow', label='Follows the light (now Clear day)', group=None),
               dict(value='URB_TruckStop_EWI|XComLevelActor_46', label='Clear day (URB_TruckStop_EWI)', group='Day'),
               dict(value='URB_Bar|SkyDome_2', label='Night clouds (URB_Bar)', group='Night'),
               dict(value='URB_Boulevard|SkyDome_0', label='Overcast day (URB_Boulevard)', group='Day')]

    def __init__(self, shown=True, value='own', disabled=False):
        self.page = self
        self.shown, self.value, self.disabled = shown, value, disabled
        self.picked = []

    def run(self, body, arg=None):
        assert body == map_settings.SKY_NOW
        return dict(shown=self.shown, disabled=self.disabled, value=self.value, options=[dict(o) for o in self.OPTIONS])

    def locator(self, selector):
        page = self

        class Located:
            def select_option(self, value):
                assert selector == '#mapSunSky'
                page.picked.append(value)
                page.value = value
        return Located()


class Sky(unittest.TestCase):
    """The Sky row chosen by the page's own list: own, follow, or a dome by words of its label, group or map."""

    def test_the_choice_by_words(self):
        options = SkyPage.OPTIONS
        self.assertEqual(map_settings.sky_option(options, 'follow'), 'follow')
        self.assertEqual(map_settings.sky_option(options, ' OWN '), 'own')
        self.assertEqual(map_settings.sky_option(options, 'night'), 'URB_Bar|SkyDome_2')
        self.assertEqual(map_settings.sky_option(options, 'clear day'), 'URB_TruckStop_EWI|XComLevelActor_46')
        self.assertEqual(map_settings.sky_option(options, 'urb_bar|skydome_2'), 'URB_Bar|SkyDome_2')
        with self.assertRaises(Stop) as stop:
            map_settings.sky_option(options, 'day')                 # two skies of the Day group
        self.assertEqual((stop.exception.status, stop.exception.code), (USAGE, 'sky-ambiguous'))
        self.assertIn('Clear day', stop.exception.message)
        with self.assertRaises(Stop) as stop:
            map_settings.sky_option(options, 'dusk')
        self.assertEqual(stop.exception.code, 'sky-unknown')
        self.assertIn('Night clouds (URB_Bar) (Night)', stop.exception.message)

    def test_the_row_is_picked_as_a_user_picks_it(self):
        page = SkyPage()
        self.assertEqual(map_settings.choose_sky(page, 'follow'), 'follow')
        self.assertEqual((page.picked, page.value), (['follow'], 'follow'))
        self.assertEqual(map_settings.choose_sky(page, 'follow'), 'follow')
        self.assertEqual(page.picked, ['follow'])                   # (chosen already: no second pick)
        for page in (SkyPage(shown=False), SkyPage(disabled=True)):
            with self.assertRaises(Stop) as stop:
                map_settings.choose_sky(page, 'follow')
            self.assertEqual((stop.exception.status, stop.exception.code, page.picked), (FAILED, 'no-sky', []))

    def test_the_sky_in_words_and_in_settings_show(self):
        self.assertEqual(map_settings.sky_choice(None), 'own')
        self.assertEqual(map_settings.sky_choice(dict(dome=dict(map='URB_Bar', actor='SkyDome_2'))), 'URB_Bar|SkyDome_2')
        self.assertEqual(map_settings.sky_choice(dict(dome=dict(follows=True))), 'follow')
        self.assertEqual(map_settings.sky_words(dict(dome=dict(follows=True))), 'follows the light (now: the map\'s own)')
        self.assertEqual(map_settings.sky_words(dict(dome=dict(map='URB_Bar', actor='SkyDome_2'))), 'SkyDome_2 of URB_Bar')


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


class Rain(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = pfx.Stand(self, self.ws)

    def command(self, *args, code=0):
        with self.stand.serving():
            actual, result, err = sf.run_main('settings', *args, '--workspace', self.ws.root)
        self.assertEqual(actual, code, (args, result, err))
        return result['data']

    def test_new_map_can_toggle_rain_independently_of_the_sound_and_light(self):
        import new_map
        recipe = dict(version=2, game='lwr', grid=[14, 16, 8], ground='flat', mission='Abduction',
                      inputs={name: 'a'*64 for name in new_map.INPUTS})
        source = new_map._source(new_map.source_name(recipe), sf.SHA)
        doc = sf.project_document(str(uuid.uuid4()), source=source, blankBase=recipe, mapIdentity=dict(mode='independent'),
                                  missions=[dict(record=0)], backgroundSound=dict(cue=None), atmosphere=dict(fog={}))
        del doc['cleared']
        data = sf.scene_data(name=source['map'], dimensions=recipe['grid'])
        path = sf.write_scene(self.ws.cache, data, version=new_map.export.EXPORT_VERSION)
        (path.parent / new_map.RECEIPT).write_bytes(new_map._fingerprint(path.parent).encode('ascii'))
        self.stand.add_project(doc)
        folder = map_runs.MapFolder(self.ws, 'yard')
        map_runs.write_json(folder.base_file, doc)
        folder.write_record(id=doc['id'], name=doc['name'], map=data['name'], sha256=sf.SHA)
        self.assertFalse(self.command('show', 'yard')['rain'])
        self.assertEqual(self.command('rain', 'yard', 'on')['keptInBase'], ['rain'])
        from map_settings import settings_lines
        shown = self.command('show', 'yard')
        self.assertTrue(shown['rain'])
        self.assertIn('thunder and lightning flashes', ' '.join(settings_lines(shown)))
        self.assertEqual(folder.base(), dict(doc, rain=True))
        self.assertFalse(self.command('rain', 'yard', 'on')['changed'])
        self.assertEqual(self.stand.projects.load(doc['id'])['revision'], 2)
        self.assertFalse(self.command('rain', 'yard', 'off')['rain'])
        self.assertEqual(folder.base(), doc)
        self.assertNotIn('rain', self.stand.projects.load(doc['id']))

    def test_no_second_controller_on_a_stock_map(self):
        folder, before = pfx.make_map(self.ws, self.stand)
        self.assertEqual(self.command('rain', 'plaza', 'on', code=2)['code'], 'rain-source')
        self.assertEqual(self.stand.projects.load(before['id']), before)
        self.assertNotIn('rain', folder.base())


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

    def generated(self):
        """The document the next generation writes (map_generator.run_script, as `mapmaker generate` runs it)."""
        import map_generator
        script = self.home / 'gen.py'
        script.write_text('def generate(ctx):\n    ctx.doc.light(0, 0, 100, (255, 255, 255), 1, 100)\n', encoding='utf-8', newline='\n')
        return map_generator.run_script(self.ws, self.folder, script, 0, self.home, None)['document']

    def test_a_sound_set_is_kept_by_the_next_generation(self):
        self.make()
        result = self.sound('Rooftop wind', percent=90)
        self.assertEqual(result.data['keptInBase'], ['backgroundSound'])
        self.assertIn('kept-for-generate', [f['code'] for f in result.findings])
        self.assertEqual(self.folder.base()['backgroundSound'], dict(cue='SoundAmbience.RooftopWind01Cue', volume=0.9))
        self.assertEqual(self.generated()['backgroundSound'], dict(cue='SoundAmbience.RooftopWind01Cue', volume=0.9))
        self.sound('PlazaAmbience', percent=100)                      # (the map's own again: left out of both)
        self.assertNotIn('backgroundSound', self.folder.base())
        self.assertNotIn('backgroundSound', self.generated())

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


class TimeKept(fx.Computer):
    """The time of day's change written into the base as the page wrote it into the project: its own fields alone."""

    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = pfx.Stand(self, self.ws)
        self.folder, self.base = pfx.make_map(self.ws, self.stand)

    def test_only_the_commands_own_fields_never_the_pieces(self):
        before = self.stand.projects.load(self.base['id'])
        after = dict(copy.deepcopy(before), sun=sun(19.5), atmosphere=dict(fog=dict(FogDensity=0.02)), view=dict(camera=[1, 2, 3], target=[0, 0, 0]),
                     added=[dict(actor=pfx.P + 'PointLight_copy1')], nextSerial=1, revision=before['revision'] + 1,
                     missions=[dict(record=1)])
        self.assertEqual(map_settings.keep_in_base(self.folder, self.folder.base(), after, map_settings.TIME_FIELDS), ['atmosphere', 'sun'])
        base = self.folder.base()
        self.assertEqual((base['sun'], base['atmosphere']), (sun(19.5), dict(fog=dict(FogDensity=0.02))))
        self.assertEqual((base['added'], base['view'], base['nextSerial'], base['revision'], base['missions']),
                         ([], self.base['view'], 0, self.base['revision'], self.base['missions']))
        self.assertEqual(map_settings.keep_in_base(self.folder, base, after, map_settings.TIME_FIELDS), [])
        # a field the save took out goes from the base too
        self.assertEqual(map_settings.keep_in_base(self.folder, base, {k: v for k, v in after.items() if k != 'sun'}, map_settings.TIME_FIELDS),
                         ['sun'])
        self.assertNotIn('sun', self.folder.base())

    def test_the_time_set_is_kept_by_the_next_generation(self):
        import argparse
        import contextlib
        import map_generator
        from unittest import mock

        def set_time(page, map_id, project_id, hours, heading=None, time_of_day=None, sky=None):
            # (the page's save of the hour: its sun and the fog and colour that came with it, and the view it was seen in)
            doc = self.stand.projects.load(project_id)
            body = {k: v for k, v in doc.items() if k not in ('revision', 'savedAt', 'file')}
            body.update(sun=sun(19.5), atmosphere=dict(fog=dict(LightInscatteringColor=[0.31, 0.27, 0.31, 1])), view=dict(camera=[9, 9, 9], target=[0, 0, 0]))
            saved = self.stand.projects.save(project_id, body, doc['revision'])
            return dict(time=19.5, heading=265.0, record=None, words='19:30, dusk', light='the sun low', hour='', gameTime='auto',
                        revision=saved['revision'], before=doc['revision'], minutes=1170)
        args = argparse.Namespace(workspace=str(self.ws.root), key='plaza', hours='19:30', heading=None, time_of_day=None, sky=None)
        with mock.patch.object(map_settings, 'set_time', set_time), \
                mock.patch.object(map_settings, 'PageSession', lambda client: contextlib.nullcontext(None)), self.stand.serving():
            result = map_settings.run_time(args)
        self.assertEqual(result.data['keptInBase'], ['atmosphere', 'sun'])
        self.assertIn('Kept in the base too (atmosphere, sun)', result.summary)
        script = self.home / 'gen.py'
        script.write_text('def generate(ctx):\n    pass\n', encoding='utf-8', newline='\n')
        document = map_generator.run_script(self.ws, self.folder, script, 0, self.home, None)['document']
        self.assertEqual((document['sun']['time'], document['atmosphere']), (19.5, dict(fog=dict(LightInscatteringColor=[0.31, 0.27, 0.31, 1]))))


class Classified(fx.Computer):
    """A settings command classifies the map before it changes it (map_ownership.py): a project fetched or published
    takes the setting in its working copy alone, whatever base lies there; a map `new` made has its base checked
    before the save and keeps the setting in it. The actual save is read back and kept in a run, and a local step that
    fails after the save is reported as partial and finished by the same command again (KB-83)."""

    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = pfx.Stand(self, self.ws)
        self.folder, self.base = pfx.make_map(self.ws, self.stand)
        self.file = self.ws.projects / ('%s.json' % self.base['name'])

    def mm(self, *argv):
        with self.stand.serving():
            return sf.run_main(*argv, '--workspace', self.ws.root)

    def fetched(self, keep_base=False):
        """The map as a fetch leaves it: the editor's save as the baseline and the working copy, map.json's record of
        the copy, no base (`keep_base`: as a publish of a map `new` made leaves it, its old base still there)."""
        data = self.file.read_bytes()
        self.folder.published.mkdir()
        (self.folder.published / 'baseline.json').write_bytes(data)
        self.folder.write_record(copy=dict(sha256=pfx.sha256(data), base=1), editor='http://127.0.0.1:8795')
        if not keep_base:
            self.folder.base_file.unlink()

    def saved(self):
        return self.stand.projects.load(self.base['id'])

    def test_a_fetched_project_takes_a_sound_in_its_working_copy_alone(self):
        # the review's case: a cold fetch, then the sound from the map's own to another bed
        self.fetched()
        code, answer, _ = self.mm('settings', 'sound', 'plaza', 'Rooftop', 'wind')
        self.assertEqual((code, answer['status']), (0, 'ok'), answer)
        self.assertEqual((answer['revision'], answer['data']['saved'], answer['data']['keptInBase']), (2, 2, []))
        self.assertEqual(self.saved()['backgroundSound'], dict(cue='SoundAmbience.RooftopWind01Cue'))
        self.assertFalse(self.folder.base_file.exists())
        self.assertIn('working-copy', [f['code'] for f in answer['findings']])
        self.assertNotIn('settingsSaved', self.folder.record())
        # the save is kept in a run: the project before and the very file after
        run = self.folder.run(answer['run'])
        self.assertEqual(run.record['command'], 'settings sound')
        self.assertEqual(run.record['project']['sha256'], pfx.sha256(self.file.read_bytes()))
        self.assertEqual(map_runs.read_json(run.path('before.json'))['revision'], 1)
        # the whole difference from the baseline is the sound
        code, diff, _ = self.mm('diff', 'plaza@baseline', 'plaza')
        self.assertEqual([c['part'] for c in diff['data']['diff']['changes']], ['backgroundSound'])

    def test_sound_and_time_on_fetched_published_and_new_maps(self):
        for how in ('fetched', 'published', 'new'):
            with self.subTest(how):
                self.tearDown_map()
                if how != 'new': self.fetched(keep_base=how == 'published')
                base = self.folder.base_file.read_bytes() if self.folder.base_file.exists() else None
                code, sound, _ = self.mm('settings', 'sound', 'plaza', 'Rooftop', 'wind', '--volume', '90')
                self.assertEqual(code, 0, sound)
                code, time, _ = self.run_time('19:30')
                self.assertEqual(code, 0, time)
                self.assertEqual((sound['revision'], time['revision']), (2, 3))
                if how == 'new':
                    self.assertEqual((sound['data']['keptInBase'], time['data']['keptInBase']), (['backgroundSound'], ['atmosphere', 'sun']))
                    kept = self.folder.base()
                    self.assertEqual((kept['backgroundSound'], kept['sun']['time']), (dict(cue='SoundAmbience.RooftopWind01Cue', volume=0.9), 19.5))
                    self.assertEqual(self.folder.record()['settingsSaved']['sha256'], pfx.sha256(self.file.read_bytes()))
                else:
                    self.assertEqual((sound['data']['keptInBase'], time['data']['keptInBase']), ([], []))
                    self.assertEqual(self.folder.base_file.read_bytes() if self.folder.base_file.exists() else None, base)
                saved = self.saved()
                self.assertEqual((saved['backgroundSound']['volume'], saved['sun']['time']), (0.9, 19.5))

    def tearDown_map(self):
        """The map made anew under its key (each subtest starts from a map `new` made)."""
        import shutil
        shutil.rmtree(self.folder.folder, True)
        for path in self.ws.projects.glob('*.json'):
            path.unlink()
        self.folder, self.base = pfx.make_map(self.ws, self.stand)
        self.file = self.ws.projects / ('%s.json' % self.base['name'])

    def run_time(self, hours):
        """`mapmaker settings time`, its page step as the page's own save makes it (the hour's sun and fog)."""
        from unittest import mock
        import contextlib

        def set_time(page, map_id, project_id, hours, heading=None, time_of_day=None, sky=None):
            doc = self.stand.projects.load(project_id)
            body = {k: v for k, v in doc.items() if k not in ('revision', 'savedAt', 'file')}
            body.update(sun=sun(19.5), atmosphere=dict(fog=dict(LightInscatteringColor=[0.31, 0.27, 0.31, 1])), view=dict(camera=[9, 9, 9], target=[0, 0, 0]))
            saved = self.stand.projects.save(project_id, body, doc['revision'])
            return dict(time=19.5, heading=265.0, record=None, words='19:30, dusk', light='the sun low', hour='', gameTime='auto',
                        revision=saved['revision'], before=doc['revision'], minutes=1170)
        with mock.patch.object(map_settings, 'set_time', set_time), \
                mock.patch.object(map_settings, 'PageSession', lambda client: contextlib.nullcontext(None)):
            return self.mm('settings', 'time', 'plaza', hours)

    def test_nothing_to_change_saves_nothing(self):
        code, first, _ = self.mm('settings', 'sound', 'plaza', 'Rooftop', 'wind')
        self.assertEqual(code, 0, first)
        before, runs = self.file.read_bytes(), sorted(p.name for p in self.folder.runs.iterdir())
        code, again, _ = self.mm('settings', 'sound', 'plaza', 'Rooftop', 'wind')
        self.assertEqual((code, again['revision'], again['data']['keptInBase']), (0, 2, []), again)
        self.assertIn('nothing changed', again['summary'])
        self.assertEqual((self.file.read_bytes(), sorted(p.name for p in self.folder.runs.iterdir())), (before, runs))
        code, time, _ = self.run_time('19:30')
        self.assertEqual(code, 0, time)
        code, again, _ = self.run_time('19:30')       # (the project is at that hour: the page is not opened)
        self.assertEqual((code, again['revision']), (0, 3), again)
        self.assertIn('nothing changed', again['summary'])

    def test_a_missing_or_broken_base_saves_nothing(self):
        base = self.folder.base_file.read_bytes()
        for name, make in (('missing', lambda: self.folder.base_file.unlink()),
                           ('unreadable', lambda: self.folder.base_file.write_text('{', encoding='utf-8')),
                           ('another project\'s', lambda: map_runs.write_json(self.folder.base_file, dict(self.base, id=str(uuid.uuid4()))))):
            with self.subTest(name):
                self.folder.base_file.write_bytes(base)
                make()
                before = self.file.read_bytes()
                code, answer, _ = self.mm('settings', 'sound', 'plaza', 'Rooftop', 'wind')
                self.assertEqual((code, answer['data']['code']), (3, 'owner-unknown'), answer)
                self.assertIn('mapmaker settings show plaza', answer['next'])
                self.assertEqual(self.file.read_bytes(), before)
                self.assertEqual(self.stand.asked('PUT', '/projects/'), [])

    def test_a_revision_moved_since_the_read_saves_nothing(self):
        import map_ownership
        from unittest import mock
        read = map_ownership.saved_file

        def saved_meanwhile(ws, project_id):
            got = read(ws, project_id)
            doc = self.stand.projects.load(project_id)
            self.stand.projects.save(project_id, {k: v for k, v in doc.items() if k not in ('revision', 'savedAt')}, doc['revision'])
            return got
        with mock.patch.object(map_ownership, 'saved_file', saved_meanwhile):
            code, answer, _ = self.mm('settings', 'sound', 'plaza', 'Rooftop', 'wind')
        self.assertEqual((code, answer['data']['code']), (3, 'project-moved'), answer)
        self.assertNotIn('backgroundSound', self.saved())
        self.assertNotIn('backgroundSound', self.folder.base())
        self.assertNotIn('settingsSaved', self.folder.record())

    def test_no_run_and_no_record_cannot_authorize_overwriting_an_edit(self):
        from unittest import mock
        with mock.patch('map_settings.keep_run', side_effect=OSError('disk full')), \
                mock.patch.object(map_runs.MapFolder, 'write_record', side_effect=OSError('disk full')):
            code, answer, _ = self.mm('settings', 'sound', 'plaza', 'Rooftop', 'wind')
        self.assertEqual(answer['data']['partial']['notDone'], ['run', 'record'])
        doc = self.saved()
        doc['view']['camera'][0] += 15
        self.stand.projects.save(doc['id'], doc, doc['revision'])
        retry = self.mm('settings', 'sound', 'plaza', 'Rooftop', 'wind')[1]
        self.assertIn('not-generated-state', [f['code'] for f in retry['findings']])
        self.assertEqual(self.saved()['view'], doc['view'])

    def test_missing_run_alone_keeps_the_saved_identity(self):
        from unittest import mock
        with mock.patch('map_settings.keep_run', side_effect=OSError('disk full')):
            code, answer, _ = self.mm('settings', 'sound', 'plaza', 'Rooftop', 'wind')
        self.assertEqual(answer['data']['partial']['notDone'], ['run'])
        self.assertEqual(self.folder.record()['settingsSaved']['sha256'], pfx.sha256(self.file.read_bytes()))
        self.assertEqual(self.mm('settings', 'sound', 'plaza', 'Rooftop', 'wind')[0], 0)

    def test_a_failed_local_step_after_the_save_is_partial_and_the_same_command_finishes_it(self):
        from unittest import mock
        real = map_runs.write_json

        def disk_full(path, value):
            if path == self.folder.base_file:
                raise OSError(28, 'No space left on device')
            return real(path, value)
        with mock.patch.object(map_runs, 'write_json', disk_full):
            code, answer, _ = self.mm('settings', 'sound', 'plaza', 'Rooftop', 'wind')
        self.assertEqual((code, answer['status']), (1, 'failed'), answer)
        self.assertEqual((answer['revision'], answer['data']['saved'], answer['data']['keptInBase']), (2, 2, []))
        self.assertEqual(answer['data']['partial']['notDone'], ['base'])
        self.assertIn('No space left', ' '.join(f['message'] for f in answer['findings'] if f['level'] == 'error'))
        self.assertEqual(answer['next'].split(' (')[0], 'mapmaker settings sound plaza Rooftop wind')
        self.assertEqual(self.saved()['backgroundSound'], dict(cue='SoundAmbience.RooftopWind01Cue'))
        self.assertNotIn('backgroundSound', self.folder.base())
        # the same command again: nothing saved again, the base brought up to the save
        code, again, _ = self.mm('settings', 'sound', 'plaza', 'Rooftop', 'wind')
        self.assertEqual((code, again['revision'], again['data']['keptInBase']), (0, 2, ['backgroundSound']), again)
        self.assertEqual(self.folder.base()['backgroundSound'], dict(cue='SoundAmbience.RooftopWind01Cue'))
        self.assertEqual(len(self.stand.asked('PUT', '/projects/')), 1)
        self.assertEqual(self.folder.record()['settingsSaved']['sha256'], pfx.sha256(self.file.read_bytes()))
        # the record of the save failing instead: finished the same way, the save proved its own by its run
        self.mm('settings', 'sound', 'plaza', '--none')
        record = self.folder.record()
        real_record = map_runs.MapFolder.write_record

        def no_record(folder, **fields):
            if 'settingsSaved' in fields:
                raise OSError(5, 'Access is denied')
            return real_record(folder, **fields)
        with mock.patch.object(map_runs.MapFolder, 'write_record', no_record):
            code, answer, _ = self.mm('settings', 'sound', 'plaza', 'Rooftop', 'wind', '2')
        self.assertEqual((code, answer['data']['partial']['notDone']), (1, ['record']), answer)
        self.assertEqual(self.folder.record()['settingsSaved'], record['settingsSaved'])
        code, again, _ = self.mm('settings', 'sound', 'plaza', 'Rooftop', 'wind', '2')
        self.assertEqual(code, 0, again)
        self.assertEqual(self.folder.record()['settingsSaved']['sha256'], pfx.sha256(self.file.read_bytes()))


class Shown(fx.Computer):
    def test_zero_height_fog_falloff_is_reported_in_settings_and_compile(self):
        ws = self.workspace()
        stand = pfx.Stand(self, ws)
        scene = dict(pfx.scene_data(), lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[])
        pfx.make_map(ws, stand, scene=scene, atmosphere=dict(fog=dict(bEnabled=True, FogHeightFalloff=0)))
        with stand.serving():
            for cmd in (['settings', 'show'], ['compile']):
                code, answer, _ = sf.run_main(*cmd, 'plaza', '--workspace', ws.root)
                self.assertEqual(code, 0, answer)
                self.assertEqual([f['code'] for f in answer['findings']].count('fog-zero-falloff'), 1, answer)
                if cmd[0] == 'settings':
                    self.assertTrue(answer['data']['atmosphere']['zeroFalloff'])

    def test_the_flat_starters_own_time_uses_its_only_static_directional_light(self):
        ws = self.workspace()
        _, base = pfx.make_map(ws, pfx.Stand(self, ws))
        doc = map_settings.saved_project(ws, base['id'])
        scene = game_scene.scene_of(ws, doc)
        light = next(l for l in scene.s['lights'] if l['kind'] == 'directional')
        light.update(role='static', actorClass='DirectionalLight', enabled=True)
        self.assertIsNone(map_settings.settings_of(doc, scene)['time']['own'])
        scene.s['source']['layoutSha256'] = '2' * 64
        self.assertEqual(map_settings.settings_of(doc, scene)['time']['own']['color'], [255, 128, 51])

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
