"""A project written as a document (map_doc.py): pieces placed at a pivot or on a tile's middle with nothing rounded,
the grid from the map's own origin and the project's size, ids and actor names that repeat from run to run and two
documents that never touch each other, made pieces, cover blocks (the editor's own heights; a block on a breakable
piece a group of its own), lights, effects, groups and the document given back. Every record is held to the shape
the editor's server takes (prefabs.check_piece, projects.validate). No game install is read."""
import copy
import json
import math
from pathlib import Path
import re
import unittest

import spine_fixtures as sf
import compiler
import game_scene
import map_doc
from map_doc import Doc, TILE, turned_box
from piece_sources import P, yaw
import prefabs
import projects

ID = '6c0a3f52-91d2-4b8e-9d55-2f3c1e7a0b11'
OTHER_ID = '0d6f1b8e-3c2a-4f7e-a9b1-55e2c4d3f6a7'


def base(project_id=ID, **more):
    return dict(sf.project_document(project_id, **more), revision=3, savedAt='2026-12-14T10:00:00Z', created='2026-12-14T09:00:00Z',
                file='Spine Yard.json')


class Placing(unittest.TestCase):
    def setUp(self):
        self.scene = game_scene.Scene(sf.scene_data())
        self.doc = Doc(base(), self.scene, sf.kept_sources())

    def record(self, actor):
        return next(a for a in self.doc.added if a['actor'] == actor)

    def test_base_floor_box_reads_edits_and_reopens_an_original_building(self):
        code, answer, _ = sf.run_main('api', 'base_floor_box')
        self.assertEqual(code, 0)
        self.assertIn('d.base_floor_box(volume, box=None)', answer['summary'])
        self.assertIn('--boxes', answer['summary'])
        self.scene.s.update(lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[], exporterVersion=62)
        b = self.scene.s['buildings'][0]
        b['id'] = '8'
        for k, f in enumerate(b['floors']):
            f['volumes'] = [P + 'XComFloorVolume_%d' % k]
        d = self.doc
        old = copy.deepcopy(d.d)
        box = d.base_floor_box('XComFloorVolume_1')
        box[5] += 24.5
        self.assertEqual(d.d, old)
        self.assertNotEqual(d.base_floor_box('XComFloorVolume_1'), box)
        for bad in ([0, 0, 0, 0, 48, 96], [0, 0, 0, 96, 96, float('nan')], [0]):
            with self.assertRaises(ValueError):
                d.base_floor_box('XComFloorVolume_1', bad)
        self.assertEqual(d.d, old)
        d.base_floor_box('XComFloorVolume_1', box)
        document = d.document()
        projects.validate(dict(document, revision=3), ID)
        spec, report = compiler.compile_project(document, self.scene.s, [], None, [])
        self.assertEqual(report['errors'], [])
        [edit] = compiler.native_split(spec)[1]['buildingEdits']
        self.assertEqual(edit['actor'], b['actor'])
        self.assertEqual(edit['floors'][1], dict(volumes=['XComFloorVolume_1'], boxes=[box]))
        again = Doc(document, self.scene, sf.kept_sources())
        first = again.base_floor_box('XComFloorVolume_0')
        first[0] -= 1.25
        again.base_floor_box('XComFloorVolume_0', first)
        self.assertEqual(again.base_floor_box('XComFloorVolume_1'), box)
        self.assertEqual(len(again.document()['buildings']), 1)
        b['floors'].append(dict(boxes=[], volumes=[], members=[dict(actor=P + 'Roof')]))
        with self.assertRaisesRegex(ValueError, 'no floor volume'):
            d.base_floor_box('XComFloorVolume_1', box)

    def test_loadout_area_zero_is_explicit_and_none_restores_the_mission_default(self):
        self.doc.set('loadoutArea', 0)
        self.assertEqual(self.doc.document()['loadoutArea'], 0)
        for area in (True, -1, 10, '8'):
            with self.assertRaises(ValueError):
                self.doc.set('loadoutArea', area)
        self.doc.set('loadoutArea', None)
        self.assertNotIn('loadoutArea', self.doc.document())

    def test_rain_is_opt_in_and_only_on_a_new_map(self):
        with self.assertRaisesRegex(ValueError, 'New map'):
            self.doc.set('rain', True)
        blank = Doc(base(blankBase={'version': 2}), self.scene, sf.kept_sources())
        for bad in [1, None, 'on']:
            with self.assertRaises(ValueError):
                blank.set('rain', bad)
        blank.set('rain', True)
        self.assertIs(blank.document()['rain'], True)
        blank.set('rain', False)
        self.assertNotIn('rain', blank.document())

    def test_identity_can_be_authored_but_the_starter_cannot_be_replaced(self):
        identity = dict(mode='independent', title='Pier 7')
        self.doc.set('mapIdentity', identity)
        self.assertEqual(self.doc.document()['mapIdentity'], identity)
        self.doc.set('mapIdentity', None)
        self.assertNotIn('mapIdentity', self.doc.document())
        with self.assertRaises(ValueError):
            self.doc.set('mapIdentity', dict(identity, title='Bad |0'))
        blank = Doc(base(blankBase={'version': 1}, mapIdentity=identity), self.scene, sf.kept_sources())
        for key, value in [('mapIdentity', None), ('blankBase', {'version': 2})]:
            with self.assertRaises(ValueError):
                blank.set(key, value)
        self.assertEqual(blank.document()['mapIdentity'], identity)

    def assertClose(self, got, want, places=6):
        self.assertEqual(len(got), len(want))
        for a, b in zip(got, want):
            self.assertAlmostEqual(a, b, places=places, msg='%s against %s' % (got, want))

    def test_the_grid_is_the_maps_own(self):
        d = self.doc
        self.assertEqual((d.x(0), d.y(0), d.z(0)), tuple(sf.ORIGIN))
        self.assertEqual((d.x(2.5), d.y(-1), d.z(2)), (sf.ORIGIN[0] + 240, sf.ORIGIN[1] - 96, sf.ORIGIN[2] + 128))
        self.assertEqual(d.tile(d.x(3.25), d.y(7.5)), (3.25, 7.5))
        self.assertEqual(d.dimensions, sf.DIMENSIONS)
        # the project's own size: across and deep, the map's levels; or all three; the origin stays the map's
        for grid, want in (([10, 12], [10, 12, 4]), ([10, 12, 2], [10, 12, 2])):
            sized = Doc(base(stage=dict(grid=grid)), self.scene, sf.kept_sources())
            self.assertEqual((sized.dimensions, sized.origin), (want, sf.ORIGIN))
            d.set('stage', dict(grid=grid))
            self.assertEqual((d.dimensions, d.origin), (want, sf.ORIGIN))
            self.assertEqual(d.document()['stage']['grid'], grid)
        d.set('stage', None)
        self.assertEqual(d.dimensions, sf.DIMENSIONS)

    def test_landing_centres_match_editor_add_and_paste(self):
        cases = Path(__file__).resolve().parents[2] / 'viewer' / 'tests' / 'zone_cases.json'
        for case in json.loads(cases.read_bytes())['placements']:
            with self.subTest(case=case):
                self.scene.s['tileGrid']['tiles'] = case['corner']
                location = self.doc.landing_location(*case['tile'], case['ground'])
                self.assertEqual(location, case['location'])
                self.doc.set('landingZones', [dict(id='lz', location=location, direction='north', kind='inside')])
                self.assertEqual(self.doc.document()['landingZones'][0]['location'], location)
        del self.scene.s['tileGrid']['tiles']
        d = self.doc
        self.assertEqual(d.landing_location(4, 5, 3.25), [d.x(4) + 47, d.y(5) + 47, 67.25])
        for values in ((2.5, 1, 0), (0, False, 0), (3, 5, math.inf)):
            with self.assertRaises(ValueError):
                d.landing_location(*values)

    def test_a_piece_at_its_pivot(self):
        [actor] = self.doc.piece('CrateA', 100.5, 200.25, 7, deg=30, tag='crate', flags=dict(cover=False), state='damaged',
                                 extra=dict(tinted=True))
        record = self.record(actor)
        self.assertEqual(actor, P + 'XComLevelActor_7_copy1')
        self.assertEqual(record['from'], dict(package=sf.OTHER, level='base', actor=P + 'XComLevelActor_7'))
        self.assertEqual((record['location'], record['rotation']), ([100.5, 200.25, 7], [0, yaw(30), 0]))
        self.assertEqual((record['flags'], record['state'], record['tinted'], record['prefab']), (dict(cover=False), 'damaged', True, None))
        self.assertEqual(self.doc.tags[actor], 'crate')
        self.assertClose(self.doc.boxes[actor], turned_box([-10, 70, -30, 50, 5, 85], 100.5, 200.25, 7, 30))
        # untagged, a piece is called what its source is called
        [plain] = self.doc.piece('CrateA', 0, 0)
        self.assertEqual(self.doc.tags[plain], 'CrateA')

    def test_decorative_static_piece_keeps_the_explicit_request_through_compile(self):
        import piece_flags
        d = self.doc
        name, cls = 'StaticMeshActor_113', 'StaticMeshActor'
        raw = piece_flags.CLASS_DEFAULTS[cls]
        settings = dict(family='plain', raw={k: [v, 'class'] for k, v in raw.items()},
                        roles=piece_flags.states(cls, raw), collides=False, bodySetup=True)
        self.scene.s['objects'].append(sf.placed(name, '10', cls, (0, 0, 0), pieceFlags=settings,
                                                 sourcePackage=sf.MAP, layer='base'))
        self.scene.s.update(lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[])
        library = sf.Library()
        library.records[sf.MAP, name] = [sf.part(name, (0, 0, 0), cls=cls)]
        source = sf.source(library, 'Bush', [(sf.MAP, name)], box=[-32, 32, -32, 32, 0, 36])
        quiet = dict(walking=False, cover=False, sight=False, floor=False, mouse=False)
        [actor] = d.piece(source, d.x(5), d.y(4), d.z(0), flags=quiet)
        document = d.document()
        projects.validate(dict(document, revision=3), ID)
        for flags in (quiet, dict(quiet, floor=True), dict(floor=False)):
            self.record(actor)['flags'] = flags
            spec, report = compiler.compile_project(document, self.scene.s)
            self.assertEqual(report['errors'] + report['leftOut'], [])
            [copy] = compiler.native_split(spec)[1]['copies']
            self.assertEqual(copy['flags'], quiet if flags == quiet else dict(floor=flags['floor']))

    def test_an_assembly_keeps_its_parts_and_its_link(self):
        made = self.doc.piece('SedanA', 500, 600, 0, deg=0)
        body, door, glass = (self.record(a) for a in made)
        self.assertEqual(len({r['id'] for r in (body, door, glass)}), 3)
        self.assertTrue(re.fullmatch(r'copy\d+:PrefabInstance_4', body['prefab']), body['prefab'])
        self.assertEqual({r['prefab'] for r in (body, door, glass)}, {body['prefab']})
        self.assertEqual((body['partner'], door['partner']), (glass['actor'], None))
        self.assertClose(door['location'], [560, 600, 10])         # the body's quarter turn taken off: the door's 60 along y lies along x
        # a set's members are no assembly: no link
        pair = [self.record(a) for a in self.doc.piece('set:Pair', 0, 0)]
        self.assertEqual([r['prefab'] for r in pair], [None, None])
        self.assertClose(pair[1]['location'], [200, 0, 0])

    def test_a_lighter_placing_is_copied_in_place_of_a_single_part(self):
        sources = self.doc.sources
        crate = sources.get('CrateA')
        lighter = dict(crate['parts'][0], package=sf.MAP, actor=P + 'XComDestructibleActor_3')
        sources.kept['lighter']['URB_Other:XComLevelActor_7'] = lighter
        [actor] = self.doc.piece('CrateA', 0, 0)
        self.assertEqual(self.record(actor)['from'], dict(package=sf.MAP, level='base', actor=P + 'XComDestructibleActor_3'))
        self.assertEqual(self.doc.tags[actor], 'CrateA')

    def test_on_a_tiles_middle_with_its_bottom_at_z_and_nothing_rounded(self):
        box = [-10, 70, -30, 50, 5, 85]         # the crate's box is off its pivot, so the pivot is not the middle
        for i, j, level, deg in ((3, 7, 0, 0), (3.5, 7.25, 1, 90), (0.3, 11.6, 0, 33), (5, 5, 2, -120)):
            z = self.doc.z(level)
            [actor] = self.doc.at_tile('CrateA', i, j, z=z, deg=deg, tag='crate')
            world = self.doc.boxes[actor]
            self.assertAlmostEqual((world[0] + world[1]) / 2, self.doc.x(i) + TILE / 2, places=3)
            self.assertAlmostEqual((world[2] + world[3]) / 2, self.doc.y(j) + TILE / 2, places=3)
            self.assertAlmostEqual(world[4], z, places=6)
            lo = turned_box(box, 0, 0, 0, deg)
            want = [self.doc.x(i) + TILE / 2 - (lo[0] + lo[1]) / 2, self.doc.y(j) + TILE / 2 - (lo[2] + lo[3]) / 2, z - lo[4]]
            self.assertClose(self.record(actor)['location'], want, places=3)      # (a record keeps four decimals)
            self.assertEqual(self.record(actor)['rotation'][1], yaw(deg))
        # a place between tiles stays between them
        [actor] = self.doc.at_tile('CrateA', 0.3, 11.6, z=self.doc.z(0), deg=33)
        x = self.record(actor)['location'][0]
        self.assertNotEqual(x, round(x))

    def test_durability_on_existing_and_generated_pieces(self):
        d = self.doc
        target = 'base:XComDestructibleActor_3'
        self.scene.by['XComDestructibleActor_3']['destruction'] = dict(kind='prop', health=12)
        d.feature('durability', target=target, value='indestructible')
        self.assertEqual(d.document()['overrides'][0]['durability'], 'indestructible')
        d.feature('durability', target=target, value='default')
        self.assertFalse(d.document()['overrides'])
        body, door, glass = d.piece('SedanA', 0, 0, durability=60)
        self.assertEqual(self.record(body)['durability'], 60)
        for part in (door, glass):
            self.assertNotIn('durability', self.record(part))
        wall = d.wall(d.sources.get('look:wall:Warehouse Brick'), 0, 0, 0, 0, 384, durability=20)
        slab = d.slab(d.sources.get('look:slab:Concrete Floor'), 0, 0, 256, 384, 192, durability='indestructible')
        self.assertEqual([self.record(a)['durability'] for a in (wall, slab)], [20, 'indestructible'])
        with self.assertRaisesRegex(ValueError, 'durability'):
            d.piece('CrateA', 0, 0, durability=77)  # scenery

    def test_a_shape_can_be_listed_with_its_floor_in_maps_as_in_prefabs(self):
        shape = dict(skins=[dict(look=dict(mesh='x', material='Bricks.Warehouse'), map=dict(repeat=256))],
                     parts=[dict(kind='plate', outline=[[0, 0], [96, 0], [96, 96], [0, 96]], z0=0, z1=8)],
                     collision=dict(mode='none'))
        self.doc.sources.kept['sources']['plate'] = sf.source(sf.Library(), 'plate', [(sf.MAP, 'XComLevelActor_2')])
        wanted = {}
        for hide in (True, False):
            actor = self.doc.shell('plate', shape, self.doc.x(4 if hide else 6), self.doc.y(6), self.doc.z(0), hides=hide)
            wanted[game_scene.short(actor)] = hide
            record = self.record(actor)
            self.assertIs(record.get('hidesWithFloor'), True if hide else None)
            prefabs.check_piece({k: v for k, v in record.items() if k != 'id'}, actor)
        document = self.doc.document()
        projects.validate(document, ID)
        data = sf.scene_data()
        objects = [dict(o, sourcePackage=sf.MAP, layer='base') for o in data['objects']]
        scene = dict(data, objects=objects, lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[])
        spec, report = compiler.compile_project(document, scene)
        self.assertTrue(report['ok'], report['errors'])
        _, native = compiler.native_split(spec)
        self.assertEqual({c['label']: bool(c.get('hidesWithFloor')) for c in native['copies']}, wanted)
        code, answer, _ = sf.run_main('api', 'shell')
        self.assertEqual(code, 0)
        self.assertIn('hides=False', answer['summary'])

    def test_map_and_prefab_generate_the_same_local_geometry_without_sharing_ids(self):
        import prefab_doc
        d = self.doc
        p = prefab_doc.Prefab('Depot', (4, 4), d.sources)
        slab = d.sources.get('look:slab:Concrete Floor')
        ground = d.sources.get('look:ground:Dirt Ground')
        for angle in (0, 37.25, -92.5):
            self.assertEqual(d.local_box('CrateA', angle), p.local_box('CrateA', angle))
        args = (3.5, -1.25, 9.75, 191.5, 85.25)
        options = dict(z0=-4.25, z1=3.75, mapping=dict(mode='fit'), deg=-37.25)
        a = d.ground(ground, 'patch', *args, **options)
        b = p.ground(ground, *args, **options)
        self.assertEqual(d.boxes[a], p.boxes[b])
        hole = dict(x0=5, x1=15, y0=10, y1=20)
        d.slab(slab, *args, holes=[hole])
        p.slab(slab, *args, holes=[hole], deg=12.25)
        hole['x0'] = 0
        for made, saved in zip(d.added, p.pieces, strict=True):
            self.assertEqual(made['generated'], saved['generated'])
            self.assertIn('id', made)
            self.assertNotIn('id', saved)
        self.assertEqual(d.added[1]['generated']['slab']['holes'][0]['x0'], 5)
        self.assertEqual(d.added[1]['rotation'][1], 0)
        self.assertEqual(p.pieces[1]['rotation'][1], yaw(12.25))

    def test_made_pieces(self):
        d, sources = self.doc, self.doc.sources
        brick = sources.get('look:wall:Warehouse Brick')
        wall = d.wall(brick, d.x(4), d.y(4), d.z(0), 90, 8 * TILE, height=256, openings=[dict(x0=96, x1=192, z0=0, z1=200)])
        record = next(a for a in d.added if a['actor'] == wall)
        self.assertEqual(record['from'], dict(package=sf.MAP, level='base', actor=P + 'XComLevelActor_31'))
        g = record['generated']
        self.assertEqual((g['kind'], g['version'], g['wall']['x1'], g['wall']['z1'], g['wall']['look']), ('fracWall', 5, 768, 256,
                                                                                                         dict(mesh='BrickWall256', measure=1)))
        self.assertEqual(g['wall']['openings'], [dict(x0=96, x1=192, z0=0, z1=200)])
        self.assertEqual((record['location'], record['rotation'], d.tags[wall]), ([d.x(4), d.y(4), d.z(0)], [0, yaw(90), 0], 'wall'))
        self.assertClose(d.boxes[wall], turned_box([0, 768, -8, 8, -16, 256], d.x(4), d.y(4), d.z(0), 90))
        floor = d.slab(sources.get('look:slab:Concrete Floor'), d.x(2), d.y(2), d.z(3), 4 * TILE, 3 * TILE, holes=[dict(x0=0, x1=96, y0=0, y1=96)])
        g = next(a for a in d.added if a['actor'] == floor)['generated']
        self.assertEqual((g['kind'], g['slab']['x1'], g['slab']['y1'], g['slab']['holes'], g['slab']['look']['mesh']),
                         ('fracSlab', 384, 288, [dict(x0=0, x1=96, y0=0, y1=96)], 'ConcreteSlab'))
        ground = d.ground(sources.get('look:ground:Dirt Ground'), 'patch', d.x(0), d.y(0), d.z(0), 10 * TILE, 6 * TILE)
        g = next(a for a in d.added if a['actor'] == ground)['generated']
        self.assertEqual((g['kind'], g['ground']['shape'], g['ground']['look']), ('ground', 'patch', dict(mesh='DirtPatch', material='Ground.Dirt', measure=1)))
        for record in d.added:
            prefabs.check_piece({k: v for k, v in record.items() if k != 'id'}, record['actor'])

    def test_made_pieces_name_game_materials(self):
        """materials= on a wall, a slab and a ground shape: the record's form (made_materials.py), which a prefab takes
        too and the compiler reads; a zone the piece has not is refused naming it, and nothing is added."""
        import made_materials
        d, sources = self.doc, self.doc.sources
        brick, grass = 'Brick.Materials.Brick_Brown', 'GroundCemetery.Materials.Grass_GreenYellow'
        band = {'game': brick, 'mapping': dict(mode='size', modeV='fit', u=192, v=192, world=True)}
        wall = d.wall(sources.get('look:wall:Warehouse Brick'), d.x(4), d.y(4), d.z(0), 0, 384, sides={'B': 'A'},
                      materials={'A': grass, 'A.band': band, 'B': brick, 'trim': brick})
        g = next(a for a in d.added if a['actor'] == wall)['generated']
        self.assertEqual(g['wall']['sides'], {'A': {'surface': made_materials.game_zone(grass),
                                                    'band': made_materials.game_zone(brick, band['mapping'])},
                                              'B': {'base': 'A', 'surface': made_materials.game_zone(brick)}})
        self.assertEqual(g['wall']['materials'], {'trim': made_materials.game_zone(brick)})
        floor = d.slab(sources.get('look:slab:Concrete Floor'), d.x(2), d.y(2), d.z(3), 192, 192, materials={'top': grass})
        ground = d.ground(sources.get('look:ground:Dirt Ground'), 'patch', d.x(0), d.y(0), d.z(0), 192, 96, materials={'top': brick})
        for actor in (wall, floor, ground):
            record = next(a for a in d.added if a['actor'] == actor)
            self.assertIsNone(made_materials.problem(record['generated']))
            prefabs.check_piece({k: v for k, v in record.items() if k != 'id'}, record['actor'])
        count = len(d.added)
        with self.assertRaisesRegex(ValueError, 'its underside: a ground has no zone underside'):
            d.ground(sources.get('look:ground:Dirt Ground'), 'patch', d.x(0), d.y(0), d.z(0), 192, 96, materials={'underside': brick})
        with self.assertRaisesRegex(ValueError, 'custom|pictures|game'):
            d.wall(sources.get('look:wall:Warehouse Brick'), 0, 0, 0, 0, 384, materials={'A': {'material': {'game': 7}}})
        self.assertEqual(len(d.added), count)

    def test_wall_with_an_integrated_cap(self):
        d = self.doc
        brick = d.sources.get('look:wall:Warehouse Brick')
        cap = dict(height=12.5, overhang=5, end=6)
        actor = d.wall(brick, d.x(4), d.y(4), d.z(0), 0, 384, cap=cap)
        self.assertEqual(next(a for a in d.added if a['actor'] == actor)['generated']['wall']['cap'], cap)
        with self.assertRaises(ValueError):
            d.wall(brick, d.x(7), d.y(4), d.z(0), 0, 384, cap=dict(height=-1))

    def test_both_material_keeps_the_other_look_and_rejects_overlapping_instructions(self):
        d = self.doc
        brick, sand = d.sources.get('look:wall:Warehouse Brick'), dict(asset='sand', revision=1)
        actor = d.wall(brick, 0, 0, 0, 0, 384, sides={'B': 'A'}, materials={'both': sand})
        sides = next(a for a in d.added if a['actor'] == actor)['generated']['wall']['sides']
        self.assertEqual(sides, {'A': {'surface': {'material': sand}}, 'B': {'base': 'A', 'surface': {'material': sand}}})
        with self.assertRaisesRegex(ValueError, 'individual wall faces'):
            d.wall(brick, 0, 0, 0, 0, 384, materials={'both': sand, 'B': 'Other.Kit'})

    def test_a_walls_trims_and_fragments(self):
        """trims= and fragments= on a wall (stage M3b): the record's form (made_materials.set_trims), a side of its own
        look written as its letter and another look's as {look, side}, fragments in its numbers; a prefab takes it, the
        compiler's free form reads it; a value the rule refuses is refused naming the face or field, nothing added."""
        import made_materials
        d, sources = self.doc, self.doc.sources
        brick = sources.get('look:wall:Warehouse Brick')
        other = {'mesh': 'Other.Meshes.Wall_FRACTURED', 'name': 'Other wall'}
        wall = d.wall(brick, d.x(4), d.y(4), d.z(0), 0, 384, sides={'B': 'A'},
                      trims={'A': 'none', 'B': {'look': other, 'side': 'A'}}, fragments='larger',
                      materials={'B.trim': 'Brick.Materials.Brick_Brown'})
        g = next(a for a in d.added if a['actor'] == wall)['generated']
        self.assertEqual(g['wall']['sides'], {'A': {'trims': 'none'},
                                              'B': {'base': 'A', 'trims': {'look': {'mesh': other['mesh'], 'measure': 1}, 'side': 'A'},
                                                    'trim': made_materials.game_zone('Brick.Materials.Brick_Brown')}})
        self.assertEqual(g['wall']['fragments'], 'larger')
        self.assertIsNone(made_materials.problem(g))
        self.assertEqual(made_materials.stripped(g)['wall']['trims'], {'A': 'none', 'B': {'look': {'mesh': other['mesh'], 'measure': 1}, 'side': 'A'}})
        record = next(a for a in d.added if a['actor'] == wall)
        prefabs.check_piece({k: v for k, v in record.items() if k != 'id'}, record['actor'])
        own = d.wall(brick, d.x(6), d.y(4), d.z(0), 0, 384, trims={'A': {'look': brick, 'side': 'B'}})
        self.assertEqual(next(a for a in d.added if a['actor'] == own)['generated']['wall']['sides'], {'A': {'trims': 'B'}})
        count = len(d.added)
        with self.assertRaisesRegex(ValueError, "face A's trims"):
            d.wall(brick, 0, 0, 0, 0, 384, trims={'A': 'flat'})
        with self.assertRaisesRegex(ValueError, "fragments are its look's"):
            d.wall(brick, 0, 0, 0, 0, 384, fragments='tiny')
        self.assertEqual(len(d.added), count)

    def test_cover_blocks_take_the_editors_own_heights(self):
        recipe = compiler.COVER_RECIPES[2]
        self.assertEqual(map_doc.COVER_HEIGHTS, {k: v for k, v in recipe['heights'].items() if k not in recipe['flat']})
        d = self.doc
        for kind in ('low', 'high', 'block'):
            actor = d.cover(kind, d.x(1), d.y(2), d.z(0), 96, 192)
            record = next(a for a in d.added if a['actor'] == actor)
            self.assertEqual(record['cover'], dict(type=kind, size=[96, 192], heights=recipe['heights'][kind]))
            self.assertEqual(record['template'], dict(kind='cover', version=2))
            self.assertEqual(d.boxes[actor], [d.x(1), d.x(1) + 96, d.y(2), d.y(2) + 192] + [d.z(0) + h for h in recipe['heights'][kind]])
            prefabs.check_piece({k: v for k, v in record.items() if k != 'id'}, actor)
        self.assertTrue(actor.startswith(P + 'Blocker_copy'))
        own = d.cover('low', 0, 0, 0, 96, 96, heights=[-12, 40])
        self.assertEqual(next(a for a in d.added if a['actor'] == own)['cover']['heights'], [-12, 40])
        # held to the compiler's rule for a block, as a change list's cover and cover-set are (map_doc.cover_problem)
        made = len(d.added)
        for size, heights in (([0, 96], None), ([96, 128 * 96 + 1], None), ([96, 96], [40, -12]), ([96, 96], [-12, 17 * 96])):
            with self.subTest(size=size, heights=heights), self.assertRaisesRegex(ValueError, 'up to 12288 units across'):
                d.cover('block', 0, 0, 0, *size, heights=heights)
        with self.assertRaisesRegex(ValueError, 'not \'full\''):
            d.cover('full', 0, 0, 0, 96, 96)
        self.assertEqual(len(d.added), made)

    def test_a_block_on_a_breakable_piece_is_a_group_of_its_own(self):
        d = self.doc
        [crate] = d.at_tile('CrateA', 2, 2, z=d.z(0))
        [other] = d.at_tile('CrateA', 4, 2, z=d.z(0))
        block = d.cover('low', d.x(2), d.y(2), d.z(0), 96, 96, on=[crate])
        kept = d.group([other, d.cover('high', d.x(6), d.y(2), d.z(0), 96, 96)])
        document = d.document()
        pair = next(g for g in document['groups'] if g['id'] != kept)
        self.assertEqual((pair['breakTogether'], pair['locked']), (True, True))
        self.assertEqual(sorted(m['added'] for m in pair['members']), sorted([block, crate]))
        # a block (or its piece) already in another group is refused
        d = Doc(base(), self.scene, sf.kept_sources())
        [crate] = d.at_tile('CrateA', 2, 2, z=d.z(0))
        [other] = d.at_tile('CrateA', 4, 2, z=d.z(0))
        d.cover('low', d.x(2), d.y(2), d.z(0), 96, 96, on=[crate])
        d.group([crate, other])
        with self.assertRaises(ValueError):
            d.document()

    def test_generated_and_edited_wall_groups_warn_without_a_prop(self):
        import change_ops
        from types import SimpleNamespace
        d = self.doc
        scene = self.scene.s
        scene.update(lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[])
        donor = sf.placed('XComFracLevelActor_31', '10', 'XComFracLevelActor', [0, 2600, 0], layer='base', sourcePackage=sf.MAP)
        scene['objects'].append(donor)
        brick = d.sources.get('look:wall:Warehouse Brick')
        d.sources.get(brick['donor'])['parts'][0].update(actor=donor['actor'], component=donor['component'])
        wall = d.wall(dict(brick, mesh='Crates.Meshes.CrateA'), d.x(4), d.y(4), d.z(0), 0, 384)
        block = d.cover('high', d.x(5), d.y(4), d.z(0), 96, 96)
        d.group([wall, block], together=True)
        generated = d.document()
        members = ['added:' + p['id'] for p in generated['added']]
        changes = SimpleNamespace(operation='group-wall', changes=[dict(op='group', members=members, together=True)])
        edited = change_ops.Edit(dict(generated, groups=[]), changes, self.scene).run().doc
        for doc in (generated, edited):
            _, report = compiler.compile_project(doc, scene)
            self.assertEqual(report['errors'] + report['leftOut'], [])
            warning, = [w for w in report['warnings'] if w['code'] == 'group-block-no-parent']
            self.assertEqual(warning['group'], doc['groups'][0]['id'])
        code, answer, _ = sf.run_main('api', 'd.group')
        self.assertEqual(code, 0, answer)
        self.assertIn('breakable prop', answer['summary'])

    def test_two_blocks_on_one_piece_never_put_it_in_two_groups(self):
        d = self.doc
        [crate] = d.at_tile('CrateA', 2, 2, z=d.z(0))
        d.cover('low', d.x(2), d.y(2), d.z(0), 96, 48, on=[crate])
        d.cover('low', d.x(2), d.y(2) + 48, d.z(0), 96, 48, on=[crate])
        try:
            document = d.document()
        except ValueError:
            return      # refused, said: also a fair answer
        held = [m['added'] for g in document['groups'] for m in g['members']]
        self.assertEqual(sorted(held), sorted(set(held)), 'a piece is in two groups, which the editor refuses: %s' % document['groups'])

    def test_break_effects_from_map_and_prefab_group_apis(self):
        import prefab_doc
        import prefab_stage
        sc = self.scene.s
        for obj in sc['objects']:
            obj.update(layer='base', sourcePackage=sf.MAP, floors=[])
        sc.update(lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[], exporterVersion=62)
        d = self.doc
        source = sf.source(sf.Library(), 'Breakable crate', [(sf.MAP, 'XComDestructibleActor_3')])
        [crate] = d.at_tile(source, 2, 2, z=d.z(0))
        lamp = d.light(d.x(2), d.y(2), 140, (255, 180, 80), 2, 384)
        d.group([crate, lamp], together=True)
        doc = d.document()
        spec, report = compiler.compile_project(doc, sc)
        self.assertTrue(report['ok'], report)
        native = compiler.native_split(spec)[1]
        self.assertEqual(native['breakEffects'], [dict(parent=crate.split('.')[-1], kind='light',
                                                       target=lamp.split('.')[-1])])
        self.assertTrue(native['lights']['adds'][0]['breakable'])
        # Build a prefab with the same source and stamp its project records under fresh names.
        p = prefab_doc.Prefab('Lamp', (2, 2), sf.kept_sources())
        [prop] = p.copy(source, 96, 96)
        light = p.spot(96, 96, 148, (170, 190, 220), 2, 400, 42)
        p.group([prop, light], together=True)
        snapshot = p.document()
        targets = {piece['actor']: piece['from'] for piece in snapshot['pieces'] if 'from' in piece}
        from unittest.mock import patch
        with patch.object(prefab_stage, 'stock_overrides', return_value=[]):
            stamped, ids = prefab_stage.make_project(snapshot, sc, dict(translation=[0, 2500, 0], grid=[16, 16]),
                                                    targets, OTHER_ID)
        doc.update(added=stamped['added'], groups=stamped['groups'])
        spec, report = compiler.compile_project(doc, sc)
        self.assertTrue(report['ok'], report)
        self.assertEqual(spec['breakEffects'], [dict(parent=ids['added'][prop].split('.')[-1], kind='light',
                                                     target=ids['added'][light].split('.')[-1])])
        code, help_, _ = sf.run_main('api', 'group')
        self.assertEqual(code, 0)
        self.assertEqual(help_['summary'].count('switch off'), 2)
        self.assertEqual(help_['summary'].count('trace shadows'), 2)

    def test_lights_effects_and_groups(self):
        d = self.doc
        light = d.light(10, 20, 300, (255, 200, 150), 1.5, 640)
        record = next(a for a in d.added if a['actor'] == light)
        self.assertEqual((record['template'], record['light']), (dict(kind='point', version=1),
                                                                 dict(color=[255, 200, 150], brightness=1.5, radius=640, falloffExponent=2, enabled=True)))
        fire = d.effect(sf.MAP, 'Emitter_1', 0, 0, 0, deg=45, scale=2)
        sound = d.effect(sf.MAP, 'AmbientSound_3', 0, 0, 0, scale=2, kind='sound')
        fire_r, sound_r = (next(a for a in d.added if a['actor'] == x) for x in (fire, sound))
        self.assertEqual((fire_r['kind'], fire_r['effect'], fire_r['rotation'], fire_r['from']['actor']),
                         ('effect', dict(scale=2), [0, yaw(45), 0], P + 'Emitter_1'))
        self.assertNotIn('effect', sound_r)
        for record in (record, fire_r, sound_r):
            prefabs.check_piece({k: v for k, v in record.items() if k != 'id'}, record['actor'])
        group = d.group([fire, light], locked=False, together=False, extra=[dict(building='b-1')])
        g = next(x for x in d.groups if x['id'] == group)
        self.assertEqual(g['members'], sorted([{'added': fire}, {'added': light}, {'building': 'b-1'}], key=lambda m: json.dumps(m, sort_keys=True)))
        self.assertEqual((g['locked'], g['breakTogether']), (False, False))


