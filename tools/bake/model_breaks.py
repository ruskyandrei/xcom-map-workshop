"""A placed model that breaks in battle (the asset library plan, 32 and 32.8: stage B0), written by the Build on the
model's copy (frac_walls.add_walls, a model whose request's `build` carries `breaks`; without it nothing here runs and
the model is built as the plain piece it was).

The game's own props break by their events (findings F-610 to F-615): an `XComDestructibleActor` whose toughness gives
its hit points, and on being destroyed its `DestroyedEvents` run (a mesh change first: `Hide`, or `SwapStaticMesh` to a
wreck; then effects, sounds and blasts); at three quarters of its health or less its `DamagedEvents` (a car's fire and
the damage over time that blows it up a turn later). A model that breaks is made so, by the breaking cover block's
recipe (cover_blocks.BREAKING, F-101): its copy retyped to `XComDestructibleActor` with no archetype (the class
default, as 3,482 of the game's props and every cover block), its component's archetype the class default's
`StaticMeshComponent0`; what its old archetypes gave the actor and the component that the class defaults would change
is written on them (the piece keeps its flags, its collision and its look); a toughness of its own under the actor;
`bDestroysSurroundingArea` saved off (no game prop saves it: they all damage the place they stood when they break; a
model damages nothing but by the blast its request names); its events and their actions under the actor, each saving
what the game's own save (an event its `Turns` where it waits a turn, else its `Action` alone).

    check(breaks)                   the request, or ValueError naming what is wrong:
        {version: 1, health: hit points (1 to 10,000), invincible: true for one that never breaks (its health kept),
         wreck: {asset, digest} (a model of the asset library, made as any model's at the placement's signed scale,
         one mesh, with its own collision and materials) or absent (the model is hidden: Hide),
         light: 'none' (the wreck's destroyed record with no lightmap, as the UFO maps' alien cover saves 310 of
         theirs: F-611) or 'even' (one texel of the nearest lit piece of the map, and one of its shadow map),
         destroyed: [event], damaged: [event]}; an event is one of
         {kind 'effect', system: a ParticleSystem's path in the map, params: {colors: {name: [r, g, b, a]},
          scalars: {name: value}, size: true (Size_X/Y/Z the model's half extents)} (an EmitterInstanceParameterSet
          under the action, the game's templates' way), position: [x, y, z] (PositionAdjustment)},
         {kind 'sound', cue: a SoundCue's path in the map},
         {kind 'blast', radius, amount, offset: [x, y, z] (RadialDamage in the actor's frame)},
         {kind 'burn', amount, turns} (DamageOverTime of explosion damage, its event waiting `turns` turns)
    wreck_mesh(models, item)        {name: the names loop's entry} for the wreck's mesh (sections after the model's
                                    slots: the component's Materials are the model's and then the wreck's, the swap
                                    keeping them, OVERRIDE_Keep); item['wreck'] says what it is
    join_materials(items, extra)    each breaking model's Materials with its wreck's slots after its own
    make(g, p, walker, item, comp_old, comp_new, made, dominant, matrix)
                                    the actor retyped and its events written; returns the Build's record
    describe(q, actor)              what a built package holds of a breaking model (tests, the trial's read-back)
    expand(preset, box)             a preset's events (EFFECTS, BLASTS) for a model of the mesh-frame box `box`

Several cuts (a model over the corner limit is several meshes on several actors): each cut is made so, and the
Build's break groups link them (native_copy.link_children: AffectedChildren both ways, F-612); the first cut carries
the wreck, its effects and blasts, the others hide (the trial's script asks so: B0 builds no compiler path).
"""
import math
import struct

import cover_blocks
import light_factory

VERSION = 1
LIGHTS = ('none', 'even')
KINDS = ('effect', 'sound', 'blast', 'burn')
MAX_HEALTH = 10000
OBJECT_FLAGS = 0x0007000100000000      # an object under a placed actor, as the game's own actions, cues and toughness
CLASS = 'XComGame.XComDestructibleActor'
ACTION_PATH = 'XComGame.XComDestructibleActor_Action_%s'
CLASSES = dict(hide='Hide', swap='SwapStaticMesh', effect='PlayEffectCue', sound='PlaySoundCue', blast='RadialDamage',
               burn='DamageOverTime')
IMPORTS = [
    ['XComGame', 'Core', 'Package'],
    ['Engine', 'Core', 'Package'],
    [CLASS, 'Core', 'Class'],
    ['XComGame.Default__XComDestructibleActor', 'XComGame', 'XComDestructibleActor'],
    ['XComGame.Default__XComDestructibleActor.StaticMeshComponent0', 'Engine', 'StaticMeshComponent'],
]
SUBOBJECTS = dict(meshCue='XComGame.StaticMeshCue', effectCue='XComGame.EffectCue',
                  params='Engine.EmitterInstanceParameterSet', explosion='XComGame.XComDamageType_Explosion')
