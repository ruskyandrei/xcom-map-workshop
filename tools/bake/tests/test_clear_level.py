"""A cleared map in the Build (private/plans/done/clear-map-plan.md, section 7): the shell stage's cursor storeys in
place of the map's own (shell.py --clear) and native_copy.clear_level, its triggers among what it takes (F-159), and
each part of a clear alone (private/plans/done/modular-clear-plan.md, section 4). Read on the configured install's
URB_Bar and CSmallScout_Roadhouse; they skip without them."""
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(TOOLS / 'upk'))
sys.path.insert(0, str(TOOLS / 'viewer'))
sys.path.insert(0, str(TOOLS / 'lab'))
import labpaths  # noqa: E402
import native_copy  # noqa: E402
import package_grow  # noqa: E402
import scene_metadata  # noqa: E402
import shell  # noqa: E402
from package import Package  # noqa: E402

BAR, NO_BAR = labpaths.install_map('URB_Bar')
ROADHOUSE, NO_ROADHOUSE = labpaths.install_map('CSmallScout_Roadhouse')
SLAUGHTERHOUSE, NO_SLAUGHTERHOUSE = labpaths.install_map('URB_SlaughterhouseA')
ALIEN_BASE, NO_ALIEN_BASE = labpaths.install_map('AlienBase01')
MELD, NO_MELD = labpaths.install_map('EWI_MeldTutorial')
TRAINYARD, NO_TRAINYARD = labpaths.install_map('URB_Trainyard')


