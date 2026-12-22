"""Pieces the Build makes from numbers, drawn in the editor as the Build makes them (generated.py): a fracturing wall's
mesh file from its numbers, its sections in slot order, its box its solid's; malformed numbers refused; one file for
the same numbers however they are spelt."""
import json
from pathlib import Path
import struct
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import generated  # noqa: E402

DOOR = dict(x0=96, x1=192, z0=-16, z1=160)
CUSTOM = dict(x0=0, x1=384, openings=[DOOR], seed=2)


def gltf(payload):
    """The GLB's JSON document, its header checked."""
    magic, version, length = struct.unpack_from('<III', payload, 0)
    size, kind = struct.unpack_from('<I4s', payload, 12)
    assert (magic, version, length, kind) == (0x46546C67, 2, len(payload), b'JSON')
    return json.loads(payload[20:20 + size])


class FracWall(unittest.TestCase):
    def test_the_mesh_has_six_sections_in_slot_order_and_the_walls_solid_for_its_box(self):
        doc = gltf(generated.Meshes().fracwall(json.dumps(CUSTOM)))
        prims = doc['meshes'][0]['primitives']
        self.assertEqual([p['extras']['materialSlot'] for p in prims], list(range(generated.SLOTS)))
        pos = doc['accessors'][prims[0]['attributes']['POSITION']]
        # the page's axes (x, up, y): the solid 8 in from the tile edges, -16 to 384 up, 12 each side of the line
        self.assertEqual(pos['min'], [8.0, -16.0, -12.0])
        self.assertEqual(pos['max'], [376.0, 384.0, 12.0])
        self.assertIn('TEXCOORD_1', prims[0]['attributes'])
        self.assertIn('COLOR_0', prims[0]['attributes'])

    def test_a_slot_with_nothing_in_it_is_drawn_as_a_triangle_of_no_area(self):
        # a doorway over the whole lower storey of a one-tile wall: the lower storey's face slots hold no faces
        wall = dict(x0=0, x1=96, openings=[dict(x0=0, x1=96, z0=-16, z1=200)], seed=1)
        import frac_wall
        lod = frac_wall.build(wall)['mesh']['lods'][0]
        empty = [s['slot'] for s in lod['sections'] if not s['triangles']]
        self.assertTrue(empty)
        doc = gltf(generated.Meshes().fracwall(json.dumps(wall)))
        prims = doc['meshes'][0]['primitives']
        self.assertEqual([p['extras']['materialSlot'] for p in prims], list(range(generated.SLOTS)))
        for slot in empty:
            self.assertEqual(doc['accessors'][prims[slot]['indices']]['count'], 3)

    def test_the_same_numbers_are_one_file_however_they_are_spelt(self):
        meshes = generated.Meshes()
        a = meshes.fracwall(json.dumps(CUSTOM))
        b = meshes.fracwall(json.dumps(dict(seed=2, openings=[{k: float(v) for k, v in DOOR.items()}], x1=384.0, x0=0.0)))
        self.assertIs(a, b)
        self.assertNotEqual(a, meshes.fracwall(json.dumps(dict(CUSTOM, seed=3))))

    def test_the_cache_keeps_the_last_ones(self):
        meshes = generated.Meshes(size=2)
        for seed in (1, 2, 3):
            meshes.fracwall(json.dumps(dict(x0=0, x1=96, seed=seed)))
        self.assertEqual(len(meshes.kept), 2)

    def test_a_mesh_slow_to_make_is_not_pushed_out_by_quick_ones(self):
        # (a project's long made shapes, half a minute each, were made again at every opening: its other made pieces
        # had pushed them out of the last CACHE_SIZE)
        meshes = generated.Meshes(size=2, slow=0.0)
        slow = meshes.fracwall(json.dumps(dict(x0=0, x1=96, seed=1)))
        meshes.slow = 3600.0
        for seed in (2, 3, 4):
            meshes.fracwall(json.dumps(dict(x0=0, x1=96, seed=seed)))
        self.assertEqual((len(meshes.kept), len(meshes.slow_kept)), (2, 1))
        self.assertIs(meshes.fracwall(json.dumps(dict(x0=0, x1=96, seed=1))), slow)

    def test_the_slow_meshes_kept_are_the_last_used_within_their_bytes(self):
        meshes = generated.Meshes(slow=0.0)
        first = meshes.fracwall(json.dumps(dict(x0=0, x1=96, seed=1)))
        meshes.slow_bytes = len(first) * 2 + 16
        second = meshes.fracwall(json.dumps(dict(x0=0, x1=96, seed=2)))
        self.assertIs(meshes.fracwall(json.dumps(dict(x0=0, x1=96, seed=1))), first)      # (used again: now the last)
        meshes.fracwall(json.dumps(dict(x0=0, x1=96, seed=3)))
        self.assertEqual(len(meshes.slow_kept), 2)
        self.assertIs(meshes.fracwall(json.dumps(dict(x0=0, x1=96, seed=1))), first)
        self.assertIsNot(meshes.fracwall(json.dumps(dict(x0=0, x1=96, seed=2))), second)   # (made again: it had gone)
        meshes.slow_bytes = 1
        meshes.fracwall(json.dumps(dict(x0=0, x1=96, seed=4)))
        self.assertEqual(len(meshes.slow_kept), 1)                                         # (one stays, whatever its size)

    def test_malformed_numbers_are_refused(self):
        for text in ('not json', '[]', json.dumps(dict(x0=0)), json.dumps(dict(x0=0, x1=39)),
                     json.dumps(dict(x0=0, x1=generated.MAX_LENGTH + 1)), json.dumps(dict(x0=0, x1=96, seed=1.5)),
                     json.dumps(dict(x0=0, x1=96, openings=[dict(x0=80, x1=120, z0=0, z1=10)])),
                     json.dumps(dict(x0=0, x1=96, openings=[dict(x0=0, x1=10, z0=0, z1=10)] * (generated.MAX_OPENINGS + 1))),
                     json.dumps(dict(x0=0, x1=96, storeys=13)), json.dumps(dict(x0=0, x1=96, storeys=True)),
                     json.dumps(dict(x0=0, x1=96, ends=['free'])), json.dumps(dict(x0=0, x1=96, ends=['free', 'mitre'])),
                     json.dumps(dict(x0=0, x1=96, ends=['free', dict(inset=0, lean=1)])),
                     '{"x0": 0, "x1": NaN}'):
            with self.assertRaises(generated.GeneratedError, msg=text):
                generated.Meshes().fracwall(text)

    def test_the_numbers_are_kept_in_one_spelling(self):
        self.assertEqual(generated.wall_numbers(json.dumps(dict(x1=96, x0=0))),
                         dict(x0=0.0, x1=96.0, openings=[], seed=1))
        # (M2) a wall's storeys: 2 is the donor's and left out, 1 kept
        self.assertEqual(generated.wall_numbers(json.dumps(dict(x0=0, x1=96, storeys=2))),
                         dict(x0=0.0, x1=96.0, openings=[], seed=1))
        self.assertEqual(generated.wall_numbers(json.dumps(dict(x0=0, x1=96, storeys=1)))['storeys'], 1)
        # (M4) its look: the default left out, one not listed refused
        self.assertNotIn('look', generated.wall_numbers(json.dumps(dict(x0=0, x1=96, look='bar-inside'))))
        with self.assertRaises(generated.GeneratedError):
            generated.wall_numbers(json.dumps(dict(x0=0, x1=96, look='marble')))
        # (M3) its end styles: two free ends left out, a joined one kept
        self.assertNotIn('ends', generated.wall_numbers(json.dumps(dict(x0=0, x1=96, ends=['free', 'free']))))
        self.assertEqual(generated.wall_numbers(json.dumps(dict(x0=0, x1=96, ends=['through', 'free'])))['ends'],
                         ['through', 'free'])
        # (the holding floors plan, Part D) its posts' strips, as floats; none left out; malformed ones refused
        self.assertEqual(generated.wall_numbers(json.dumps(dict(x0=0, x1=96, posts=[[8, 24]])))['posts'], [[8.0, 24.0]])
        self.assertNotIn('posts', generated.wall_numbers(json.dumps(dict(x0=0, x1=96, posts=[]))))
        for posts in ([[24, 8]], [[1]], 'all', False, 0, {}, None):
            with self.assertRaises(generated.GeneratedError, msg=posts):
                generated.wall_numbers(json.dumps(dict(x0=0, x1=96, posts=posts)))
        # (review finding 17) a free wall's posts false refused too, a long one the Build cuts into pieces among them
        free = dict(free=1, x0=0.0, x1=96.0 * 30, y0=-8.0, y1=8.0, z0=-16.0, z1=384.0, seed=2, openings=[])
        for posts in (False, 0, {}, None, 'all'):
            for wall in (free, dict(free, x1=384.0)):
                with self.assertRaises(generated.GeneratedError, msg=(posts, wall['x1'])):
                    generated.free_numbers('wall', json.dumps(dict(wall, posts=posts)))

    def test_a_long_walls_strips_are_counted_piece_by_piece(self):
        # (review finding 12) a wall 70 tiles long with a strip at each of 65 tiles: each piece the Build cuts it into
        # (16 tiles) has under MAX_POSTS, as the compiler gives them, so the page's mesh is made; a piece of more is
        # refused
        many = [[96.0 * k + 32, 96.0 * k + 64] for k in range(65)]
        wall = generated.wall_numbers(json.dumps(dict(x0=0, x1=96 * 70, posts=many)))
        self.assertEqual(len(wall['posts']), 65)
        pieces = generated.made_split.wall_pieces(wall, generated.wall_look_storeys, generated.wall_heights, ends=True)
        self.assertEqual(len(pieces), 5)
        generated.check_piece_posts([n for _, _, n in pieces])
        crowded = [[4.0 * k + 8, 4.0 * k + 9] for k in range(65)]
        with self.assertRaises(generated.GeneratedError):
            generated.Meshes().fracwall(json.dumps(dict(x0=0, x1=384, posts=crowded)))
        free = dict(free=1, x0=0.0, x1=96.0 * 70, y0=-8.0, y1=8.0, z0=-16.0, z1=384.0, seed=2, openings=[])
        self.assertEqual(len(generated.free_numbers('wall', json.dumps(dict(free, posts=many)))['posts']), 65)

    def test_a_free_walls_sides_are_kept_in_their_tidy_spelling(self):
        # (the wall sides plan) only the faces showing the other side: the same wall is the same key and file
        free = dict(free=1, x0=0.0, x1=300.0, y0=-8.0, y1=8.0, z0=-16.0, z1=384.0, seed=2, tall='repeat', openings=[])
        self.assertNotIn('sides', generated.free_numbers('wall', json.dumps(dict(free, sides=dict(A='A', B='B')))))
        self.assertEqual(generated.free_numbers('wall', json.dumps(dict(free, sides=dict(A='A', B='A'))))['sides'], dict(B='A'))
        meshes = generated.Meshes()
        both_a = meshes.fracwall(json.dumps(dict(free, sides=dict(B='A'))))
        self.assertIs(both_a, meshes.fracwall(json.dumps(dict(free, sides=dict(A='A', B='A')))))
        self.assertIsNot(both_a, meshes.fracwall(json.dumps(free)))
        for bad in (dict(B='C'), 'A', dict(C='A')):
            with self.assertRaises(generated.GeneratedError):
                meshes.fracwall(json.dumps(dict(free, sides=bad)))

    def test_a_face_of_another_look_is_drawn_with_that_looks_sections_after(self):
        # (the wall faces from any look plan) the Bar look's six sections, then the ice cream shop's look's; the face
        # in the tidy spelling (one of the wall's own look its letter); a look no catalogue holds is not drawn
        ice = 'BLDG_IceCreamShop.Meshes.BLDG_MeltTutIntA_FRACTURED'
        n = generated.looks.entry('wall', ice)['recipe']['sections']
        free = dict(free=1, x0=0.0, x1=300.0, y0=-12.0, y1=12.0, z0=-16.0, z1=384.0, seed=2, tall='repeat', openings=[])
        face = dict(look=dict(mesh=ice, measure=1), side='A')
        doc = gltf(generated.Meshes().fracwall(json.dumps(dict(free, sides=dict(B=face)))))
        prims = doc['meshes'][0]['primitives']
        self.assertEqual([p['extras']['materialSlot'] for p in prims], list(range(generated.SLOTS + n)))
        self.assertEqual(generated.free_numbers('wall', json.dumps(dict(free, sides=dict(B=face))))['sides'], dict(B=face))
        own = dict(free, look=dict(mesh=ice, measure=1), sides=dict(A=dict(face, side='B'), B=dict(face, side='B')))
        self.assertEqual(generated.free_numbers('wall', json.dumps(own))['sides'], dict(A='B'))
        for bad in (dict(B=dict(face, look=dict(mesh='No.Meshes.Wall', measure=1))), dict(B=dict(face, side='C')),
                    dict(B=dict(look=dict(mesh=ice, measure=1)))):
            with self.assertRaises(generated.GeneratedError, msg=bad):
                generated.Meshes().fracwall(json.dumps(dict(free, sides=bad)))

    def test_a_faces_trims_are_drawn_as_the_build_makes_them(self):
        # (stage M3b) None: face A flat on its plane; another look's trims on face B, that look's sections after the
        # wall's; the trims in the Build's spelling (the wall's own look as its letter), checked
        ice = 'BLDG_IceCreamShop.Meshes.BLDG_MeltTutIntA_FRACTURED'
        n = generated.looks.entry('wall', ice)['recipe']['sections']
        free = dict(free=1, x0=0.0, x1=300.0, y0=-12.0, y1=12.0, z0=-16.0, z1=384.0, seed=2, tall='repeat', openings=[])
        trims = dict(A='none', B=dict(look=dict(mesh=ice, measure=1), side='A'))
        doc = gltf(generated.Meshes().fracwall(json.dumps(dict(free, trims=trims))))
        prims = doc['meshes'][0]['primitives']
        self.assertEqual([p['extras']['materialSlot'] for p in prims], list(range(generated.SLOTS + n)))
        # (the page's axes: x, up, y) face A's side stands on its plane, 12 from the line, its trims gone
        pos = [doc['accessors'][p['attributes']['POSITION']] for p in prims]
        self.assertEqual(max(a['max'][2] for a in pos), 12.0)
        self.assertEqual(generated.free_numbers('wall', json.dumps(dict(free, trims=trims)))['trims'], trims)
        own = dict(free, look=dict(mesh=ice, measure=1), trims=dict(B=dict(look=dict(mesh=ice, measure=1), side='A')))
        self.assertEqual(generated.free_numbers('wall', json.dumps(own))['trims'], dict(B='A'))
        for bad in (dict(A='flat'), dict(C='none'), dict(B=dict(look=dict(mesh='No.Meshes.Wall', measure=1), side='A'))):
            with self.assertRaises(generated.GeneratedError, msg=bad):
                generated.Meshes().fracwall(json.dumps(dict(free, trims=bad)))

    def test_a_walls_fragments_are_drawn_as_the_build_makes_them(self):
        # (stage M3b, wall_fragments.py) smaller pieces than its look's: more fragments in the mesh; another value refused
        free = dict(free=1, x0=0.0, x1=384.0, y0=-8.0, y1=8.0, z0=-16.0, z1=384.0, seed=2, tall='repeat', openings=[])
        count = lambda numbers: len(generated.frac_wall.build(generated.free_numbers('wall', json.dumps(numbers)))['mesh']['fractured']['fragments'])
        self.assertGreater(count(dict(free, fragments='smaller')), 1.5 * count(free))
        meshes = generated.Meshes()
        self.assertIsNot(meshes.fracwall(json.dumps(dict(free, fragments='larger'))), meshes.fracwall(json.dumps(free)))
        with self.assertRaises(generated.GeneratedError):
            meshes.fracwall(json.dumps(dict(free, fragments='tiny')))

    def test_a_one_storey_wall_is_drawn_a_storey_high(self):
        built = generated.frac_wall.build(generated.wall_numbers(json.dumps(dict(x0=0, x1=192, storeys=1))))
        self.assertEqual(max(p[2] for p in built['mesh']['lods'][0]['positions']), 192.0)
        mesh = generated.viewer_mesh(built)
        self.assertEqual(len(mesh['sections']), generated.SLOTS)


