"""Invisible ladders in a project (ladder_edits.py; the invisible ladder plan, stage L2): the record checked, its climb
worked out with the ladder copies' (floor_edits.ladder_ends, given its height + 32), the spec's `ladders` object and
the native edit's `hiddenLadders` lane, and the warnings a ladder copy gets."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from editor_fixtures import PL, assembly_scene, document  # noqa: E402,F401
import compiler  # noqa: E402
from compiler import compile_project  # noqa: E402


def ladder(serial, at=(528.0, 0.0, 16.0), yaw=0, kind='pipe', height=384.0, **more):
    """An invisible ladder's added record, as the page saves it."""
    rec = {'id': '00000000-0000-4000-8000-%012d' % serial, 'actor': PL + 'InvisibleLadder_copy%d' % serial,
           'template': dict(kind='ladder', version=1), 'ladder': dict(type=kind, height=height),
           'location': list(at), 'rotation': [0, yaw, 0]}
    rec.update(more)
    return rec


def floor(serial, at, size=(192.0, 192.0)):
    """An invisible floor (a cover block of type floor), its top at `at`."""
    return {'id': '00000000-0000-4000-8000-%012d' % serial, 'actor': PL + 'InvisibleFloor_copy%d' % serial,
            'template': dict(kind='cover', version=2), 'cover': dict(type='floor', size=list(size)),
            'location': list(at), 'rotation': [0, 0, 0]}


def ladders_of(spec):
    return [l for o in spec['objects'] if o.get('type') == 'ladders' for l in o['ladders']]


def warned(report, code):
    return [w for w in report['warnings'] if w['code'] == code]


class Climbs(unittest.TestCase):
    def test_a_ladder_from_the_ground_to_the_roofs(self):
        """The fixture's grid is Bar's: floor on every ground tile, roofs six storeys up to x tile 40. A drain pipe
        384 high at Bar's ground (16) reaches the roof: the game reads its height as 400, its top point 424 up."""
        spec, report = compile_project(document(added=[ladder(1)]), assembly_scene())
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(warned(report, 'ladder-climb'), [])
        [l] = ladders_of(spec)
        self.assertEqual(l, dict(name='InvisibleLadder_copy1', type='pipe', version=1, location=[528.0, 0.0, 16.0],
                                 rotation=[0, 0, 0], height=384.0, climb=6,
                                 ends=dict(foot=[34, 20, 0], top=[35, 20, 6])))
        # the native edit's lane, for the Build
        _, native = compiler.native_split(compiler.stream_only(spec))
        self.assertEqual(native['hiddenLadders'], [l])
        [entity] = [e for e in report['entities'] if e['entity'].endswith('InvisibleLadder_copy1')]
        self.assertEqual((entity['kind'], entity['actorClass'], entity['ladder']), ('add', 'XComLadder',
                                                                                  dict(type='pipe', height=384.0)))
        self.assertEqual(entity['newBox'][4:], [16.0, 16.0 + 384 + 30])

    def test_its_ends_are_the_ladder_copies_rule_with_32_more(self):
        # a height of 368: the game's 400, its top point 424 up, in the roof's own level
        spec, _ = compile_project(document(added=[ladder(1, height=368.0)]), assembly_scene())
        self.assertEqual(ladders_of(spec)[0]['ends'], dict(foot=[34, 20, 0], top=[35, 20, 6]))
        # 336: its top point 392 over the ground (16), in the roof's level by the 32; by 16 alone it would be 376, in
        # level 5 with no floor there or under it, and no climb
        spec, report = compile_project(document(added=[ladder(1, height=336.0)]), assembly_scene())
        self.assertEqual(warned(report, 'ladder-climb'), [])
        self.assertEqual(ladders_of(spec)[0]['ends'], dict(foot=[34, 20, 0], top=[35, 20, 6]))
        # 320: its top point 360 up, in level 5, with the roof (6) over it: no floor there or under it
        spec, report = compile_project(document(added=[ladder(1, height=320.0)]), assembly_scene())
        [w] = warned(report, 'ladder-climb')
        self.assertEqual(w['ends']['top'], [35, 20, 5])
        self.assertEqual(ladders_of(spec)[0]['ends'], None)
        # 432: its top point 472 up, in level 7: the roof under it is the linked top (a ladder over a parapet)
        spec, _ = compile_project(document(added=[ladder(1, height=432.0)]), assembly_scene())
        self.assertEqual(ladders_of(spec)[0]['ends'], dict(foot=[34, 20, 0], top=[35, 20, 6]))
        self.assertEqual(ladders_of(spec)[0]['climb'], 6)

    def test_with_no_floor_at_its_top_it_is_warned_of_and_built_with_no_climb(self):
        """Past x tile 40 the roofs end: warned of (ladder-climb), and built all the same (warn, don't block)."""
        spec, report = compile_project(document(added=[ladder(1, at=(1300.0, 0.0, 16.0))]), assembly_scene())
        self.assertTrue(report['ok'], report['errors'])
        [w] = warned(report, 'ladder-climb')
        self.assertIn('top tile', w['message'])
        [l] = ladders_of(spec)
        self.assertEqual((l['ends'], l['climb']), (None, None))

    def test_onto_an_invisible_floor_of_the_project(self):
        """Its top on a floor the project adds: it climbs, warned that it does so if the game makes that floor."""
        at = (1300.0, 0.0, 16.0)
        # its top tile (43, 20, 3) with a ladder 192 high: an invisible floor whose top is at level 3 over it
        s = assembly_scene()
        ox, oy = s['tileGrid']['origin'][:2]
        plate = floor(2, (ox + 96 * 43, oy + 96 * 20, 192.0 + 4))
        spec, report = compile_project(document(added=[ladder(1, at=at, height=192.0), plate]), s)
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(warned(report, 'ladder-climb'), [])
        self.assertEqual(len(warned(report, 'ladder-new-floor')), 1)
        self.assertEqual(ladders_of(spec)[0]['ends'], dict(foot=[42, 20, 0], top=[43, 20, 3]))
        self.assertEqual(ladders_of(spec)[0]['climb'], 3)
        # listed before the floor or after it: its climb is checked once every piece is known
        spec, _ = compile_project(document(added=[plate, ladder(1, at=at, height=192.0)]), s)
        self.assertEqual(ladders_of(spec)[0]['ends'], dict(foot=[42, 20, 0], top=[43, 20, 3]))

    def test_turned_its_ends_turn_with_it(self):
        # facing -Y (a quarter turn back): its top a tile toward -Y
        spec, _ = compile_project(document(added=[ladder(1, yaw=-16384)]), assembly_scene())
        self.assertEqual(ladders_of(spec)[0]['ends'], dict(foot=[34, 20, 0], top=[34, 19, 6]))
        self.assertEqual(ladders_of(spec)[0]['rotation'], [0, -16384, 0])


