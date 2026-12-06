"""make.py on made-up numbers and pieces: profiles (lines with a band shared by length, arcs on their circle, joins,
fillets tangent to both stretches, offsets, mirrors still facing their right, ready ones closed and counter-clockwise),
exact bands drawn as given, paths (an arc path the sweep draws as the arc, rounded rectangles, a set of tiles' outline
with its hole, offsets in plan, a piece's open edge simplified), a kit piece's own section as a profile, parts and
records checked by the compiler's own rule, and cut_for_floors on the small scout's overlapping boxes (F-87)."""
import math
import unittest

import numpy as np

import kit_fixtures as fx
import make  # noqa: E402  (kit_fixtures puts tools/shapes on the path)
import made_shell  # noqa: E402
import made_shell_profile as prof  # noqa: E402
import outline  # noqa: E402

DONOR = dict(package='CB2_MP_Blank', actor='XComLevelActor_1')
SKIN = make.skin(make.look('Kit.Meshes.Vault', fx.HULL, map='TestMap', slot=0), repeat=[300, 1])


def closed_area(points):
    return outline.area([tuple(p[:2]) for p in make.dense(points, True)])


def built(parts, skins=(SKIN,)):
    return made_shell.build(make.shell(list(skins), parts))


class Profiles(unittest.TestCase):
    def test_a_line_shares_its_band_by_length(self):
        ln = make.line((0, 0), (0, 30), (40, 30), skin=1, band=[0.2, 0.9])
        self.assertEqual(ln[0][2]['skin'], 1)
        self.assertEqual(ln[0][2]['band'], [0.2, 0.5])
        self.assertEqual(ln[1][2]['band'], [0.5, 0.9])
        self.assertEqual(len(ln[2]), 2)                 # the last point starts no stretch

    def test_an_arc_lies_on_its_circle(self):
        a = make.arc((10, 20), 50, 0, 270)
        self.assertEqual(len(a), 4)                     # three stretches of 90 degrees
        for p in a:
            self.assertAlmostEqual(math.hypot(p[0] - 10, p[1] - 20), 50, places=3)
        self.assertAlmostEqual(a[0][2]['arc'], math.tan(math.radians(90) / 4), places=6)
        clockwise = make.arc((0, 0), 10, 90, 0)
        self.assertLess(clockwise[0][2]['arc'], 0)

    def test_join_keeps_the_next_lines_options(self):
        j = make.join(make.line((0, 0), (10, 0)), make.line((10, 0), (10, 10), skin=2))
        self.assertEqual(len(j), 3)
        self.assertEqual(j[1][2]['skin'], 2)

    def test_a_fillet_is_tangent_and_shares_the_band(self):
        f = make.fillet(make.line((0, 0), (100, 0), (100, 100), band=[0.0, 1.0]), 20)
        self.assertEqual([p[:2] for p in f], [[0.0, 0.0], [80.0, 0.0], [100.0, 20.0], [100.0, 100.0]])
        self.assertAlmostEqual(f[1][2]['arc'], math.tan(math.pi / 8), places=6)
        self.assertEqual(f[0][2]['band'], [0.0, 0.4])
        self.assertEqual(f[1][2]['band'][0], 0.4)
        self.assertEqual(f[2][2]['band'][1], 1.0)
        with self.assertRaises(make.MakeError):
            make.fillet(make.line((0, 0), (10, 0), (10, 10)), 50)

    def test_offset_moves_to_the_left(self):
        o = make.offset(make.line((0, 0), (100, 0), skin=1), 10)
        self.assertEqual([p[:2] for p in o], [[0.0, 10.0], [100.0, 10.0]])
        self.assertEqual(o[0][2]['skin'], 1)

    def test_a_mirror_still_faces_its_right(self):
        half = make.line((50, 0), (50, 40), (0, 60), skin=0, band=[0.1, 0.5])
        m = make.mirror(half)
        self.assertEqual([p[:2] for p in m], [[0.0, 60.0], [-50.0, 40.0], [-50.0, 0.0]])
        self.assertEqual(m[0][2]['band'], [0.5, round(0.1 + 0.4 * 40 / (40 + math.hypot(50, 20)), 6)])
        # the whole vault: counter-clockwise round what it covers, as a sweep's profile faces out
        whole = make.symmetric(half)
        self.assertEqual(len(whole), 5)
        self.assertGreater(outline.area([tuple(p[:2]) for p in whole]), 0)
        with self.assertRaises(make.MakeError):
            make.symmetric(make.line((50, 0), (40, 40)))

    def test_ready_ones_are_closed_counter_clockwise_and_whole(self):
        for name, p in (('rect', make.rect(0, 0, 10, 5)), ('circle', make.circle(10)),
                        ('bullnose', make.bullnose(40, 30, 10)), ('cove', make.cove(20)),
                        ('batter', make.batter(100, 40, 20)), ('batter both', make.batter(100, 40, 20, back='both'))):
            dense = make.dense(p, True)
            self.assertGreater(closed_area(p), 0, name)
            self.assertIsNone(outline.crossing([tuple(q[:2]) for q in dense], True), name)
            prof.check_line(p, True, name, skins=1, least=3)
        self.assertAlmostEqual(closed_area(make.circle(100)), math.pi * 100 ** 2, delta=600)     # (chords of 1.5)
        # a bullnose's rounded corner takes out (1 - pi/4) r^2
        self.assertAlmostEqual(closed_area(make.bullnose(400, 300, 100)), 120000 - (1 - math.pi / 4) * 100 ** 2, delta=150)

    def test_exact_bands_are_drawn_as_given(self):
        for v0, v1 in ((0.2, 0.7), (1.9, 1.85), (0.5, 0.5011), (0.3, 0.3)):
            pts = [[0, 0, {'band': make.exact_band(v0, v1)}], [0, 10]]
            edges, _ = prof.expand(pts, False, 1.0)
            self.assertAlmostEqual(edges[0]['va'], v0, places=6)
            self.assertAlmostEqual(edges[-1]['vb'], v1, places=6)


