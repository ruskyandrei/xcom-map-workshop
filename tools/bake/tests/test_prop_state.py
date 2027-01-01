"""Props built already broken (prop_state.py; the broken props plan, S21, D3), on the bar: a window built damaged, the
delivery van's cab and wall and a trash can built destroyed where they stand, and a copy of a trash can built
destroyed. Each component draws its state's mesh with its swap record's light (F-261), each actor's emptied lists
read back empty, collision is off on the actor where the swap turns it off (F-262), the tiles are worked out again
under a rebuild volume over both meshes' box, and the same edit builds the same bytes twice."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import native_copy  # noqa: E402
import lighting_records as lighting  # noqa: E402
import package_grow  # noqa: E402
import prop_looks  # noqa: E402
import prop_state  # noqa: E402
import relight  # noqa: E402
import shadows  # noqa: E402

sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
PL = native_copy.PL
WINDOW, CAB, WALL, TRASH = ('XComDestructibleActor_103', 'XComDestructibleActor_527', 'XComDestructibleActor_104',
                            'XComDestructibleActor_0')
SEDAN, GLASS = 'XComDestructibleActor_136', 'XComFracLevelActor_50'     # a sedan and its glass (its HidingPartner)
STATES = [dict(name=WINDOW, state='damaged'), dict(name=CAB, state='destroyed'), dict(name=WALL, state='destroyed'),
          dict(name=TRASH, state='destroyed'), dict(name=SEDAN, state='destroyed'), dict(name=GLASS, state='destroyed')]
COPY = dict(actor='XComDestructibleActor_1', location=[100.0, 200.0, 0.0], rotation=[0, 0, 0], label='trash_copy1',
            state='destroyed')


def textures(lod):
    """A LOD record's lightmap as it reads it: its type, and its slots' textures and scales (not where they lie)."""
    lm = lod['lightmap']
    return lm['type'], [(s['index'], s['scale']) for s in lm.get('slots', [])], lm.get('coordinateScale'), lm.get('coordinateBias')


def build(folder):
    st = native_copy.BuildState(BAR, Path(folder), 'URB_Bar_Broken', [native_copy.copy_record(COPY)],
                                piece_states=STATES)
    return native_copy.build(st), lighting.Package(Path(folder) / 'URB_Bar_Broken.upk')


class SwapShadows(unittest.TestCase):
    def test_the_ordered_swap_and_only_this_components_live_maps_are_required(self):
        record = dict(state='destroyed', component=9, actor=8, label='vehicle', light='own lightmap kept', emptied=[])

        def lod(*refs):
            return dict(shadowMaps=dict(refs=list(refs)))

        records = dict(lods=[lod(11, 12, 21, 22)], swaps=[lod(10), lod(11, 12)])
        with patch.object(prop_looks, 'swap_records', return_value=records):
            prop_state.check(None, record, [21, 22])
            for refs in ((11, 21, 22), (12, 11, 21, 22), (11, 12, 22, 21), (11, 12, 21, 22, 23)):
                records['lods'] = [lod(*refs)]
                with self.subTest(refs=refs), self.assertRaisesRegex(ValueError, 'shadow maps'):
                    prop_state.check(None, record, [21, 22])


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class InTheMap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.manifest, cls.q = build(Path(cls.tmp.name) / 'a')
        cls.p = lighting.Package(BAR)
        cls.record = cls.manifest['nativeCopies']['pieceStates']

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def piece(self, name):
        return next(r for r in self.record['inPlace'] if r['label'] == name)

    def test_each_piece_draws_its_states_mesh_lit_by_its_swap_record(self):
        p, q = self.p, self.q
        for name, mesh in ((WINDOW, 'ComKitWindow_StandardDouble_DAMAGE'), (CAB, 'DeliveryVanCabDestro'),
                           (WALL, 'DeliveryVanBackLeftDestro'), (TRASH, 'Trashcan_B_Destro')):
            with self.subTest(name):
                a = q.by_name[PL + name]
                c = prop_looks.component(q, a)
                self.assertEqual(q.name(q.own(c, 'StaticMesh', 0)).rsplit('.', 1)[-1], mesh)
                rec = self.piece(name)
                self.assertEqual((rec['light'], rec['readBack']), ('swap', True))
                # the first LOD holds what the state's swap record held in the map as shipped
                slot = 0 if rec['state'] == 'damaged' else 1
                before = prop_looks.swap_records(p, prop_looks.component(p, p.by_name[PL + name]))
                after = prop_looks.swap_records(q, c)
                self.assertEqual(textures(after['lods'][0]), textures(before['swaps'][slot]))
                self.assertEqual(after['lods'][0]['shadowMaps']['refs'], before['swaps'][slot]['shadowMaps']['refs'])
                # the records themselves stay as they were
                self.assertEqual([textures(s) for s in after['swaps']], [textures(s) for s in before['swaps']])

    def test_a_cars_glass_is_broken_out_with_its_car(self):
        import gen_mesh
        import made_blasts
        q, p = self.q, self.p
        rec = self.piece(GLASS)
        self.assertEqual((rec['look'], rec['readBack'], rec['emptied']), ('glass out', True, []))
        comp = q.own(q.by_name[PL + GLASS], 'FracturedStaticMeshComponent')
        n = len(gen_mesh.read(p, p.effective(p.own(p.by_name[PL + GLASS], 'FracturedStaticMeshComponent'), 'StaticMesh'))
                ['fractured']['fragments'])
        self.assertEqual(rec['fragments'], n)
        self.assertFalse(any(made_blasts.shown_of(q.effective(comp, 'EditorPaintedVisibleFragments'), n)))
        # its car's wreck, which keeps its collision and loses its blast
        car = self.piece(SEDAN)
        self.assertEqual((car['mesh'], car['collisionOff']), ('VEH_DestroyedHull.Meshes.VEH_DestCarA', False))
        self.assertEqual(q.refs(q.own(q.by_name[PL + SEDAN], 'DestroyedEvents')), [])

    def test_the_events_are_emptied_as_the_state_asks(self):
        q = self.q
        window = q.by_name[PL + WINDOW]
        self.assertEqual(q.refs(q.own(window, 'DamagedEvents')), [])
        self.assertGreater(len(q.structs(q.own(window, 'DestroyedEvents'))), 0)     # a blast still removes it
        for name in (CAB, WALL, TRASH):
            a = q.by_name[PL + name]
            self.assertEqual((q.refs(q.own(a, 'DamagedEvents')), q.refs(q.own(a, 'DestroyedEvents'))), ([], []), name)
        self.assertEqual(prop_looks.states(q, q.by_name[PL + CAB]), {})

    def test_collision_is_off_on_the_actor_where_the_swap_turns_it_off(self):
        q = self.q
        for name, off in ((WINDOW, False), (CAB, False), (WALL, True), (TRASH, True)):
            a = q.by_name[PL + name]
            self.assertEqual(self.piece(name)['collisionOff'], off, name)
            if off:
                self.assertEqual((q.own(a, 'bCollideActors'), q.own(a, 'bBlockActors'), q.own(a, 'CollisionType')),
                                 (False, False, 'COLLIDE_NoCollision'), name)
            else:
                self.assertIsNone(q.own(a, 'CollisionType'), name)
        # a swap that clears the component's materials leaves an empty list over its archetype's; the window keeps them
        self.assertEqual(q.refs(q.own(prop_looks.component(q, q.by_name[PL + CAB]), 'Materials')), [])
        self.assertEqual((self.piece(WINDOW)['materials'], self.piece(CAB)['materials']), ('kept', 'cleared'))

    def test_the_tiles_are_worked_out_again_under_a_rebuild_volume(self):
        tiles = self.record['tiles']
        self.assertTrue(tiles['regions'])
        self.assertTrue(all('volume' in r for r in tiles['regions']))
        for r in tiles['regions']:
            self.assertEqual(self.q.cls(r['volume']), 'XComRebuildWorldDataVolume')
        # the box holds both meshes
        p = self.p
        box = prop_state.state_box(p, p.by_name[PL + TRASH], 'destroyed')
        whole = native_copy.piece_box(p, p.by_name[PL + TRASH], p.own(p.by_name[PL + TRASH], 'Location'),
                                      p.own(p.by_name[PL + TRASH], 'Rotation', [0, 0, 0]))
        self.assertTrue(all(box[2 * k] <= whole[2 * k] and box[2 * k + 1] >= whole[2 * k + 1] for k in range(3)))
        # (F-317) the sedan and its glass save no Rotation, their archetypes turning them a quarter: the boxes their
        # tiles are worked out under stand where the map places them
        for name in (SEDAN, GLASS):
            i = p.by_name[PL + name]
            self.assertIsNone(p.own(i, 'Rotation'))
            whole = native_copy.piece_box(p, i, p.effective(i, 'Location'), p.effective(i, 'Rotation'))
            box = prop_state.state_box(p, i, 'destroyed')
            self.assertTrue(all(box[2 * k] <= whole[2 * k] + 0.01 and box[2 * k + 1] >= whole[2 * k + 1] - 0.01
                                for k in range(3)), (name, box, whole))

    def test_a_copy_takes_its_state_on_its_clone(self):
        (rec,) = self.record['onCopies']
        q = self.q
        clone = q.by_name[PL + rec['copy']]
        self.assertNotEqual(rec['copy'], 'XComDestructibleActor_1')
        self.assertEqual(q.name(q.own(prop_looks.component(q, clone), 'StaticMesh', 0)), 'Trashcan_B.Meshes.Trashcan_B_Destro')
        self.assertEqual(q.refs(q.own(clone, 'DestroyedEvents')), [])
        # its original stays whole
        original = q.by_name[PL + 'XComDestructibleActor_1']
        self.assertEqual(q.name(q.effective(prop_looks.component(q, original), 'StaticMesh', 0)), 'Trashcan_B.Meshes.Trashcan_B')
        (section,) = [s for s in self.manifest['nativeCopies']['copies'] if s['actor'] == 'XComDestructibleActor_1']
        self.assertEqual(section['state'], 'destroyed')

    def test_damaged_copy_keeps_swap_shadows_then_receives_the_live_lamp(self):
        import shadowmaps
        copied = dict(COPY, actor=WINDOW, state='damaged', label='window_copy1')
        lamp = dict(name='livePoint', **{'from': 'PointLight_0'}, location=[100, 200, 90], rotation=[0, 0, 0],
                    light=dict(brightness=6, radius=300), guidSeed='live|window', breakable=True)
        with tempfile.TemporaryDirectory() as folder:
            st = native_copy.BuildState(BAR, Path(folder), 'BarWindow', [native_copy.copy_record(copied)],
                                        lights=dict(adds=[lamp]))
            manifest = native_copy.build(st)
            record, = st.state_copies
            self.assertTrue(record['readBack'])
            ci = record['component']
            guid = manifest['lights']['edits'][0]['guids']['LightGuid']
            live, = [r['export'] for r in shadowmaps.shadow_maps(st.q, ci) if r['guid'] == guid]
            records = prop_looks.swap_records(st.q, ci)
            self.assertEqual(records['lods'][0]['shadowMaps']['refs'], records['swaps'][0]['shadowMaps']['refs'] + [live])
            for unexpected in ([], [live + 1], [live, live]):
                with self.assertRaisesRegex(ValueError, 'shadow maps'):
                    prop_state.check(st.q, record, unexpected)

    def test_the_relight_casts_the_old_mesh_before_the_edit(self):
        q = self.q
        comp = prop_looks.component(q, q.by_name[PL + TRASH])
        new = shadows.caster_triangles(q, [comp])[0]
        old = shadows.caster_triangles(q, [comp], mesh='Trashcan_B.Meshes.Trashcan_B')[0]
        shipped = shadows.caster_triangles(self.p, [prop_looks.component(self.p, self.p.by_name[PL + TRASH])])[0]
        self.assertEqual(len(old), len(shipped))
        self.assertNotEqual(len(old), len(new))
        args = relight.arguments().parse_args(['in.upk', 'out', 'V', '--cache', 'V_Lighting',
                                               '--swapped-in-place', TRASH + '=Trashcan_B.Meshes.Trashcan_B'])
        *_, moved, _, _ = relight.edit_arguments(relight.arguments(), args)
        self.assertEqual(moved, [dict(source=TRASH, location=None, rotation=None, mesh='Trashcan_B.Meshes.Trashcan_B')])

    def test_the_same_edit_builds_the_same_bytes(self):
        with tempfile.TemporaryDirectory() as other:
            build(Path(other))
            self.assertEqual((Path(other) / 'URB_Bar_Broken.upk').read_bytes(),
                             (Path(self.tmp.name) / 'a' / 'URB_Bar_Broken.upk').read_bytes())


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class Refused(unittest.TestCase):
    def test_a_state_with_no_look_and_a_piece_taken_out_are_errors(self):
        p, g = lighting.Package(BAR), package_grow.Grower(str(BAR))
        with self.assertRaisesRegex(ValueError, 'no destroyed look'):
            prop_state.apply(g, p, p.by_name[PL + WINDOW], None, 'destroyed')       # gone when destroyed
        with self.assertRaisesRegex(ValueError, 'no damaged look'):
            prop_state.apply(g, p, p.by_name[PL + TRASH], None, 'damaged')
        with self.assertRaisesRegex(ValueError, 'takes the piece out'):
            prop_state.states_in_place(g, p, [dict(name=TRASH, state='destroyed')], gone={p.by_name[PL + TRASH]})
        with self.assertRaisesRegex(ValueError, 'no such actor'):
            prop_state.states_in_place(g, p, [dict(name='XComDestructibleActor_99999', state='destroyed')])


if __name__ == '__main__':
    unittest.main()
