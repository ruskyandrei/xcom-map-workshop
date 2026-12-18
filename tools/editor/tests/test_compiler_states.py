"""The compiler and props built already broken (the broken props plan, S21, D2): a `state` on one of the map's props
where it stands goes into the pieceStates lane, a moved piece's or a copy's rides on its copy, a state the piece has
no look for is noted and left out, and what may behave otherwise in the game is warned of or noted."""
import copy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
import compiler  # noqa: E402
from compiler import compile_project, native_split  # noqa: E402
from editor_fixtures import PL, add, assembly_scene, document, noted, refused, scene, target, warned  # noqa: E402

WINDOW = 'XComDestructibleActor_4'
CAR = 'XComDestructibleActor_6'


def state(look, **extra):
    return dict(dict(look=look, blast=False, burns=False, remoteEvents=[]), **extra)


def broken_scene(version=52):
    """The compiler tests' small scene with export 52's looks: a window (broken glass when damaged, gone when
    destroyed) and a car (it burns when damaged, a wreck that blasts when destroyed), each with its mesh in `meshes`."""
    s = scene()
    s['exporterVersion'] = version
    s['meshes'].update(glass=dict(bounds=[0, 0, 50, 48, 48, 50, 100]), wreck=dict(bounds=[0, 0, 30, 60, 48, 30, 80]))
    for o in s['objects']:
        if o['actor'] == PL + WINDOW:
            o.update(archetype='ComKitWindows.Archetypes.ARC_ComKitWindow_StandardDoubleB',
                     destruction=dict(kind='prop', toughness='Toughness_GLASS', health=10, flags=['bFragile'], states=dict(
                         damaged=state('mesh', mesh='glass', materials=[], collisionOff=False), destroyed=state('gone'))))
        if o['actor'] == PL + CAR:
            o.update(archetype='VEH_SedanB.Prefab.PRE_SedanBFull.PRE_SedanBFull_Arc1',
                     destruction=dict(kind='prop', toughness='Toughness_SMALLCAR', health=500, flags=[], states=dict(
                         damaged=state(None, burns=True), destroyed=state('mesh', mesh='wreck', materials=[], blast=True,
                                                                         collisionOff=True))))
    return s


def compiled(overrides=(), added=(), s=None):
    spec, report = compile_project(document(overrides, added, schemaVersion=12), s or broken_scene())
    assert report['ok'], refused(report)
    return spec, report


def states_of(spec):
    return next((o['pieces'] for o in spec['objects'] if o.get('type') == 'pieceStates'), [])


def copy_of(spec):
    return next((o for o in spec['objects'] if o.get('type') == 'copy'), None)


