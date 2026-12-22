"""Lighting for a New map's starter, in a baked build's scratch copy.

The shell repeats one stock 9 × 9 plane, including its exact rectangle in the lightmap atlas.
The relighter writes into those rectangles, so sharing would repeat the shadows on every copy.
Keep the first reader in place. Move only duplicate readers to cropped copies of the same texels,
without changing actor, component or tile indices. The generated source and its digest stay intact.

The blank's light volume still describes another level, and its static sky is missing.
Fit its existing sample slots to the playing grid and gather light in the completed scene.
"""
import math
import struct

import lighting_records
import lightmap_fields
import lightmap_textures
import native_copy
import package_grow


from starter_surface import PLANE


def planes(p):
    """Live starter floor components and their single texture lightmap."""
    live = set(native_copy.level_actors(p))
    for i, entry in enumerate(p.exports, 1):
        if entry['outer'] not in live or p.cls(i) != 'StaticMeshComponent':
            continue
        if p.name(native_copy.static_mesh(p, i)) != PLANE:
            continue
        lods = lightmap_fields.component_fields(p, i)['lods']
        if len(lods) != 1 or lods[0]['shadowMaps'] or lods[0]['lightmap']['type'] != 2:
            raise ValueError(f'{p.name(i)} has unexpected starter plane lighting')
        yield i, lods[0]['lightmap']


def separate(src, dst):
    """Write a new package only when rectangles are shared. Return the number of planes separated."""
    p = lighting_records.Package(src)
    seen = set()
    grow = None
    count = 0
    for i, lm in planes(p):
        slots = [s for s in lm['slots'] if s['index'] > 0]
        key = tuple(s['index'] for s in slots), tuple(lm['coordinateScale']), tuple(lm['coordinateBias'])
        if not slots or key not in seen:
            seen.add(key)
            continue
        if grow is None:
            grow = package_grow.Grower(str(src))
        boxes, sizes, _ = native_copy.lighting_boxes(p, [i])
        offset = p.exports[i - 1]['off']
        data = bytearray(grow.export_data(i))
        for slot in slots:
            t = slot['index']
            texture = (lightmap_textures.cropped_texture(grow, p, t, boxes[t]) if boxes.get(t)
                       else lightmap_textures.clone_texture(grow, p, t))
            struct.pack_into('<i', data, slot['textureOffset'] - offset, texture)
        t = slots[0]['index']
        if boxes.get(t):
            scale, bias = lightmap_textures.moved_record(lm['coordinateScale'], lm['coordinateBias'], sizes[t], boxes[t])
            struct.pack_into('<2f', data, lm['coordinateScaleOffset'] - offset, *scale)
            struct.pack_into('<2f', data, lm['coordinateBiasOffset'] - offset, *bias)
        grow.relocate(i, bytes(data))
        count += 1
    if grow:
        grow.write(str(dst))
    return count


def _grass_samples(p, indices, scale, bias, corners):
    """The complete bilinear footprint of the inset top in both stock lightmaps."""
    import numpy as np
    samples, sides = [], []
    for index in indices:
        _, width, height = lightmap_textures.top_mip_raw(p, index)
        size = np.array([width, height])
        # The stock chart occupies a 64-texel square with a one-texel border.
        origin = size * bias
        if (not np.array_equal(size * scale, [62, 62]) or not np.array_equal(origin, np.floor(origin))
                or not np.all((origin >= 1) & (origin + 62 < size))):
            return None
        points = corners * 62 - .5
        lo, hi = np.floor(points.min(axis=0)).astype(int), np.ceil(points.max(axis=0)).astype(int) + 1
        if not (np.all(lo >= 0) and np.all(hi <= 62)):
            return None
        x, y = origin.astype(int)
        rgb = lightmap_textures.top_mip_rect(p, index, x, y, x+62, y+62)
        samples.append(rgb[lo[1]:hi[1], lo[0]:hi[0]].reshape(-1, 3))
        # A bias redirects the whole chart. Exclude the original top (before
        # the two-texel inset) when comparing the side and bottom lighting.
        other = np.ones((62, 62), bool)
        other[max(0, lo[1]-2):hi[1]+2, max(0, lo[0]-2):hi[0]+2] = False
        sides.append(rgb[other])
    rgb = np.hstack(samples)
    median = np.median(rgb, axis=0)
    # Only an actual dark patch in the directional map justifies changing a reader's bias.
    shadow = np.any(samples[1].mean(axis=1) < .2)
    return median, float(np.abs(rgb - median).max()), shadow, np.hstack(sides)


