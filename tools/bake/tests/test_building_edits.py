"""The map's own buildings edited in place (buildings.edit, buildings.carried; private/plans/todo/
map-buildings-editable-plan.md, sections 3 and 4).

The readbacks build URB_Bar of the configured install (tools/viewer/settings.py, or the folder XCOM_COOKED names) with
native_copy.build, unbaked and without tiles, and skip without it. URB_Bar's buildings: XComBuildingVolume_0 the bar
(three floors, eight floor volumes, five of them notched), XComBuildingVolume_2 a small building of two floors (one
plain volume each: XComFloorVolume_8 and _6, listing XComLevelActor_20, _23 and _25), the others vans'."""
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(TOOLS / 'upk'))
sys.path.insert(0, str(TOOLS / 'viewer'))
sys.path.insert(0, str(TOOLS / 'lab'))
import labpaths  # noqa: E402
import buildings  # noqa: E402
import native_copy  # noqa: E402
import package_grow  # noqa: E402
import lighting_records as lighting  # noqa: E402

BAR, NO_BAR = labpaths.install_map('URB_Bar')
OUTPOST, NO_OUTPOST = labpaths.install_map('URB_ResearchOutpost')
PL = 'TheWorld.PersistentLevel.'


class Carried(unittest.TestCase):
    def test_the_shared_cases(self):
        # web/floors.js carriedListing passes the same file (tools/viewer/tests/map_buildings_test.mjs)
        for c in json.loads((HERE / 'carried_listing_cases.json').read_text(encoding='utf-8')):
            fmap = {int(k): v for k, v in c['floorMap'].items()}
            entries, kept = buildings.carried([tuple(x) for x in c['saved']], [tuple(x) for x in c['oldRule']],
                                              [tuple(x) for x in c['newRule']], fmap)
            self.assertEqual(([list(x) for x in entries], kept), (c['entries'], c['kept']), c['name'])

    def test_floor_map_by_volumes(self):
        self.assertEqual(buildings.floor_map([['a'], ['b']], [[None], ['a'], ['b']]), {0: 1, 1: 2})
        self.assertEqual(buildings.floor_map([['a', 'c'], ['b']], [['a'], [None]]), {0: 0, 1: None})


def shift(box, dx=0.0, dy=0.0, dz=0.0):
    return [box[0] + dx, box[1] + dy, box[2] + dz, box[3] + dx, box[4] + dy, box[5] + dz]