class Pieces(unittest.TestCase):
    """(custom geometry editing plan, B4) a wall longer or taller than the game's and a slab larger are drawn as the
    Build makes them, its pieces (made_split) joined into one mesh with the same sections."""

    def box(self, doc):
        prims = doc['meshes'][0]['primitives']
        pos = [doc['accessors'][p['attributes']['POSITION']] for p in prims]
        return [min(a['min'][k] for a in pos) for k in range(3)], [max(a['max'][k] for a in pos) for k in range(3)]

    def test_a_long_tall_wall_is_its_pieces_joined(self):
        import frac_wall
        wall = dict(x0=0, x1=96 * 40, openings=[], seed=2, storeys=4)
        doc = gltf(generated.Meshes().fracwall(json.dumps(wall)))
        prims = doc['meshes'][0]['primitives']
        self.assertEqual([p['extras']['materialSlot'] for p in prims], list(range(generated.SLOTS)))
        # (the page's axes: x, up, y) 8 in from its ends, -16 to the top of two two-storey pieces stacked (784)
        lo, hi = self.box(doc)
        self.assertEqual((lo[0], hi[0], lo[1], hi[1]), (8.0, 3832.0, -16.0, 784.0))
        # as many triangles as its six pieces have
        pieces = generated.made_split.wall_pieces(wall, generated.wall_look_storeys, generated.wall_heights, ends=True)
        self.assertEqual(len(pieces), 6)
        self.assertEqual([tuple(round(b[k], 6) for k in (0, 1, 4, 5)) for b in doc['nodes'][0]['extras']['floorBoxes']],
                         [(x0, x1, z, z + 400) for z in (-16, 384)
                          for x0, x1 in ((8, 1536), (1536, 3072), (3072, 3832))])
        want = sum(s['triangles'] for _, _, n in pieces for s in frac_wall.build(n)['mesh']['lods'][0]['sections'])
        got = sum(doc['accessors'][p['indices']]['count'] for p in prims) // 3
        self.assertGreaterEqual(got, want)
        self.assertLessEqual(got, want + 6 * generated.SLOTS)    # (a slot empty in a piece is a triangle of no area)

    def test_a_gap_moved_makes_only_its_pieces_again(self):
        # (19 November 2026: gap edits on a wall of 29 tiles and six storeys were slow) the pieces are kept by
        # their numbers: the wall drawn again with one gap moved makes only the pieces that gap is in; the answer is the
        # same as one made from nothing
        wall = dict(x0=0, x1=96 * 29, seed=2, storeys=4, openings=[dict(x0=96, x1=192, z0=72, z1=168)])
        meshes = generated.Meshes()
        meshes.fracwall(json.dumps(wall))
        first = len(meshes.piece_kept)
        moved = dict(wall, openings=[dict(x0=96, x1=192, z0=80, z1=168)])
        glb = meshes.fracwall(json.dumps(moved))
        self.assertEqual(len(meshes.piece_kept) - first, 1)
        self.assertEqual(glb, generated.Meshes().fracwall(json.dumps(moved)))

    def test_a_large_slab_is_its_pieces_joined(self):
        doc = gltf(generated.Meshes().fracslab(json.dumps(dict(x0=0, x1=96 * 30, y0=0, y1=96 * 20, holes=[], seed=1))))
        lo, hi = self.box(doc)
        self.assertEqual((lo[0], hi[0], lo[2], hi[2]), (0.0, 2880.0, 0.0, 1920.0))


