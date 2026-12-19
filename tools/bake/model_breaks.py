"""A placed model that breaks in battle (the asset library plan, 32 and 32.8: stages B0 and B1), written by the Build on
the model's copy (frac_walls.add_walls, a model whose request's `build` carries `breaks`, which the compiler makes from
its asset's record: model_edits.py; without it nothing here runs and the model is built as the plain piece it was).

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
what the game's own save (an event its `Turns` where it waits a turn, else its `Action` alone); and, for a preset that
goes on (the fire), `TimeBeforeDeath` -1, so it stays in its destroyed state as the game's props with lasting sparks do
(F-713).

    check(breaks)                   the request, or BreakError naming what is wrong:
        {version: 2, health: hit points (1 to 2^31 - 1), invincible: true for one that never breaks (its health kept),
         wreck: {asset, digest, offset?: model_wrecks.offset_of's, slots?: its slots' plans (model_writer's)} (a model
         of the asset library, made as any model's at the placement's signed scale after its offset, one mesh, with its
         own collision and materials) or absent (the model is hidden: Hide),
         light: 'none' (the wreck's destroyed record with no lightmap, as the UFO maps' alien cover saves 310 of
         theirs: F-611; WRECK_LIGHT) or 'even' (one texel of the nearest lit piece of the map, and one of its shadow
         map), presets: break_presets.VERSION (the table it was compiled under), effect?, blast?: a preset's name,
         rebuilt?: true (the effect built as its trial make-up, break_presets.make_up), footprint?: [x0, x1, y0, y1,
         z0, z1] the whole model's collision box in the mesh's frame (a blast counted from its sides:
         break_presets.placed_blasts; model_breaks.footprint),
         burnsFirst?: true or false (break_presets.burns), shadow?: 'none' (stage B2: its component saves
         bCastStaticShadow off, so the relight leaves it out as a caster, shadows.is_caster, and nothing of it is on
         the ground's or the other pieces' light before or after it breaks; it is lit itself) or 'kept' (absent: it
         casts its shadow as the game's props do, F-710)}
    events(breaks, box)             break_presets.expand's events of the request's presets
    footprint(geo, scale, mode, cell)
                                    [x0, x1, y0, y1, z0, z1]: the box of a model's collision at the placement's
                                    signed scale (its drawn triangles' where it has none), in its mesh's frame
    wreck_mesh(models, item)        {name: the names loop's entry} for the wreck's mesh (sections after the model's
                                    slots: the component's Materials are the model's and then the wreck's, the swap
                                    keeping them, OVERRIDE_Keep); item['wreck'] says what it is
    join_materials(items, extra)    each breaking model's Materials with its wreck's slots after its own
    make(g, p, walker, item, comp_old, comp_new, made, dominant, matrix)
                                    the actor retyped and its events written; returns the Build's record
    describe(q, actor)              what a built package holds of a breaking model (tests, the trial's read-back)

Several cuts (a model over the corner limit is several meshes on several actors): each cut is made so, and the
Build's break groups link them (native_copy.link_children: AffectedChildren both ways, F-612); the first cut carries
the wreck, its effects and blasts, the others hide (the compiler gives them one break group: group_edits).
"""
import math
import struct

import break_presets
import cover_blocks
import light_factory

VERSION = 2
LIGHTS = ('none', 'even')
SHADOWS = ('kept', 'none')
# the wreck's light this Build writes, the default of every request that names none (F-711: the game bakes its swap
# meshes' light where they stand, which needs the relight to put the wreck in the model's place; until then it is
# unbaked, as the UFO maps' alien cover is; F-723: by day one texel of light, 'even', read as none does). A trial
# builds the other with XMW_TRY_BREAKS light/even (break_presets.TRYING)
WRECK_LIGHT = 'none'
KINDS = ('effect', 'sound', 'blast', 'burn')
MAX_HEALTH = 2 ** 31 - 1       # piece_durability.MAX_DURABILITY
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
IMPACT_CLASS = 'XComDestructibleActorImpactDefinition'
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