class AsItsMapHasIt(unittest.TestCase):
    def setUp(self):
        self.scene = game_scene.Scene(sf.scene_data())
        self.doc = Doc(base(), self.scene, sf.kept_sources())

    def record(self, actor):
        return next(a for a in self.doc.added if a['actor'] == actor)

    def test_a_copy_where_its_map_has_it_moved_any_amount(self):
        # (CrateA: its map's XComLevelActor_7 at (10, 20, 0), turned an eighth)
        [actor] = self.doc.like('CrateA', dx=96 * 3, dy=-96 * 2, dz=1.5, tag='crate as its map has it')
        record = self.record(actor)
        self.assertEqual((record['location'], record['rotation']), ([10 + 288, 20 - 192, 1.5], [0, 8192, 0]))
        self.assertEqual(self.doc.tags[actor], 'crate as its map has it')
        # a move between tiles stays between them
        [actor] = self.doc.like('CrateA', dx=33.25)
        self.assertEqual(self.record(actor)['location'][0], 43.25)
        # an assembly keeps its parts and its link, as piece does: the body where its map has it, the door beside it
        body, door, glass = (self.record(a) for a in self.doc.like('SedanA', dy=96))
        z = sf.ORIGIN[2]
        self.assertEqual((body['location'], body['rotation'][1]), ([1000, 3096, z], 16384))
        self.assertEqual((door['location'], door['rotation'][1]), ([1000, 3156, z + 10], 16384 + 8192))
        self.assertTrue(body['prefab'] and body['prefab'] == door['prefab'] == glass['prefab'])
        self.assertEqual(body['partner'], glass['actor'])

    def test_a_tilted_piece_keeps_its_tilt(self):
        sources = sf.kept_sources()
        tilted = dict(sources.get('CrateA'), name='tilted')
        tilted['parts'] = [dict(tilted['parts'][0], rot=[1820, 4000, -910])]
        sources.kept['sources']['tilted'] = tilted
        d = Doc(base(), self.scene, sources)
        [actor] = d.like('tilted', dz=64)
        record = next(a for a in d.added if a['actor'] == actor)
        self.assertEqual(record['rotation'], [1820, 4000, -910])