class Broken(unittest.TestCase):
    """(custom geometry editing plan, B5) a made wall or slab built broken is drawn without the fragments its blasts
    knock out (made_blasts); its blasts are part of its file's key; bad blasts are refused."""

    def triangles(self, payload):
        doc = gltf(payload)
        return sum(doc['accessors'][p['indices']]['count'] for p in doc['meshes'][0]['primitives']) // 3

    def test_a_broken_wall_and_slab_are_drawn_without_their_knocked_out_fragments(self):
        meshes = generated.Meshes()
        blasts = json.dumps([dict(at=[192, 12, 100], radius=96)])
        whole, broken = meshes.fracwall(json.dumps(CUSTOM)), meshes.fracwall(json.dumps(CUSTOM), blasts)
        self.assertLess(self.triangles(broken), self.triangles(whole))
        self.assertIs(meshes.fracwall(json.dumps(CUSTOM), blasts), broken)
        self.assertIs(meshes.fracwall(json.dumps(CUSTOM), ''), whole)
        slab = json.dumps(dict(x0=0, x1=384, y0=0, y1=288, holes=[], seed=4))
        self.assertLess(self.triangles(meshes.fracslab(slab, json.dumps([dict(at=[192, 144, 0], radius=96)]))),
                        self.triangles(meshes.fracslab(slab)))
        # a long wall's blast at its second piece breaks that piece, in its frame
        long = json.dumps(dict(x0=0, x1=96 * 40, openings=[], seed=2))
        self.assertLess(self.triangles(meshes.fracwall(long, json.dumps([dict(at=[1700, 0, 100], radius=96)]))),
                        self.triangles(meshes.fracwall(long)))
        for bad in ('x', json.dumps([dict(at=[0, 0], radius=96)]), json.dumps([dict(at=[0, 0, 0], radius=1)])):
            with self.assertRaises(generated.GeneratedError, msg=bad):
                meshes.fracwall(json.dumps(CUSTOM), bad)

    def test_a_walls_posts_are_cut_out_and_left_standing_by_its_blasts(self):
        # (the holding floors plan, Part D, P6) a wall with posts at both ends, older and free form, a long one's across
        # its pieces: its cells cut at them (more triangles than without); a blast over the whole wall leaves the
        # posts' (as many triangles as the posts' fragments have)
        import frac_wall
        meshes = generated.Meshes()
        everything = json.dumps([dict(at=[192, 0, 192], radius=384)])
        for wall in (dict(CUSTOM, posts=[[8, 24], [360, 376]]),
                     dict(free=1, x0=0, x1=384, y0=-8, y1=8, z0=-16, z1=384, seed=3, openings=[],
                          ends=['free', dict(inset=0, lean=-1)], posts=[[8, 24], [360, 392]])):
            bare = {k: v for k, v in wall.items() if k != 'posts'}
            self.assertGreater(self.triangles(meshes.fracwall(json.dumps(wall))), self.triangles(meshes.fracwall(json.dumps(bare))))
            built = frac_wall.build(json.loads(json.dumps(wall)))
            held = [f for f, b in enumerate(built['fragments']) if b.get('post')]
            want = sum(n for s in built['mesh']['lods'][0]['sections'] for f, (_, n) in enumerate(s['fragments']) if f in held)
            self.assertEqual(self.triangles(meshes.fracwall(json.dumps(wall), everything)), want)
        long = dict(x0=0, x1=96 * 30, openings=[], seed=2, posts=[[1520, 1552]])
        pieces = generated.made_split.wall_pieces(long, generated.wall_look_storeys, generated.wall_heights, ends=True)
        self.assertEqual([n.get('posts') for _, _, n in pieces], [[[1520, 1552]], [[-16, 16]]])
        self.assertGreater(self.triangles(meshes.fracwall(json.dumps(long))),
                           self.triangles(meshes.fracwall(json.dumps(dict(long, posts=[])))))