class BreakError(ValueError):
    """What a model can't be made to break as, with words that say what to do."""


# ---------------------------------------------------------------------------------------------------- the request
def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _vector(v):
    return isinstance(v, (list, tuple)) and len(v) == 3 and all(_number(x) for x in v)


def wreck_light():
    """The wreck's light the compiler asks for (WRECK_LIGHT, or 'even' for a trial that names light/even)."""
    return 'even' if ('light', 'even') in break_presets.TRYING else WRECK_LIGHT


def _offset(o):
    if not isinstance(o, dict) or set(o) - {'move', 'turn', 'size'} or not _vector(o.get('move', [0, 0, 0])) \
            or not _number(o.get('turn', 0)) or not (_number(o.get('size', 1)) and o.get('size', 1) > 0):
        raise BreakError('a wreck\'s offset is {move: [x, y, z], turn: degrees, size: a factor over 0}')


def check(breaks):
    """The request (the module's notes), or BreakError."""
    if not isinstance(breaks, dict) or breaks.get('version') != VERSION:
        raise BreakError('a model that breaks says {version: %d, health, ...}: compile it again' % VERSION)
    known = {'version', 'health', 'invincible', 'wreck', 'light', 'presets', 'effect', 'blast', 'burnsFirst', 'shadow',
             'rebuilt', 'footprint'}
    if set(breaks) - known:
        raise BreakError('a model that breaks has no %s' % ', '.join(sorted(set(breaks) - known)))
    h = breaks.get('health')
    if not (isinstance(h, int) and not isinstance(h, bool) and 1 <= h <= MAX_HEALTH):
        raise BreakError('a model that breaks has its hit points, 1 to %d' % MAX_HEALTH)
    if not isinstance(breaks.get('invincible', False), bool):
        raise BreakError('invincible is true or false')
    w = breaks.get('wreck')
    if w is not None:
        if not (isinstance(w, dict) and isinstance(w.get('asset'), str) and isinstance(w.get('digest'), str)
                and len(w['digest']) == 64 and not set(w) - {'asset', 'digest', 'offset', 'slots'}):
            raise BreakError('a wreck names its asset and its content digest')
        if w.get('offset') is not None:
            _offset(w['offset'])
        if w.get('slots') is not None:
            import model_writer
            model_writer._check_plans(w['slots'])
    if breaks.get('light', WRECK_LIGHT) not in LIGHTS:
        raise BreakError('a wreck\'s light is one of %s' % ', '.join(LIGHTS))
    if breaks.get('presets') != break_presets.VERSION:
        raise BreakError('the model\'s break was compiled under presets %r, and this Build\'s are %d: compile it again'
                         % (breaks.get('presets'), break_presets.VERSION))
    for kind in ('effect', 'blast'):
        name = breaks.get(kind)
        if name is not None and not break_presets.known(kind, name):
            raise BreakError('no %s preset %r: they are %s' % (kind, name, ', '.join(break_presets.names(kind))))
    if not isinstance(breaks.get('burnsFirst', False), bool):
        raise BreakError('burnsFirst is true or false')
    if breaks.get('shadow', 'kept') not in SHADOWS:
        raise BreakError('its baked shadow is one of %s' % ', '.join(SHADOWS))
    if not isinstance(breaks.get('rebuilt', False), bool) or (breaks.get('rebuilt') and not breaks.get('effect')):
        raise BreakError('rebuilt is true or false, and only with an effect')
    f = breaks.get('footprint')
    if f is not None and not (isinstance(f, list) and len(f) == 6 and all(_number(v) for v in f)
                              and f[0] <= f[1] and f[2] <= f[3] and f[4] <= f[5]):
        raise BreakError('a footprint is [x0, x1, y0, y1, z0, z1], each low end at or under its high one')
    return breaks


