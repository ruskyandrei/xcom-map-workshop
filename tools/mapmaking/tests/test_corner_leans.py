"""Corner leans (corner_leans.py: the cover audit's fourth list and the two sides cover why explains), on made-up builds
whose tiles the game's own tile build works out (checks_fixtures.Build): a wall's full shield whose lean a corner 1.5
past the game's probe holds, in each of the four directions and on both sides, restored by bringing the joint back to
the tile line; one position missing both; the controls that must not be listed (a continuous wall, a filled side, a
drop, a floor the visiting order rejects, a lane the far tile's bit closes, a diagonal mark, a working lean) and a prop
backed by a wall that loses its high cover when the wall goes too far; then through the command for a map and for a
prefab's test: the rows with the build's identity, the comparison with the build before, cover why's two sides, and
nothing written into a package or the project, on a check that fails or goes stale too. No game install is read."""
import copy
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

import checks_fixtures as fx
import mapmaking_fixtures as mfx
import prefab_fixtures as pfx
import spine_fixtures as sf
from command_results import Result
import corner_leans as cl
import cover_checks as cc
import map_runs
import mapmaker
import prefab_commands
import project_checks as pc
import tile_rule
import tile_sight
import workspace

M = fx.tile_middle(7, 7)
SOLDIER = (7, 7, 0)
HALF = 12.0             # half a wall's thickness
OVER = 69.5             # the corner's outer face 1.5 past the probe: it first clears at 70, a clearance of 2
FIXED = 60.0            # the joint on the tile line: the probe at 68 is clear
# (turns, mirrored) of the made-up yard: the face the soldier is covered toward, and the side the corner holds
WAYS = {(0, False): ('N', 'left'), (0, True): ('N', 'right'), (1, False): ('E', 'left'), (1, True): ('E', 'right'),
        (2, False): ('S', 'left'), (2, True): ('S', 'right'), (3, False): ('W', 'left'), (3, True): ('W', 'right')}


def placed(lo, hi, turns=0, mirrored=False):
    """A box given about the soldier's tile middle (the cover along +y, the lean along +x) in the world: mirrored
    across x, then turned a quarter `turns` times."""
    corners = []
    for x0 in (lo[0], hi[0]):
        for y0 in (lo[1], hi[1]):
            x, y = (-x0 if mirrored else x0), y0
            for _ in range(turns):
                x, y = -y, x
            corners.append((x, y))
    xs, ys = [c[0] for c in corners], [c[1] for c in corners]
    return [M[0] + min(xs), M[1] + min(ys), lo[2]], [M[0] + max(xs), M[1] + max(ys), hi[2]]


def yard(face=OVER, turns=0, mirrored=False, both=False, walls=None, more=(), at=None):
    """The Built of a yard: a front wall 24 thick whose near face stands 36 past the
    soldier's tile middle (its full cover), joined at its end to a side wall running away from the soldier, the
    corner's outer face `face` along the lean's way; `both`: a booth, a side wall at each end; `walls` in place of the
    two; `more`: [(name, lo, hi, cls)] besides, all given about the soldier's tile; `at`: the front wall's place, as its
    record has it."""
    b = fx.Build()
    b.ground()
    joint = face - HALF
    if walls is None:
        # (the side walls start behind the front wall, so the probe meets the front wall's face first)
        walls = [('front wall', (-face if both else -300.0, 36, 3), (face, 60, 259)), ('side wall', (joint - HALF, 60, 3), (face, 300, 259))]
        if both:
            walls.append(('far side wall', (-face, 60, 3), (-joint + HALF, 300, 259)))
    for name, lo, hi in walls:
        a, z = placed(lo, hi, turns, mirrored)
        b.box(name, 'XComDecoFracLevelActor', a, z, at=at if name == 'front wall' and at else None)
    for name, lo, hi, cls in more:
        a, z = placed(lo, hi, turns, mirrored)
        b.box(name, cls, a, z)
    return cc.Built(loaded=b.bake(), poses=b.poses)