# what the actor's and component's old archetypes save that is never carried over: their own subobjects, the place,
# the class's own tag
SKIP_ACTOR = ('FloorComponent', 'StaticMeshComponent', 'CollisionComponent', 'Components', 'LightEnvironment',
              'Location', 'Rotation', 'DrawScale', 'DrawScale3D', 'Tag', 'bDirtyComponents', 'Layer')
SKIP_COMPONENT = ('StaticMesh', 'Materials', 'ReplacementPrimitive')
# the actor's settings whose class default the retype changes (XComLevelActor's against XComDestructibleActor's:
# research/native/piece-flags.md, the decompiled defaults): kept as the piece had them
CHANGED_DEFAULTS = {'bPathColliding': (True, False), 'bCanClimbOnto': (True, False)}

# The presets (the asset library plan, 32.8; F-613, F-614): each the game's own effect, its sound and its parameter set
# (the colours and amounts the game's props of that kind save, read from URB_Bar on 18 December 2026; Size_X/Y/Z the
# model's half extents, as the game's sets give their prop's)
_STD = dict(DIF_Exponent=2.2, Machine_Innards=1.0)
EFFECTS = {
    'dust': dict(system='FX_Destructible_Templates.Masonry', sounds=['SoundAmbience.StoneRubbleMediumCue'],
                 colors=dict(Chunk_Color=(0xa3, 0xa1, 0x9b, 255), Chunk_B_Color=(0x7d, 0x7b, 0x7a, 255),
                             Dust_Color=(0xa0, 0x9e, 0x98, 255)),
                 scalars=dict(_STD, Spawn=0.5, Chunks=1.0, panels=1.0)),
    'metal': dict(system='FX_Destructible_Templates.Metal', sounds=['SoundAmbience.DebrisMetalCue'],
                  colors=dict(Chunk_Color=(0x17, 0x21, 0x32, 255), Chunk_B_Color=(0x20, 0x29, 0x41, 255),
                              Dust_Color=(0x55, 0x55, 0x55, 0)),
                  scalars=dict(_STD, Spawn=0.75, Chunks=0.5, panels=0.5)),
    'splinters': dict(system='FX_Destructible_Templates.Wood', sounds=['SoundAmbience.DebrisWoodMediumCue'],
                      colors=dict(Chunk_Color=(0x75, 0x46, 0x2b, 255), Chunk_B_Color=(0x4e, 0x30, 0x1e, 255),
                                  Dust_Color=(0x6c, 0x69, 0x68, 255)),
                      scalars=dict(_STD, Spawn=0.25, Extra_Dust=0.5, Chunks=1.0, panels=1.0)),
    'glass': dict(system='FX_Destructible_Templates.Glass', sounds=['SoundAmbience.GlassBreakBuildingWindowCue'],
                  colors=dict(Chunk_Color=(0xcc, 0xcb, 0xc6, 255), Chunk_B_Color=(255, 255, 255, 0),
                              Dust_Color=(0x55, 0x55, 0x55, 0)),
                  scalars=dict(_STD, Spawn=2.0, Chunks=1.0, panels=1.0)),
    # (the game's sparks are a system of their own, played with a machine's debris: P_Sparks_Burst with
    # Machine_Human on the install's sparking props)
    'sparks': dict(system='FX_Environmental_XPack.P_Sparks_Burst', sounds=['SoundFX.ElectricalSparkCue',
                                                                           'SoundAmbience.DebrisMetalCue'],
                   also=dict(system='FX_Destructible_Templates.Machine_Human',
                             colors=dict(Chunk_Color=(0x12, 0x14, 0x17, 255), Chunk_B_Color=(255, 255, 255, 0),
                                         Dust_Color=(0x55, 0x55, 0x55, 0)),
                             scalars=dict(_STD, Spawn=1.0, Chunks=1.0, panels=0.75))),
    # (a fire that burns where it stood: the gas pump's and forklift's fill fire, with the looping car fire's sound)
    'fire': dict(system='FX_Fire_Dynamic.P_Fire_Fill', sounds=['SoundAmbience.FireCarTruckCue']),
}
# Blasts by size (F-614): the radius and damage of the game's own, their explosion and sound, and whether it burns a
# turn first as the vehicles do (the damaged state's fire, its sound and a damage over time of 1000 a turn later)
FIRE = dict(system='FX_Fire_Dynamic.P_Fire_DamagedVehicle', sound='SoundAmbience.FireCarTruckCue')
BLASTS = {
    'small': dict(blasts=[(96.0, 3.0, (0.0, 0.0, 0.0))], burns=False, sound='SoundAmbience.PropaneExplosionCue',
                  system='FX_Destruction_Archetypes.Cover_Destruction_Specific.Generator_96x96'),
    'car': dict(blasts=[(165.0, 6.0, (-120.0, 0.0, 0.0)), (165.0, 6.0, (120.0, 0.0, 0.0))], burns=True,
                system='FX_Vehicle_Destruction.P_Car_Explosion', sound='SoundAmbience.CarExplosionCue'),
    'large': dict(blasts=[(195.0, 15.0, (-150.0, 0.0, 0.0)), (195.0, 15.0, (0.0, 0.0, 0.0)), (195.0, 15.0, (150.0, 0.0, 0.0))],
                  burns=True, system='FX_Vehicle_Destruction.P_Car_Explosion', sound='SoundAmbience.CarExplosionCue'),
}


