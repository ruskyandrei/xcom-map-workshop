"""The compiler and game materials named on a made piece's zones (zone_edits.py; the asset library plan, 11.1 and 11.2
as its sections 35, 39 and 41 correct them): a zone's material goes on its look's slots on the copy (`materialSlots`),
a fracturing piece's destroyed entry the material's twin or none, the zone mapped by its own mapping, the piece's or
the material's repeat; a material the fitness rule refuses, one it does not know, one no map holds and every one of a
cache with no index are left off with a warning, the record kept; a malformed zone leaves the piece out."""
import copy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
import compiler  # noqa: E402
from editor_fixtures import codes, document, made, refused, scene, warned  # noqa: E402

BRICK, GRASS, DADO, CHUNK = ('Brick.Materials.Brick_Brown', 'GroundCemetery.Materials.Grass_GreenYellow',
                             'TestKit.Materials.BlueDado', 'FX_Destruction.Generic_Chunk')
TWIN = BRICK + '_Destroyed'
WALL = dict(kind='fracWall', version=5, wall=dict(free=1, x0=0.0, x1=384.0, y0=-8.0, y1=8.0, z0=-16.0, z1=384.0,
                                                  tall='repeat', openings=[], seed=2))
SLAB = dict(kind='fracSlab', version=4, slab=dict(free=1, x0=0.0, x1=192.0, y0=0.0, y1=192.0, z0=0.0, z1=2.0,
                                                  holes=[], seed=4, look='floor'))
BLOCK = dict(kind='ground', version=5, ground=dict(free=1, shape='block', x0=0.0, x1=192.0, y0=0.0, y1=96.0, z0=0.0,
                                                   z1=64.0))


def entry(path, usage=('bUsedWithStaticLighting',), tiling='tiles', repeat=(192.0, 192.0), twin=None, fracturing='measured'):
    """A material index entry as material_fit reads it (made up)."""
    return dict(path=path, name=path.split('.')[-1], cls='MaterialInstanceConstant', root='Test.Root', chain=[path, 'Test.Root'],
                rootHeld=True, holders=[dict(package='TestMap', bytes=1000, objects=3)], differing=[], usage=list(usage),
                blend='BLEND_Opaque', twoSided=False, lighting='MLM_Phong', permutation='none', paint=None, twin=twin,
                restrictions=[], shader=dict(match='exact', factories={'FLocalVertexFactory': 3}),
                uses=dict(plain=2, fracturing=1, debris=0, instanced=0),
                support=dict(plain=dict(status='measured', reason='drawn so'), fracturing=dict(status=fracturing, reason='drawn so')),
                tiling=dict(kind=tiling, why=''), repeat=dict(u=repeat[0], v=repeat[1], spread=[1, 1], uses=3, source='uses'))


def table(**more):
    entries = {BRICK: entry(BRICK, twin=TWIN), TWIN: entry(TWIN), GRASS: entry(GRASS, repeat=(384.0, 384.0)),
               DADO: entry(DADO, tiling='bands'), CHUNK: entry(CHUNK, usage=())}
    entries.update(more)
    return dict(version=1, indexed=True, stale=False, install='lwr', notes=[], entries=entries,
                twins={p: e['twin'] for p, e in entries.items() if e and e.get('twin')})


def zone(path, mapping=None):
    return dict(material=dict(game=path), **({'mapping': mapping} if mapping else {}))


def wall(**numbers):
    return dict(WALL, wall=dict(WALL['wall'], **numbers))


def compile_with(added, materials=None):
    return compiler.compile_project(document((), added, schemaVersion=24), scene(), materials=materials or table())


def native_made(spec):
    _, native = compiler.native_split(spec)
    return [c for c in native['copies'] if c.get('generated')]


def rows(report):
    return [(r['actor'], r['zone'], r['material'], r['status']) for r in report.get('namedMaterials') or []]


