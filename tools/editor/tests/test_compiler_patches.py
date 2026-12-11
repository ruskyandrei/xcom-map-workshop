"""Long War's patch levels switched off and their parts edited (the patch levels plan, Part D: patch_edits.py): the
compiler's lanes (streamMoves, streamHides, streamAreas, streamScripts, dropStreams), the model's rules 1, 2, 3, 5, 6
and 7, the errors in the patch's words, and the diagonal marks' areas as the project has them."""
import copy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
import compiler  # noqa: E402
from compiler import compile_project, native_split  # noqa: E402
from compiler_tables import tile_corner  # noqa: E402
from editor_fixtures import PL, codes, document, noted, part, refused, scene, target, warned  # noqa: E402

LEVEL, OTHER = 'patch_bar', 'patch_hide_randomized_objects'
CHANGE = 'SeqAct_AddDestructibleActorEvent_2'
FENCES = 'SeqAct_SetLOSBlocking_0'


def stream(name, level=LEVEL):
    return target(name, level='stream', package=level)


def patch_scene():
    """The compiler tests' scene on Bar's grid with two of Long War's patch levels: patch_bar's hidden cover block
    XComLevelActor_40 standing in the map's XComLevelActor_1 (its rework area XComRebuildWorldDataVolume_1 over it, and
    the change that gives the block's piece a destroy event naming it and choosing by that area), a second block _41
    out on open ground inside area _0, a hidden ladder and a working light; and patch_hide_randomized_objects, with
    nothing but an area."""
    s = scene()
    s['tileGrid'].update(dimensions=[52, 39, 12], size=[96, 96, 64])
    for o in s['objects']:
        o['pieceFlags'] = dict(collides=True, roles=dict(cover='on'))
    s['meshes']['cp'] = dict(name='CoverPatch.highcover', bounds=[0, 0, 50, 48, 48, 50, 100])
    s['meshes']['ladder'] = dict(name='LadderMetal.Meshes.LadderMetalA_448', bounds=[0, 0, 120, 16, 32, 120, 130])
    objects = [part('XComLevelActor_40', at=(0, 0, 0), mesh='cp', layer='stream', package=LEVEL, hidden=True),
               part('XComLevelActor_41', at=(960, 0, 0), mesh='cp', layer='stream', package=LEVEL, hidden=True),
               part('XComLadder_11', cls='XComLadder', at=(-480, 0, 0), mesh='ladder', layer='stream', package=LEVEL, hidden=True)]
    script = dict(event='Main_Sequence.SeqEvent_LevelLoaded_0', enabled=True, events=['Main_Sequence.SeqEvent_LevelLoaded_0'],
                  whole=False, why=None, left=[], changes=[
                      dict(id=CHANGE, action='AddDestructibleActorEvent', names=['XComLevelActor_40'],
                           areas=['XComRebuildWorldDataVolume_1'], selects=[], uses=[], outside=[], ops=[CHANGE],
                           entry=[{'from': 'SeqAct_GetAllActors_2', 'output': 0, 'link': 1, 'to': 'SeqAct_GetActorsTouchingVolume_1'}],
                           next=[dict(op='SeqAct_GetAllActors_1', input=0)]),
                      dict(id=FENCES, action='SetLOSBlocking', names=[], areas=[], selects=[], uses=[], outside=[], ops=[FENCES],
                           entry=[{'from': 'SeqAct_AddDestructibleActorEvent_1', 'output': 0, 'link': 0, 'to': 'SeqAct_GetAllActors_1'}],
                           next=[])])
    s['streams'] = {
        LEVEL: dict(kind='lwr', objects=objects, lights=[dict(actor=PL + 'PointLight_4', layer='stream', sourcePackage=LEVEL)],
                    rebuildSpheres=[dict(actor=PL + 'XComRebuildWorldDataVolume_0', centre=[960.0, 0.0, 0.0], radius=150.0),
                                    dict(actor=PL + 'XComRebuildWorldDataVolume_1', centre=[24.0, 24.0, 0.0], radius=60.0)],
                    script=script, sha256='1' * 64),
        OTHER: dict(kind='lwr', objects=[], lights=[], script=None, sha256='2' * 64,
                    rebuildSpheres=[dict(actor=PL + 'XComRebuildWorldDataVolume_3', centre=[-960.0, 0.0, 0.0], radius=200.0)])}
    s['missions'] = [dict(label='Abduction', streams=[LEVEL, OTHER])]
    return s