class InPlace(unittest.TestCase):
    def test_a_window_built_damaged_where_it_stands(self):
        spec, report = compiled([dict(target=target(WINDOW), state='damaged')])
        self.assertEqual(states_of(spec), [dict(name=WINDOW, target=PL + WINDOW, state='damaged')])
        self.assertIsNone(copy_of(spec))
        self.assertIn('prop-broken', noted(report))
        note = next(n for n in report['notes'] if n['code'] == 'prop-broken')
        self.assertIn('built damaged', note['message'])
        self.assertIn('a hit later breaks it further', note['message'])
        # the native edit's lane, for the Build
        self.assertEqual(native_split(spec)[1]['pieceStates'], [dict(name=WINDOW, state='damaged')])

    def test_a_car_built_destroyed_loses_its_blast_and_fire(self):
        spec, report = compiled([dict(target=target(CAR), state='destroyed')])
        # (a car is built whole: its glass, its partner, broken out with it)
        self.assertEqual(states_of(spec), [dict(name=CAR, target=PL + CAR, state='destroyed'),
                                           dict(name='XComFracLevelActor_7', target=PL + 'XComFracLevelActor_7', state='destroyed')])
        note = next(n for n in report['notes'] if n['code'] == 'prop-broken' and n.get('family') is None)
        self.assertIn('collision off', note['message'])
        self.assertIn('without its blast, its fire', note['message'])

    def test_a_state_with_no_look_is_noted_and_left_out(self):
        # a window is gone when destroyed (Delete does that); a car has no damaged look; scenery has no states
        for name, which, words in ((WINDOW, 'destroyed', 'gone when destroyed: delete it'),
                                   (CAR, 'damaged', 'no damaged look'), ('XComLevelActor_1', 'damaged', 'no damaged look')):
            spec, report = compiled([dict(target=target(name), state=which)])
            self.assertEqual(states_of(spec), [], name)
            self.assertEqual(noted(report, 'state'), ['state-left-out'], name)
            self.assertIn(words, report['notes'][[n['code'] for n in report['notes']].index('state-left-out')]['message'])

    def test_an_export_before_the_looks_says_to_prepare_the_map_again(self):
        s = scene()
        s['exporterVersion'] = 51
        _, report = compiled([dict(target=target(WINDOW), state='damaged')], s=s)
        message = next(n['message'] for n in report['notes'] if n['code'] == 'state-left-out')
        self.assertIn('prepare the map again', message)

    def test_a_malformed_state_leaves_the_record_out(self):
        _, report = compile_project(document([dict(target=target(WINDOW), state='burning')], schemaVersion=12), broken_scene())
        self.assertEqual([d['code'] for d in report['leftOut']], ['malformed'])
        self.assertTrue(report['ok'])

    def test_a_deleted_piece_builds_no_state(self):
        spec, report = compiled([dict(target=target(WINDOW), state='damaged', deleted=True)])
        self.assertEqual(states_of(spec), [])
        self.assertIn('state-deleted', noted(report))
        self.assertIn(WINDOW, next(o for o in spec['objects'] if o.get('type') == 'hide')['alsoHide'])

    def test_with_flags_both_are_built_where_it_stands(self):
        spec, _ = compiled([dict(target=target(WINDOW), state='damaged', flags=dict(cover=False))])
        self.assertEqual(len(states_of(spec)), 1)

    def test_durability_and_the_starting_state_are_independent(self):
        spec, report = compiled([dict(target=target(WINDOW), state='damaged', durability='indestructible')],
                                [dict(add(WINDOW, 1, (96, -96, 0)), state='damaged', durability=15)])
        native = native_split(spec)[1]
        self.assertEqual(native['pieceStates'], [dict(name=WINDOW, state='damaged')])
        self.assertEqual(native['pieceDurability'], [dict(name=WINDOW, durability='indestructible')])
        copy, = native['copies']
        self.assertEqual((copy['state'], copy['durability']), ('damaged', 15))
        notes = [n['message'] for n in report['notes'] if n['code'] == 'prop-broken']
        self.assertNotIn('a hit later breaks it further', notes[0])
        self.assertIn('a hit later breaks it further', notes[1])


class OnCopies(unittest.TestCase):
    def test_a_moved_piece_carries_its_state_on_its_copy(self):
        spec, _ = compiled([dict(target=target(WINDOW), state='damaged', location=[0, -192, 0], rotation=[0, 0, 0])])
        self.assertEqual(states_of(spec), [])
        self.assertEqual(copy_of(spec)['states'], ['damaged'])
        (made,) = native_split(spec)[1]['copies']
        self.assertEqual(made['state'], 'damaged')

    def test_a_copy_carries_its_state_and_one_without_none(self):
        rec = dict(add(WINDOW, 1, (96, -96, 0)), state='damaged')
        spec, _ = compiled(added=[rec, add(WINDOW, 2, (192, -96, 0))])
        self.assertEqual(copy_of(spec)['states'], ['damaged', None])
        made = native_split(spec)[1]['copies']
        self.assertEqual([c.get('state') for c in made], ['damaged', None])

    def test_a_copy_with_a_state_it_has_no_look_for_is_built_whole(self):
        rec = dict(add(WINDOW, 1, (96, -96, 0)), state='destroyed')
        spec, report = compiled(added=[rec])
        self.assertNotIn('states', copy_of(spec))
        self.assertIn('state-left-out', noted(report))


