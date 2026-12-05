"""Copies sized or mirrored (a project's sizeBy, research/editor-contracts.md section 19; the size tool plan, stage Z1)
built by the copy tool (native_copy.py) and read back from the written map: each clone's DrawScale3D is its donor's
times the multiplier and every component stands at T · R · diag(DrawScale · DrawScale3D · sizeBy) · its own transform;
the boxes, seeds, columns and shadow casters follow; an untouched sibling sharing the mesh stays as it was. The pure
parts (the carried matrix, the heights, the copy record) need no install; the builds read the bar."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import native_copy  # noqa: E402
import lighting_records as lighting  # noqa: E402
import lightmap_texels  # noqa: E402
import package_grow  # noqa: E402
import shadows  # noqa: E402
from export_math import multiply, transform  # noqa: E402   (on the path native_copy gives)

sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402
from fixtures import fake_relight  # noqa: E402

# URB_Bar as shipped: XCOM_BAR_UPK, else the LWR install's (tools/viewer/settings.py); without it the builds skip
BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
PL = native_copy.PL

# the copies, by the names failures show
ORIGINAL = 'XComLevelActor_37'          # a lamp post sized alone where it stands (its original hidden)
SIBLING = 'XComLevelActor_27'           # another lamp post drawing the same mesh, untouched
OFFSET = 'XComDestructibleActor_108'    # a keg the bar places at 0.9, its component given an offset here, copied
MIRRORED = 'XComDestructibleActor_104'  # a van's back panel the bar places mirrored (-1, 1, 1), copied sized
STOOL = 'XComDestructibleActor_100'     # a stool copied mirrored across its own Y
STRIP = 'XComFracLevelActor_17'         # a fracturing floor strip copied three levels up, mirrored across its own X
POD = 'XComLevelActor_350'              # a FogPod (its collision a simple box) copied unevenly: no collision in the game
LADDER = 'XComLadder_3'                 # a ladder copied half as deep and 0.8 as tall: its size on its mesh component
LIT_LADDER_AT = [528.0, 670.0, 24.0]    # where the bar's lamps reach a copy of that ladder that its own list lacks
TABLE = 'XComDestructibleActor_491'     # a pool table, which lists its top in AffectedChildren: copied with it,
TOP = 'XComDestructibleActor_45'       # both doubled and turned a quarter about the table's place
# the delivery van as one assembly (cab, glass, panels, roof): its building and two floor volumes go with its copy
VAN = ['XComDestructibleActor_104', 'XComDestructibleActor_524', 'XComDestructibleActor_525',
       'XComDestructibleActor_527', 'XComFracLevelActor_16', 'XComLevelActor_217', 'XComLevelActor_226']
CAB = 'XComDestructibleActor_527'
COMPONENT_OFFSET = ([0.0, 0.0, 16.0], [0, 4096, 0])


def component_matrix(p, ci):
    """A mesh component's own transform as the export reads it (its Translation, Rotation, Scale and Scale3D)."""
    return transform(p.effective(ci, 'Translation', [0, 0, 0]), p.effective(ci, 'Rotation', [0, 0, 0]),
                     [v * p.effective(ci, 'Scale', 1) for v in p.effective(ci, 'Scale3D', [1, 1, 1])])


def drawn_height(p, actor):
    """The height an actor's static meshes are drawn over, in the world."""
    z = []
    for ci in native_copy.subtree(p, actor):
        if native_copy.static_mesh(p, ci) > 0:
            m = lightmap_texels.world_matrix(p, ci)
            z += list(lightmap_texels.component_mesh(p, ci)['positions'] @ m[2, :3] + m[2, 3])
    return max(z) - min(z)


def brush_corners(p, volume):
    """A volume's brush's eight world corners (8 x 3), by its Location, Rotation and scales as the game places it."""
    origin, extent = native_copy.brush_bounds(p, volume)
    ds = p.effective(volume, 'DrawScale', 1.0)
    m = np.array(transform(*native_copy.placed_pose(p, volume),
                           [ds * v for v in p.effective(volume, 'DrawScale3D', [1.0, 1.0, 1.0])]))
    return (np.array([[origin[k] + (extent[k] if bit >> k & 1 else -extent[k]) for k in range(3)] + [1.0]
                      for bit in range(8)]) @ m.T)[:, :3]


def same_points(a, b, places=1):
    """Whether two sets of points are the same, in any order, to `places` decimals."""
    return sorted(map(tuple, np.round(a, places))) == sorted(map(tuple, np.round(b, places)))


