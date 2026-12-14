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
from command_results import Result
import cover_checks as cc
import map_runs
import mapmaker
import project_checks as pc


def made(place, broken=None):
    """(document, Built, Doc) of a yard: made ground, what `place(d)` lays, each copy and block built as its record
    says; `broken(build, document)` may build some of them otherwise first (returning the actors it built)."""
    d = fx.doc()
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
        self.assertEqual(lines[-1][:6], '    2 ')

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


class Command(mfx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.d = fx.doc()
        fx.ground(self.d, self.d.sources)
        self.d.at_tile('crate', 5, 5.45)
        self.document = self.d.document()
        self.folder = map_runs.MapFolder(self.ws, 'made')
        self.folder.write_record(id=self.document['id'], name='Made Yard', map='MadeMap')
        self.run = self.folder.new_run().keep_project(self.document, json.dumps(self.document).encode('utf-8'))

    def main(self, *argv):
        out, real, err, real_err = io.StringIO(), sys.stdout, io.StringIO(), sys.stderr
        sys.stdout, sys.stderr = out, err
        try:
            code = mapmaker.main([*argv, '--workspace', str(self.ws.root), '--json'])
        finally:
            sys.stdout, sys.stderr = real, real_err
        return code, json.loads(out.getvalue())

    def test_no_build_is_unavailable(self):
        code, answer = self.main('check', 'cover', 'made')
        self.assertEqual((code, answer['status']), (4, 'unavailable'))
        self.assertEqual(answer['next'], 'mapmaker build made --quick')

    def test_a_replaced_build_is_stale(self):
        self.run.record['build'] = dict(mode='quick', attempt=1, variant='MadeYard', revision=None, files={'MadeYard.upk': 'a'})
        self.run.save()
        replaced = ({'attempt': 2, 'quick': True, 'project': {}}, {'MadeYard.upk': 'b'}, self.ws.builds / 'MadeYard')
        with mock.patch.object(map_runs, 'read_package', return_value=replaced):
            code, answer = self.main('check', 'cover', 'made')
        self.assertEqual((code, answer['status'], answer['data']['code']), (3, 'conflict', 'stale-build'))

    def test_the_audit_and_the_plan_are_kept_with_the_run(self):
        package = self.ws.builds / 'MadeYard'
        (package / 'CookedPCConsole').mkdir(parents=True)
        (package / 'CookedPCConsole' / 'MadeYard.upk').write_bytes(b'')
        self.run.record['build'] = dict(mode='quick', attempt=1, variant='MadeYard')
        self.run.save()
        b = fx.Build()
        b.ground()
        crate = next(a for a in self.document['added'] if pc.kind_of(a) == 'copy')
        b.crate(crate)
        built = cc.Built(loaded=b.bake(), poses=b.poses)
        with mock.patch.object(map_runs, 'package_of', return_value=(package, {'variant': 'MadeYard'})), \
                mock.patch.object(pc.game_scene, 'scene_of', return_value=self.d.scene), \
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