@unittest.skipUnless(OUTPOST and OUTPOST.exists(), NO_OUTPOST)
class Outpost(unittest.TestCase):
    def test_roof_stretch_keeps_real_volumes_and_floor_lists(self):
        import scene_metadata
        source = lighting.Package(OUTPOST)
        name = 'XComBuildingVolume_4'
        get = lambda p, edit: next(b for b in scene_metadata.building_metadata(p, [], for_edit=edit) if b['actor'] == name)
        self.assertEqual([len(f['boxes']) for f in get(source, False)['floors']], [4, 6, 0])
        before = get(source, True)
        floors = [dict(boxes=[x['min'] + x['max'] for x in f['boxes']], volumes=[v.split('.')[-1] for v in f['volumes']])
                  for f in before['floors']]
        self.assertEqual([len(f['boxes']) for f in floors], [4, 6])
        roof = floors[1]['volumes'].index('XComFloorVolume_32')
        floors[1]['boxes'][roof][5] += 24.5
        edit = dict(id='map:PersistentLevel.' + name, actor=name, name=name, kind='building', floors=floors)
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'Roof'
            result = native_copy.build(native_copy.BuildState(OUTPOST, out, 'Roof', [], tiles=False, building_edits=[edit]))
            self.assertEqual(result['nativeCopies']['buildingEdits'][0]['volumes']['stretched'], ['XComFloorVolume_32'])
            after = get(lighting.Package(out / 'Roof.upk'), False)
        self.assertAlmostEqual(after['floors'][1]['boxes'][roof]['max'][2], floors[1]['boxes'][roof][5], delta=0.01)
        for key in ('volumes', 'members'):
            self.assertEqual([f[key] for f in after['floors']], [f[key] for f in before['floors']], key)


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class Bar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.p = lighting.Package(BAR)
        cls.before = {b['name']: b for b in buildings.survey(cls.p)}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def edit_of(self, name, change=None, **more):
        b = self.before[name]
        floors = [dict(boxes=[list(v['box']) for v in f['volumes']], volumes=[v['name'] for v in f['volumes']])
                  for f in b['floors']]
        if change:
            change(floors)
        return dict(dict(id='map:PersistentLevel.' + name, actor=name, name=name, kind='building', deleted=False,
                         moved=False, floors=floors), **more)

    def built(self, variant, edits, copies=(), hides=()):
        out = Path(self.tmp.name) / variant
        m = native_copy.build(native_copy.BuildState(BAR, out, variant, list(copies), tiles=False, hides=list(hides),
                                                     building_edits=edits))
        q = lighting.Package(out / ('%s.upk' % variant))
        return q, {b['name']: b for b in buildings.survey(q)}, m['nativeCopies']['buildingEdits']

    def same_export(self, q, name):
        a, b = q.by_name[PL + name], self.p.by_name[PL + name]
        ea, eb = q.exports[a - 1], self.p.exports[b - 1]
        return bytes(q.data[ea['off']:ea['off'] + ea['size']]) == bytes(self.p.data[eb['off']:eb['off'] + eb['size']])

    def test_a_box_stretched_a_tile(self):
        def wider(floors):
            floors[0]['boxes'][0][3] += 96
        q, after, report = self.built('Stretched', [self.edit_of('XComBuildingVolume_2', wider)])
        b = after['XComBuildingVolume_2']
        self.assertEqual([v['name'] for f in b['floors'] for v in f['volumes']], ['XComFloorVolume_8', 'XComFloorVolume_6'])
        self.assertEqual(b['floors'][0]['volumes'][0]['box'][3], self.before['XComBuildingVolume_2']['floors'][0]['volumes'][0]['box'][3] + 96)
        self.assertEqual(b['floors'][1]['volumes'][0]['box'], self.before['XComBuildingVolume_2']['floors'][1]['volumes'][0]['box'])
        self.assertEqual(report[0]['volumes']['stretched'], ['XComFloorVolume_8'])
        # the pieces whose answer did not change keep what the map saved; the other buildings are byte for byte
        self.assertEqual([[(m['actor'], m['cutdown']) for m in f['members']] for f in b['floors']][1],
                         [(m['actor'], m['cutdown']) for m in self.before['XComBuildingVolume_2']['floors'][1]['members']])
        for name in ('XComBuildingVolume_0', 'XComBuildingVolume_1', 'XComBuildingVolume_3'):
            self.assertTrue(self.same_export(q, name), name)
        self.assertTrue(self.same_export(q, 'XComFloorVolume_6'))

    def test_a_notched_volume_stretched_gets_a_plain_one_in_its_place(self):
        def longer(floors):
            k = floors[0]['volumes'].index('XComFloorVolume_15')
            floors[0]['boxes'][k][0] -= 96
        q, after, report = self.built('Notched', [self.edit_of('XComBuildingVolume_0', longer)])
        self.assertEqual(report[0]['volumes']['replaced'], ['XComFloorVolume_15'])
        names = [v['name'] for v in after['XComBuildingVolume_0']['floors'][0]['volumes']]
        self.assertNotIn('XComFloorVolume_15', names)
        self.assertEqual(len(names), 4)
        made = after['XComBuildingVolume_0']['floors'][0]['volumes'][names.index(report[0]['volumes']['made'][0])]
        self.assertTrue(made['listed'])
        self.assertEqual((made['number'], made['box'][0]), (1, -1632.0 - 96))
        # the plain one is a box (F-170: the bar's largest floor volume, which it was cloned from before, is notched)
        self.assertTrue(buildings.box_brush(q, q.by_name[PL + made['name']]))
        level = native_copy.level_actors(q)
        self.assertNotIn(q.by_name[PL + 'XComFloorVolume_15'], level)
        # the bar's pieces: nearly all keep what the map saved
        self.assertGreater(report[0]['pieces']['kept'], 380)

    def test_a_floor_added_on_top(self):
        def roof(floors):
            floors.append(dict(boxes=[shift(floors[1]['boxes'][0], dz=496)], volumes=[None]))
        q, after, report = self.built('Storey', [self.edit_of('XComBuildingVolume_2', roof)])
        b = after['XComBuildingVolume_2']
        self.assertEqual(len(b['floors']), 3)
        self.assertEqual((b['floors'][2]['volumes'][0]['number'], b['floors'][2]['volumes'][0]['listed']), (3, True))
        self.assertEqual(report[0]['volumes']['made'], [b['floors'][2]['volumes'][0]['name']])

    def test_moved_whole_with_its_pieces(self):
        pieces = ['XComLevelActor_20', 'XComLevelActor_23', 'XComLevelActor_25']
        p = self.p
        copies = [dict(actor=n, location=shift(list(p.own(p.by_name[PL + n], 'Location')) * 2, 192)[:3],
                       rotation=list(p.own(p.by_name[PL + n], 'Rotation', [0, 0, 0])), label='move:' + n) for n in pieces]

        def moved(floors):
            for f in floors:
                f['boxes'] = [shift(x, 192) for x in f['boxes']]
        q, after, report = self.built('Moved', [self.edit_of('XComBuildingVolume_2', moved, moved=True)], copies,
                                      [dict(name=n, box=None) for n in pieces])
        b = after['XComBuildingVolume_2']
        # its volumes are the map's own, at the new place; its lists name the copies, as the map saved the originals
        self.assertEqual([v['name'] for f in b['floors'] for v in f['volumes']], ['XComFloorVolume_8', 'XComFloorVolume_6'])
        self.assertEqual(b['floors'][0]['volumes'][0]['box'], shift(self.before['XComBuildingVolume_2']['floors'][0]['volumes'][0]['box'], 192))
        listed = {m['actor'] for f in b['floors'] for m in f['members']}
        self.assertFalse(listed & set(pieces))
        self.assertEqual(len({a for a in listed if PL + a not in self.p.by_name}), 3)
        # (at the new place the grounded Skyranger, XComLevelActor_138, stands in its boxes: listed by the rule)
        self.assertEqual((report[0]['pieces']['kept'], report[0]['pieces']['dropped']), (3, 3))
        self.assertEqual(listed - {a for a in listed if PL + a not in self.p.by_name}, {'XComLevelActor_138'})
        self.assertTrue(report[0]['moved'])

    def test_deleted(self):
        q, after, report = self.built('Deleted', [dict(id='x', actor='XComBuildingVolume_2', deleted=True)])
        level = set(native_copy.level_actors(q))
        for name in ('XComBuildingVolume_2', 'XComFloorVolume_8', 'XComFloorVolume_6'):
            self.assertNotIn(q.by_name[PL + name], level, name)
        self.assertEqual(report[0]['volumes'], ['XComFloorVolume_8', 'XComFloorVolume_6'])
        # its pieces stay
        for name in ('XComLevelActor_20', 'XComLevelActor_23', 'XComLevelActor_25'):
            self.assertIn(q.by_name[PL + name], level)

    def test_the_entry_writer_equals_every_saved_entry(self):
        # F-234: an entry written from its fields is the map's own, both shapes (with and without a CutdownFloor)
        g = package_grow.Grower(str(BAR))
        w = native_copy.Walker(self.p)
        shapes = set()
        count = 0
        for i in buildings.level_actors(self.p, 'XComBuildingVolume'):
            e = self.p.exports[i - 1]
            b = bytes(self.p.data[e['off']:e['off'] + e['size']])
            found = native_copy.find_prop(w, b, buildings.start_of(self.p, i), len(b), 'Floors[0]')
            for s, end in native_copy.struct_elements(w, b, found[2], found[3]) if found else []:
                field = native_copy.find_prop(w, b, s, end, 'm_aCachedActors[0]')
                for x in native_copy.struct_entries(w, b, field, 'ResidentActor'):
                    cut = x['raw'][x['cutdownAt']] if x['cutdownAt'] is not None else 0
                    self.assertEqual(native_copy.floor_entry(g, x['actor'], cut), x['raw'])
                    shapes.add(len(x['raw']))
                    count += 1
        self.assertGreater(count, 300)
        self.assertEqual(shapes, {36, 69})
        self.assertEqual(g.new_names, [])

    def test_unchanged_is_byte_for_byte(self):
        g = package_grow.Grower(str(BAR))
        level = self.p.by_name['TheWorld.PersistentLevel']
        pieces = [dict(actor=i, source=i) for i in native_copy.level_actors(self.p)
                  if i > 0 and self.p.exports[i - 1]['outer'] == level and not self.p.effective(i, 'bHidden', False)]
        actors, slots, _ = buildings.edit(g, self.p, [self.edit_of('XComBuildingVolume_0'), self.edit_of('XComBuildingVolume_2')], pieces)
        self.assertEqual((actors, slots), ([], set()))
        changed = [k for k in range(1, len(self.p.exports) + 1)
                   if g.export_data(k) != bytes(self.p.data[self.p.exports[k - 1]['off']:self.p.exports[k - 1]['off'] + self.p.exports[k - 1]['size']])]
        self.assertEqual(changed, [])


