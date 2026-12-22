"""The faster-bake plan's parts (private/plans/done/faster-bake-plan.md): packages decoded once, the writer's
changed blocks, the reach test for each texel, pieces relit in bands, the worker pool, the pieces kept for the next
build. The tests on the bar itself run when the map is here."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import lightmap_writer  # noqa: E402
import lightmap_texels  # noqa: E402
import dxt1  # noqa: E402
import relight  # noqa: E402
import worker_memory  # noqa: E402
import lighting_records as lighting  # noqa: E402
import decomp  # noqa: E402
import lzo1x  # noqa: E402

sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
HAS_BAR = bool(BAR and BAR.exists() and (BAR.parent / 'Lighting.tfc').exists())
PL = 'TheWorld.PersistentLevel.'
FLOOR = PL + 'XComLevelActor_302.StaticMeshComponent_7'
SMALL = PL + 'XComLevelActor_95.StaticMeshComponent_156'        # 5,740 texels, beside the pool table
TABLE = 'XComDestructibleActor_491'      # the pool table


class BatchGeometry(unittest.TestCase):
    def test_black_blocks_preserve_encoded_bytes_and_block_order(self):
        x = np.random.default_rng(454).random((345, 16, 3))
        x[::2] = 0
        self.assertEqual(dxt1.encode_blocks(x), b''.join(dxt1.encode_blocks(b) for b in np.array_split(x, 5)))
        self.assertEqual(dxt1.encode_blocks(x * 0), bytes(345 * 8))

    def test_translated_extrema_match_all_vertices_at_each_rotation_and_scale(self):
        from types import SimpleNamespace
        package = SimpleNamespace()
        rng = np.random.default_rng(4908)
        points = rng.normal(size=(912, 3))
        for scale in (1., -1., .182):
            m = np.eye(4)
            m[:3, :3] = rng.normal(size=(3, 3)) * scale
            for offset in (0., -104.15, 999912.163):
                m[:3, 3] = [offset, 30., offset / 3]
                old = points @ m[:3, :3].T + m[:3, 3]
                got = lightmap_texels.placed_bounds(package, 15, points, m)
                np.testing.assert_array_equal(got, np.stack([old.min(0), old.max(0)]))
        self.assertEqual(len(package._mesh_extrema), 3)

    def test_shared_edge_overwrite_and_clipping_across_small_batches(self):
        uv = np.array([[0., 0.], [5., 0.], [0., 5.], [5., 5.], [99., 99.]])
        triangles = np.array([[0, 1, 2], [4, 4, 4], [2, 3, 1]])
        with mock.patch.object(lightmap_texels, 'RASTER_BATCH', 3):
            owner, weights = lightmap_texels._raster_triangles(uv, triangles, (1, 0, 5, 5))
        y, x = np.mgrid[0:5, 1:5]
        np.testing.assert_array_equal(owner, np.where(x + y >= 5, 2, 0))
        points = np.einsum('nk,nkd->nd', weights, uv[triangles[owner.ravel()]])
        np.testing.assert_allclose(points, np.column_stack((x.ravel(), y.ravel())), atol=1e-12)

    def test_mip_batch_bytes_keep_order_across_chunk_boundary(self):
        rng = np.random.default_rng(731)
        images = [rng.random((128, 256, 3)), np.ones((4, 4, 3)), rng.random((16, 8, 3))]
        expected = [dxt1.encode_blocks(dxt1.image_blocks(image).reshape(-1, 16, 3)) for image in images]
        self.assertEqual(dxt1.encode_mips(images), expected)
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(4) as pool:
            self.assertEqual(dxt1.encode_mips(images, pool), expected)
            for image in (rng.random((336, 464, 3)), np.zeros((320, 256, 3))):
                self.assertEqual(dxt1.encode_mips([image], pool), dxt1.encode_mips([image]))

    def test_edit_hashes_keep_order_even_with_interleaved_owners(self):
        owners = np.array([5, 2, 3, 2, 5])
        tris = np.arange(45, dtype=np.float32).reshape(-1, 3, 3)
        boxes, keys = relight.removed_geometry(tris, owners, [5, 2])
        groups = [tris[owners == n] for n in (5, 2)]
        self.assertEqual(boxes, [relight.box_of(t) for t in groups])
        self.assertEqual(keys, [hashlib.sha1(t.tobytes()).hexdigest() for t in groups])

    def test_directional_filter_matches_both_ray_directions_and_grazing_hits(self):
        rng = np.random.default_rng(33)
        box = [-10., 10., 30., 50., 50., 100.]
        for direction in [[0, 0, 1], [1, 0, 0], [-1, 1e-13, 2], [.3, .8, -.8]]:
            sun = dict(toLight=direction, lightSourceAngle=0.)
            for _ in range(30):
                edits = np.sort(rng.uniform(-500, 500, (8, 3, 2)), axis=2).reshape(-1, 6)
                expected = any(relight.shadow_meets(sun, e, box) for e in edits)
                self.assertEqual(relight.sun_shadow_reaches(sun, edits, box), expected)
        for x in (18., 18.000001, 17.999999):
            sun = dict(toLight=[0., 0., 1.], lightSourceAngle=0.)
            slab = np.array([[x, 60., 22., 25., 900., 901.]])
            self.assertEqual(relight.sun_shadow_reaches(sun, slab, box), relight.shadow_meets(sun, slab[0], box))

    def test_worker_reuses_arrays_but_owns_ray_tracer_and_lazy_source(self):
        scene = relight.Scene.__new__(relight.Scene)
        scene.triangles = np.arange(18, dtype=np.float32).reshape(2, 3, 3)[:, ::-1]
        scene.owners = scene.materials = np.array([1, 2])
        scene.albedo_per_triangle = np.zeros((2, 3))
        scene.occluder = scene._source = object()
        with mock.patch.object(relight.shadows, 'Occluder', side_effect=lambda t, owners=None: object()):
            snapshot = relight.shared_scene(scene)
            a, b = relight.worker_scene(snapshot), relight.worker_scene(snapshot)
        self.assertIsNot(a.occluder, b.occluder)
        self.assertIsNone(a._source)
        np.testing.assert_array_equal(a.triangles, scene.triangles)
        self.assertTrue(np.shares_memory(a.triangles, b.triangles))
        self.assertFalse(a.triangles.flags.writeable)


class Lzo(unittest.TestCase):
    def test_matches_copy_as_a_byte_at_a_time_would_overlapping_or_not(self):
        end = b'\x11\x00\x00'
        # four literals, then a match of four bytes at distance 1, 2 and 4
        for token, distance, expect in ((96, 1, b'dddd'), (100, 2, b'cdcd'), (108, 4, b'abcd')):
            self.assertEqual(lzo1x.decompress(bytes([21]) + b'abcd' + bytes([token, 0]) + end, 8), b'abcd' + expect,
                             distance)


@unittest.skipUnless(HAS_BAR, NO_BAR)
class DecodedOnce(unittest.TestCase):
    def setUp(self):
        decomp._MEMO.clear()
        self.env = mock.patch.dict(os.environ)
        self.env.start()
        for name in (decomp.WORK_ENV, decomp.KEEP_ENV):
            os.environ.pop(name, None)

    def tearDown(self):
        self.env.stop()
        decomp._MEMO.clear()

    def test_a_package_is_decoded_once_in_a_process_and_kept_for_the_next(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ[decomp.WORK_ENV] = d
            before = dict(decomp.STATS)
            first, _ = decomp.decompress_pkg(str(BAR))
            again, _ = decomp.decompress_pkg(str(BAR))
            self.assertIs(first, again)
            self.assertEqual((decomp.STATS['decoded'] - before['decoded'], decomp.STATS['memo'] - before['memo']), (1, 1))
            kept, = Path(d).glob('*.unpacked')
            self.assertEqual(kept.read_bytes(), first)
            # another process (this one with its memory emptied) reads the kept image
            decomp._MEMO.clear()
            third, _ = decomp.decompress_pkg(str(BAR))
            self.assertEqual(third, first)
            self.assertEqual(decomp.STATS['disk'] - before['disk'], 1)
            # an image of the wrong length is not believed
            decomp._MEMO.clear()
            kept.write_bytes(first[:-1])
            self.assertEqual(decomp.decompress_pkg(str(BAR))[0], first)
            self.assertEqual(decomp.STATS['decoded'] - before['decoded'], 2)

    def test_the_kept_folder_holds_the_newest_images_only(self):
        with tempfile.TemporaryDirectory() as d:
            for k in range(5):
                (Path(d) / f'{k:064d}.unpacked').write_bytes(b'x')
                os.utime(Path(d) / f'{k:064d}.unpacked', (1000 + k, 1000 + k))
            decomp.prune_kept(d, keep_files=2)
            self.assertEqual(sorted(p.name[-10:-9] for p in Path(d).iterdir()), ['3', '4'])
            decomp.keep(str(BAR), d)
            self.assertEqual(len(list(Path(d).glob('*.unpacked'))), 3)


class Reach(unittest.TestCase):
    CRATE = [0, 50, 0, 50, 0, 40]
    LAMP = dict(kind='point', location=[25, 25, 300], radius=2000, enabled=True, brightness=1.0)

    def test_a_texel_near_the_edit_is_in_reach_and_one_far_away_is_not(self):
        world = np.array([[60.0, 25, 0], [430, 25, 0], [440, 25, 0], [3000, 25, 0]])
        box = relight.box_of(world)
        self.assertEqual(relight.texel_reach(world, box, [self.CRATE], []).tolist(), [True, True, False, False])

    def test_a_strip_with_no_nearby_gather_points_samples_its_own_bounce(self):
        # F-359: two strips of road paint share a lightmap. Only the distant strip falls on the stride.
        x = np.array([0., 1., 2., 1000., 1001., 1002.])
        geo = dict(world=np.column_stack((x, np.zeros((6, 2)))), frames=np.tile(np.eye(3), (6, 1, 1)),
                   px=np.array([1, 2, 3, 1, 2, 3]), py=np.array([1, 1, 1, 2, 2, 2]))
        near = np.flatnonzero(relight.texel_reach(geo['world'], relight.box_of(geo['world']), [self.CRATE], []))
        self.assertEqual(near.tolist(), [0, 1, 2])
        self.assertEqual(relight.gather_indices(geo, 2).tolist(), [4])
        self.assertEqual(relight.gather_indices(geo, 2, np.array([3])).tolist(), [4])
        self.assertEqual(relight.gather_indices(geo, 2, near[:0]).tolist(), [])
        points = relight.gather_indices(geo, 2, near)
        self.assertEqual(points.tolist(), near.tolist())
        values = np.full((len(points), 3, 3), 0.25)
        indirect, _ = relight.smooth_indirect(mock.Mock(stride=2), geo, points, values, near)
        np.testing.assert_allclose(indirect, values)

    def test_a_texel_in_the_shadow_the_edit_casts_or_lifts_is_in_reach_however_far(self):
        low = dict(self.LAMP, location=[-400, 25, 60], lightSourceRadius=10)
        # along the line from the lamp through the crate; off that line; beyond the lamp's radius
        world = np.array([[1500.0, 25, 0], [1500, 900, 0], [2500, 25, 0]])
        got = relight.texel_reach(world, relight.box_of(world), [self.CRATE], [low])
        self.assertEqual(got.tolist(), [True, False, False])
        # where the test would cost too much, every texel counts as in reach
        self.assertTrue(relight.texel_reach(world, relight.box_of(world), [self.CRATE], [low], budget=1).all())

    def test_a_texel_near_an_edited_lights_radius_is_in_reach(self):
        lamp = dict(self.LAMP, location=[0, 0, 100], radius=200)
        world = np.array([[100.0, 0, 0], [500, 0, 0], [700, 0, 0]])
        got = relight.texel_reach(world, relight.box_of(world), [], [], edited=[lamp])
        self.assertEqual(got.tolist(), [True, True, False])
        self.assertFalse(relight.texel_reach(world, relight.box_of(world), [], [], edited=[dict(lamp, enabled=False)]).any())

    def test_a_source_size_of_0_is_its_own_and_none_the_default(self):
        # (review finding 44) a deliberate 0 is not read as UDK's default
        self.assertEqual((relight.light_source_angle(dict(lightSourceAngle=0.0)), relight.light_source_angle({})),
                         (0.0, 3.0))
        self.assertEqual((relight.light_source_radius(dict(lightSourceRadius=0)), relight.light_source_radius({}),
                          relight.light_source_radius(dict(lightSourceRadius=None))), (0.0, 100.0, 100.0))
        # the dominant light's hard shadow: a piece 30 units to the side of what an edit 1,000 units over it shades
        # is out of reach with no penumbra, in reach with the default's
        box, edit = [0, 10, 0, 10, 0, 1], [40, 50, 0, 10, 1000, 1010]
        sun = dict(kind='directional', toLight=[0.0, 0.0, 1.0])
        self.assertFalse(relight.shadow_meets(dict(sun, lightSourceAngle=0.0), edit, box))
        self.assertTrue(relight.shadow_meets(sun, edit, box))
        world = np.array([[5.0, 5, 0.5]])
        self.assertFalse(relight.texel_reach(world, box, [edit], [dict(sun, lightSourceAngle=0.0, enabled=True)],
                                             near=0).any())
        self.assertTrue(relight.texel_reach(world, box, [edit], [dict(sun, enabled=True)], near=0).all())

    def test_the_edit_boxes_that_reach_a_piece_are_those_edit_reaches_finds_one_at_a_time(self):
        low = dict(self.LAMP, location=[-400, 25, 60], lightSourceRadius=10)
        sun = dict(kind='directional', toLight=[-0.6, 0.0, 0.8], enabled=True, brightness=1.0)
        far_crate = [5000, 5050, 0, 50, 0, 40]
        for box in ([400, 420, 0, 50, 0, 10], [500, 520, 0, 50, 0, 10], [1400, 1600, 0, 50, -2, 0],
                    [900, 960, 600, 650, -2, 0], [5300, 5350, 0, 50, -2, 0]):
            for lights in ([], [low], [sun], [low, sun]):
                edits = [self.CRATE, far_crate]
                expect = [k for k, e in enumerate(edits) if relight.edit_reaches(box, [e], lights)]
                self.assertEqual(relight.reaching_boxes(box, edits, lights), expect, (box, lights))
                self.assertEqual(bool(relight.reaching_boxes(box, edits, lights, first=True)), bool(expect))


class Jobs(unittest.TestCase):
    def test_large_pieces_go_as_bands_and_the_largest_job_first(self):
        pieces = [('small', None, False, 500), ('large', None, False, 90000), ('middle', 'source', False, 30000)]
        jobs = relight.piece_jobs(pieces, 4, band_texels=20000)
        self.assertEqual(jobs[0], ('middle', 'source', False)[:0] + ('whole', 'middle', 'source', False))
        self.assertEqual(jobs[1:6], [('band', 'large', None, False, k, 5) for k in range(5)])
        self.assertEqual(jobs[6], ('whole', 'small', None, False))
        # one worker, or no band size: every piece whole
        self.assertEqual({j[0] for j in relight.piece_jobs(pieces, 1, band_texels=20000)}, {'whole'})
        self.assertEqual({j[0] for j in relight.piece_jobs(pieces, 4, band_texels=0)}, {'whole'})

    def test_the_queue_is_cut_for_the_workers_allowed_and_the_workers_for_the_queue(self):
        # (review finding 41) one large floor and no shadow map: its bands, each with a worker of its own
        floor = [('floor', None, False, 90000)]
        queue, jobs = relight.plan_jobs(floor, [], 16, band_texels=20000)
        self.assertEqual((queue, jobs), ([('band', 'floor', None, False, k, 5) for k in range(5)], 5))
        # two large floors: their bands on as many workers as are allowed, no more
        two = floor + [('other', None, False, 90000)]
        self.assertEqual([len(q) for q in [relight.plan_jobs(two, [], 16, 20000)[0]]], [10])
        self.assertEqual(relight.plan_jobs(two, [], 16, 20000)[1], 10)
        self.assertEqual(relight.plan_jobs(two, [], 3, 20000)[1], 3)
        # one worker allowed: every piece whole, here
        self.assertEqual(relight.plan_jobs(floor, [], 1, 20000), ([('whole', 'floor', None, False)], 1))
        # the shadow maps go first, and count as jobs
        shadow = [('shadow', ('shadow', 0), None, False, {})]
        queue, jobs = relight.plan_jobs([('small', None, False, 500)], shadow, 8, 20000)
        self.assertEqual((queue[0], len(queue), jobs), (shadow[0], 2, 2))
        self.assertEqual(relight.plan_jobs([], [], 8, 20000), ([], 1))

    def test_a_busy_queue_reuses_preparation_but_visits_every_band_in_order(self):
        pieces = [('wide', None, False, 177000)] + [(str(i), None, True, 59000) for i in range(40)]
        jobs = relight.piece_jobs(pieces, 4, band_texels=20000)
        seen = {}
        def part(work, scene, after, band):
            return {'data': np.array([band[0]])}

        with mock.patch.dict(relight._WORKER, p=None, scene=None, after=None, exact=False), \
                mock.patch.object(relight, '_prepared', return_value={}), \
                mock.patch.object(relight, 'compute_component', side_effect=part), \
                mock.patch.object(relight, 'assemble_component', side_effect=lambda p, w, v, *a, **k: v):
            for job in jobs:
                out = relight._worker_job(job)
                self.assertIsNone(out['error'])
                seen.setdefault(job[1], []).extend((out.get('part') or out.get('result'))['data'].tolist())
        self.assertEqual(seen['wide'], list(range(9)))
        self.assertEqual(seen['1'], list(range(3)))
        self.assertEqual(len(jobs), 43)

    def test_bands_are_put_together_and_a_failed_band_fails_its_piece_once(self):
        done = []

        def job(j):
            out = dict(kind=j[0], path=j[1], error=None, failed=False, seconds=1.0, peakMemory=7)
            if j[0] == 'band':
                if j[1] == 'bad' and j[4] == 1:
                    return dict(out, error='RuntimeError: no', failed=True)
                return dict(out, band=j[4], part=dict(v=np.array([j[4]])))
            if j[0] == 'assemble':
                return dict(out, result=dict(joined=relight.join_parts(j[4])['v'].tolist()))
            return dict(out, result=dict(whole=True))
        queue = [('band', 'big', None, False, k, 3) for k in range(3)] + [('whole', 'one', None, False)] + \
                [('band', 'bad', None, False, k, 2) for k in range(2)]
        with mock.patch.object(relight, '_worker_job', job):
            peak = relight.run_jobs(queue, 1, (), lambda *a: done.append(a))
        self.assertEqual(peak, 7)
        got = {a[0]: a for a in done}
        self.assertEqual(sorted(got), ['bad', 'big', 'one'])
        self.assertEqual(got['big'][1], dict(joined=[0, 1, 2]))
        self.assertEqual(got['big'][4], 4.0)                 # its three bands and their putting together
        self.assertEqual((got['bad'][1], got['bad'][2], got['bad'][3]), (None, 'RuntimeError: no', True))
        self.assertEqual(len(done), 3)

    def test_a_pool_whose_workers_die_stops_the_relight_instead_of_waiting_for_ever(self):
        # workers that can't start (no such map) break the pool, as one that dies at work does
        with self.assertRaises(SystemExit) as stop:
            relight.run_jobs([('whole', PL + 'A.B', None, False), ('whole', PL + 'C.D', None, False)], 2,
                             (str(HERE / 'no-such-map.upk'), None, {}, None, None, {}), lambda *a: None)
        self.assertIn('a relight worker stopped', str(stop.exception.code))
        self.assertIn('2 pieces were not finished', str(stop.exception.code))

    def test_shadow_maps_traced_by_the_workers_are_put_together_in_their_order(self):
        jobs = [dict(path=PL + 'A.C', sm=dict(path='S0'), skipped='its source has no shadow map of this light'),
                dict(path=PL + 'B.C', sm=dict(path='S1')), dict(path=PL + 'D.C', sm=dict(path='S2')),
                dict(path=PL + 'E.C', sm=dict(path='S3'))]
        got = dict(texture=5, x0=3, y0=4, values=np.full((2, 2), 0.25), mask=np.ones((2, 2), bool),
                   original=np.zeros((2, 2)), report=dict(component=PL + 'E.C', texture='T', texelsWritten=4,
                                                          darker=0, lighter=4))
        results = {3: (got, None), 1: (None, None), 2: (None, 'RuntimeError: no')}
        arrays, ops = {}, []
        with tempfile.TemporaryDirectory() as d:
            args = mock.Mock(out=Path(d), variant='V')
            p = mock.Mock()
            p.name = lambda index: 'TheWorld.Texture_%d' % index
            reports, unchanged = relight.shadow_map_results(p, jobs, results, args, arrays, ops, 'the.npz')
            self.assertTrue((Path(d) / 'V-E-shadow.png').is_file())
        self.assertEqual(unchanged, ['S1'])
        self.assertEqual([(r.get('skipped'), r.get('failed')) for r in reports],
                         [('its source has no shadow map of this light', None), ('RuntimeError: no', True), (None, None)])
        self.assertEqual(ops, [dict(op='gray', texture='TheWorld.Texture_5', x0=3, y0=4, npz='the.npz', key='s2')])
        self.assertEqual(sorted(arrays), ['s2', 's2_mask'])

    def test_the_workers_are_counted_by_cores_and_memory(self):
        self.assertGreaterEqual(relight.default_jobs(), 1)
        with mock.patch.object(os, 'cpu_count', lambda: 64):
            self.assertEqual(relight.default_jobs(dict(physicalMB=65536, commitMB=32768)), 8)
            self.assertEqual(relight.default_jobs(dict(physicalMB=12288, commitMB=65536)), 3)
            self.assertEqual(relight.default_jobs(dict(physicalMB=32768, commitMB=0)), 1)
            self.assertEqual(relight.default_jobs(dict(physicalMB=131072)), 16)
            self.assertEqual(relight.default_jobs({}), 2)
        with mock.patch.object(os, 'cpu_count', lambda: 6):
            self.assertEqual(relight.default_jobs(dict(physicalMB=65536)), 3)
        self.assertGreater(worker_memory.peak()[0], 0)

    def test_the_report_keeps_minimum_headroom_and_the_largest_peak_increase_per_kind(self):
        with mock.patch.object(worker_memory, 'headroom', side_effect=[dict(physicalMB=8192, commitMB=4096),
                                                                      dict(physicalMB=4096, commitMB=8192)]):
            memory = worker_memory.PoolMemory(None)
            self.assertEqual(memory.limit, 1)
            memory.take(('whole', 'A', None, True), dict(peakCommit=3000, peakGrowth=20))
            memory.next_check = float('inf')
            memory.take(('band', 'B', None, True), dict(peakCommit=2500, peakGrowth=10))
            memory.take(('shadow', 0, None, False, dict(path='C')), dict(peakCommit=1500, peakGrowth=30))
            report = memory.report()
        self.assertEqual(report['minimum'], dict(physicalMB=4096, commitMB=4096))
        self.assertEqual(report['peakWorkerCommitMB'], 3000)
        increases = report['largestWorkingSetPeakIncreases']
        self.assertEqual({k: v['component'] for k, v in increases.items()}, dict(fresh='A', shadow='C'))


class KeptPieces(unittest.TestCase):
    FIELDS = dict(coordinateScale=[0.1, 0.1], coordinateBias=[0.2, 0.3])
    LAMP = dict(kind='point', component='L.C', location=[0, 0, 0], radius=10, guid='aa', guids=['aa', 'bb'])

    def result(self):
        h, w = 3, 4
        return dict(report=dict(component='P', delta=dict(texelsChanged=5, maxFlatChange=0.5, edit=dict(a=1))),
                    scale=[1.0, 2.0, 3.0], onlyChanged=True,
                    images=dict(nac=np.random.rand(h, w, 3), dmc=np.random.rand(h, w, 3),
                                nac_mask=np.ones((h, w), bool), dmc_mask=np.zeros((h, w), bool)),
                    before=np.random.rand(h, w, 3), after=np.random.rand(h, w, 3), covered=np.ones((h, w), bool))

    def test_a_piece_comes_back_as_it_was_kept_and_what_a_build_did_not_use_goes(self):
        with tempfile.TemporaryDirectory() as d:
            cache = relight.PieceCache(Path(d) / 'pieces', 'base', dict(samples=64))
            key = cache.key('P', self.FIELDS, [self.LAMP], [self.LAMP], [[['box', True]], []])
            self.assertIsNone(cache.load(key))
            r = self.result()
            cache.save(key, r, False)
            cache.save('unchanged', dict(report=dict(component='Q')), True)
            again = relight.PieceCache(Path(d) / 'pieces', 'base', dict(samples=64))
            got = again.load(key)
            self.assertEqual((got['report'], got['scale'], got['onlyChanged']), (r['report'], r['scale'], True))
            for k in ('nac', 'dmc', 'nac_mask', 'dmc_mask'):
                self.assertTrue(np.array_equal(got['images'][k], r['images'][k]), k)
            again.prune()       # the unchanged piece was not asked for in this build
            self.assertEqual([p.name for p in (Path(d) / 'pieces').iterdir()], [key + '.npz'])
            self.assertEqual(relight.PieceCache(Path(d) / 'pieces', 'base', {}).load('unchanged'), None)

    def test_the_key_follows_what_the_piece_depends_on_and_not_a_lights_guids(self):
        with tempfile.TemporaryDirectory() as d:
            cache = relight.PieceCache(d, 'base', dict(samples=64))
            key = cache.key('P', self.FIELDS, [self.LAMP], [self.LAMP], [[['box', True]], []])
            same = cache.key('P', self.FIELDS, [dict(self.LAMP, guid='zz', guids=['zz'])], [self.LAMP], [[['box', True]], []])
            self.assertEqual(key, same)
            others = [cache.key('Q', self.FIELDS, [self.LAMP], [self.LAMP], [[['box', True]], []]),
                      cache.key('P', self.FIELDS, [self.LAMP], [dict(self.LAMP, radius=11)], [[['box', True]], []]),
                      cache.key('P', self.FIELDS, [self.LAMP], [self.LAMP], [[['box', False]], []]),
                      cache.key('P', self.FIELDS, [self.LAMP], [self.LAMP], [[['box', True], ['box2', True]], []]),
                      relight.PieceCache(d, 'another base', dict(samples=64)).key(
                          'P', self.FIELDS, [self.LAMP], [self.LAMP], [[['box', True]], []]),
                      relight.PieceCache(d, 'base', dict(samples=16)).key(
                          'P', self.FIELDS, [self.LAMP], [self.LAMP], [[['box', True]], []])]
            self.assertEqual(len({key, *others}), 7)

    def test_the_key_follows_the_code_the_images_depend_on_and_the_release(self):
        # Every listed source must exist. Keep the exceptions below limited to tools that cannot change
        # the baked image (review findings 42 and 54).
        tools = HERE.parents[1]
        self.assertEqual([n for n in relight.TOOL_FILES if not (tools / n).is_file()], [])
        script = ('import sys; from pathlib import Path; t = Path(sys.argv[1]); sys.path.insert(0, str(t / "bake")); '
                  'import relight; print("\\n".join(sorted({Path(m.__file__).resolve().relative_to(t).as_posix() '
                  'for m in list(sys.modules.values()) if getattr(m, "__file__", None) '
                  'and Path(m.__file__).resolve().is_relative_to(t)})))')
        import subprocess
        loaded = subprocess.run([sys.executable, '-B', '-c', script, str(tools)], capture_output=True, text=True,
                                check=True).stdout.split()
        self.assertTrue(loaded)
        # The writer packages finished images. Timing, worker counts and memory reports leave pixels
        # unchanged. paths.py only sets up imports, whose resolution is checked by test_names.py.
        outside_bake = {'bake/lightmap_writer.py', 'bake/build_timing.py', 'bake/worker_memory.py', 'paths.py'}
        self.assertEqual(sorted(set(loaded) - set(relight.TOOL_FILES) - outside_bake), [])
        with tempfile.TemporaryDirectory() as d:
            args = ('P', self.FIELDS, [self.LAMP], [self.LAMP], [[['box', True]], []])
            key = relight.PieceCache(d, 'base', {}).key(*args)
            with mock.patch('version.VERSION', '0.0.0-another'):
                self.assertNotEqual(relight.PieceCache(d, 'base', {}).key(*args), key)


@unittest.skipUnless(HAS_BAR, NO_BAR)
class OnTheBar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = lighting.Package(BAR)
        settings = dict(samples=4, bounce_rays=16, stride=2)
        cls.scene = relight.Scene(cls.p, **settings)
        # the pool table casts no shadow and one ceiling spot over the open floor is off
        cls.after = relight.Scene(cls.p, remove_casters=[TABLE], remove_lights=['SpotLight_3'], **settings)
        spot = [l for l in cls.scene.lights if relight.names_match(l['component'], ['SpotLight_3'])]
        cls.reach = dict(edit_boxes=cls.after.edit_boxes, edited=spot)

    def test_the_bands_of_a_piece_give_what_the_piece_gives_whole(self):
        work = relight.prepare_component(self.p, SMALL, self.scene, after=self.after)
        whole = relight.compute_component(work, self.scene, self.after)
        parts = relight.join_parts([relight.compute_component(work, self.scene, self.after, band=(k, 3))
                                    for k in range(3)])
        self.assertEqual(sorted(parts), sorted(whole))
        for key in whole:
            self.assertTrue(np.array_equal(parts[key], whole[key]), key)
        a = relight.assemble_component(self.p, work, whole, self.scene, self.after)
        b = relight.relight_component(self.p, SMALL, self.scene, after=self.after)
        for key in ('nac', 'dmc'):
            self.assertTrue(np.array_equal(a['images'][key], b['images'][key]), key)
        self.assertEqual(a['report'], b['report'])

    def test_unchanged_texels_keep_the_bake_exactly_and_changed_ones_get_what_the_whole_relight_gives(self):
        whole = relight.relight_component(self.p, FLOOR, self.scene, after=self.after)
        fine = relight.relight_component(self.p, FLOOR, self.scene, after=self.after, reach=self.reach, exact=True)
        self.assertTrue(fine['onlyChanged'])
        # the slot scale stays, and only changed texels are written
        self.assertEqual(fine['report']['scales']['relit'], fine['report']['scales']['original'])
        mask = fine['images']['dmc_mask']
        self.assertTrue(0 < mask.sum() < mask.size)
        # the table's shadow is lifted in both: the same texels change, by the same light (the whole relight
        # stores under another scale, so the two are compared as light)
        scale_a, scale_b = whole['report']['scales']['relit'], fine['report']['scales']['relit']
        light_a = whole['images']['dmc'][mask] ** 2.2 * np.asarray(scale_a)
        light_b = fine['images']['dmc'][mask] ** 2.2 * np.asarray(scale_b)
        self.assertLess(float(np.abs(light_a - light_b).max()), 0.02 * float(light_a.max()))
        self.assertNotIn('edit', fine['report']['delta'])
        self.assertGreater(fine['report']['delta']['maxFlatChange'], relight.CHANGE_FLOOR)

    def test_only_the_texels_in_reach_are_worked_out(self):
        near = dict(edit_boxes=self.after.edit_boxes, edited=[])        # the table alone, without the spot's radius
        work = relight.prepare_component(self.p, FLOOR, self.scene, after=self.after, reach=near)
        whole = relight.prepare_component(self.p, FLOOR, self.scene, after=self.after)
        self.assertTrue(whole['whole'] and not work['whole'])
        self.assertLess(len(work['tidx']), len(whole['tidx']))
        self.assertLess(len(work['gidx']), len(whole['gidx']))
        parts = relight.compute_component(work, self.scene, self.after)
        self.assertEqual(len(parts['first_direct']), len(work['tidx']))
        r = relight.assemble_component(self.p, work, parts, self.scene, self.after, exact=True)
        self.assertEqual(r['report']['texels']['inReach'], len(work['tidx']))

    def test_a_piece_with_no_texel_in_reach_is_not_worked_out(self):
        far = dict(edit_boxes=[[90000, 90010, 0, 10, 0, 10]], edited=[])
        r = relight.relight_component(self.p, SMALL, self.scene, after=self.after, reach=far)
        self.assertTrue(r['unchanged'])
        self.assertEqual((r['report']['texels']['inReach'], r['report']['delta']['texelsChanged']), (0, 0))

    def test_only_the_blocks_with_a_changed_texel_are_written_and_no_other_piece_is_touched(self):
        fx = lightmap_writer.Fixture(BAR, 'Lighting_7190')
        lm = fx.component(FLOOR)
        t = fx.redirect(lm['slots'][1]['index'])
        top = t['fields']['mips'][0]
        x0, y0, x1, y1 = lightmap_writer.rect_bounds(lm, top['width'], top['height'])
        before = bytes(t['mips'][0]['raw'])
        texels = np.full((y1 - y0, x1 - x0, 3), 0.5)
        mask = np.zeros((y1 - y0, x1 - x0), bool)
        mask[40:44, 40:44] = True
        fx.image(FLOOR, 1, texels, mask, only_changed=True)
        entry = fx.log[-1]
        self.assertLessEqual(entry['blocksPerMip'][0]['blocks'], 4)
        after = bytes(t['mips'][0]['raw'])
        changed = np.frombuffer(before, np.uint8).reshape(-1, 8) != np.frombuffer(after, np.uint8).reshape(-1, 8)
        self.assertTrue(0 < changed.any(1).sum() <= 4)
        other = fx.others_changed()
        self.assertEqual((other['texels'], other['pieces']), (0, []))
        # with the ring, the padding just outside the rectangle takes its border's new value
        import dxt1
        ringed = lightmap_writer.Fixture(BAR, 'Lighting_7190')
        t2 = ringed.redirect(lm['slots'][1]['index'])
        ringed.image(FLOOR, 1, np.full((y1 - y0, x1 - x0, 3), 0.75), np.ones((y1 - y0, x1 - x0), bool), ring=True)
        got = dxt1.decode_image(t2['mips'][0]['raw'], top['width'], top['height'])
        was = dxt1.decode_image(before, top['width'], top['height'])
        for column in (x0 - 1, x1):
            self.assertLess(float(np.abs(got[y0:y1, column] - 0.75).max()), 0.02)
        self.assertGreater(float(np.abs(was[y0:y1, x0 - 1] - 0.75).mean()), 0.1)       # (it was something else)
        self.assertEqual(ringed.others_changed()['texels'], 0)
        # without only_changed, every block the rectangle touches is encoded again
        whole = lightmap_writer.Fixture(BAR, 'Lighting_7190')
        whole.image(FLOOR, 1, texels, mask)
        self.assertGreater(whole.log[-1]['blocksPerMip'][0]['blocks'], 1000)


if __name__ == '__main__':
    unittest.main()