class ZoneTests(unittest.TestCase):
    def test_a_face_surface_goes_on_its_slots_with_its_twin(self):
        spec, report = compile_with([made(wall(sides=dict(A=dict(surface=zone(BRICK)))))])
        self.assertTrue(report['ok'], refused(report))
        (c,) = native_made(spec)
        self.assertEqual(c['materialSlots'], [dict(slot=0, material=dict(path=BRICK), destroyed=dict(path=TWIN)),
                                              dict(slot=1, material=dict(path=BRICK), destroyed=dict(path=TWIN))])
        # (its shape reads the face's base alone; a tiling material is mapped to the world at its repeat, by slot)
        self.assertNotIn('sides', c['generated']['wall'])
        self.assertEqual(c['generated']['wall']['slotMapping'],
                         [dict(face='A', slots=[0, 1], surface=dict(mode='size', u=192.0, v=192.0, world=True))])
        self.assertIn('faces', c['generated']['wall']['mappingOrigin'])
        self.assertEqual(rows(report), [('XComFracLevelActor_11_copy1', 'A.surface', BRICK, 'named')])

    def test_a_band_apart_and_a_material_with_no_twin(self):
        dado = dict(mode='size', modeV='fit', u=192.0, v=192.0, world=True)
        spec, report = compile_with([made(wall(sides=dict(B=dict(surface=zone(GRASS), band=zone(DADO, dado)))))])
        (c,) = native_made(spec)
        self.assertEqual(c['materialSlots'], [dict(slot=2, material=dict(path=DADO), destroyed=None),
                                              dict(slot=3, material=dict(path=GRASS), destroyed=None)])
        maps = {m['slots'][0]: m['surface'] for m in c['generated']['wall']['slotMapping']}
        self.assertEqual(maps, {3: dict(mode='size', u=384.0, v=384.0, world=True), 2: dado})

    def test_the_trim_keeps_its_strips_mapping(self):
        spec, report = compile_with([made(wall(materials=dict(trim=zone(BRICK))))])
        (c,) = native_made(spec)
        self.assertEqual([r['slot'] for r in c['materialSlots']], [4])
        self.assertNotIn('slotMapping', c['generated']['wall'])

    def test_the_inside_goes_on_the_interior_slot_at_its_materials_repeat(self):
        # (the faces a break shows: the look's interior slot, lit as the game's walls' are there, F-830; mapped by the
        # material's own repeat, each face by its own plane, KB-153's fix: grass's 384)
        spec, report = compile_with([made(wall(materials=dict(inside=zone(GRASS))))])
        self.assertTrue(report['ok'], refused(report))
        (c,) = native_made(spec)
        self.assertEqual(c['materialSlots'], [dict(slot=5, material=dict(path=GRASS), destroyed=None)])
        self.assertNotIn('slotMapping', c['generated']['wall'])
        self.assertEqual(c['generated']['wall']['insideMapping'], dict(mode='size', u=384.0, v=384.0))
        self.assertEqual(rows(report), [('XComFracLevelActor_11_copy1', 'inside', GRASS, 'named')])
        self.assertEqual(report['namedMaterials'][0]['mapping'], 'material')
        self.assertNotIn('zone-not-offered', warned(report))
        # (a material in bands: its uses' repeat each way, as one that tiles; a record's own is not taken)
        spec, _ = compile_with([made(wall(materials=dict(inside=zone(DADO)), insideMapping=dict(mode='size', u=1, v=1)))])
        (c,) = native_made(spec)
        self.assertEqual(c['generated']['wall']['insideMapping'], dict(mode='size', u=192.0, v=192.0))
        # (a wall naming no inside material: its look's own mapping there, none written)
        spec, _ = compile_with([made(wall(insideMapping=dict(mode='size', u=1, v=1)))])
        self.assertNotIn('insideMapping', native_made(spec)[0]['generated']['wall'])

    def test_the_pages_answer_carries_the_inside_mapping(self):
        import zone_edits
        answer = zone_edits.page_answer(wall(materials=dict(inside=zone(BRICK))), table())
        self.assertEqual(answer['insideMapping'], dict(mode='size', u=192.0, v=192.0))
        self.assertNotIn('slotMapping', answer)

    def test_refused_unknown_and_missing_materials_are_left_off(self):
        unknown = entry('Odd.Materials.Unread', usage=())
        unknown['usage'] = None
        unknown['support']['fracturing'] = dict(status='unknown', reason='its root in no map read')
        t = table(**{'Odd.Materials.Unread': unknown})
        record = made(wall(sides=dict(A=dict(surface=zone(CHUNK)), B=dict(surface=zone('Odd.Materials.Unread'))),
                           materials=dict(trim=zone('Nobody.Holds.This'))))
        before = copy.deepcopy(record)
        spec, report = compile_with([record], t)
        self.assertTrue(report['ok'], refused(report))
        self.assertEqual(record, before)
        (c,) = native_made(spec)
        self.assertNotIn('materialSlots', c)
        self.assertEqual({r['status'] for r in report['namedMaterials']}, {'refused', 'unknown', 'missing'})
        self.assertTrue({'material-refused', 'material-unknown', 'material-missing'} <= set(warned(report)))
        self.assertIn('bUsedWithStaticLighting', next(w['message'] for w in report['warnings'] if w['code'] == 'material-refused'))

    def test_no_index_leaves_every_one_off_and_says_what_makes_it(self):
        t = dict(version=1, indexed=False, entries={}, twins={},
                 notes=[dict(code='materials-not-scanned', words='Cache everything makes the index')])
        spec, report = compile_with([made(wall(sides=dict(A=dict(surface=zone(BRICK)))))], t)
        self.assertTrue(report['ok'], refused(report))
        self.assertNotIn('materialSlots', native_made(spec)[0])
        self.assertIn('materials-not-scanned', warned(report))

    def test_reserved_zones_and_an_uncaptured_material_are_left_with_their_reason(self):
        # (a material from pictures a compile was given no assets for: left to the look, saying what to do)
        record = made(wall(sides=dict(A=dict(surface=dict(material=dict(asset='blue-tile', revision=2)))),
                           materials=dict(caps=zone(BRICK))))
        spec, report = compile_with([record])
        self.assertTrue(report['ok'], refused(report))
        self.assertIn('custom-material-missing', warned(report))
        self.assertIn('zone-not-offered', warned(report))
        self.assertNotIn('materialSlots', native_made(spec)[0])
        words = next(w['message'] for w in report['warnings'] if w['code'] == 'custom-material-missing')
        self.assertIn('blue-tile', words)
        self.assertIn('--assets', words)

    def test_a_malformed_zone_leaves_the_piece_out(self):
        _, report = compile_with([made(wall(materials=dict(trim=zone(BRICK, dict(mode='fit', u=1, v=1)))))])
        self.assertIn('malformed', codes(report))
        _, report = compile_with([made(dict(WALL, version=3, wall=dict(WALL['wall'], materials=dict(trim=zone(BRICK)))))])
        self.assertIn('malformed', codes(report))

    def test_a_slab_and_a_ground_shape(self):
        spec, report = compile_with([made(dict(SLAB, slab=dict(SLAB['slab'], materials=dict(top=zone(GRASS)))), serial=2, at=(0, 1212, 0)),
                                     made(dict(BLOCK, ground=dict(BLOCK['ground'], materials=dict(top=zone(BRICK)))),
                                          name='XComLevelActor_1', serial=3, at=(0, 2400, 0))])
        self.assertTrue(report['ok'], refused(report))
        slab, block = native_made(spec)
        self.assertEqual(slab['materialSlots'], [dict(slot=0, material=dict(path=GRASS), destroyed=None)])
        self.assertEqual(slab['generated']['slab']['mapping']['surfaces']['top'], dict(mode='size', u=384.0, v=384.0, world=True))
        # (a plain piece has no destroyed materials; its one zone takes its top and its sides)
        self.assertEqual(block['materialSlots'], [dict(slot=0, material=dict(path=BRICK))])
        self.assertEqual(set(block['generated']['ground']['mapping']['surfaces']), {'top', 'sides'})

    def test_a_shared_slot_shows_on_both_and_a_clash_is_warned(self):
        spec, report = compile_with([made(wall(sides=dict(B='A', A=dict(surface=zone(BRICK)))))])
        self.assertIn('zone-shared', [n['code'] for n in report['notes']])
        spec, report = compile_with([made(wall(sides=dict(A=dict(surface=zone(BRICK)), B=dict(base='A', surface=zone(GRASS)))))])
        self.assertIn('zone-shares-slot', warned(report))
        self.assertEqual([r['material']['path'] for r in native_made(spec)[0]['materialSlots']], [BRICK, BRICK])

    def test_a_band_on_a_face_of_one_slot_takes_nothing(self):
        bar_one = wall(z1=176.0)            # (one storey of the Bar's look: still two face slots, the upper empty)
        spec, report = compile_with([made(bar_one)])
        self.assertTrue(report['ok'])

    def test_the_pages_answer_is_the_builds_lowering(self):
        import zone_edits
        g = wall(sides=dict(A=dict(surface=zone(BRICK)), B=dict(base='A', band=zone(DADO))), materials=dict(trim=zone(CHUNK)))
        answer = zone_edits.page_answer(g, table())
        self.assertEqual(answer['slots'], [dict(slot=0, path=BRICK), dict(slot=1, path=BRICK)])
        self.assertEqual([(r['zone'], r['status']) for r in answer['rows']],
                         [('A.surface', 'named'), ('B.band', 'lost'), ('trim', 'refused')])
        self.assertEqual(answer['slotMapping'], [dict(face='A', slots=[0, 1], surface=dict(mode='size', u=192.0, v=192.0, world=True))])
        # (each mapped face zone's heights, the Build's own: where the page stands its texture handles, KB-142)
        import frac_wall
        resolved = zone_edits.looks.resolved(dict(kind='fracWall', version=0, wall=zone_edits.made_materials.stripped(g)['wall']))['wall']
        self.assertEqual(answer['zoneHeights'], [dict(face='A', slots=[0, 1], heights=list(frac_wall.zone_heights(resolved, 'A', [0, 1])))])
        bottom, top = answer['zoneHeights'][0]['heights']
        self.assertTrue(-16.0 <= bottom < top <= 384.0, (bottom, top))
        # (the compile of the same piece puts the same slots on its copy)
        spec, _ = compile_with([made(g)])
        self.assertEqual([r['slot'] for r in native_made(spec)[0]['materialSlots']], [0, 1])
        slab = dict(SLAB, slab=dict(SLAB['slab'], materials=dict(top=zone(GRASS))))
        self.assertEqual(zone_edits.page_answer(slab, table())['surfaces'], dict(top=dict(mode='size', u=384.0, v=384.0, world=True)))
        with self.assertRaises(ValueError):
            zone_edits.page_answer(dict(WALL, version=3, wall=dict(WALL['wall'], materials=dict(trim=zone(BRICK)))), table())

    def test_a_piece_naming_nothing_compiles_as_before(self):
        a, _ = compiler.compile_project(document((), [made(WALL)], schemaVersion=24), scene())
        b, _ = compile_with([made(WALL)])
        self.assertEqual(a, b)
        self.assertNotIn('namedMaterials', compile_with([made(WALL)])[1])


