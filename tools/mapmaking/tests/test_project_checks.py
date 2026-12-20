"""The checks of a saved project's document (project_checks.py), on made-up maps written with the generator's own
document helpers: for each part a sound case and a broken one, the coverage counts, a part that fails to run, and
the command's report kept in its run. No game install is read."""
import io
import json
import sys
import unittest
from unittest import mock

import checks_fixtures as fx
import mapmaking_fixtures as mfx
from command_results import Result
import map_runs
import mapmaker
import project_checks as pc


def check(d, parts=pc.PARTS, sources=True, **more):
    """The check's result on a Doc's document."""
    result = Result('check project', 'made')
    document = d.document()
    pc.check_document(result, document, d.scene, d.sources.kept if sources else None, d.tags, None, parts=parts, **more)
    return result


def codes(result, level=None):
    return [f['code'] for f in result.findings if level is None or f['level'] == level]


def trailer(lift=0, shift=0, size=None, position=(62, 0, 98)):
    """Two individual sources copied as a truck side and its roof. Only a narrow strip supports the roof."""
    side = fx.source('side', 'XComLevelActor_71', box=[-6, 6, -96, 96, 0, 120])
    roof = fx.source('roof', 'XComLevelActor_72', box=[-70, 70, -96, 96, 0, 32])
    side['parts'][0]['loc'] = [0, 0, 0]
    roof['parts'][0]['loc'] = list(position)
    d = fx.doc(sources=fx.Sources([side, roof]))
    fx.ground(d, d.sources)
    d.like('side', 400, 400, 3 + lift, flags={'cover': False})
    d.like('roof', 400 + shift, 400, 3 + lift, extra={'sizeBy': size} if size else None)
    return d


class Overlaps(unittest.TestCase):
    def test_parts_in_their_original_positions_relative_to_each_other(self):
        parts = ('overlaps', 'support')
        r = check(trailer(), parts)
        self.assertEqual(codes(r, 'error'), [])
        # (the roof rests on the side along the whole of its edge: held, as a top on a wall along one side is (F-981);
        # until then a strip that narrow left it to judge, and moved off its source's place it floated)
        self.assertEqual(codes(r, 'judge'), ['overlap-source'])
        self.assertIn('floats', codes(check(trailer(lift=100), parts), 'error'))
        for d in (trailer(shift=1), trailer(size=[1.1, 1, 1])):
            self.assertIn('overlap', codes(check(d, parts), 'error'))
            self.assertNotIn('floats', codes(check(d, parts), 'error'))

    def test_original_panel_gap_and_wall_bracket(self):
        for position in [(62, 0, 132), (76, 0, 82)]:
            r = check(trailer(position=position), ('support',))
            self.assertIn('support-source', codes(r, 'judge'))
            self.assertFalse(codes(r, 'error'))
            for changes in (dict(shift=1), dict(lift=100), dict(size=[1.05, 1, 1])):
                self.assertIn('floats', codes(check(trailer(position=position, **changes), ('support',)), 'error'))
        self.assertIn('floats', codes(check(trailer(position=(62, 0, 133)), ('support',)), 'error'))

    def test_two_crates_on_one_tile(self):
        d = fx.doc()
        d.at_tile('crate', 3, 3)
        d.at_tile('crate', 3, 3)
        r = check(d, ('overlaps',))
        self.assertEqual(codes(r, 'error'), ['overlap'])
        self.assertIn('stand in one place', r.findings[0]['message'])
        self.assertEqual(r.findings[0]['where'], [3.5, 3.5, 0.0])

    def test_crates_side_by_side(self):
        d = fx.doc()
        d.at_tile('crate', 3, 3)
        d.at_tile('crate', 4, 3)
        r = check(d, ('overlaps',))
        self.assertEqual(codes(r), [])
        self.assertEqual(r.data['coverage']['overlaps'], dict(solid=2, base=0, overlapping=0))

    def test_a_crate_in_a_wall(self):
        d = fx.doc()
        d.wall(d.sources.wall, d.x(2), d.y(5), 0, 0, 4 * fx.TILE)
        d.at_tile('crate', 3, 4.5)             # its middle on the wall's line
        r = check(d, ('overlaps',))
        self.assertEqual(codes(r, 'error'), ['overlap'])
        self.assertIn('stands in', r.findings[0]['message'])
        d = fx.doc()
        d.wall(d.sources.wall, d.x(2), d.y(5), 0, 0, 4 * fx.TILE)
        d.at_tile('crate', 3, 3.92)            # against it, its box 3 short of the wall's face
        self.assertEqual(codes(check(d, ('overlaps',))), [])

    def test_a_group_is_left_to_itself(self):
        d = fx.doc()
        a = d.at_tile('crate', 3, 3)
        b = d.at_tile('crate', 3, 3)
        d.group(a + b, together=True)           # (a plant in its planter stands in it)
        self.assertEqual(codes(check(d, ('overlaps',))), [])

    def test_against_the_base_maps_piece(self):
        scene = fx.scene([dict(actor='XComDestructibleActor_9', cls='XComDestructibleActor', size=(90, 90, 60), at=(624, 624, 0))])
        d = fx.doc(scene)
        d.at_tile('crate', 6, 6)
        r = check(d, ('overlaps',))
        self.assertEqual(codes(r, 'error'), ['overlap'])
        self.assertIn('the map\'s XComDestructibleActor_9', r.findings[0]['message'])
        # deleted by the project: gone
        d = fx.doc(scene, overrides=[{'target': {'package': 'MadeMap', 'level': 'base', 'actor': fx.P + 'XComDestructibleActor_9'},
                                      'deleted': True}])
        d.at_tile('crate', 6, 6)
        self.assertEqual(codes(check(d, ('overlaps',))), [])