class Paths(unittest.TestCase):
    def test_an_arc_path_is_drawn_as_the_arc(self):
        path = make.arc_path((0, 0), 300, 0, 180, z=10)
        self.assertEqual(len(path['points']), 4)
        mesh = built([make.sweep(make.rect(-5, 0, 5, 10), path, closed=True)])['mesh']
        P = fx.kit.piece_from_decoded(mesh)
        # every corner within the profile's reach of the circle, and the chords within the tolerance
        r = np.hypot(P.positions[:, 0], P.positions[:, 1])
        self.assertLessEqual(float(np.abs(r - 300).max()), 5 + 1e-6 + made_shell.TOLERANCE)
        self.assertGreaterEqual(float(np.abs(r - 300).min()), 5 - made_shell.TOLERANCE - 1e-6)

    def test_a_rounded_rectangle(self):
        path = make.rounded_rect(0, 0, 400, 200, 50)
        self.assertTrue(path['closed'])
        self.assertTrue(all(p[3] == {'corner': 'round', 'radius': 50.0} for p in path['points']))
        self.assertGreater(outline.area([tuple(p[:2]) for p in path['points']]), 0)
        built([make.sweep(make.rect(-5, 0, 5, 10), path, closed=True)])

    def test_tiles_outline_with_a_hole(self):
        ring = [(i, j) for i in range(3) for j in range(3) if (i, j) != (1, 1)]
        loops = make.tile_outlines(ring, corner=(0.0, 0.0))
        self.assertEqual(len(loops), 2)
        self.assertGreater(outline.area(loops[0]), 0)          # the outer one counter-clockwise
        self.assertLess(outline.area(loops[1]), 0)             # the hole clockwise
        self.assertAlmostEqual(abs(outline.area(loops[0])), (3 * 96) ** 2)
        self.assertAlmostEqual(abs(outline.area(loops[1])), 96 ** 2)

    def test_loop_round_of_an_l(self):
        tiles = [(0, 0), (1, 0), (2, 0), (0, 1)]
        out = make.loop_round(tiles, offset=8.0, radius=30.0, z=4.0)
        self.assertEqual(len(out['paths']), 1)
        path = out['paths'][0]
        self.assertEqual(len(path['points']), 6)
        plan = [tuple(p[:2]) for p in path['points']]
        self.assertGreater(outline.area(plan), 0)
        self.assertAlmostEqual(min(p[0] for p in plan), -8.0)
        self.assertAlmostEqual(max(p[0] for p in plan), 3 * 96 + 8.0)
        self.assertTrue(all(p[2] == 4.0 for p in path['points']))
        # the inside corner's runs (96 - 16 = 80 and 96 + 16 - ... ) allow 30; a radius too large is cut down
        tight = make.loop_round(tiles, radius=200.0)
        self.assertTrue(tight['notes'])
        built([make.sweep(make.rect(-4, 0, 4, 20), tight['paths'][0], closed=True)])

    def test_offset_path_in_plan(self):
        path = make.polyline([[0, 0, 5], [100, 0, 5], [100, 100, 5]], corner='round', radius=20)
        o = make.offset_path(path, 10)
        self.assertEqual([p[:3] for p in o['points']], [[0.0, 10.0, 5.0], [90.0, 10.0, 5.0], [90.0, 100.0, 5.0]])
        self.assertEqual(o['points'][1][3]['radius'], 10.0)    # (a left turn: moving left shrinks it)

    def test_a_polyline_with_fillets(self):
        path = make.polyline([[0, 0, 5], [100, 0, 5], [100, 100, 5]], corner='fillet', radius=41)
        self.assertEqual([len(p) for p in path['points']], [3, 4, 3])        # (an open path's ends are no corners)
        self.assertEqual(path['points'][1][3], dict(corner='fillet', radius=41.0))
        built([make.sweep(make.line((0, 0), (-20, -10), (-40, -30)), path)])

    def test_a_piece_edge_simplified(self):
        L = fx.kit.edges(fx.vault())[0]
        end = next(r for r in L['runs'] if r['box'][0][1] > 199)
        path = make.from_piece_edge(end, tolerance=1.0)
        self.assertFalse(path['closed'])
        self.assertLess(len(path['points']), len(end['points']))
        coarse = make.from_piece_edge(end, tolerance=40.0)
        self.assertLess(len(coarse['points']), len(path['points']))
        part = make.from_piece_edge(L, part=lambda p: p[1] > 199)
        self.assertTrue(all(p[1] > 199 for p in part['points']))