def events(breaks, box):
    """The request's events (break_presets.expand): dict(destroyed, damaged, lasting); its effect made as the request
    says (`rebuilt`), its blasts on its `footprint` (the box where it names none)."""
    return break_presets.expand(breaks.get('effect'), breaks.get('blast'), box, breaks.get('burnsFirst'),
                                breaks.get('footprint'), bool(breaks.get('rebuilt')))


def footprint(geo, scale, mode, cell=None):
    """[x0, x1, y0, y1, z0, z1]: the box of the model's collision (made_model.solids, by the asset's collision mode) at
    the placement's signed scale, in its mesh's frame; its drawn triangles' box where it has no collision (mode none,
    none made, or one that can't be made), each rounded to a tenth."""
    import made_model
    import numpy as np
    points = []
    try:
        solids, _ = made_model.solids(geo, scale, mode, cell)
        points = made_model.solid_points(solids)
    except made_model.ModelBuildError:
        points = []
    if points:
        p = np.asarray(points, np.float64)
    else:
        p = (np.asarray(geo['positions'], np.float64) * np.asarray(scale, np.float64)).reshape(-1, 3)
    lo, hi = p.min(axis=0), p.max(axis=0)
    return [round(float(v), 1) for k in range(3) for v in (lo[k], hi[k])]