class Pure(unittest.TestCase):
    def test_the_carried_matrix_takes_the_size_in_the_copys_own_axes(self):
        before = ([100.0, 0.0, 16.0], [0, 0, 0])
        after = ([0.0, 500.0, 16.0], [0, 16384, 0], [2.0, 1.0, 0.5])
        m = native_copy.carried(before, after)
        # a point 10 ahead of the original goes 20 ahead of the copy along its own X, which the quarter turn lays on Y
        self.assertEqual([round(v, 6) for v in (m @ [110.0, 0.0, 16.0, 1.0])[:3]], [0.0, 520.0, 16.0])
        # no size: the rigid move it was
        rigid = native_copy.carried(before, after[:2])
        self.assertTrue(np.allclose(rigid, native_copy.carried(before, after[:2] + (None,))))
        self.assertAlmostEqual(abs(np.linalg.det(rigid[:3, :3])), 1.0)
        self.assertTrue(np.allclose(native_copy.moved_box([90, 110, -5, 5, 16, 116], before, after),
                                    [-5.0, 5.0, 480.0, 520.0, 16.0, 66.0]))

    def test_heights_stretch_with_the_size_and_a_mirror_upside_down_swaps(self):
        before = ([0.0, 0.0, 16.0], [0, 0, 0])
        self.assertEqual(native_copy.height_carry(before, ([0.0, 0.0, 208.0], [0, 0, 0])), (1.0, 192.0))
        scale, shift = native_copy.height_carry(before, ([0.0, 0.0, 208.0], [0, 0, 0], [1.0, 1.0, 2.0]))
        self.assertEqual((scale, 16.0 * scale + shift, 116.0 * scale + shift), (2.0, 208.0, 408.0))
        scale, _ = native_copy.height_carry(before, ([0.0, 0.0, 16.0], [0, 0, 0], [1.0, -1.0, 1.0]))
        self.assertEqual(scale, 1.0)

    def test_a_copy_record_reads_its_size(self):
        rec = native_copy.copy_record(dict(actor='A', location=['1', 2, 3], rotation=[0, 0, 0], sizeBy=[2, '1', -1]))
        self.assertEqual(rec['sizeBy'], [2.0, 1.0, -1.0])
        self.assertIsNone(native_copy.copy_record(dict(actor='A', location=[0, 0, 0], sizeBy=[1, 1, 1]))['sizeBy'])
        self.assertNotIn('sizeBy', native_copy.copy_record(dict(actor='A', location=[0, 0, 0])))
        with self.assertRaises(ValueError):
            native_copy.copy_record(dict(actor='A', location=[0, 0, 0], sizeBy=[1, 0, 1]))

    def test_a_sized_ladders_climb_plays_its_new_height(self):
        """F-325: the climb moves the unit by its animations alone, so a ladder made taller with its donor's loops
        played the donor's climb and jumped the rest. Loops = nominal height / 64 - 3, the nominal height the donor's
        times the Z multiplier, to the nearest storey."""
        class Ladders:
            """Stand-in package: export 1 a ladder of `loops`, `tall` high; export 2 not a ladder."""
            def __init__(self, loops, tall):
                self.loops, self.tall = loops, tall

            def cls(self, i):
                return 'XComLadder' if i == 1 else 'XComLevelActor'

            def effective(self, i, key, default=None):
                return self.loops if key == 'LoopAnimations' and self.loops is not None else default

        def loops(loops, tall, size, climb=None, parapet=False):
            p = Ladders(loops, tall)
            with mock.patch.object(native_copy, 'placed_pose', lambda p, a: ([0.0, 0.0, 0.0], [0, 0, 0])), \
                 mock.patch.object(native_copy, 'piece_box', lambda p, a, *_: [0, 10, 0, 10, 0, p.tall]):
                return native_copy.ladder_loops(p, 1, size, climb, parapet)

        # the reported pipes: the game's 192 drain pipe (no loops saved) 2.11 as tall, 405.7, 6 storeys, 3 loops; its
        # climb of 6 storeys (a roof 399 over its foot) keeps that
        self.assertEqual(loops(None, 221.5, [1.0, 1.0, 2.112961]), 3)
        self.assertEqual(loops(None, 221.5, [1.0, 1.0, 2.112961], climb=6), 3)
        # the 256 pipe 2.13 as tall, 544.7: 9 storeys by itself, 8 by its climb (a roof 511 over its foot)
        self.assertEqual(loops(1, 285.5, [1.0, 1.0, 2.127659]), 6)
        self.assertEqual(loops(1, 285.5, [1.0, 1.0, 2.127659], climb=8), 5)
        # a climb only picks between the storeys either side: one far off moves the count no further
        self.assertEqual(loops(1, 285.5, [1.0, 1.0, 2.127659], climb=3), 5)
        self.assertEqual(loops(1, 285.5, [1.0, 1.0, 2.127659], climb=12), 6)
        self.assertEqual(loops(4, 477.0, [1.0, 1.0, 1.5], climb=5), 7)     # 672, exactly 10.5 storeys: 10 or 11
        self.assertIsNone(loops(4, 477.0, [1.0, 1.0, 1.0], climb=3))        # its own height: its own count
        self.assertEqual(native_copy.ladder_climb(dict(ladder=dict(foot=[53, 23, 6], top=[52, 23, 14]))), 8)
        self.assertIsNone(native_copy.ladder_climb(dict(ladder=None)))
        self.assertIsNone(native_copy.ladder_climb(dict()))
        self.assertEqual(loops(4, 477.0, [0.5, 1.0, 0.8]), 3)              # the bar's 448 ladder: 358.4, 6 storeys
        self.assertEqual(loops(4, 477.0, [1.0, 1.0, 1.15]), 5)             # 515.2, 8 storeys
        self.assertEqual(loops(4, 477.0, [1.0, 1.0, -1.15]), 5)            # upside down: its height the same
        self.assertEqual(loops(4, 477.0, [1.0, 1.0, 0.3]), 0)              # under 3 storeys: no loops, never fewer
        # the game's 128 pipes (no loops, under 192 tall): their nominal height their whole storeys
        self.assertEqual(loops(0, 150.0, [1.0, 1.0, 2.0]), 1)
        self.assertEqual(loops(0, 140.0, [1.0, 1.0, 3.0]), 3)
        # its donor's count kept: no size, its own height, a size that rounds to the same, or wider only
        for size in (None, [1.0, 1.0, 1.0], [1.0, 1.0, 1.05], [2.0, 0.5, 1.0]):
            self.assertIsNone(loops(4, 477.0, size), size)
        self.assertIsNone(loops(0, 221.5, [1.0, 1.0, 1.1]))
        self.assertIsNone(native_copy.ladder_loops(Ladders(4, 477.0), 2, [1.0, 1.0, 2.0]))    # not a ladder
        # over a parapet the get-off rises the same and drops a storey, so a storey more: the 256 pipe 1.5 as tall,
        # exactly 6 storeys (the roof's, so no side reaches 7), to a roof behind a parapet plays 4, not 3; with no
        # parapet its 3. The bar's 448 ladder sized just under 6 storeys the same: 4, its donor's count (None)
        self.assertEqual(loops(1, 285.5, [1.0, 1.0, 1.5], climb=6, parapet=True), 4)
        self.assertEqual(loops(1, 285.5, [1.0, 1.0, 1.5], climb=6), 3)
        self.assertIsNone(loops(4, 477.0, [1.0, 1.0, 0.857], climb=6, parapet=True))
        self.assertEqual(loops(4, 477.0, [1.0, 1.0, 0.857], climb=6), 3)
        # a copy already a storey over its roof (7.3 storeys for a climb of 6) keeps the 4 its sides give
        self.assertIsNone(loops(4, 477.0, [1.0, 1.0, 7.3 / 7], climb=6, parapet=True))
        # never more than a storey past its sides: a copy two storeys short of the climb keeps its nearer side
        self.assertEqual(loops(4, 477.0, [1.0, 1.0, 4 / 7], climb=6, parapet=True), 1)

    def test_stacked_ladders_have_the_higher_top_first(self):
        """Two ladders up a tower, the first's top the second's foot: the higher top's volume goes first in the
        level's list, so the shared tile is queued after it and the upper climb keeps its down link (ladder_order)."""
        lower = dict(top=[5, 5, 3], topVolume=dict(export=10))
        upper = dict(top=[6, 5, 6], topVolume=dict(export=11))
        self.assertEqual(native_copy.ladder_firsts([lower, upper], [10, 11]), [11, 10])
        self.assertEqual(native_copy.ladder_firsts([upper, lower], [11, 10]), [11, 10])
        # anything else that was first stays after them, in its order
        self.assertEqual(native_copy.ladder_firsts([lower, upper], [10, 7, 11, 3]), [11, 10, 7, 3])

    def test_a_volume_is_laid_over_its_carried_corners(self):
        # a van's floor volume's brush (its bounds' origin off its pivot), carried by a mirror, a size and a quarter
        # turn: laid as the same box, turned with the move, its scales positive
        origin, extent, uniform = [82.0, 0.0, -10.0], [142.0, 92.0, 118.0], 1.0
        local = np.array([[origin[k] + (extent[k] if bit >> k & 1 else -extent[k]) for k in range(3)] + [1.0]
                          for bit in range(8)])
        donor = np.array(transform([-669.0, -481.0, 128.0], [0, 0, 0], [1.0, 1.0, 1.0]))
        move = native_copy.carried(([-669.0, -481.0, 0.0], [0, 0, 0]), ([0.0, 500.0, 0.0], [0, 16384, 0], [-1.0, 2.0, 1.5]))
        corners = (local @ (move @ donor).T)[:, :3]
        location, scale = native_copy.volume_fit(corners, origin, extent, uniform, [0, 16384, 0])
        self.assertTrue(np.allclose(scale, [1.0, 2.0, 1.5]))
        laid = (local @ np.array(transform(location, [0, 16384, 0], scale)).T)[:, :3]
        self.assertTrue(same_points(laid, corners, 3))
        # no mirror: the pivot carried, as moved_pose carries it
        move = native_copy.carried(([-669.0, -481.0, 0.0], [0, 0, 0]), ([0.0, 500.0, 0.0], [0, 16384, 0], [2.0, 2.0, 2.0]))
        location, scale = native_copy.volume_fit((local @ (move @ donor).T)[:, :3], origin, extent, uniform, [0, 16384, 0])
        self.assertTrue(np.allclose(location, (move @ [-669.0, -481.0, 128.0, 1.0])[:3]))
        # a size that slants the box off the volume's axes (an eighth turn between them): the box in its own axes
        # that holds it, touching each of its corners' extremes
        move = native_copy.carried(([0.0, 0.0, 0.0], [0, 8192, 0]), ([0.0, 0.0, 0.0], [0, 8192, 0], [2.0, 1.0, 1.0]))
        corners = (local @ (move @ donor).T)[:, :3]
        location, scale = native_copy.volume_fit(corners, origin, extent, uniform, [0, 0, 0])
        laid = (local @ np.array(transform(location, [0, 0, 0], scale)).T)[:, :3]
        self.assertTrue(np.allclose(laid.min(0), corners.min(0)) and np.allclose(laid.max(0), corners.max(0)))
        self.assertTrue(all(v > 0 for v in scale))


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class SizedBuild(unittest.TestCase):
    """One quick build of the bar (a keg given a component offset first, as a made-up donor: no map of the install
    places one with a component offset) with every kind of sized copy, read back."""

    @classmethod
    def setUpClass(cls):
        folder = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        src = folder / 'URB_Bar.upk'
        cls.p0 = p0 = lighting.Package(BAR)
        g = package_grow.Grower(str(BAR))
        import native_lights
        keg = p0.by_name[PL + OFFSET]
        comp = next(c for c in native_copy.subtree(p0, keg) if native_copy.static_mesh(p0, c) > 0)
        walker = native_copy.Walker(p0, g)
        data = bytearray(g.export_data(comp))
        start = native_lights.props_start(p0, comp)
        data = native_lights.set_property(walker, g, data, start, 'Translation', 'StructProperty', 'Vector',
                                          struct.pack('<3f', *COMPONENT_OFFSET[0]))
        data = native_lights.set_property(walker, g, data, start, 'Rotation', 'StructProperty', 'Rotator',
                                          struct.pack('<3i', *COMPONENT_OFFSET[1]))
        g.relocate(comp, bytes(data))
        g.write(str(src))
        cls.p = p = lighting.Package(src)

        def own(name):
            i = p.by_name[PL + name]
            return [float(v) for v in p.own(i, 'Location', [0.0, 0.0, 0.0])], [int(v) for v in p.own(i, 'Rotation', [0, 0, 0])]
        cls.copies = {
            ORIGINAL: dict(actor=ORIGINAL, location=own(ORIGINAL)[0], rotation=own(ORIGINAL)[1], label='move:' + ORIGINAL,
                           sizeBy=[2.0, 1.0, 0.5]),
            OFFSET: dict(actor=OFFSET, location=[own(OFFSET)[0][0] + 192, own(OFFSET)[0][1], own(OFFSET)[0][2]],
                         rotation=own(OFFSET)[1], label=OFFSET + '_copy1', sizeBy=[1.5, 1.0, 2.0]),
            MIRRORED: dict(actor=MIRRORED, location=[own(MIRRORED)[0][0], own(MIRRORED)[0][1] - 288, 0.0],
                           rotation=own(MIRRORED)[1], label=MIRRORED + '_copy2', sizeBy=[1.0, 2.0, 1.0]),
            STOOL: dict(actor=STOOL, location=[own(STOOL)[0][0] + 96, own(STOOL)[0][1], own(STOOL)[0][2]],
                        rotation=[0, 8192, 0], label=STOOL + '_copy3', sizeBy=[1.0, -1.0, 1.0]),
            STRIP: dict(actor=STRIP, location=[own(STRIP)[0][0], own(STRIP)[0][1], own(STRIP)[0][2] + 192],
                        rotation=own(STRIP)[1], label=STRIP + '_copy4', sizeBy=[-1.0, 1.0, 1.0]),
            POD: dict(actor=POD, location=[-1296.0, -144.0, 16.0], rotation=[0, 0, 0], label=POD + '_copy5',
                      sizeBy=[2.0, 1.0, 0.5]),
            LADDER: dict(actor=LADDER, location=[own(LADDER)[0][0], own(LADDER)[0][1] - 384, own(LADDER)[0][2]],
                         rotation=own(LADDER)[1], label=LADDER + '_copy6', sizeBy=[0.5, 1.0, 0.8]),
        }
        # the pool table and its top as the editor sizes them together: each doubled in its own axes, the top's place
        # carried about the table's (both stand unturned)
        table, top = (native_copy.placed_pose(p, p.by_name[PL + n]) for n in (TABLE, TOP))
        pivot, turn = [table[0][0], table[0][1] - 480, table[0][2]], [0, 16384, 0]
        cls.copies[TABLE] = dict(actor=TABLE, location=pivot, rotation=turn, label=TABLE + '_copy7', sizeBy=[2.0, 2.0, 2.0])
        cls.copies[TOP] = dict(actor=TOP, location=[float(v) for v in np.array(transform(pivot, turn, [2, 2, 2]))
                                                    @ [*np.subtract(top[0], table[0]), 1.0]][:3],
                               rotation=turn, label=TOP + '_copy8', sizeBy=[2.0, 2.0, 2.0])
        out = folder / 'out'
        out.mkdir()
        cls.manifest = native_copy.build(native_copy.BuildState(
            src, out, 'URB_BarSized', [native_copy.copy_record(c) for c in cls.copies.values()],
            hides=[dict(name=ORIGINAL, label='move:' + ORIGINAL, box=None)]))
        cls.q = lighting.Package(out / 'URB_BarSized.upk')
        cls.sections = {s['actor']: s for s in cls.manifest['nativeCopies']['copies']}
        cls.addClassCleanup(delattr, cls, 'q')

    def clone(self, name):
        return self.sections[name]['export']

    def test_each_clone_reads_its_donors_scale_times_its_size(self):
        p, q = self.p, self.q
        for name, c in self.copies.items():
            if name == LADDER:
                continue        # (test_a_ladder_carries_its_size_on_its_mesh_component)
            with self.subTest(copy=name):
                original, clone = p.by_name[PL + name], self.clone(name)
                want = [a * k for a, k in zip(p.effective(original, 'DrawScale3D', [1.0, 1.0, 1.0]), c['sizeBy'])]
                got = [float(v) for v in q.effective(clone, 'DrawScale3D', [1.0, 1.0, 1.0])]
                self.assertTrue(np.allclose(got, want, atol=1e-6), (got, want))
                self.assertEqual(q.effective(clone, 'DrawScale', 1.0), p.effective(original, 'DrawScale', 1.0))
                self.assertEqual(self.sections[name]['sizeBy'], c['sizeBy'])
                self.assertTrue(np.allclose(self.sections[name]['drawScale3D'], want, atol=1e-6))
        # the bar's own scales: the keg's DrawScale 0.9 kept beside the multiplier, the van panel's mirror under it
        self.assertTrue(np.allclose(self.q.effective(self.clone(OFFSET), 'DrawScale3D'), [1.5, 1.0, 2.0]))
        self.assertAlmostEqual(self.q.effective(self.clone(OFFSET), 'DrawScale'), 0.9, places=6)
        self.assertTrue(np.allclose(self.q.effective(self.clone(MIRRORED), 'DrawScale3D'), [-1.0, 2.0, 1.0]))

    def test_each_component_stands_at_the_contracts_transform(self):
        p, q = self.p, self.q
        for name, c in self.copies.items():
            with self.subTest(copy=name):
                original = p.by_name[PL + name]
                ds, ds3 = p.effective(original, 'DrawScale', 1.0), p.effective(original, 'DrawScale3D', [1.0, 1.0, 1.0])
                actor = transform(c['location'], c['rotation'], [ds * v * k for v, k in zip(ds3, c['sizeBy'])])
                for old, clone_ci in self.sections[name]['exports'].items():
                    ci = p.by_name[old]
                    if native_copy.static_mesh(p, ci) <= 0:
                        continue
                    want = np.array(multiply(actor, component_matrix(p, ci)))
                    self.assertTrue(np.allclose(lightmap_texels.world_matrix(q, clone_ci), want, atol=1e-3))
                    # the component keeps its own transform: the keg's offset among them (a ladder's carries the size)
                    own = component_matrix(p, ci) if name != LADDER else component_matrix(p, ci) @ np.diag(c['sizeBy'] + [1.0])
                    self.assertTrue(np.allclose(component_matrix(q, clone_ci), own))
                    # and the box the Build seeded and lists by is the one the sized copy draws
                    self.assertTrue(np.allclose(
                        native_copy.piece_box(q, self.clone(name), c['location'], c['rotation']),
                        native_copy.piece_box(p, original, c['location'], c['rotation'], c['sizeBy']), atol=1e-2))
        self.assertEqual(component_matrix(self.p, next(
            ci for ci in native_copy.subtree(self.p, self.p.by_name[PL + OFFSET]) if native_copy.static_mesh(self.p, ci) > 0)),
            transform(*COMPONENT_OFFSET, [1, 1, 1]))

    def test_a_ladder_carries_its_size_on_its_mesh_component(self):
        """Long War's patches set every ladder's DrawScale3D back when the battle loads (EXP-03, EXP-119): a ladder's
        copy keeps the donor's DrawScale3D, and its mesh component's Scale3D is the donor's times the size."""
        p, q, c = self.p, self.q, self.copies[LADDER]
        original, clone = p.by_name[PL + LADDER], self.clone(LADDER)
        self.assertTrue(np.allclose(q.effective(clone, 'DrawScale3D', [1.0, 1.0, 1.0]),
                                    p.effective(original, 'DrawScale3D', [1.0, 1.0, 1.0])))
        section = self.sections[LADDER]
        self.assertTrue(np.allclose(section['drawScale3D'], p.effective(original, 'DrawScale3D', [1.0, 1.0, 1.0])))
        comps = [(p.by_name[old], ci) for old, ci in section['exports'].items() if p.cls(p.by_name[old]) in native_copy.MESH_COMPONENTS]
        self.assertTrue(comps)
        for ci, clone_ci in comps:
            want = [v * k for v, k in zip(p.effective(ci, 'Scale3D', [1.0, 1.0, 1.0]), c['sizeBy'])]
            self.assertTrue(np.allclose(q.effective(clone_ci, 'Scale3D', [1.0, 1.0, 1.0]), want, atol=1e-6))
            self.assertTrue(np.allclose(section['meshScale3D'][q.name(clone_ci)], want, atol=1e-6))
        self.assertTrue(native_copy.mesh_sized(p, original, c['sizeBy']))
        self.assertFalse(native_copy.mesh_sized(p, original, None))
        self.assertFalse(native_copy.mesh_sized(p, p.by_name[PL + POD], [2.0, 1.0, 0.5]))
        # the game's GetHeight reads the scaled bounds: 0.8 as tall
        self.assertAlmostEqual(drawn_height(q, clone) / drawn_height(p, original), 0.8, places=3)
        # and its climb plays that height (F-325): the bar's 448 ladder of 4 loops, 0.8 as tall, 6 storeys, 3 loops
        self.assertEqual(p.effective(original, 'LoopAnimations', 0), 4)
        self.assertEqual(q.effective(clone, 'LoopAnimations', 0), 3)
        self.assertEqual(section['loopAnimations'], 3)
        # the other copies saved no loops of their own
        for name in self.copies:
            if name != LADDER:
                self.assertIsNone(q.own(self.clone(name), 'LoopAnimations'), name)
                self.assertNotIn('loopAnimations', self.sections[name])

    def test_the_original_sized_alone_is_hidden_and_its_copy_stands_in_its_place(self):
        q, s = self.q, self.sections[ORIGINAL]
        self.assertIn(ORIGINAL, [h['name'] for h in self.manifest['nativeCopies']['hidden']])
        self.assertEqual(s['location'], self.copies[ORIGINAL]['location'])
        # its tiles were seeded over the sized box: twice as long, half as high as the lamp post
        box = native_copy.piece_box(self.p, self.p.by_name[PL + ORIGINAL], s['location'], s['rotation'], [2.0, 1.0, 0.5])
        self.assertTrue(np.allclose(s['tiles']['box'], box))
        whole = native_copy.piece_box(self.p, self.p.by_name[PL + ORIGINAL], s['location'], s['rotation'])
        self.assertAlmostEqual(box[5] - box[4], (whole[5] - whole[4]) / 2, places=2)
        self.assertEqual(q.effective(s['export'], 'Location'), q.effective(self.p.by_name[PL + ORIGINAL], 'Location'))

    def test_an_untouched_sibling_sharing_the_mesh_stays_as_it_was(self):
        p, q = self.p, self.q
        sib = p.by_name[PL + SIBLING]
        self.assertEqual(q.effective(q.by_name[PL + SIBLING], 'DrawScale3D', [1, 1, 1]),
                         p.effective(sib, 'DrawScale3D', [1, 1, 1]))
        for ci in native_copy.subtree(p, sib):
            if native_copy.static_mesh(p, ci) > 0:
                self.assertTrue(np.allclose(lightmap_texels.world_matrix(q, q.by_name[p.name(ci)]),
                                            lightmap_texels.world_matrix(p, ci)))
                mesh = native_copy.static_mesh(p, ci)
                self.assertEqual(native_copy.static_mesh(q, q.by_name[p.name(ci)]), q.by_name[p.name(mesh)])
                e0, e1 = p.exports[mesh - 1], q.exports[q.by_name[p.name(mesh)] - 1]
                self.assertEqual(p.data[e0['off']:e0['off'] + e0['size']], q.data[e1['off']:e1['off'] + e1['size']])

    def test_a_mirrored_copy_casts_its_shadow_with_its_faces_out(self):
        # (shadows.caster_triangles takes the determinant's sign, as for the game's own mirrored pieces): each of the
        # stool's copy's triangles faces as the reflection of the original's
        p, q = self.p, self.q
        original = p.by_name[PL + STOOL]
        c = self.copies[STOOL]
        (ci,) = [i for i in native_copy.subtree(p, original) if native_copy.static_mesh(p, i) > 0]
        clone_ci = self.sections[STOOL]['exports'][p.name(ci)]
        self.assertLess(np.linalg.det(lightmap_texels.world_matrix(q, clone_ci)[:3, :3]), 0)
        a, _ = shadows.caster_triangles(p, [ci])
        b, _ = shadows.caster_triangles(q, [clone_ci])
        # (the stool's turn is its archetype's: the export's and the game's pose)
        f = native_copy.carried((p.effective(original, 'Location'), p.effective(original, 'Rotation', [0, 0, 0])),
                                (c['location'], c['rotation'], c['sizeBy']))[:3, :3]
        self.assertTrue(np.allclose(f @ f.T, np.eye(3), atol=1e-6))
        na = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]) @ f.T
        nb = np.cross(b[:, 1] - b[:, 0], b[:, 2] - b[:, 0])
        big = np.linalg.norm(na, axis=1) > 1e-2
        self.assertTrue(big.sum() > 10)
        cos = (na[big] * nb[big]).sum(1) / np.linalg.norm(na[big], axis=1) / np.linalg.norm(nb[big], axis=1)
        self.assertGreater(cos.min(), 0.99)

    def test_a_mirrored_fracturing_copy_carries_its_columns_as_boxes(self):
        import frac_columns
        p, q = self.p, self.q
        original, clone = p.by_name[PL + STRIP], self.clone(STRIP)
        c = self.copies[STRIP]
        e = p.exports[original - 1]
        start = native_copy.legacy_props.props_start(p.data, e, p.names) - e['off']
        _, before = frac_columns.fragment_columns(native_copy.Walker(p), p.data[e['off']:e['off'] + e['size']], start)
        qe = q.exports[clone - 1]
        qstart = native_copy.legacy_props.props_start(q.data, qe, q.names) - qe['off']
        _, after = frac_columns.fragment_columns(native_copy.Walker(q), q.data[qe['off']:qe['off'] + qe['size']], qstart)
        self.assertEqual(len(after), len(before))
        pose = ((p.own(original, 'Location'), p.own(original, 'Rotation', [0, 0, 0])), (c['location'], c['rotation'], c['sizeBy']))
        for k, (b0, b1) in enumerate(zip(before, after)):
            self.assertTrue(np.allclose(b1['box'], native_copy.moved_box(b0['box'], *pose), atol=1e-2), k)
        # a mirror across the strip's own X at three levels up: the saved heights rise 192 and stay in order
        comp = p.own(original, 'FracturedStaticMeshComponent')
        qcomp = q.own(clone, 'FracturedStaticMeshComponent')
        for name in ('FragmentBoundsMinZ', 'FragmentBoundsMaxZ'):
            if p.own(comp, name) is not None:
                self.assertAlmostEqual(q.own(qcomp, name), p.own(comp, name) + 192, places=2)
        self.assertEqual(self.sections[STRIP]['columns']['columns'], len(before))


    def test_parts_sized_together_about_one_pivot_keep_their_link(self):
        # the table passes its damage on to its top (AffectedChildren); doubled together, the copies stand 253 apart,
        # not the 126 the originals do, and the table's copy still lists the top's: the top's place carried by the
        # table's move, size and turn with it, is where the top's copy stands
        p, q = self.p, self.q

        def children(pkg, i):
            e = pkg.exports[i - 1]
            start = native_copy.legacy_props.props_start(pkg.data, e, pkg.names) - e['off']
            return native_copy.object_array(native_copy.Walker(pkg), pkg.data[e['off']:e['off'] + e['size']], start,
                                            'AffectedChildren')
        self.assertEqual(children(p, p.by_name[PL + TABLE]), [p.by_name[PL + TOP]])
        apart = np.linalg.norm(np.subtract(self.copies[TOP]['location'], self.copies[TABLE]['location']))
        self.assertGreater(apart - np.linalg.norm(np.subtract(native_copy.placed_pose(p, p.by_name[PL + TOP])[0],
                                                              native_copy.placed_pose(p, p.by_name[PL + TABLE])[0])),
                           native_copy.PART_MATCH)
        self.assertEqual(children(q, self.clone(TABLE)), [self.clone(TOP)])
        self.assertEqual(self.sections[TABLE]['parts'], [dict(child=TOP, copy=self.clone(TOP))])
        self.assertEqual(children(q, q.by_name[PL + TABLE]), [q.by_name[PL + TOP]])        # the original keeps its own

    def test_an_uneven_size_of_a_box_collision_is_said_lost_and_an_even_one_or_a_mirror_is_not(self):
        # the game cannot size a box, sphere or capsule unevenly: such a copy gets no collision (EXP-117, F-319)
        self.assertEqual(self.sections[POD]['collisionLost'], ['FogPod.Meshes.FogPod'])
        self.assertNotIn('collisionLost', self.sections[STOOL], 'a mirror alone is even')
        p = self.p0
        pod = p.by_name[PL + POD]
        mapping = {i: i for i in native_copy.subtree(p, pod)}
        self.assertEqual(native_copy.collision_lost(p, mapping, [1.5, 1.5, 1.5]), [])
        self.assertEqual(native_copy.collision_lost(p, mapping, [2.0, 1.0, 0.5]), ['FogPod.Meshes.FogPod'])
        # a convex hull the game cooks at any scale
        bin_ = p.by_name[PL + 'XComDestructibleActor_61']
        self.assertEqual(native_copy.collision_lost(p, {i: i for i in native_copy.subtree(p, bin_)}, [2.0, 1.0, 0.5]), [])


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class SizedVan(unittest.TestCase):
    """The bar's delivery van copied as one assembly, its building and floor volumes going with it, in one quick build:
    doubled about its cab, and mirrored front to back, stretched and turned a quarter about it. Each part's copy is
    placed and sized as the editor sizes an assembly: the van's own matrix about the cab, in each part's own axes."""

    MOVES = {'doubled': ([0.0, -600.0, 0.0], 0, [2.0, 2.0, 2.0]),
             'mirrored': ([0.0, -1200.0, 0.0], 16384, [-1.0, 2.0, 1.5])}

    @classmethod
    def setUpClass(cls):
        folder = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        cls.p = p = lighting.Package(BAR)
        pivot = native_copy.placed_pose(p, p.by_name[PL + CAB])[0]
        cls.matrices, copies = {}, []
        for name, (shift, yaw, size) in cls.MOVES.items():
            # (the van's parts stand unturned or a half turn round, so a size in the van's axes is one in each part's)
            m = np.array(transform(np.add(pivot, shift), [0, yaw, 0], size)) @ np.array(
                transform(np.negative(pivot), [0, 0, 0], [1, 1, 1]))
            cls.matrices[name] = m
            for n in VAN:
                at, rot = native_copy.placed_pose(p, p.by_name[PL + n])
                copies.append(dict(actor=n, location=[float(v) for v in (m @ [*at, 1.0])[:3]],
                                   rotation=[rot[0], rot[1] + yaw, rot[2]], label=f'{n}_{name}', assembly='add:' + name,
                                   family='van', sizeBy=size))
        cls.manifest = native_copy.build(native_copy.BuildState(BAR, folder, 'URB_BarSizedVan',
                                                                [native_copy.copy_record(c) for c in copies]))
        cls.q = lighting.Package(folder / 'URB_BarSizedVan.upk')
        cls.addClassCleanup(delattr, cls, 'q')
        cls.vans = {v['assembly'][len('add:'):]: v for v in cls.manifest['nativeCopies']['vans']}

    def test_the_vans_volumes_stand_over_their_donors_corners_carried(self):
        p, q = self.p, self.q
        self.assertEqual(set(self.vans), set(self.MOVES))
        for name, van in self.vans.items():
            self.assertEqual(van['building']['original'], 'XComBuildingVolume_3')
            self.assertEqual(sorted(f['original'] for f in van['floorVolumes']), ['XComFloorVolume_2', 'XComFloorVolume_3'])
            for f in [van['building']] + van['floorVolumes']:
                with self.subTest(van=name, volume=f['original']):
                    donor = brush_corners(p, p.by_name[PL + f['original']])
                    want = (np.c_[donor, np.ones(8)] @ self.matrices[name].T)[:, :3]
                    self.assertTrue(same_points(brush_corners(q, f['export']), want), (brush_corners(q, f['export']), want))
                    # a mirror laid as the same box the right way round; the record says what was written
                    written = q.effective(f['export'], 'DrawScale3D')
                    self.assertTrue(all(v > 0 for v in written))
                    self.assertTrue(np.allclose(f['drawScale3D'], written, atol=1e-6))

    def test_the_doubled_vans_floor_volumes_are_twice_as_large(self):
        for f in self.vans['doubled']['floorVolumes']:
            box = brush_corners(self.q, f['export'])
            self.assertTrue(np.allclose(box.max(0) - box.min(0), [568.0, 368.0, 472.0], atol=1e-2))
        box = brush_corners(self.q, self.vans['doubled']['building']['export'])
        self.assertTrue(np.allclose(box.max(0) - box.min(0), [600.0, 400.0, 968.0], atol=1e-2))


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class SizedLadderBaked(unittest.TestCase):
    """A ladder copied 1.15 as tall where the bar's lamps reach it, in a baked build (the relight stubbed: what is
    checked is the grown map the Build writes and reads back). Its size goes on its mesh component's Scale3D, which
    only its archetype could save, so the property is added among the tagged properties, ahead of the lightmap record
    whose list of lights grows: written before the lights, it moved their places and the build failed reading the
    map back (a singular matrix)."""

    @classmethod
    def setUpClass(cls):
        folder = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        cls.p = p = lighting.Package(BAR)
        cls.copy = dict(actor=LADDER, location=LIT_LADDER_AT, rotation=native_copy.placed_pose(p, p.by_name[PL + LADDER])[1],
                        label=LADDER + '_copy1', sizeBy=[1.0, 1.0, 1.15])
        calls = []
        with mock.patch.object(native_copy.subprocess, 'run', fake_relight(calls)):
            cls.manifest = native_copy.build(native_copy.BuildState(
                BAR, folder, 'URB_BarLitLadder', [native_copy.copy_record(cls.copy)], bake=True,
                cache='URB_BarLitLadder_Lighting'))
        cls.q = lighting.Package(folder / 'grown' / 'URB_Bar.upk')
        cls.addClassCleanup(delattr, cls, 'q')
        (cls.section,) = cls.manifest['nativeCopies']['copies']

    def test_its_lightmap_lists_its_donors_lights_and_the_lamps_that_reach_it(self):
        p, q, s = self.p, self.q, self.section
        comps = [(p.by_name[old], ci) for old, ci in s['exports'].items() if q.cls(ci) in native_copy.MESH_COMPONENTS]
        self.assertTrue(comps)
        for ci, clone_ci in comps:
            # (the case: its donor saves no Scale3D, so the copy's is added ahead of its lightmap)
            self.assertIsNone(p.effective(ci, 'Scale3D'))
            kept = [x for x in s['extraLights'][p.name(ci)] if x['kept']]
            self.assertTrue(kept, 'no lamp of the bar reaches the copy that its donor does not list: no case')
            listed = lighting.component_record(p, ci)['lods'][0]['lightmap']
            got = lighting.component_record(q, clone_ci)['lods'][0]['lightmap']
            self.assertEqual(got['lightGuids'][:len(listed['lightGuids'])], listed['lightGuids'])
            self.assertEqual(len(got['lightGuids']), len(listed['lightGuids']) + len(kept))
            # the rest of its record as a copy's: its own textures, the size on its component
            self.assertEqual([q.name(x['index']) for x in got['slots'] if x['index'] > 0],
                             [s['textures'][p.name(x['index'])] for x in listed['slots'] if x['index'] > 0])
            self.assertTrue(np.allclose(q.effective(clone_ci, 'Scale3D'),
                                        native_copy.mesh_scale(p, ci, self.copy['sizeBy']), atol=1e-6))
        self.assertTrue(np.allclose(q.effective(s['export'], 'DrawScale3D', [1.0, 1.0, 1.0]),
                                    p.effective(p.by_name[PL + LADDER], 'DrawScale3D', [1.0, 1.0, 1.0])))
        # its climb's loops for 1.15 as tall, on the actor beside its grown map (F-325): 515.2, 8 storeys, 5 loops
        self.assertEqual(q.effective(s['export'], 'LoopAnimations', 0), 5)
        self.assertEqual(s['loopAnimations'], 5)


if __name__ == '__main__':
    unittest.main()