class FromPiece(unittest.TestCase):
    def test_a_vaults_section_as_a_profile(self):
        v = fx.vault()
        sec = make.from_piece(v, ((0, 100, 100), (0, 1, 0)), anchor=(0, 100, 100))
        self.assertFalse(sec['closed'])
        self.assertEqual(len(sec['skins']), 1)
        self.assertEqual(sec['skins'][0]['look'], dict(mesh='Kit.Meshes.Vault', material=fx.HULL, map='TestMap', slot=0))
        self.assertLess(sec['gap'], 1e-6)
        # the profile's origin at the crown: its ends at the feet, 100 across and 100 down
        ends = sorted(abs(p[0]) for p in (sec['points'][0], sec['points'][-1]))
        self.assertAlmostEqual(ends[0], 100.0, places=3)
        self.assertAlmostEqual(sec['points'][0][1], -100.0, places=3)
        self.assertAlmostEqual(sec['rates'][0], 1 / 300.0, places=6)
        self.assertAlmostEqual(sec['u'][0], 100 / 300.0, places=3)
        # its bands give back the vault's own v
        edges, _ = prof.expand(sec['points'], False, 1.0)
        vs = sorted([e['va'] for e in edges] + [e['vb'] for e in edges])
        self.assertAlmostEqual(vs[0], 0.1, places=4)
        self.assertAlmostEqual(vs[-1], 0.1 + 100 * math.pi / 600, places=3)

    def test_from_an_edge_end_with_reach(self):
        v = fx.vault()
        # cut across the run at y = 100, the chain's end at the foot (100, 100, 0): 50 units of it from there
        sec = make.from_piece(v, ((100, 100, 0), (0, 1, 0)), anchor=(100, 100, 0), reach=50.0)
        length = sum(math.dist(a[:2], b[:2]) for a, b in zip(sec['points'], sec['points'][1:]))
        self.assertAlmostEqual(length, 50.0, places=2)      # (a section's points to a thousandth)
        origin = [p for p in sec['points'] if abs(p[0]) < 1e-6 and abs(p[1]) < 1e-6]
        self.assertEqual(len(origin), 1)


