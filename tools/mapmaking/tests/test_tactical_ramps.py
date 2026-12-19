"""Ramp sight predictions on artificial floors and the mapmaker command that reports them."""
import contextlib
import io
import json
from types import SimpleNamespace
from unittest.mock import patch

import build_check_fixtures as fx
import mapmaker
import project_checks
from tactical_grid import Grid
from tactical_ramps import scan_ramps
import tile_sight


def slope(tiles, ramps, *, transit=(), links=None, flags=None, cover=None):
    words = {t: (fx.FLOOR if t in transit else fx.STOP) | (fx.RAMP if t in ramps else 0) for t in tiles}
    for t, bits in (flags or {}).items():
        words[t] = words.get(t, 0) | bits
    if links is None:
        links = {}
        for a, b in zip(tiles, tiles[1:]):
            fx.add(links, a, b)
    built = fx.tiles(tiles, stored=links, flags=words, dims=(70, 80, 12))
    return Grid(SimpleNamespace(dims=built.dims, corner=built.corner, static=built.flags,
                                floor=built.floors, cover=cover or {}, coverloc={}))


class Ramps(fx.Computer):
    def command(self, grid, *args, prefab=False, stale=None):
        ws = self.workspace()
        run = SimpleNamespace(upk=ws.root / 'Terrain.upk', label=lambda result: None,
                              manifest=dict(variant='Yard', buildId='A', files={}),
                              finish=lambda result: project_checks.ended(result, stale, 'Build again'),
                              tile=[50, 60], shift=[4800, 5760, 0])
        stdout = io.StringIO()
        with patch('tactical_commands.project_checks.BuiltRun', return_value=contextlib.nullcontext(run)), \
                patch('tactical_commands.build_checks.PrefabBuild', return_value=run), \
                patch('tactical_commands.Grid.read', return_value=grid), \
                patch('tactical_commands.stage_grid', return_value=grid), \
                patch('tactical_commands.verify_stage') as verify, contextlib.redirect_stdout(stdout):
            target = ['--prefab', 'Steel stairs', '--prefab-space'] if prefab else ['yard']
            code = mapmaker.main(['tactical', 'ramps', *target, *args, '--workspace', str(ws.root), '--json'])
        self.assertEqual(3 if stale else 0, code, stdout.getvalue())
        if prefab:
            verify.assert_called_once_with(run)
        return json.loads(stdout.getvalue())

    def test_tactical_ramps_one_way_at_adjacent_steps_and_after_rebuild(self):
        low, high = (57, 68, 2), (58, 68, 3)
        grid = slope([low, high], [low, high], flags={high: tile_sight.UP})
        result = self.command(grid)
        answer = result['data']['result']
        self.assertEqual(1, answer['counts']['oneWay'])
        self.assertEqual(1, answer['checkedPairs'])
        row, = answer['candidates']
        self.assertEqual(('clear', 'blocked'), (row['uphill'], row['downhill']))
        self.assertEqual([list(low), list(high)], row['tiles'])
        self.assertIn('--from 57 68 2 --to 58 68 3 --both-directions', result['next'])
        self.assertEqual({'judge': 1}, result['counts'])
        self.assertTrue(grid.flag(high) & tile_sight.UP)
        fixed = self.command(slope([low, high], [low, high]))['data']['result']
        self.assertEqual(1, fixed['counts']['clear'])
        self.assertFalse(fixed['candidates'])

    def test_tactical_ramps_prefab_translates_tiles_and_blocker(self):
        low, high = (57, 68, 2), (58, 68, 3)
        result = self.command(slope([low, high], [low], flags={high: tile_sight.UP}), prefab=True)
        self.assertEqual('prefab', result['data']['source']['coordinates'])
        row, = result['data']['result']['candidates']
        self.assertEqual([[7, 8, 2], [8, 8, 3]], row['tiles'])
        self.assertEqual([8, 8, 3], row['downhillBlocker']['next'])
        self.assertIn('--prefab "Steel stairs" --prefab-space --from 7 8 2 --to 8 8 3', result['next'])

    def test_tactical_ramps_transit_only_diagonal_and_unknown(self):
        a, t, b = (1, 3, 1), (2, 4, 2), (3, 5, 3)
        grid = slope([a, t, b], [t], transit=[t], cover={b: 1})
        result = self.command(grid)
        self.assertFalse(result['data']['complete'])
        answer = result['data']['result']
        self.assertEqual(1, answer['checkedPairs'])
        self.assertEqual(1, answer['counts']['unknown'])
        row, = answer['candidates']
        self.assertEqual([list(a), list(t), list(b)], row['tiles'])
        self.assertEqual(('unknown', 'unknown'), (row['uphill'], row['downhill']))
        self.assertEqual('missing-cover-location', row['uphillReason'])

    def test_tactical_ramps_does_not_pass_a_changed_package_or_an_empty_sample(self):
        a, b = (3, 2, 1), (4, 2, 2)
        answer = self.command(slope([a, b], []))
        self.assertFalse(answer['data']['complete'])
        self.assertEqual('ramp-tiles', answer['findings'][0]['code'])
        stale = self.command(slope([a, b], [a]), stale=('stale-build', 'package changed'))
        self.assertFalse(stale['data']['current'])
        self.assertIsNone(stale['data']['result'])

    def test_tactical_ramps_excludes_climbs_one_way_steps_and_detours(self):
        a, t, b = (1, 1, 1), (2, 1, 2), (3, 1, 3)
        for kind, both, end in [(fx.bc.LADDER, True, b), (None, False, b), (None, True, (2, 2, 3))]:
            links = fx.add(fx.add({}, a, t), t, end, kind, both)
            grid = slope([a, t, end], [t], transit=[t], links=links)
            answer = scan_ramps(grid)
            self.assertEqual(0, answer['checkedPairs'])
            self.assertEqual([t], answer['unsampled']['examples'])

    def test_tactical_ramps_includes_approaches_and_limits_to_six_steps(self):
        tiles = [(x, 2, min(x, 3)) for x in range(8)]
        grid = slope(tiles, tiles[1:3], transit=tiles[1:-1])
        self.assertEqual(0, scan_ramps(grid)['checkedPairs'])
        grid = slope(tiles[:-1], tiles[1:3], transit=tiles[1:-2],
                     flags={(2, 2, z): tile_sight.SIGHT[(1, 0, 0)] for z in range(12)})
        answer = scan_ramps(grid)
        self.assertEqual(1, answer['counts']['blockedBoth'])
        self.assertEqual(6, answer['candidates'][0]['steps'])
        self.assertEqual(2, answer['sampledRampTiles'])

    def test_tactical_ramps_predicted_links_opt_in(self):
        a, b = (3, 2, 1), (4, 2, 2)
        grid = slope([a, b], [a], links={})
        grid.rebuilt = slope([a, b], [a]).links
        self.assertEqual(0, scan_ramps(grid)['checkedPairs'])
        answer = self.command(grid, '--basis', 'predicted')['data']['result']
        self.assertEqual('predicted', answer['basis'])
        self.assertEqual(1, answer['checkedPairs'])

    def test_tactical_ramps_fully_occupied_steps_can_join_two_clear_landings(self):
        tiles = [(32 + i, 7, max(0, i - 1)) for i in range(5)]
        flight = tiles[1:-1]
        grid = slope(tiles, flight, flags={t: fx.OCCUPIED for t in flight})
        self.assertEqual(set(grid.stops), {tiles[0], tiles[-1]})
        result = scan_ramps(grid)
        self.assertEqual(3, result['sampledRampTiles'])
        self.assertEqual(1, result['checkedPairs'])

    def test_tactical_ramps_tolerates_small_roof_seams_but_not_descents(self):
        a, t, b = (1, 1, 0), (2, 1, 1), (3, 1, 1)
        grid = slope([a, t, b], [t], transit=[t])
        grid.floors[b]['loc'] = (336, 144, 55.5)
        self.assertEqual(1, scan_ramps(grid)['checkedPairs'])
        grid.floors[b]['loc'] = (336, 144, 52)
        self.assertEqual(0, scan_ramps(grid)['checkedPairs'])