SPAWNS = [dict(actor=P + 'XComAlienPod_Abduction_0', actorClass='XComAlienPod_Abduction', kind='pod', location=[100.0, 2600.0, 1.0],
               rotation=[0, 33400, 0], listed=True, values={}, links=[], uses=[], referencedBy=[], other=[]),
          dict(actor=P + 'XComMeldContainerSpawnPoint_0', actorClass='XComMeldContainerSpawnPoint', kind='meld',
               location=[300.0, 2700.0, 1.0], rotation=[0, 0, 32], listed=True, values={}, links=[], uses=[], referencedBy=[], other=[]),
          dict(actor=P + 'XComNoSpawnVolume_0', actorClass='XComNoSpawnVolume', kind='noSpawn', location=[0, 0, 0], rotation=[0, 0, 0],
               listed=True, box=dict(min=[-200, 2500, -32], max=[0, 2700, 200]), values={}, links=[], uses=[], referencedBy=[], other=[])]


def spawn_scene():
    """The made-up export with an alien pod, a Meld point and a no-spawn volume, and what the compiler reads of it."""
    data = sf.scene_data()
    data.update(spawns=copy.deepcopy(SPAWNS), lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[],
                exporterVersion=59)
    return game_scene.Scene(data)


class TheBasesOwn(unittest.TestCase):
    """The base map's own spawn points: listed with what the project does to them, and moved as the editor's own move
    writes them, a clear's deletion becoming the move."""

    def setUp(self):
        self.scene = spawn_scene()
        cleared = [dict(target=dict(package=sf.MAP, level='base', actor=P + 'XComAlienPod_Abduction_0'), deleted=True),
                   dict(target=dict(package=sf.MAP, level='base', actor=P + 'XComLevelActor_2'), deleted=True)]
        self.doc = Doc(base(overrides=cleared), self.scene, sf.kept_sources())

    def test_the_spawn_points_and_what_the_project_does_to_them(self):
        rows = {r['actor']: r for r in self.doc.spawns()}
        self.assertEqual(rows['XComAlienPod_Abduction_0'], dict(actor='XComAlienPod_Abduction_0', kind='pod', at=[100.0, 2600.0, 1.0],
                                                                 state='deleted', now=None, tile=[12.54, 2.58]))
        self.assertEqual((rows['XComMeldContainerSpawnPoint_0']['state'], rows['XComNoSpawnVolume_0']['at']), ('kept', [-100.0, 2600.0, 84.0]))
        self.assertEqual([r['actor'] for r in self.doc.spawns('pod')], ['XComAlienPod_Abduction_0'])
        self.assertEqual(len(self.doc.spawns(('pod', 'meld'))), 2)

    def test_a_deleted_pod_moved_as_the_editor_moves_it(self):
        d = self.doc
        record = d.move_base('XComAlienPod_Abduction_0', d.x(5) + 47.5, d.y(6) + 47.25, 28)
        # the page's own record of a moved spawn point: its target as the clear wrote it, a whole pose, nothing else
        self.assertEqual(record, dict(target=dict(package=sf.MAP, level='base', actor=P + 'XComAlienPod_Abduction_0'),
                                      location=[d.x(5) + 47.5, d.y(6) + 47.25, 28.0], rotation=[0, 33400, 0]))
        self.assertEqual(sum(1 for o in d.d['overrides'] if o['target']['actor'].endswith('Pod_Abduction_0')), 1)
        moved = next(r for r in d.spawns() if r['actor'] == 'XComAlienPod_Abduction_0')
        self.assertEqual((moved['state'], moved['tile']), ('moved', [5.49, 6.49]))
        # a kept one moved and turned: a new record, its turn within half a turn of the map's own, as the page keeps it
        meld = d.move_base('XComMeldContainerSpawnPoint_0', d.x(7), d.y(7), 1, deg=-90)
        self.assertEqual(meld['rotation'], [0, -16384, 32])
        # a spawn point's values stay with its move; a deletion does not
        d.d['overrides'].append(dict(target=dict(package=sf.MAP, level='base', actor=P + 'XComMeldContainerSpawnPoint_0'),
                                     spawn=dict(difficulty='Hard')))
        with self.assertRaises(ValueError):            # (two records of one actor: the editor keeps one)
            d.move_base('XComMeldContainerSpawnPoint_0', 0, 0, 0)
        d.d['overrides'].pop()
        d.d['overrides'][-1]['spawn'] = dict(difficulty='Hard')
        self.assertEqual(d.move_base('XComMeldContainerSpawnPoint_0', d.x(8), d.y(7), 1)['spawn'], dict(difficulty='Hard'))
        # the base's own piece moves too
        self.assertEqual(d.move_base('XComLevelActor_2', 10, 20, 30)['location'], [10.0, 20.0, 30.0])
        for bad in ('XComNoSpawnVolume_0', 'NoSuchActor_9'):
            with self.assertRaises(ValueError, msg=bad):
                d.move_base(bad, 0, 0, 0)

    def test_the_server_and_the_compiler_take_the_moves(self):
        d = self.doc
        d.move_base('XComAlienPod_Abduction_0', d.x(5) + 47, d.y(6) + 47, 28)
        d.move_base('XComMeldContainerSpawnPoint_0', d.x(7) + 47, d.y(9) + 47, 1)
        document = d.document()
        projects.validate(dict(document, revision=3), ID)
        spec, report = compiler.compile_project(document, self.scene.s, [], None, [])
        self.assertEqual(report['errors'], [])
        self.assertEqual(report['counts']['spawns'], dict(moved=2, valued=0, added=0, deleted=0))
        import map_runs
        self.assertIn('the base\'s spawn points: 2 moved', map_runs.count_words(report['counts']))