class Records(unittest.TestCase):
    def test_a_record_checked_by_the_compilers_rule(self):
        vault = make.symmetric(make.join(make.line((104, 0), (104, 120), skin=0), make.arc((0, 120), 104, 0, 90)))
        rec = make.record(DONOR, [SKIN], [make.sweep(vault, [[0, 0, 0], [384, 0, 0]], sides=2)])
        self.assertEqual(rec['from'], {'package': 'CB2_MP_Blank', 'level': 'base',
                                       'actor': 'TheWorld.PersistentLevel.XComLevelActor_1'})
        self.assertEqual(rec['generated']['kind'], 'shell')
        report = make.check_record(rec)
        self.assertTrue(report['ok'], report)
        self.assertEqual(report['meshes'], 1)
        self.assertGreater(report['solids'], 0)
        self.assertEqual(report['box'][1], 384.0)

    def test_what_the_compiler_refuses(self):
        rec = make.record(None, [SKIN], [make.sweep(make.rect(0, 0, 10, 10), [[0, 0, 0], [10, 0, 0]], closed=True)],
                          check=False)
        bad = dict(rec, generated=dict(rec['generated'], shell=dict(rec['generated']['shell'], cut=[0, 2])))
        self.assertFalse(make.check_record(bad)['ok'])
        many = dict(rec, generated=dict(rec['generated'], shell=dict(rec['generated']['shell'],
                                                                     parts=rec['generated']['shell']['parts'] * 65)))
        report = make.check_record(many)
        self.assertFalse(report['ok'])
        self.assertEqual(report['errors'][0][0], 'shell-limit')
        with self.assertRaises(make.MakeError):
            make.record(DONOR, [SKIN], [dict(kind='sweep', path=dict(points=[[0, 0, 0]]), profile={})])

    def test_skins_are_added_once(self):
        skins = make.Skins()
        self.assertEqual(skins.add(SKIN), 0)
        self.assertEqual(skins.add(dict(SKIN)), 0)
        self.assertEqual(skins.add(make.skin(make.look('a.b', 'c.d'))), 1)
        self.assertEqual(skins.renumber([[0, 0, {'skin': 0}], [1, 1]], {0: 1}), [[0, 0, {'skin': 1}], [1, 1]])

    def test_a_catalogue_band(self):
        import json
        import tempfile
        from pathlib import Path
        rec = dict(material='M', kind='bands along u', across='v', acrossUp=1, bands=[
            dict(at=[0.0, 0.25], share=0.2, worldHigh=64.0, repeatAlong=300.0, runs='level', acrossUp=1),
            dict(at=[0.5, 0.75], share=0.6, worldHigh=128.0, repeatAlong=600.0, runs='both', acrossUp=-1)])
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'bands.json'
            path.write_text(json.dumps(dict(materials=[rec, dict(material='T', kind='tiles', bands=[])])),
                            encoding='utf-8')
            biggest = make.catalogue_band('M', catalogue=path)
            self.assertEqual(biggest['index'], 1)
            self.assertEqual(biggest['band'], make.exact_band(0.75, 0.5))     # laid the other way up
            self.assertEqual((biggest['high'], biggest['repeat']), (128.0, 600.0))
            self.assertEqual(make.catalogue_band('M', high=70, catalogue=path)['band'], make.exact_band(0.0, 0.25))
            self.assertEqual(make.catalogue_band('M', 0, catalogue=path)['notes'], [])
            for bad in (dict(material='T'), dict(material='X'), dict(material='M', index=2)):
                with self.assertRaises(make.MakeError):
                    make.catalogue_band(catalogue=path, **bad)
        hull = make.catalogue_band('TexLibraryUFO.Materials.UFOIndustrialTileComboScout')     # the checked-in one
        self.assertEqual(hull['across'], 'v')
        self.assertGreater(hull['high'], 0)

    def test_parts_numbers(self):
        p = make.plate([(0, 0), (100, 0), (100, 50)], 0, 4, holes=[[(60, 5), (90, 5), (90, 25)]], skin=0, at=(1, 2, 3))
        self.assertEqual(p['kind'], 'plate')
        self.assertEqual(p['at'], [1.0, 2.0, 3.0])
        t = make.turn(make.line((50, 0), (50, 30), (0, 40)), 0, 180, ends=['flat', 'flat'])
        self.assertEqual((t['from'], t['to']), (0.0, 180.0))
        built([p, t])
        o = make.with_openings(make.sweep(make.rect(0, 0, 10, 10), [[0, 0, 0], [100, 0, 0]], closed=True),
                               make.opening(10, 40, 0, 8))
        self.assertEqual(o['openings'], [dict(s0=10.0, s1=40.0, t0=0.0, t1=8.0)])
        with self.assertRaises(make.MakeError):
            make.opening(10, 5, 0, 1)
        lf = make.loft([[[0, 0, 0], [10, 0, 0]], [[0, 0, 10], [10, 0, 10, {'skin': 0}]]])
        self.assertEqual(lf['kind'], 'loft')
        with self.assertRaises(make.MakeError):
            make.loft([[[0, 0, 0]], [[0, 0, 1], [1, 1, 1]]])