def doc(overrides=(), **changes):
    return document(list(overrides), schemaVersion=compiler.SCHEMA_VERSION, **changes)


class PatchEditsTests(unittest.TestCase):
    def compile(self, overrides=(), s=None, **changes):
        spec, report = compile_project(doc(overrides, **changes), s or patch_scene())
        self.assertTrue(report['ok'], refused(report))
        return spec, report

    def test_a_block_moved_is_moved_in_place_in_the_levels_copy(self):
        spec, report = self.compile([dict(target=stream('XComLevelActor_41'), location=[960, -384, 0], rotation=[0, 16384, 0])])
        self.assertEqual(spec['streamMoves'], {LEVEL: [dict(actor='XComLevelActor_41', location=[960.0, -384.0, 0.0],
                                                            rotation=[0, 16384, 0], old=dict(location=[960, 0, 0], rotation=[0, 0, 0]),
                                                            kind='patch', group=None)]})
        self.assertNotIn('streamHides', spec)
        self.assertNotIn('streamScripts', spec)
        patch, native = native_split(spec)
        self.assertEqual(native['streamMoves'], spec['streamMoves'])
        self.assertNotIn('streamMoves', patch)
        self.assertEqual(report['counts']['moved'], 1)
        self.assertEqual(report['patches']['moved'], {LEVEL: ['XComLevelActor_41']})
        # moved out of area _0 by hand: the Build seeds its new tiles, so no area is needed for it
        self.assertEqual(warned(report), [])
        # its own place: nothing to build
        spec, report = self.compile([dict(target=stream('XComLevelActor_41'), location=[960, 0, 0], rotation=[0, 0, 0])])
        self.assertNotIn('streamMoves', spec)
        self.assertEqual(noted(report, 'unchanged'), ['unchanged'])
        # a ladder takes the same way; off the map's grid, warned (the game gives it no tile)
        spec, report = self.compile([dict(target=stream('XComLadder_11'), location=[-9000, 0, 0], rotation=[0, 0, 0])])
        self.assertEqual([m['actor'] for m in spec['streamMoves'][LEVEL]], ['XComLadder_11'])
        self.assertEqual(warned(report), ['patch-part-off-map'])

    def test_a_block_deleted_takes_the_change_that_names_it_off_rule_1(self):
        spec, report = self.compile([dict(target=stream('XComLevelActor_40'), deleted=True)])
        self.assertEqual(spec['streamHides'], {LEVEL: ['XComLevelActor_40']})
        self.assertEqual(spec['streamScripts'], {LEVEL: dict(skip=[dict(
            id=CHANGE, entry=[{'from': 'SeqAct_GetAllActors_2', 'output': 0, 'link': 1}],
            next=[dict(op='SeqAct_GetAllActors_1', input=0)])])})
        need, = [n for n in report['notes'] if n['code'] == 'patch-needs']
        self.assertEqual((need['change'], need['parts'], need['areas']), (CHANGE, ['XComLevelActor_40'], []))
        self.assertIn('acts on XComLevelActor_40, which the project deletes', need['message'])
        self.assertIn('the game logs a script warning', need['message'])
        self.assertEqual(report['patches']['skips'], {LEVEL: [CHANGE]})
        patch, native = native_split(spec)
        self.assertEqual((native['streamHides'], native['streamScripts']), (spec['streamHides'], spec['streamScripts']))
        self.assertFalse({'streamHides', 'streamScripts'} & set(patch))
        # a change the project already switches off (Part E's skip, carried) is not said again
        spec, report = self.compile([dict(target=stream('XComLevelActor_40'), deleted=True)], patches={LEVEL: dict(skip=[CHANGE])})
        self.assertNotIn('streamScripts', spec)
        self.assertEqual(noted(report, 'patch-needs'), [])
        self.assertEqual(report['patches']['carried'], {LEVEL: dict(skip=[CHANGE])})

    def test_an_area_placed_and_sized_and_one_deleted(self):
        spec, report = self.compile([dict(target=stream('XComRebuildWorldDataVolume_0'), area=dict(centre=[960, 96, 0], radius=240))])
        self.assertEqual(spec['streamAreas'], {LEVEL: [dict(actor='XComRebuildWorldDataVolume_0', centre=[960.0, 96.0, 0.0], radius=240.0)]})
        self.assertEqual(native_split(spec)[1]['streamAreas'], spec['streamAreas'])
        self.assertEqual(warned(report), [])
        # deleted: out of the copy, and the change that chooses by it goes with it (rule 2)
        spec, report = self.compile([dict(target=stream('XComRebuildWorldDataVolume_1'), deleted=True)])
        self.assertEqual(spec['streamHides'], {LEVEL: ['XComRebuildWorldDataVolume_1']})
        self.assertEqual([s['id'] for s in spec['streamScripts'][LEVEL]['skip']], [CHANGE])
        need, = [n for n in report['notes'] if n['code'] == 'patch-needs']
        self.assertEqual(need['areas'], ['XComRebuildWorldDataVolume_1'])
        # an area is placed by its area alone, never by a pose; its reach over 0
        for bad in (dict(target=stream('XComRebuildWorldDataVolume_0'), location=[0, 0, 0], rotation=[0, 0, 0]),
                    dict(target=stream('XComRebuildWorldDataVolume_0'), area=dict(centre=[0, 0, 0], radius=0)),
                    dict(target=stream('XComRebuildWorldDataVolume_0'), area=dict(centre=[0, 0, 0], radius=10), deleted=True),
                    dict(target=stream('XComLevelActor_41'), area=dict(centre=[0, 0, 0], radius=10))):
            _, report = compile_project(doc([bad]), patch_scene())
            self.assertEqual(codes(report), ['malformed'], bad)

    def test_an_area_moved_off_a_kept_block_is_warned_of_rule_3(self):
        _, report = self.compile([dict(target=stream('XComRebuildWorldDataVolume_0'), area=dict(centre=[1920, 0, 0], radius=150))])
        warning, = [w for w in report['warnings'] if w['code'] == 'patch-area-needed']
        # (its box: 912 to 1008 across, -48 to 48 along, from the floor up: four tiles)
        corner = tile_corner(patch_scene()['tileGrid'])
        x, y = int((913 - corner[0]) // 96), int((-47 - corner[1]) // 96)
        self.assertEqual((warning['parts'], warning['tiles']),
                         (['XComLevelActor_41'], [[x, y, 0], [x, y + 1, 0], [x + 1, y, 0], [x + 1, y + 1, 0]]))
        self.assertIn('no rework area covers now', warning['message'])
        # deleted: the same; a block the project moves or deletes as well is its own, and the block a map piece's
        # delete takes out (rule 7's helper) is none to keep
        _, report = self.compile([dict(target=stream('XComRebuildWorldDataVolume_0'), deleted=True)])
        self.assertEqual(warned(report), ['patch-area-needed'])
        _, report = self.compile([dict(target=stream('XComRebuildWorldDataVolume_0'), deleted=True),
                                  dict(target=stream('XComLevelActor_41'), deleted=True)])
        self.assertEqual(warned(report), [])
        # still over it: nothing to say
        _, report = self.compile([dict(target=stream('XComRebuildWorldDataVolume_0'), area=dict(centre=[990, 0, 0], radius=150))])
        self.assertEqual(warned(report), [])

    def test_a_level_off_streams_none_of_it_and_its_edits_are_left_out_rule_5(self):
        edits = [dict(target=stream('XComLevelActor_41'), location=[960, -384, 0], rotation=[0, 0, 0]),
                 dict(target=stream('XComRebuildWorldDataVolume_0'), area=dict(centre=[960, 96, 0], radius=240)),
                 dict(target=stream('XComLevelActor_40'), deleted=True)]
        spec, report = self.compile(edits, patches={LEVEL: dict(off=True)})
        self.assertEqual(spec['dropStreams'], [LEVEL])
        self.assertFalse({'streamMoves', 'streamAreas', 'streamHides', 'streamScripts', 'dropPatches'} & set(spec))
        off, = [n for n in report['notes'] if n['code'] == 'patch-off']
        self.assertEqual((off['stream'], off['records']), (LEVEL, ['overrides[0]', 'overrides[1]', 'overrides[2]']))
        self.assertIn('patch-level-off', noted(report))
        self.assertEqual(native_split(spec)[1]['dropStreams'], [LEVEL])
        self.assertNotIn('dropStreams', native_split(spec)[0])
        # its helpers go with it: a map piece deleted takes out no block of a level that is off
        spec, report = self.compile([dict(target=target('XComLevelActor_1'), deleted=True)], patches={LEVEL: dict(off=True)})
        self.assertNotIn('streamHides', spec)
        self.assertEqual(noted(report, 'cover-helper'), [])
        # the other level, off, leaves this one's edits as they are; script and skip alone are carried, not built
        spec, report = self.compile(edits[:1], patches={OTHER: dict(off=True), LEVEL: dict(script=False)})
        self.assertEqual((spec['dropStreams'], list(spec['streamMoves'])), ([OTHER], [LEVEL]))
        self.assertEqual(report['patches']['carried'], {LEVEL: dict(script=False)})
        # a level the export streams none of: noted, left out; a record of another shape: left out
        spec, report = self.compile(patches={'patch_farm': dict(off=True)})
        self.assertNotIn('dropStreams', spec)
        self.assertEqual(noted(report, 'patch-unknown'), ['patch-unknown'])
        _, report = compile_project(doc(patches={LEVEL: dict(off='yes')}), patch_scene())
        self.assertEqual(codes(report), ['patch-shape'])
        _, report = compile_project(doc(patches=[LEVEL]), patch_scene())
        self.assertEqual(codes(report), ['patch-shape'])

    def test_clear_map_wins_rule_6(self):
        edits = [dict(target=stream('XComLevelActor_41'), location=[960, -384, 0], rotation=[0, 0, 0]),
                 dict(target=stream('XComRebuildWorldDataVolume_0'), area=dict(centre=[960, 96, 0], radius=240))]
        spec, report = self.compile(edits, cleared={'patches': {}}, patches={LEVEL: dict(off=True)})
        self.assertTrue(spec['dropPatches'])
        self.assertFalse({'streamMoves', 'streamAreas', 'streamHides', 'dropStreams'} & set(spec))
        off, = [n for n in report['notes'] if n['code'] == 'patch-off']
        self.assertIn('cleared', off['message'])
        self.assertEqual(report['patches']['dropped'], [])

    def test_a_block_moved_by_hand_stays_where_it_was_put_rule_7(self):
        # the map's XComLevelActor_1 deleted takes its block _40 along (KB-39) ...
        spec, report = self.compile([dict(target=target('XComLevelActor_1'), deleted=True)])
        self.assertEqual(spec['streamHides'], {LEVEL: ['XComLevelActor_40']})
        # ... unless the project moved the block by hand: it stays where it was put, with a note
        moved = dict(target=stream('XComLevelActor_40'), location=[0, -384, 0], rotation=[0, 0, 0])
        for order in ([dict(target=target('XComLevelActor_1'), deleted=True), moved],
                      [moved, dict(target=target('XComLevelActor_1'), deleted=True)]):
            spec, report = self.compile(order)
            self.assertNotIn(LEVEL, spec.get('streamHides') or {})
            self.assertEqual([m['actor'] for m in spec['streamMoves'][LEVEL]], ['XComLevelActor_40'])
            self.assertEqual(noted(report, 'patch-helper-kept'), ['patch-helper-kept'])
            self.assertIn('stays where it was put', next(n['message'] for n in report['notes'] if n['code'] == 'patch-helper-kept'))

    def test_what_is_no_part_is_an_error_in_the_patchs_words(self):
        for bad, code, words in (
                (dict(target=stream('PointLight_4'), location=[0, 0, 0], rotation=[0, 0, 0]), 'stream-actor', 'lights nothing'),
                (dict(target=stream('XComLevelActor_99'), deleted=True), 'stream-actor', 'none of the parts'),
                (dict(target=stream('XComLevelActor_41'), location=[0, 0, 0], rotation=[0, 0, 0], sizeBy=[2, 2, 2]), 'size-kind', 'keeps its own size'),
                (dict(target=stream('XComLevelActor_41')), 'malformed', 'either deleted'),
                (dict(target=stream('XComLevelActor_41'), location=[0, 0], rotation=[0, 0, 0]), 'malformed', 'three numbers')):
            _, report = compile_project(doc([bad]), patch_scene())
            self.assertEqual(codes(report), [code], bad)
            self.assertIn(words, refused(report)[0]['message'])
            self.assertEqual(refused(report)[0]['record'], 'overrides[0]')

    def test_a_mission_levels_objects_go_as_before(self):
        # a stream of kind `mission` is none of this family's: stream_override reads it as it did
        s = patch_scene()
        s['streams']['URB_Bar_CNH'] = dict(kind='mission', objects=[], lights=[], missionObjects=[])
        _, report = compile_project(doc([dict(target=stream('XComLevelActor_41', level='URB_Bar_CNH'), deleted=True)]), s)
        self.assertEqual(codes(report), ['stream-actor'])
        self.assertIn('mission objects', refused(report)[0]['message'])

    def test_the_diagonal_marks_take_the_areas_as_the_project_has_them(self):
        # KB-22 (D5): a mark under patch_bar's area _0 is warned of; with the area deleted, moved off it, or its level
        # off, not; moved onto another mark, that one is
        s = patch_scene()
        corner = tile_corner(s['tileGrid'])
        at = lambda x, y: [corner[0] + 96 * (int((x - corner[0]) // 96) + 0.5), corner[1] + 96 * (int((y - corner[1]) // 96) + 0.5), corner[2] + 32]  # noqa: E731
        s['tactical'] = dict(floorTiles=[], diagonalCover=[])
        marks = dict(marks=[dict(at=at(960, 0), toward=[[1, 1]]), dict(at=at(2880, 0), toward=[[1, 1]])], removed=[])
        reworked = lambda report: [w['tiles'] for w in report['warnings'] if w['code'] == 'diagonal-mark-reworked']  # noqa: E731
        _, report = self.compile(s=s, diagonalCover=marks)
        self.assertEqual(len(reworked(report)), 1)
        for case in (dict(overrides=[dict(target=stream('XComRebuildWorldDataVolume_0'), deleted=True)]),
                     dict(overrides=[dict(target=stream('XComRebuildWorldDataVolume_0'), area=dict(centre=[1440, 0, 0], radius=100))]),
                     dict(overrides=[], patches={LEVEL: dict(off=True)}),
                     dict(overrides=[], cleared={'patches': {}})):
            _, report = self.compile(case.pop('overrides'), s=copy.deepcopy(s), diagonalCover=marks, **case)
            self.assertEqual(reworked(report), [], case)
        _, report = self.compile([dict(target=stream('XComRebuildWorldDataVolume_0'), area=dict(centre=[2880, 0, 0], radius=100))],
                                 s=s, diagonalCover=marks)
        self.assertEqual(len(reworked(report)), 1)
        self.assertEqual(reworked(report)[0][0][0], int((2880 - corner[0]) // 96))


if __name__ == '__main__':
    unittest.main()