def car_scene():
    """spawn_scene's export with a car of the map (its body, which names its glass, a door, one prefab instance), a
    plain crate past the grid and an effect, each of the base level of the map's own package."""
    scene = spawn_scene()
    z = sf.ORIGIN[2]
    own = dict(sourcePackage=sf.MAP, layer='base')
    scene.s['objects'] += [
        sf.placed('XComDestructibleActor_20', '10', 'XComDestructibleActor', (1000, 3000, z), prefab='PrefabInstance_4',
                  partner=P + 'XComFracLevelActor_22', **own),
        sf.placed('XComDestructibleActor_21', '10', 'XComDestructibleActor', (1000, 3060, z + 10), prefab='PrefabInstance_4', **own),
        sf.placed('XComFracLevelActor_22', '10', 'XComFracLevelActor', (1000, 3000, z + 40), prefab='PrefabInstance_4', **own),
        sf.placed('XComLevelActor_80', '10', 'XComLevelActor', (-3000, 2600, z), **own)]
    scene.s['effects'] = [dict(actor=P + 'Emitter_5', actorClass='Emitter', template='FX.P_Steam', location=[200.0, 2700.0, 10.0],
                               rotation=[0, 0, 0], can=dict(move=True, copy=True, delete=True), **own)]
    return game_scene.Scene(scene.s)