def review(rows):
    return [r for r in rows if r['review']]


class Corners(unittest.TestCase):
    def test_a_corner_too_long_in_every_direction_and_on_both_sides(self):
        for (turns, mirrored), (face, side) in WAYS.items():
            with self.subTest(turns=turns, mirrored=mirrored):
                before = yard(OVER, turns, mirrored)
                rows, coverage = cl.scan(before)
                [row] = review(rows)
                self.assertEqual((row['tile'], row['face'], row['side'], row['kind'], row['confidence']), (list(SOLDIER), face, side, 'overrun', 'high'))
                self.assertEqual((row['clearAt'], row['clearance'], row['rule']['reason'], row['blocker']['piece']), (70, 2, tile_rule.FORWARD, 'front wall'))
                self.assertEqual((row['stored']['cover'], row['stored']['lean'], row['rule']['lean']), ('high', False, False))
                e = tile_rule.TABLE[[t['name'] for t in tile_rule.TABLE].index(face)]
                way = cl.side_way([t['name'] for t in tile_rule.TABLE].index(face), side)
                self.assertEqual(row['leanTile'], [SOLDIER[0] + way[0], SOLDIER[1] + way[1], 0])
                self.assertEqual(row['eyeTile'], [SOLDIER[0] + way[0], SOLDIER[1] + way[1], 1])
                self.assertEqual(row['laneTiles'][0], [row['eyeTile'][0] + e['d'][0], row['eyeTile'][1] + e['d'][1], 1])
                self.assertEqual((row['lane'], row['seen']['with'], row['seen']['method']), (6, 6, 'tile walk'))
                self.assertGreaterEqual(row['seen']['newly'], 5)         # (the tile walk's ties let the eye see one in some ways)
                self.assertEqual((coverage['candidates'], coverage['positions'], coverage['gainedSight']), (1, 1, 1))
                # the joint brought back to the tile line: that side alone gained, and no candidate left
                after = yard(FIXED, turns, mirrored)
                rows, coverage = cl.scan(after)
                self.assertEqual(review(rows), [])
                self.assertTrue(after.ld.cover[SOLDIER] & e[side])
                self.assertEqual(cl.changes(cl.words_of(before), cl.words_of(after)),
                                 [dict(tile=list(SOLDIER), what='lean gained', face=face, side=side)])

    def test_one_position_missing_both_sides(self):
        built = yard(OVER, both=True)
        rows, coverage = cl.scan(built)
        self.assertEqual(sorted((tuple(r['tile']), r['face'], r['side']) for r in review(rows)), [(SOLDIER, 'N', 'left'), (SOLDIER, 'N', 'right')])
        self.assertEqual((coverage['candidates'], coverage['positions']), (2, 1))
        self.assertEqual(review(cl.scan(yard(FIXED, both=True))[0]), [])

    def test_a_row_says_everything_it_was_built_from(self):
        built = yard(OVER)
        [row] = review(cl.scan(built)[0])
        for field in ('tile', 'face', 'faceToward', 'side', 'sideToward', 'leanTile', 'eyeTile', 'stored', 'rule', 'blocker', 'probe',
                      'ground', 'lateral', 'clearAt', 'clearance', 'lane', 'laneTiles', 'seen', 'kind', 'confidence', 'review'):
            self.assertIn(field, row)
        self.assertEqual(row['probe']['start'], [M[0] + 68.0, M[1] - 5.0, 99.0])
        self.assertEqual(row['ground'], dict(z=3.0, floor=3.0, difference=0.0, holder=[8, 7, 0], holderFloor=True))
        json.dumps(row)         # (every value is JSON's)
        words = cl.row_words(row)
        self.assertIn('(7, 7, 0): full cover toward +Y (N), no lean toward +X', words)
        self.assertIn('it first clears at 70, 2 past the game\'s 68', words)
        self.assertIn('0 seen now, 6 with this lean', words)