class BreakError(ValueError):
    """What a model can't be made to break as, with words that say what to do."""


# ---------------------------------------------------------------------------------------------------- the request
def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _vector(v):
    return isinstance(v, (list, tuple)) and len(v) == 3 and all(_number(x) for x in v)


def _event(e, where):
    if not isinstance(e, dict) or e.get('kind') not in KINDS:
        raise BreakError('%s: an event is one of %s' % (where, ', '.join(KINDS)))
    k = e['kind']
    if k == 'effect':
        if not isinstance(e.get('system'), str) or not e['system']:
            raise BreakError('%s: an effect names its particle system' % where)
        params = e.get('params')
        if params is not None:
            if not isinstance(params, dict) or set(params) - {'colors', 'scalars', 'size'}:
                raise BreakError('%s: an effect\'s params are {colors, scalars, size}' % where)
            for name, c in (params.get('colors') or {}).items():
                if not (isinstance(c, (list, tuple)) and len(c) == 4 and all(isinstance(x, int) and 0 <= x <= 255 for x in c)):
                    raise BreakError('%s: the colour %s is [r, g, b, a] of 0 to 255' % (where, name))
            if not all(_number(v) for v in (params.get('scalars') or {}).values()):
                raise BreakError('%s: an effect\'s scalars are numbers' % where)
        if e.get('position') is not None and not _vector(e['position']):
            raise BreakError('%s: an effect\'s position is [x, y, z]' % where)
    elif k == 'sound':
        if not isinstance(e.get('cue'), str) or not e['cue']:
            raise BreakError('%s: a sound names its cue' % where)
    elif k == 'blast':
        if not (_number(e.get('radius')) and e['radius'] > 0 and _number(e.get('amount')) and e['amount'] >= 0):
            raise BreakError('%s: a blast has a radius over 0 and a damage of 0 or more' % where)
        if e.get('offset') is not None and not _vector(e['offset']):
            raise BreakError('%s: a blast\'s offset is [x, y, z]' % where)
    else:
        if not (isinstance(e.get('amount'), int) and not isinstance(e['amount'], bool) and e['amount'] > 0
                and isinstance(e.get('turns', 1), int) and 0 <= e.get('turns', 1) <= 10):
            raise BreakError('%s: a burn has a whole damage over 0 and waits 0 to 10 turns' % where)


def check(breaks):
    """The request (the module's notes), or BreakError."""
    if not isinstance(breaks, dict) or breaks.get('version') != VERSION:
        raise BreakError('a model that breaks says {version: %d, health, ...}' % VERSION)
    known = {'version', 'health', 'invincible', 'wreck', 'light', 'destroyed', 'damaged'}
    if set(breaks) - known:
        raise BreakError('a model that breaks has no %s' % ', '.join(sorted(set(breaks) - known)))
    h = breaks.get('health')
    if not (isinstance(h, int) and not isinstance(h, bool) and 1 <= h <= MAX_HEALTH):
        raise BreakError('a model that breaks has its hit points, 1 to %d' % MAX_HEALTH)
    if not isinstance(breaks.get('invincible', False), bool):
        raise BreakError('invincible is true or false')
    w = breaks.get('wreck')
    if w is not None and not (isinstance(w, dict) and isinstance(w.get('asset'), str) and isinstance(w.get('digest'), str)
                              and len(w['digest']) == 64):
        raise BreakError('a wreck names its asset and its content digest')
    if breaks.get('light', 'none') not in LIGHTS:
        raise BreakError('a wreck\'s light is one of %s' % ', '.join(LIGHTS))
    for state in ('destroyed', 'damaged'):
        events = breaks.get(state) or []
        if not isinstance(events, list):
            raise BreakError('%s is a list of events' % state)
        for k, e in enumerate(events):
            _event(e, '%s event %d' % (state, k + 1))
            if e['kind'] == 'burn' and state != 'damaged':
                raise BreakError('a burn is a damaged event: the model burns, then the damage destroys it')
    return breaks


