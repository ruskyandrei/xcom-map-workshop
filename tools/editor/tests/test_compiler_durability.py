"""Durability reaches the native edit on just the selected actors, including made pieces cut into several actors."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import Mock

from editor_fixtures import DONOR_SHA, PL, add, assembly_scene, document, left_out, made, noted, part, scene, target
from compiler import compile_project, native_split
from piece_durability import default_durability, supports_durability, valid_durability

PROP = 'XComDestructibleActor_4'
DOOR = 'XComInteractiveLevelActor_21'
WALL = 'XComFracLevelActor_11'
BLASTS = [dict(at=[100, 100, 193], radius=96)]


def exported():
    s = assembly_scene()
    for obj in s['objects']:
        if obj['actorClass'] in ('XComDestructibleActor', 'XComCollectible', 'XComInteractiveLevelActor'):
            obj['destruction'] = dict(kind='prop', health=45, toughness='Wood', flags=[])
        elif obj['actorClass'] == 'XComFracLevelActor':
            obj['destruction'] = dict(kind='fracture', health=80, toughness='Brick', flags=[])
    return s


class Durability(unittest.TestCase):
    def compile(self, overrides=(), added=(), source=None, library=None):
        doc = document(overrides, added, schemaVersion=22)
        before = deepcopy(doc)
        spec, report = compile_project(doc, source or exported(), library=library)
        self.assertEqual(left_out(report), [], report)
        self.assertEqual(doc, before)
        patch, native = native_split(spec)
        self.assertEqual(patch['objects'], [])
        self.assertNotIn('unknown-field', noted(report))
        return native, report

    def test_defaults_match_the_panel(self):
        for case in json.loads(Path(__file__).with_name('durability_cases.json').read_text(encoding='utf-8')):
            with self.subTest(case['name']):
                args = case['piece'], case.get('generated')
                self.assertEqual(supports_durability(*args), case['supported'])
                self.assertEqual(default_durability(*args), case['default'])

    def test_only_the_selected_original_changes(self):
        changes = [dict(target=target(DOOR), durability='indestructible'),
                   dict(target=target(PROP), durability=1, location=[0, -96, 0]),
                   dict(target=target(WALL), durability=2147483647)]
        native, _ = self.compile(changes)
        self.assertEqual((native['copies'], native['hides'], native['breakOriginals']), ([], [], []))
        self.assertEqual(native['pieceDurability'], [
            dict(name=PROP, durability=1), dict(name=WALL, durability=2147483647),
            dict(name=DOOR, durability='indestructible')])
        self.assertEqual(self.compile(changes[::-1])[0], native)

    def test_default_and_deleted_pieces_have_no_override(self):
        native, report = self.compile([dict(target=target(PROP), durability=32, deleted=True)],
                                      [add(PROP, 1, (0, 0, 0))])
        self.assertNotIn('pieceDurability', native)
        self.assertNotIn('durability', native['copies'][0])
        self.assertIn('durability-deleted', noted(report))
        self.assertEqual(native['hides'][0]['name'], PROP)

    def test_original_and_copies_can_all_differ(self):
        native, _ = self.compile([dict(target=target(PROP), durability=10)],
                                 [dict(add(PROP, 1, (0, 0, 0)), durability=41),
                                  add(PROP, 2, (96, 0, 0)),
                                  dict(add(PROP, 3, (192, 0, 0)), durability='indestructible')])
        self.assertEqual(native['pieceDurability'], [dict(name=PROP, durability=10)])
        self.assertEqual([c.get('durability') for c in native['copies']], [41, None, 'indestructible'])

    def test_moved_and_sized_pieces_change_only_on_the_copy(self):
        s = exported()
        next(o for o in s['objects'] if o['actor'] == PL + DOOR)['componentTransform'][0][3] = 10
        native, _ = self.compile([dict(target=target(DOOR), location=[576, 144, 16], durability=30),
                                  dict(target=target(PROP), sizeBy=[2, 1, 1], durability='indestructible')], source=s)
        self.assertNotIn('pieceDurability', native)
        self.assertEqual({c['actor']: c['durability'] for c in native['copies']}, {PROP: 'indestructible', DOOR: 30})
        self.assertEqual({h['name'] for h in native['hides']}, {PROP, DOOR})

    def test_copies_from_another_map_use_their_own_donor(self):
        src = part(PROP, cls='XComDestructibleActor', package='Donor', destruction=dict(kind='prop', health=3))
        record = dict(source=dict(package='Donor', level='base', actor=PROP, sha256=DONOR_SHA),
                      objects=[src], meshes=scene()['meshes'])
        library = Mock()
        library.record.return_value = (record, dict(actorClass=src['actorClass'], placeable=True))
        rec = dict(add(PROP, 1, (96, 0, 0)), durability=52)
        rec['from']['package'] = 'Donor'
        native, _ = self.compile(added=[rec], source=scene(), library=library)
        copy, = native['copies']
        self.assertEqual((copy['durability'], copy['donor']), (52, dict(package='Donor', sha256=DONOR_SHA)))

    def test_breaking_a_piece_at_build_time_keeps_its_battle_durability(self):
        s = exported()
        next(o for o in s['objects'] if o['actor'] == PL + WALL)['keepsPieces'] = True
        native, report = self.compile([dict(target=target(WALL), blasts=BLASTS, durability=90)],
                                      [dict(add(WALL, 1, (96, -900, 0)), blasts=BLASTS, breaksFurther=True,
                                            durability='indestructible')], source=s)
        self.assertEqual(native['pieceDurability'], [dict(name=WALL, durability=90)])
        self.assertEqual(native['pieceBlasts'], [dict(name=WALL, blasts=BLASTS)])
        copy, = native['copies']
        self.assertEqual((copy['blasts'], copy['durability']), (BLASTS, 'indestructible'))
        notes = [n['message'] for n in report['notes'] if n['code'] == 'map-broken']
        self.assertIn('90 health', notes[0])
        self.assertIn('indestructible', notes[1])

    def test_break_together_skips_indestructible_pieces_and_keeps_other_links(self):
        wall = dict(kind='fracWall', version=1, wall=dict(x0=0, x1=30 * 96, openings=[], seed=4))
        pieces = [dict(add(PROP, 1, (0, 0, 0)), durability='indestructible'),
                  dict(add(PROP, 2, (96, 0, 0)), durability=50), add(PROP, 3, (192, 0, 0)),
                  dict(made(wall, serial=4), durability='indestructible')]
        group = dict(id='group', breakTogether=True,
                     members=[target(PROP)] + [dict(added=p['actor']) for p in pieces])
        doc = document([dict(target=target(PROP), durability='indestructible')], pieces, groups=[group], schemaVersion=22)
        spec, report = compile_project(doc, exported())
        self.assertEqual(left_out(report), [])
        native = native_split(spec)[1]
        self.assertEqual(native['breakOriginals'], [])
        self.assertEqual([c.get('breakGroup') for c in native['copies']], [None, 1, 1, None, None])
        self.assertFalse(any('wallGroup' in c for c in native['copies']))
        self.assertEqual(noted(report, 'group'), ['group-indestructible'] * 3)
        self.assertEqual(report['groups'][0]['notBreakable'], [PROP, PROP + '_copy1', WALL + '_copy4'])

    def test_durability_reaches_every_piece_of_a_split_wall_or_floor(self):
        wall = dict(kind='fracWall', version=1, wall=dict(x0=0, x1=30 * 96, openings=[], seed=4))
        slab = dict(kind='fracSlab', version=1, slab=dict(x0=0, x1=30 * 96, y0=0, y1=192, holes=[], seed=4),
                    blasts=BLASTS)
        for generated in (wall, slab, dict(slab, breaksInBattle=True)):
            for value in (70, 'indestructible'):
                with self.subTest(generated=generated, durability=value):
                    native, report = self.compile(added=[dict(made(generated), durability=value)])
                    self.assertEqual([c['durability'] for c in native['copies']], [value, value])
                    self.assertFalse(any('durability' in c['generated'] for c in native['copies']))
                    split = next(n['message'] for n in report['notes'] if n['code'] == 'made-split')
                    self.assertEqual('a break passes' in split, value == 70, split)
                    if generated['kind'] == 'fracSlab':
                        note = next(n['message'] for n in report['notes'] if n['code'] == 'made-broken')
                        self.assertIn('70 health' if value == 70 else 'indestructible', note)

    def test_malformed_overrides_and_copies_leave_the_other_pieces_alone(self):
        for value in (None, True, False, 0, -1, 2147483648, 1.5, '5', 'default', [], {}):
            with self.subTest(value=value):
                self.assertFalse(valid_durability(value))
                spec, report = compile_project(document([dict(target=target(PROP), durability=value)],
                                                        [dict(add(PROP, 1, (0, 0, 0)), durability=value),
                                                         add(PROP, 2, (96, 0, 0))]), exported())
                self.assertEqual(left_out(report), ['durability', 'durability'])
                native = native_split(spec)[1]
                self.assertNotIn('pieceDurability', native)
                self.assertEqual([c['label'] for c in native['copies']], [PROP + '_copy2'])

    def test_unsupported_pieces_and_records_are_named_and_left_out(self):
        changes = [dict(target=target(name), durability=18) for name in
                   ('XComLevelActor_1', 'XComCollectible_10', 'XComLadder_20')]
        added = [dict(add('XComLevelActor_1', 1, (0, 0, 0)), durability=22,
                      generated=dict(kind='ground', version=1, ground=dict(shape='patch', x0=0, x1=96, y0=0, y1=96))),
                 dict(actor='Climb', template=dict(kind='ladder', version=1), ladder=dict(type='lift', height=192),
                      location=[48, 48, 0], rotation=[0, 16384, 0], durability=80)]
        spec, report = compile_project(document(changes, added), exported())
        self.assertEqual(left_out(report), ['durability-kind'] * 5)
        self.assertEqual(spec['objects'], [])