class Controls(unittest.TestCase):
    """What the scan must not list as a corner lean, each with the reason it keeps."""

    def soldier_rows(self, built):
        rows, coverage = cl.scan(built)
        return [r for r in rows if tuple(r['tile']) == SOLDIER], rows, coverage

    def test_a_continuous_wall(self):
        built = yard(walls=[('front wall', (-300.0, 36, 3), (300.0, 60, 259))])
        mine, rows, coverage = self.soldier_rows(built)
        self.assertEqual((mine, review(rows)), ([], []))
        self.assertGreaterEqual(coverage['excluded']['laneClosed'], 2)     # (the wall closes the lane ahead of both sides)

    def test_a_filled_side(self):
        built = yard(more=[('crate stack', (50, -46, 3), (142, 30, 200), 'XComLevelActor')])
        self.assertFalse(built.ld.flags[(8, 7, 0)] & tile_rule.FLOOR)
        mine, rows, coverage = self.soldier_rows(built)
        self.assertEqual((mine, review(rows)), ([], []))
        self.assertGreaterEqual(coverage['excluded']['noFloorBeside'], 1)

    def test_a_drop(self):
        # the soldier's row stands on a platform 44 over the yard, ending at the tile line: the lean has no ground
        built = yard(FIXED, more=[('platform', (-300, -48, 3), (48, 36, 47), 'XComLevelActor')])
        [left] = self.soldier_rows(built)[0]            # (the lane of its right side is the wall's)
        self.assertEqual((left['kind'], left['rule']['reason'], left['ground']['z']), ('floor', tile_rule.NO_GROUND, None))
        self.assertFalse(left['review'])
        rows, coverage = cl.scan(built)
        self.assertEqual(review(rows), [])
        self.assertGreaterEqual(coverage['excluded']['floor'], 1)

    def test_a_floor_the_visiting_order_rejects(self):
        # the lean toward -X (mirrored), over a tile the build visits first, whose floor a beam over it takes away
        built = yard(mirrored=True, more=[('beam', (50, -46, 130), (142, 30, 150), 'XComLevelActor')])
        self.assertFalse(built.ld.flags[(6, 7, 0)] & tile_rule.FLOOR)
        mine, rows, coverage = self.soldier_rows(built)
        self.assertEqual((mine, review(rows)), ([], []))
        self.assertGreaterEqual(coverage['excluded']['noFloorBeside'], 1)
        # cover why's side says what the rule found there
        row = cl.Leans(built).side(SOLDIER, 0, 'right', built.ld.cover[SOLDIER])
        self.assertEqual((row['kind'], row['rule']['failed']), ('floor', [tile_rule.FORWARD, tile_rule.ORDER]))
        self.assertEqual((row['ground']['holder'], row['ground']['holderFloor']), ([6, 7, 0], False))

    def test_a_lane_the_far_tile_closes(self):
        built = yard()
        built.ld.flags[(8, 8, 1)] |= tile_sight.SIGHT[(0, -1, 0)]      # (its own bit toward the step-out tile)
        mine, rows, coverage = self.soldier_rows(built)
        self.assertEqual((mine, review(rows)), ([], []))
        self.assertGreater(coverage['excluded']['laneClosed'], cl.scan(yard())[1]['excluded']['laneClosed'])

    def test_a_diagonal_mark(self):
        built = yard()
        built.ld.cover[SOLDIER] |= tile_rule.DIAGONAL
        rows, coverage = cl.scan(built)
        self.assertEqual(review(rows), [])
        self.assertEqual(coverage['diagonalTiles'], 1)
        # what was left out keeps its reason in the answer: never a silent pass
        result = Result('check cover', 'made')
        cl.report(result, rows, coverage, key='made')
        [note] = [f for f in result.findings if f['code'] == 'corner-leans']
        self.assertIn('1 tile(s) of diagonal cover', note['message'])
        self.assertIn('%d the lane ahead of the step-out closed at its first edge' % coverage['excluded']['laneClosed'], note['message'])
        self.assertIn('%d a lateral obstruction' % coverage['excluded']['lateral'], note['message'])
        self.assertIn('mapmaker cover why made <i> <j> <level>', note['message'])

    def test_a_working_lean(self):
        built = yard(FIXED)
        self.assertTrue(built.ld.cover[SOLDIER] & tile_rule.TABLE[0]['left'])
        rows, coverage = cl.scan(built)
        self.assertEqual(review(rows), [])
        row = cl.Leans(built).side(SOLDIER, 0, 'left', built.ld.cover[SOLDIER])
        self.assertEqual((row['kind'], row['rule']['reason']), ('lean', tile_rule.CLEAR))

    def test_the_stored_tiles_and_the_rule_differ(self):
        # a build that stored no lean where the rule gives one: listed apart, never as a corner
        built = yard(FIXED)
        built.ld.cover[SOLDIER] &= ~tile_rule.TABLE[0]['left']
        rows, coverage = cl.scan(built)
        self.assertEqual(review(rows), [])
        [row] = [r for r in rows if r['kind'] == 'stored-differs']
        self.assertEqual((row['tile'], row['side'], row['rule']['lean'], coverage['storedDiffers']), (list(SOLDIER), 'left', True, 1))
        result = Result('check cover', 'made')
        cl.report(result, rows, coverage)
        self.assertEqual([f['code'] for f in result.findings if f['level'] == 'judge'], ['lean-stored-differs'])

    def test_a_prop_backed_by_a_wall_moved_too_far(self):
        # a low crate east of the side wall, on (8, 9): the tile past it, (9, 9), takes its high cover from the side
        # wall behind the crate, within the height sweep's reach. Bringing the corner to 67.5 restores the lean and
        # keeps that; bringing it to the tile line (60) restores the lean and turns (9, 9) low.
        crate = [('crate', (100, 150, 3), (140, 234, 63), 'XComDestructibleActor')]
        before = yard(OVER, more=crate)
        prop = (9, 9, 0)
        e = tile_rule.TABLE[2]
        self.assertEqual(before.ld.cover[prop] & (e['cover'] | e['low']), e['cover'])      # (full, toward -X)
        self.assertEqual(len(review(cl.scan(before)[0])), 1)
        enough = yard(67.5, more=crate)
        self.assertEqual(review(cl.scan(enough)[0]), [])
        self.assertEqual(cl.changes(cl.words_of(before), cl.words_of(enough)), [dict(tile=list(SOLDIER), what='lean gained', face='N', side='left')])
        far = yard(FIXED, more=crate)
        found = cl.changes(cl.words_of(before), cl.words_of(far))
        self.assertIn(dict(tile=list(prop), what='high to low', face='E', side=None), found)
        self.assertIn(dict(tile=list(SOLDIER), what='lean gained', face='N', side='left'), found)
        result = Result('check cover', 'made')
        cl.report_changes(result, found, 'the run before')
        [lost] = [f for f in result.findings if f['code'] == 'cover-lost']
        self.assertEqual(lost['level'], 'judge')
        self.assertIn('(9, 9, 0) high to low (E)', lost['message'])
        self.assertEqual(result.data['coverChanges']['since'], 'the run before')

    def test_the_scan_writes_nothing(self):
        built = yard()
        flags, cover, floors = copy.deepcopy(built.ld.flags), copy.deepcopy(built.ld.cover), dict(built.ld.floors)
        cl.scan(built)
        self.assertEqual((built.ld.flags, built.ld.cover, built.ld.floors), (flags, cover, floors))

    def test_the_rule_is_asked_once_a_direction_and_only_where_a_side_is_kept(self):
        # the scan never works a whole map out again: the rule runs only for a direction with a side that has a floor
        # beside it and an open lane, once however many of its sides are kept
        built = yard(both=True)
        asked, real = [], tile_rule.direction

        def counted(world, tiles, tile, i, *args):
            asked.append((tuple(tile), i))
            return real(world, tiles, tile, i, *args)
        with mock.patch.object(tile_rule, 'direction', counted):
            rows, coverage = cl.scan(built)
        self.assertEqual(len(asked), len(set(asked)))
        self.assertEqual(set(asked), {(tuple(r['tile']), [e['name'] for e in tile_rule.TABLE].index(r['face'])) for r in rows})
        self.assertLess(len(asked), coverage['highDirections'])


