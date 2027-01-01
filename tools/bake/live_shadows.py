"""Surface visibility for switchable lamps. The game supplies the light's colour, cone and
attenuation. Each ShadowMap2D stores only the fraction of the source visible at each texel.
Use the same geometry, material, surface offset and source sampling rules as the relight.
"""
import numpy as np
from scipy import ndimage

import albedo
import lightmap_fields
import lightmap_texels
import lightmap_textures
import native_copy
import native_lights
import shadowmaps
import shadows
import sun_bake


def receivers(p, lamps):
    """Static pieces of the edited level in reach. Donors and removed actors cast no shadows."""
    listed = set(native_copy.level_actors(p)) - set(sun_bake.dome_actors(p))
    meshes = {}
    for ci, entry in enumerate(p.exports, 1):
        if entry['outer'] not in listed or p.cls(ci) not in lightmap_fields.COMPONENT_CLASSES:
            continue
        if p.effective(ci, 'StaticMesh', 0) <= 0:
            continue
        box = native_lights.mesh_box(p, ci, meshes)
        near = [lamp for lamp in lamps if native_lights.sphere_meets(lamp['raw'], box)]
        if near:
            yield ci, near


def occluder(p, components):
    """A segment from the lamp to a surface in range stays in its sphere, so only nearby
    meshes need to go into the ray tracer. Glass and other transmitting materials pass light."""
    casters = [ci for ci in components if shadows.is_caster(p, ci)]
    tris, owners, materials = shadows.caster_triangles(p, casters, materials=True)
    resolver = albedo.Albedo(p)
    clear = [m for m in np.unique(materials) if resolver.transmits(int(m))]
    solid = ~np.isin(materials, clear)
    return shadows.Occluder(tris[solid], owners[solid])


def layout(p, ci, lm):
    """Match the stock lightmap's texel density and leave a ring for bilinear filtering.
    A receiver without a texture lightmap can still have a valid lightmap UV channel."""
    if lm['type'] == 2 and all(v > 0 for v in lm['coordinateScale']):
        slot = next((x['index'] for x in lm['slots'] if x['index'] > 0), None)
        if slot:
            # The dimensions are saved in the map. A quick build needs no texture cache.
            width, height = p.own(slot, 'SizeX'), p.own(slot, 'SizeY')
            if width and height:
                return sun_bake.own_layout(lm, (width, height))
    mesh = p.effective(ci, 'StaticMesh')
    resolution = p.effective(mesh, 'LightMapResolution', 32)
    if p.effective(ci, 'bOverrideLightMapRes', False):
        resolution = p.effective(ci, 'OverriddenLightMapRes', resolution)
    side = max(1, (resolution or 32) - 2)
    return sun_bake.own_layout(dict(coordinateScale=(1, 1)), (side, side))


def visibility(occ, lamp, world, normals, level_scale):
    """Sample the finite spherical source on the near side of the lamp. Limit working memory
    for large receivers without changing the samples (the seed is per world position)."""
    light = native_lights.codec_light(lamp)
    seed = shadows.light_seed(light)
    values = np.empty(len(world))
    for start in range(0, len(world), 32768):
        part = slice(start, start + 32768)
        values[part] = shadows.light_visibility(occ, light, world[part], normals[part],
                                                samples=16, seed=seed, level_scale=level_scale)
    return values


def padded(size, x, y, samples):
    """Extend chart colours to their closest unused texels, including the outside ring."""
    width, height = size
    image = np.zeros((height, width), float)
    used = np.zeros_like(image, bool)
    image[y, x], used[y, x] = samples, True
    if not used.all():
        nearest = ndimage.distance_transform_edt(~used, return_distances=False, return_indices=True)
        image = image[tuple(nearest)]
    return image


def maps(p, ci, lm, lamps, occ, level_scale):
    """One rasterisation of the mesh's lightmap UVs for all lamps reaching this component."""
    mesh = lightmap_texels.component_mesh(p, ci)
    matrix = lightmap_texels.world_matrix(p, ci)
    shape = layout(p, ci, lm)
    if mesh['uv'] is None:
        return
    uv = dict(coordinateScale=shape['scale'], coordinateBias=shape['bias'])
    geo = lightmap_texels.rasterise(mesh, matrix, uv, shape['size'], normals_only=True)
    extra = lightmap_texels.reach(mesh, matrix, uv, shape['size'], geo, normals_only=True)
    if len(extra['world']):
        for key in ('px', 'py', 'world', 'normals', 'triangle'):
            geo[key] = np.concatenate([geo[key], extra[key]])
    if not len(geo['world']):
        return
    inside = shadowmaps.inside_samples(p, ci, mesh, geo)
    passing = shadows.Passing(occ, [ci]) if inside is not None else None
    for lamp in lamps:
        values = visibility(occ, lamp, geo['world'], geo['normals'], level_scale)
        if passing is not None:
            values[inside] = visibility(passing, lamp, geo['world'][inside], geo['normals'][inside], level_scale)
        yield lamp, shape, padded(shape['size'], geo['px'], geo['py'], values)


def mips(image):
    """Average in linear visibility and then gamma-encode the shadow factors as the game
    does. Half visible is 186 in a G8 mask, as seen in Bar and Furies (EXP-275)."""
    height, width = image.shape
    for _, _, w, h in lightmap_textures.mip_sizes('PF_G8', width, height):
        small = image.reshape(h, height // h, w, width // w).mean((1, 3))
        yield w, h, (255 * np.clip(small, 0, 1) ** (1 / 2.2)).astype(np.uint8).tobytes()