class Said(unittest.TestCase):
    def test_a_remote_event_the_state_takes_away_is_warned_of(self):
        s = broken_scene()
        car = next(o for o in s['objects'] if o['actor'] == PL + CAR)
        car['destruction']['states']['damaged']['remoteEvents'] = ['CarOnFire']
        car['destruction']['states']['destroyed']['remoteEvents'] = ['CarGone']
        _, report = compiled([dict(target=target(CAR), state='destroyed')], s=s)
        self.assertEqual(warned(report, 'state'), ['state-remote-event'])
        message = next(w['message'] for w in report['warnings'] if w['code'] == 'state-remote-event')
        self.assertIn('CarGone, CarOnFire', message)
        # built damaged, only the damaged events go
        s2 = copy.deepcopy(s)
        window = next(o for o in s2['objects'] if o['actor'] == PL + WINDOW)
        window['destruction']['states']['destroyed']['remoteEvents'] = ['GlassGone']
        _, report = compiled([dict(target=target(WINDOW), state='damaged')], s=s2)
        self.assertEqual(warned(report, 'state'), [])

    def test_a_piece_the_maps_kismet_names_is_warned_of_where_it_stands(self):
        s = broken_scene()
        next(o for o in s['objects'] if o['actor'] == PL + WINDOW)['referencedBy'] = ['SeqVar_Object_3']
        _, report = compiled([dict(target=target(WINDOW), state='damaged')], s=s)
        self.assertIn('mission-linked', warned(report))

    def test_a_long_war_patch_that_adds_events_to_its_archetype_is_noted(self):
        s = broken_scene()
        s['streams'] = dict(patch_bar=dict(kind='lwr', destructionArchetypes=['PRE_SedanBFull_Arc1', 'ARC_Other']),
                            URB_Bar_Stream=dict(kind='mission'))
        _, report = compiled([dict(target=target(CAR), state='destroyed')], s=s)
        message = next(n['message'] for n in report['notes'] if n['code'] == 'state-patch-events')
        self.assertIn('patch_bar', message)
        _, report = compiled([dict(target=target(WINDOW), state='damaged')], s=s)
        self.assertNotIn('state-patch-events', noted(report))


class Floors(unittest.TestCase):
    def test_a_piece_built_with_its_collision_off_gives_no_floor_where_it_stands(self):
        doc = document([dict(target=target(CAR), state='destroyed'), dict(target=target(WINDOW), state='damaged')],
                       schemaVersion=12)
        c = compiler.Compiler(copy.deepcopy(doc), broken_scene())
        c.run()
        self.assertEqual(c.state_edits.floor_off, {PL + CAR})
        self.assertEqual(len(c.state_edits.stale), 2)


SEDAN = ['XComDestructibleActor_24', 'XComFracLevelActor_25', 'XComDestructibleActor_26']    # body, glass, light bar
VAN = ['XComDestructibleActor_30', 'XComFracLevelActor_31', 'XComLevelActor_32', 'XComLevelActor_33']


def vehicles_scene():
    """The compiler tests' assembly scene with export 52's looks: the car's body a wreck that blasts when destroyed,
    its light bar gone; the van's body a wreck (its glass and its two scenery parts have no states)."""
    s = assembly_scene()
    s['exporterVersion'] = 52
    s['meshes'].update(wreck=dict(bounds=[0, 0, 30, 60, 48, 30, 80]))
    looks = {SEDAN[0]: dict(damaged=state(None, burns=True), destroyed=state('mesh', mesh='wreck', materials=[], blast=True)),
             SEDAN[2]: dict(destroyed=state('gone')),
             VAN[0]: dict(destroyed=state('mesh', mesh='wreck', materials=[]))}
    for o in s['objects']:
        name = o['actor'][len(PL):]
        if name in looks:
            o['destruction'] = dict(kind='prop', toughness='Toughness_SMALLCAR', health=500, flags=[], states=looks[name])
    return s