class CutForFloors(unittest.TestCase):
    # the small scout's two floors overlap: z 54 to 374 and 246 to 630 (made shells plan, 6.5)
    FLOORS = [[[-500, -500, 54, 500, 500, 374]], [[-500, -500, 246, 500, 500, 630]]]

    def vault_numbers(self, height=500.0):
        half = make.join(make.line((150, 0), (150, height - 150), skin=0), make.arc((0, height - 150), 150, 0, 90))
        return make.shell([SKIN], [make.sweep(make.symmetric(half), [[0, -200, 0], [0, 200, 0]], sides=2)])

    def test_the_cut_on_overlapping_boxes(self):
        out = make.cut_for_floors(self.vault_numbers(), self.FLOORS, location=(0, 0, 54))
        self.assertTrue(out['ok'], out.get('reason'))
        self.assertGreaterEqual(out['height'], 354.0)          # not at 246: the roof would stay on both
        self.assertEqual(out['lists']['upper'], [1])
        self.assertIn(0, out['lists']['lower'])
        self.assertEqual(out['range'][0], 354.0)
        # each side builds, and the two meet at the cut
        lo = made_shell.local_box(out['lower'])
        hi = made_shell.local_box(out['upper'])
        self.assertAlmostEqual(lo[5] + 54, out['height'], places=3)
        self.assertAlmostEqual(hi[4] + 54, out['height'], places=3)
        made_shell.build(out['lower'])
        made_shell.build(out['upper'])

    def test_a_height_given_that_does_not_serve(self):
        out = make.cut_for_floors(self.vault_numbers(), self.FLOORS, location=(0, 0, 54), height=246.0)
        self.assertFalse(out['ok'])
        self.assertIn('354', out['reason'])

    def test_boxes_that_leave_no_height(self):
        floors = [[[-500, -500, 0, 500, 500, 600]], [[-500, -500, 100, 500, 500, 600]]]
        out = make.cut_for_floors(self.vault_numbers(), floors)
        self.assertFalse(out['ok'])

    def test_openings_go_with_the_side_they_stand_on(self):
        # a wall of two storeys (boxes 0 to 192 and 192 to 384), 16 thick, a door in the lower storey and a window in
        # the upper: cut at the floor line, each storey keeps its own opening, the upper's t counted from its own foot
        floors = [[[0, -100, 0, 500, 100, 192]], [[0, -100, 192, 500, 100, 384]]]
        profile = dict(closed=False, points=make.line((0, 0), (0, 176), (0, 360), skin=0), thickness=16)
        wall = make.with_openings(make.sweep(profile, [[0, 0, 0], [480, 0, 0]], ends=['flat', 'flat']),
                                  make.opening(96, 192, 0, 160), make.opening(288, 384, 240, 340))
        out = make.cut_for_floors(make.shell([SKIN], [wall]), floors)
        self.assertTrue(out['ok'], out.get('reason'))
        self.assertEqual(out['height'], 176.0)
        self.assertEqual(out['lower']['parts'][0]['openings'], [dict(s0=96.0, s1=192.0, t0=0.0, t1=160.0)])
        self.assertEqual(out['upper']['parts'][0]['openings'], [dict(s0=288.0, s1=384.0, t0=64.0, t1=164.0)])
        for side in ('lower', 'upper'):
            made_shell.build(out[side])
        # a cut that would cross an opening is still refused
        tall = make.with_openings(make.sweep(profile, [[0, 0, 0], [480, 0, 0]], ends=['flat', 'flat']),
                                  make.opening(96, 192, 0, 200))
        self.assertFalse(make.cut_for_floors(make.shell([SKIN], [tall]), floors)['ok'])

    def test_an_opening_is_as_high_as_its_own_stretch_of_the_profile(self):
        # a wall in one straight stretch from 0 to 384, a window from 20 to 60 up it: a cut at 200 is well above the
        # window (the stretch's ends, 0 and 384, are not the window's)
        floors = [[[0, -100, 0, 500, 100, 192]], [[0, -100, 192, 500, 100, 384]]]
        profile = dict(closed=False, points=make.line((0, 0), (0, 384), skin=0), thickness=16)
        wall = make.with_openings(make.sweep(profile, [[0, 0, 0], [480, 0, 0]], ends=['flat', 'flat']),
                                  make.opening(96, 192, 20, 60))
        out = make.cut_for_floors(make.shell([SKIN], [wall]), floors, height=200.0)
        self.assertTrue(out['ok'], out.get('reason'))
        self.assertEqual(out['lower']['parts'][0]['openings'], [dict(s0=96.0, s1=192.0, t0=20.0, t1=60.0)])
        self.assertNotIn('openings', out['upper']['parts'][0])
        made_shell.build(out['lower'])
        made_shell.build(out['upper'])
        # a cut through the window is still refused, and so is one through a window on a closed profile's closing
        # stretch (a box's left side, from (-8, 384) down to (-8, 0): t 416 to 800, the window v 300 down to 116)
        out = make.cut_for_floors(make.shell([SKIN], [wall]), floors, height=40.0)
        self.assertFalse(out['ok'])
        box = make.with_openings(make.sweep(dict(closed=True, points=make.line((-8, 0), (8, 0), (8, 384), (-8, 384),
                                                                                skin=0)),
                                            [[0, 0, 0], [480, 0, 0]], ends=['flat', 'flat']),
                                 make.opening(96, 192, 500, 684))
        out = make.cut_for_floors(make.shell([SKIN], [box]), floors, height=200.0)
        self.assertFalse(out['ok'])
        self.assertIn('crosses an opening', out['reason'])

    def test_given_collision_goes_with_the_side_it_lies_on(self):
        # a wall from 0 to 384 cut at 200: a given box the wall's height is split at the cut, one wholly above goes up
        # alone, a hull wholly below goes down alone
        floors = [[[0, -100, 0, 500, 100, 192]], [[0, -100, 192, 500, 100, 384]]]
        profile = dict(closed=False, points=make.line((0, 0), (0, 384), skin=0), thickness=16)
        wall = make.sweep(profile, [[0, 0, 0], [480, 0, 0]], ends=['flat', 'flat'])
        hull = [[0, -8, 0], [480, -8, 0], [480, 8, 0], [0, 8, 0], [0, 0, 40]]
        given = dict(mode='given', solids=[dict(box=[0, 480, -8, 8, 0, 384]), dict(box=[0, 480, -8, 8, 300, 384]),
                                           dict(hull=hull)])
        numbers = make.shell([SKIN], [wall], collision=given)
        out = make.cut_for_floors(numbers, floors, height=200.0)
        self.assertTrue(out['ok'], out.get('reason'))
        self.assertEqual(out['lower']['collision'], dict(mode='given', solids=[
            dict(box=[0, 480, -8, 8, 0, 200.0]), dict(hull=hull)]))
        self.assertEqual(out['upper']['collision'], dict(mode='given', solids=[
            dict(box=[0, 480, -8, 8, 200.0, 384]), dict(box=[0, 480, -8, 8, 300, 384])]))
        self.assertEqual(numbers['collision'], given)              # (the shape asked for is left as it was)
        for side in ('lower', 'upper'):
            self.assertTrue(make.check_record(make.record(DONOR, out[side]['skins'], out[side]['parts'], check=False,
                                                          collision=out[side]['collision']))['ok'])
        # the record's place moves the cut, not the solids (they are in the record's frame)
        out = make.cut_for_floors(numbers, [[[0, -100, 54, 500, 100, 246]], [[0, -100, 246, 500, 100, 438]]],
                                  location=(0, 0, 54), height=254.0)
        self.assertTrue(out['ok'], out.get('reason'))
        self.assertEqual(out['lower']['collision']['solids'][0], dict(box=[0, 480, -8, 8, 0, 200.0]))
        # a side left with none of the given solids has no collision, said in a note
        solo = dict(mode='given', tolerance=4.0, solids=[dict(box=[0, 480, -8, 8, 0, 100])])
        out = make.cut_for_floors(make.shell([SKIN], [wall], collision=solo), floors, height=200.0)
        self.assertTrue(out['ok'], out.get('reason'))
        self.assertEqual(out['upper']['collision'], dict(mode='none', tolerance=4.0))
        self.assertTrue(any('upper' in n and 'given' in n for n in out['notes']), out['notes'])
        made_shell.check(out['upper'])
        # a hull the cut crosses is refused, naming it
        crossing = dict(mode='given', solids=[dict(box=[0, 480, -8, 8, 0, 384]),
                                              dict(hull=[p[:2] + [p[2] * 8] for p in hull])])
        out = make.cut_for_floors(make.shell([SKIN], [wall], collision=crossing), floors, height=200.0)
        self.assertFalse(out['ok'])
        self.assertIn('solid 1', out['reason'])
        self.assertIn('hull', out['reason'])

    def test_the_cut_at_a_profile_point_counts_from_the_records_place(self):
        # the vault's springing (v 350) stands at 404 in the world, the record 54 up: the cut is there, not at 350 + 0
        out = make.cut_for_floors(self.vault_numbers(), self.FLOORS, location=(0, 0, 54))
        self.assertEqual(out['height'], 404.0)
        self.assertTrue(any('a point of a profile' in n for n in out['notes']))

    def swelling(self, scales, height=500.0):
        """The vault swept along y through three points, its profile scaled by `scales` at them."""
        half = make.join(make.line((150, 0), (150, height - 150), skin=0), make.arc((0, height - 150), 150, 0, 90))
        path = [[0, y, 0, dict(scale=s)] for y, s in zip((-300, 0, 300), scales)]
        return make.sweep(make.symmetric(half), path, sides=2)

    def test_a_sweep_scaled_alike_all_along_is_cut_as_a_plain_one(self):
        out = make.cut_for_floors(make.shell([SKIN], [self.swelling((1.2, 1.2, 1.2))]), self.FLOORS, location=(0, 0, 54))
        self.assertTrue(out['ok'], out.get('reason'))
        # (its springing, v 350, scaled to 420: 474 in the world)
        self.assertEqual(out['height'], 474.0)
        lo, hi = made_shell.local_box(out['lower']), made_shell.local_box(out['upper'])
        self.assertAlmostEqual(lo[5] + 54, out['height'], places=3)
        self.assertAlmostEqual(hi[4] + 54, out['height'], places=3)
        # both sides keep the scale, and together are the vault: as wide at the cut, as high at the top
        whole = made_shell.local_box(make.shell([SKIN], [self.swelling((1.2, 1.2, 1.2))]))
        self.assertAlmostEqual(hi[5], whole[5], places=3)
        self.assertAlmostEqual(lo[1] - lo[0], whole[1] - whole[0], places=3)
        self.assertTrue(all(p[3]['scale'] == 1.2 for side in ('lower', 'upper') for p in out[side]['parts'][0]['path']['points']))
        made_shell.build(out['lower'])
        made_shell.build(out['upper'])

    def test_a_sweep_scaled_along_its_path_is_refused_where_the_cut_crosses_it_and_taken_whole_where_not(self):
        # a swelling vault (1 at its ends, 1.3 in the middle): a level cut meets its profile at a different height at
        # each path point, so no one line of its profile is the cut
        out = make.cut_for_floors(make.shell([SKIN], [self.swelling((1.0, 1.3, 1.0))]), self.FLOORS, location=(0, 0, 54))
        self.assertFalse(out['ok'])
        self.assertIn('scaled along its path', out['reason'])
        self.assertIn('make.loft', out['reason'])
        self.assertNotIn('climbs', out['reason'])
        # a swelling cap that lies wholly above the cut goes to the upper record whole, beside a plain wall cut at its
        # point 300 up (354 in the world)
        cap = self.swelling((1.0, 1.3, 1.0), height=200.0)
        cap['at'] = [0, 0, 400]
        wall = make.sweep(make.line((150, 0), (150, 300), (150, 500), skin=0), [[0, -300, 0], [0, 300, 0]], sides=2)
        out = make.cut_for_floors(make.shell([SKIN], [wall, cap]), self.FLOORS, location=(0, 0, 54))
        self.assertTrue(out['ok'], out.get('reason'))
        self.assertEqual(out['height'], 354.0)
        self.assertEqual(out['upper']['parts'][-1], cap)
        self.assertEqual((len(out['lower']['parts']), len(out['upper']['parts'])), (1, 2))
        made_shell.build(out['upper'])
        # the cap brought down across the cut is refused as the vault is
        cap['at'] = [0, 0, 250]
        out = make.cut_for_floors(make.shell([SKIN], [wall, cap]), self.FLOORS, location=(0, 0, 54))
        self.assertFalse(out['ok'])
        self.assertIn('part 1: its profile is scaled along its path', out['reason'])

    def test_a_climbing_path_is_cut_by_hand(self):
        numbers = make.shell([SKIN], [make.sweep(make.rect(-10, 0, 10, 500), [[0, 0, 0], [300, 0, 100]], closed=True)])
        out = make.cut_for_floors(numbers, self.FLOORS, location=(0, 0, 54))
        self.assertFalse(out['ok'])
        self.assertIn('climbs', out['reason'])

    def test_split_line_keeps_arcs_and_bands(self):
        circle = make.circle(100)
        below, above = make.split_line(circle, True, 50.0)
        self.assertEqual(len(below), 1)
        self.assertEqual(len(above), 1)
        for run in below + above:
            for p in make.dense(run, False):
                self.assertAlmostEqual(math.hypot(p[0], p[1]), 100.0, delta=made_shell.TOLERANCE + 1e-6)
        # a half arc cut twice: the cap between the cuts is no stretch lying on the line
        halves = [[100.0, 0.0, {'arc': 1.0}], [-100.0, 0.0, {'arc': 1.0}]]
        below, above = make.split_line(halves, True, 50.0)
        self.assertEqual((len(below), len(above)), (1, 1))
        self.assertAlmostEqual(above[0][0][2]['arc'], math.tan(math.radians(120) / 4), places=6)
        ln = make.line((0, 0), (0, 100), band=[0.0, 1.0])
        lo, hi = make.split_line(ln, False, 25.0)
        self.assertEqual(lo[0][0][2]['band'], [0.0, 0.25])
        self.assertEqual(hi[0][0][2]['band'], [0.25, 1.0])


if __name__ == '__main__':
    unittest.main()
