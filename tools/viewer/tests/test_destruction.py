"""What the game's damage does to a piece (export 17, scene_metadata.destruction): its toughness and health; and a
prop's looks in its damaged and destroyed states (export 52, prop_looks.py)."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scene_metadata import DEFAULT_TOUGHNESS_HEALTH, destruction
import prop_looks
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lab'))
import labpaths

# URB_Bar of the configured install, or of the folder XCOM_COOKED names; without it the package test skips
BAR, NO_BAR = labpaths.install_map('URB_Bar')
PORTENT, NO_PORTENT = labpaths.install_map('DLC2_1_Portent')
FARM_PATCH, NO_FARM_PATCH = labpaths.install_map('patch_farm')


class ToughnessPackage:
    """Exports by index: (path, class, own properties, archetype index). Negative indices are imports, by name."""
    def __init__(self, exports, imports=()):
        self.exports, self.imports = exports, list(imports)
    def cls(self, index): return self.exports[index - 1][1]
    def name(self, index): return self.exports[index - 1][0] if index > 0 else self.imports[-index - 1]
    def effective(self, index, key, default=None):
        while index > 0:
            path, cls, props, arch = self.exports[index - 1]
            if key in props: return props[key]
            index = arch
        return default


PL = 'TheWorld.PersistentLevel.'
PACKAGE = ToughnessPackage([
    ('GameData_Toughness.Toughness_METAL', 'XComDestructibleActor_Toughness', {'Health': 90}, -1),
    ('GameData_Toughness.Toughness_GLASS', 'XComDestructibleActor_Toughness', {'Health': 10, 'bFragile': True}, -1),
    ('GameData_Toughness.Toughness_INVINCIBLE', 'XComDestructibleActor_Toughness', {'Health': 90, 'bInvincible': True}, -1),
    ('Kit.Archetypes.ARC_Dumpster', 'XComDestructibleActor', {'Toughness': 1}, 0),
    (PL + 'XComDestructibleActor_1', 'XComDestructibleActor', {}, 4),                 # 5: through its archetype
    (PL + 'XComDestructibleActor_2', 'XComDestructibleActor', {}, 0),                 # 6: names none
    (PL + 'XComFracLevelActor_1', 'XComFracLevelActor', {'Toughness': 2}, 0),         # 7: glass
    (PL + 'XComFracLevelActor_2', 'XComFracLevelActor', {}, 0),                       # 8: names none
    (PL + 'XComLevelActor_1', 'XComLevelActor', {}, 0),                               # 9: scenery
    (PL + 'XComInteractiveLevelActor_1', 'XComInteractiveLevelActor', {'Toughness': 3}, 0),  # 10: an invincible door
    (PL + 'XComDestructibleActor_3', 'XComDestructibleActor', {'Toughness': -2}, 0),  # 11: an imported toughness
    ('GameData_Toughness.Toughness_HALF', 'XComDestructibleActor_Toughness', {}, 1),  # 12: Health from its archetype
    (PL + 'XComCollectible_1', 'XComCollectible', {'Toughness': 12}, 0),              # 13
], imports=['XComGame.Default__XComDestructibleActor_Toughness', 'Other.Toughness_RUBBER'])


class DestructionTests(unittest.TestCase):
    def test_a_prop_takes_its_toughness_through_its_archetype(self):
        self.assertEqual(destruction(PACKAGE, 5), dict(kind='prop', toughness='Toughness_METAL', health=90,
                                                       defaulted=False, flags=[]))

    def test_a_prop_naming_no_toughness_has_the_class_default(self):
        self.assertEqual(destruction(PACKAGE, 6), dict(kind='prop', toughness=None, health=DEFAULT_TOUGHNESS_HEALTH,
                                                       defaulted=True, flags=[]))
        self.assertEqual(DEFAULT_TOUGHNESS_HEALTH, 3)

    def test_fracturing_pieces(self):
        self.assertEqual(destruction(PACKAGE, 7), dict(kind='fracture', toughness='Toughness_GLASS', health=10,
                                                       defaulted=False, flags=['bFragile']))
        # with no toughness its health is unknown: the game's native code decides
        self.assertEqual(destruction(PACKAGE, 8), dict(kind='fracture', toughness=None, health=None, defaulted=False,
                                                       flags=[]))

    def test_scenery_has_no_health(self):
        self.assertIsNone(destruction(PACKAGE, 9))

    def test_flags_imports_and_toughness_archetypes(self):
        self.assertEqual(destruction(PACKAGE, 10)['flags'], ['bInvincible'])
        self.assertEqual(destruction(PACKAGE, 10)['kind'], 'prop')
        self.assertEqual(destruction(PACKAGE, 11), dict(kind='prop', toughness='Toughness_RUBBER', health=None,
                                                        defaulted=False, flags=[]))
        # a toughness whose own Health is unset takes its archetype's (Toughness_METAL's)
        self.assertEqual(destruction(PACKAGE, 13)['health'], 90)

    @unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
    def test_the_bars_pieces(self):
        from package import Package
        p = Package(BAR)
        of = lambda name: destruction(p, p.by_name[PL + name])  # noqa: E731
        car = of('XComDestructibleActor_20')
        self.assertEqual((car['kind'], car['toughness'], car['health'], car['flags']), ('prop', 'Toughness_SMALLCAR', 500, []))
        self.assertIsNone(of('XComLevelActor_242'))
        deco = of('XComDecoFracLevelActor_9')
        self.assertEqual((deco['kind'], deco['toughness'], deco['health']), ('fracture', 'Toughness_MASONRY', 80))
        glass = of(p.name(p.own(p.by_name[PL + 'XComDestructibleActor_20'], 'HidingPartner')).rsplit('.', 1)[-1])
        self.assertEqual((glass['kind'], glass['toughness'], glass['health'], glass['flags']),
                         ('fracture', 'Toughness_GLASS', 10, ['bFragile']))


class Rows(bytes):
    """An array property as the stand-in package saves it: its rows, read back by structs."""
    def __new__(cls, rows):
        made = super().__new__(cls, b'rows')
        made.rows = rows
        return made


def row(**values):
    return {(k, 0): dict(value=v) for k, v in values.items()}


class EventsPackage:
    """Exports by index: (path, class, own properties, archetype index), all in one outer (no component of its own)."""
    def __init__(self, exports):
        self.exports = [dict(arch=arch, outer=0, props=props, path=path, cls=cls) for path, cls, props, arch in exports]
    def cls(self, index): return self.exports[index - 1]['cls']
    def name(self, index): return self.exports[index - 1]['path']
    def own(self, index, key, default=None): return self.exports[index - 1]['props'].get(key, default)
    def structs(self, raw): return raw.rows
    def effective(self, index, key, default=None):
        while index > 0:
            e = self.exports[index - 1]
            if key in e['props']: return e['props'][key]
            index = e['arch']
        return default


A = 'XComDestructibleActor_Action_'
LOOKS = EventsPackage([
    ('Kit.Wreck', 'StaticMesh', {}, 0),                                                         # 1
    ('Kit.Cue', 'StaticMeshCue', {'StaticMeshes': Rows([row(StaticMesh=1)])}, 0),               # 2
    ('Kit.Swap', A + 'SwapStaticMesh', {'MeshCue': 2, 'bDisableCollision': True}, 0),           # 3
    ('Kit.Hide', A + 'Hide', {}, 0),                                                            # 4
    ('Kit.Blast', A + 'RadialDamage', {}, 0),                                                   # 5
    ('Kit.Off', A + 'SwapStaticMesh', {'MeshCue': 2, 'bEnabled': False}, 0),                    # 6
    ('Kit.Burn', A + 'DamageOverTime', {}, 0),                                                  # 7
    ('Kit.Tell', A + 'RemoteEvent', {'RemoteEvent': 'CarGone'}, 0),                             # 8
    ('Kit.Paint', A + 'SwapMaterial', {'MaterialsToSwap': Rows([row(SwapMaterial=30, MaterialIndex=1)])}, 0),  # 9
    ('Kit.EmptyCue', 'StaticMeshCue', {'StaticMeshes': Rows([row(StaticMesh=0)])}, 0),          # 10
    ('Kit.Nothing', A + 'SwapStaticMesh', {'MeshCue': 10, 'MaterialOverrideMode': 'OVERRIDE_Keep'}, 0),  # 11
    ('Kit.ARC_Car', 'XComDestructibleActor', {
        'DamagedEvents': Rows([row(Action=7)]),
        'DestroyedEvents': Rows([row(Action=3), row(Action=5), row(Action=8)])}, 0),             # 12: an archetype
    (PL + 'XComDestructibleActor_1', 'XComDestructibleActor', {}, 12),                          # 13: its lists
    (PL + 'XComDestructibleActor_2', 'XComDestructibleActor', {
        'DamagedEvents': Rows([row(Action=9)]),
        'DestroyedEvents': Rows([row(Action=3), row(Action=4)])}, 12),                          # 14: its own; Hide wins
    (PL + 'XComDestructibleActor_3', 'XComDestructibleActor', {
        'DamagedEvents': Rows([row(Action=6)]), 'DestroyedEvents': Rows([row(Action=11)])}, 0), # 15
    (PL + 'XComInteractiveLevelActor_1', 'XComInteractiveLevelActor', {
        'DestroyedEvents': Rows([row(Action=4)])}, 0),                                          # 16: a door
])


class PropLooksTests(unittest.TestCase):
    def test_only_the_destroyed_look_says_whether_a_prop_leaves_wreckage(self):
        for actor, expected in ((13, 'mesh'), (14, 'gone'), (15, 'gone')):
            self.assertEqual(prop_looks.destroyed_look(prop_looks.states(LOOKS, actor)), expected)
        cases = Path(__file__).with_name('destroyed_look_cases.json')
        for states, expected in json.loads(cases.read_bytes()):
            self.assertEqual(prop_looks.destroyed_look(states), expected, states)

    def test_a_swap_with_its_blast_burn_and_remote_event_read_from_the_archetype(self):
        states = prop_looks.states(LOOKS, 13)
        self.assertEqual(set(states), {'damaged', 'destroyed'})
        damaged, destroyed = states['damaged'], states['destroyed']
        self.assertEqual((damaged['look'], damaged['burns'], damaged['blast'], damaged['source']),
                         (None, True, False, 'archetype'))
        self.assertEqual((destroyed['look'], destroyed['mesh'], destroyed['slot'], destroyed['collisionOff'],
                          destroyed['blast'], destroyed['remoteEvents'], destroyed['keepMaterials']),
                         ('mesh', 1, 1, True, True, ['CarGone'], False))
        # no component of its own, so no swap record: the cue's mesh, lit by no record of its own
        self.assertFalse(destroyed['swapLight'])

    def test_its_own_lists_a_hide_wins_and_a_material_swap(self):
        states = prop_looks.states(LOOKS, 14)
        self.assertEqual((states['destroyed']['look'], states['destroyed']['source']), ('gone', 'own'))
        self.assertEqual((states['damaged']['look'], states['damaged']['materialSwaps']),
                         ('material', [dict(material=30, index=1)]))

    def test_a_disabled_swap_does_nothing_and_a_cue_with_no_mesh_is_gone(self):
        states = prop_looks.states(LOOKS, 15)
        self.assertIsNone(states['damaged']['look'])
        self.assertEqual(states['destroyed']['look'], 'gone')

    def test_doors_and_scenery_have_no_states_built(self):
        self.assertEqual(prop_looks.states(LOOKS, 16), {})
        self.assertEqual(prop_looks.states(LOOKS, 1), {})

    def test_material_swaps(self):
        self.assertEqual(prop_looks.swapped_materials([10, 11], [dict(material=30, index=1)]), [10, 30])
        self.assertEqual(prop_looks.swapped_materials([10], [dict(material=30, index=2)]), [10, 0, 30])
        self.assertEqual(prop_looks.swapped_materials([10, 11], [dict(material=30, index=None)]), [30, 30])
        self.assertEqual(prop_looks.swapped_materials([], [dict(material=30, index=None)]), [30])


class PropLooksOnMaps(unittest.TestCase):
    @unittest.skipUnless(PORTENT and PORTENT.exists(), NO_PORTENT)
    def test_portent_roofs_keep_their_triangles_and_the_shop_wall_keeps_its_hole(self):
        from export import Exporter
        from mesh import glb_bytes, read_mesh
        from package import Package
        p = Package(PORTENT)
        with tempfile.TemporaryDirectory() as folder:
            ex = Exporter(p, Path(folder))
            for n in (3, 8, 10):
                actor = p.by_name[PL + f'XComFracLevelActor_{n}']
                comp = p.own(actor, 'FracturedStaticMeshComponent')
                original = read_mesh(p, p.effective(comp, 'StaticMesh'))
                record = ex.component(actor, comp)
                mesh = ex.meshes[record['mesh']]
                self.assertTrue(record['keepsPieces'])
                self.assertIsNone(mesh['fragmentMask'])
                self.assertEqual((Path(folder) / mesh['url']).read_bytes(), glb_bytes(original))
            wall = p.by_name[PL + 'XComDecoFracLevelActor_40']
            record = ex.component(wall, p.own(wall, 'FracturedStaticMeshComponent'))
            self.assertNotIn('keepsPieces', record)
            mesh = ex.meshes[record['mesh']]
            self.assertEqual(mesh['fragmentMask'].count(False), 12)
            self.assertEqual(mesh['triangles'], 1424)

    @unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
    def test_the_bars_window_van_car_and_trash_can(self):
        from package import Package
        p = Package(BAR)

        def looks(name):
            return {k: (v['look'], p.name(v['mesh']).rsplit('.', 1)[-1] if v['mesh'] else None)
                    for k, v in prop_looks.states(p, p.by_name[PL + name]).items()}
        # a window: broken glass when damaged, gone when destroyed; the swap keeps its materials and its own light
        window = prop_looks.states(p, p.by_name[PL + 'XComDestructibleActor_103'])
        self.assertEqual(looks('XComDestructibleActor_103'), dict(
            damaged=('mesh', 'ComKitWindow_StandardDouble_DAMAGE'), destroyed=('gone', None)))
        self.assertEqual((window['damaged']['keepMaterials'], window['damaged']['swapLight'], window['damaged']['slot'],
                          window['damaged']['collisionOff']), (True, True, 0, False))
        # a sedan: a damaged car burns (no look), destroyed a wreck that blasts
        car = prop_looks.states(p, p.by_name[PL + 'XComDestructibleActor_136'])
        self.assertEqual(looks('XComDestructibleActor_136'), dict(damaged=(None, None), destroyed=('mesh', 'VEH_DestCarA')))
        self.assertEqual((car['damaged']['burns'], car['destroyed']['blast'], car['destroyed']['swapLight']), (True, True, True))
        # a moving van's cab, and a delivery van's back wall: their wreck meshes, the wall's collision off
        self.assertEqual(looks('XComDestructibleActor_101')['destroyed'], ('mesh', 'MovingVanCabDestro'))
        self.assertEqual(looks('XComDestructibleActor_104')['destroyed'], ('mesh', 'DeliveryVanBackLeftDestro'))
        trash = prop_looks.states(p, p.by_name[PL + 'XComDestructibleActor_0'])['destroyed']
        self.assertEqual((trash['look'], trash['collisionOff'], trash['keepMaterials']), ('mesh', True, False))
        # the component's two swap records name the window's damaged mesh in slot 0
        records = prop_looks.swap_records(p, prop_looks.component(p, p.by_name[PL + 'XComDestructibleActor_103']))
        self.assertEqual(records['swapMeshes'][0]['ref'], window['damaged']['mesh'])
        self.assertEqual(records['swapMeshes'][1]['ref'], 0)
        self.assertEqual(records['swaps'][0]['lightmap']['type'], 2)

    @unittest.skipUnless(PORTENT and PORTENT.exists(), NO_PORTENT)
    def test_the_portent_skylight_corner_placed_broken(self):
        from package import Package
        p = Package(PORTENT)
        corner = p.by_name[PL + 'XComDestructibleActor_120']
        self.assertEqual(p.exports[corner - 1]['arch'], 0)
        self.assertEqual(prop_looks.states(p, corner)['destroyed']['look'], 'gone')
        self.assertNotIn('damaged', prop_looks.states(p, corner))

    @unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
    def test_the_export_carries_a_windows_states_and_writes_its_broken_mesh(self):
        from export import Exporter
        from package import Package
        p = Package(BAR)
        with tempfile.TemporaryDirectory(prefix='prop-states-') as folder:
            ex = Exporter(p, Path(folder))
            actor = p.by_name[PL + 'XComDestructibleActor_103']
            rec = ex.component(actor, prop_looks.component(p, actor))
            states = rec['destruction']['states']
            damaged = states['damaged']
            self.assertEqual((damaged['look'], damaged['meshName'], damaged['collisionOff'], damaged['blast']),
                             ('mesh', 'ComKitWindows.Meshes.ComKitWindow_StandardDouble_DAMAGE', False, False))
            self.assertTrue((Path(folder) / ex.meshes[damaged['mesh']]['url']).is_file())
            # OVERRIDE_Keep: the window's own materials on the broken glass
            self.assertEqual(damaged['materials'], rec['materials'])
            self.assertEqual(states['destroyed'], dict(look='gone', blast=False, burns=False, remoteEvents=[]))
            # a scenery piece and a car's glass carry none
            lamp = p.by_name[PL + 'XComLevelActor_242']
            comp = next(c for c in p.children[lamp] if 'MeshComponent' in p.cls(c))
            self.assertIsNone(ex.component(lamp, comp)['destruction'])
            self.assertFalse([d for d in ex.diagnostics if 'broken looks' in d['message'] or 'Swap mesh' in d['message']])

    @unittest.skipUnless(FARM_PATCH and FARM_PATCH.exists(), NO_FARM_PATCH)
    def test_a_long_war_patch_that_adds_destruction_names_its_archetypes(self):
        from package import Package
        self.assertIn('PRE_PickupTruckFull_Arc1', prop_looks.patch_archetypes(Package(FARM_PATCH)))


if __name__ == '__main__': unittest.main()