class FracSlab(unittest.TestCase):
    """(M5) a floor or roof slab's mesh file from its numbers."""
    SLAB = dict(x0=0, x1=384, y0=0, y1=288, holes=[dict(x0=96, x1=192, y0=96, y1=192)], seed=4)

    def test_the_mesh_has_two_sections_in_slot_order_and_the_slabs_plate_for_its_box(self):
        doc = gltf(generated.Meshes().fracslab(json.dumps(self.SLAB)))
        prims = doc['meshes'][0]['primitives']
        self.assertEqual([p['extras']['materialSlot'] for p in prims], [0, 1])
        pos = doc['accessors'][prims[0]['attributes']['POSITION']]
        # the page's axes (x, up, y): the footprint, the roof's plate -2 to 2
        self.assertEqual(pos['min'], [0.0, -2.0, 0.0])
        self.assertEqual(pos['max'], [384.0, 2.0, 288.0])
        floor = gltf(generated.Meshes().fracslab(json.dumps(dict(self.SLAB, look='floor'))))
        pos = floor['accessors'][floor['meshes'][0]['primitives'][0]['attributes']['POSITION']]
        self.assertEqual((pos['min'][1], pos['max'][1]), (192.0, 194.0))

    def test_the_numbers_are_kept_in_one_spelling_and_bad_ones_refused(self):
        self.assertEqual(generated.slab_numbers(json.dumps(dict(x0=0, x1=96, y0=0, y1=96, look='roof'))),
                         dict(x0=0.0, x1=96.0, y0=0.0, y1=96.0, holes=[], seed=1))
        meshes = generated.Meshes()
        self.assertIs(meshes.fracslab(json.dumps(self.SLAB)),
                      meshes.fracslab(json.dumps(dict(self.SLAB, x1=384.0, look='roof'))))
        for text in ('', '[]', json.dumps(dict(self.SLAB, x1=380)), json.dumps(dict(self.SLAB, look='marble')),
                     json.dumps(dict(self.SLAB, holes=[dict(x0=0, x1=96, y0=0, y1=480)])),
                     json.dumps(dict(self.SLAB, holes=[dict(x0=0, x1=96, y0=0, y1=96)] * (generated.MAX_HOLES + 1))),
                     json.dumps(dict(self.SLAB, x1=96 * 129)),
                     json.dumps(dict(self.SLAB, x0=True)), '{"x0": 0, "x1": NaN, "y0": 0, "y1": 96}'):
            with self.assertRaises(generated.GeneratedError, msg=text):
                generated.Meshes().fracslab(text)

    def test_a_slab_its_holes_leave_none_of_is_said_at_any_size(self):
        # a small one (one piece) and one past 16 tiles (cut into pieces, each of which its holes cover whole)
        for tiles in (2, 20):
            side = 96 * tiles
            text = json.dumps(dict(x0=0, x1=side, y0=0, y1=96, holes=[dict(x0=0, x1=side, y0=0, y1=96)]))
            with self.assertRaisesRegex(generated.GeneratedError, "holes leave none of it"):
                generated.slab_numbers(text)