# ---------------------------------------------------------------------------------------------------- the presets
def _effect(spec, box, position=None):
    out = dict(kind='effect', system=spec['system'])
    if spec.get('colors') or spec.get('scalars'):
        out['params'] = dict(colors={k: list(v) for k, v in (spec.get('colors') or {}).items()},
                             scalars=dict(spec.get('scalars') or {}), size=True)
    if position is not None:
        out['position'] = [float(v) for v in position]
    return out


def expand(effect=None, blast=None, box=None):
    """dict(destroyed, damaged): the events of an effect preset (EFFECTS) and a blast preset (BLASTS) for a model of the
    mesh-frame box `box` ([x0, x1, y0, y1, z0, z1]). The blast's offsets are in the actor's frame, from its pivot; a
    burning one's fire stands in the model's middle, a third of its height up."""
    destroyed, damaged = [], []
    if effect:
        spec = EFFECTS[effect]
        destroyed.append(_effect(spec, box))
        if spec.get('also'):
            destroyed.append(_effect(spec['also'], box))
        destroyed += [dict(kind='sound', cue=c) for c in spec['sounds']]
    if blast:
        spec = BLASTS[blast]
        destroyed.append(dict(kind='effect', system=spec['system']))
        destroyed.append(dict(kind='sound', cue=spec['sound']))
        destroyed += [dict(kind='blast', radius=r, amount=a, offset=list(o)) for r, a, o in spec['blasts']]
        if spec['burns']:
            up = (box[5] - box[4]) / 3 if box else 0.0
            damaged += [dict(kind='effect', system=FIRE['system'], position=[0.0, 0.0, round(up, 1)]),
                        dict(kind='sound', cue=FIRE['sound']), dict(kind='burn', amount=1000, turns=1)]
    return dict(destroyed=destroyed, damaged=damaged)


def assets_of(breaks):
    """The paths of the effects and sounds a request plays (what the map must hold: transplant's breakAssets)."""
    out = []
    for state in ('destroyed', 'damaged'):
        for e in breaks.get(state) or []:
            path = e.get('system') or e.get('cue')
            if path and path not in out:
                out.append(path)
    return out


# ---------------------------------------------------------------------------------------------------- the wreck
def wreck_mesh(models, item):
    """The wreck's mesh of a breaking model's item (the module's notes): {} where it has none."""
    import asset_refs
    import made_model
    gen = item['generated']
    b = gen['build']['breaks']
    w = b.get('wreck')
    if not w:
        return {}
    if models.assets is None:
        raise BreakError('the Build was given no captured assets, so it can\'t make the wreck %s' % w['asset'])
    m = models.assets.model(w['asset'])
    if m['digest'] != w['digest']:
        raise BreakError('the wreck %s is not the content it was compiled with: compile it again' % w['asset'])
    record = m['record']
    scale = asset_refs.scale_of(gen)
    mode, density = record['collision']['mode'], float(record['light']['density'])
    charts = record['light'].get('charts', 'auto')
    key = made_model.variant_key(w['digest'], scale, mode, density)
    geo = models.assets.geometry(w['asset'])
    lay = made_model.layout(geo, scale, density, key, charts)
    if len(lay['cuts']) != 1:
        raise BreakError('the wreck %s is made as %d meshes: a wreck is one mesh (fewer corners, or a lower light '
                         'density)' % (w['asset'], len(lay['cuts'])))
    box = made_model.local_box(geo, scale, density, None, key, charts)
    request = dict(kind='model', version=gen['version'], model=dict(asset=w['asset'], revision=0),
                   **({'scale': gen['scale']} if 'scale' in gen else {}),
                   build=dict(digest=w['digest'], cut=[0, 1], placement='%s/wreck' % gen['build']['placement'],
                              roles={}, collides=mode != 'none', box=box))
    out, name = models.mesh(request)
    whole = models._model(gen)['record']
    offset = len(whole['slots'])
    lod = dict(out['mesh']['lods'][0], sections=[dict(s, slot=s['slot'] + offset) for s in out['mesh']['lods'][0]['sections']])
    shifted = dict(out, mesh=dict(out['mesh'], lods=[lod] + list(out['mesh']['lods'][1:])))
    name = '%s_W%d' % (name, offset)
    item['wreck'] = dict(name=name, asset=w['asset'], digest=w['digest'], box=box, collides=mode != 'none',
                         slots=len(record['slots']), offset=offset, solids=len(out['solids']),
                         triangles=out['counts']['triangles'], vertices=out['counts']['vertices'], request=request)
    return {name: (dict(generated=request), None, models.donor_mesh, models.template, shifted, name)}