class Records(unittest.TestCase):
    def test_the_three_types(self):
        added = [ladder(1, kind='ladder'), ladder(2, kind='pipe', at=(528.0, 192.0, 16.0)),
                 ladder(3, kind='lift', at=(528.0, 384.0, 16.0))]
        spec, report = compile_project(document(added=added), assembly_scene())
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual([l['type'] for l in ladders_of(spec)], ['ladder', 'pipe', 'lift'])

    def test_malformed_records_are_errors(self):
        bad = [ladder(1, kind='rope'), ladder(1, height=0), ladder(1, height=-64), ladder(1, height='64'),
               ladder(1, height=True), ladder(1, height=float('inf')), ladder(1, height=99999.0),
               ladder(1, ladder=dict(type='pipe')), ladder(1, ladder=dict(type='pipe', height=64, loops=3)),
               ladder(1, ladder='pipe'), ladder(1, template=dict(kind='ladder', version=2)),
               ladder(1, template=dict(kind='ladder')), ladder(1, template=dict(kind='ladder', version=True)),
               ladder(1, **{'from': dict(package='URB_Bar', level='base', actor=PL + 'XComLadder_20')}),
               ladder(1, cover=dict(type='floor', size=[96, 96])), ladder(1, flags=dict(cover='off')),
               ladder(1, sizeBy=[1, 1, 2]), ladder(1, location=[0, 0]),
               # a height that tidies to nothing (to a thousandth, as the record keeps it), a version that is no
               # integer (the Build's factory takes 1, not 1.0), a state, blasts or numbers of a made piece
               ladder(1, height=0.0004), ladder(1, template=dict(kind='ladder', version=1.0)),
               ladder(1, state='destroyed'), ladder(1, blasts=[]), ladder(1, generated=dict(kind='wall'))]
        for rec in bad:
            with self.subTest(rec={k: rec[k] for k in rec if k not in ('id', 'actor')}):
                spec, report = compile_project(document(added=[rec]), assembly_scene())
                self.assertTrue(report['errors'] or not report['ok'] or report['leftOut'], report)
                self.assertEqual(ladders_of(spec) if spec else [], [])

    def test_ladder_values_on_another_record_are_an_error(self):
        rec = {'id': '00000000-0000-4000-8000-000000000001', 'actor': PL + 'Thing_copy1',
               'ladder': dict(type='pipe', height=64), 'location': [0, 0, 0], 'rotation': [0, 0, 0],
               'from': dict(package='URB_Bar', level='base', actor=PL + 'XComLevelActor_1'),
               'components': [PL + 'XComLevelActor_1.StaticMeshComponent_0']}
        _, report = compile_project(document(added=[rec]), assembly_scene())
        # (a record the compiler can't read is left out, the Build going on with the rest)
        refused = report['errors'] + report['leftOut']
        self.assertTrue(any('invisible ladder values' in e['message'] for e in refused), refused)

    def test_a_tilted_one_is_built_upright(self):
        spec, report = compile_project(document(added=[ladder(1, rotation=[1200, 0, -300])]), assembly_scene())
        self.assertTrue(report['ok'], report['errors'])
        self.assertIn('ladder-upright', [n['code'] for n in report['notes']])
        self.assertEqual(ladders_of(spec)[0]['rotation'], [0, 0, 0])

    def test_one_under_a_storey_is_warned_of(self):
        spec, report = compile_project(document(added=[ladder(1, height=40.0)]), assembly_scene())
        self.assertTrue(report['ok'], report['errors'])
        [w] = warned(report, 'ladder-short')
        self.assertEqual(len(ladders_of(spec)), 1)
        # the game reads 72, under the 80 its up or down test needs: it plays the climb the wrong way
        self.assertIn('wrong way', w['message'])
        # 60: the game reads 92, so the way is right, but the climb may join tiles of one level
        _, report = compile_project(document(added=[ladder(1, height=60.0)]), assembly_scene())
        [w] = warned(report, 'ladder-short')
        self.assertIn('its own level', w['message'])
        self.assertNotIn('wrong way', w['message'])

    def test_in_a_group_that_breaks_together_it_stays(self):
        """An invisible ladder is no destructible (plan D7): in a group with Break together on, it moves with the group
        and stays, noted as an invisible floor is, never called not built."""
        a, b = ladder(1), ladder(2, at=(528.0, 192.0, 16.0))
        groups = [dict(id='g1', members=[dict(added=a['actor']), dict(added=b['actor'])], locked=True,
                       breakTogether=True)]
        spec, report = compile_project(document(added=[a, b], groups=groups), assembly_scene())
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(len(ladders_of(spec)), 2)
        self.assertEqual(warned(report, 'group-member'), [])
        notes = [n for n in report['notes'] if n['code'] == 'group-unbreakable']
        self.assertTrue(any('InvisibleLadder_copy1' in n['message'] for n in notes), notes)

    def test_on_floor_data_with_no_floor_tiles_it_climbs_the_projects_floors(self):
        """An export whose floor data holds no floor tile (a map cleared to nothing): the floors the project adds still
        give the climb its ends."""
        s = assembly_scene()
        s['tactical'] = dict(s.get('tactical') or {}, floorTiles=[])
        ox, oy = s['tileGrid']['origin'][:2]
        foot = floor(2, (ox + 96 * 41, oy + 96 * 19, 16.0 + 2))
        top = floor(3, (ox + 96 * 43, oy + 96 * 19, 192.0 + 16 + 4))
        spec, report = compile_project(document(added=[ladder(1, at=(1300.0, 0.0, 16.0), height=192.0), foot, top]), s)
        self.assertTrue(report['ok'], report['errors'])
        self.assertNotIn('no floor data', ' '.join(w['message'] for w in warned(report, 'ladder-climb')))
        self.assertEqual(ladders_of(spec)[0]['ends'], dict(foot=[42, 20, 0], top=[43, 20, 3]))

    def test_none_makes_no_lane(self):
        spec, report = compile_project(document(), assembly_scene())
        self.assertEqual(ladders_of(spec), [])
        _, native = compiler.native_split(compiler.stream_only(spec))
        self.assertNotIn('hiddenLadders', native)


if __name__ == '__main__':
    unittest.main()
