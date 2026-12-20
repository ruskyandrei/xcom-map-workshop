"""The light a made piece's inside faces take at a break, and a made floor's under a made roof (KB-146, KB-145; F-830
to F-833, F-884, F-886).

The game's bake lights a fracturing piece's inside faces (its interior section: the faces a break shows) with direct
light as though the piece itself were not there, and next to no bounce (F-830). The relight follows this rule
with a small fill on the dark cuts of made walls (F-1004). A floor under a roof is lit by the lights inside
the room, as the game's buildings are (F-832).

Synthetic: shadows.Passing on a few triangles. With URB_Bar (the configured install, skipped without it): one baked
build of the copy tool with its relight, read back texel by texel from the written map,
- Open: a made wall in the Bar's inside wall look, four tiles long in the far car park under the open sky, a point
  light added south of it;
- Dark and Lit: two closed rooms of made walls (three tiles square, two storeys, their corners closed), a made floor
  between the storeys and a made roof on top; a point light added in Lit's upper storey;
and in its grown map (before the relight), each piece relit in this process with the rule and without it
(lightmap_texels.inside_triangles giving none: the code before F-830), for which texels the rule changes."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(TOOLS / 'upk'))
sys.path.insert(0, str(TOOLS / 'viewer'))
sys.path.insert(0, str(TOOLS / 'lab'))
import labpaths  # noqa: E402
import shadows  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
PL = 'TheWorld.PersistentLevel.'
DONOR = 'XComDecoFracLevelActor_17'         # the Bar's inside wall: the made walls' look ('bar-inside')
FLOOR, ROOF = 'XComFracLevelActor_17', 'XComFracLevelActor_3'     # the Bar's upstairs strip and its roof
SIDE = 288.0                                # a room: three tiles square
WALL_Y = -2208.0                            # the open wall's line, in the far car park
OPEN_LIGHT = [-2496.0, -2328.0, 150.0]      # the light added 120 south of the open wall's middle
ROOMS = dict(Dark=(-2208.0, -2496.0), Lit=(-1824.0, -2496.0))       # each room's south-west corner


def quad(x0, x1, y0, y1, z):
    """Two triangles of the square x0..x1, y0..y1 at height z."""
    a, b, c, d = (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)
    return [[a, b, c], [a, c, d]]


class WallBreakLight(unittest.TestCase):
    def test_only_dark_cuts_on_made_walls_get_local_exterior_bounce(self):
        import relight
        pts = np.zeros((2, 3))
        work = dict(mesh=dict(mesh='XComMapEdGeo.FracWall_384_trial'), geo=dict(world=pts),
                    gidx=np.arange(2), open_inside=np.array([1]), inner=dict(world=pts))
        parts = dict(inner_direct=np.zeros((2, 3, 3)), open_direct=np.zeros((1, 3, 3)), first_direct=np.zeros((2, 3, 3)),
                     first_gathered=np.array([[[0.2, 0.1, 0.0]] * 3, [[0, 0, 1]] * 3]))
        parts['inner_direct'][1] = 1
        lit = relight.wall_break_light(work, parts)
        for key in ('inner_direct', 'open_direct'):
            np.testing.assert_allclose(lit[key][0].sum(0), [0.12, 0.06, 0])
            self.assertFalse(parts[key][0].any())
        parts['first_gathered'][0] *= 0.1
        np.testing.assert_allclose(relight.wall_break_light(work, parts)['inner_direct'][0].sum(0), [0.021, 0.0105, 0])
        np.testing.assert_array_equal(lit['inner_direct'][1], parts['inner_direct'][1])
        for mesh in ('XComMapEdGeo.FracSlab_384_a', 'Kit.Meshes.Wall'):
            self.assertIs(relight.wall_break_light(dict(work, mesh=dict(mesh=mesh)), parts), parts)
        parts['first_gathered'].fill(0)
        self.assertFalse(relight.wall_break_light(work, parts)['open_direct'].any())
        parts['first_direct'][0] = [0.5, 0.5, 0.5]
        np.testing.assert_allclose(relight.wall_break_light(work, parts)['open_direct'][0].sum(0), [0.09]*3)


class PassingView(unittest.TestCase):
    """shadows.Passing: rays go through the triangles of the pieces it names, and stop at every other."""

    def test_a_ray_passes_its_own_piece_and_stops_at_another(self):
        own = quad(-10, 10, -10, 10, 5) + quad(-10, 10, -10, 10, 5) + quad(-10, 10, -10, 10, 8)   # two of them coincident
        other = quad(-10, 10, -10, 10, 50)
        tris = np.array(own + other, np.float32)
        owners = np.array([1] * len(own) + [2] * len(other))
        occ = shadows.Occluder(tris, owners)
        origins = np.array([[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [30.0, 0.0, 0.0]])
        targets = np.array([[0.0, 0.0, 20.0], [0.0, 0.0, 100.0], [30.0, 0.0, 100.0]])
        self.assertEqual(occ.blocked(origins, targets).tolist(), [True, True, False])
        self.assertEqual(shadows.Passing(occ, [1]).blocked(origins, targets).tolist(), [False, True, False])
        self.assertEqual(shadows.Passing(occ, [1, 2]).blocked(origins, targets).tolist(), [False, False, False])
        # a short segment ends before what lies past its end
        self.assertEqual(shadows.Passing(occ, [1]).blocked(origins[:1], np.array([[0.0, 0.0, 40.0]])).tolist(), [False])

    def test_it_needs_the_occluders_owners(self):
        with self.assertRaises(ValueError):
            shadows.Passing(shadows.Occluder(np.array(quad(0, 1, 0, 1, 0), np.float32)), [1])


def room(label, x0, y0, seed):
    """A closed room's pieces: four made walls (two storeys, z -16 to 384, their ends through each other), a made
    floor at 192 to 194 and a made roof at 384 to 388, the room SIDE square from (x0, y0)."""
    walls = []
    for k, (loc, yaw) in enumerate((((x0, y0, 0.0), 0), ((x0 + SIDE, y0, 0.0), 16384), ((x0 + SIDE, y0 + SIDE, 0.0), 32768),
                                    ((x0, y0 + SIDE, 0.0), 49152))):
        walls.append(dict(actor=DONOR, label='%s-wall%d' % (label, k), location=list(loc), rotation=[0, yaw, 0],
                          generated=dict(kind='fracWall', version=2,
                                         wall=dict(x0=0.0, x1=SIDE, openings=[], seed=seed + k,
                                                   ends=['through', 'through']))))
    # (the floor look's plate lies at 192 to 194 in its own frame; the roof look's at -2 to 2)
    floor = dict(actor=FLOOR, label=label + '-floor', location=[x0, y0, 0.0], rotation=[0, 0, 0],
                 generated=dict(kind='fracSlab', version=1, slab=dict(x0=0.0, x1=SIDE, y0=0.0, y1=SIDE, seed=seed + 5,
                                                                      look='floor')))
    roof = dict(actor=ROOF, label=label + '-roof', location=[x0, y0, 386.0], rotation=[0, 0, 0],
                generated=dict(kind='fracSlab', version=1, slab=dict(x0=0.0, x1=SIDE, y0=0.0, y1=SIDE, seed=seed + 6)))
    return walls + [floor, roof]


def copies():
    out = [dict(actor=DONOR, label='Open', location=[-2688.0, WALL_Y, 0.0], rotation=[0, 0, 0],
                generated=dict(kind='fracWall', version=1, wall=dict(x0=0.0, x1=384.0, openings=[], seed=3)))]
    for k, (label, (x0, y0)) in enumerate(ROOMS.items()):
        out += room(label, x0, y0, 20 * (k + 1))
    return out


def light_adds():
    lit = ROOMS['Lit']
    return [dict(name='PointLight_0_open', **{'from': 'PointLight_0'}, location=OPEN_LIGHT, rotation=[0, 0, 0],
                 light=dict(radius=420.0, brightness=3.0), guidSeed='test|PointLight_0_open'),
            dict(name='PointLight_0_room', **{'from': 'PointLight_0'}, location=[lit[0] + SIDE / 2, lit[1] + SIDE / 2, 290.0],
                 rotation=[0, 0, 0], light=dict(radius=300.0, brightness=3.0), guidSeed='test|PointLight_0_room')]


def component_of(q, actor):
    ai = q.by_name[actor if actor.startswith(PL) else PL + actor]
    return next(i for i in range(1, len(q.exports) + 1) if q.exports[i - 1]['outer'] == ai
                and q.cls(i) in ('FracturedStaticMeshComponent', 'StaticMeshComponent'))


def inside_of(q, ci, mesh):
    """The test's own reading of which triangles are inside faces: the section the mesh's interior index names (the
    production rule is lightmap_texels.inside_triangles'), None where there is none."""
    import gen_mesh
    mi = q.effective(ci, 'StaticMesh', 0)
    if q.cls(mi) != 'FracturedStaticMesh':
        return None
    k = gen_mesh.read(q, mi)['fractured']['interior']
    if not 0 <= k < len(mesh['sections']) or not mesh['sections'][k]['count']:
        return None
    s = mesh['sections'][k]
    out = np.zeros(len(mesh['triangles']), bool)
    out[s['first'] // 3:(s['first'] + s['count']) // 3] = True
    return out


def written_light(q, ci):
    """The component's lightmap as the map holds it: its texels (lightmap_texels.rasterise), each one's flat light
    (colour times the summed directional values, decoded), and which lie on its inside faces."""
    import lightmap_encode as codec
    import lightmap_fields
    import lightmap_texels
    from lightmap_textures import top_mip_rect
    fields = lightmap_fields.component_fields(q, ci)['lods'][0]['lightmap']
    nac, dmc = (fields['slots'][k]['index'] for k in (0, 1))
    top = lightmap_fields.texture_fields(q, dmc)['mips'][0]
    mesh = lightmap_texels.component_mesh(q, ci)
    geo = lightmap_texels.rasterise(mesh, lightmap_texels.world_matrix(q, ci), fields, [top['width'], top['height']])
    x0, y0, x1, y1 = geo['rect']
    colour, directional = codec.decode(top_mip_rect(q, nac, x0, y0, x1, y1), top_mip_rect(q, dmc, x0, y0, x1, y1),
                                       fields['slots'][1]['scale'])
    flat = (colour * directional.sum(-1, keepdims=True)).sum(-1)[geo['py'] - y0, geo['px'] - x0]
    faces = inside_of(q, ci, mesh)
    inside = faces[geo['triangle']] if faces is not None else np.zeros(len(flat), bool)
    return geo, flat, inside


def written_shadow(q, ci):
    """The component's shadow map of the moon as the map holds it, a value for each texel its surface covers (one
    sub-sample a texel), with their normals and which lie on its inside faces."""
    import lightmap_texels
    import shadowmaps
    moon = shadowmaps.dominant_lights(q)
    (sm,) = [s for s in shadowmaps.shadow_maps(q, ci) if s['guid'] in moon and not s['factor']]
    top, t = shadowmaps.texture_top(q, sm['texture'])
    mesh = lightmap_texels.component_mesh(q, ci)
    g = shadowmaps.sub_samples(q, ci, sm, [t['mips'][0]['width'], t['mips'][0]['height']], upsample=1,
                               normals_only=True, mesh=mesh)
    faces = inside_of(q, ci, mesh)
    inside = faces[g['triangle']] if faces is not None else np.zeros(len(g['world']), bool)
    return g, top[g['py'], g['px']] / 255.0, inside, moon[sm['guid']]['toLight']


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class BakedPieces(unittest.TestCase):
    """The baked build on the Bar, read back from the written map."""

    @classmethod
    def setUpClass(cls):
        import native_copy
        from package import Package
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)
        cls.m = native_copy.build(native_copy.BuildState(BAR, out, 'Inside', copies(), bake=True, cache='Inside_Lighting',
                                                         lights=dict(adds=light_adds())))
        cls.q = Package(out / 'Inside.upk')
        cls.built = {c['label']: c['copy'] for c in cls.m['nativeCopies']['copies']}
        cls.relit = {c['component']: c for c in json.loads((out / 'Inside.relight.json').read_text(encoding='utf-8'))['components']}
        cls.grown = out / 'grown' / BAR.name
        cls.edits = out / 'Inside.light-edits.json'

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def comp(self, label):
        return component_of(self.q, self.built[label])

    def test_the_open_walls_inside_faces_facing_the_light_are_lit_in_its_lightmap(self):
        # (KB-146, F-831) the faces a break shows, buried in the wall when it is baked, take the added light as though
        # the wall were not there: those turned to it within its reach are lit, as the game's walls' are (F-830)
        q, ci = self.q, self.comp('Open')
        rep = self.relit[q.name(ci)]
        geo, flat, inside = written_light(q, ci)
        to = np.asarray(OPEN_LIGHT) - geo['world']
        d = np.linalg.norm(to, axis=1)
        facing = inside & ((geo['frames'][:, 2] * to).sum(1) > 0.3 * d) & (d < 300)
        self.assertGreater(facing.sum(), 30)
        self.assertGreater((flat[facing] > 0.02).mean(), 0.9, np.percentile(flat[facing], [10, 50, 90]))
        # the wall's faces are lit as before (its face to the light is bright)
        self.assertGreater(float(np.median(flat[~inside & ((geo['frames'][:, 2] * to).sum(1) > 0.3 * d) & (d < 300)])), 0.2)
        # the relight's report counts them: every one of them, buried or not (F-884)
        self.assertGreater(rep['texels'].get('insideFaces', 0), 200)
        self.assertEqual(rep['texels']['insideFaces'], int(inside.sum()))

    def test_the_open_walls_inside_faces_see_the_moon_through_it_in_its_shadow_map(self):
        # the moon stands almost overhead: the inside faces turned up to it are in its light, as the game's are where
        # nothing else is over them (F-830); those turned from it too, as the game's fields have them (their surface
        # takes none of its light)
        g, field, inside, to = written_shadow(self.q, self.comp('Open'))
        up = g['normals'] @ np.asarray(to) > 0.3
        away = g['normals'] @ np.asarray(to) < 0.0
        self.assertGreater((inside & up).sum(), 20)
        self.assertGreater((field[inside & up] > 0.5).mean(), 0.9, np.percentile(field[inside & up], [10, 50]))
        self.assertGreater((field[inside & away] > 0.5).mean(), 0.8, np.percentile(field[inside & away], [10, 50]))
        # the top of the wall, in the open, too (its edges' texels nearer the edge of the faces' shadow)
        self.assertGreater(float(np.median(field[~inside & up])), 0.9)

    def test_a_floor_under_a_roof_is_lit_by_the_light_inside_its_room_and_not_by_the_moon(self):
        # (KB-145, F-832) as the game's buildings: the roof shadows the floor in the bake, and only a light inside the
        # room lights it. Dark's upper storey has none: its floor is black, as the game's shed with no light is
        q = self.q
        tops = {}
        for label in ('Dark', 'Lit'):
            ci = self.comp(label + '-floor')
            geo, flat, _ = written_light(q, ci)
            top = geo['frames'][:, 2, 2] > 0.7
            tops[label] = flat[top]
            g, field, _, to = written_shadow(q, ci)
            self.assertLess((field[g['normals'][:, 2] > 0.7] > 0.5).mean(), 0.02, label)
        self.assertLess(float(np.percentile(tops['Dark'], 90)), 0.02, np.percentile(tops['Dark'], [50, 90, 99]))
        self.assertGreater(float(np.median(tops['Lit'])), 0.1, np.percentile(tops['Lit'], [10, 50, 90]))
        # the light inside is listed in Lit's floor's lightmap (whatever else lists it: Dark's, its sphere reaching
        # Dark's box, takes nothing from it through the walls)
        import lighting_records as lighting
        doc = json.loads(self.edits.read_text(encoding='utf-8'))
        room = next(e for e in doc['edits'] if e['op'] == 'add' and e['name'] == 'PointLight_0_room')['guids']['LightmapGuid']
        guids = lighting.component_record(q, self.comp('Lit-floor'))['lods'][0]['lightmap']['lightGuids']
        self.assertIn(room, guids)
        # and the roofs' tops are in the moon's light
        for label in ('Dark', 'Lit'):
            g, field, _, to = written_shadow(q, self.comp(label + '-roof'))
            self.assertGreater((field[g['normals'][:, 2] > 0.7] > 0.5).mean(), 0.9, label)

    def test_the_rule_changes_only_the_inside_faces_and_the_texels_round_them(self):
        # each piece relit in this process from the grown map, with the rule and without it (the code before F-830):
        # a made wall's lightmap changes on its inside faces and the texels the dilation spreads them to (within 4
        # each way), its shadow map within the field's reach of them (13 texels); a slab and every other piece without
        # inside faces is the same to the bit
        import lightmap_encode as codec
        import lightmap_texels
        import relight
        import shadowmaps
        from scipy import ndimage
        p, scene = self.grown_scene()
        moon = shadowmaps.dominant_lights(p)
        square = np.ones((3, 3), bool)
        for label in ('Open', 'Dark-wall0', 'Dark-floor', 'Lit-roof'):
            with self.subTest(label):
                ci = component_of(p, self.built[label])
                path = p.name(ci)
                new = relight.relight_component(p, path, scene, after=scene, fresh=True)
                with mock.patch.object(lightmap_texels, 'inside_triangles', lambda *a: None):
                    old = relight.relight_component(p, path, scene, after=scene, fresh=True)
                mesh = lightmap_texels.component_mesh(p, ci)
                faces = inside_of(p, ci, mesh)
                self.assertEqual(faces is not None, 'wall' in label or label == 'Open')
                lin = []
                for r in (new, old):
                    colour, directional = codec.decode(r['images']['nac'], r['images']['dmc'], r['scale'])
                    lin.append(colour[..., None, :] * directional[..., :, None])
                changed = ~np.isclose(lin[0], lin[1], rtol=1e-9, atol=1e-12).all((2, 3))
                if faces is None:
                    self.assertFalse(changed.any())
                    for k in ('nac', 'dmc'):
                        np.testing.assert_array_equal(new['images'][k], old['images'][k])
                    self.assertNotIn('insideFaces', new['report']['texels'])
                else:
                    size = [new['report']['atlas'][0], new['report']['atlas'][1]]
                    geo = lightmap_texels.rasterise(mesh, lightmap_texels.world_matrix(p, ci), new['fields'], size)
                    # (with the texels a triangle owning none reads, F-886: those on inside faces take the rule too)
                    more = lightmap_texels.reach(mesh, lightmap_texels.world_matrix(p, ci), new['fields'], size, geo)
                    x0, y0 = geo['rect'][:2]
                    on = np.zeros(changed.shape, bool)
                    for g in (geo, more):
                        sel = faces[g['triangle']]
                        on[g['py'][sel] - y0, g['px'][sel] - x0] = True
                    ring = ndimage.binary_dilation(on, structure=square, iterations=4)
                    self.assertFalse((changed & ~ring).any(), int((changed & ~ring).sum()))
                    self.assertGreater(new['report']['texels']['insideFaces'], 0)
                for sm in shadowmaps.shadow_maps(p, ci):
                    if sm['guid'] not in moon or sm['factor']:
                        continue
                    sn = shadowmaps.fresh_shadow_map(p, ci, sm, moon[sm['guid']], scene.occluder, scene.level_scale)
                    with mock.patch.object(lightmap_texels, 'inside_triangles', lambda *a: None):
                        so = shadowmaps.fresh_shadow_map(p, ci, sm, moon[sm['guid']], scene.occluder, scene.level_scale)
                    differ = np.abs(sn['values'] - so['values']) > 0
                    if faces is None:
                        self.assertFalse(differ.any())
                        continue
                    top, t = shadowmaps.texture_top(p, sm['texture'])
                    g = shadowmaps.sub_samples(p, ci, sm, [t['mips'][0]['width'], t['mips'][0]['height']], upsample=1,
                                               normals_only=True, mesh=mesh)
                    on = np.zeros(differ.shape, bool)
                    sel = faces[g['triangle']]
                    on[g['py'][sel] - sn['y0'], g['px'][sel] - sn['x0']] = True
                    near = ndimage.binary_dilation(on, structure=square, iterations=13)
                    self.assertFalse((differ & ~near).any(), int((differ & ~near).sum()))

    @classmethod
    def grown_scene(cls):
        """The grown map (before the relight) and its scene after the light edits, made once."""
        if getattr(cls, '_grown_scene', None) is None:
            import relight
            from package import Package
            p = Package(cls.grown)
            states = relight.resolve_light_states(p, json.loads(cls.edits.read_text(encoding='utf-8')))
            cls._grown_scene = (p, relight.Scene(p, samples=8, bounce_rays=8, lights=states['after']))
        return cls._grown_scene

    def test_an_inside_face_texel_the_buried_test_misses_takes_the_rule_too(self):
        # (F-884) the buried test misses some of a wall's inside-face texels: each inside face lies against its
        # neighbour fragment's, and a ray meeting the two at once counts as either; a ground through the wall's foot
        # meets them from the front. Before, they were traced through their own wall (black wherever the wall stood
        # between them and the light). Every one of them now takes the rule's light, the direct light through its wall
        import bounce
        import lightmap_encode as codec
        import lightmap_texels
        import relight
        import shadows
        p, scene = self.grown_scene()
        for label in ('Open', 'Dark-wall0'):
            with self.subTest(label):
                ci = component_of(p, self.built[label])
                path = p.name(ci)
                mesh = lightmap_texels.component_mesh(p, ci)
                new = relight.relight_component(p, path, scene, after=scene, fresh=True)
                geo = lightmap_texels.rasterise(mesh, lightmap_texels.world_matrix(p, ci), new['fields'],
                                                new['report']['atlas'])
                inside = inside_of(p, ci, mesh)[geo['triangle']]
                buried = bounce.buried_texels(scene.occluder, geo['world'], geo['frames'], scene.level_scale)
                missed = np.flatnonzero(inside & ~buried)
                self.assertGreater(len(missed), 5)
                # what the rule gives them, worked out here, against what the relight wrote
                work = relight.prepare_component(p, path, after=scene, fresh=True)
                rule = relight.direct_coefficients(scene, work['active'], geo, missed,
                                                   occluder=shadows.Passing(scene.occluder, [ci]))
                x0, y0 = geo['rect'][:2]
                colour, directional = codec.decode(new['images']['nac'], new['images']['dmc'], new['scale'])
                written = (colour * directional.sum(-1, keepdims=True)).sum(-1)[geo['py'] - y0, geo['px'] - x0]
                # (stored as the relight stores it: under the piece's slot scale)
                out = codec.encode(rule)
                dmc = np.clip(out['dmcLinear'] / np.asarray(new['scale']), 0, 1) ** (1 / codec.GAMMA)
                colour, directional = codec.decode(out['nac'], dmc, new['scale'])
                want = (colour * directional.sum(-1, keepdims=True)).sum(-1)
                # Bright faces retain their direct light. The new fill can only lift dark faces.
                bright = rule.sum(axis=1).max(axis=1) >= 0.12
                np.testing.assert_allclose(written[missed][bright], want[bright], rtol=1e-6, atol=1e-9)
                self.assertTrue(np.all(written[missed] + 1e-6 >= want))
                if label == 'Open':
                    # The missed strip can all be directly lit. Compare the whole break with the old direct-only
                    # rule, including the buried faces, without changing the exterior bake.
                    with mock.patch.object(relight, 'wall_break_light', lambda work, parts: parts):
                        previous = relight.relight_component(p, path, scene, after=scene, fresh=True)
                    c, d = codec.decode(previous['images']['nac'], previous['images']['dmc'], previous['scale'])
                    before = (c * d.sum(-1, keepdims=True)).sum(-1)[geo['py'] - y0, geo['px'] - x0]
                    np.testing.assert_allclose(written[~inside], before[~inside], rtol=1e-6, atol=1e-9)
                    self.assertGreater(np.count_nonzero((written > before + 1e-5) & inside), 0, work['mesh'])
                self.assertEqual(new['report']['texels']['insideFaces'], int(inside.sum()))
                # the moon's shadow map: every inside-face sub-sample sees it through the wall, those the buried test
                # misses among them
                import shadowmaps
                moon = shadowmaps.dominant_lights(p)
                (sm,) = [s for s in shadowmaps.shadow_maps(p, ci) if s['guid'] in moon and not s['factor']]
                t = shadowmaps.texture_top(p, sm['texture'])[1]
                g = shadowmaps.sub_samples(p, ci, sm, [t['mips'][0]['width'], t['mips'][0]['height']],
                                           normals_only=True, mesh=mesh)
                on = shadowmaps.inside_samples(p, ci, mesh, g)
                np.testing.assert_array_equal(on, inside_of(p, ci, mesh)[g['triangle']])
                deep = bounce.buried_texels(scene.occluder, g['world'], bounce.tangent_frames(g['normals']),
                                            scene.level_scale)
                self.assertTrue((on & ~deep).any())

    def test_the_texels_a_triangle_owning_none_reads_are_lit_and_nothing_else_changes(self):
        # (F-886) each made piece relit in this process from the grown map, with lightmap_texels.reach and with it
        # giving none (the code before): the texels it gives are written with the piece's light, the dilation spreads
        # them within 4, and no other texel changes
        import lightmap_encode as codec
        import lightmap_texels
        import relight
        from scipy import ndimage
        p, scene = self.grown_scene()
        square = np.ones((3, 3), bool)
        reached = 0
        for label in ('Open', 'Dark-wall0', 'Dark-floor', 'Lit-roof'):
            with self.subTest(label):
                ci = component_of(p, self.built[label])
                path = p.name(ci)
                new = relight.relight_component(p, path, scene, after=scene, fresh=True)
                real = lightmap_texels.reach

                def none(mesh, matrix, fields, size, geo, **k):
                    out = real(mesh, matrix, fields, size, geo, **k)
                    return {k: (v[:0] if isinstance(v, np.ndarray) else v) for k, v in out.items()}
                with mock.patch.object(lightmap_texels, 'reach', none):
                    old = relight.relight_component(p, path, scene, after=scene, fresh=True)
                mesh = lightmap_texels.component_mesh(p, ci)
                size = new['report']['atlas']
                matrix = lightmap_texels.world_matrix(p, ci)
                geo = lightmap_texels.rasterise(mesh, matrix, new['fields'], size)
                more = real(mesh, matrix, new['fields'], size, geo)
                lin = []
                for r in (new, old):
                    colour, directional = codec.decode(r['images']['nac'], r['images']['dmc'], r['scale'])
                    lin.append(colour[..., None, :] * directional[..., :, None])
                changed = ~np.isclose(lin[0], lin[1], rtol=1e-9, atol=1e-12).all((2, 3))
                x0, y0 = geo['rect'][:2]
                on = np.zeros(changed.shape, bool)
                on[more['py'] - y0, more['px'] - x0] = True
                ring = ndimage.binary_dilation(on, structure=square, iterations=4)
                self.assertFalse((changed & ~ring).any(), int((changed & ~ring).sum()))
                n = new['report']['texels'].get('reached', 0)
                self.assertNotIn('reached', old['report']['texels'])
                self.assertLessEqual(n, len(more['px']))
                reached += n
        self.assertGreater(reached, 0)

    def test_only_a_fracturing_mesh_with_an_interior_section_has_inside_faces(self):
        # (F-830) the interior index is a section's (the game's walls: the last); the game's slabs and glass save one
        # past their sections, and a plain mesh has none
        import gen_mesh
        import lightmap_texels
        from package import Package
        p = Package(BAR)
        for actor, has in ((DONOR, True), (FLOOR, False), (ROOF, False), ('XComLevelActor_131', False)):
            with self.subTest(actor):
                ci = component_of(p, actor)
                mesh = lightmap_texels.component_mesh(p, ci)
                faces = lightmap_texels.inside_triangles(p, ci, mesh)
                self.assertEqual(faces is not None, has)
                if has:
                    k = gen_mesh.read(p, p.effective(ci, 'StaticMesh', 0))['fractured']['interior']
                    self.assertEqual(int(faces.sum()), mesh['sections'][k]['count'] // 3)
                    self.assertEqual(mesh['sections'][k]['slot'], k)


if __name__ == '__main__':
    unittest.main()