# ---- through the command ---------------------------------------------------------------------------------------------

def tree(*folders):
    """{path: SHA-256} of every file under the folders: what a check must leave as it was."""
    out = {}
    for folder in folders:
        for p in sorted(Path(folder).rglob('*')):
            if p.is_file():
                out[str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


class Command(mfx.Computer):
    """check cover and cover why on a map's builds, the corner made up behind the command's reading of the package."""

    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.d = fx.doc(output=dict(shipAs='MadeYard', patch='MadeYard_patch'))
        fx.ground(self.d, self.d.sources)
        a, _ = placed((-300.0, 36, 3), (OVER, 60, 259))
        [self.wall] = self.d.piece('wall donor', a[0], a[1], a[2], tag='garage front wall')
        self.wall_at = [a[0], a[1], a[2]]
        self.folder = map_runs.MapFolder(self.ws, 'made')
        self.document = self.save(1)
        self.folder.write_record(id=self.document['id'], name='Made Yard', map='MadeMap')

    def save(self, revision, **more):
        """The project saved as the workspace's store keeps it, and a quick build attempt of it: (document, run)."""
        document = dict(self.d.document(), revision=revision, **more)
        data = json.dumps(document, indent=1).encode('utf-8')
        self.ws.projects.mkdir(parents=True, exist_ok=True)
        (self.ws.projects / 'Made Yard.json').write_bytes(data)
        self.run = map_runs.attempt_run(self.folder, self.folder.new_run().keep_saved(data), data, quick=True)
        sf.built_attempt(self.run, self.ws.builds, 'att-%d' % revision)
        return document

    def main(self, built, *argv, scan=None):
        out, real, err, real_err = io.StringIO(), sys.stdout, io.StringIO(), sys.stderr
        sys.stdout, sys.stderr = out, err
        try:
            with mock.patch.object(pc.game_scene, 'scene_of', return_value=self.d.scene), \
                    mock.patch.object(cc, 'Built', return_value=built), \
                    mock.patch.object(cl, 'scan', scan or cl.scan):
                code = mapmaker.main([*argv, '--workspace', str(self.ws.root), '--json'])
        finally:
            sys.stdout, sys.stderr = real, real_err
        return code, json.loads(out.getvalue())

    def corner(self, face):
        return yard(face, at=self.wall_at)

    def test_why_reports_the_stored_cover_point_separately_from_the_floor(self):
        built = self.corner(OVER)
        floor = list(built.view().floor[SOLDIER]['loc'])
        point = (floor[0], floor[1] + 20.625, floor[2] - 19)
        built.ld.location = {SOLDIER: point}
        code, answer = self.main(built, 'cover', 'why', 'made', *map(str, SOLDIER), '0', '0', '0')
        self.assertEqual(code, 0)
        covered, empty = answer['data']['tiles']
        self.assertEqual(covered['floorPoint'], floor)
        self.assertEqual(covered['coverPoint'], list(point))
        self.assertIn('cover point (%.2f, %.2f, %.2f)' % point, answer['summary'])
        self.assertIsNone(empty['coverPoint'])

    def test_a_corner_listed_then_restored(self):
        first = self.run
        before = tree(self.ws.builds, self.ws.projects)
        code, answer = self.main(self.corner(OVER), 'check', 'cover', 'made')
        self.assertEqual((code, answer['status']), (0, 'ok'), answer.get('summary'))
        self.assertEqual(tree(self.ws.builds, self.ws.projects), before)        # (nothing written into the package or the project)
        [item] = [f for f in answer['findings'] if f['code'] == 'corner-lean']
        self.assertEqual((item['level'], item['where'], item['side'], item['confidence']), ('judge', list(SOLDIER), 'left', 'high'))
        [row] = [r for r in answer['data']['leans'] if r['review']]
        upk = (self.ws.builds / 'MadeYard' / 'CookedPCConsole' / 'MadeYard.upk').read_bytes()
        self.assertEqual({k: row[k] for k in ('project', 'revision', 'packageSha256', 'buildRun', 'attempt', 'mode', 'current')},
                         dict(project=self.document['id'], revision=1, packageSha256=hashlib.sha256(upk).hexdigest(), buildRun=first.name,
                              attempt='att-1', mode='quick', current=True))
        self.assertEqual(row['projectSha256'], answer['data']['inspected']['sha256'])
        self.assertEqual((row['blocker']['piece'], row['blocker']['record']), ('front wall', pc.short(self.wall)))
        self.assertEqual(answer['data']['coverage']['leans']['candidates'], 1)
        self.assertIn('1 corner leans to review', answer['summary'])
        self.assertIn('mapmaker cover why made <i> <j> <level> explains both sides', answer['next'])
        self.assertTrue(first.path('cover-words.json').is_file())
        self.assertIn('no earlier build keeps', next(f['message'] for f in answer['findings'] if f['code'] == 'cover-changes'))
        kept = json.loads(first.path('cover-check-report.json').read_text(encoding='utf-8'))
        self.assertEqual(kept['data']['leans'], answer['data']['leans'])
        # cover why explains both sides of each way
        code, answer = self.main(self.corner(OVER), 'cover', 'why', 'made', *map(str, SOLDIER))
        self.assertEqual(code, 0)
        text = answer['summary']
        self.assertIn('left, stepping +X to (8, 7, 0): no lean (forward hit): the probe 68 to the side', text)
        self.assertIn('meets front wall = %s ' % pc.short(self.wall), text)
        self.assertIn('it first clears at 70, 2 past the game\'s 68', text)
        self.assertIn('right, stepping -X to (6, 7, 0): no lean (forward hit)', text)
        [way] = [w for w in answer['data']['tiles'][0]['ways'] if w['face'] == 'N']
        self.assertEqual([(s['side'], s['kind']) for s in way['sides']], [('left', 'overrun'), ('right', 'obstacle')])
        # the joint brought back and built again: no candidate, the lean gained since the first build, nothing lost
        self.save(2, name='Made Yard')
        code, answer = self.main(self.corner(FIXED), 'check', 'cover', 'made')
        self.assertEqual(code, 0)
        self.assertEqual([f for f in answer['findings'] if f['code'] in ('corner-lean', 'cover-lost')], [])
        changes = answer['data']['coverChanges']
        self.assertEqual((changes['since'], changes['changes']), (first.name, [dict(tile=list(SOLDIER), what='lean gained', face='N', side='left')]))
        code, answer = self.main(self.corner(FIXED), 'cover', 'why', 'made', *map(str, SOLDIER))
        self.assertIn('left, stepping +X to (8, 7, 0): lean (clear); stored: lean', answer['summary'])

    def test_a_check_that_fails_or_goes_stale_writes_nothing(self):
        before = tree(self.ws.projects)
        package = tree(self.ws.builds / 'MadeYard')

        def failing(*args):
            raise ValueError('unreadable tiles')
        real_err = sys.stderr
        code, answer = self.main(self.corner(OVER), 'check', 'cover', 'made', scan=failing)
        sys.stderr = real_err
        self.assertEqual((code, [f['code'] for f in answer['findings'] if f['level'] == 'error']), (1, ['part-failed']))
        self.assertIsNone(answer['data']['coverage']['leans'])
        self.assertEqual((tree(self.ws.projects), tree(self.ws.builds / 'MadeYard')), (before, package))
        # a build that replaces the package while the scan reads: a conflict, never a pass; only that build wrote
        replaced, real = [], cl.scan

        def meanwhile(*args):
            found = real(*args)
            replaced.append(sf.write_package(self.ws.builds, self.document['id'], 1, 'att-9', variant='MadeYard'))
            return found
        code, answer = self.main(self.corner(OVER), 'check', 'cover', 'made', scan=meanwhile)
        self.assertEqual(answer['status'], 'conflict', (answer.get('summary'), answer.get('findings')))
        self.assertEqual((code, answer['status'], answer['data']['code']), (3, 'conflict', 'stale-build'))
        self.assertEqual(self.folder.run(self.run.name).record['checks']['cover']['status'], 'stale')
        self.assertEqual(tree(self.ws.projects), before)
        blob = ('a quick build of revision 1, attempt att-9').encode()
        self.assertEqual(tree(self.ws.builds / 'MadeYard')[str(self.ws.builds / 'MadeYard' / 'CookedPCConsole' / 'MadeYard.upk')],
                         hashlib.sha256(blob).hexdigest())
        # a save since the build: the check refuses it before reading anything
        self.save(2)
        (self.ws.projects / 'Made Yard.json').write_bytes(json.dumps(dict(self.d.document(), revision=3)).encode('utf-8'))
        before = tree(self.ws.builds, self.ws.projects)
        code, answer = self.main(self.corner(OVER), 'check', 'cover', 'made')
        self.assertEqual((code, answer['data']['code']), (3, 'stale-save'))
        self.assertEqual(tree(self.ws.builds, self.ws.projects), before)


class Help(unittest.TestCase):
    def help(self, *argv):
        out, real = io.StringIO(), sys.stdout
        sys.stdout = out
        try:
            with self.assertRaises(SystemExit):
                mapmaker.main([*argv, '--help'])
        finally:
            sys.stdout = real
        return ' '.join(out.getvalue().split())

    def test_the_help_names_the_rows_and_the_two_sides(self):
        text = self.help('check', 'cover')
        for words in ('Four lists', '4. corner leans', 'corner-lean, never a fault', 'lean-stored-differs', 'Each side is a row in data.leans',
                      'packageSha256, buildRun', 'clearAt', 'data.coverChanges', 'Nothing is written into a package or the project',
                      'explains a tile, both sides of each way'):
            self.assertIn(words, text)
        text = self.help('cover', 'why')
        for words in ('both its sides', 'a forward hit: what the probe 68 to the side meets and where it first clears', 'data.tiles',
                      '--prefab <name>'):
            self.assertIn(words, text)


class Prefab(mfx.Computer):
    """check cover --prefab and cover why --prefab on a prefab's test builds, the same corner made up behind them."""

    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = pfx.Stand(self, self.ws)
        self.dock = self.stand.add_prefab(pfx.prefab_document(name='Loading Dock'))
        self.d = fx.doc()

    def tested(self):
        result = prefab_commands.test(self.ws, self.stand.client, 'Loading Dock', quick=True)
        self.assertEqual(result.outcome(), 'ok', result.lines())
        return result.data['test']

    def check(self, built, *argv):
        out, real = io.StringIO(), sys.stdout
        sys.stdout = out
        try:
            with self.stand.serving(), mock.patch.object(pc.game_scene, 'scene_of', return_value=self.d.scene), \
                    mock.patch.object(cc, 'Built', return_value=built):
                code = mapmaker.main([*argv, '--workspace', str(self.ws.root), '--json'])
        finally:
            sys.stdout = real
        return code, json.loads(out.getvalue())

    def test_a_prefabs_corner_listed_then_restored(self):
        first = self.tested()
        code, answer = self.check(yard(OVER), 'check', 'cover', '--prefab', 'Loading Dock')
        self.assertEqual(code, 0, answer.get('summary'))
        [row] = [r for r in answer['data']['leans'] if r['review']]
        self.assertEqual({k: row[k] for k in ('project', 'prefab', 'revision', 'buildRun', 'mode', 'translation', 'stageTile')},
                         dict(project=self.dock['id'], prefab='Loading Dock', revision=1, buildRun=first, mode='quick',
                              translation=list(pfx.STAGE_SHIFT), stageTile=[4, 6]))
        record = prefab_commands.test_records(self.ws, self.dock['id'])[0]
        self.assertEqual(row['packageSha256'], next(iter(record['files'].values())))
        self.assertEqual((row['tile'], row['side'], row['kind']), (list(SOLDIER), 'left', 'overrun'))
        code, answer = self.check(yard(OVER), 'cover', 'why', '--prefab', 'Loading Dock', *map(str, SOLDIER))
        self.assertEqual(code, 0, answer.get('summary'))
        self.assertIn('left, stepping +X to (8, 7, 0): no lean (forward hit)', answer['summary'])
        self.assertIn('stage', [f['code'] for f in answer['findings']])
        # the prefab saved again and tested again: compared with the test before
        document = self.stand.prefabs.load(self.dock['id'])
        self.stand.prefabs.save(self.dock['id'], dict(document, name='Loading Dock'), document['revision'])
        second = self.tested()
        code, answer = self.check(yard(FIXED), 'check', 'cover', '--prefab', 'Loading Dock')
        self.assertEqual(code, 0, answer.get('summary'))
        self.assertEqual([r for r in answer['data']['leans'] if r['review']], [])
        changes = answer['data']['coverChanges']
        self.assertEqual((changes['since'], changes['changes']), (first, [dict(tile=list(SOLDIER), what='lean gained', face='N', side='left')]))
        self.assertTrue((prefab_commands.tests_folder(self.ws, self.dock['id']) / ('cover-words-%s.json' % second)).is_file())


class Skill(mfx.Computer):
    """The skill's corner-lean procedure reaches a new workspace, and an older one through the managed update."""

    STEP = 'mapmaker check cover <key>` after the last change to geometry'

    def test_a_new_workspace_and_an_updated_one_get_it(self):
        ws = self.workspace()
        for home in workspace.SKILL_HOMES:
            text = (ws.root / home / 'references' / 'cover-audit.md').read_text(encoding='utf-8')
            self.assertIn('## Corner leans', text)
            self.assertIn(self.STEP, (ws.root / home / 'SKILL.md').read_text(encoding='utf-8'))
        # a workspace made by an editor whose skill had no such section gets it from the managed update
        kit = self.home / 'kit'
        import shutil
        shutil.copytree(workspace.SKILL, kit / 'skill')
        shutil.copytree(workspace.TEMPLATES, kit / 'templates')
        old = kit / 'skill' / 'references' / 'cover-audit.md'
        old.write_text(old.read_text(encoding='utf-8').split('## Corner leans')[0], encoding='utf-8', newline='\n')
        skill = kit / 'skill' / 'SKILL.md'
        skill.write_text(skill.read_text(encoding='utf-8').replace(self.STEP, 'mapmaker check cover <key>`'), encoding='utf-8', newline='\n')
        older = self.home / 'older'
        workspace.init(older)
        ws = workspace.Workspace(older)
        workspace.update(ws, apply=True, skill=kit / 'skill', templates=kit / 'templates')
        for home in workspace.SKILL_HOMES:
            self.assertNotIn('## Corner leans', (ws.root / home / 'references' / 'cover-audit.md').read_text(encoding='utf-8'))
        result = workspace.update(ws, apply=True)
        self.assertEqual(result.outcome(), 'ok', result.lines())
        for home in workspace.SKILL_HOMES:
            self.assertIn('## Corner leans', (ws.root / home / 'references' / 'cover-audit.md').read_text(encoding='utf-8'))
            self.assertIn(self.STEP, (ws.root / home / 'SKILL.md').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