def quick_biases(p, records, corners):
    """Select a clean rectangle on the same atlases for a Quick build's original grass.

    Some stock rectangles retain the shadows of scenery removed when preparing the starter.
    Moving the chart on those would move the shadows too. A reader with no verified match
    keeps the original drawing mesh. Repeated planes share one measurement.
    """
    import numpy as np
    corners = np.asarray(corners, np.float16).astype(float)  # as written in the drawing mesh
    groups = {}
    for ci, lm in records.items():
        indices = tuple(s['index'] for s in lm['slots'])
        if len(indices) == 3 and min(indices[:2]) > 0 and indices[2] == 0:
            key = indices[:2], tuple(lm['coordinateScale'])
            groups.setdefault(key, {}).setdefault(tuple(lm['coordinateBias']), []).append(ci)
    chosen = {}
    for (indices, scale), biases in groups.items():
        try:
            samples = {b: _grass_samples(p, indices, scale, b, corners) for b in biases}
        except (OSError, KeyError, ValueError, struct.error):
            continue
        # An open rectangle can differ by one DXT1 interpolation step in red (214 to 217).
        clear = sorted((s[1], b) for b, s in samples.items()
                       if s is not None and np.min(s[0]) > .5 and s[1] <= 3.01 / 255)
        for bias, sample in samples.items():
            if sample is None:
                continue
            median, _, shadow, sides = sample
            if shadow:
                matches = [b for _, b in clear if np.max(np.abs(samples[b][0] - median)) <= 1/255]
                target = min(matches, key=lambda b: np.abs(samples[b][3] - sides).mean(), default=None)
            else:
                target = bias if any(b == bias for _, b in clear) else None
            if target is not None:
                chosen.update((ci, target) for ci in biases[bias])
    return chosen


def pad_top(images, points):
    """Keep the bilinear footprint of the private grass chart clear of the thin side charts.

    points gives the four UV1 corners in texels of this component's local rectangle. Extend
    the nearest top texels into just the empty gutter that the top actually samples.
    """
    import numpy as np
    lo, hi = points.min(axis=0), points.max(axis=0)
    xs, ys = [np.arange(math.floor(a), math.ceil(b)+1) for a, b in zip(lo, hi)]
    u, v = [np.clip(axis, math.ceil(a), math.floor(b)) for axis, a, b in zip((xs, ys), lo, hi)]
    for key in ('nac', 'dmc'):
        img = images[key]
        img[np.ix_(ys, xs)] = img[np.ix_(v, u)]


def sky_environment(colour, brightness, sun):
    """Estimate the missing static sky from the runtime sky and the directional light, both in the authored pose.

    The runtime sky alone is a poor guide to daylight (the moon's sky is often brighter). Interpolate the
    stock URB_Bar and URB_TruckStop_EWI Lightmass colours by the brightness of the directional light. Keep
    the hue and strength of changes to the upper sky relative to the corresponding time-of-day defaults.
    """
    import numpy as np
    import lightmap_encode as codec
    moon = codec.linear_colour(np.array([66, 69, 136]) / 255).mean() * 1.1
    day = codec.linear_colour(np.array([255, 250, 180]) / 255).mean()
    t = np.clip((np.mean(sun) - moon) / (day - moon), 0.0, 1.0)
    reference = (1 - t) * np.array([89, 107, 160]) + t * np.array([125, 129, 108])
    static = (1 - t) * np.array([64, 69, 97]) + t * np.array([187, 185, 214])
    tint = np.asarray(colour[:3]) * 255 / reference
    return [*np.minimum(255, static * tint).tolist(), float(brightness / (0.75 - 0.25 * t))]


def environment(p, settings):
    """Only the ordinary directional starter with its imported upper sky needs this fallback."""
    import lightmap_encode as codec
    if 'EnvironmentColor' in settings:
        return None
    live = native_copy.level_actors(p)
    sky = sun = None
    for i in live:
        if p.cls(i) == 'DominantDirectionalLight':
            return None
        if p.cls(i) not in ('SkyLight', 'DirectionalLight'):
            continue
        ci = p.effective(i, 'LightComponent')
        if not ci:
            continue
        colour = p.effective(ci, 'LightColor', [1., 1., 1.])
        brightness = 0.0 if p.effective(ci, 'bEnabled') is False else p.effective(ci, 'Brightness', 1.0)
        if p.cls(i) == 'SkyLight':
            sky = colour, brightness
        else:
            sun = brightness * codec.linear_colour(colour)
    return sky_environment(*sky, sun) if sky is not None and sun is not None else None