INTRO, NO_INTRO = labpaths.install_map('Act1_IntroLevel')


@unittest.skipUnless(INTRO and INTRO.exists(), NO_INTRO)
class NoTemplate(unittest.TestCase):
    """KB-29 (F-234): Act1_IntroLevel has no building to take a floor entry's shape from (XComBuildingVolume_0 saves
    mesh groups, XComBuildingVolume_1, the bus stop, lists nothing): a piece listed by the rule in the bus stop, edited,
    and a wall made from numbers in it, unedited, get entries written from their fields."""
    SMALL = 'XComBuildingVolume_1'

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.p = p = lighting.Package(INTRO)
        cls.before = {b['name']: b for b in buildings.survey(p)}
        small, big = cls.before[cls.SMALL], cls.before['XComBuildingVolume_0']
        cls.box = box = small['floors'][0]['volumes'][0]['box']
        cls.centre = [(box[0] + box[3]) / 2, (box[1] + box[4]) / 2, box[2] + 4]
        # one of the map's own colliding pieces, listed with no CutdownFloor in the large building
        cls.donor = next(m['actor'] for f in big['floors'] for m in f['members']
                         if m['cls'] == 'XComLevelActor' and not m['cutdown']
                         and native_copy.collides(p, p.by_name[PL + m['actor']]))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_map_has_no_template(self):
        self.assertIsNone(buildings.building_template(self.p, native_copy.Walker(self.p)))
        self.assertEqual([f['members'] for f in self.before[self.SMALL]['floors']], [[], []])

    def test_a_copy_in_the_edited_bus_stop_is_listed(self):
        small = self.before[self.SMALL]
        edit = dict(id='map:PersistentLevel.' + self.SMALL, actor=self.SMALL, name=self.SMALL, kind='building',
                    deleted=False, moved=False,
                    floors=[dict(boxes=[list(v['box']) for v in f['volumes']], volumes=[v['name'] for v in f['volumes']])
                            for f in small['floors']])
        out = Path(self.tmp.name) / 'Kb29'
        m = native_copy.build(native_copy.BuildState(INTRO, out, 'Kb29', [dict(actor=self.donor, location=self.centre,
                                                                                rotation=[0, 0, 0], label='added1')],
                                                     tiles=False, building_edits=[edit]))
        q = lighting.Package(out / 'Kb29.upk')
        after = {b['name']: b for b in buildings.survey(q)}
        listed = [[(x['cls'], x['cutdown']) for x in f['members']] for f in after[self.SMALL]['floors']]
        self.assertIn(('XComLevelActor', 0), listed[0])
        self.assertEqual(m['nativeCopies']['buildingEdits'][0]['pieces']['rule'], 1)
        # the large building is as the map saved it
        a, b = q.by_name[PL + 'XComBuildingVolume_0'], self.p.by_name[PL + 'XComBuildingVolume_0']
        ea, eb = q.exports[a - 1], self.p.exports[b - 1]
        self.assertEqual(bytes(q.data[ea['off']:ea['off'] + ea['size']]), bytes(self.p.data[eb['off']:eb['off'] + eb['size']]))

    def test_a_made_wall_in_the_unedited_bus_stop_is_listed(self):
        g = package_grow.Grower(str(INTRO))
        p, donor = self.p, self.p.by_name[PL + self.donor]
        x, y, z = self.centre
        wall = dict(kind='fracWall', original=donor, copy=donor, box=[x - 8, x + 8, y - 48, y + 48, z, z + 90])
        out = native_copy.list_made_walls(g, p, [wall])
        bi = p.by_name[PL + self.SMALL]
        self.assertEqual(out, [dict(wall=donor, building=bi, floors=[[0, 0]])])
        floors = native_copy.building_floors(native_copy.Walker(p, g), g, p)[bi][2]
        self.assertEqual([[x['actor'] for x in f['entries']] for f in floors], [[donor], []])


