"""The cover audit of a built map, the cover plan and a tile's reasons (cover_checks.py), on made-up builds whose tiles
the game's own tile build works out: a piece on its tiles and off them, a high block that reads low, a copy that
collides with nothing, the lists of blocks, and the command's refusals of a missing or replaced build. No game install
is read here; test_play_checks_map.py's real-map tests read one."""
import io
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

import checks_fixtures as fx
import mapmaking_fixtures as mfx
import spine_fixtures as sf
from command_results import Result
import cover_checks as cc
import map_runs
import mapmaker
import project_checks as pc

P = fx.P


class WorkspaceGame(unittest.TestCase):
    def test_private_build_reads_class_defaults_from_the_workspace_game(self):
        import settings
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            game = Path(root)
            cooked = settings.game_cooked(game)
            cooked.mkdir(parents=True)
            ws = mock.Mock()
            ws.settings.return_value = dict(game=game)
            with mock.patch('package.Package') as package, mock.patch('tile_world.World') as world, \
                    mock.patch('diagonal_keep.Loaded') as loaded:
                cc.Built('Scratch.upk', ws=ws)
                world.assert_called_once_with(package.return_value, scripts=cooked)
                loaded.assert_called_once_with(package.return_value, world=world.return_value)


def made(place, broken=None, more=()):
    """(document, Built, Doc) of a yard: made ground, what `place(d)` lays, each copy and block built as its record
    says; `broken(build, document)` may build some of them otherwise first (returning the actors it built). `more`:
    sources besides the fixtures' own."""
    d = fx.doc(sources=fx.Sources(more))
    fx.ground(d, d.sources)
    place(d)
    document = d.document()
    b = fx.Build()
    b.ground()
    done = set(broken(b, document) or ()) if broken else set()
    sources = {s['parts'][0]['actor']: (s['box'], s['parts'][0]['cls']) for s in d.sources.kept['sources'].values()}
    for a in document['added']:
        if a['actor'] in done:
            continue
        kind = pc.kind_of(a)
        if kind == 'copy':
            box, cls = sources[a['from']['actor']]
            b.crate(a, box=box, cls=cls)
        elif kind == 'cover':
            b.block(a)
    built = cc.Built(loaded=b.bake(), poses=b.poses)
    return document, built, d


def audit(document, built, d):
    result = Result('check cover', 'made')
    cc.check_cover(result, built, document, d.scene, d.sources.kept, d.tags)
    return result


def codes(result, level=None):
    return [f['code'] for f in result.findings if level is None or f['level'] == level]