class TheBasesOwnDeleted(unittest.TestCase):
    """A base map's own piece, effect or spawn point deleted as the editor deletes it: {target, deleted: true} alone, a
    car with all its parts, a move undone; the server and the compiler take it, and `scene left` has it gone."""

    def setUp(self):
        self.scene = car_scene()
        cleared = [dict(target=dict(package=sf.MAP, level='base', actor=P + 'XComAlienPod_Abduction_0'), deleted=True)]
        self.doc = Doc(base(overrides=cleared), self.scene, sf.kept_sources())

    def records(self, actor):
        return [o for o in self.doc.d['overrides'] if o['target']['actor'] == P + actor]

    def test_restore_one_piece_leaves_nearby_deletions(self):
        d = self.doc
        d.delete_base('XComLevelActor_80')
        self.assertEqual(len(d.restore_base('XComLevelActor_80')), 1)
        self.assertEqual(d.restore_base('XComLevelActor_80'), [])
        self.assertEqual(self.records('XComLevelActor_80'), [])
        self.assertEqual(len(self.records('XComAlienPod_Abduction_0')), 1)

    def test_a_piece_an_effect_and_a_spawn_point(self):
        d = self.doc
        self.assertEqual(d.delete_base('XComLevelActor_80'), [dict(target=dict(package=sf.MAP, level='base', actor=P + 'XComLevelActor_80'),
                                                                   deleted=True)])
        d.delete_base('Emitter_5')
        d.delete_base('XComMeldContainerSpawnPoint_0')
        # (a thing the clear deleted already keeps its one record)
        d.delete_base('XComAlienPod_Abduction_0')
        for actor in ('XComLevelActor_80', 'Emitter_5', 'XComMeldContainerSpawnPoint_0', 'XComAlienPod_Abduction_0'):
            self.assertEqual([set(o) for o in self.records(actor)], [{'target', 'deleted'}], actor)
        # a moved piece deleted: its move goes, its target stays as the project wrote it
        d.move_base('XComLevelActor_2', 10, 20, 30)
        [record] = d.delete_base('XComLevelActor_2')
        self.assertEqual((record, self.records('XComLevelActor_2')), (dict(target=dict(package=sf.MAP, level='base', actor=P + 'XComLevelActor_2'),
                                                                               deleted=True), [record]))
        with self.assertRaises(ValueError):
            d.delete_base('NoSuchActor_9')

    def test_a_cars_core_takes_the_whole_car_and_a_door_goes_alone(self):
        got = self.doc.delete_base('XComFracLevelActor_22')         # the glass: the car's core
        self.assertEqual(sorted(r['target']['actor'] for r in got),
                         [P + 'XComDestructibleActor_20', P + 'XComDestructibleActor_21', P + 'XComFracLevelActor_22'])
        doc = Doc(base(), self.scene, sf.kept_sources())
        self.assertEqual([r['target']['actor'] for r in doc.delete_base('XComDestructibleActor_21')], [P + 'XComDestructibleActor_21'])

    def test_the_server_the_compiler_and_scene_left_take_it(self):
        import scene_study
        d = self.doc
        d.delete_base('XComLevelActor_80')
        d.delete_base('XComDestructibleActor_20')
        d.delete_base('Emitter_5')
        document = d.document()
        projects.validate(dict(document, revision=3), ID)
        spec, report = compiler.compile_project(document, self.scene.s, [], None, [])
        self.assertEqual(report['errors'], [])
        self.assertEqual(report['counts']['deleted'], 4)          # the crate and the car's three parts
        self.assertEqual((report['counts']['effects'] or {}).get('deleted'), 1)
        left = scene_study.left_of(self.scene, document)
        kept = {r['actor'] for r in left['pieces'] + left['effects']}
        self.assertFalse(kept & {'XComLevelActor_80', 'XComDestructibleActor_20', 'XComDestructibleActor_21', 'Emitter_5'}, kept)
        self.assertIn('XComLevelActor_2', kept)