POLICE, NO_POLICE = labpaths.install_map('URB_PoliceStation')


@unittest.skipUnless(POLICE and POLICE.exists(), NO_POLICE)
class HidesWithFloor(unittest.TestCase):
    """F-148: a piece that collides with nothing is on no floor's list, so it never hides with its floor; the project's
    hidesWithFloor lists it (the spec's floorListings for one of the map's where it stands, a copy's mark). URB_PoliceStation's
    XComLevelActor_170 collides with nothing and stands in XComBuildingVolume_2's floor 0, which does not list it."""
    NAME, BUILDING = 'XComLevelActor_170', 'XComBuildingVolume_2'

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.p = lighting.Package(POLICE)
        cls.before = {b['name']: b for b in buildings.survey(cls.p)}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def built(self, variant, copies=(), listings=()):
        out = Path(self.tmp.name) / variant
        m = native_copy.build(native_copy.BuildState(POLICE, out, variant, list(copies), tiles=False,
                                                     floor_listings=list(listings)))
        q = lighting.Package(out / ('%s.upk' % variant))
        return q, {b['name']: b for b in buildings.survey(q)}, m['nativeCopies']

    def members(self, survey, name):
        return [[x['actor'] for x in f['members']] for f in survey[name]['floors']]

    def test_the_rule_lists_it_only_when_forced(self):
        p, i = self.p, self.p.by_name[PL + self.NAME]
        self.assertFalse(native_copy.collides(p, i))
        box = buildings.piece_box(p, dict(source=i), {})
        floors = [[v['box'] for v in f['volumes']] for f in self.before[self.BUILDING]['floors']]
        self.assertEqual(buildings.rule(p, i, box, floors), [])
        self.assertEqual(buildings.rule(p, i, box, floors, forced=True), [(0, 0)])
        self.assertNotIn(self.NAME, [a for f in self.members(self.before, self.BUILDING) for a in f])

    def test_one_of_the_maps_pieces_where_it_stands_is_listed_in_its_floor(self):
        q, after, record = self.built('Listed', listings=[dict(target=PL + self.NAME, name=self.NAME, box=None)])
        lists = self.members(after, self.BUILDING)
        self.assertEqual(lists[0], self.members(self.before, self.BUILDING)[0] + [self.NAME])
        self.assertEqual(lists[1:], self.members(self.before, self.BUILDING)[1:])
        self.assertEqual(record['forcedListings'], [dict(piece=self.NAME, building=self.BUILDING, floors=[[0, 0]])])
        # only that floor's list grows: the building's volumes and boxes, and the map's other buildings, are as they were
        self.assertEqual([[v['box'] for v in f['volumes']] for f in after[self.BUILDING]['floors']],
                         [[v['box'] for v in f['volumes']] for f in self.before[self.BUILDING]['floors']])
        for name, b in self.before.items():
            if name != self.BUILDING:
                self.assertEqual(self.members(after, name), self.members(self.before, name), name)

    def test_in_an_edited_building_the_rule_lists_it(self):
        b = self.before[self.BUILDING]
        edit = dict(id='map:PersistentLevel.' + self.BUILDING, actor=self.BUILDING, name=self.BUILDING, kind='building',
                    deleted=False, moved=False,
                    floors=[dict(boxes=[list(v['box']) for v in f['volumes']], volumes=[v['name'] for v in f['volumes']])
                            for f in b['floors']])
        out = Path(self.tmp.name) / 'Edited'
        m = native_copy.build(native_copy.BuildState(POLICE, out, 'Edited', [], tiles=False, building_edits=[edit],
                                                     floor_listings=[dict(target=PL + self.NAME, name=self.NAME, box=None)]))
        after = {x['name']: x for x in buildings.survey(lighting.Package(out / 'Edited.upk'))}
        self.assertIn(self.NAME, self.members(after, self.BUILDING)[0])
        self.assertEqual(m['nativeCopies']['buildingEdits'][0]['pieces']['rule'], 1)
        # (the edited building lists it itself: list_forced leaves it alone)
        self.assertNotIn('forcedListings', m['nativeCopies'])

    def test_a_copy_marked_is_listed_where_it_stands(self):
        p = self.p
        i = p.by_name[PL + self.NAME]
        at = list(p.own(i, 'Location'))
        at[0] += 16
        copies = [dict(actor=self.NAME, location=at, rotation=list(p.own(i, 'Rotation', [0, 0, 0])), label='added1',
                       hidesWithFloor=True)]
        q, after, record = self.built('Copied', copies)
        new = [a for a in self.members(after, self.BUILDING)[0] if a not in self.members(self.before, self.BUILDING)[0]]
        self.assertEqual(len(new), 1)
        self.assertNotEqual(new[0], self.NAME)
        self.assertEqual(record['forcedListings'], [dict(piece='copy of ' + self.NAME, building=self.BUILDING, floors=[[0, 0]])])
        # unmarked, the copy is on no list, as its original
        q, after, record = self.built('Unmarked', [dict(copies[0], hidesWithFloor=False)])
        self.assertEqual(self.members(after, self.BUILDING), self.members(self.before, self.BUILDING))
        self.assertNotIn('forcedListings', record)