class TheRule(unittest.TestCase):
    def test_a_crate_on_its_tile_gives_cover_on_every_side(self):
        document, built, d = made(lambda d: d.at_tile('crate', 5, 5))
        r = audit(document, built, d)
        self.assertEqual(codes(r, 'error'), [])
        rule = r.data['coverage']['rule']
        self.assertEqual((rule['judged'], rule['blocks'], rule['sideTiles'], rule['lacking']), (1, 0, 4, 0))

    def test_a_crate_off_its_tile_loses_a_side(self):
        document, built, d = made(lambda d: d.at_tile('crate', 5.45, 5, tag='off its tile'))
        r = audit(document, built, d)
        self.assertEqual(codes(r, 'error'), ['side-no-cover'])
        self.assertIn('off its tile', r.findings[0]['message'])
        self.assertIn('location outside the tile', r.findings[0]['message'])

    def test_a_high_block_whose_side_reads_low(self):
        def place(d):
            d.at_tile('rock', 5, 5)
            d.cover('high', d.x(5), d.y(5), 0, 96, 96, [0, 128], tag='high block')

        def broken(b, document):
            block = next(a for a in document['added'] if pc.kind_of(a) == 'cover')
            x, y, z = block['location']
            b.box('Block', 'XComDestructibleActor', [x, y, z], [x + 96, y + 96, z + 60], at=block['location'])     # 60 high
            return [block['actor']]
        document, built, d = made(place, broken)
        r = audit(document, built, d)
        self.assertIn('side-no-cover', codes(r, 'error'))
        self.assertTrue(any('low cover beside a high block' in f['message'] for f in r.findings))
        document, built, d = made(place)
        self.assertEqual(codes(audit(document, built, d), 'error'), [])

    def test_a_copy_that_colliding_with_nothing_is_to_judge(self):
        def broken(b, document):
            crate = next(a for a in document['added'] if pc.kind_of(a) == 'copy')
            pc_ = b.crate(crate, box=fx.CRATE)
            pc_.box_solids, pc_.line_solids, pc_.engine_box, pc_.engine_line, pc_.occupancy = [], [], [], [], []
            return [crate['actor']]
        document, built, d = made(lambda d: d.at_tile('crate', 5, 5, tag='ghost crate'), broken)
        r = audit(document, built, d)
        self.assertEqual(codes(r, 'judge'), ['no-collision'])
        self.assertIn('ghost crate', r.findings[0]['message'])

        def blocked(d):
            crate = d.at_tile('crate', 5, 5, tag='ghost crate')
            d.cover('low', d.x(5), d.y(5), 0, 96, 96, [0, 64], on=crate)
        document, built, d = made(blocked, broken)
        r = audit(document, built, d)
        self.assertEqual(codes(r, 'judge'), [])
        self.assertEqual(codes(r, 'error'), [])
        self.assertEqual(r.data['coverage']['rule']['blocks'], 1)

    def test_a_piece_past_the_grid_is_passed_over(self):
        # (a fence just past an edge marks it: the edge's tiles beside it are not the fence's to cover)
        def past(d):
            d.piece('picture', d.x(5), d.y(0) - 10, 0, tag='edge fence')       # wholly past the low-y edge
            d.at_tile('crate', 5, 5)
        document, built, d = made(past)
        r = audit(document, built, d)
        self.assertEqual(codes(r, 'error'), [])
        rule = r.data['coverage']['rule']
        self.assertEqual((rule['judged'], rule['passedOver']), (1, {'past the grid': 1}))
        # one that reaches over the edge is judged as before
        document, built, d = made(lambda d: d.piece('picture', d.x(5), d.y(0) + 2, 0, tag='edge fence'))
        self.assertEqual(audit(document, built, d).data['coverage']['rule']['judged'], 1)

        # scenery past the grid that collides with nothing is not listed for a look either
        def ghost(b, document):
            fence = next(a for a in document['added'] if pc.kind_of(a) == 'copy')
            pc_ = b.crate(fence, box=[-40, 40, -4, 4, 0, 60])
            pc_.box_solids, pc_.line_solids, pc_.engine_box, pc_.engine_line, pc_.occupancy = [], [], [], [], []
            return [fence['actor']]
        document, built, d = made(lambda d: d.piece('picture', d.x(5), d.y(0) - 10, 0, tag='edge fence'), ghost)
        r = audit(document, built, d)
        self.assertEqual(codes(r, 'judge'), [])
        self.assertEqual(r.data['coverage']['rule']['passedOver'], {'past the grid': 1})

    def test_an_assembly_is_judged_as_one_thing(self):
        # a car of two parts, each a crate on its own tile, one map prefab: judged once, by the two parts' collision
        car = fx.source('car', 'XComDestructibleActor_7', box=[-45, 141, -45, 45, 0, 60])
        door = dict(car['parts'][0], actor=P + 'XComDestructibleActor_8', component=P + 'XComDestructibleActor_8.StaticMeshComponent_0',
                    loc=[96.0, 0.0, 0.0])
        car['parts'].append(door)
        for part in car['parts']:
            part['prefab'] = P + 'PrefabInstance_3'

        def parts(b, document):
            copies = [a for a in document['added'] if a.get('prefab')]
            for a in copies:
                b.crate(a, box=fx.CRATE)
            return [a['actor'] for a in copies]
        document, built, d = made(lambda d: d.piece('car', d.x(5) + 48, d.y(5) + 48, 0, tag='parked car'), parts, more=[car])
        self.assertEqual(len({a['prefab'] for a in document['added'] if a.get('prefab')}), 1)
        r = audit(document, built, d)
        rule = r.data['coverage']['rule']
        self.assertEqual(codes(r, 'error'), [])
        self.assertEqual((rule['judged'], rule['sideTiles'], rule['passedOver']), (1, 6, {}))
        # the part that stands off its tile takes a side of the whole car
        document, built, d = made(lambda d: d.piece('car', d.x(5) + 48 + 0.45 * 96, d.y(5) + 48, 0, tag='parked car'), parts, more=[car])
        r = audit(document, built, d)
        [error] = [f for f in r.findings if f['code'] == 'side-no-cover']
        self.assertIn('(parked car) with its 1 other part(s)', error['message'])
        # an assembly whose cover is switched off is passed over whole
        document, built, d = made(lambda d: d.piece('car', d.x(5) + 48, d.y(5) + 48, 0, flags={'cover': False}), parts, more=[car])
        self.assertEqual(audit(document, built, d).data['coverage']['rule']['passedOver'], {'its cover switched off': 1})

    def test_a_piece_meant_to_give_no_cover(self):
        # a piece whose sides read none: the error says how to mark one meant to give none; so marked, it is passed over
        document, built, d = made(lambda d: d.at_tile('crate', 5.45, 5, tag='lamp post'))
        [error] = [f for f in audit(document, built, d).findings if f['code'] == 'side-no-cover']
        self.assertIn("d.piece(..., flags={'cover': False}), or the same flags on d.like or d.at_tile", error['message'])
        document, built, d = made(lambda d: d.at_tile('crate', 5.45, 5, tag='lamp post', flags={'cover': False}))
        r = audit(document, built, d)
        self.assertEqual(codes(r, 'error'), [])
        self.assertEqual(r.data['coverage']['rule']['passedOver'], {'its cover switched off': 1})

    def test_the_advice_names_the_call_that_made_the_piece(self):
        # (F-982) a model is placed with its cover off by d.model's flags (or p.model's), a copy by d.piece's (or
        # d.like's, d.at_tile's, p.copy's)
        def advice(model):
            row = dict(label='the sign', actor='Sign_copy1', block=None, model=model, gaps=[], sides=2,
                       lacking=[([5, 5, 0], 'no hit')], low=0, high=0, size=[64, 16, 96], at=[0, 0], tile=[5, 5, 0])
            r = Result('check cover', 'made')
            cc.report_audit(r, [row], {})
            [error] = [f for f in r.findings if f['code'] == 'side-no-cover']
            return error['message']
        self.assertIn("d.model(..., flags={'cover': False}) (p.model(..., flags={'cover': False}) in a prefab)", advice(True))
        self.assertNotIn('d.piece', advice(True))
        self.assertIn("p.copy(..., flags={'cover': False}) in a prefab", advice(False))
        self.assertNotIn('d.model', advice(False))

    def test_what_the_build_lacks_is_counted(self):
        document, built, d = made(lambda d: d.at_tile('crate', 5, 5), lambda b, doc: [a['actor'] for a in doc['added'] if pc.kind_of(a) == 'copy'])
        r = audit(document, built, d)
        self.assertEqual(r.data['coverage']['rule']['passedOver'], {'not found in the build': 1})
        self.assertIn('not-audited', codes(r, 'skipped'))