class Ground(unittest.TestCase):
    """(M6) a ground shape's mesh file from its numbers: one section, its box the shape's."""
    def test_a_ramp_is_one_section_its_box_its_wedge(self):
        doc = gltf(generated.Meshes().ground(json.dumps(dict(shape='ramp', x0=0, x1=288, y0=0, y1=96, height=96))))
        prims = doc['meshes'][0]['primitives']
        self.assertEqual([p['extras']['materialSlot'] for p in prims], [0])
        pos = doc['accessors'][prims[0]['attributes']['POSITION']]
        self.assertEqual((pos['min'], pos['max']), ([0.0, 0.0, 0.0], [288.0, 96.0, 96.0]))

    def test_a_rock_keeps_its_seed_and_stands_in_its_footprint(self):
        numbers = dict(shape='rock', x0=0, x1=192, y0=0, y1=96, height=96, seed=5)
        self.assertEqual(generated.ground_numbers(json.dumps(numbers)),
                         dict(shape='rock', x0=0.0, x1=192.0, y0=0.0, y1=96.0, height=96.0, seed=5))
        doc = gltf(generated.Meshes().ground(json.dumps(numbers)))
        pos = doc['accessors'][doc['meshes'][0]['primitives'][0]['attributes']['POSITION']]
        # (the file's axes are the page's: x, up, y)
        (x0, z0, y0), (x1, z1, y1) = pos['min'], pos['max']
        self.assertTrue(x0 >= 0 and y0 >= 0 and z0 == 0, pos['min'])
        self.assertTrue(x1 <= 192 and y1 <= 96 and abs(z1 - 96) < 1e-3, pos['max'])
        with self.assertRaises(generated.GeneratedError):
            generated.Meshes().ground(json.dumps(dict(numbers, seed='x')))

    def test_a_rocks_corners_are_its_meshs_each_with_its_points_index(self):
        # (look picker and rock points plan, R2) the points (the seed's, or moved ones), and which are hull corners: the
        # mesh's corners are those points; a rock with points is drawn from them
        numbers = dict(shape='rock', x0=0, x1=192, y0=0, y1=96, height=96, seed=5)
        answer = generated.Meshes().ground_corners(json.dumps(numbers))
        self.assertEqual(len(answer['points']), 24)
        self.assertTrue(set(answer['corners']) <= set(range(24)) and len(answer['corners']) >= 8, answer['corners'])
        doc = gltf(generated.Meshes().ground(json.dumps(numbers)))
        pos = doc['accessors'][doc['meshes'][0]['primitives'][0]['attributes']['POSITION']]
        corner = lambda p: [p[0], p[2], p[1]]       # (the file's axes: x, up, y)
        tops = {tuple(round(v, 1) for v in answer['points'][i]) for i in answer['corners'] if answer['points'][i][2] > 0}
        self.assertIn(tuple(round(v, 1) for v in corner(pos['max']))[2], {t[2] for t in tops})
        moved = [list(p) for p in answer['points']]
        top = max(range(24), key=lambda i: moved[i][2])
        moved[top] = [20.0, 20.0, 90.0]
        given = dict(numbers, points=moved)
        self.assertEqual(generated.ground_numbers(json.dumps(given))['points'][top], [20.0, 20.0, 90.0])
        again = generated.Meshes().ground_corners(json.dumps(given))
        self.assertEqual(again['points'][top], [20.0, 20.0, 90.0])
        self.assertIn(top, again['corners'])
        doc = gltf(generated.Meshes().ground(json.dumps(given)))
        pos = doc['accessors'][doc['meshes'][0]['primitives'][0]['attributes']['POSITION']]
        self.assertLess(pos['max'][1], 96 - 1)              # (its top now the highest other point, under 96)
        for bad in (dict(numbers, shape='block', height=64), dict(given, points=moved[:-1])):
            with self.assertRaises(generated.GeneratedError):
                generated.Meshes().ground_corners(json.dumps(bad))

    def test_the_numbers_are_kept_in_one_spelling_and_bad_ones_refused(self):
        self.assertEqual(generated.ground_numbers(json.dumps(dict(shape='patch', x0=0, x1=96, y0=0, y1=96, height=5))),
                         dict(shape='patch', x0=0.0, x1=96.0, y0=0.0, y1=96.0))
        for text in ('', '[]', json.dumps(dict(shape='dome', x0=0, x1=96, y0=0, y1=96)),
                     json.dumps(dict(shape='block', x0=0, x1=96, y0=0, y1=96)),
                     json.dumps(dict(shape='block', x0=0, x1=90, y0=0, y1=96, height=10))):
            with self.assertRaises(generated.GeneratedError, msg=text):
                generated.Meshes().ground(text)