@unittest.skipUnless(POLICE and POLICE.exists(), NO_POLICE)
class PlacedByItsArchetype(unittest.TestCase):
    """F-317: URB_PoliceStation's XComFracLevelActor_58 saves neither a Location nor a Rotation, its archetype placing
    it (a quarter turn, at z 272) in XComBuildingVolume_2's floor 1, whose list names it. A building floor's candidate
    stands where the map places it: its box is the one the export draws, and the rule lists it on that floor as the
    map does. Before, its box stood at the map's origin, unturned, and no floor took it."""
    NAME, BUILDING = 'XComFracLevelActor_58', 'XComBuildingVolume_2'

    def test_its_box_is_where_the_map_places_it_and_the_rule_lists_it_there(self):
        p = lighting.Package(POLICE)
        i = p.by_name[PL + self.NAME]
        self.assertEqual((p.own(i, 'Location'), p.own(i, 'Rotation')), (None, None))
        at, turn = list(p.effective(i, 'Location')), list(p.effective(i, 'Rotation'))
        self.assertEqual(turn, [0, -16384, 0])
        want = native_copy.piece_box(p, i, at, turn)
        box = buildings.piece_box(p, dict(source=i), {})
        self.assertEqual(box, want)
        survey = {b['name']: b for b in buildings.survey(p)}
        floors = survey[self.BUILDING]['floors']
        self.assertIn(self.NAME, [x['actor'] for x in floors[1]['members']])
        self.assertEqual(buildings.rule(p, i, box, [[v['box'] for v in f['volumes']] for f in floors]), [(1, 0)])
        # a copy a tile east given no turn of its own keeps its original's
        moved = buildings.piece_box(p, dict(source=i, location=[at[0] + 96.0, at[1], at[2]]), {})
        self.assertEqual([round(v, 3) for v in moved], [round(v + (96.0 if k < 2 else 0.0), 3) for k, v in enumerate(want)])