def join_materials(items, extra):
    """Each breaking model item's Materials (item['skinMaterials']) with its wreck's slots after its own."""
    for item in items:
        w = item.get('wreck')
        if w:
            item['skinMaterials'] = list(item['skinMaterials']) + list(extra[w['name']][0]['skinMaterials'])


# ---------------------------------------------------------------------------------------------------- writing
def _imports(g, rows):
    found, _ = cover_blocks.recipe_imports(g, dict(imports=rows))
    return found


def _class_rows(paths):
    rows = [['XComGame', 'Core', 'Package'], ['Engine', 'Core', 'Package']]
    return rows + [[path, 'Core', 'Class'] for path in paths]


def _props(g, specs):
    """Tagged properties [(name, kind, value)] closed by None (cover_blocks' kinds and 'structs': an array of structs,
    each its own [(name, kind, value)])."""
    out = bytearray()
    for name, kind, value in specs:
        if value is None:
            continue
        if kind == 'structs':
            payload = struct.pack('<i', len(value)) + b''.join(_props(g, row) for row in value)
            out += struct.pack('<iiiiii', g.name(name), 0, g.name('ArrayProperty'), 0, len(payload), 0) + payload
        else:
            out += cover_blocks._property(g, name, kind, value, {})
    return bytes(out + struct.pack('<ii', g.name('None'), 0))


def _object(g, cls, outer, name, specs, net_outer):
    data = struct.pack('<i', g.next_net_index(net_outer)) + _props(g, specs)
    return g.new_export(cls, outer, name, data, flags=OBJECT_FLAGS)


def _find(p, path, cls, what):
    index = p.by_name.get(path)
    if index is None or index < 0 or p.cls(index) != cls:
        raise BreakError('the map holds no %s %s, which the model\'s break plays: the Build brings it from a map that has '
                         'it (the native edit\'s breakAssets)' % (what, path))
    return index


def _params(e, box):
    """An effect's parameter set's rows (ParticleSysParam structs) for its `params`."""
    params = e.get('params') or {}
    rows = []
    for name, c in (params.get('colors') or {}).items():
        rows.append([('Name', 'name', name), ('ParamType', 'enum', ['EParticleSysParamType', 'PSPT_Color']),
                     ('Color', 'Color', tuple(c))])
    scalars = dict(params.get('scalars') or {})
    if params.get('size') and box:
        for k, axis in enumerate('XYZ'):
            scalars.setdefault('Size_' + axis, round((box[2 * k + 1] - box[2 * k]) / 2, 2))
    for name, v in scalars.items():
        rows.append([('Name', 'name', name), ('ParamType', 'enum', ['EParticleSysParamType', 'PSPT_Scalar']),
                     ('Scalar', 'float', float(v))])
    return rows


def _actions(g, p, actor, events, box, found, wreck=None):
    """Each event's action (and its subobjects) under `actor`, in order: [(turns, action export)]."""
    out = []
    for e in events:
        k = e['kind'] if isinstance(e, dict) else e
        cls = found[ACTION_PATH % CLASSES[k]]
        name = 'XComDestructibleActor_Action_' + CLASSES[k]
        if k == 'hide':
            action = _object(g, cls, actor, name, [], actor)
        elif k == 'swap':
            action = len(g.entries) + 1
            cue = action + 1
            specs = [('MeshCue', 'object', cue), ('bDisableCollision', 'bool', True if not wreck['collides'] else None),
                     ('MaterialOverrideMode', 'enum', ['EMaterialOverrideMode', 'OVERRIDE_Keep'])]
            if _object(g, cls, actor, name, specs, actor) != action:
                raise RuntimeError('the swap action did not get its planned index')
            if _object(g, found[SUBOBJECTS['meshCue']], action, 'StaticMeshCue',
                       [('StaticMeshes', 'structs', [[('StaticMesh', 'object', wreck['export'])]])], actor) != cue:
                raise RuntimeError('the swap\'s mesh cue did not get its planned index')
        elif k == 'effect':
            system = _find(p, e['system'], 'ParticleSystem', 'particle system')
            action = len(g.entries) + 1
            rows = _params(e, box) if e.get('params') else None
            specs = [('EffectCue', 'object', action + 1), ('InstanceParameters', 'object', action + 2 if rows else None),
                     ('PositionAdjustment', 'Vector', e.get('position'))]
            if _object(g, cls, actor, name, specs, actor) != action:
                raise RuntimeError('the effect action did not get its planned index')
            _object(g, found[SUBOBJECTS['effectCue']], action, 'EffectCue',
                    [('ParticleSystems', 'structs', [[('ParticleSystem', 'object', system)]])], actor)
            if rows:
                _object(g, found[SUBOBJECTS['params']], action, 'EmitterInstanceParameterSet',
                        [('InstanceParameters', 'structs', rows)], actor)
        elif k == 'sound':
            cue = _find(p, e['cue'], 'SoundCue', 'sound cue')
            action = _object(g, cls, actor, name, [('Sound', 'object', cue)], actor)
        elif k == 'blast':
            action = _object(g, cls, actor, name, [('DamageRadius', 'float', float(e['radius'])),
                                                    ('DamageAmount', 'float', float(e['amount'])),
                                                    ('Offset', 'Vector', e.get('offset'))], actor)
        else:
            action = _object(g, cls, actor, name, [('DamageAmount', 'int', int(e['amount'])),
                                                    ('DamageType', 'object', found[SUBOBJECTS['explosion']])], actor)
        out.append((int(e.get('turns', 1)) if k == 'burn' else 0, action))
    return out