class DonorLooks(unittest.TestCase):
    """Looks named by their donor (custom geometry plan, M4): checked and kept in one spelling; one no catalogue holds
    can't be drawn here (the Build measures it)."""

    def test_a_donor_look_is_kept_in_one_spelling(self):
        look = {'mesh': 'Pkg.Meshes.WallB_FRACTURED', 'measure': 1, 'extra': 'dropped'}
        wall = generated.wall_numbers(json.dumps(dict(x0=0, x1=384, look=look)))
        self.assertEqual(wall['look'], {'mesh': 'Pkg.Meshes.WallB_FRACTURED', 'measure': 1})
        for bad in ({'mesh': 'NoDot', 'measure': 1}, {'mesh': 'Pkg.Meshes.WallB', 'measure': 0}, 'marble'):
            with self.assertRaises(generated.GeneratedError):
                generated.wall_numbers(json.dumps(dict(x0=0, x1=384, look=bad)))
        with self.assertRaises(generated.GeneratedError):        # a ground look names its material too
            generated.ground_numbers(json.dumps(dict(shape='patch', x0=0, x1=96, y0=0, y1=96,
                                                     look={'mesh': 'Pkg.Meshes.Plane', 'measure': 1})))

    def test_a_donor_look_no_catalogue_holds_is_not_drawn(self):
        look = {'mesh': 'Nowhere.Meshes.WallZ_FRACTURED', 'measure': 1}
        with self.assertRaises(generated.GeneratedError) as caught:
            generated.Meshes().fracwall(json.dumps(dict(x0=0, x1=384, look=look)))
        self.assertIn('measures it', str(caught.exception))