class Support(unittest.TestCase):
    def test_on_the_ground_and_in_the_air(self):
        d = fx.doc()
        fx.ground(d, d.sources)
        d.at_tile('crate', 3, 3)
        d.at_tile('crate', 5, 3, z=80, tag='floating crate')
        r = check(d, ('support',))
        self.assertEqual(codes(r, 'error'), ['floats'])
        self.assertIn('floating crate', r.findings[0]['message'])
        self.assertIn('77 units', r.findings[0]['message'])
        self.assertEqual(r.data['coverage']['support'], dict(standing=2, floating=1, pastedFloating=0))

    def test_a_pasted_piece_stands_as_its_prefab_has_it(self):
        # (a game building's crates on a floor of the building's own, which no box here stands for: to judge)
        d = fx.doc()
        fx.ground(d, d.sources)
        [crate] = d.at_tile('crate', 5, 3, z=80, tag='boxcar crate')
        r = check(d, ('support',), pasted={crate: 'Freight Car'})
        self.assertEqual((codes(r, 'error'), codes(r, 'judge')), ([], ['floats-pasted']))
        self.assertIn('as its prefab Freight Car has it', r.findings[0]['message'])
        self.assertIn('check build --prefab "Freight Car"', r.findings[0]['message'])
        self.assertEqual(r.data['coverage']['support'], dict(standing=1, floating=0, pastedFloating=1))

    def test_nothing_under_it_at_all(self):
        d = fx.doc()
        d.at_tile('crate', 3, 3)
        r = check(d, ('support',))
        self.assertEqual(codes(r, 'error'), ['floats'])
        self.assertIn('nothing under it', r.findings[0]['message'])

    def test_a_stack_and_a_picture_on_a_wall(self):
        d = fx.doc()
        fx.ground(d, d.sources)
        d.at_tile('tall crate', 3, 3)
        d.at_tile('crate', 3, 3, z=130)                 # on the tall crate
        d.wall(d.sources.wall, d.x(2), d.y(6), 0, 0, 4 * fx.TILE)
        d.piece('picture', d.x(3) + 48, d.y(6) + 12, 120)   # hung on the wall's face, 120 up
        self.assertEqual(codes(check(d, ('support',))), [])

    def test_the_base_maps_own_floor_holds(self):
        d = fx.doc(fx.scene(floors=[((3, 3, 0), (336, 336, 0.0), 'TheWorld.PersistentLevel.Terrain_0')]))
        d.at_tile('crate', 3, 3)
        self.assertEqual(codes(check(d, ('support',))), [])


