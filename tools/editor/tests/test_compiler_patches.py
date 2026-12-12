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
LADDERS = 'SeqAct_SetScale3D_1'
# patch_bar's three changes' runs, as the export reads them (the dumpsters' change leads on to the fences')
CHANGE_OPS = ['SeqAct_GetActorsTouchingVolume_1', 'SeqAct_AccessObjectList_3', CHANGE, 'SeqAct_GetActorsTouchingVolume_0',
              'SeqAct_AccessObjectList_0', 'SeqAct_AddDestructibleActorEvent_1']
FENCE_OPS = ['SeqAct_GetAllActors_1', 'SeqAct_GetAllActors_4', 'SeqAct_GetAllActors_0', 'SeqAct_AddInt_3', 'SeqAct_AddInt_4',
             'SeqAct_AddInt_2', 'SeqAct_ForLoop_1', 'SeqAct_AccessObjectList_2', FENCES]
LADDER_OPS = ['SeqAct_GetAllActors_3', 'SeqAct_AddInt_1', 'SeqAct_AddInt_0', 'SeqAct_ForLoop_0', 'SeqAct_AccessObjectList_1', LADDERS]
CHANGE_ENTRY = {'from': 'SeqAct_GetAllActors_2', 'output': 0, 'link': 1, 'to': 'SeqAct_GetActorsTouchingVolume_1'}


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
                           areas=['XComRebuildWorldDataVolume_1'], selects=[], uses=[], outside=[], ops=CHANGE_OPS,
                           entry=[CHANGE_ENTRY], next=[dict(op='SeqAct_GetAllActors_1', input=0)]),
                      dict(id=LADDERS, action='SetScale3D', names=[], areas=[], selects=[], uses=[], outside=['SeqAct_GetAllActors_2'],
                           ops=LADDER_OPS, next=[],
                           entry=[{'from': 'SeqAct_GetAllActors_2', 'output': 0, 'link': 0, 'to': 'SeqAct_GetAllActors_3'}]),
                      dict(id=FENCES, action='SetLOSBlocking', names=[], areas=[], selects=[], uses=[], outside=[], ops=FENCE_OPS,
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
        # the change cut out of the level's copy (Part E): the link into it pointed at what comes after it
        self.assertEqual(spec['streamScripts'], {LEVEL: dict(skip=[dict(
            id=CHANGE, folds=[], entry=[CHANGE_ENTRY], next=[dict(op='SeqAct_GetAllActors_1', input=0)], ops=CHANGE_OPS)])})
        need, = [n for n in report['notes'] if n['code'] == 'patch-needs']
        self.assertEqual((need['change'], need['parts'], need['areas']), (CHANGE, ['XComLevelActor_40'], []))
        self.assertIn('acts on XComLevelActor_40, which the project deletes', need['message'])
        self.assertIn('cut out of the level\'s copy', need['message'])
        self.assertEqual((report['patches']['skips'], report['patches']['needs']), ({LEVEL: [CHANGE]}, {LEVEL: [CHANGE]}))
        patch, native = native_split(spec)
        self.assertEqual((native['streamHides'], native['streamScripts']), (spec['streamHides'], spec['streamScripts']))
        self.assertFalse({'streamHides', 'streamScripts'} & set(patch))
        # a change the project already switches off is not said again, and cut once
        spec, report = self.compile([dict(target=stream('XComLevelActor_40'), deleted=True)], patches={LEVEL: dict(skip=[CHANGE])})
        self.assertEqual([s['id'] for s in spec['streamScripts'][LEVEL]['skip']], [CHANGE])
        self.assertEqual(noted(report, 'patch-needs'), [])
        self.assertEqual(report['patches']['switched'], {LEVEL: dict(skip=[CHANGE])})

    def test_a_change_that_names_a_kept_part_keeps_running_for_it_rule_1(self):
        # the change names two blocks (as patch_bar's dumpsters' does): with one deleted it keeps running for the other,
        # which the project keeps, and does nothing for the deleted one (rule 1 as played, EXP-141: the kept block went
        # with its dumpster, the deleted one's dumpster destroyed brought no warning); a note in the patch's words
        s = patch_scene()
        change = s['streams'][LEVEL]['script']['changes'][0]
        change.update(names=['XComLevelActor_40', 'XComLevelActor_41'], words='destroy-with',
                      values=dict(EventType='DestroyActor', EventTrigger='Destroyed'))
        spec, report = self.compile([dict(target=stream('XComLevelActor_40'), deleted=True)], s=copy.deepcopy(s))
        self.assertEqual(spec['streamHides'], {LEVEL: ['XComLevelActor_40']})
        self.assertNotIn('streamScripts', spec)
        self.assertEqual((noted(report, 'patch-needs'), warned(report), report['patches']['needs']), (['patch-needs-kept'], [], {}))
        note, = [n for n in report['notes'] if n['code'] == 'patch-needs-kept']
        self.assertEqual((note['change'], note['parts'], note['gone'], note['areas']),
                         (CHANGE, ['XComLevelActor_41'], ['XComLevelActor_40'], []))
        for words in ('keeps running for XComLevelActor_41, which the project keeps',
                      'in the game XComLevelActor_41 goes when the piece the change ties it to is destroyed',
                      'For XComLevelActor_40, which the project deletes, it does nothing'):
            self.assertIn(words, note['message'])
        # every part it names deleted: it acts for nothing, so it is cut, with no warning
        spec, report = self.compile([dict(target=stream('XComLevelActor_40'), deleted=True),
                                     dict(target=stream('XComLevelActor_41'), deleted=True)], s=copy.deepcopy(s))
        self.assertEqual([x['id'] for x in spec['streamScripts'][LEVEL]['skip']], [CHANGE])
        self.assertEqual(noted(report, 'patch-needs'), ['patch-needs'])
        self.assertNotIn('patch-needs-kept', warned(report) + noted(report, 'patch-needs-kept'))
        # it names none but the deleted one (the scene's own change): cut, no warning
        _, report = self.compile([dict(target=stream('XComLevelActor_40'), deleted=True)])
        self.assertEqual((noted(report, 'patch-needs'), warned(report)), (['patch-needs'], []))
        # the area it chooses by deleted (rule 2): cut whole, it no longer runs for either block: warned of, with the
        # two ways out, whether or not a block is deleted too
        _, report = self.compile([dict(target=stream('XComRebuildWorldDataVolume_1'), deleted=True)], s=copy.deepcopy(s))
        warning, = [w for w in report['warnings'] if w['code'] == 'patch-needs-kept']
        self.assertEqual((warning['parts'], warning['areas']), (['XComLevelActor_40', 'XComLevelActor_41'], ['XComRebuildWorldDataVolume_1']))
        self.assertIn('reset XComRebuildWorldDataVolume_1 to bring the change back', warning['message'])
        self.assertIn('XComLevelActor_40 and XComLevelActor_41 stay when the piece the change ties them to is destroyed', warning['message'])
        spec, report = self.compile([dict(target=stream('XComRebuildWorldDataVolume_1'), deleted=True),
                                     dict(target=stream('XComLevelActor_40'), deleted=True)], s=copy.deepcopy(s))
        self.assertEqual([x['id'] for x in spec['streamScripts'][LEVEL]['skip']], [CHANGE])
        warning, = [w for w in report['warnings'] if w['code'] == 'patch-needs-kept']
        self.assertEqual((warning['parts'], warning['gone'], warning['areas']),
                         (['XComLevelActor_41'], ['XComLevelActor_40'], ['XComRebuildWorldDataVolume_1']))
        for words in ('cut whole with XComLevelActor_40 and XComRebuildWorldDataVolume_1, which the project deletes',
                      'no longer runs for XComLevelActor_41 either', 'Delete XComLevelActor_41 too'):
            self.assertIn(words, warning['message'])
        # a block the compiler takes out by itself (its map piece deleted: rule 7's helper) is none the project keeps:
        # the change acts for nothing, cut with no warning
        _, report = self.compile([dict(target=stream('XComLevelActor_41'), deleted=True), dict(target=target('XComLevelActor_1'), deleted=True)],
                                 s=copy.deepcopy(s))
        self.assertNotIn('patch-needs-kept', warned(report) + noted(report, 'patch-needs-kept'))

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
        # the other level, off, leaves this one's edits as they are, its script switched off among them
        spec, report = self.compile(edits[:1], patches={OTHER: dict(off=True), LEVEL: dict(script=False)})
        self.assertEqual((spec['dropStreams'], list(spec['streamMoves'])), ([OTHER], [LEVEL]))
        self.assertEqual(spec['streamScripts'], {LEVEL: dict(off=True, events=['Main_Sequence.SeqEvent_LevelLoaded_0'])})
        self.assertEqual(report['patches']['switched'], {LEVEL: dict(script=False)})
        # a level off keeps its script's switches for when it is on again, and builds none of them
        spec, report = self.compile(patches={LEVEL: dict(off=True, script=False, skip=[FENCES])})
        self.assertNotIn('streamScripts', spec)
        self.assertEqual(noted(report, 'patch-script-off') + noted(report, 'patch-change-off'), [])
        # a level the export streams none of: noted, left out; a record of another shape: left out
        spec, report = self.compile(patches={'patch_farm': dict(off=True)})
        self.assertNotIn('dropStreams', spec)
        self.assertEqual(noted(report, 'patch-unknown'), ['patch-unknown'])
        _, report = compile_project(doc(patches={LEVEL: dict(off='yes')}), patch_scene())
        self.assertEqual(codes(report), ['patch-shape'])
        _, report = compile_project(doc(patches=[LEVEL]), patch_scene())
        self.assertEqual(codes(report), ['patch-shape'])

    def test_a_change_switched_off_is_cut_and_the_script_off_is_its_events_part_e(self):
        # the fences' change off: its one link in written None (it ends its branch), its runs' ops named for the read-back
        spec, report = self.compile(patches={LEVEL: dict(skip=[FENCES])})
        self.assertEqual(spec['streamScripts'], {LEVEL: dict(skip=[dict(
            id=FENCES, folds=[], entry=[{'from': 'SeqAct_AddDestructibleActorEvent_1', 'output': 0, 'link': 0, 'to': 'SeqAct_GetAllActors_1'}],
            next=[], ops=FENCE_OPS)])})
        self.assertEqual(noted(report, 'patch-change-off'), ['patch-change-off'])
        self.assertEqual(native_split(spec)[1]['streamScripts'], spec['streamScripts'])
        self.assertNotIn('streamScripts', native_split(spec)[0])
        self.assertTrue(report['ok'] and not warned(report))
        # the whole script off: every event it runs from
        spec, report = self.compile(patches={LEVEL: dict(script=False, skip=[FENCES])})
        self.assertEqual(spec['streamScripts'], {LEVEL: dict(off=True, events=['Main_Sequence.SeqEvent_LevelLoaded_0'])})
        self.assertEqual((noted(report, 'patch-script-off'), report['patches']['scriptsOff']), (['patch-script-off'], [LEVEL]))
        # a change the export lacks, a script the export reads as one, a level with no script: noted, left out
        spec, report = self.compile(patches={LEVEL: dict(skip=['SeqAct_Nothing_9', FENCES])})
        self.assertEqual([s['id'] for s in spec['streamScripts'][LEVEL]['skip']], [FENCES])
        self.assertEqual(noted(report, 'patch-unknown'), ['patch-unknown'])
        s = patch_scene()
        s['streams'][OTHER]['script'] = dict(event='Main_Sequence.SeqEvent_LevelLoaded_0', enabled=True, whole=True, why='latent',
                                             events=['Main_Sequence.SeqEvent_LevelLoaded_0'], changes=[dict(id=FENCES)], left=[])
        spec, report = self.compile(s=s, patches={OTHER: dict(skip=[FENCES])})
        self.assertNotIn('streamScripts', spec)
        self.assertIn('read as one change (latent)', next(n['message'] for n in report['notes'] if n['code'] == 'patch-whole'))
        spec, report = self.compile(s=s, patches={OTHER: dict(script=False)})
        self.assertEqual(spec['streamScripts'], {OTHER: dict(off=True, events=['Main_Sequence.SeqEvent_LevelLoaded_0'])})
        spec, report = self.compile(patches={OTHER: dict(script=False)})
        self.assertNotIn('streamScripts', spec)
        self.assertIn('the export reads none of', next(n['message'] for n in report['notes'] if n['code'] == 'patch-unknown'))
        # cleared, nothing of it is built
        spec, report = self.compile(cleared={'patches': {}}, patches={LEVEL: dict(skip=[FENCES])})
        self.assertNotIn('streamScripts', spec)

    def test_two_changes_in_a_row_are_one_edit_folded(self):
        # the dumpsters' change and the fences' after it: the dumpsters' way in leads where the fences' leads (nowhere),
        # and the fences' own link, in an op the cut leaves unreached, is no edit of its own
        spec, report = self.compile(patches={LEVEL: dict(skip=[CHANGE, FENCES])})
        self.assertEqual(spec['streamScripts'], {LEVEL: dict(skip=[dict(
            id=CHANGE, folds=[FENCES], entry=[CHANGE_ENTRY], next=[], ops=CHANGE_OPS + FENCE_OPS)])})
        self.assertEqual(report['patches']['skips'], {LEVEL: sorted([CHANGE, FENCES])})
        # the fences' block deleted (rule 1) with the fences switched off by hand: the same one edit
        spec, report = self.compile([dict(target=stream('XComLevelActor_40'), deleted=True)], patches={LEVEL: dict(skip=[FENCES])})
        self.assertEqual([(s['id'], s['folds']) for s in spec['streamScripts'][LEVEL]['skip']], [(CHANGE, [FENCES])])
        # and the ladders', on the other branch, beside them: an edit of its own
        spec, report = self.compile(patches={LEVEL: dict(skip=[LADDERS, CHANGE, FENCES])})
        self.assertEqual([(s['id'], s['folds'], s['next']) for s in spec['streamScripts'][LEVEL]['skip']],
                         [(CHANGE, [FENCES], []), (LADDERS, [], [])])

    def test_the_folding_of_chains_forks_and_branches(self):
        from patch_edits import fold

        def change(cid, src, to, nexts, ops, link=0, output=0):
            return dict(id=cid, entry=[{'from': src, 'output': output, 'link': link, 'to': to}],
                        next=[dict(op=o, input=0) for o in nexts], ops=ops)
        # a line: event -> A (a1 a2) -> B (b1) -> C (c1) -> d; A and C cut alone, then B and C together, then all three
        a, b, c = (change('A', 'Event', 'a1', ['b1'], ['a1', 'a2']), change('B', 'a2', 'b1', ['c1'], ['b1']),
                   change('C', 'b1', 'c1', ['d'], ['c1']))
        line = [a, b, c]
        self.assertEqual([(e['id'], e['next'], e['folds']) for e in fold(line, ['A', 'C'])],
                         [('A', [dict(op='b1', input=0)], []), ('C', [dict(op='d', input=0)], [])])
        self.assertEqual([(e['id'], e['next'], e['folds'], e['ops']) for e in fold(line, ['B', 'C'])],
                         [('B', [dict(op='d', input=0)], ['C'], ['b1', 'c1'])])
        self.assertEqual([(e['id'], e['next'], e['folds']) for e in fold(line, ['C', 'B', 'A'])],
                         [('A', [dict(op='d', input=0)], ['B', 'C'])])
        # a fork after A (to b1 and x1), B ending its branch: A's way in to x1 alone with B cut too; to both without
        fork = [change('A', 'Event', 'a1', ['b1', 'x1'], ['a1']), change('B', 'a1', 'b1', [], ['b1']),
                change('X', 'a1', 'x1', ['y'], ['x1'])]
        self.assertEqual(fold(fork, ['A', 'B'])[0]['next'], [dict(op='x1', input=0)])
        self.assertEqual(fold(fork, ['A'])[0]['next'], [dict(op='b1', input=0), dict(op='x1', input=0)])
        self.assertEqual(fold(fork, ['A', 'B', 'X'])[0]['next'], [dict(op='y', input=0)])
        # like branches of one fork (one change, its entry a link to each), after A: cut with A, nothing is left
        sib = dict(id='S', entry=[{'from': 'a1', 'output': 0, 'link': 0, 'to': 's1'}, {'from': 'a1', 'output': 0, 'link': 1, 'to': 's2'}],
                   next=[], ops=['s1', 's2'])
        self.assertEqual([(e['id'], e['next'], e['folds']) for e in fold([change('A', 'Event', 'a1', ['s1', 's2'], ['a1']), sib], ['A', 'S'])],
                         [('A', [], ['S'])])
        # a change cut alone after a kept one: its own edit, entered from the kept one's op
        self.assertEqual([e['id'] for e in fold(fork, ['B'])], ['B'])
        # changes that lead into each other: refused
        loop = [change('A', 'b1', 'a1', ['b1'], ['a1']), change('B', 'a1', 'b1', ['a1'], ['b1'])]
        with self.assertRaises(ValueError):
            fold(loop + [change('C', 'Event', 'c1', ['a1'], ['c1'])], ['C', 'A', 'B'])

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
