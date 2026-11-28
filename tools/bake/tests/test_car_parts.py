"""A car's parts apart in the Build (the broken props and car parts plan, S22, stage P2; findings register F-256 and
F-257): a van's building follows its cab (native_copy.van_buildings), a van whose cab stands keeps its building, which
lets go of the parts taken out (tidy_van_buildings, read back by verify_van_lists), and a copy of a car or van made
without a part names only the parts it has (its glass's columns, its body's links, its building's lists). On URB_Bar,
URB_PoliceStation and CSmallScout_Roadhouse as the install has them; each test skips without its map."""
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import frac_columns  # noqa: E402
import lighting_records as lighting  # noqa: E402
import native_copy  # noqa: E402
import piece_flags  # noqa: E402   (on the path native_copy gives)

sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402
import fixtures  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
POLICE, NO_POLICE = labpaths.test_file('XCOM_POLICE_UPK', labpaths.lwr_cooked('URB_PoliceStation.upk'),
                                       'URB_PoliceStation.upk')
ROADHOUSE, NO_ROADHOUSE = labpaths.install_map('CSmallScout_Roadhouse')
PL = native_copy.PL


def short(p, i):
    return p.name(i).split('.')[-1]


def props_start(p, i):
    e = p.exports[i - 1]
    return native_copy.legacy_props.props_start(p.data, e, p.names) - e['off']


def own_bytes(p, i):
    e = p.exports[i - 1]
    return p.data[e['off']:e['off'] + e['size']]


def children(p, i):
    """The actor `i`'s AffectedChildren (export indices)."""
    return native_copy.object_array(native_copy.Walker(p), own_bytes(p, i), props_start(p, i), 'AffectedChildren')


def column_actors(p, i):
    """What the fracturing piece `i`'s fragment columns name (export indices), or None when it saves none."""
    found = frac_columns.fragment_columns(native_copy.Walker(p), own_bytes(p, i), props_start(p, i))
    return None if found is None else {x['actor'] for c in found[1] for x in c['entries']}


def level_buildings(p):
    level = p.by_name['TheWorld.PersistentLevel']
    return [i for i in range(1, len(p.exports) + 1) if p.cls(i) == 'XComBuildingVolume' and p.exports[i - 1]['outer'] == level]