class TheLists(unittest.TestCase):
    def test_blocks_off_the_lines_and_not_grouped(self):
        def place(d):
            d.at_tile('crate', 5, 5, tag='loose crate')
            d.cover('low', d.x(5), d.y(5), 0, 96, 96, [0, 64])
            crate = d.at_tile('crate', 9, 9)
            d.cover('low', d.x(9) + 20, d.y(9), 0, 96, 96, [0, 64], on=crate)
        document, built, d = made(place)
        r = audit(document, built, d)
        errors = codes(r, 'error')
        self.assertIn('block-off-grid', errors)
        self.assertIn('block-not-grouped', errors)
        c = r.data['coverage']
        self.assertEqual((c['blocks']['blocks'], c['blocks']['offLines'], c['breakables']['fault']), (2, 1, 1))

    def test_a_part_that_fails(self):
        document, built, d = made(lambda d: d.at_tile('crate', 5, 5))
        err, real = io.StringIO(), sys.stderr
        sys.stderr = err
        try:
            with mock.patch.object(cc, 'audit', side_effect=ValueError('unreadable')):
                r = audit(document, built, d)
        finally:
            sys.stderr = real
        self.assertEqual(codes(r, 'error'), ['part-failed'])
        self.assertIsNone(r.data['coverage']['rule'])