def sample_grid(grid, count):
    """Cell centres and overlapping influence spheres covering the entire playable box with exactly count samples.

    Divide the slots between horizontal layers, then rows, allowing partial rows on rectangular grids. Keep
    the lowest layer near the soldiers. The radius reaches beyond the farthest corner even between layers.
    """
    import numpy as np
    origin = np.array([grid[k] for k in ('ox', 'oy', 'oz')])
    size = np.array([grid['nx'] * 96, grid['ny'] * 96, grid['nz'] * 64])
    width, depth, height = map(float, size)
    layers = min(count, max(1, round((height ** 2 * count / (width * depth)) ** (1/3))))
    zs = (np.arange(layers) + 0.5) * height / layers
    zs[0] = min(zs[0], 96.)
    cuts = [0., *((zs[1:] + zs[:-1]) / 2), height]
    xyzr = []
    for k, z in enumerate(zs):
        dz = max(z - cuts[k], cuts[k + 1] - z)
        n = count // layers + (k < count % layers)
        rows = min(n, max(1, round(math.sqrt(n * depth / width))))
        dy = depth / rows
        for row in range(rows):
            columns = n // rows + (row < n % rows)
            dx = width / columns
            radius = 1.2 * math.hypot(dx / 2, dy / 2, dz)
            xyzr.extend(((x + 0.5) * dx, (row + 0.5) * dy, z, radius) for x in range(columns))
    points = np.array(xyzr)
    points[:, :3] += origin
    return [*origin.tolist(), *(origin + size).tolist()], points


def rgbe(rgb):
    """Linear RGB to a volume sample's shared-exponent FColor, saved in B, G, R, exponent order."""
    peak = max(rgb)
    if peak < 1e-32:
        return (0, 0, 0, 0)
    exponent = math.frexp(peak)[1]
    return (*(int(255 * math.ldexp(c, -exponent)) for c in reversed(rgb)), exponent + 128)


def probe_colours(world, points):
    """The upper hemisphere's visible sky, the lower one's diffuse reflection and their ambient fill.

    Approximate the two lobes along the vertical axis. Use the same casters, materials, lights and visibility
    tests as the surface gather. The volume's sky is linear colour, before the surface integrator's scale.
    """
    import numpy as np
    import bounce
    up = bounce.hemisphere_directions(64)
    rays = np.tile(up, (len(points), 1))
    origins = np.repeat(points, len(up), axis=0)
    weights = up[:, 2] / up[:, 2].sum()
    visible = world.occluder.first_hit(origins, rays)['triangle'] < 0
    sky = (visible.reshape(len(points), -1) @ weights)[:, None] * (world.environment / bounce.ENVIRONMENT_SCALE)
    hits = world.occluder.first_hit(origins, -rays)
    h = hits['front']
    reflected = np.zeros_like(origins)
    if h.any():
        idx = hits['triangle'][h]
        a, b, c = world.triangles[idx].transpose(1, 0, 2)
        normal = np.cross(b - a, c - a)
        normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
        direct = bounce.direct_irradiance(world.occluder, world.lights, hits['point'][h] + 0.5 * normal, normal)
        reflected[h] = world.albedo_per_triangle[idx] * direct
    indirect = np.einsum('nki,k->ni', reflected.reshape(len(points), -1, 3), weights)
    # Open stock samples have about three quarters of the summed lobes as ambient (Bar and Truck Stop).
    return indirect, sky, 0.75 * (indirect + sky)


def volume_edit(p, world):
    """A fixed-size edit of the starter's empty-sky samples. Leave any working volume alone."""
    volume = lighting_records.light_volume(p, p.by_name['TheWorld.PersistentLevel'])
    if any(any(s[12:15]) or not s[-1] for s in volume['samples']):
        return None
    bounds, points = sample_grid(native_copy.level_grid(p), len(volume['samples']))
    colours = probe_colours(world, points[:, :3])
    # Indirect from below, environment from above. Keep the no-dominant-light mark as on the blank.
    samples = [(*point, 255, 128, 0, 128, *rgbe(low), *rgbe(high), *rgbe(fill), 1)
               for point, low, high, fill in zip(points, *colours)]
    return (*lighting_records.volume_edit(volume, bounds, samples), 'starter lighting volume')


def verify_volume(path, edit):
    """Locate the complete volume again in the written package and check every field including its bounds."""
    p = lighting_records.Package(path)
    volume = lighting_records.light_volume(p, p.by_name['TheWorld.PersistentLevel'])
    at = volume['offset']
    if p.data[at:at + len(edit[1])] != edit[1]:
        raise ValueError('The starter lighting volume did not read back as written')