class Documents(unittest.TestCase):
    def setUp(self):
        self.scene = game_scene.Scene(sf.scene_data())

    def lay(self, d):
        """A small layout, made in steps so two documents' calls can be interleaved."""
        made = {}

        def crate(): made['crate'] = d.at_tile('CrateA', 2, 3, z=d.z(0), deg=90)
        def sedan(): made['sedan'] = d.piece('SedanA', d.x(8), d.y(8), d.z(0), deg=15)
        def block(): d.cover('low', d.x(2), d.y(3), d.z(0), 96, 96, on=made['crate'])
        def light(): d.light(0, 0, 200, (255, 255, 255), 1, 512)
        def wall(): d.wall(d.sources.get('look:wall:Warehouse Brick'), d.x(0), d.y(0), d.z(0), 0, 384)
        def group(): d.group(made['sedan'][:2])
        return [crate, sedan, block, light, wall, group]

    def made(self, project_id=ID, **more):
        d = Doc(base(project_id, **more), self.scene, sf.kept_sources())
        for step in self.lay(d): step()
        return d.document()

    def test_the_same_document_from_run_to_run(self):
        first, second = self.made(), self.made()
        self.assertEqual(first, second)
        self.assertEqual(first['nextSerial'], 7)      # a crate, a car of three, a block, a light, a wall
        # actor names go on from the project's own counter
        later = self.made(nextSerial=40)
        self.assertEqual(min(int(a['actor'].rsplit('_copy', 1)[1]) for a in later['added']), 41)

    def test_two_documents_in_one_process_never_change_each_other(self):
        alone = [self.made(ID), self.made(OTHER_ID)]
        a = Doc(base(ID), self.scene, sf.kept_sources())
        b = Doc(base(OTHER_ID), self.scene, sf.kept_sources())
        for step_a, step_b in zip(self.lay(a), self.lay(b)):
            step_b()
            step_a()
        self.assertEqual([a.document(), b.document()], alone)
        ids_a = {r['id'] for r in alone[0]['added']} | {g['id'] for g in alone[0]['groups']}
        ids_b = {r['id'] for r in alone[1]['added']} | {g['id'] for g in alone[1]['groups']}
        self.assertFalse(ids_a & ids_b)

    def test_fog_and_colour_members_over_what_the_document_has(self):
        given = base(atmosphere=dict(fog=dict(FogDensity=0.05, FogHeight=300)))
        d = Doc(given, self.scene, sf.kept_sources())
        self.assertEqual(d.fog(FogDensity=0.03, StartDistance=290, LightInscatteringColor=[0.6, 0.5, 0.45, 1]),
                         dict(FogDensity=0.03, FogHeight=300, StartDistance=290, LightInscatteringColor=[0.6, 0.5, 0.45, 1]))
        d.colour(Scene_Desaturation=0.2)
        document = d.document()
        self.assertEqual(document['atmosphere']['postProcess'], dict(Scene_Desaturation=0.2))
        self.assertEqual(document['atmosphere']['fog']['FogHeight'], 300)
        self.assertEqual(given['atmosphere'], dict(fog=dict(FogDensity=0.05, FogHeight=300)))      # the base is not changed
        projects.validate(dict(document, revision=3), ID)
        # a member given as None is the map's own again; nothing left is no record
        d.fog(FogDensity=None, FogHeight=None, StartDistance=None, LightInscatteringColor=None)
        d.colour(Scene_Desaturation=None)
        self.assertNotIn('atmosphere', d.document())

    def test_the_document(self):
        given = base(added=[dict(id='kept-1', actor=P + 'Kept_copy1', location=[0, 0, 0])], groups=[dict(id='zz', members=[])])
        before = copy.deepcopy(given)
        d = Doc(given, self.scene, sf.kept_sources())
        for step in self.lay(d): step()
        d.set('landingZones', [dict(id='a', box=[0, 0, 0, 1, 1, 1])])
        d.look_at(12, 15)
        document = d.document()
        self.assertEqual(given, before)         # the base is never changed
        for key in map_doc.SERVER_KEYS:
            self.assertNotIn(key, document)
        actors = [a['actor'] for a in document['added']]
        self.assertEqual(actors, sorted(actors))
        self.assertIn(P + 'Kept_copy1', actors)
        self.assertEqual([g['id'] for g in document['groups']], sorted(g['id'] for g in document['groups']))
        self.assertEqual(document['nextSerial'], d.serial)
        self.assertEqual(document['landingZones'], [dict(id='a', box=[0, 0, 0, 1, 1, 1])])
        tx, ty = d.x(12), d.y(15)
        self.assertEqual(document['view'], dict(camera=[tx - 4200 * 0.6, 3000, ty - 4200 * 0.8], target=[tx, 0, ty]))
        # asked again, the same document: the block's group is made once
        self.assertEqual(len(d.document()['groups']), len(document['groups']))
        # and the server takes it
        projects.validate(dict(document, revision=3), ID)


if __name__ == '__main__':
    unittest.main()