class GroundSlots(unittest.TestCase):
    """A made ground shape's slots, the page's and the server's alike (KB-148: ground_slot_cases.json, which
    made_ground_test.mjs reads too): a donor look's recipe's sections, else one."""

    def test_the_slots_are_the_recipes(self):
        from unittest import mock
        cases = json.loads((HERE / 'ground_slot_cases.json').read_text(encoding='utf-8'))['cases']
        for case in cases:
            with self.subTest(case['name']):
                numbers = dict(shape='patch', x0=0, x1=192, y0=0, y1=192, look=case['look'])
                resolved = dict(case['look'], recipe=case['recipe']) if case['recipe'] else None
                with mock.patch.object(generated.looks, 'resolve', return_value=resolved):
                    _, sections = generated.with_recipe('ground', numbers)
                self.assertEqual(sections or generated.GROUND_SLOTS, case['sections'])


SKIN = dict(look=dict(mesh='Pkg.Donor', material='Pkg.Materials.Hull'), map=dict(repeat=256))
SHELL = dict(skins=[SKIN, SKIN], parts=[
    dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [480, 0, 0]]),
         profile=dict(closed=False, points=[[200, 0], [200, 150, dict(arc=0.4142, skin=1)], [-200, 150, dict(skin=0)], [-200, 0]]))])


