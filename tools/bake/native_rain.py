"""Add the game's continuous rain to a New map after the lighting has been baked.

The controller needs WorldInfo's dominant light. The starter uses a regular directional
light, so give the controller its own unlit reference and keep the map's light intact.
The game supplies the effects. The project's background sound remains in charge of audio.
"""
import math
import struct

import lighting_records
import native_copy
import native_lights
from package import Package
import schema
import shell
import transplant
import world_grid


DONOR = 'Act1_IntroLevel'
ACTORS = ('DominantDirectionalLight', 'XComRainVolume', 'XComWeatherControl')
SHADOWS = ('CastShadows', 'CastStaticShadows', 'CastDynamicShadows')
SCALE, OPACITY = 1., .3       # ModerateStorm


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def single(p, cls):
    live = set(shell.actors(p, cls)) & shell.listed(p)
    require(len(live) == 1, f'{p.path.name} needs one live {cls}, found {len(live)}')
    return live.pop()


def bounds(grid):
    """Include the camera beyond the rim, moving effects above the map and scenery below it."""
    low = (grid['tx'] - 12*96, grid['ty'] - 12*96, grid['tz'] - 20*64)
    extent = ((grid['nx'] + 24)*96, (grid['ny'] + 24)*96, (grid['nz'] + 38)*64)
    return low, extent


def check_defaults(p):
    # The hidden cube's pivot is at the minimum corner. Its default component is scaled to 640 units.
    c = p.by_name['Default__XComRainVolume.StaticMeshComponent0']
    m = p.own(c, 'StaticMesh')
    require(p.name(m) == 'FX_Weather.cube_offset' and p.own(c, 'HiddenGame'), 'Unexpected rain volume mesh')
    box = struct.unpack_from('<6f', p.data, p.properties(m)[1])
    require(box == (.5,)*6 and p.own(c, 'Scale') == 640, 'Unexpected rain volume bounds')
    wc = p.by_name['Default__XComWeatherControl']
    for key, name in [('m_kDLightTemplate', 'RainDirectional'), ('m_kSplashTemplate', 'P_Splashes'),
                      ('m_kDirectionalLightMI', 'RaindropsDirectional'), ('m_kSplashMI', 'MPar_Splashes')]:
        require(p.name(p.own(wc, key)).endswith('.' + name), 'Missing rain resource ' + key)


def adjust(g, walker, idx, start, values, data=None):
    if data is None:
        data = bytearray(g.export_data(idx))
    for key, kind, subtype, raw in values:
        data = native_lights.set_property(walker, g, data, start, key, kind, subtype, raw)
    g.relocate(idx, bytes(data))


def number(name, value):
    return name, 'FloatProperty', None, struct.pack('<f', value)


def vector(name, values):
    return name, 'StructProperty', 'Vector', struct.pack('<3f', *values)


def unlit(g, walker, dp, component, idx):
    """Remove the donor's entire shadow buffer and the associated projection metadata."""
    first = native_lights.props_start(dp, component)
    data = g.export_data(idx)
    prefix = 4 + 2 * struct.unpack_from('<i', data)[0]
    head = next(walker.walk(data, first, len(data)), None)
    require(4 <= prefix <= first and head and head[:2] == ('DominantLightShadowInfo[0]', 'StructProperty')
            and head[3] == first + 32, 'Unexpected directional shadow metadata in ' + DONOR)
    clean = bytearray(bytes(4) + data[prefix:first] + data[head[3]+head[4]:])
    adjust(g, walker, idx, 4 + first - prefix, [number('Brightness', 0)] +
           [(k, 'BoolProperty', None, bytes(1)) for k in SHADOWS], clean)