def _events_value(g, actions):
    """An events array's value: each DestructibleActorEvent its Turns where it waits, then its Action, then None."""
    out = struct.pack('<i', len(actions))
    for turns, action in actions:
        if turns:
            out += cover_blocks._property(g, 'Turns', 'int', turns, {})
        out += light_factory.tagged_property(g, 'Action', 'object', action) + struct.pack('<ii', g.name('None'), 0)
    return out


def _raw_tags(walker, p, index, skip):
    """{name: raw bytes} of the tagged properties export `index` saves (array index 0 only), but `skip`'s."""
    import props as legacy_props
    e = p.exports[index - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    data = p.data[e['off']:e['off'] + e['size']]
    out = {}
    for name, kind, sub, i, v, size in _tags(walker, data, start):
        if i == 0 and name not in skip:
            out[name] = bytes(data[v - 24 - (8 if sub is not None else 0):v + size])
    return out


def _tags(walker, data, start):
    import props as legacy_props
    it = legacy_props.tags(data, start, len(data), walker.names)
    while True:
        try:
            yield next(it)
        except StopIteration:
            return


def _inherited(walker, p, index, skip):
    """The raw properties export `index`'s archetypes in the map save (the nearest first) that it doesn't save itself."""
    own = set(_raw_tags(walker, p, index, ()))
    out = {}
    arch = p.exports[index - 1]['arch']
    seen = set()
    while arch > 0 and arch not in seen:
        seen.add(arch)
        for name, raw in _raw_tags(walker, p, arch, skip).items():
            if name not in own and name not in out:
                out[name] = raw
        arch = p.exports[arch - 1]['arch']
    return out


def _add_raw(walker, g, data, start, raws):
    """`data` with the raw tagged properties `raws` added before its closing None."""
    import frac_walls
    end = frac_walls.native_props_end(walker, data, start)
    return bytes(data[:end - 8]) + b''.join(raws) + bytes(data[end - 8:])


def _record(lightmap, shadow_maps):
    """A mesh-swap LOD record: its shadow maps, no shadow vertex buffers, `lightmap` (its bytes), no painted colours
    and no positions (as the game's own records save theirs, F-611)."""
    return (struct.pack('<i', len(shadow_maps)) + b''.join(struct.pack('<i', s) for s in shadow_maps)
            + struct.pack('<i', 0) + lightmap + b'\0' + struct.pack('<i', 0))


def _even_lightmap(p, light):
    """A texture lightmap's bytes pointing every vertex at the one texel of `light` (frac_walls.even_light's), the
    lights baked into it its piece's."""
    import native_fields
    lm = native_fields.mesh_lods(p.native(p.by_name[light['piece']]), p)['lods'][0]['lightmap']
    guids = [bytes.fromhex(x) for x in lm['lightGuids']]
    out = struct.pack('<ii', 2, len(guids)) + b''.join(guids)
    for tex, scale in zip(light['textures'], light['scales']):
        out += struct.pack('<i3f', tex, *scale)
    return out + struct.pack('<2f', 0.0, 0.0) + struct.pack('<2f', *light['bias'])


def _swap_record(g, p, walker, comp_old, comp_new, wreck, light, dominant, matrix):
    """The component's destroyed mesh-swap record (slot 1) naming the wreck's mesh, lit as `light` says."""
    import frac_walls
    import native_fields
    import props as legacy_props
    from package import Reader
    e = p.exports[comp_old - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    data = bytes(g.export_data(comp_new))
    at = frac_walls.native_props_end(walker, data, start)
    lods = native_fields.mesh_lods(Reader(data, at), frac_walls.GrownObjects(g))
    if len(lods['swaps']) != 2:
        raise BreakError('the map saves no mesh-swap records on its components (a package of another game)')
    first, end = lods['swaps'][1]['shadowMaps']['at'], lods['swapMeshes'][0]['at']
    out = dict(light=light, lightmap='none', shadowMaps=0)
    lightmap, maps = struct.pack('<i', 0), []
    if light == 'even':
        world = frac_walls.world_box(wreck['box'], matrix)
        even = frac_walls.even_light(p, world)
        if even:
            lightmap = _even_lightmap(p, even)
            out.update(lightmap='even', piece=even['piece'], texel=list(even['texel']))
            if dominant:
                sm = frac_walls.piece_shadow(p, even['piece'], dominant['guid'], even)
                if sm:
                    maps.append(frac_walls.shadow_map_export(g, p, walker, comp_new, sm))
                    out['shadowMaps'] = 1
    record = _record(lightmap, maps)
    mesh_at = lods['swapMeshes'][1]['at']
    data = (data[:first] + record + data[end:mesh_at] + struct.pack('<i', wreck['export']) + data[mesh_at + 4:])
    g.relocate(comp_new, data)
    return out


def make(g, p, walker, item, comp_old, comp_new, made, dominant=None, matrix=None):
    """The breaking model's copy (the module's notes) written on `item`'s clone: retyped, its toughness, events and
    actions, its destroyed record where it leaves a wreck. `made` {mesh name: export}. Returns the Build's record."""
    import native_lights
    import props as legacy_props
    b = item['generated']['build']['breaks']
    actor, original = item['info']['actor'], item['original']
    rows = IMPORTS + _class_rows([ACTION_PATH % c for c in sorted(set(CLASSES.values()))] + sorted(SUBOBJECTS.values()))
    found = _imports(g, rows)
    # the retype: class, archetype, the state frame's class; what the old archetypes gave, kept on the copy
    e = p.exports[original - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    actor_raw = _inherited(walker, p, original, SKIP_ACTOR)
    comp_raw = _inherited(walker, p, comp_old, SKIP_COMPONENT)
    g.entries[actor - 1].put('<i', 0, found[CLASS])
    g.entries[actor - 1].put('<i', 20, 0)
    g.entries[comp_new - 1].put('<i', 20, found['XComGame.Default__XComDestructibleActor.StaticMeshComponent0'])
    data = bytearray(g.export_data(actor))
    struct.pack_into('<ii', data, 0, found[CLASS], found[CLASS])
    data = bytearray(_add_raw(walker, g, data, start, actor_raw.values()))
    kept = {}
    for prop, (was, now) in CHANGED_DEFAULTS.items():
        value = bool(p.effective(original, prop, was))
        saved = native_lights.saves(walker, data, start, prop)
        if value != now and not saved:
            data = native_lights.set_property(walker, g, data, start, prop, 'BoolProperty', None, b'\x01' if value else b'\x00')
            kept[prop] = value
    ec = p.exports[comp_old - 1]
    cstart = legacy_props.props_start(p.data, ec, p.names) - ec['off']
    g.relocate(comp_new, _add_raw(walker, g, bytearray(g.export_data(comp_new)), cstart, comp_raw.values()))
    # the toughness, the events
    health, invincible = int(b['health']), bool(b.get('invincible'))
    toughness = cover_blocks.add_toughness(g, actor, health, ['bInvincible'] if invincible else [])
    wreck = item.get('wreck')
    if wreck:
        wreck = dict(wreck, export=made[wreck['name']])
    box = item['generated']['build']['box']
    destroyed = _actions(g, p, actor, ['swap' if wreck else 'hide'] + list(b.get('destroyed') or []), box, found, wreck)
    damaged = _actions(g, p, actor, list(b.get('damaged') or []), box, found)
    data = native_lights.set_property(walker, g, data, start, 'DestroyedEvents', 'ArrayProperty', None,
                                      _events_value(g, destroyed))
    if damaged:
        data = native_lights.set_property(walker, g, data, start, 'DamagedEvents', 'ArrayProperty', None,
                                          _events_value(g, damaged))
    data = native_lights.set_property(walker, g, data, start, 'Toughness', 'ObjectProperty', None, struct.pack('<i', toughness))
    data = native_lights.set_property(walker, g, data, start, 'bDestroysSurroundingArea', 'BoolProperty', None, b'\x00')
    g.relocate(actor, bytes(data))
    rec = dict(version=VERSION, actorClass='XComDestructibleActor', health=health, invincible=invincible,
               toughness=toughness, look='wreck' if wreck else 'gone', destroyed=[a for _, a in destroyed],
               damaged=[a for _, a in damaged], kept=dict(actor=sorted(actor_raw), component=sorted(comp_raw), **kept))
    if wreck:
        rec['wreck'] = {k: wreck[k] for k in ('name', 'asset', 'export', 'box', 'collides', 'slots', 'offset',
                                              'solids', 'triangles', 'vertices')}
        rec['record'] = _swap_record(g, p, walker, comp_old, comp_new, wreck, b.get('light', 'none'), dominant, matrix)
    return rec


# ---------------------------------------------------------------------------------------------------- reading back
def describe(q, actor):
    """What the built package `q` (a viewer Package) holds of the breaking model `actor` (an export index): dict(class,
    archetype, toughness {health, invincible, outer}, surrounding (bDestroysSurroundingArea), destroyed and damaged
    [dict(cls, turns, properties, systems, meshes, params)], children (AffectedChildren), mesh, componentArchetype,
    swapMeshes, record {lightmap type, shadowMaps, lights} (the destroyed slot's), lod0 {lightmap, shadowMaps})."""
    def value(v):
        return v['value'] if isinstance(v, dict) else v

    def plain(props):
        return {k[0]: value(v) for k, v in props.items()}

    def events(name):
        out = []
        for row in q.structs(q.own(actor, name)):
            action = value(row.get(('Action', 0))) or 0
            if not action:
                continue
            props = plain(q.properties(action)[0])
            ev = dict(cls=q.cls(action).replace('XComDestructibleActor_Action_', ''),
                      turns=int(value(row.get(('Turns', 0))) or 0),
                      properties={k: (q.name(v) if k in ('Sound', 'DamageType') and isinstance(v, int) and v else v)
                                  for k, v in props.items() if k not in ('EffectCue', 'MeshCue', 'InstanceParameters')})
            for sub, field, key in (('EffectCue', 'ParticleSystems', 'systems'), ('MeshCue', 'StaticMeshes', 'meshes')):
                if props.get(sub):
                    ev[key] = [q.name(value(r.get(('ParticleSystem', 0)) or r.get(('StaticMesh', 0))) or 0)
                               for r in q.structs(q.own(props[sub], field))]
            if props.get('InstanceParameters'):
                ev['params'] = {value(r.get(('Name', 0))): value(r.get(('Scalar', 0))) if ('Scalar', 0) in r
                                else value(r.get(('Color', 0)))
                                for r in q.structs(q.own(props['InstanceParameters'], 'InstanceParameters'))}
            out.append(ev)
        return out
    import native_fields
    comp = q.own(actor, 'StaticMeshComponent')
    t = q.own(actor, 'Toughness')
    out = {'class': q.cls(actor), 'archetype': q.exports[actor - 1]['arch'],
           'toughness': dict(health=q.own(t, 'Health'), invincible=bool(q.own(t, 'bInvincible')),
                             outer=q.name(q.exports[t - 1]['outer'])) if t else None,
           'surrounding': q.effective(actor, 'bDestroysSurroundingArea', True),
           'destroyed': events('DestroyedEvents'), 'damaged': events('DamagedEvents'),
           'children': [q.name(r) for r in q.refs(q.own(actor, 'AffectedChildren'))],
           'mesh': q.name(q.own(comp, 'StaticMesh')) if comp else None,
           'componentArchetype': q.name(q.exports[comp - 1]['arch']) if comp else None}
    if comp:
        lods = native_fields.mesh_lods(q.native(comp), q)
        rec = lods['swaps'][1] if lods['swaps'] else None
        out['swapMeshes'] = [q.name(m['ref']) if m['ref'] else None for m in lods['swapMeshes']]
        out['record'] = rec and dict(lightmap=rec['lightmap']['type'], shadowMaps=len(rec['shadowMaps']['refs']),
                                     lights=len(rec['lightmap'].get('lightGuids') or []))
        out['lod0'] = dict(lightmap=lods['lods'][0]['lightmap']['type'],
                           shadowMaps=len(lods['lods'][0]['shadowMaps']['refs']))
    return out


__all__ = ['BLASTS', 'BreakError', 'EFFECTS', 'VERSION', 'assets_of', 'check', 'describe', 'expand', 'join_materials',
           'make', 'wreck_mesh']