TEMPLE, NO_TEMPLE = labpaths.install_map('TempleShip')


@unittest.skipUnless(TEMPLE and TEMPLE.exists(), NO_TEMPLE)
class CutdownOnAMapThatSavesNone(unittest.TestCase):
    def test_a_cut_down_entry_reads_back(self):
        p = lighting.Package(TEMPLE)
        g = package_grow.Grower(str(TEMPLE))
        raw = native_copy.floor_entry(g, 1234, 2)
        self.assertEqual(len(raw), 69)
        if 'CutdownFloor' not in p.names:
            self.assertEqual(g.new_names, ['CutdownFloor'])
        b = struct.pack('<i', 1) + raw
        x, = native_copy.struct_entries(native_copy.Walker(p, g), b, (None, None, 0, len(b)), 'ResidentActor')
        self.assertEqual((x['actor'], x['raw'][x['cutdownAt']], x['minZAt']), (1234, 2, None))


class SavedNames:
    """A map's own name indices, as a Grower gives them (the first of a name), for a map read and not grown."""
    def __init__(self, names):
        self.index = {n: i for i, n in reversed(list(enumerate(names)))}

    def name(self, text):
        return self.index[text]


def install_game():
    import settings
    try:
        game, _ = settings.game_install(settings.load_settings())
    except (OSError, ValueError):
        return None
    return game


@unittest.skipUnless(os.environ.get('XCOM_INSTALL_TESTS'), 'the checks over every map run with every suite, or with '
                     'python tools/run_tests.py bake --install')