def moved(s, names, tiles):
    """Overrides moving the scene's pieces `names` by whole tiles (dx, dy), unturned."""
    src = {o['actor']: o for o in s['objects'] if o['layer'] == 'base'}
    return [dict(target=target(n), location=[src[PL + n]['location'][0] + 96 * tiles[0],
                                             src[PL + n]['location'][1] + 96 * tiles[1], src[PL + n]['location'][2]],
                 rotation=list(src[PL + n]['rotation'])) for n in names]


class Vehicles(unittest.TestCase):
    """A car or van takes its state whole (the plan's decision 6): every part by its own looks, its gone parts taken
    out, its glass broken out, its core whole (S22's rules)."""
    def compile(self, overrides=(), added=()):
        spec, report = compile_project(document(overrides, added, schemaVersion=12), vehicles_scene())
        self.assertTrue(report['ok'], refused(report))
        self.assertEqual(warned(report, 'assembly-'), [])
        return spec, report, native_split(spec)[1]

    def test_a_car_built_destroyed_where_it_stands(self):
        spec, report, native = self.compile([dict(target=target(SEDAN[0]), state='destroyed')])
        self.assertEqual(states_of(spec), [dict(name=SEDAN[0], target=PL + SEDAN[0], state='destroyed'),
                                           dict(name=SEDAN[1], target=PL + SEDAN[1], state='destroyed')])
        self.assertEqual([h['name'] for h in native['hides']], [SEDAN[2]])        # its light bar taken out
        note = next(n['message'] for n in report['notes'] if n['code'] == 'prop-broken' and n.get('family') == 'car')
        self.assertIn('its glass broken out', note)
        self.assertIn('XComDestructibleActor_26 taken out', note)
        # a van: its body a wreck, its glass broken out, its scenery as it is
        spec, report, native = self.compile([dict(target=target(VAN[0]), state='destroyed')])
        self.assertEqual([e['name'] for e in states_of(spec)], VAN[:2])
        self.assertEqual(native['hides'], [])

    def test_a_car_moved_and_built_destroyed_moves_as_a_car_of_the_parts_it_keeps(self):
        s = vehicles_scene()
        records = moved(s, SEDAN, (2, 0))
        records[0]['state'] = 'destroyed'
        spec, report, native = self.compile(records)
        (move,) = report['assemblies']
        self.assertEqual(move['members'], ['move:' + SEDAN[0], 'move:' + SEDAN[1]])
        self.assertEqual(sorted((c['actor'], c.get('state')) for c in native['copies']),
                         [(SEDAN[0], 'destroyed'), (SEDAN[1], 'destroyed')])
        self.assertEqual(sorted(h['name'] for h in native['hides']), sorted(SEDAN))     # (the light bar deleted where it stood)

    def test_a_copy_of_a_car_built_destroyed_leaves_its_gone_parts_out(self):
        s = vehicles_scene()
        src = {o['actor']: o for o in s['objects'] if o['layer'] == 'base'}
        copies = [dict(add(n, 10 + k, (src[PL + n]['location'][0], src[PL + n]['location'][1] + 192, 0),
                           tuple(src[PL + n]['rotation']))) for k, n in enumerate(SEDAN)]
        copies[0]['state'] = 'destroyed'
        spec, report, native = self.compile(added=copies)
        (move,) = report['assemblies']
        self.assertEqual(move['members'], sorted([SEDAN[0] + '_copy10', SEDAN[1] + '_copy11']))
        self.assertEqual(sorted((c['label'], c.get('state')) for c in native['copies']),
                         [(SEDAN[0] + '_copy10', 'destroyed'), (SEDAN[1] + '_copy11', 'destroyed')])
        # a copy of the car with no state is the whole car
        spec, report, native = self.compile(added=[dict(c, actor=c['actor'].replace('_copy', '_copy2')) for c in copies[1:]]
                                            + [{k: v for k, v in dict(copies[0], actor=copies[0]['actor'].replace('_copy', '_copy2')).items() if k != 'state'}])
        self.assertEqual(len(native['copies']), 3)
        self.assertFalse(any(c.get('state') for c in native['copies']))


if __name__ == '__main__':
    unittest.main()