class Doors(unittest.TestCase):
    def shed(self, d):
        d.wall(d.sources.wall, d.x(2), d.y(5), 0, 0, 6 * fx.TILE, openings=[dict(x0=192, x1=288, z0=0, z1=200)])

    def test_a_crate_before_the_door(self):
        d = fx.doc()
        self.shed(d)
        d.at_tile('crate', 4, 4, tag='crate before the door')
        r = check(d, ('doors',))
        self.assertEqual(codes(r, 'error'), ['door-blocked'])
        self.assertIn('crate before the door', r.findings[0]['message'])

    def test_a_free_door(self):
        d = fx.doc()
        self.shed(d)
        d.at_tile('crate', 4, 3)        # two tiles out
        d.at_tile('crate', 5, 4)        # beside the door's tile
        r = check(d, ('doors',))
        self.assertEqual(codes(r), [])
        self.assertEqual(r.data['coverage']['doors'], dict(doorways=1, blocked=0))


class Grid(unittest.TestCase):
    def test_on_its_tile_and_off_it(self):
        d = fx.doc()
        d.at_tile('crate', 3, 3)
        d.at_tile('crate', 6.4, 3, tag='off')
        d.at_tile('rock', 9, 3, deg=20, tag='turned')
        r = check(d, ('grid',), key='made')
        self.assertEqual(codes(r), ['off-grid', 'off-grid'])
        off, turned = r.findings
        self.assertEqual(off['off'], [38.4, 0.0])
        self.assertIn('mapmaker patch to-grid made', off['message'])
        self.assertEqual(turned['turn'], 20.0)
        self.assertEqual([f['level'] for f in r.findings], ['judge', 'judge'])     # a hint, never an error
        self.assertEqual(r.data['coverage']['grid'], dict(judged=3, offGrid=2))

    def test_what_is_not_judged(self):
        d = fx.doc()
        d.at_tile('picture', 3.4, 3, flags=None)            # 60 high: judged, thin on a tile line
        d.at_tile('crate', 6.4, 3, flags={'cover': False})  # its cover off
        r = check(d, ('grid',))
        self.assertEqual(r.data['coverage']['grid']['judged'], 1)

    def test_fits(self):
        self.assertEqual(pc.fits(90), [1])
        self.assertEqual(pc.fits(8), [0])
        self.assertEqual(pc.fits(135), [1, 2])


class Blocks(unittest.TestCase):
    def test_on_the_lines_and_off(self):
        d = fx.doc()
        d.cover('low', d.x(3), d.y(3), 0, 96, 96, [0, 64])
        d.cover('high', d.x(6) + 20, d.y(3) + 13, 0, 96, 192, [0, 128], tag='off the lines')
        r = check(d, ('blocks',))
        self.assertEqual(codes(r, 'error'), ['block-off-grid'])
        self.assertEqual(r.findings[0]['off'], [20.0, 20.0, 13.0, 13.0])
        self.assertIn('off the lines', r.findings[0]['message'])

    def test_turned(self):
        d = fx.doc()
        actor = d.cover('low', d.x(3), d.y(3), 0, 96, 96, [0, 64])
        next(a for a in d.added if a['actor'] == actor)['rotation'] = [0, 1000, 0]
        r = check(d, ('blocks',))
        self.assertEqual(codes(r, 'error'), ['block-off-grid'])
        self.assertIn('turned', r.findings[0]['message'])


class Breakables(unittest.TestCase):
    def test_grouped_with_its_piece(self):
        d = fx.doc()
        crate = d.at_tile('crate', 3, 3)
        d.cover('low', d.x(3), d.y(3), 0, 96, 96, [0, 64], on=crate)
        r = check(d, ('breakables',))
        self.assertEqual(codes(r), [])
        self.assertEqual(r.data['coverage']['breakables']['grouped'], 1)

    def test_not_grouped(self):
        d = fx.doc()
        d.at_tile('crate', 3, 3, tag='loose crate')
        d.cover('low', d.x(3), d.y(3), 0, 96, 96, [0, 64])
        r = check(d, ('breakables',))
        self.assertEqual(codes(r, 'error'), ['block-not-grouped'])
        self.assertIn('in no group', r.findings[0]['message'])

    def test_in_a_larger_group(self):
        d = fx.doc()
        crate = d.at_tile('crate', 3, 3)
        other = d.at_tile('crate', 5, 5)
        block = d.cover('low', d.x(3), d.y(3), 0, 96, 96, [0, 64])
        d.group(crate + other + [block], together=True)
        r = check(d, ('breakables',))
        self.assertEqual(codes(r, 'error'), ['block-not-grouped'])
        self.assertIn('holds 3 members', r.findings[0]['message'])

    def test_over_what_cannot_break(self):
        d = fx.doc()
        d.at_tile('rock', 3, 3)
        d.cover('high', d.x(3), d.y(3), 0, 96, 96, [0, 128])
        r = check(d, ('breakables',))
        self.assertEqual(codes(r), [])
        self.assertEqual(r.data['coverage']['breakables']['free'], 1)

    def test_over_the_base_maps_breakable_piece(self):
        scene = fx.scene([dict(actor='XComDestructibleActor_9', cls='XComDestructibleActor', size=(90, 90, 60), at=(336, 336, 0))])
        d = fx.doc(scene)
        d.cover('low', d.x(3), d.y(3), 0, 96, 96, [0, 64])
        self.assertEqual(codes(check(d, ('breakables',)), 'error'), ['block-not-grouped'])
        d = fx.doc(scene)
        block = d.cover('low', d.x(3), d.y(3), 0, 96, 96, [0, 64])
        d.group([block], together=True, extra=[{'package': 'MadeMap', 'level': 'base', 'actor': fx.P + 'XComDestructibleActor_9'}])
        self.assertEqual(codes(check(d, ('breakables',))), [])


