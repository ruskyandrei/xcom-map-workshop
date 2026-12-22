"""The compiler and pieces' flags (piece flags plan, P4): a flags-only override is written where the piece stands, a
moved or added copy carries its flags to the Build's writer, and what can't be built is warned of or noted."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
import compiler  # noqa: E402
from compiler import compile_project  # noqa: E402
import ladders  # noqa: E402
import piece_flags  # noqa: E402
from editor_fixtures import PL, add, assembly_scene, document, noted, part, refused, scene, target, warned  # noqa: E402


def flagged(s, collides=True, body=True, **own):
    """`s` with every base piece's flags as its class has them (export 27's pieceFlags), and `own` ({short name:
    {property: value}}) set on those pieces by the actor itself."""
    for o in s['objects']:
        family = piece_flags.family_of(o['actorClass'])
        if family is None or o['layer'] != 'base':
            continue
        mine = own.get(compiler.short(o['actor']), {})
        values = dict(piece_flags.CLASS_DEFAULTS[o['actorClass']], **mine)
        raw = {k: [values[k], 'actor' if k in mine else 'class'] for k in piece_flags.FAMILY_PROPS[family] if k in values}
        o['pieceFlags'] = dict(family=family, raw=raw, roles=piece_flags.states(o['actorClass'], {k: v[0] for k, v in raw.items()}),
                               collides=collides, bodySetup=body)
    return s


def flags_of(spec):
    return next((o['pieces'] for o in spec['objects'] if o.get('type') == 'pieceFlags'), [])


def compiled(overrides=(), added=(), s=None, **changes):
    spec, report = compile_project(document(overrides, added, schemaVersion=2, **changes), s or flagged(scene()))
    assert report['ok'], refused(report)
    return spec, report


class FlagsInPlaceTests(unittest.TestCase):
    def test_durability_and_flags_on_the_same_piece(self):
        s = flagged(scene())
        name = 'XComDestructibleActor_4'
        next(o for o in s['objects'] if o['actor'] == PL + name)['destruction'] = dict(kind='prop', health=3)
        spec, report = compiled([dict(target=target(name), flags=dict(mouse=False), durability='indestructible')], s=s)
        self.assertEqual(refused(report), [])
        native = compiler.native_split(spec)[1]
        self.assertEqual(native['pieceFlags'][0]['flags'], dict(mouse=False))
        self.assertEqual(native['pieceDurability'], [dict(name=name, durability='indestructible')])

    def test_flags_alone_are_written_where_the_piece_stands(self):
        spec, report = compiled([dict(target=target('XComLevelActor_1'), flags=dict(walking=False, mouse=False))])
        self.assertEqual([o['type'] for o in spec['objects']], ['pieceFlags'])
        (entry,) = flags_of(spec)
        self.assertEqual(entry, dict(name='XComLevelActor_1', target=PL + 'XComLevelActor_1',
                                     flags=dict(walking=False, mouse=False), box=[-48.0, 48.0, -48.0, 48.0, 0.0, 100.0],
                                     tiles=True, actorClass='XComLevelActor'))
        (entity,) = report['entities']
        self.assertEqual((entity['kind'], entity['after']['walking'], entity['after']['mouse'], entity['after']['cover']),
                         ('flags', 'off', 'off', 'on'))
        self.assertEqual(entity['writes'], [['bAlwaysConsiderForCover', False], ['bIgnoreFor3DCursorCollision', True]])
        counts = report['counts']
        self.assertEqual((counts['moved'], counts['deleted'], counts['added']), (0, 0, 0))
        self.assertEqual((counts['flags']['inPlace'], counts['flags']['onCopies'], counts['flags']['applied'],
                          counts['flags']['roles']['walking'], counts['flags']['roles']['cover']), (1, 0, 1, 1, 0))
        # made in the map by the Build's writer: nothing for a patch
        patch, native = compiler.native_split(compiler.stream_only(spec))
        self.assertEqual(patch['objects'], [])
        self.assertEqual(native['pieceFlags'], [entry])
        self.assertEqual((native['copies'], native['hides']), ([], []))

    def test_the_mouse_alone_changes_no_tile(self):
        spec, _ = compiled([dict(target=target('XComLevelActor_1'), flags=dict(mouse=False))])
        self.assertFalse(flags_of(spec)[0]['tiles'])

    def test_flags_with_the_pieces_own_pose_are_in_place_too(self):
        # a pose that rounds to the export's (an override kept after a move back) moves nothing
        spec, report = compiled([dict(target=target('XComLevelActor_2'), location=[96, 0, 0], rotation=[0, 0.3, 0],
                                      flags=dict(cover=False))])
        self.assertEqual([o['type'] for o in spec['objects']], ['pieceFlags'])
        self.assertEqual(report['counts']['moved'], 0)

    def test_records_in_any_order_compile_the_same(self):
        a = dict(target=target('XComLevelActor_2'), flags=dict(sight=False))
        b = dict(target=target('XComLevelActor_1'), flags=dict(walking=False))
        one, _ = compiled([a, b])
        two, _ = compiled([b, a])
        self.assertEqual(one, two)
        self.assertEqual([e['name'] for e in flags_of(one)], ['XComLevelActor_1', 'XComLevelActor_2'])

    def test_a_deleted_piece_has_its_flags_noted_not_built(self):
        spec, report = compiled([dict(target=target('XComLevelActor_1'), deleted=True, flags=dict(walking=False))])
        self.assertEqual([o['type'] for o in spec['objects']], ['hide'])
        self.assertEqual(noted(report, 'flags'), ['flags-deleted'])

    def test_malformed_flags_leave_the_record_out(self):
        for flags in ({}, dict(walking='no'), dict(walking=0), dict(ethereal=True), [], None):
            spec, report = compile_project(document([dict(target=target('XComLevelActor_1'), flags=flags)], schemaVersion=2),
                                           flagged(scene()))
            self.assertEqual([d['code'] for d in refused(report)], ['malformed'], flags)
            self.assertEqual(flags_of(spec or dict(objects=[])), [])

    def test_a_role_the_class_lacks_is_noted_and_the_rest_built(self):
        s = flagged(assembly_scene())
        spec, report = compiled([dict(target=target('XComLadder_20'), flags=dict(cover=False, mouse=False))], s=s)
        self.assertEqual(noted(report, 'flags'), ['flags-unsupported'])
        self.assertEqual(flags_of(spec)[0]['flags'], dict(mouse=False))
        # all of it unsupported: nothing built for the piece
        spec, report = compiled([dict(target=target('StaticMeshActor_3'), flags=dict(walking=False))])
        self.assertEqual((flags_of(spec), noted(report, 'flags')), ([], ['flags-unsupported']))
        self.assertEqual(report['counts']['flags']['leftOut'], 1)

    def test_a_gated_props_ambiguous_request_is_warned_of_and_not_built(self):
        s = flagged(scene(), XComDestructibleActor_4=dict(bIgnoreForPathing=True, bIgnoreForCover=True))
        spec, report = compiled([dict(target=target('XComDestructibleActor_4'), flags=dict(cover=True))], s=s)
        self.assertEqual((flags_of(spec), warned(report, 'flags')), ([], ['flags-conflict']))
        # with walking given too, it is built, sight written to stay as it was (a companion)
        spec, report = compiled([dict(target=target('XComDestructibleActor_4'), flags=dict(cover=True, walking=True))], s=s)
        self.assertEqual(flags_of(spec)[0]['flags'], dict(cover=True, walking=True))
        self.assertEqual(report['entities'][0]['companions'], ['sight'])
        self.assertEqual(report['counts']['flags']['companions'], 1)

    def test_an_export_without_flags_builds_the_piece_without_them(self):
        spec, report = compiled([dict(target=target('XComLevelActor_1'), flags=dict(walking=False))], s=scene())
        self.assertEqual((flags_of(spec), warned(report, 'flags')), ([], ['flags-unavailable']))
        self.assertIn('export 27', report['warnings'][0]['message'])
        # moved, it is still moved, without them
        spec, report = compiled([dict(target=target('XComLevelActor_1'), location=[10, 20, 30], rotation=[0, 0, 0],
                                      flags=dict(walking=False))], s=scene())
        self.assertEqual([o['type'] for o in spec['objects']], ['copy', 'hide'])
        self.assertNotIn('flags', spec['objects'][0])

    def test_a_noncolliding_copy_can_fill_tiles_or_let_units_through(self):
        copies = [add('XComLevelActor_1', i, (0, i * 400, 0)) for i in (1, 2)]
        for s in (flagged(scene(), collides=False), flagged(scene(), body=False)):
            _, report = compiled([], copies, s=s)
            self.assertEqual(warned(report, 'flags-walking-risk'), ['flags-walking-risk'])
            self.assertIn('Blocker', report['warnings'][-1]['message'])
            _, report = compiled([], [dict(copies[0], flags=dict(walking=False))], s=s)
            self.assertEqual(warned(report, 'flags-walking-risk'), [])
        self.assertEqual(warned(compiled([], copies)[1], 'flags-walking-risk'), [])

    def test_a_door_a_wall_and_a_piece_that_collides_with_nothing_are_noted(self):
        s = flagged(scene())
        s['meshes']['wall'] = dict(bounds=[0, 0, 100, 200, 8, 100, 200])
        s['objects'].append(part('XComLevelActor_40', at=(0, 400, 0), mesh='wall'))
        s = flagged(s)
        _, report = compiled([dict(target=target('XComInteractiveLevelActor_8'), flags=dict(walking=False)),
                              dict(target=target('XComLevelActor_40'), flags=dict(sight=False)),
                              dict(target=target('XComFracLevelActor_11'), flags=dict(cover=False))], s=s)
        # (EXP-62: a shut door with walking off is walked through; said as a note, never as untried)
        self.assertEqual(warned(report, 'flags'), [])
        self.assertEqual(noted(report, 'flags'), ['flags-door', 'flags-wall', 'flags-wall'])
        door = next(n for n in report['notes'] if n['code'] == 'flags-door')
        self.assertIn('walk through it when it is shut too', door['message'])
        self.assertNotIn('untried', door['message'])
        # a door's cover alone, or walking turned back on, is no note
        _, report = compiled([dict(target=target('XComInteractiveLevelActor_8'), flags=dict(cover=False))], s=s)
        self.assertEqual(noted(report, 'flags-door'), [])
        # a piece that collides with nothing: the game's occupancy counts it by its walking all the same (KB-43), and
        # no trace meets it for the rest
        _, report = compiled([dict(target=target('XComLevelActor_1'), flags=dict(walking=False))],
                             s=flagged(scene(), collides=False))
        self.assertEqual(noted(report, 'flags'), ['flags-no-collision-walking'])
        self.assertIn('off, units walk through it', report['notes'][-1]['message'])
        _, report = compiled([dict(target=target('XComLevelActor_1'), flags=dict(cover=False, mouse=False))],
                             s=flagged(scene(), collides=False))
        self.assertEqual(noted(report, 'flags'), ['flags-no-collision'])
        _, report = compiled([dict(target=target('XComLevelActor_1'), flags=dict(walking=False))],
                             s=flagged(scene(), body=False))
        self.assertEqual(noted(report, 'flags'), ['flags-limited'])


    def test_a_piece_walked_through_that_still_closes_its_tile_is_warned_of(self):
        # (F-363: the pier maps' barge hook saves bCanStepUpOn off with bPathColliding on, which ends the game's floor
        # line; the fixture's tile middles are at 47 + 96k, so the piece at the origin, 96 across, covers one)
        s = scene()
        s['meshes']['thin'] = dict(bounds=[0, 0, 20, 10, 10, 20, 30])
        s['objects'].append(part('XComLevelActor_50', at=(96, 400, 0), mesh='thin'))
        s = flagged(s, XComLevelActor_1=dict(bCanStepUpOn=False), XComLevelActor_50=dict(bCanStepUpOn=False))
        spec, report = compiled([dict(target=target('XComLevelActor_1'), flags=dict(walking=False, sight=False)),
                                 dict(target=target('XComLevelActor_50'), flags=dict(walking=False))], s=s)
        self.assertEqual(warned(report, 'flags-closes'), ['flags-closes-tile'])
        w = next(w for w in report['warnings'] if w['code'] == 'flags-closes-tile')
        self.assertIn('XComLevelActor_1 has Blocks walking off but still closes the tile under it', w['message'])
        self.assertEqual(w['tiles'], 1)
        # Floor off is built (bPathColliding off) and nothing is warned of; with walking left on it is the map's own way
        spec, report = compiled([dict(target=target('XComLevelActor_1'), flags=dict(walking=False, floor=False))], s=s)
        self.assertEqual(warned(report, 'flags-closes'), [])
        (entity,) = report['entities']
        self.assertEqual((entity['before']['floor'], entity['after']['floor']), ('closed', 'off'))
        self.assertIn(['bPathColliding', False], entity['writes'])
        _, report = compiled([dict(target=target('XComLevelActor_1'), flags=dict(mouse=False))], s=s)
        self.assertEqual(warned(report, 'flags-closes'), [])

    def test_blocks_walking_on_a_low_piece_is_warned_of(self):
        # (EXP-62's hedge: a piece reaching less than 60 over its level's bottom stops no one with walking on)
        s = scene()
        s['meshes']['low'] = dict(bounds=[0, 0, 18, 48, 48, 18, 60])
        s['objects'].append(part('XComDestructibleActor_40', cls='XComDestructibleActor', at=(0, 400, 0), mesh='low'))
        s['objects'].append(part('XComDestructibleActor_41', cls='XComDestructibleActor', at=(0, 600, 0)))
        s = flagged(s, XComDestructibleActor_40=dict(bAlwaysConsiderForCover=False),
                    XComDestructibleActor_41=dict(bAlwaysConsiderForCover=False))
        _, report = compiled([dict(target=target('XComDestructibleActor_40'), flags=dict(walking=True)),
                              dict(target=target('XComDestructibleActor_41'), flags=dict(walking=True))], s=s)
        self.assertEqual(warned(report, 'flags'), ['flags-low'])
        low = next(w for w in report['warnings'] if w['code'] == 'flags-low')
        self.assertIn('XComDestructibleActor_40', low['message'])
        self.assertIn('reaches 37 over the bottom of its level', low['message'])
        # turned off, or lifted onto the next level's floor and still low there, as a copy
        _, report = compiled([dict(target=target('XComDestructibleActor_40'), flags=dict(cover=False))], s=s)
        self.assertEqual(warned(report, 'flags-low'), [])
        _, report = compiled([dict(target=target('XComDestructibleActor_40'), location=[0, 400, 63], rotation=[0, 0, 0],
                                   flags=dict(walking=True))], s=s)
        self.assertEqual(warned(report, 'flags-low'), ['flags-low'])
        # tall enough there: lifted 30, it reaches 67 over the bottom of level 0
        _, report = compiled([dict(target=target('XComDestructibleActor_40'), location=[0, 400, 30], rotation=[0, 0, 0],
                                   flags=dict(walking=True))], s=s)
        self.assertEqual(warned(report, 'flags-low'), [])

    def test_low_piece_counts_from_the_bottom_of_its_level(self):
        self.assertTrue(piece_flags.low_piece([0, 1, 0, 1, 16, 52], -1))      # the hedge: 53 over the level's bottom
        self.assertFalse(piece_flags.low_piece([0, 1, 0, 1, 16, 91], -1))     # a box stack: 92
        self.assertTrue(piece_flags.low_piece([0, 1, 0, 1, 61, 100], -1))     # sunk 2 into level 1's floor: 37 there
        self.assertIsNone(piece_flags.low_piece(None, -1))
        self.assertIsNone(piece_flags.low_piece([0, 1, 0, 1, 16, 52], None))


class FlagsOnCopiesTests(unittest.TestCase):
    def test_all_off_static_decoration_survives_lowering_apart_from_floor_off(self):
        quiet = dict.fromkeys(piece_flags.ROLES, False)
        records = [dict(add('StaticMeshActor_3', i, (96 * i, 400, 0)), flags=flags)
                   for i, flags in enumerate((quiet, dict(floor=False), dict(quiet, mouse=True)), 1)]
        spec, _ = compiled([], records, s=flagged(scene(), collides=False))
        _, native = compiler.native_split(spec)
        self.assertEqual([c['flags'] for c in native['copies']], [quiet, dict(floor=False), dict(floor=False)])
        for role in quiet:
            self.assertFalse(piece_flags.decorative_static('StaticMeshActor', {k: False for k in quiet if k != role}))
        self.assertFalse(piece_flags.decorative_static('XComDestructibleActor', quiet))

    def test_a_moved_piece_carries_its_flags_to_its_copy(self):
        spec, report = compiled([dict(target=target('XComLevelActor_1'), location=[10, 20, 30], rotation=[0, 0, 0],
                                      flags=dict(floor=False))])
        copy_op, hide = spec['objects']
        self.assertEqual((copy_op['type'], copy_op['flags'], hide['type']), ('copy', [dict(floor=False)], 'hide'))
        self.assertEqual(report['counts']['flags']['onCopies'], 1)
        patch, native = compiler.native_split(compiler.stream_only(spec))
        self.assertEqual(native['copies'][0]['flags'], dict(floor=False))
        self.assertNotIn('pieceFlags', native)

    def test_added_copies_carry_theirs_and_the_others_none(self):
        plain = add('XComLevelActor_1', 1, (0, 400, 0))
        marked = dict(add('XComLevelActor_2', 2, (0, 600, 0)), flags=dict(cover=False, sight=False))
        spec, _ = compiled([], [plain, marked])
        (copy_op,) = spec['objects']
        self.assertEqual(copy_op['flags'], [None, dict(cover=False, sight=False)])
        _, native = compiler.native_split(spec)
        self.assertEqual([c.get('flags') for c in native['copies']], [None, dict(cover=False, sight=False)])
        # none with flags: no list
        spec, _ = compiled([], [plain])
        self.assertNotIn('flags', spec['objects'][0])

    def test_a_copy_of_a_class_the_patch_could_copy_is_made_in_the_map_when_it_has_flags(self):
        spec = dict(name='x', map=dict(name='URB_Bar'), objects=[dict(
            type='copy', **{'from': ['Thing_1', 'Thing_2']}, poses=[dict(location=[0, 0, 0], rotation=[0, 0, 0])] * 2,
            labels=['a', 'b'], boxes=[[0] * 6] * 2, classes=['SomeActor', 'SomeActor'], flags=[None, dict(mouse=False)],
            location=[0, 0, 0])])
        patch, native = compiler.native_split(spec)
        self.assertEqual([c['label'] for c in native['copies']], ['b'])
        (rest,) = patch['objects']
        self.assertEqual((rest['from'], rest['flags']), (['Thing_1'], [None]))

    def test_flags_on_a_cover_block_or_a_light_are_refused(self):
        cover = {'id': '00000000-0000-4000-8000-000000000009', 'actor': PL + 'CoverBlock_copy9',
                 'template': dict(kind='cover', version=2), 'cover': dict(type='high', size=[96, 96], heights=[-12, 96]),
                 'location': [0, 0, 0], 'rotation': [0, 0, 0], 'flags': dict(walking=False)}
        _, report = compile_project(document([], [cover], schemaVersion=2), flagged(scene()))
        self.assertIn('malformed', [d['code'] for d in refused(report)])


class SceneryFloorTests(unittest.TestCase):
    """F-289: the Build gives low scenery that collides with nothing collision where it reaches it (F-100: a copy or a
    moved piece in the tile grid, the map's own past its far sides on a grown grid), so units stand on it. A report's
    body (Act1_IntroLevel's XComLevelActor_439, 31.6 high), moved into a grid grown over the street, its walking, cover,
    sight and mouse off and its Floor shown off, was stood on. Its flags are planned on what the Build leaves (Floor on
    until turned off), and walking, cover and sight all off with the Floor on are warned of."""
    QUIET = dict(walking=False, cover=False, sight=False, mouse=False)

    def scene(self):
        s = scene()
        # Bar's corner, 62 by 19 tiles: its far Y side at -96
        s['tileGrid'] = dict(origin=[-2784.0, -1920.0, 0.0], tiles=[-2785.0, -1921.0, -1.0], dimensions=[62, 19, 12],
                             size=[96, 96, 64])
        s['meshes']['body'] = dict(name='CHH_GermanSoldiers_MOD.Meshes.GermChryssalidVicGore',
                                   bounds=[3.6, 34.7, 15.8, 24.2, 29.9, 15.8, 41.5])
        s['objects'].append(part('XComLevelActor_40', at=(-300, -900, 19), mesh='body'))
        s['objects'].append(part('XComLevelActor_41', at=(-300, 300, 19), mesh='body'))
        return flagged(s, collides=False, XComLevelActor_40=dict(bPathColliding=False),
                       XComLevelActor_41=dict(bPathColliding=False))

    def test_a_moved_body_in_the_grid_is_stood_on_until_its_floor_is_off(self):
        moved = dict(target=target('XComLevelActor_40'), location=[-300, -500, 19], rotation=[0, 0, 0], flags=self.QUIET)
        spec, report = compiled([moved], s=self.scene())
        self.assertEqual(warned(report, 'flags-scenery-floor'), ['flags-scenery-floor'])
        self.assertIn('turn its Floor off', report['warnings'][-1]['message'])
        # (it collides in the game: no note that its settings take no effect)
        self.assertEqual(noted(report, 'flags-no-collision'), [])
        copy_op = next(o for o in spec['objects'] if o['type'] == 'copy')
        self.assertEqual(copy_op['flags'], [self.QUIET])
        # Floor off: kept, no warning, and its settings meet no trace
        spec, report = compiled([dict(moved, flags=dict(self.QUIET, floor=False))], s=self.scene())
        self.assertEqual(warned(report, 'flags-scenery-floor'), [])
        self.assertEqual(noted(report, 'flags-no-collision'), ['flags-no-collision', 'flags-no-collision-walking'])
        copy_op = next(o for o in spec['objects'] if o['type'] == 'copy')
        self.assertEqual(copy_op['flags'], [dict(self.QUIET, floor=False)])
        # cover off alone keeps a floor that is wanted (a pavement): no warning
        _, report = compiled([dict(moved, flags=dict(cover=False))], s=self.scene())
        self.assertEqual(warned(report, 'flags-scenery-floor'), [])

    def test_where_the_build_reaches_it(self):
        s = self.scene()
        # moved off the grid: the Build gives it nothing
        _, report = compiled([dict(target=target('XComLevelActor_40'), location=[-4000, -500, 19], rotation=[0, 0, 0],
                                   flags=self.QUIET)], s=s)
        self.assertEqual(warned(report, 'flags-scenery-floor'), [])
        # an added copy in the grid
        _, report = compiled([], [dict(add('XComLevelActor_40', 1, (-300, -500, 19)), flags=self.QUIET)], s=s)
        self.assertEqual(warned(report, 'flags-scenery-floor'), ['flags-scenery-floor'])
        # the map's own piece past its far Y side: only on a grid the project grows over it, the map not cleared
        here = dict(target=target('XComLevelActor_41'), flags=self.QUIET)
        _, report = compiled([here], s=s)
        self.assertEqual(warned(report, 'flags-scenery-floor'), [])
        _, report = compiled([here], s=s, stage=dict(grid=[62, 30]))
        self.assertEqual(warned(report, 'flags-scenery-floor'), ['flags-scenery-floor'])
        # one where it stands in the map's own grid: never
        _, report = compiled([dict(target=target('XComLevelActor_40'), flags=self.QUIET)], s=s, stage=dict(grid=[62, 30]))
        self.assertEqual(warned(report, 'flags-scenery-floor'), [])
        # (a grid size the compiler leaves out reaches nothing)
        spec, report = compile_project(document([here], [], schemaVersion=2, stage=dict(grid=[10, 10])), s)
        self.assertEqual(warned(report, 'flags-scenery-floor'), [])
        self.assertIn('stage-grid', [d['code'] for d in report['leftOut']])


class FlagsOnMadePiecesTests(unittest.TestCase):
    def test_a_ground_shape_on_a_static_mesh_actor_takes_a_level_pieces_flags(self):
        # (19 November 2026) a block made on a static mesh actor is built a level piece that collides: walking and cover
        # are its settings, planned on what the Build makes (piece_flags.made); on a plain copy they are no setting
        block = dict(kind='ground', version=1, ground=dict(shape='block', x0=0.0, x1=192.0, y0=0.0, y1=96.0, height=64.0))
        s = flagged(scene(), collides=False, body=False)
        request = dict(walking=False, cover=False)
        spec, report = compiled([], [dict(add('StaticMeshActor_3', 1, (0, 600, 0)), generated=block, flags=request)], s=s)
        (op,) = [o for o in spec['objects'] if o['type'] == 'copy']
        self.assertEqual(op['flags'], [request])
        self.assertEqual(noted(report, 'flags'), [])
        self.assertEqual(warned(report, 'flags'), [])
        spec, report = compiled([], [dict(add('StaticMeshActor_3', 1, (0, 600, 0)), flags=request)], s=s)
        self.assertEqual(noted(report, 'flags-unsupported'), ['flags-unsupported', 'flags-unsupported'])

    def test_a_made_walls_flags_are_not_limited_by_its_donors_mesh(self):
        # its own collision: no note that the donor's mesh has no simple collision
        wall = dict(kind='fracWall', version=1, wall=dict(x0=0.0, x1=384.0, openings=[], seed=2))
        s = flagged(scene(), body=False)
        spec, report = compiled([], [dict(add('XComFracLevelActor_11', 1, (0, 600, 0)), generated=wall, flags=dict(sight=False))], s=s)
        self.assertEqual(noted(report, 'flags-limited'), [])
        (op,) = [o for o in spec['objects'] if o['type'] == 'copy']
        self.assertEqual(op['flags'], [dict(sight=False)])
        _, report = compiled([dict(target=target('XComFracLevelActor_11'), flags=dict(sight=False))], s=s)
        self.assertEqual(noted(report, 'flags-limited'), ['flags-limited'])


class FlagsAndFloorTests(unittest.TestCase):
    def test_decorative_copies_neither_give_nor_obstruct_floor(self):
        s = flagged(assembly_scene(), collides=False, StaticMeshActor_3=dict(bPathColliding=False))
        s['meshes']['m'] = dict(bounds=[0, 0, -17.885, 112, 112, 17.885, 170])
        p = [s['tileGrid']['origin'][0] + 96 * 33.5, 48, 512]
        bush = add('StaticMeshActor_3', 1, p)
        high = add('StaticMeshActor_3', 2, [*p[:2], 624])
        move = dict(target=target('StaticMeshActor_3'), location=p, rotation=[0, 0, 0])
        for overrides, copies in (([], [bush, high]), ([move], [high]), ([], [dict(bush, flags=dict(floor=False))])):
            c = compiler.Compiler(document(overrides, copies), s)
            spec, report = c.run()
            self.assertTrue(report['ok'], refused(report))
            if not any('flags' in a for a in copies):
                counts = report['counts']['flags']
                self.assertEqual((counts['requested'], counts['leftOut'], counts['onCopies']), (0, 0, 0))
                self.assertEqual(noted(report, 'flags'), [])
                self.assertTrue(all('flags' not in o for o in spec['objects']))
            self.assertEqual(c.added_floors(), ({}, {}))
            self.assertEqual(warned(report, 'floor-headroom'), [])
            c.covers.append(dict(label='floor', kind='floor', box=[p[0]-48, p[0]+48, 0, 96, 510, 512]))
            self.assertEqual(c.added_floors(), ({(33, 20, 8): 'floor'}, {}))

    def test_flat_level_copy_uses_its_own_floor_and_scenery_rules(self):
        for collides, height, flags, supports in (
                (True, 36, {}, False), (True, 36, dict(floor=True), True),
                (False, 36, dict(floor=True), False), (False, 32, {}, True),
                (False, 32, dict(floor=False), False)):
            s = flagged(assembly_scene(), collides=collides, XComLevelActor_1=dict(bPathColliding=False))
            s['meshes']['m'] = dict(bounds=[0, 0, -height/2, 46, 46, height/2, 72])
            a = add('XComLevelActor_1', 1, [48, 48, 512])
            if flags:
                a['flags'] = flags
            c = compiler.Compiler(document(added=[a]), s)
            _, report = c.run()
            self.assertTrue(report['ok'], refused(report))
            self.assertEqual(bool(c.added_floors()[0]), supports, (collides, height, flags))

    def test_a_piece_made_no_floor_takes_its_saved_floor_and_says_so(self):
        s = flagged(scene())
        s['tactical'] = dict(floorTiles=[dict(tile=[28, 19, 0], actor=PL + 'XComLevelActor_1'),
                                         dict(tile=[29, 19, 0], actor=PL + 'XComLevelActor_1'),
                                         dict(tile=[30, 19, 0], actor=PL + 'XComLevelActor_2')])
        spec, report = compile_project(document([dict(target=target('XComLevelActor_1'), flags=dict(floor=False))],
                                                schemaVersion=2), s)
        self.assertEqual(warned(report, 'flags'), ['flags-floor'])
        self.assertEqual(next(w for w in report['warnings'] if w['code'] == 'flags-floor')['tiles'], 2)
        c = compiler.Compiler(document([dict(target=target('XComLevelActor_1'), flags=dict(floor=False))], schemaVersion=2), s)
        c.run()
        self.assertEqual(c.floor_now(), {(30, 19, 0)})
        self.assertEqual(c.floor_kept_off(), {PL + 'XComLevelActor_1'})

    def test_a_flat_piece_made_floor_counts_as_floor_and_an_added_one_made_no_floor_doesnt(self):
        s = flagged(scene(), XComLevelActor_1=dict(bPathColliding=False))
        s['meshes']['plate'] = dict(bounds=[0, 0, 4, 48, 48, 4, 70])
        s['objects'].append(part('XComLevelActor_41', at=(96, 96, 0), mesh='plate'))
        s['meshes']['m'] = dict(bounds=[0, 0, 4, 48, 48, 4, 70])         # every piece a flat plate
        s = flagged(s, XComLevelActor_1=dict(bPathColliding=False))
        c = compiler.Compiler(document([dict(target=target('XComLevelActor_1'), flags=dict(floor=True))],
                                       [dict(add('XComLevelActor_2', 1, (0, 960, 0)), flags=dict(floor=False)),
                                        add('XComLevelActor_2', 2, (0, 1152, 0))], schemaVersion=2), s)
        c.run()
        new, _ = c.added_floors()
        self.assertEqual(sorted(set(new.values())), ['XComLevelActor_1', 'XComLevelActor_2_copy2'])

    # ---------------------------------------------------------------- a made shape's floor (made shells plan, 6.4, 6.5)
    SKIN = dict(look=dict(mesh='Pkg.Donor', material='Pkg.Materials.Hull'), map=dict(mode='run', repeat=256))

    @staticmethod
    def plate(x0, size, z0, z1):
        return dict(kind='plate', outline=[[x0, 0], [x0 + size, 0], [x0 + size, size], [x0, size]], z0=z0, z1=z1)

    def shell_compiled(self, shell, flags=None):
        """A made shape copied from XComLevelActor_1 to the grid's corner on a map whose cursor floors are the Build's
        (export 20, no cursor volumes of its own): the compiler after its run."""
        s = flagged(scene())
        s['exporterVersion'] = 20
        s['tileGrid'] = dict(origin=[0.0, 0.0, 0.0], dimensions=[20, 20, 8], size=[96, 96, 64])
        rec = dict(add('XComLevelActor_1', 1, (0, 0, 0)), generated=dict(kind='shell', version=1, shell=shell))
        if flags is not None:
            rec['flags'] = flags
        c = compiler.Compiler(document((), [rec], schemaVersion=2), s)
        _, report = c.run()
        self.assertTrue(report['ok'], refused(report))
        return c

    def test_a_structure_shell_is_no_floor_unless_its_flags_say(self):
        # (review finding 10) a plate a tile square from Z 128 to 144: a structure is no floor whether or not the record
        # has flags, as the Build writes it; Floor on makes it one; the ground role is one
        roof = dict(skins=[self.SKIN], parts=[self.plate(0, 96, 128, 144)])
        label = 'XComLevelActor_1_copy1'
        self.assertEqual(self.shell_compiled(roof).added_floors(), ({}, {}))
        self.assertEqual(self.shell_compiled(roof, dict(cover=False)).added_floors()[0], {})
        self.assertEqual(self.shell_compiled(roof, dict(floor=True)).added_floors()[0], {(0, 0, 2): label})
        self.assertEqual(self.shell_compiled(dict(roof, role='ground')).added_floors()[0], {(0, 0, 2): label})
        self.assertEqual(self.shell_compiled(dict(roof, role='ground'), dict(floor=False)).added_floors()[0], {})
        # one that collides with nothing (collision mode none) is no floor whatever its flags
        scenery = dict(roof, collision=dict(mode='none'))
        self.assertEqual(self.shell_compiled(scenery, dict(floor=True)).added_floors()[0], {})
        self.assertEqual(self.shell_compiled(dict(scenery, role='ground')).added_floors()[0], {})

    def test_a_low_shell_that_collides_with_nothing_is_no_low_scenery(self):
        # (review finding 6c) a plate 16 high on the ground in the tile grid, of collision mode none: the Build's floor
        # for low scenery passes made shapes by, so its flags are planned on its own settings (scenery's: no floor), not
        # with its Floor turned on as low scenery's are, and it gives no floor
        low = dict(skins=[self.SKIN], parts=[self.plate(0, 96, 0, 16)], collision=dict(mode='none'))
        c = self.shell_compiled(low, dict(mouse=False))
        (copy,) = c.copies
        self.assertEqual((copy['flagPlan']['after']['floor'], copy['floorAfter']), ('off', 'off'))
        self.assertEqual(c.added_floors()[0], {})
        # a colliding one plans its flags on its role's as before: a structure's Floor off, the ground role's on
        self.assertEqual(self.shell_compiled(dict(low, collision=dict(mode='shell')), dict(mouse=False)).copies[0]['floorAfter'], 'off')
        self.assertEqual(self.shell_compiled(dict(low, role='ground', collision=dict(mode='land')), dict(mouse=False)).copies[0]['floorAfter'], 'on')

    def test_a_shell_deck_alone_brings_its_cursor_floor(self):
        # (review finding 8) a deck (a structure whose flags turn its floor on) is the only made floor of the project:
        # the cursor's floors break under it over its box (its break taking the map's at 192, the nearest), as the
        # Build's build_slabs gives them
        deck = dict(skins=[self.SKIN], parts=[self.plate(0, 192, 128, 144)])
        plain = self.shell_compiled(deck).floor_edits.cursor_storeys()
        self.assertEqual([f for f, _ in plain], [1, 2, 3, 4])
        storeys = self.shell_compiled(deck, dict(floor=True)).floor_edits.cursor_storeys()
        over = sorted((f, b[2], b[5]) for f, b in storeys if b[:2] == [0.0, 0.0] and b[3:5] == [192.0, 192.0])
        self.assertEqual(over[:2], [(1, 0.0, 126.0), (2, 126.0, 384.0)])

    def test_every_mesh_of_a_split_deck_is_a_cursor_floor(self):
        # (review finding 9) two plates a lightmap too large for one mesh: two copies, each a deck with its own box
        deck = dict(skins=[self.SKIN], parts=[self.plate(0, 96, 128, 144), self.plate(480, 96, 128, 144)],
                    light=dict(density=2))
        c = self.shell_compiled(deck, dict(floor=True))
        self.assertEqual([x['label'] for x in c.copies], ['XComLevelActor_1_copy1_part1', 'XComLevelActor_1_copy1_part2'])
        self.assertEqual([[round(v, 3) for v in s['box']] for s in c.made_edits.made_slab_boxes()],
                         [[0.0, 0.0, 128.0, 96.0, 96.0, 144.0], [480.0, 0.0, 128.0, 576.0, 96.0, 144.0]])

    def test_the_maps_ladders_near_a_tile_change_are_rebuilt_top_first(self):
        s = assembly_scene()
        s['objects'].append(part('XComLevelActor_42', at=(432, 1200, 16)))      # beside XComLadder_20's foot
        s = flagged(s)
        spec, _ = compiled([dict(target=target('XComLevelActor_42'), flags=dict(walking=False))], s=s)
        (obj,) = [o for o in spec['objects'] if o.get('type') == 'pieceFlags']
        (ladder,) = obj['ladders']
        self.assertEqual(ladder['actor'], 'XComLadder_20')
        _, native = compiler.native_split(spec)
        self.assertEqual(native['pieceFlagLadders'], [ladder])
        # the mouse alone changes no tile, and a piece far off reaches no ladder
        for rec in (dict(target=target('XComLevelActor_42'), flags=dict(mouse=False)),
                    dict(target=target('XComLevelActor_1'), flags=dict(walking=False))):
            spec, _ = compiled([rec], s=s)
            self.assertNotIn('ladders', next(o for o in spec['objects'] if o.get('type') == 'pieceFlags'))

    def test_a_maps_ladder_whose_end_loses_its_floor_is_warned_of(self):
        s = flagged(assembly_scene())
        ladder = next(o for o in s['objects'] if o['actor'] == PL + 'XComLadder_20')
        e = ladders.ends(ladder['location'], ladder['rotation'], ladders.height_of(dict(meshes=s['meshes']), ladder),
                         compiler.tile_corner(s['tileGrid']), ladders.floor_tiles(s))
        self.assertTrue(e['climbs'])
        for f in s['tactical']['floorTiles']:
            if f['tile'] == list(e['footTile']):
                f['actor'] = PL + 'XComLevelActor_34'
        _, report = compiled([dict(target=target('XComLevelActor_34'), flags=dict(floor=False))], s=s)
        self.assertEqual(warned(report, 'flags-floor'), ['flags-floor', 'flags-floor'])
        self.assertTrue(any('XComLadder_20' in w['message'] for w in report['warnings'] if w['code'] == 'flags-floor'))


def housed():
    """The small scene with one building of the map's whose floor holds XComLevelActor_1 (collides with nothing, export
    27's collides false) and XComLevelActor_2 (collides); XComFracLevelActor_11 stands outside it."""
    s = scene()
    for o in s['objects']:
        if o['actor'] == PL + 'XComLevelActor_1' and o['layer'] == 'base':
            o['collides'] = False
    s['buildings'] = [dict(id='9', name=PL + 'XComBuildingVolume_9', actor='XComBuildingVolume_9', level='PersistentLevel',
                           floors=[dict(index=0, volumes=[PL + 'XComFloorVolume_1'], boxes=[dict(min=[-200, -200, 0], max=[300, 300, 300])],
                                        members=[])])]
    return s


def listings_of(spec):
    return next((o['pieces'] for o in spec['objects'] if o.get('type') == 'floorListings'), [])


class HidesWithFloorTests(unittest.TestCase):
    """F-148: a piece that collides with nothing is listed with the floor it stands in when its record says
    hidesWithFloor (project schema 11): one of the map's where it stands goes in the floorListings lane, a copy carries
    the mark; notes, not warnings, for one that stands in no floor or collides anyway."""

    def test_one_of_the_maps_where_it_stands_goes_in_the_lane(self):
        spec, report = compile_project(document([dict(target=target('XComLevelActor_1'), hidesWithFloor=True)], schemaVersion=11), housed())
        self.assertTrue(report['ok'], refused(report))
        (entry,) = listings_of(spec)
        self.assertEqual((entry['target'], entry['name']), (PL + 'XComLevelActor_1', 'XComLevelActor_1'))
        self.assertEqual(len(entry['box']), 6)
        _, native = compiler.native_split(spec)
        self.assertEqual(native['floorListings'], [entry])
        self.assertEqual((native['copies'], native['hides']), ([], []))
        self.assertFalse([n for n in report['notes'] if n['code'].startswith('floor-listing')])
        self.assertFalse([w for w in report['warnings'] if 'floor' in w['code'] and 'listing' in w['code']])

    def test_a_moved_piece_and_an_added_copy_carry_the_mark(self):
        moved = dict(target=target('XComLevelActor_1'), location=[24, 0, 0], rotation=[0, 0, 0], hidesWithFloor=True)
        copy = dict(add('XComLevelActor_1', 1, (48, 48, 0)), hidesWithFloor=True)
        plain = add('XComLevelActor_1', 2, (-48, 48, 0))
        spec, report = compile_project(document([moved], [copy, plain], schemaVersion=11), housed())
        self.assertTrue(report['ok'], refused(report))
        self.assertEqual(listings_of(spec), [])
        _, native = compiler.native_split(spec)
        marked = {c['label']: c.get('hidesWithFloor') for c in native['copies']}
        self.assertEqual(marked, {'move:XComLevelActor_1': True, 'XComLevelActor_1_copy1': True, 'XComLevelActor_1_copy2': None})

    def test_the_notes(self):
        records = [dict(target=target('XComLevelActor_2'), hidesWithFloor=True),
                   dict(target=target('XComFracLevelActor_11'), hidesWithFloor=True),
                   dict(target=target('XComLevelActor_5'), hidesWithFloor='yes'),
                   dict(target=target('XComDestructibleActor_4'), deleted=True, hidesWithFloor=True)]
        spec, report = compile_project(document(records, schemaVersion=11), housed())
        self.assertTrue(report['ok'], refused(report))
        notes = {(n['code'], n.get('target')) for n in report['notes']}
        self.assertIn(('floor-listing-collides', PL + 'XComLevelActor_2'), notes)
        self.assertIn(('floor-listing-none', PL + 'XComFracLevelActor_11'), notes)
        self.assertIn(('unknown-field', PL + 'XComLevelActor_5'), notes)
        self.assertIn(('floor-listing-deleted', PL + 'XComDestructibleActor_4'), notes)
        # (the malformed one and the deleted one are listed with nothing; the others go to the Build, which says so too)
        self.assertEqual([e['name'] for e in listings_of(spec)], ['XComFracLevelActor_11', 'XComLevelActor_2'])
        self.assertFalse([w for w in report['warnings'] if w['code'].startswith('floor-listing')])


if __name__ == '__main__':
    unittest.main()