class Shells(unittest.TestCase):
    def test_a_made_shape_is_a_section_a_skin(self):
        meshes = generated.Meshes()
        doc = gltf(meshes.shell(SHELL))
        prims = doc['meshes'][0]['primitives']
        self.assertEqual([p['extras']['materialSlot'] for p in prims], [0, 1])
        # (the same numbers in another order are one file)
        self.assertIs(meshes.shell(dict(parts=SHELL['parts'], skins=SHELL['skins'])), meshes.shell(SHELL))

    def test_a_made_shapes_mesh_file_is_kept_on_disk(self):
        # (a server started again reads the file it made before: nothing is built)
        import os
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as store, mock.patch.dict(os.environ, {generated.made_store.ENV: store}):
            first = generated.Meshes().shell(SHELL)
            self.assertEqual(sum(n.endswith('.page') for n in os.listdir(store)), 1)
            with mock.patch.object(generated.made_shell, 'build_all', side_effect=AssertionError('built again')):
                again = generated.Meshes()
                self.assertEqual(again.shell(SHELL), first)
                # (and kept in memory from then on)
                self.assertIs(again.shell(SHELL), again.shell(SHELL))
                # a file of other code (this module or the mesh writer changed) is not served
                with mock.patch.object(generated, 'PAGE_SOURCES', ('viewer/mesh.py',)):
                    with self.assertRaises(generated.GeneratedError):
                        generated.Meshes().shell(SHELL)
        # with no store folder nothing is read or written
        with mock.patch.dict(os.environ):
            os.environ.pop(generated.made_store.ENV, None)
            self.assertEqual(generated.Meshes().shell(SHELL), first)

    def test_malformed_numbers_are_refused_with_their_code(self):
        for bad in (None, {}, dict(SHELL, skins=[]), dict(SHELL, parts=[dict(kind='dome')])):
            with self.assertRaises(generated.GeneratedError, msg=bad):
                generated.Meshes().shell(bad)

    def test_a_shape_made_as_several_meshes_is_drawn_whole(self):
        import math
        dense = [[50 * math.cos(math.pi * k / 300), 50 * math.sin(math.pi * k / 300)] for k in range(301)]
        kerb = dict(kind='sweep', path=dict(closed=False, points=[[400 * k, 0, 0] for k in range(90)]),
                    profile=dict(closed=False, points=dense))
        big = dict(SHELL, parts=[kerb])
        doc = gltf(generated.Meshes().shell(big))
        n = sum(1 for m in doc['meshes'] for _ in m['primitives'])
        self.assertGreaterEqual(n, 1)
        # every mesh the Build makes of it is in the file: its triangles all there
        accessors = doc['accessors']
        tris = sum(accessors[p['indices']]['count'] // 3 for m in doc['meshes'] for p in m['primitives']
                   if p['extras']['materialSlot'] == 0)       # (the kerb's own skin; the other slot holds nothing)
        self.assertEqual(tris, sum(out['counts']['triangles'] for out in generated.made_shell.build_all(big)))

    def test_a_lined_loft_with_an_opening_and_a_see_through_skin_is_drawn(self):
        # (made shells plan, stage S5: the preview draws what the Build makes)
        loft = dict(kind='loft', thickness=8, liningSkin=1, openings=[dict(s0=40, s1=120, t0=0, t1=60)],
                    sections=[dict(at=[0, 0, 0], points=[[104, 0], [104, 80, dict(arc=1.0)], [-104, 80], [-104, 0]]),
                              dict(at=[200, 0, 0], points=[[150, 0], [150, 20, dict(arc=0.6)], [-150, 20], [-150, 0]])])
        numbers = dict(SHELL, skins=[SHELL['skins'][0], dict(SHELL['skins'][1], seeThrough='field')], parts=[loft])
        doc = gltf(generated.Meshes().shell(numbers))
        accessors = doc['accessors']
        tris = sum(accessors[p['indices']]['count'] // 3 for m in doc['meshes'] for p in m['primitives'])
        self.assertEqual(tris, generated.made_shell.build(numbers)['counts']['triangles'])

    def test_a_made_ground_shape_is_drawn_with_its_paint(self):
        # (a rough surface on a skin painted by slope: its corners' colours go with its mesh, as the Build writes them)
        heights = [0.0 if (k % 7 in (0, 6) or k // 7 in (0, 6)) else 64.0 for k in range(49)]
        surface = dict(kind='surface', outline=[[30, 30], [170, 30], [170, 170], [30, 170]], cell=32, rows=7, columns=7,
                       heights=heights, z0=-8, rough=dict(seed=1, layers=[dict(grain=32, depth=2)]))
        skin = dict(SKIN, map=dict(mode='box', repeat=256), paint=dict(level='ff59ffff', steep='ff1a40ff', wobble=0))
        payload = generated.Meshes().shell(dict(role='ground', skins=[skin], parts=[surface]))
        doc = gltf(payload)
        (prim,) = doc['meshes'][0]['primitives']
        self.assertIn('COLOR_0', prim['attributes'])
        out = generated.made_shell.build(dict(role='ground', skins=[skin], parts=[surface]))
        colours = {bytes(c) for c in out['mesh']['lods'][0]['colours']}
        self.assertTrue({bytes.fromhex('ff59ffff'), bytes.fromhex('ff1a40ff')} <= colours, colours)


if __name__ == '__main__':
    unittest.main()