class Groups(unittest.TestCase):
    def test_what_a_group_is_for(self):
        d = fx.doc()
        crate = d.at_tile('crate', 3, 3)
        d.cover('low', d.x(3), d.y(3), 0, 96, 96, [0, 64], on=crate)            # a block with its piece
        zone = [a for i in (6, 7, 8) for a in d.at_tile('crate', i, 6, tag='yard crate')]
        d.group(zone)                                                         # a group by zone
        r = check(d, ('groups',))
        self.assertEqual(codes(r), ['group'])
        self.assertIn('a group of 3 (yard crate x3)', r.findings[0]['message'])
        self.assertEqual(r.data['coverage']['groups'], dict(groups=2, pair=1, prefab=0, light=0, ladder=0, load=0, site=0, other=1))

    def test_one_thing_at_one_place_stays_out(self):
        # the skill's rule: a post with its light, a load on its pallet, a pod with its own site, a ladder with what it
        # climbs are each one thing; a zone and a row of lights are not
        d = fx.doc()
        [post] = d.at_tile('rock', 3, 3, tag='light post')
        d.group([post, d.light(d.x(3) + 48, d.y(3) + 48, 400, (255, 200, 150), 2, 600)])
        [pallet] = d.at_tile('crate', 6, 3, tag='pallet')
        [load] = d.at_tile('crate', 6, 3, z=60, tag='load')
        d.group([pallet, load], together=True)
        site = d.at_tile('tall crate', 10, 3, tag='fog pod') + d.at_tile('crate', 11, 3, tag='rubble')
        site += [d.effect('MadeMap', 'Emitter_3', d.x(10), d.y(3), 0, tag='vapour'), d.light(d.x(10), d.y(3), 170, (90, 255, 130), 1, 320)]
        d.group(site)
        [roof] = d.at_tile('tall crate', 3, 9, tag='shed')
        d.group([roof, d.ladder(d.x(3), d.y(10), 0, 130)])
        far = [d.light(d.x(i), d.y(12), 300, (255, 255, 255), 1, 400) for i in (1, 7, 13)]
        [lamp] = d.at_tile('rock', 1, 12)
        d.group([lamp] + far)                                                   # a row of lights along an edge
        r = check(d, ('groups',))
        self.assertEqual(codes(r), ['group'])
        self.assertEqual(r.data['coverage']['groups'], dict(groups=5, pair=0, prefab=0, light=1, ladder=1, load=1, site=1, other=1))
        # a load group of what does not break together is no load
        d = fx.doc()
        d.group(d.at_tile('crate', 6, 3) + d.at_tile('crate', 6, 3, z=60))
        self.assertEqual(codes(check(d, ('groups',))), ['group'])

    def test_a_pasted_prefab(self):
        d = fx.doc()
        a = d.at_tile('crate', 3, 3) + d.at_tile('crate', 4, 3)
        gid = d.group(a)
        next(g for g in d.groups if g['id'] == gid)['prefab'] = {'id': 'p1', 'name': 'Shed', 'revision': 2}
        self.assertEqual(codes(check(d, ('groups',))), [])


