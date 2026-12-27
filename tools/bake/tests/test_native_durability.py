"""Read durability back from the grown map, including the columns that actually take a fracture hit."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402
import native_copy  # noqa: E402
import native_durability  # noqa: E402
import lighting_records as lighting  # noqa: E402
import scene_metadata  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
POLICE, NO_POLICE = labpaths.install_map('URB_PoliceStation')
PORTENT, NO_PORTENT = labpaths.install_map('DLC2_1_Portent')
PL = native_copy.PL
PROP, DOOR = 'XComDestructibleActor_34', 'XComInteractiveLevelActor_7'
WALL, OTHER = 'XComDecoFracLevelActor_17', 'XComDecoFracLevelActor_16'
ROOF, GLASS = 'XComFracLevelActor_3', 'XComFracLevelActor_16'
HOLD = 'indestructible'


class Toughness(unittest.TestCase):
    def test_preserves_the_props_hit_types_without_exception_to_invincibility(self):
        source = dict(kind='prop', health=17, flags=list(scene_metadata.TOUGHNESS_FLAGS))
        self.assertEqual(native_durability.toughness(source, 25), (25, ['bFragile', 'bImmuneToAreaBurnDamage']))
        self.assertEqual(native_durability.toughness(source, HOLD),
                         (17, ['bInvincible', 'bFragile', 'bImmuneToAreaBurnDamage']))
        self.assertEqual(native_durability.toughness(dict(source, kind='fracture'), 2147483647), (2147483647, []))

    def test_rejects_invalid_health(self):
        for bad in (0, -1, 2147483648, True, False, None, 1.5, '5', 'default', {}):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'durability'):
                native_durability.toughness(dict(kind='fracture'), bad)


def columns(q, actor):
    return q.structs(q.own(actor, 'FragmentColumns'))


def neighbours(q, actor):
    return {n[('FracActor', 0)]['value'] for c in columns(q, actor)
            for n in q.structs(c.get(('FracActorCache', 0), {}).get('value'))}


def edit():
    wall = dict(kind='fracWall', version=2, wall=dict(x0=0.0, x1=384.0, openings=[], seed=3, posts=[[8.0, 24.0]]),
                blasts=[dict(at=[192.0, 12.0, 100.0], radius=96.0)])
    post = dict(kind='fracWall', version=2, wall=dict(x0=0.0, x1=40.0, openings=[], seed=3, posts=[[8.0, 32.0]]))
    slab = dict(kind='fracSlab', version=1, slab=dict(x0=0.0, x1=384.0, y0=0.0, y1=288.0, seed=4, holes=[]),
                blasts=[dict(at=[192.0, 144.0, 0.0], radius=96.0)])
    blast = [dict(at=[0.0, 0.0, 0.0], radius=200.0)]
    copies = [dict(actor=PROP, label='Default', location=[100, 200, 0]),
              dict(actor=PROP, label='Held', location=[196, 200, 0], durability=HOLD),
              dict(actor=PROP, label='Custom', location=[292, 200, 0], durability=28),
              dict(actor=ROOF, label='Copy', location=[-1056, -576, 400], durability=HOLD, blasts=blast, breaksFurther=True),
              # Both walls move 384 along X. The neighbouring copy would normally keep a link to this wall.
              dict(actor=WALL, label='Held copy', location=[-672, 864, 16], durability=HOLD),
              dict(actor=OTHER, label='Alongside', location=[-768, 672, 16]),
              dict(actor=WALL, label='Wall', location=[-1728, -960, 16], rotation=[0, 0, 0], generated=wall, durability=71),
              dict(actor=WALL, label='Held wall', location=[-1344, -960, 16], rotation=[0, 0, 0], generated=wall, durability=HOLD),
              dict(actor=WALL, label='Post', location=[-576, -960, 16], rotation=[0, 0, 0], generated=post, durability=71),
              dict(actor=ROOF, label='Slab', location=[-1728, -1056, 400], rotation=[0, 0, 0], generated=slab, durability=72),
              dict(actor=ROOF, label='Held slab', location=[-1344, -1056, 400], rotation=[0, 0, 0],
                   generated=dict(slab, breaksInBattle=True), durability=HOLD)]
    window = 'XComDestructibleActor_103'
    pieces = [(PROP, 11), (DOOR, HOLD), (WALL, HOLD), (GLASS, 43), (ROOF, 97), (window, 150)]
    return dict(copies=copies, pieceDurability=[dict(name=n, durability=d) for n, d in pieces],
                pieceBlasts=[dict(name=ROOF, blasts=blast)], pieceFlags=[dict(name=PROP, flags=dict(mouse=False))],
                pieceStates=[dict(name=window, state='damaged')])


@unittest.skipUnless(PORTENT and PORTENT.exists(), NO_PORTENT)
class PortentRoof(unittest.TestCase):
    def test_releasing_or_cutting_a_roof_starts_from_the_visible_surface(self):
        import gen_mesh
        import made_blasts
        p = lighting.Package(PORTENT)
        comp = p.own(p.by_name[PL + ROOF], 'FracturedStaticMeshComponent')
        mesh = gen_mesh.read(p, p.effective(comp, 'StaticMesh'))
        centres = made_blasts.fragment_centres(mesh['lods'][0], 120)
        shown = made_blasts.shown_of(p.effective(comp, 'EditorPaintedVisibleFragments'), 120)
        self.assertEqual(shown.count(False), 37)
        self.assertFalse(shown[91])
        blasts = [dict(at=centres[91], radius=24)]
        self.assertEqual(made_blasts.hidden_at(centres, blasts), [91])
        copies = [dict(actor=ROOF, label='Intact', location=[-2016, 1920, 464], durability=40),
                  dict(actor=ROOF, label='Broken', location=[-2016, 1920, 912], durability=40, blasts=blasts)]
        with tempfile.TemporaryDirectory() as folder:
            edit = dict(copies=copies, pieceBlasts=[dict(name=ROOF, blasts=blasts)])
            st = native_copy.edit_state(PORTENT, Path(folder), 'RoofDamage', edit, tiles=False)
            result = native_copy.build(st)['nativeCopies']
            q = lighting.Package(st.dst)
        # The protected original has one actual hole in its mesh. The other painted fragments stay.
        cut = result['pieceBlasts']['inPlace'][0]
        self.assertEqual((cut['knocked'], cut['hidden']), (1, 1))
        self.assertTrue(cut['keptWhole'])
        cut_mesh = gen_mesh.read(q, q.effective(comp, 'StaticMesh'))
        remaining = made_blasts.fragment_centres(cut_mesh['lods'][0], 120)
        self.assertEqual([i for i, c in enumerate(remaining) if c is None], [91])
        # Custom health releases both copies. Only the one with an authored blast starts broken.
        for copy in result['copies']:
            c = q.own(copy['export'], 'FracturedStaticMeshComponent')
            self.assertFalse(q.effective(c, 'bPreventChunkRemoval', False))
            mask = made_blasts.shown_of(q.effective(c, 'EditorPaintedVisibleFragments'), 120)
            gone = [91] if copy['label'] == 'Broken' else []
            self.assertEqual([i for i, on in enumerate(mask) if not on], gone)
            self.assertEqual(struct.unpack_from('<i', q.effective(c, 'DestroyedChunks'))[0], len(gone))


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class DurabilityInMap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        st = native_copy.edit_state(BAR, Path(tmp.name), 'Durability', edit(), tiles=False)
        cls.m = native_copy.build(st)['nativeCopies']
        cls.p, cls.q = st.p, lighting.Package(st.dst)
        cls.ids = {c['label']: c['export'] for c in cls.m['copies']}
        cls.made = {c['label']: c for c in cls.m['generatedWalls']}

    def test_per_actor_toughness_leaves_shared_glass_and_the_unedited_copy_alone(self):
        q, p = self.q, self.p
        original = q.by_name[PL + PROP]
        shared = p.effective(original, 'Toughness')
        self.assertIsNone(p.own(original, 'Toughness'))  # inherited
        self.assertEqual(q.effective(self.ids['Default'], 'Toughness'), shared)
        self.assertEqual(q.properties(shared)[0], p.properties(shared)[0])
        self.assertTrue(q.own(original, 'bIgnoreFor3DCursorCollision'))
        for actor, hp, held in ((original, 11, False), (self.ids['Custom'], 28, False), (self.ids['Held'], 10, True)):
            ref = q.own(actor, 'Toughness')
            self.assertEqual(q.exports[ref - 1]['outer'], actor)
            self.assertEqual(q.cls(ref), 'XComDestructibleActor_Toughness')
            self.assertEqual(q.own(ref, 'Health'), hp)
            self.assertTrue(q.own(ref, 'bFragile'))
            self.assertEqual(q.effective(ref, 'bInvincible', False), held)
        self.assertTrue(q.own(q.own(q.by_name[PL + DOOR], 'Toughness'), 'bInvincible'))
        lane = self.m['pieceDurability']
        self.assertEqual((len(lane['onCopies']), len(lane['inPlace'])), (9, 6))
        self.assertTrue(all(rec['readBack'] for rec in lane['inPlace'] + lane['onCopies']))
        window = q.by_name[PL + 'XComDestructibleActor_103']
        self.assertEqual(q.own(q.own(window, 'Toughness'), 'Health'), 150)
        self.assertTrue(self.m['pieceStates']['inPlace'][0]['readBack'])

    def test_glass_loses_both_overrides_of_custom_health(self):
        q, p = self.q, self.p
        actor = q.by_name[PL + GLASS]
        self.assertTrue(p.effective(actor, 'bAlwaysFracture'))
        self.assertTrue(p.effective(p.effective(actor, 'Toughness'), 'bFragile'))
        self.assertIs(q.own(actor, 'bAlwaysFracture'), False)
        self.assertEqual(q.own(q.own(actor, 'Toughness'), 'Health'), 43)
        self.assertFalse(q.effective(q.own(actor, 'Toughness'), 'bFragile', False))

    def test_held_pieces_have_no_columns_and_no_other_piece_lists_them(self):
        q = self.q
        wall = q.by_name[PL + WALL]
        self.assertIn(wall, neighbours(self.p, self.p.by_name[PL + OTHER]))
        held = {wall, self.ids['Copy'], self.ids['Held wall'], self.ids['Held slab'], self.ids['Held copy']}
        for actor in held:
            self.assertEqual(columns(q, actor), [])
        for actor in native_copy.level_actors(q):
            if actor > 0 and q.cls(actor) in native_copy.FRACTURING:
                self.assertFalse(held & neighbours(q, actor), q.name(actor))
        self.assertTrue(columns(q, q.by_name[PL + OTHER]))
        self.assertTrue(columns(q, self.ids['Alongside']))

    def test_prebroken_roof_and_slab_release_fragments_for_custom_health(self):
        q = self.q
        for actor, hp in ((q.by_name[PL + ROOF], 97), (self.ids['Slab'], 72), (self.ids['Wall'], 71)):
            comp = q.own(actor, 'FracturedStaticMeshComponent')
            self.assertTrue(columns(q, actor))
            self.assertEqual(q.own(q.own(actor, 'Toughness'), 'Health'), hp)
            self.assertFalse(q.effective(comp, 'bPreventChunkRemoval', False))
            self.assertGreater(struct.unpack_from('<i', q.own(comp, 'DestroyedChunks'))[0], 0)
        self.assertTrue(self.m['pieceBlasts']['inPlace'][0]['chunksLet'])
        self.assertTrue(self.m['pieceBlasts']['onCopies'][0]['keptWhole'])
        self.assertTrue(self.made['Held slab']['keptWhole'])
        self.assertGreater(self.made['Held wall']['broken'], 0)
        self.assertGreater(self.made['Wall']['posts'], 0)
        self.assertEqual(self.made['Wall']['mesh'], self.made['Held wall']['mesh'])
        self.assertNotEqual(self.made['Slab']['mesh'], self.made['Held slab']['mesh'])

    def test_custom_health_does_not_make_a_post_breakable(self):
        q = self.q
        self.assertEqual(columns(q, self.ids['Post']), [])
        self.assertEqual(self.made['Post']['posts'], self.made['Post']['fragments'])
        self.assertEqual(q.own(q.own(self.ids['Post'], 'Toughness'), 'Health'), 71)


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
@unittest.skipUnless(POLICE and POLICE.exists(), NO_POLICE)
class StagedDurability(unittest.TestCase):
    def test_cross_map_walls_and_prop(self):
        from test_frac_walls import stage, StagedDonor
        copies = [dict(c, durability=hp) for c, hp in zip(StagedDonor.copies(), [108, HOLD])]
        copies.append(dict(actor=PROP, label='Window', location=[0, 0, 0], durability=30, donor=dict(copies[0]['donor'])))
        with tempfile.TemporaryDirectory() as folder:
            source, staged, _ = stage(POLICE, Path(folder), dict(copies=copies))
            st = native_copy.edit_state(source, Path(folder) / 'build', 'Staged', staged, tiles=False)
            a, b, prop = native_copy.build(st)['nativeCopies']['copies']
            self.assertTrue(a['staged'] and b['staged'] and prop['staged'])
            q = lighting.Package(st.dst)
            self.assertEqual(q.own(q.own(a['export'], 'Toughness'), 'Health'), 108)
            self.assertTrue(columns(q, a['export']))
            self.assertEqual(columns(q, b['export']), [])
            self.assertNotIn('columns', b)
            ref = q.own(prop['export'], 'Toughness')
            self.assertEqual(q.own(ref, 'Health'), 30)
            self.assertTrue(q.own(ref, 'bFragile'))