# ---------------------------------------------------------------------------------------------------- the wreck
def wreck_mesh(models, item):
    """The wreck's mesh of a breaking model's item (the module's notes): {} where it has none."""
    import asset_refs
    import made_model
    import model_wrecks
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
    offset = w.get('offset')
    # (a wreck with an offset is a variant of its own, its geometry moved, turned and sized first: model_wrecks)
    key = made_model.variant_key(model_wrecks.offset_digest(w['digest'], offset), scale, mode, density)
    geo = model_wrecks.placed(models.assets.geometry(w['asset']), offset, record)
    lay = made_model.layout(geo, scale, density, key, charts)
    if len(lay['cuts']) != 1:
        raise BreakError('the wreck %s is made as %d meshes: a wreck is one mesh (fewer corners, or a lower light '
                         'density)' % (w['asset'], len(lay['cuts'])))
    box = made_model.local_box(geo, scale, density, None, key, charts)
    request = dict(kind='model', version=gen['version'], model=dict(asset=w['asset'], revision=0),
                   **({'scale': gen['scale']} if 'scale' in gen else {}),
                   build=dict(digest=w['digest'], cut=[0, 1], placement='%s/wreck' % gen['build']['placement'],
                              roles={}, collides=mode != 'none', box=box,
                              **({'slots': w['slots']} if w.get('slots') else {})))
    out, name = models.mesh(request, geo=geo, key=key)
    whole = models._model(gen)['record']
    first = len(whole['slots'])
    lod = dict(out['mesh']['lods'][0], sections=[dict(s, slot=s['slot'] + first) for s in out['mesh']['lods'][0]['sections']])
    shifted = dict(out, mesh=dict(out['mesh'], lods=[lod] + list(out['mesh']['lods'][1:])))
    name = '%s_W%d' % (name, first)
    item['wreck'] = dict(name=name, asset=w['asset'], digest=w['digest'], box=box, collides=mode != 'none',
                         slots=len(record['slots']), offset=first, solids=len(out['solids']),
                         triangles=out['counts']['triangles'], vertices=out['counts']['vertices'], request=request,
                         **({'placedBy': offset} if offset else {}))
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
    """An effect's parameter set's rows (ParticleSysParam structs) for its `params`, in their order: a colour its Color
    and the Vector beside it, a scalar its Scalar (none saved where it has none), a vector its Scalar and Vector, a
    size the model's half extent on its axis (break_presets' rows; Size_Z its whole height where the effect's `heights`
    is 'whole', as the game's sets give their props', F-732)."""
    rows = []
    for row in e.get('params') or []:
        name, kind = row[0], row[1]
        head = [('Name', 'name', name)]
        if kind == 'color':
            rows.append(head + [('ParamType', 'enum', ['EParticleSysParamType', 'PSPT_Color']),
                                ('Vector', 'Vector', list(row[3])), ('Color', 'Color', tuple(row[2]))])
        elif kind == 'vector':
            rows.append(head + [('ParamType', 'enum', ['EParticleSysParamType', 'PSPT_Vector']),
                                ('Scalar', 'float', float(row[2])), ('Vector', 'Vector', list(row[3]))])
        else:
            if kind == 'size':
                axis = 'XYZ'.index(name[-1])
                share = 1 if axis == 2 and e.get('heights') == 'whole' else 2
                value = round((box[2 * axis + 1] - box[2 * axis]) / share, 2) if box else None
            else:
                value = row[2]
            rows.append(head + [('ParamType', 'enum', ['EParticleSysParamType', 'PSPT_Scalar']),
                                ('Scalar', 'float', None if value is None else float(value))])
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
            # (the reference prop's impact definition, where its action names one: F-733)
            impact = _find(p, e['impact'], IMPACT_CLASS, 'impact definition') if e.get('impact') else None
            action = len(g.entries) + 1
            rows = _params(e, box) if e.get('params') else None
            specs = [('EffectCue', 'object', action + 1), ('InstanceParameters', 'object', action + 2 if rows else None),
                     ('PositionAdjustment', 'Vector', e.get('position')), ('WeaponImpactDefinitions', 'object', impact)]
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
                    out.update(shadowMaps=1, shadowMap=maps[-1])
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
    cdata = _add_raw(walker, g, bytearray(g.export_data(comp_new)), cstart, comp_raw.values())
    if b.get('shadow') == 'none':
        # (no baked shadow: the relight leaves out a component that saves bCastStaticShadow off, shadows.is_caster, as
        # 356 of the game's props save it)
        cdata = native_lights.set_property(walker, g, bytearray(cdata), cstart, 'bCastStaticShadow', 'BoolProperty', None,
                                           b'\x00')
    g.relocate(comp_new, bytes(cdata))
    # the toughness, the events
    health, invincible = int(b['health']), bool(b.get('invincible'))
    plays = events(b, item['generated']['build']['box'])
    toughness = cover_blocks.add_toughness(g, actor, health, ['bInvincible'] if invincible else [])
    wreck = item.get('wreck')
    if wreck:
        wreck = dict(wreck, export=made[wreck['name']])
    box = item['generated']['build']['box']
    destroyed = _actions(g, p, actor, ['swap' if wreck else 'hide'] + plays['destroyed'], box, found, wreck)
    damaged = _actions(g, p, actor, plays['damaged'], box, found)
    data = native_lights.set_property(walker, g, data, start, 'DestroyedEvents', 'ArrayProperty', None,
                                      _events_value(g, destroyed))
    if damaged:
        data = native_lights.set_property(walker, g, data, start, 'DamagedEvents', 'ArrayProperty', None,
                                          _events_value(g, damaged))
    data = native_lights.set_property(walker, g, data, start, 'Toughness', 'ObjectProperty', None, struct.pack('<i', toughness))
    data = native_lights.set_property(walker, g, data, start, 'bDestroysSurroundingArea', 'BoolProperty', None, b'\x00')
    if plays['lasting']:
        # (a preset that goes on: the actor stays destroyed for good, never going on to its last state, where nothing
        # stops what a load plays again: F-712, F-713)
        data = native_lights.set_property(walker, g, data, start, 'TimeBeforeDeath', 'FloatProperty', None,
                                          struct.pack('<f', -1.0))
    g.relocate(actor, bytes(data))
    rec = dict(version=VERSION, actorClass='XComDestructibleActor', health=health, invincible=invincible,
               toughness=toughness, look='wreck' if wreck else 'gone', destroyed=[a for _, a in destroyed],
               damaged=[a for _, a in damaged], kept=dict(actor=sorted(actor_raw), component=sorted(comp_raw), **kept),
               presets=dict(version=b['presets'], effect=b.get('effect'), blast=b.get('blast'),
                            burns=break_presets.burns(b.get('blast'), b.get('burnsFirst')), lasting=plays['lasting'],
                            **({'rebuilt': True} if b.get('rebuilt') else {}),
                            **({'footprint': b['footprint']} if b.get('footprint') else {})),
               plays=[path for path in break_presets.assets_of(b.get('effect'), b.get('blast'), b.get('burnsFirst'),
                                                               bool(b.get('rebuilt')))],
               **({'shadow': 'none'} if b.get('shadow') == 'none' else {}))
    if wreck:
        rec['wreck'] = {k: wreck[k] for k in ('name', 'asset', 'export', 'box', 'collides', 'slots', 'offset',
                                              'solids', 'triangles', 'vertices', 'placedBy') if k in wreck}
        rec['record'] = _swap_record(g, p, walker, comp_old, comp_new, wreck, b.get('light', WRECK_LIGHT), dominant, matrix)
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
                      properties={k: (q.name(v) if k in ('Sound', 'DamageType', 'WeaponImpactDefinitions')
                                      and isinstance(v, int) and v else v)
                                  for k, v in props.items() if k not in ('EffectCue', 'MeshCue', 'InstanceParameters')})
            for sub, field, key in (('EffectCue', 'ParticleSystems', 'systems'), ('MeshCue', 'StaticMeshes', 'meshes')):
                if props.get(sub):
                    ev[key] = [q.name(value(r.get(('ParticleSystem', 0)) or r.get(('StaticMesh', 0))) or 0)
                               for r in q.structs(q.own(props[sub], field))]
            if props.get('InstanceParameters'):
                ev['params'] = {value(r.get(('Name', 0))): value(r.get(('Scalar', 0))) if ('Scalar', 0) in r
                                else value(r.get(('Color', 0)))
                                for r in q.structs(q.own(props['InstanceParameters'], 'InstanceParameters'))}
                ev['paramRows'] = [{k[0]: value(v) for k, v in r.items()}
                                   for r in q.structs(q.own(props['InstanceParameters'], 'InstanceParameters'))]
            out.append(ev)
        return out
    import native_fields
    comp = q.own(actor, 'StaticMeshComponent')
    t = q.own(actor, 'Toughness')
    out = {'class': q.cls(actor), 'archetype': q.exports[actor - 1]['arch'],
           'toughness': dict(health=q.own(t, 'Health'), invincible=bool(q.own(t, 'bInvincible')),
                             outer=q.name(q.exports[t - 1]['outer'])) if t else None,
           'surrounding': q.effective(actor, 'bDestroysSurroundingArea', True),
           'timeBeforeDeath': q.own(actor, 'TimeBeforeDeath'),
           'destroyed': events('DestroyedEvents'), 'damaged': events('DamagedEvents'),
           'children': [q.name(r) for r in q.refs(q.own(actor, 'AffectedChildren'))],
           'mesh': q.name(q.own(comp, 'StaticMesh')) if comp else None,
           'componentArchetype': q.name(q.exports[comp - 1]['arch']) if comp else None,
           'staticShadow': q.effective(comp, 'bCastStaticShadow', True) if comp else None}
    if comp:
        lods = native_fields.mesh_lods(q.native(comp), q)
        rec = lods['swaps'][1] if lods['swaps'] else None
        out['swapMeshes'] = [q.name(m['ref']) if m['ref'] else None for m in lods['swapMeshes']]
        out['record'] = rec and dict(lightmap=rec['lightmap']['type'], shadowMaps=len(rec['shadowMaps']['refs']),
                                     lights=len(rec['lightmap'].get('lightGuids') or []))
        if lods['lods']:
            out['lod0'] = dict(lightmap=lods['lods'][0]['lightmap']['type'],
                               shadowMaps=len(lods['lods'][0]['shadowMaps']['refs']))
    return out


__all__ = ['BreakError', 'IMPACT_CLASS', 'LIGHTS', 'SHADOWS', 'VERSION', 'WRECK_LIGHT', 'check', 'describe', 'events',
           'footprint', 'join_materials', 'make', 'wreck_light', 'wreck_mesh']