def verify(out, src, mapping, low, extent):
    world = single(out, 'WorldInfo')
    light, volume, control = [single(out, c) for c in ACTORS]
    comp = out.own(light, 'LightComponent')
    require(set(mapping.values()) == {light, comp, volume, control}
            and out.cls(comp) == 'DominantDirectionalLightComponent' and out.exports[comp-1]['outer'] == light,
            'Unexpected rain component links')
    require(shell.listed(out) == shell.listed(src) | {light, volume, control}, 'Unexpected change to the actor list')
    require(out.own(world, 'm_kDominantDirectionalLight') == light and out.own(world, 'StormIntensity') == 'Custom',
            'Missing rain activation settings')
    for key, value in [('RainScale', SCALE), ('RainOpacity', OPACITY),
                       ('ThunderClapProbability', -1), ('RainSoundIntensity', 0)]:
        require(math.isclose(out.own(world, key), value, abs_tol=.0001), 'Incorrect ' + key)
    require(out.own(comp, 'Brightness') == 0 and all(out.own(comp, k) is False for k in SHADOWS)
            and not out.own(comp, 'DominantLightShadowInfo') and not lighting_records.dominant_shadow_map(out, comp)['depths'],
            'Rain reference light still has brightness or shadows')
    require(math.dist(out.own(volume, 'Location'), low) < .01
            and math.dist([n*640*out.own(volume, 'DrawScale') for n in out.own(volume, 'DrawScale3D')], extent) < .01,
            'Unexpected rain volume bounds')
    require(world_grid.container_of(out)[1] == world_grid.container_of(src)[1], 'Rain changed tactical data')
    require(len(out.exports) == len(src.exports) + 4, 'Unexpected number of rain exports')
    before, after = memoryview(src.data), memoryview(out.data)
    for idx, orig in enumerate(src.exports, 1):
        if idx in (world, src.by_name[shell.LEVEL]):
            continue
        other = out.exports[idx-1]
        require(before[orig['off']:orig['off']+orig['size']] == after[other['off']:other['off']+other['size']],
                'Rain changed an unrelated export ' + src.name(idx))


def apply(source, target, cooked):
    """Write a separate package. Only a successful readback lets the caller replace its staged map."""
    check_defaults(Package(cooked / 'XComGame.upk'))
    path = cooked / (DONOR + '.upk')
    digest = transplant.sha256(path)
    scripts = schema.build(cooked, ('Core', 'Engine', 'XComGame'))
    donor = transplant.Donor(path, schema.Schema(scripts))
    dp = donor.p
    dest = transplant.Destination(source)
    p, g = dest.p, dest.g
    world, sun = single(p, 'WorldInfo'), single(p, 'DirectionalLight')
    require(not any(shell.actors(p, c) for c in ACTORS) and not p.own(world, 'm_kDominantDirectionalLight'),
            'The map already has weather or a dominant directional light')
    roots = [single(dp, c) for c in ACTORS]
    light, volume, control = roots
    component = dp.own(light, 'LightComponent')
    require(dp.cls(component) == 'DominantDirectionalLightComponent', 'Unexpected light in ' + DONOR)
    expected = set(roots + [component])
    plan = transplant.closure(donor, roots, dest)
    require(set(plan.bring) == expected and not plan.cut, 'Rain transfer would pull unrelated assets')
    mapping = transplant.bring(g, dest, donor, roots)['mapping']
    require(set(mapping) == expected, 'Unexpected rain exports')
    native_copy.add_to_level(g, p, [mapping[k] for k in roots])
    walker = native_copy.Walker(p, g)
    low, extent = bounds(native_copy.level_grid(p))
    adjust(g, walker, mapping[volume], native_lights.props_start(dp, volume), [
        vector('Location', low), number('DrawScale', 1), vector('DrawScale3D', [e/640 for e in extent])])
    center = [lo + size/2 for lo, size in zip(low, extent)]
    adjust(g, walker, mapping[control], native_lights.props_start(dp, control), [vector('Location', center)])
    adjust(g, walker, mapping[light], native_lights.props_start(dp, light), [
        vector('Location', p.own(sun, 'Location')),
        ('Rotation', 'StructProperty', 'Rotator', struct.pack('<3i', *p.own(sun, 'Rotation')))])
    unlit(g, walker, dp, component, mapping[component])
    adjust(g, walker, world, native_lights.props_start(p, world), [
        ('m_kDominantDirectionalLight', 'ObjectProperty', None, struct.pack('<i', mapping[light])),
        ('StormIntensity', 'ByteProperty', 'StormIntensity_t', struct.pack('<ii', g.name('Custom'), 0)),
        number('RainOpacity', OPACITY), number('RainScale', SCALE),
        ('RainSoundIntensity', 'IntProperty', None, struct.pack('<i', 0)), number('ThunderClapProbability', -1)])
    g.write(str(target))
    verify(Package(target), p, mapping, low, extent)
    return dict(donor=DONOR, sha256=digest, scripts=scripts['packages'], scale=SCALE, opacity=OPACITY,
                volumeMinimum=list(low), volumeSize=list(extent))