class Faces(unittest.TestCase):
    @staticmethod
    def materials(mesh, side, w):
        return ('Plaster',) if side == 'A' else ('Brick',)

    def room(self, flip=False):
        """A room of four walls drawn round it the one way: each face A inside."""
        d = fx.doc()
        n = 4 * fx.TILE
        for x, y, deg in ((0, 0, 0), (n, 0, 90), (n, n, 180), (0, n, 270)):
            sides = {'A': 'B', 'B': 'A'} if flip and deg == 180 else None
            d.wall(d.sources.wall, d.x(2) + x, d.y(2) + y, 0, deg, n, sides=sides)
        result = Result('check project', 'made')
        coverage = pc.check_faces(result, d.document(), [0, 0, 0], materials=self.materials)
        return result, coverage

    def test_one_material_round_the_room_and_outside(self):
        result, coverage = self.room()
        self.assertEqual(codes(result), [])
        self.assertEqual(coverage, dict(walls=4, faces=8, odd=0))

    def test_a_face_turned_the_wrong_way(self):
        result, coverage = self.room(flip=True)
        self.assertEqual(codes(result), ['wall-face', 'wall-face'])
        self.assertTrue(any('Brick' in f['message'] and 'the room at' in f['message'] for f in result.findings))
        self.assertTrue(any('Plaster' in f['message'] and 'the outside' in f['message'] for f in result.findings))

    def test_materials_from_pictures_are_told_apart_by_their_ids(self):
        """A face naming a dado band and a limewash surface beside faces in the limewash alone: the finding names each
        material from pictures by its id (the closing map's walls), never three alike."""
        d = fx.doc()
        lime, dado = dict(asset='limewash', revision=1), dict(asset='blue-dado', revision=1)
        n = 4 * fx.TILE
        d.wall(d.sources.wall, d.x(2), d.y(2), 0, 0, n, materials={'A': lime, 'A.band': dado, 'B': lime})
        d.wall(d.sources.wall, d.x(2), d.y(4), 0, 0, n, materials={'A': lime, 'B': lime})
        d.wall(d.sources.wall, d.x(2), d.y(6), 0, 0, n, materials={'A': lime, 'B': lime})
        result = Result('check project', 'made')
        pc.check_faces(result, d.document(), [0, 0, 0], materials=self.materials)
        self.assertEqual(codes(result), ['wall-face'])
        words = result.findings[0]['message']
        self.assertIn('blue-dado (from pictures)+limewash (from pictures)', words)
        self.assertIn('whose commonest is limewash (from pictures)', words)
        self.assertEqual(pc.picture_words({'material': {'game': 'X.Y.Z'}}), 'a material from pictures')


class Leftovers(unittest.TestCase):
    OBJECTS = [dict(actor='XComLevelActor_7', size=(90, 90, 60), at=(336, 336, 0)),
               dict(actor='XComLevelActor_8', size=(90, 90, 60), at=(624, 336, 0)),
               dict(actor='XComLevelActor_9', size=(90, 90, 60), at=(5000, 336, 0)),          # past the grid
               dict(actor='XComLevelActor_10', size=(200, 200, 10), at=(1000, 1000, 0))]      # the landing's frame

    def test_what_the_clear_left(self):
        scene = fx.scene(self.OBJECTS, landings=[{'actors': [{'role': 'frame', 'path': fx.P + 'XComLevelActor_10'}]}])
        d = fx.doc(scene, overrides=[{'target': {'actor': fx.P + 'XComLevelActor_8'}, 'deleted': True}])
        r = check(d, ('leftovers',))
        self.assertEqual(codes(r), ['base-left'])
        self.assertIn('XComLevelActor_7', r.findings[0]['message'])
        self.assertEqual(r.findings[0]['level'], 'warning')

    def test_a_project_not_cleared(self):
        d = fx.doc(fx.scene(self.OBJECTS), cleared=None)
        r = check(d, ('leftovers',))
        self.assertEqual(codes(r, 'skipped'), ['leftovers'])