class Tiles(unittest.TestCase):
    def test_side_tiles(self):
        box = [96 * 5 + 3, 96 * 5 + 93, 96 * 5 + 3, 96 * 5 + 93, 0, 60]
        self.assertEqual(sorted(t for t, _ in cc.side_tiles(box, fx.CORNER)), [(4, 5, 0), (5, 4, 0), (5, 6, 0), (6, 5, 0)])
        wide = [96 * 5 + 3, 96 * 7 + 93, 96 * 5 + 3, 96 * 5 + 93, 0, 60]       # three tiles long
        self.assertEqual(len(cc.side_tiles(wide, fx.CORNER)), 8)
        self.assertEqual(dict(cc.side_tiles(box, fx.CORNER))[(4, 5, 0)], (1, 0))      # the way toward the piece

    def test_the_plan(self):
        document, built, d = made(lambda d: d.at_tile('crate', 5, 5))
        plans = cc.cover_plan(built, [0], (2, 2, 10, 10))
        plan = plans[0]
        self.assertEqual((plan[(4, 5)], plan[(5, 5)], plan[(8, 8)]), ('l', '#', '.'))
        far = cc.far_from_cover(plan)
        self.assertEqual((far[(3, 5)], far[(2, 5)], far[(8, 8)]), (1, 2, 3))
        lines = cc.plan_lines(plan, (2, 2, 10, 10))
        self.assertEqual(lines[0], '      ' + '234567890')
        # (rows from j 2 down the page, as shots top and scene plan draw the map)
        self.assertEqual((lines[1][:6], lines[-1][:6]), ('    2 ', '   10 '))
        self.assertEqual(lines[1 + 5 - 2][6 + 5 - 2], '#')         # the crate's tile (5, 5)

    def test_why_a_tile(self):
        document, built, d = made(lambda d: d.at_tile('crate', 5, 5, tag='the crate'))
        pieces = pc.Pieces(document, d.scene, d.sources.kept, d.tags)
        lines = cc.why_tile(built, (4, 5, 0), hits=True, names=cc.built_names(built, pieces))
        text = '\n'.join(lines)
        self.assertIn('low cover from', text)
        self.assertIn('(the crate)', text)
        self.assertIn('none (no hit)', text)
        self.assertIn('the cover sweep meets', text)
        self.assertIn('no floor', '\n'.join(cc.why_tile(built, (5, 5, 0))))

    def test_which_built_piece_a_record_became(self):
        b = fx.Build()
        one = b.box('A', 'XComLevelActor', [0, 0, 0], [10, 10, 10], at=[100, 100, 0], yaw=0)
        two = b.box('B', 'XComLevelActor', [0, 0, 0], [10, 10, 10], at=[100.3, 100, 0], yaw=16384)
        b.box('C', 'XComLevelActor', [0, 0, 0], [10, 10, 10], at=[300, 100, 0])
        built = cc.Built(loaded=b.bake(), poses=b.poses)
        self.assertEqual(built.pieces_of({'location': [100, 100, 0], 'rotation': [0, 16384, 0]}), [two])
        self.assertEqual(sorted(p.name for p in built.pieces_of({'location': [100, 100, 0], 'rotation': [0, 8000, 0]})), ['A', 'B'])
        self.assertEqual(built.pieces_of({'location': [100.8, 100, 0], 'rotation': [0, 0, 0]}), [two])
        self.assertIs(built.pieces_of({'location': [100, 100, 0], 'rotation': [0, 0, 0]})[0], one)