class FaceTrims(unittest.TestCase):
    """A face's trims apart from what it shows (stage M3b): the record's `trims` in its sides entry, the Build's numbers'
    `trims` in the one spelling, what None does said, a face of trims alone warned; a face's trims named alone."""

    def test_trims_go_to_the_builds_numbers_in_one_spelling(self):
        spec, report = compile_with([made(wall(sides=dict(A=dict(trims='none'), B=dict(base='A', trims='B'))))])
        self.assertTrue(report['ok'], refused(report))
        (c,) = native_made(spec)
        self.assertEqual(c['generated']['wall']['trims'], dict(A='none', B='B'))
        self.assertEqual(c['generated']['wall']['sides'], dict(B='A'))
        note = next(n for n in report['notes'] if n['code'] == 'trims-none')
        self.assertIn("face A has no trims", note['message'])
        self.assertIn('4 in from', note['message'])
        self.assertNotIn('namedMaterials', report)

    def test_a_faces_trims_named_alone_go_on_its_trims_slots(self):
        spec, report = compile_with([made(wall(sides=dict(A=dict(trim=zone(BRICK)), B=dict(trims='none'))))])
        self.assertTrue(report['ok'], refused(report))
        (c,) = native_made(spec)
        # (the Bar's look draws both faces' trims and the caps in slot 4: face B has none now, the caps share it)
        self.assertEqual(c['materialSlots'], [dict(slot=4, material=dict(path=BRICK), destroyed=dict(path=TWIN))])
        row = next(r for r in report['namedMaterials'] if r['zone'] == 'A.trim')
        self.assertEqual((row['status'], row['mapping'], row.get('shared')), ('named', 'look', ['caps']))
        self.assertNotIn('slotMapping', c['generated']['wall'])
        # (named on both faces' shared slot with another material: the second is warned, as any clash)
        spec, report = compile_with([made(wall(sides=dict(A=dict(trim=zone(BRICK)), B=dict(trim=zone(GRASS)))))])
        self.assertIn('zone-shares-slot', warned(report))

    def test_the_walls_one_trim_reads_as_before(self):
        g = wall(materials=dict(trim=zone(BRICK)))
        spec, report = compile_with([made(g)])
        row = next(r for r in report['namedMaterials'] if r['zone'] == 'trim')
        self.assertEqual((row['slots'], row.get('shared')), ([4], None))

    def test_a_malformed_trims_leaves_the_piece_out(self):
        spec, report = compile_with([made(wall(sides=dict(A=dict(trims='flat'))))])
        self.assertEqual([(e['code'], e.get('zones')) for e in refused(report)], [('malformed', 'face-trims')])

    def test_trims_of_another_look_on_a_wall_of_a_named_look_are_shaped(self):
        # (a wall whose look is named by its mesh is shaped for its storeys and openings by donor_shape, which reads
        # the looks its faces' trims come from as it reads the looks they show)
        crown = dict(mesh='ComKit_Meshes.Walls_ExtCROWN.Wall_ExtCROWN_384A_FRACTURED', measure=1)
        dine = dict(look=dict(mesh='URB_FastFood_FRAC.Meshes.URBFF_WallDine_FRACTURED', measure=1), side='A')
        g = wall(look=crown, z1=390.0, openings=[dict(x0=48.0, x1=144.0, z0=80.0, z1=170.0)], sides=dict(B=dict(trims=dine)))
        spec, report = compile_with([made(g)])
        self.assertTrue(report['ok'], refused(report))
        (c,) = native_made(spec)
        self.assertEqual(c['generated']['wall']['trims'], dict(B=dine))
        self.assertNotIn('look-measured', [n['code'] for n in report['notes']])