class Runs(unittest.TestCase):
    def test_a_part_that_fails_is_an_error(self):
        d = fx.doc()
        d.at_tile('crate', 3, 3)
        with mock.patch.object(pc, 'check_support', side_effect=RuntimeError('boom')):
            err, real = io.StringIO(), sys.stderr
            sys.stderr = err
            try:
                r = check(d, ('overlaps', 'support'))
            finally:
                sys.stderr = real
        self.assertEqual(codes(r, 'error'), ['part-failed'])
        self.assertIn('support', r.findings[0]['message'])
        self.assertIsNone(r.data['coverage']['support'])
        self.assertEqual(r.outcome(), 'failed')

    def test_pieces_with_no_box_are_counted(self):
        d = fx.doc()
        d.at_tile('crate', 3, 3)
        unknown = fx.source('unknown', 'XComDestructibleActor_77', package='OtherMap')
        d.at_tile(unknown, 5, 5)         # placed, but not among the map's kept sources
        r = check(d)
        self.assertIn('no-box', codes(r, 'skipped'))
        pieces = r.data['coverage']['pieces']
        self.assertEqual((pieces['added'], pieces['boxed'], pieces['notBoxed']), (2, 1, {'OtherMap': 1}))

    def test_a_made_wall_and_cover_block_have_their_own_boxes(self):
        d = fx.doc()
        wall = d.wall(d.sources.wall, d.x(2), d.y(5), 0, 90, 4 * fx.TILE)
        block = d.cover('low', d.x(3), d.y(3), 0, 96, 192, [-12, 84])
        pieces = pc.Pieces(d.document(), d.scene, d.sources.kept)
        by = {p['actor']: p['box'] for p in pieces.items}
        self.assertEqual([round(v, 3) for v in by[wall]], [184.0, 200.0, 480.0, 864.0, -16.0, 256.0])
        self.assertEqual(by[block], [288.0, 384.0, 288.0, 480.0, -12.0, 84.0])


class Command(mfx.Computer):
    def test_the_report_is_kept_and_noted_on_the_run(self):
        ws = self.workspace()
        d = trailer(position=(62, 0, 132))      # (its roof 12 over the side, as in its source map: support-source)
        d.at_tile('crate', 3, 3)
        d.at_tile('crate', 3, 3)
        document = d.document()
        folder = map_runs.MapFolder(ws, 'made')
        folder.write_record(id=document['id'], name='Made Yard', map='MadeMap')
        run = folder.new_run().keep_project(document, json.dumps(document).encode('utf-8'))

        class Saved:
            def __init__(self, ws_, key, client=None):
                self.ws, self.folder, self.run, self.document = ws_, folder, run, document
                self.scene, self.sources, self.tags, self.tags_from, self.boxes = d.scene, d.sources.kept, d.tags, run.name, None
                self.pasted, self.sha256 = {}, run.record['project']['sha256']
        out, real = io.StringIO(), sys.stdout
        with mock.patch.object(pc, 'SavedProject', Saved), mock.patch.object(pc, 'donor_scenes', lambda ws_: None):
            sys.stdout = out
            try:
                code = mapmaker.main(['check', 'project', 'made', '--workspace', str(ws.root), '--json'])
            finally:
                sys.stdout = real
        answer = json.loads(out.getvalue())
        self.assertEqual((code, answer['status'], answer['command']), (1, 'failed', 'check project'))
        self.assertEqual([f['code'] for f in answer['findings'] if f['level'] == 'error'], ['overlap'])
        self.assertIn('5 pieces, 5 boxed', answer['summary'])
        self.assertIn('support-source', [f['code'] for f in answer['findings']])
        report = run.path('project-check-report.json')
        self.assertTrue(report.is_file())
        self.assertEqual(map_runs.read_json(run.file)['checks']['project']['status'], 'failed')
        self.assertEqual(json.loads(report.read_text(encoding='utf-8'))['counts'], {'error': 1, 'judge': 1})
        self.assertEqual(answer['data']['inspected'], dict(run=run.name, revision=None, sha256=run.record['project']['sha256'], current=True))

    def test_incomplete_generation_is_bound_to_the_save(self):
        import study_fixtures as sf
        ws = self.workspace()
        sf.write_scene(ws.cache)
        doc = sf.cleared_project(ws)
        folder = map_runs.map_of(ws, 'study')
        digest = map_runs.sha256(map_runs.saved_file(ws, None, doc['id'])[1])
        for complete, sha, expected in [(False, digest, True), (True, digest, False), (False, 'old', False)]:
            folder.write_record(generated=dict(run='trial', complete=complete, sha256=sha))
            _, answer, _ = sf.run_main('check', 'project', 'study', '--workspace', ws.root)
            self.assertEqual('generation-incomplete' in [f['code'] for f in answer['findings']], expected, answer)

    def test_help_says_each_part(self):
        text = mapmaker.parser()._subparsers._group_actions[0].choices['check']._subparsers._group_actions[0].choices['project'].format_help()
        for part in pc.PARTS:
            self.assertIn(part, text)


if __name__ == '__main__':
    unittest.main()