class OnePivot(unittest.TestCase):
    """A game building's fractured walls and floors share one pivot: each record is the built piece of its own mesh,
    never the pieces together (whose box is the building's, its sides the tiles in its rooms and doors)."""

    PIVOT = [4 * 96.0, 4 * 96.0, 0.0]

    def made(self, donor_map='MadeMap', twins=False):
        walls = [dict(actor='WallN', mesh='WallNorthMesh', cls='XComDecoFracLevelActor', size=(288, 16, 256), at=self.PIVOT),
                 dict(actor='WallE', mesh='WallEastMesh', cls='XComDecoFracLevelActor', size=(16, 288, 256), at=self.PIVOT)]
        donor = fx.scene(walls, name=donor_map)
        here = donor if donor_map == 'MadeMap' else fx.scene()
        d = fx.doc(here)
        fx.ground(d, d.sources)
        document = d.document()
        for n, w in enumerate(walls + ([dict(walls[0], actor='WallN')] if twins else [])):
            document['added'].append({'actor': P + 'Copy_%d' % n, 'from': {'package': donor_map, 'level': 'base', 'actor': P + w['actor']},
                                      'location': list(self.PIVOT), 'rotation': [0, 0, 0]})
        if twins:
            document['added'][-1]['location'] = [10 * 96.0, 10 * 96.0, 0.0]
            for n, (at, turn) in enumerate((([1152.0, 1152.0, 0.0], [0, 0, 0]), ([480.0, 1344.0, 0.0], [0, 0, 32768]))):
                document['added'].append({'actor': P + 'More_%d' % n, 'from': {'package': 'MadeMap', 'level': 'base', 'actor': P + 'WallN'},
                                          'location': at, 'rotation': turn})
        b = fx.Build()
        b.ground()
        x, y, z = self.PIVOT
        north = b.box('WallN_built', 'XComDecoFracLevelActor', [x, y - 8, z], [x + 288, y + 8, z + 256], at=self.PIVOT)
        east = b.box('WallE_built', 'XComDecoFracLevelActor', [x + 288 - 8, y, z], [x + 288 + 8, y + 288, z + 256], at=self.PIVOT)
        meshes = {north: {'WallNorthMesh'}, east: {'WallEastMesh'}}
        if twins:       # (two pieces of one mesh at one place, not the same: their collision differs)
            for k in range(2):
                pc = b.box('Twin_%d' % k, 'XComDecoFracLevelActor', [960, 952, 0], [1248 - 96 * k, 968, 256], at=[960.0, 960.0, 0.0])
                meshes[pc] = {'WallNorthMesh'}
            # the same piece twice at one place (the game has some): either is the record's, so it is audited
            for k in range(2):
                pc = b.box('Double_%d' % k, 'XComDecoFracLevelActor', [1152, 1144, 0], [1440, 1160, 256], at=[1152.0, 1152.0, 0.0])
                meshes[pc] = {'WallNorthMesh'}
            # a piece and its copy flipped over: told apart by their whole turn
            for k in range(2):
                pc = b.box('Flip_%d' % k, 'XComDecoFracLevelActor', [480 + 96 * k, 1336, 0], [672 + 96 * k, 1352, 256], at=[480.0, 1344.0, 0.0])
                b.poses[pc][1][2] = 32768 * k
                meshes[pc] = {'WallNorthMesh'}
        built = cc.Built(loaded=b.bake(), poses=b.poses, meshes=meshes)
        return document, built, d, donor

    def test_each_record_is_the_piece_of_its_mesh(self):
        document, built, d, _ = self.made()
        r = Result('check cover', 'made')
        cc.check_cover(r, built, document, d.scene)
        self.assertEqual(codes(r, 'error'), [], r.lines())
        rule = r.data['coverage']['rule']
        self.assertEqual((rule['judged'], rule['lacking']), (2, 0))
        self.assertEqual(rule['sideTiles'], 12)          # (each wall's own sides: three tiles to each side)
        # without the meshes the two are one box the size of the building, its sides tiles that read no cover
        pieces = pc.Pieces(document, d.scene)
        merged = cc.Built(loaded=built.ld, poses=built.poses())
        self.assertEqual(len(merged.pieces_of(document['added'][-1])), 2)
        self.assertEqual([p.name for p in built.pieces_of(document['added'][-1], lambda: pieces.mesh_of(pieces.items[-1]))], ['WallE_built'])

    def test_a_copy_of_another_maps_piece_by_that_maps_export(self):
        # a prefab's test stage: its pieces are copies of the donor map's, its scene the stage's
        document, built, d, donor = self.made(donor_map='URB_Donor')
        r = Result('check cover', 'Workshop')
        cc.check_cover(r, built, document, d.scene, donor=lambda package: donor if package == 'URB_Donor' else None)
        self.assertEqual(codes(r, 'error'), [], r.lines())
        self.assertEqual(r.data['coverage']['rule']['judged'], 2)

    def test_a_piece_not_told_apart_is_judged_once(self):
        document, built, d, _ = self.made(twins=True)
        r = Result('check cover', 'made')
        cc.check_cover(r, built, document, d.scene)
        self.assertEqual(codes(r, 'error'), [])
        [apart] = [f for f in r.findings if f['code'] == 'not-told-apart']
        self.assertEqual(apart['level'], 'judge')
        self.assertIn('1 piece(s)', apart['message'])
        self.assertIn('Copy_2', apart['message'])
        self.assertEqual(r.data['coverage']['rule']['passedOver'][cc.APART], 1)
        self.assertEqual(r.data['coverage']['rule']['judged'], 4)        # (the two walls, the double, the flipped one)
        flipped = built.pieces_of(document['added'][-1], 'WallNorthMesh')
        self.assertEqual([pc.name for pc in flipped], ['Flip_1'])

    def test_a_doorway_in_a_wall_is_no_side_of_it(self):
        # one wall piece, four tiles long, with a doorway in its third tile: its collision is two parts and a lintel;
        # the tiles before the doorway are no sides of the wall, those before the wall itself still are
        import tile_world
        x, y = 4 * 96.0, 6 * 96.0
        b = fx.Build()
        b.ground()
        parts = [([x, y - 8, -16], [x + 2 * 96 + 8, y + 8, 256]), ([x + 3 * 96 - 8, y - 8, -16], [x + 4 * 96, y + 8, 256]),
                 ([x + 2 * 96, y - 8, 200], [x + 3 * 96, y + 8, 256])]
        wall = tile_world.solid_piece('Wall_built', 'XComDecoFracLevelActor', [(fx.corners(lo, hi), None, None) for lo, hi in parts])
        b.n += 1
        wall.actor = b.n
        b.world.add(wall)
        b.poses[wall] = ([x, y, 0.0], [0, 0, 0])
        donor = fx.scene([dict(actor='WallWithDoor', mesh='WallDoorMesh', cls='XComDecoFracLevelActor', size=(384, 16, 272), at=[x, y, 0])])
        d = fx.doc(donor)
        fx.ground(d, d.sources)
        document = d.document()
        document['added'].append({'actor': P + 'Copy_9', 'from': {'package': 'MadeMap', 'level': 'base', 'actor': P + 'WallWithDoor'},
                                  'location': [x, y, 0.0], 'rotation': [0, 0, 0]})
        built = cc.Built(loaded=b.bake(), poses=b.poses, meshes={wall: {'WallDoorMesh'}})
        r = Result('check cover', 'made')
        cc.check_cover(r, built, document, d.scene)
        self.assertEqual(codes(r, 'error'), [], r.lines())
        self.assertEqual(r.data['coverage']['rule']['sideTiles'], 6)     # (three tiles each side; the doorway's two are none)
        self.assertFalse(cc.stands_before([wall], (6, 5, 0), (0, 1), built.corner))
        self.assertTrue(cc.stands_before([wall], (5, 5, 0), (0, 1), built.corner))

    def test_a_door_is_not_its_frame(self):
        # the door's record stands at its frame's place, turned the other way: the frame draws another mesh, so the
        # door is not found in the build (doors are not judged), and never audited as its frame
        b = fx.Build()
        frame = b.box('Frame_built', 'XComDestructibleActor', [480, 476, 0], [576, 484, 160], at=[528.0, 480.0, 0.0], yaw=32768)
        built = cc.Built(loaded=b.bake(), poses=b.poses, meshes={frame: {'DoorFrameMesh'}})
        door = {'location': [528.0, 480.0, 0.0], 'rotation': [0, 0, 0]}
        self.assertEqual(built.pieces_of(door, 'DoorLeafMesh'), [])
        self.assertEqual(built.pieces_of(door), [frame])                # (no mesh known: by place alone)
        self.assertEqual(built.pieces_of(door, 'DoorFrameMesh'), [frame])

    def test_pasted_pieces_are_left_to_their_prefabs_audit(self):
        document, built, d, _ = self.made()
        r = Result('check cover', 'made')
        cc.check_cover(r, built, document, d.scene, pasted={P + 'Copy_0': 'Yard Workshop', P + 'Copy_1': 'Yard Workshop'})
        self.assertEqual(r.data['coverage']['rule']['judged'], 0)
        [note] = [f for f in r.findings if f['code'] == 'pasted-left-out']
        self.assertIn('2 piece(s) pasted from Yard Workshop (2)', note['message'])
        self.assertIn('mapmaker check cover --prefab "Yard Workshop"', note['message'])

    def test_resized_collision_warning_ignores_decorations_and_other_stage_pieces(self):
        document, built, d = made(lambda d: d.at_tile('crate', 5, 5))
        crate = next(a for a in document['added'] if pc.kind_of(a) == 'copy')
        crate['flags'] = dict(cover=False)
        losses = [dict(copy=name, sizeBy=[.85, 1, 1], meshes=['Case']) for name in (crate['actor'], 'NotInPrefab')]
        result = Result('check cover', 'made')
        cc.check_cover(result, built, document, d.scene, d.sources.kept, d.tags,
                       manifest=dict(stages=[dict(sizes=dict(collisionLost=losses))]))
        self.assertNotIn('cover-scale', codes(result))