class Mapping(unittest.TestCase):
    def test_only_a_walls_faces_are_mapped_by_their_slots(self):
        # (a wall's trims, and the caps and ends a later stage offers, keep the look's own mapping; its inside its
        # material's repeat)
        import made_materials
        import material_fit
        import zone_edits
        fit = material_fit.fitness(entry(BRICK), 'fracturing', 'lwr')
        for zone in ('trim', 'A.trim', 'caps', 'ends'):
            self.assertEqual(zone_edits.mapped('fracWall', zone, made_materials.game_zone(BRICK), fit, {}), ('look', None), zone)
        self.assertEqual(zone_edits.mapped('fracWall', 'inside', made_materials.game_zone(BRICK), fit, {}),
                         ('material', dict(mode='size', u=192.0, v=192.0)))
        # (a material from pictures: its own repeat, a storey's height along an axis it fits once)
        self.assertEqual(zone_edits.inside_mapping(dict(surface=dict(mode='size', modeV='fit', u=128.0, v=1.0))),
                         dict(mode='size', u=128.0, v=192.0))
        # (a game material whose uses give no repeat: a storey's height each way)
        self.assertEqual(zone_edits.inside_mapping(dict(repeat=None)), dict(mode='size', u=192.0, v=192.0))
        for zone in ('A.surface', 'B.band'):
            self.assertEqual(zone_edits.mapped('fracWall', zone, made_materials.game_zone(BRICK), fit, {})[0], 'material', zone)

if __name__ == '__main__':
    unittest.main()