class EveryMapsEntries(unittest.TestCase):
    def test_every_saved_floor_entry_is_the_writers(self):
        # F-234: an install whose maps saved a third shape of entry would show here
        import library
        game = install_game()
        if not game or not game.exists():
            self.skipTest('the game install is not configured (python tools/viewer/viewer.py settings)')
        maps = total = 0
        bad = []
        for name, _, path in library.donors(game):
            p = lighting.Package(Path(path))
            volumes = buildings.level_actors(p, 'XComBuildingVolume')
            if not volumes:
                continue
            maps += 1
            w = native_copy.Walker(p)
            names = SavedNames(p.names)
            for i in volumes:
                e = p.exports[i - 1]
                b = bytes(p.data[e['off']:e['off'] + e['size']])
                found = native_copy.find_prop(w, b, buildings.start_of(p, i), len(b), 'Floors[0]')
                for s, end in native_copy.struct_elements(w, b, found[2], found[3]) if found else []:
                    field = native_copy.find_prop(w, b, s, end, 'm_aCachedActors[0]')
                    for x in native_copy.struct_entries(w, b, field, 'ResidentActor'):
                        total += 1
                        cut = x['raw'][x['cutdownAt']] if x['cutdownAt'] is not None else 0
                        if native_copy.floor_entry(names, x['actor'], cut) != x['raw'] and len(bad) < 5:
                            bad.append((name, p.name(i), x['raw'].hex()))
        self.assertGreater(maps, 50)
        self.assertGreater(total, 10000)
        self.assertEqual(bad, [])


HIVE, NO_HIVE = labpaths.install_map('EWI_ChryssalidHive')


@unittest.skipUnless(HIVE and HIVE.exists(), NO_HIVE)
class NotchedBuildingVolume(unittest.TestCase):
    """EWI_ChryssalidHive's XComBuildingVolume_0 has a notched brush (F-170): stretched by an edit, it takes a box
    model and a box's collision, and fills the union of its floors' boxes."""
    NAME = 'XComBuildingVolume_0'

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.p = p = lighting.Package(HIVE)
        b = {x['name']: x for x in buildings.survey(p)}[cls.NAME]
        floors = [dict(boxes=[list(v['box']) for v in f['volumes']], volumes=[v['name'] for v in f['volumes']])
                  for f in b['floors']]
        for f in floors:
            for box in f['boxes']:
                box[3] += 96
        cls.union = ([min(x[k] for f in floors for x in f['boxes']) for k in range(3)] +
                     [max(x[k + 3] for f in floors for x in f['boxes']) for k in range(3)])
        g = package_grow.Grower(str(HIVE))
        edit = dict(id='map:PersistentLevel.' + cls.NAME, actor=cls.NAME, name=cls.NAME, kind='building', deleted=False,
                    moved=False, floors=floors)
        actors, slots, cls.report = buildings.edit(g, p, [edit], [])
        native_copy.add_to_level(g, p, actors)
        out = Path(cls.tmp.name) / Path(HIVE).name
        g.write(str(out))
        cls.q = lighting.Package(out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_it_was_notched_and_is_a_box_now(self):
        self.assertFalse(buildings.box_brush(self.p, self.p.by_name[PL + self.NAME]))
        self.assertTrue(buildings.box_brush(self.q, self.q.by_name[PL + self.NAME]))
        self.assertIsNotNone(self.report[0]['boxBrushFrom'])

    def test_it_fills_the_union_of_its_floors(self):
        import scene_metadata
        b = scene_metadata.volume_bounds(self.q, self.q.by_name[PL + self.NAME])
        for got, want in zip(b['min'] + b['max'], self.union):
            self.assertAlmostEqual(got, want, delta=0.01)

    def test_its_component_holds_the_box_collision(self):
        q, i = self.q, self.q.by_name[PL + self.NAME]
        tc = q.own(i, 'BrushComponent', 0)
        self.assertEqual(q.own(tc, 'Brush', 0), q.own(i, 'Brush', 0))
        source = self.p.by_name[PL + self.report[0]['boxBrushFrom']]
        w = native_copy.Walker(q)

        def agg(pkg, c):
            e = pkg.exports[c - 1]
            raw = bytes(pkg.data[e['off']:e['off'] + e['size']])
            f = native_copy.find_prop(w, raw, buildings.start_of(pkg, c), len(raw), 'BrushAggGeom[0]')
            return raw[f[2]:f[2] + f[3]] if f else None
        self.assertEqual(agg(q, tc), agg(self.p, self.p.own(source, 'BrushComponent', 0)))


if __name__ == '__main__':
    unittest.main()