class WholeVans(unittest.TestCase):
    """The van rule changes for every van (plan 3.5): on three maps each whole car and van gets the building it got
    before, taken out with it or copied with it (the half rule over all its parts), and so does its cab alone; its
    other parts without the cab take none; a car parked in a building takes none."""
    VANS = {
        'URB_Bar': {'XComDestructibleActor_101': 'XComBuildingVolume_1', 'XComDestructibleActor_456': 'XComBuildingVolume_8',
                    'XComDestructibleActor_527': 'XComBuildingVolume_3', 'XComDestructibleActor_76': 'XComBuildingVolume_4'},
        'URB_PoliceStation': {'XComDestructibleActor_1084': 'XComBuildingVolume_27', 'XComDestructibleActor_1088': 'XComBuildingVolume_28',
                              'XComDestructibleActor_295': 'XComBuildingVolume_1', 'XComDestructibleActor_342': 'XComBuildingVolume_5'},
        'CSmallScout_Roadhouse': {'XComDestructibleActor_525': 'XComBuildingVolume_5', 'XComDestructibleActor_538': 'XComBuildingVolume_6'},
    }

    def check(self, path):
        p = lighting.Package(path)
        buildings = level_buildings(p)
        lists = {i: native_copy.building_lists(p, i)[0] for i in buildings}
        got = {}
        for cab, (glass, parts) in sorted(native_copy.level_cars(p).items()):
            with self.subTest(map=path.stem, cab=short(p, cab)):
                before = [i for i in buildings if piece_flags.van_building(lists[i], parts)]
                self.assertLessEqual(len(before), 1)
                for pieces, copied in ((parts, False), (parts, True), ({cab}, False), ({cab, glass}, True)):
                    self.assertEqual([v['building'] for v in native_copy.van_buildings(p, pieces, copied)], before)
                self.assertEqual(native_copy.van_buildings(p, parts - {cab}), [])
                self.assertEqual(native_copy.van_buildings(p, parts - {glass}, copied=True), [])
                if before:
                    got[short(p, cab)] = short(p, before[0])
        self.assertEqual(got, self.VANS[path.stem])
        self.assertEqual({short(p, b) for b in native_copy.own_vans(p)}, set(self.VANS[path.stem].values()))
        return p

    @unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
    def test_the_bars_vans(self):
        # a moving van's building lists neither its cab nor its glass: its parts tell whose it is
        p = self.check(BAR)
        b1 = native_copy.building_lists(p, p.by_name[PL + 'XComBuildingVolume_1'])[0]
        self.assertFalse({p.by_name[PL + 'XComDestructibleActor_101'], p.by_name[PL + 'XComFracLevelActor_15']} & b1)

    @unittest.skipUnless(POLICE and POLICE.exists(), NO_POLICE)
    def test_the_police_stations_vans(self):
        self.check(POLICE)

    @unittest.skipUnless(ROADHOUSE and ROADHOUSE.exists(), NO_ROADHOUSE)
    def test_the_roadhouses_vans_and_its_cars_inside_it(self):
        # its two cars parked inside the roadhouse are listed by its building, which goes with neither
        p = self.check(ROADHOUSE)
        house = native_copy.building_lists(p, p.by_name[PL + 'XComBuildingVolume_0'])[0]
        for name in ('XComDestructibleActor_157', 'XComDestructibleActor_277'):
            cab = p.by_name[PL + name]
            self.assertIn(cab, house)
            self.assertEqual(native_copy.van_buildings(p, native_copy.level_cars(p)[cab][1]), [])


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class CarParts(unittest.TestCase):
    """Cars and vans built without some parts, in one build of the bar its tests share (fixtures.SharedBuild): the
    moving van without the eight pieces its building lists, the sedan moved without its deleted driver's door, the
    delivery van copied without its roof."""
    # the moving van's pieces its building lists: its walls, rear door, base and roof (its cab, glass and doors stay)
    WALLS = ['XComDestructibleActor_165', 'XComDestructibleActor_180', 'XComDestructibleActor_188', 'XComDestructibleActor_190',
             'XComDestructibleActor_194', 'XComDestructibleActor_195', 'XComLevelActor_1', 'XComLevelActor_7']
    VAN_WALLS = 'the moving van (cab 101) without the eight pieces its building lists'
    SEDAN = 'the sedan (body 55) moved two tiles with its passenger door, its driver\'s door (71) deleted'
    DELIVERY = 'the delivery van (cab 527) copied three tiles west without its roof (226)'
    SEDAN_PARTS = ['XComDestructibleActor_55', 'XComFracLevelActor_42', 'XComDestructibleActor_56']
    DELIVERY_PARTS = ['XComDestructibleActor_527', 'XComFracLevelActor_16', 'XComDestructibleActor_524',
                      'XComDestructibleActor_104', 'XComDestructibleActor_525', 'XComLevelActor_217']

    @classmethod
    def setUpClass(cls):
        cls.p = p = lighting.Package(BAR)
        folder = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))

        def moved(names, by, assembly, family, label):
            return [dict(actor=n, location=[v + d for v, d in zip(p.own(p.by_name[PL + n], 'Location'), by)],
                         rotation=[int(v) for v in p.own(p.by_name[PL + n], 'Rotation', [0, 0, 0])],
                         assembly=assembly, family=family, label=label(n)) for n in names]
        cls.build = fixtures.SharedBuild(folder / 'build', {
            cls.VAN_WALLS: dict(hides=[dict(name=n) for n in cls.WALLS]),
            cls.SEDAN: dict(copies=moved(cls.SEDAN_PARTS, (0.0, -192.0, 0.0), 'move:XComDestructibleActor_55', 'car',
                                         lambda n: 'move:' + n),
                            hides=[dict(name=n) for n in cls.SEDAN_PARTS + ['XComDestructibleActor_71']]),
            cls.DELIVERY: dict(copies=moved(cls.DELIVERY_PARTS, (-288.0, 0.0, 0.0), 'add:XComDestructibleActor_527_copy9',
                                            'van', lambda n: n + '_copy9'))},
            fixtures.native_build(BAR, 'URB_BarParts'), fixtures.NativePart)
        cls.addClassCleanup(delattr, cls, 'build')

    def part(self, name):
        return self.build.part(self, name)

    def test_a_moving_van_without_the_pieces_its_building_lists_keeps_it(self):
        p = self.p
        b1 = p.by_name[PL + 'XComBuildingVolume_1']
        self.assertEqual(native_copy.building_lists(p, b1)[0], {p.by_name[PL + n] for n in self.WALLS})
        with self.part(self.VAN_WALLS) as part:
            nc, q = part.manifest['nativeCopies'], part.q
            # its cab stands, so its building and floor volumes stay in the level (before, more than half of what the
            # building lists hidden took it out)
            self.assertEqual(nc['hiddenBuildings'], [])
            listed = set(native_copy.level_actors(q))
            for name in ('XComBuildingVolume_1', 'XComFloorVolume_0', 'XComFloorVolume_1'):
                self.assertIn(q.by_name[PL + name], listed, name)
            # and lets go of them: its floors and its roof's mesh group name none (write_and_verify read it back too)
            (tidied,) = nc['vanBuildingsTidied']
            self.assertEqual((tidied['building'], set(tidied['dropped'])), ('XComBuildingVolume_1', set(self.WALLS)))
            gone = {q.by_name[PL + n] for n in self.WALLS}
            walker = native_copy.Walker(q)
            building = q.by_name[PL + 'XComBuildingVolume_1']
            for i in [building] + native_copy.building_lists(q, building)[1]:
                for name, actors in native_copy.van_lists(walker, q, own_bytes(q, i), i):
                    self.assertFalse(set(actors) & gone, '%s %s' % (short(q, i), name))
            # its glass's columns no longer name its walls
            before = column_actors(p, p.by_name[PL + 'XComFracLevelActor_15'])
            self.assertTrue(before & {p.by_name[PL + n] for n in self.WALLS})
            self.assertFalse(column_actors(q, q.by_name[PL + 'XComFracLevelActor_15']) & gone)

    def test_a_sedan_moved_without_its_deleted_door_names_only_the_parts_it_has(self):
        p = self.p
        door = p.by_name[PL + 'XComDestructibleActor_71']
        self.assertIn(door, children(p, p.by_name[PL + 'XComDestructibleActor_55']))
        self.assertIn(door, column_actors(p, p.by_name[PL + 'XComFracLevelActor_42']))
        with self.part(self.SEDAN) as part:
            q = part.q
            sec = {c['actor']: c['export'] for c in part.nc['copies']}
            body, glass, other = (sec[n] for n in self.SEDAN_PARTS)
            # one copy of the car: its body names its glass's copy, its links name the door copied with it
            self.assertEqual(q.own(body, 'HidingPartner'), glass)
            self.assertEqual(children(q, body), [other])
            named = column_actors(q, glass)
            self.assertIn(body, named)
            self.assertLessEqual(named, {body, other})
            # the deleted door: in no piece's links and no column of the level
            level = q.by_name['TheWorld.PersistentLevel']
            for i in native_copy.level_actors(q):
                if i > 0 and q.exports[i - 1]['outer'] == level and q.cls(i) in native_copy.BREAKABLE:
                    self.assertNotIn(door, children(q, i), short(q, i))
                if i > 0 and q.cls(i) in native_copy.FRACTURING:
                    self.assertNotIn(door, column_actors(q, i) or set(), short(q, i))

    def test_a_delivery_van_copied_without_its_roof_takes_its_building_without_it(self):
        with self.part(self.DELIVERY) as part:
            q = part.q
            (van,) = part.nc['vans']
            self.assertEqual(van['building']['original'], 'XComBuildingVolume_3')
            # the litter under the original stays, and so does the roof it was copied without: its floor and its mesh
            # group are empty
            self.assertEqual(sorted(van['dropped']), ['XComLevelActor_151', 'XComLevelActor_205', 'XComLevelActor_226',
                                                      'XComLevelActor_274'])
            self.assertEqual(van['outside'], ['XComLevelActor_226'])
            sec = {c['actor']: c['export'] for c in part.nc['copies']}
            building = van['building']['export']
            lists = dict(native_copy.van_lists(native_copy.Walker(q), q, own_bytes(q, building), building))
            self.assertEqual(sorted(lists['Floors[0].m_aCachedActors']),
                             sorted(sec[n] for n in self.DELIVERY_PARTS if n != 'XComFracLevelActor_16'))
            self.assertEqual((lists['Floors[1].m_aCachedActors'], lists['ExternalMeshGroups[0].m_aActors']), ([], []))


if __name__ == '__main__':
    unittest.main()