def talk_plan(path):
    """The talk rule's plan of the map at `path`'s own level (tools/viewer/kismet_talk.py), with every level the
    install's records stream with it, as the Build reads it (build.Build.talk_plan): {events, keepSight} for
    clear_level, and the whole plan."""
    import installs
    import kismet_talk
    import maplist
    import mapsini
    import settings
    game = Path(path).parents[3]
    names = {s for line in maplist.records(installs.maps_text(game).replace('\r\n', '\n'))
             if (mapsini.field(line, 'Name') or '').casefold() == Path(path).stem.casefold()
             for s in mapsini.slot_streams(line)} | {'URB_Slaughterhouse_Stream'}
    folders = settings.cooked_folders(game)
    found = {n: next((f / (n + '.upk') for f in folders if (f / (n + '.upk')).is_file()), None) for n in names}
    own = kismet_talk.read_world(Path(path), found)[0][Path(path).stem]
    return dict(events=own['events'], keepSight=own['keepSight']), own


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class ClearedCursors(unittest.TestCase):
    """URB_Bar cleared and made 48 by 35 tiles and 9 levels: its own four cursor volumes out of the level's list, the
    donor's brought as three even storeys over the grid."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.report = shell.equip(BAR, cls.tmp.name, grid=(48, 35), levels=9, ground=False, clear=True)
        cls.p = Package(Path(cls.tmp.name) / Path(BAR).name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_maps_own_are_out_and_three_storeys_cover_the_grid(self):
        own = Package(BAR)
        before = sorted(own.name(i).rsplit('.', 1)[-1] for i in shell.actors(own, 'XComCursorVolume') if i in shell.listed(own))
        self.assertEqual(self.report['clearedCursors'], before)
        live = shell.listed(self.p)
        listed = [i for i in shell.actors(self.p, 'XComCursorVolume') if i in live]
        names = {self.p.name(i).rsplit('.', 1)[-1] for i in listed}
        self.assertFalse(names & set(before))
        grid = native_copy.level_grid(self.p)
        floors = sorted((self.p.effective(i, 'm_iFloorNumber'), scene_metadata.volume_bounds(self.p, i)) for i in listed)
        self.assertEqual([(round(b['min'][2] - grid['oz']), round(b['max'][2] - grid['oz'])) for _, b in floors],
                         [(0, 192), (192, 384), (384, 576)])
        for _, b in floors:
            self.assertTrue(b['min'][0] <= grid['ox'] + 0.01 and b['max'][0] >= grid['ox'] + 96 * 48 - 0.01)
            self.assertTrue(b['min'][1] <= grid['oy'] + 0.01 and b['max'][1] >= grid['oy'] + 96 * 35 - 0.01)
        self.assertEqual(self.report['resized']['planesLaid'], 0)


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class ClearLevel(unittest.TestCase):
    """clear_level on URB_Bar as it is: what it takes out, what it leaves, and its one rebuild volume."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.p = Package(BAR)
        g = package_grow.Grower(str(BAR))
        cls.report, cls.volume = native_copy.clear_level(g, cls.p)
        native_copy.add_to_level(g, cls.p, [cls.volume])
        out = Path(cls.tmp.name) / Path(BAR).name
        g.write(str(out))
        cls.q = Package(out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_what_goes_and_what_stays(self):
        out = self.report['out']
        for cls in ('XComBuildingVolume', 'XComFloorVolume', 'Emitter', 'DecalActor', 'PathBlockingVolume'):
            self.assertIn(cls, out)
        live = set(native_copy.level_actors(self.q))
        for i in range(1, len(self.q.exports) + 1):
            cls = self.q.cls(i)
            if i in live and self.q.exports[i - 1]['outer'] == self.q.by_name['TheWorld.PersistentLevel']:
                if cls in native_copy.CLEAR_OUT:
                    # only the landing's actors of those classes stay: its evac volume and its frame's prefab's
                    self.assertTrue(native_copy.landing_actor(self.q, i), self.q.name(i))
        # the sun and the sky light stay; the evac volume (a building volume of the landing's prefab) stays
        kept = self.report['kept']
        # the cursor volumes are the shell stage's (shell.py --clear)
        self.assertEqual(kept.get('XComCursorVolume'), 4)
        self.assertEqual(kept.get('DominantDirectionalLight'), 1)
        self.assertEqual(kept.get('SkyLight'), 1)
        evac = [i for i in live if i > 0 and self.q.cls(i) == 'XComBuildingVolume']
        self.assertEqual(len(evac), 1)
        self.assertTrue(native_copy.archetype_path(self.q, evac[0]).endswith('SoldierSpawns_DrpshipVol_Arc0'))
        self.assertIn('XComLevelActor_6', self.report['landing'])          # the drop zone's frame
        self.assertIn('XComLevelActor_138', self.report['landing'])        # the grounded Skyranger
        # its lights, dust and sound stay with it; the map's own ambient sounds go (18 November 2026)
        for name in ('Emitter_78', 'Emitter_0', 'AmbientSoundSimpleToggleable_0'):
            self.assertIn(name, self.report['landing'])
        self.assertEqual(out.get('AmbientSoundSimple'), 5)
        self.assertNotIn('AmbientSoundSimple', kept)
        print('\nclear_level on URB_Bar:', out, '\n  kept:', kept, '\n  odd:', {k: len(v) for k, v in self.report['odd'].items()})

    def test_one_rebuild_volume_over_the_whole_grid(self):
        grid = native_copy.level_grid(self.p)
        b = scene_metadata.volume_bounds(self.q, self.volume)
        self.assertEqual([round(v) for v in b['min'][:2] + b['max'][:2]],
                         [round(grid['ox']), round(grid['oy']), round(grid['ox'] + 96 * grid['nx']),
                          round(grid['oy'] + 96 * grid['ny'])])
        self.assertGreaterEqual(b['max'][2], grid['oz'] + 64 * grid['nz'] - 0.5)


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class ClearLevelKeepingOutside(unittest.TestCase):
    """clear_level on URB_Bar with the play area given (a clear that keeps the scenery outside it): the lights,
    emitters, decals and lens flares placed outside it stay in the list, those inside go, and volumes go wherever
    they stand."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.p = Package(BAR)
        grid = native_copy.level_grid(cls.p)
        cls.box = [grid['ox'], grid['oy'], grid['ox'] + 96 * grid['nx'], grid['oy'] + 96 * grid['ny']]
        g = package_grow.Grower(str(BAR))
        cls.report, volume = native_copy.clear_level(g, cls.p, parts={k: cls.box for k in native_copy.CLEAR_PARTS})
        native_copy.add_to_level(g, cls.p, [volume])
        out = Path(cls.tmp.name) / Path(BAR).name
        g.write(str(out))
        cls.q = Package(out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_what_stands_outside_stays(self):
        live, level = set(native_copy.level_actors(self.q)), self.q.by_name['TheWorld.PersistentLevel']
        was = set(native_copy.level_actors(self.p))
        x0, y0, x1, y1 = self.box
        stayed = {}
        for i in sorted(was):
            if i <= 0 or self.p.exports[i - 1]['outer'] != level or native_copy.landing_actor(self.p, i):
                continue
            cls = self.p.cls(i)
            if cls not in native_copy.CLEAR_OUT:
                continue
            x, y = self.p.own(i, 'Location', [0.0, 0.0, 0.0])[:2]
            beyond = x < x0 or x > x1 or y < y0 or y > y1
            self.assertEqual(i in live, beyond and cls in native_copy.KEEP_OUTSIDE, (self.p.name(i), cls, x, y))
            if i in live:
                stayed[cls] = stayed.get(cls, 0) + 1
        self.assertEqual(self.report['outside'], dict(sorted(stayed.items())))
        print('\nclear_level on URB_Bar, keeping what stands outside the grid:', self.report['outside'])



@unittest.skipUnless(ROADHOUSE and ROADHOUSE.exists(), NO_ROADHOUSE)
class ClearLevelTriggers(unittest.TestCase):
    """clear_level on CSmallScout_Roadhouse (F-159): its trigger volumes (eight water volumes, the UFO's entry and a
    hologram's touch triggers, three empty ones) and its sight point out of the level's list, the touch triggers' events
    switched off and the map's other events left; with keep_triggers they all stay."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.p = Package(ROADHOUSE)
        cls.built = {}
        for keep in (False, True):
            g = package_grow.Grower(str(ROADHOUSE))
            report, volume = native_copy.clear_level(
                g, cls.p, parts={k: None for k in native_copy.CLEAR_PARTS if not (keep and k == 'triggers')})
            native_copy.add_to_level(g, cls.p, [volume])
            out = Path(cls.tmp.name) / ('kept' if keep else 'taken') / Path(ROADHOUSE).name
            out.parent.mkdir()
            g.write(str(out))
            cls.built[keep] = (report, Package(out))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def placed(self, q, cls):
        level = q.by_name['TheWorld.PersistentLevel']
        return [i for i in range(1, len(q.exports) + 1) if q.cls(i) == cls and q.exports[i - 1]['outer'] == level]

    def events(self, q, volumes):
        return {q.name(i).rsplit('.', 1)[-1]: q.own(i, 'bEnabled')
                for i in range(1, len(q.exports) + 1) if q.cls(i).startswith('SeqEvent') and q.own(i, 'Originator') in volumes}

    def test_taken_out_with_their_events_off(self):
        report, q = self.built[False]
        live, volumes = set(native_copy.level_actors(q)), self.placed(q, 'TriggerVolume')
        self.assertEqual(report['out'].get('TriggerVolume'), 13)
        self.assertEqual(report['out'].get('XComSquadVisiblePoint'), 1)
        self.assertFalse(live & set(volumes + self.placed(q, 'XComSquadVisiblePoint')))
        # the two touch triggers' events, off; every other event of the map as it was
        events = self.events(q, set(volumes))
        self.assertEqual(sorted(events), report['eventsOff'])
        self.assertEqual(len(events), 2)
        self.assertTrue(all(v is False for v in events.values()), events)
        for i in range(1, len(self.p.exports) + 1):
            if self.p.cls(i).startswith('SeqEvent') and self.p.own(i, 'Originator') not in set(volumes):
                a, b = self.p.exports[i - 1], q.exports[i - 1]
                self.assertEqual(q.data[b['off']:b['off'] + b['size']], self.p.data[a['off']:a['off'] + a['size']], self.p.name(i))

    def test_kept_when_the_project_keeps_them(self):
        report, q = self.built[True]
        live = set(native_copy.level_actors(q))
        self.assertNotIn('TriggerVolume', report['out'])
        self.assertEqual((report['kept'].get('TriggerVolume'), report['kept'].get('XComSquadVisiblePoint')), (13, 1))
        self.assertEqual(report['eventsOff'], [])
        self.assertTrue(set(self.placed(q, 'TriggerVolume')) <= live)


class PartsAlone(unittest.TestCase):
    """clear_level with each part alone (the clear-by-parts plan, section 4) on URB_Bar and CSmallScout_Roadhouse: the
    part's classes out of the level's list (but the landing's), every other listed actor still listed, no export added
    without the pieces (their rebuild volume is the Pieces part's), and the parts together the whole clear."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.built = {}
        for path in (BAR, ROADHOUSE):
            if not (path and path.exists()):
                continue
            p = Package(path)
            for part in list(native_copy.CLEAR_PARTS) + [None]:
                g = package_grow.Grower(str(path))
                report, volume = native_copy.clear_level(g, p, parts=None if part is None else {part: None})
                if volume:
                    native_copy.add_to_level(g, p, [volume])
                out = Path(cls.tmp.name) / (part or 'all') / Path(path).name
                out.parent.mkdir(exist_ok=True)
                g.write(str(out))
                cls.built[path.stem, part] = (p, report, volume, Package(out))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_each_part_takes_its_classes_and_nothing_else(self):
        if not self.built:
            self.skipTest(NO_BAR)
        for (name, part), (p, report, volume, q) in sorted(self.built.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
            if part is None:
                continue
            with self.subTest(map=name, part=part):
                classes = set(native_copy.CLEAR_PARTS[part])
                self.assertEqual(report['parts'], [part])
                self.assertTrue(set(report['out']) <= classes, report['out'])
                level = p.by_name['TheWorld.PersistentLevel']
                was, live = set(native_copy.level_actors(p)), set(native_copy.level_actors(q))
                for i in was:
                    if i <= 0 or p.exports[i - 1]['outer'] != level:
                        continue
                    goes = p.cls(i) in classes and not native_copy.landing_actor(p, i)
                    self.assertEqual(i in live, not goes, (p.name(i), p.cls(i)))
                if part == 'pieces':
                    self.assertTrue(volume and 'rebuildVolume' in report and 'odd' in report)
                else:
                    self.assertIsNone(volume)
                    self.assertNotIn('rebuildVolume', report)
                    self.assertEqual(len(q.exports), len(p.exports))
                # only the triggers switch events off (Bar's two rats, Roadhouse's UFO entry and hologram)
                self.assertEqual(len(report['eventsOff']), 2 if part == 'triggers' else 0)

    def test_the_parts_together_are_the_whole_clear(self):
        if not self.built:
            self.skipTest(NO_BAR)
        for name in sorted({n for n, _ in self.built}):
            whole = self.built[name, None][1]
            taken = sorted(t for part in native_copy.CLEAR_PARTS for t in self.built[name, part][1]['taken'])
            self.assertEqual(taken, whole['taken'], name)
            self.assertEqual(sorted(e for part in native_copy.CLEAR_PARTS for e in self.built[name, part][1]['eventsOff']),
                             whole['eventsOff'], name)
            self.assertEqual(whole['parts'], list(native_copy.CLEAR_PARTS))


class CableSpan(unittest.TestCase):
    def test_only_a_wire_that_misses_the_whole_play_area_stays(self):
        box = [1, 2, 5, 4]
        for a, b, stays in [((0, 5), (6, 3), False), ((3, 1), (3, 6), False),
                            ((3, 2), (3, 2), False), ((-1, 0), (1, 2), False),
                            ((0, 3), (3, 7), True), ((2, 1), (6, 1), True), ((3, 7), (3, 7), True)]:
            with self.subTest(a=a, b=b):
                self.assertEqual(native_copy.cable_outside(a, b, box), stays)
                self.assertEqual(native_copy.cable_outside(b, a, box), stays)


@unittest.skipUnless(TRAINYARD and TRAINYARD.exists(), NO_TRAINYARD)
class ClearedCables(unittest.TestCase):
    """The editor never lists the wires strung between Trainyard's poles. Read the level slots after a clear."""
    @classmethod
    def setUpClass(cls):
        cls.p = Package(TRAINYARD)
        listed = native_copy.level_actors(cls.p)
        cls.wires = {i for i in listed if i > 0 and cls.p.cls(i) == 'XComCable'}
        cls.points = {i for i in listed if i > 0 and cls.p.cls(i) == 'XComCablePoint'}
        cls.ends = {i: {cls.p.own(i, key) for key in ('PointA', 'PointB')} for i in cls.wires}

    def clear(self, parts):
        g = package_grow.Grower(str(TRAINYARD))
        report, _ = native_copy.clear_level(g, self.p, parts=parts)
        data = g.export_data(self.p.by_name['TheWorld.PersistentLevel'])
        return report, set(native_copy.actor_list(self.p, data)[2])

    def test_pieces_take_the_wires_and_their_ends(self):
        self.assertTrue(self.wires and self.points)
        report, live = self.clear({'pieces': None})
        self.assertFalse(live & (self.wires | self.points))
        self.assertEqual(report['out']['XComCable'], len(self.wires))
        self.assertEqual(report['out']['XComCablePoint'], len(self.points))

    def test_effects_leave_the_wires_in_place(self):
        _, live = self.clear({'effects': None})
        self.assertLessEqual(self.wires | self.points, live)

    def test_keep_outside_tests_the_span_and_keeps_the_ends_of_surviving_cables(self):
        # A short strip across the south wires. The pivots and both ends are outside it.
        box = [1500, -1760, 2000, -1600]
        report, live = self.clear({'pieces': box})
        cut = self.wires - live
        self.assertTrue(cut and self.wires & live)
        for i, ends in self.ends.items():
            a, b = sorted(native_copy.placed_pose(self.p, k)[0][:2] for k in ends)
            crossing = a[0] > 1500 and min(a[1], b[1]) < -1760 and max(a[1], b[1]) > -1600
            self.assertEqual(i in cut, crossing, self.p.name(i))
            if i in cut:
                self.assertLess(native_copy.placed_pose(self.p, i)[0][1], box[1])
            else:
                self.assertLessEqual(ends, live)
        remaining = set().union(*(self.ends[i] for i in self.wires & live))
        self.assertEqual(self.points & live, remaining)
        self.assertEqual(report['outside']['XComCable'], len(self.wires & live))


@unittest.skipUnless(SLAUGHTERHOUSE and SLAUGHTERHOUSE.exists(), NO_SLAUGHTERHOUSE)
class ClearedLightsToTheRelight(unittest.TestCase):
    """KB-24 (F-166): the baked lights a clear of the lights takes out by class go to the relight as removed lights, so
    their light leaves the pieces that stay. URB_SlaughterhouseA's SpotLight_54 lights only its own channels (the
    editor can't edit it) and is baked into 237 pieces; its toggleable lights, lit live, and the glowing pieces' area
    lights (the Pieces part's) are none of them."""
    def test_the_clears_baked_lights_are_named_for_the_relight(self):
        import types
        p = Package(SLAUGHTERHOUSE)
        g = package_grow.Grower(str(SLAUGHTERHOUSE))
        report, volume = native_copy.clear_level(g, p, parts={'lights': None})
        self.assertIsNone(volume)
        gone = native_copy.cleared_lights(types.SimpleNamespace(cleared_record=report, p=p))
        self.assertIn('SpotLight_54', gone)
        self.assertTrue(set(gone) <= set(report['taken']), gone)
        for name in gone:
            self.assertNotIn('Toggleable', p.cls(p.by_name['TheWorld.PersistentLevel.' + name]), name)
        self.assertFalse([n for n in gone if n.startswith('GeneratedMeshAreaLight')])
        # nothing cleared, or a clear of another part: no light for the relight
        self.assertEqual(native_copy.cleared_lights(types.SimpleNamespace(cleared_record=None, p=p)), [])
        g = package_grow.Grower(str(SLAUGHTERHOUSE))
        report, _ = native_copy.clear_level(g, p, parts={'triggers': None})
        self.assertEqual(native_copy.cleared_lights(types.SimpleNamespace(cleared_record=report, p=p)), [])


class ClearLevelTalk(unittest.TestCase):
    """The talk rule on the map's own level (the fixes batch plan, C3; F-165): clear_level with the Build's plan takes
    the events that only speak (AlienBase01's closing line when the base is won) and keeps the sight points whose
    remote events start more than talk (the Meld tutorial's three); on Roadhouse it takes what it took before."""

    def clear(self, path, talk, parts=None):
        p = Package(path)
        g = package_grow.Grower(str(path))
        report, volume = native_copy.clear_level(g, p, parts=parts or {'triggers': None}, talk=talk)
        if volume:
            native_copy.add_to_level(g, p, [volume])
        out = Path(self.tmp.name) / ('%d' % len(list(Path(self.tmp.name).iterdir()))) / Path(path).name
        out.parent.mkdir()
        g.write(str(out))
        return p, report, Package(out)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    @unittest.skipUnless(ALIEN_BASE and ALIEN_BASE.exists(), NO_ALIEN_BASE)
    def test_an_alien_bases_closing_line_is_switched_off(self):
        talk, own = talk_plan(ALIEN_BASE)
        self.assertEqual((talk, own['voiceLines']), (dict(events=['Main_Sequence.SeqEvent_OnMissionVictory_0'], keepSight=[]), 1))
        p, report, q = self.clear(ALIEN_BASE, talk)
        self.assertEqual((report['talkOff'], report['sightKept']), (['SeqEvent_OnMissionVictory_0'], []))
        self.assertIn('SeqEvent_OnMissionVictory_0', report['eventsOff'])
        self.assertEqual(report['out'].get('XComSquadVisiblePoint'), 8)
        i = q.by_name['TheWorld.PersistentLevel.Main_Sequence.SeqEvent_OnMissionVictory_0']
        self.assertFalse(q.effective(i, 'bEnabled', True))
        # every other event of the map as it was, but the trigger volumes' (switched off with them)
        volumes = {j for j in range(1, len(p.exports) + 1) if p.cls(j) == 'TriggerVolume'}
        for j in range(1, len(p.exports) + 1):
            if p.cls(j).startswith('SeqEvent') and j != i and p.own(j, 'Originator') not in volumes:
                a, b = p.exports[j - 1], q.exports[j - 1]
                self.assertEqual(q.data[b['off']:b['off'] + b['size']], p.data[a['off']:a['off'] + a['size']], p.name(j))
        # the plan is the triggers part's: a clear of the lights alone switches nothing off
        _, report, _ = self.clear(ALIEN_BASE, talk, parts={'lights': None})
        self.assertEqual(report['eventsOff'], [])
        self.assertNotIn('talkOff', report)

    @unittest.skipUnless(MELD and MELD.exists(), NO_MELD)
    def test_the_meld_tutorials_sight_points_that_start_its_mission_stay(self):
        talk, _ = talk_plan(MELD)
        self.assertEqual(len(talk['keepSight']), 3)
        p, report, q = self.clear(MELD, talk)
        self.assertEqual(report['sightKept'], sorted(talk['keepSight']))
        self.assertNotIn('XComSquadVisiblePoint', report['out'])
        live = set(native_copy.level_actors(q))
        self.assertTrue({q.by_name['TheWorld.PersistentLevel.' + n] for n in talk['keepSight']} <= live)

    @unittest.skipUnless(ROADHOUSE and ROADHOUSE.exists(), NO_ROADHOUSE)
    def test_roadhouse_takes_what_it_took_before(self):
        talk, _ = talk_plan(ROADHOUSE)
        self.assertEqual(talk, dict(events=[], keepSight=[]))
        _, with_talk, _ = self.clear(ROADHOUSE, talk)
        _, without, _ = self.clear(ROADHOUSE, None)
        self.assertEqual((with_talk['taken'], with_talk['eventsOff']), (without['taken'], without['eventsOff']))
        self.assertEqual((with_talk['talkOff'], with_talk['sightKept']), ([], []))
        self.assertEqual(with_talk['out'].get('XComSquadVisiblePoint'), 1)

    @unittest.skipUnless(ALIEN_BASE and ALIEN_BASE.exists(), NO_ALIEN_BASE)
    def test_an_event_the_map_lacks_is_refused(self):
        with self.assertRaises(ValueError):
            native_copy.clear_level(package_grow.Grower(str(ALIEN_BASE)), Package(ALIEN_BASE), parts={'triggers': None},
                                    talk=dict(events=['Main_Sequence.SeqEvent_Nothing_9'], keepSight=[]))


if __name__ == '__main__':
    unittest.main()