class Command(mfx.Computer):
    def prepare(self, y=5.45):
        self.ws = self.workspace()
        self.d = fx.doc(output=dict(shipAs='MadeYard', patch='MadeYard_patch'))
        fx.ground(self.d, self.d.sources)
        self.d.at_tile('crate', 5, y)
        self.document = dict(self.d.document(), revision=1)
        self.folder = map_runs.MapFolder(self.ws, 'made')
        self.folder.write_record(id=self.document['id'], name='Made Yard', map='MadeMap')
        # the project as the workspace's store keeps it, and a quick build attempt of it
        data = json.dumps(self.document, indent=1).encode('utf-8')
        self.ws.projects.mkdir(parents=True, exist_ok=True)
        (self.ws.projects / 'Made Yard.json').write_bytes(data)
        self.run = map_runs.attempt_run(self.folder, self.folder.new_run().keep_saved(data), data, quick=True)

    def main(self, *argv):
        out, real, err, real_err = io.StringIO(), sys.stdout, io.StringIO(), sys.stderr
        sys.stdout, sys.stderr = out, err
        try:
            code = mapmaker.main([*argv, '--workspace', str(self.ws.root), '--json'])
        finally:
            sys.stdout, sys.stderr = real, real_err
        return code, json.loads(out.getvalue())

    def test_no_build_is_unavailable(self):
        self.prepare()
        code, answer = self.main('check', 'cover', 'made')
        self.assertEqual((code, answer['status']), (4, 'unavailable'))
        self.assertEqual(answer['next'], 'mapmaker build made --quick')

    def test_a_replaced_build_is_stale(self):
        self.prepare()
        sf.built_attempt(self.run, self.ws.builds, 'att-1')
        sf.write_package(self.ws.builds, self.document['id'], 1, 'att-2', variant='MadeYard')        # a later build's
        code, answer = self.main('check', 'cover', 'made')
        self.assertEqual((code, answer['status'], answer['data']['code']), (3, 'conflict', 'stale-build'))

    def test_a_resize_warning_reaches_the_cover_command_even_when_every_side_passes(self):
        self.prepare(y=5)
        folder, manifest = sf.built_attempt(self.run, self.ws.builds)
        crate = next(a for a in self.document['added'] if pc.kind_of(a) == 'copy')
        lost = dict(copy=pc.short(crate['actor']), sizeBy=[.87, 1, 1], meshes=['Case.Meshes.ShortCase'])
        manifest['stages'] = [dict(stage='snapshot'), dict(sizes=dict(collisionLost=[lost]))]
        map_runs.write_json(folder / 'manifest.json', manifest)
        b = fx.Build()
        b.ground()
        b.crate(crate)
        built = cc.Built(loaded=b.bake(), poses=b.poses)
        with mock.patch.object(pc.game_scene, 'scene_of', return_value=self.d.scene), \
                mock.patch.object(cc, 'Built', return_value=built):
            code, answer = self.main('check', 'cover', 'made')
        self.assertEqual(code, 0)
        self.assertEqual(answer['data']['coverage']['rule']['sideTiles'], 4)
        self.assertEqual(answer['data']['coverage']['rule']['lacking'], 0)
        warnings = [f for f in answer['findings'] if f['code'] == 'cover-scale']
        self.assertEqual(len(warnings), 1)
        self.assertEqual((warnings[0]['level'], warnings[0]['actor']), ('warning', crate['actor']))
        self.assertEqual(warnings[0]['meshes'], lost['meshes'])
        self.assertEqual(warnings[0]['sizeBy'], lost['sizeBy'])

    def test_the_audit_and_the_plan_are_kept_with_the_run(self):
        self.prepare()
        sf.built_attempt(self.run, self.ws.builds, 'att-1')
        b = fx.Build()
        b.ground()
        crate = next(a for a in self.document['added'] if pc.kind_of(a) == 'copy')
        b.crate(crate)
        built = cc.Built(loaded=b.bake(), poses=b.poses)
        with mock.patch.object(pc.game_scene, 'scene_of', return_value=self.d.scene), \
                mock.patch.object(cc, 'Built', return_value=built):
            code, answer = self.main('check', 'cover', 'made')
            self.assertEqual((code, [f['code'] for f in answer['findings'] if f['level'] == 'error']), (1, ['side-no-cover']))
            self.assertTrue(self.run.path('cover-check-report.json').is_file())
            code, answer = self.main('cover', 'map', 'made', '--level', '0', '--tiles', '2', '2', '9', '9')
            self.assertEqual(code, 0)
            self.assertEqual(answer['data']['levels']['0']['noFloor'], 2)        # the crate's two tiles
            self.assertIn('the farthest open tile', answer['summary'])
            self.assertTrue(self.run.path('cover-map.txt').is_file())
            code, answer = self.main('cover', 'why', 'made', '5', '4', '0', '5', '7', '0')
            self.assertEqual(code, 0)
            self.assertEqual(sum(1 for line in answer['data']['lines'] if line.startswith('tile ')), 2)
            code, answer = self.main('cover', 'why', 'made', '5', '4')
            self.assertEqual((code, answer['status']), (2, 'usage'))
        checks = map_runs.read_json(self.run.file)['checks']
        self.assertEqual((checks['cover']['status'], checks['cover map']['status']), ('failed', 'ok'))


if __name__ == '__main__':
    unittest.main()
