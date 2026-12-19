"""A research tool (not shipped): stage B0 of the asset library plan (models that break, its section 32 and 32.8),
over the game install's maps. What the game's own destructible props save to break: how they hide or swap to a mesh
when destroyed, their toughness, the actions of their damaged and destroyed events (effects, sounds, radial damage,
damage over time, remote events, material swaps) with the values they use, the effects and sounds those play and
where the objects live, the cover-related properties of a broken prop, and which props break as one.

  python -B tools/upk/audit_breaking.py [--game <install>] --out <out.json> [--jobs 6] [--maps <map> ...]
      [--closures 40]

Every base map and stream the install's map list names and Firaxis cooked (library_donors.donors) is read in worker
processes with the viewer's Package (tagged properties) and prop_looks (the component's mesh-swap records). For each
XComDestructibleActor (and its subclass XComFriendlyDestructibleActor) of a persistent level:

- its events (`DamagedEvents`, `DestroyedEvents`: the actor's own list, else its nearest archetype's), each event's
  `Time` and `Turns` and its action's class and saved properties, with the commonest values;
- its destroyed look (gone, a mesh, a material, or the same), the mesh swap's settings, the cue's entries, and the
  component's two mesh-swap records (the destroyed slot's mesh, lightmap type and shadow maps; the whole LOD's);
- its toughness (none, its own under the actor, one under its archetype, or shared) with its saved properties;
- the actor's and its component's saved properties (counts of each name), and the effective values of those that
  decide cover, collision and light after a break; the swap mesh's box against the whole mesh's;
- what breaks as one: `AffectedChildren` (counts, classes, links both ways), actors with more than one mesh
  component;
- the props that blast (a RadialDamage among their destroyed actions), grouped by archetype with their whole recipe:
  a car end to end, and each other kind.

The effects (a PlayEffectCue's cue's particle systems) and sounds (a PlaySoundCue's cue) are tallied by path, with
whether each map holds the object itself (an export, cooked into the map) or imports it, the top-level package that
holds it, whether that package is one of Startup.upk's (always loaded), and a group a user would call it by
(GROUPS, from the name). With `--closures N` the N commonest effects and sounds are measured as transplant.closure
would bring them into another map: objects and bytes (texture mips kept outside a map are not counted).

Nothing is written but the output file.
"""
import argparse
from collections import Counter, defaultdict
import json
import multiprocessing
from pathlib import Path
import re
import struct
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import paths  # noqa: E402
paths.use('upk', 'viewer')

LEVEL = 'TheWorld.PersistentLevel'
CLASSES = ('XComDestructibleActor', 'XComFriendlyDestructibleActor')
OTHER_DESTRUCTIBLE = ('XComInteractiveLevelActor', 'XComCollectible', 'XComDestructibleSkeletalMeshActor',
                      'XComFriendlyDestructibleSkeletalMeshActor')
STATES = (('damaged', 'DamagedEvents', 0), ('destroyed', 'DestroyedEvents', 1))
LIGHTMAP = {0: 'none', 1: 'vertex', 2: 'texture'}
VALUES = 12             # distinct values kept for a property (the commonest)
EXAMPLES = 5
# what decides cover, collision and light of a prop, on the actor and on its mesh component (effective values)
ACTOR_KEYS = ('bDestroysSurroundingArea', 'TimeBeforeDeath', 'bReuseOriginalMeshLightMap', 'DestroyedDamageClass',
              'CoverForceFlag', 'CoverIgnoreFlag', 'bIgnoreForCover', 'bAlwaysConsiderForCover', 'bPathColliding',
              'bCanClimbOnto', 'bCanClimbOver', 'bCanStepUpOn', 'bIsValidDestination', 'bIgnoreForPathing',
              'bInteractive', 'CollisionType', 'bCollideActors', 'bBlockActors', 'bHidden')
COMPONENT_KEYS = ('CastShadow', 'bCastDynamicShadow', 'bUsePrecomputedShadows', 'bAcceptsLights',
                  'bAcceptsDynamicLights', 'bForceDirectLightMap', 'CollideActors', 'BlockActors', 'BlockRigidBody',
                  'BlockZeroExtent', 'BlockNonZeroExtent', 'bIgnoreLightMapData', 'LightEnvironment')
# a user's words for an effect or a sound, by the words in its name (the first group that matches)
GROUPS = (('explosion', ('explo', 'blast', 'boom', 'detonat', 'gas_pump', 'generator')),
          ('fire and smoke', ('fire', 'flame', 'burn', 'smoke', 'ember', 'smold', 'smould')),
          ('sparks and electrical', ('spark', 'elec', 'zap', 'machine', 'computer', 'monitor', 'screen', 'console')),
          ('glass', ('glass', 'shatter', 'window')),
          ('splinters and wood', ('wood', 'splinter', 'plank', 'lumber', 'log', 'barrel')),
          ('foliage', ('leaf', 'leaves', 'foliage', 'flower', 'plant', 'tree', 'bush', 'hay', 'veggie')),
          ('steam, water and gas', ('steam', 'water', 'splash', 'fountain', 'hydrant', 'spray', 'leak')),
          ('dust and debris', ('dust', 'debris', 'rubble', 'masonry', 'concrete', 'brick', 'plaster', 'stone', 'rock',
                               'dirt', 'crumble', 'chunk', 'collapse', 'sandbag', 'snow', 'generic')),
          ('paper and cloth', ('paper', 'cloth', 'fabric', 'cardboard')),
          ('metal', ('metal', 'steel', 'clank', 'clang')),
          ('flesh', ('flesh', 'blood', 'meat', 'fish', 'nodule', 'zombie')))


# -- pure helpers (tests: tools/upk/tests/test_audit_breaking.py) --------------------------------------------------

def group_of(path):
    """The group a user would call an effect or a sound by, from the last part of its path: GROUPS' first match, else
    'other'."""
    leaf = path.rsplit('.', 1)[-1].lower()
    for group, words in GROUPS:
        if any(w in leaf for w in words):
            return group
    return 'other'


def value_text(item):
    """A tagged property's value as short text for a tally: numbers rounded, a struct or array by its size."""
    v = item['value']
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, float):
        return '%g' % round(v, 3)
    if isinstance(v, (int, str)):
        return str(v)
    if isinstance(v, list):
        return '[' + ', '.join('%g' % round(x, 3) for x in v) + ']'
    return '<%d bytes>' % len(v)


# -- one package ----------------------------------------------------------------------------------------------------

def _events(p, actor, key):
    """([dict(action, cls, enabled, time, turns)], 'own' | 'archetype' | None): the actor's own list `key`, else its
    nearest archetype's that saves one."""
    seen, i = set(), actor
    while i > 0 and i not in seen:
        seen.add(i)
        raw = p.own(i, key)
        if raw is not None:
            out = []
            for s in p.structs(raw) if isinstance(raw, bytes) else []:
                a = s.get(('Action', 0), {}).get('value') or 0
                out.append(dict(action=a, cls=p.cls(a).rsplit('Action_', 1)[-1] if a > 0 else None,
                                enabled=(p.effective(a, 'bEnabled', True) is not False) if a > 0 else False,
                                time=float(s.get(('Time', 0), {}).get('value') or 0.0),
                                turns=int(s.get(('Turns', 0), {}).get('value') or 0),
                                fields=sorted(k[0] for k in s)))
            return out, 'own' if i == actor else 'archetype'
        i = p.exports[i - 1]['arch']
    return [], None


def _top(p, ref):
    """The top-level package of an object's path (its first part)."""
    return p.name(ref).split('.', 1)[0] if ref else None


def _where(p, ref):
    return 'export' if ref > 0 else 'import' if ref < 0 else None


def _mesh_box(p, mesh):
    """(the mesh's box extent [x, y, z] (half sizes), its origin's z) from a cooked StaticMesh's bounds, or None."""
    if mesh <= 0 or p.cls(mesh) not in ('StaticMesh', 'FracturedStaticMesh'):
        return None
    try:
        r = p.native(mesh)
        origin = r.unpack('3f')
        extent = r.unpack('3f')
    except Exception:       # noqa: BLE001  (counted as unread)
        return None
    return [float(v) for v in extent], float(origin[2])


def _scale(p, actor, comp):
    s = p.effective(actor, 'DrawScale', 1.0) or 1.0
    s3 = p.effective(actor, 'DrawScale3D', [1.0, 1.0, 1.0]) or [1.0, 1.0, 1.0]
    c = p.effective(comp, 'Scale', 1.0) if comp else 1.0
    c3 = p.effective(comp, 'Scale3D', [1.0, 1.0, 1.0]) if comp else [1.0, 1.0, 1.0]
    return [float(s) * float(c) * float(a) * float(b) for a, b in zip(s3, c3)]


def _height_band(top):
    """A broken prop's top above its foot, against the cover rule's sweeps (research/native/cover-build.md): under
    44 no cover, 44 to 88 low, 88 or more high."""
    return 'none (under 44)' if top < 44 else 'low (44 to 88)' if top < 88 else 'high (88 or more)'


class Tally:
    """What one package (and then the merge) counts."""

    def __init__(self):
        self.c = defaultdict(Counter)       # {table: {key: count}}
        self.v = defaultdict(Counter)       # {'class|property': {value: count}}
        self.effects = {}                   # {path: dict(uses, maps, where, top, group, actions, states)}
        self.sounds = {}
        self.blasting = {}                  # {archetype: profile with count}
        self.examples = defaultdict(list)

    def example(self, key, value):
        if len(self.examples[key]) < EXAMPLES:
            self.examples[key].append(value)

    def thing(self, table, path, where, top, state, map_name, extra=None):
        row = table.setdefault(path, dict(uses=0, maps=set(), where=Counter(), top=top, group=group_of(path),
                                          states=Counter(), extra=Counter()))
        row['uses'] += 1
        row['maps'].add(map_name)
        row['where'][where] += 1
        row['states'][state] += 1
        if extra:
            row['extra'][extra] += 1

    def record(self):
        def things(table):
            return {k: dict(v, maps=len(v['maps']), mapNames=sorted(v['maps'])[:6], where=dict(v['where']),
                            states=dict(v['states']), extra=dict(v['extra'].most_common(VALUES)))
                    for k, v in table.items()}
        return dict(counts={k: dict(v) for k, v in self.c.items()}, values={k: dict(v) for k, v in self.v.items()},
                    effects=things(self.effects), sounds=things(self.sounds), blasting=self.blasting,
                    examples=dict(self.examples))


def effective_properties(p, index):
    """An export's tagged properties with its archetypes' (exports of the package) under them: {(name, slot): item},
    and where the chain ends ('own', 'archetype' or 'an imported archetype')."""
    chain, i = [], index
    while i > 0 and i not in chain:
        chain.append(i)
        i = p.exports[i - 1]['arch']
    out = {}
    for j in reversed(chain):
        out.update(p.properties(j)[0])
    return out, ('an imported archetype' if i < 0 else 'archetype' if len(chain) > 1 else 'own')


def ref_text(p, ref, owner, level):
    """An object reference as text for a tally: the path, or what it is where the path is one actor's own."""
    if not ref:
        return 'None'
    if ref > 0:
        path = p.paths[ref - 1]
        if path.startswith(p.paths[owner - 1] + '.'):
            return '(its own %s)' % p.cls(ref)
        if p.exports[ref - 1]['outer'] == level:
            return '(a level actor: %s)' % p.cls(ref)
        return path
    return p.name(ref)


def _action(p, t, a, cls, state, map_name, effects, sounds, owner=0, level=0):
    """One action's saved properties (its own and its archetypes') and values into the tally; returns its recipe (for
    a blasting prop's profile)."""
    props, source = effective_properties(p, a)
    own = p.properties(a)[0]
    t.c['action properties saved on the actor\'s own action'][
        cls + '|' + ('+'.join(sorted(k[0] for k in own)) if own else '(none)')] += 1
    t.c['action properties read from'][cls + '|' + source] += 1
    recipe = dict(cls=cls)
    for (name, slot), item in props.items():
        t.c['action property names']['%s|%s' % (cls, name)] += 1
        if item['kind'] in ('ObjectProperty', 'ClassProperty', 'ComponentProperty') and isinstance(item['value'], int):
            text = ref_text(p, item['value'], owner, level)
        else:
            text = value_text(item)
        t.v['%s|%s' % (cls, name)][text] += 1
        recipe[name] = text
    if cls == 'PlayEffectCue':
        cue = p.effective(a, 'EffectCue', 0) or 0
        entries = []
        if cue > 0:
            raw = p.effective(cue, 'ParticleSystems')
            entries = [s.get(('ParticleSystem', 0), {}).get('value') or 0 for s in p.structs(raw)] if isinstance(
                raw, bytes) else []
            t.c['effect cue'][('under the action' if p.exports[cue - 1]['outer'] == a else 'elsewhere')
                              + ', %d entries' % len(entries)] += 1
        elif cue < 0:
            t.c['effect cue']['an import'] += 1
        else:
            t.c['effect cue']['none'] += 1
        recipe['particleSystems'] = []
        for ps in entries:
            if ps:
                path = p.name(ps)
                t.thing(effects, path, _where(p, ps), _top(p, ps), state, map_name)
                recipe['particleSystems'].append(path)
        recipe['impactDefinitions'] = bool(p.effective(a, 'WeaponImpactDefinitions', 0))
    elif cls == 'PlaySoundCue':
        cue = p.effective(a, 'Sound', 0) or 0
        if cue:
            path = p.name(cue)
            t.thing(sounds, path, _where(p, cue), _top(p, cue), state, map_name)
            recipe['sound'] = path
    return recipe


def survey(job):
    """One package's tally (Tally.record), or dict(map, error)."""
    name, role, path = job
    try:
        import prop_looks
        from package import Package
        started = time.time()
        p = Package(path)
        level = p.by_name.get(LEVEL)
        t = Tally()
        if level is None:
            return dict(map=name, skip='no level')
        for i in p.children.get(level, []):
            cls = p.cls(i)
            if cls in OTHER_DESTRUCTIBLE:
                t.c['other destructible classes'][cls] += 1
            if cls not in CLASSES:
                continue
            _prop(p, t, i, cls, name, prop_looks)
        rec = t.record()
        rec.update(map=name, role=role, seconds=round(time.time() - started, 2))
        return rec
    except Exception as error:      # noqa: BLE001  (a package the readers refuse: said, not fatal)
        return dict(map=name, error=repr(error)[:300])


def _prop(p, t, i, cls, map_name, prop_looks):
    c = t.c
    c['actors'][cls] += 1
    arch = p.exports[i - 1]['arch']
    arch_name = p.name(arch).rsplit('.', 1)[-1] if arch else '(class default)'
    c['archetype'][('none' if not arch else 'an export of the map' if arch > 0 else 'an import')] += 1
    comp = prop_looks.component(p, i)
    c['own mesh component']['yes' if comp else 'no'] += 1
    # the actor's own saved properties, and the effective values that decide cover, collision and light
    for (key, slot) in p.properties(i)[0]:
        c['actor saves'][key] += 1
    for key in ACTOR_KEYS:
        v = p.effective(i, key, None)
        t.v['actor|' + key][('(class default)' if v is None else p.name(v) if key == 'DestroyedDamageClass' and v
                             else value_text(dict(value=v)))] += 1
    if comp:
        for (key, slot) in p.properties(comp)[0]:
            c['component saves'][key] += 1
        for key in COMPONENT_KEYS:
            v = p.effective(comp, key, None)
            t.v['component|' + key][('(class default)' if v is None else
                                     ('an export' if v > 0 else 'an import' if v < 0 else 'None')
                                     if key == 'LightEnvironment' else value_text(dict(value=v)))] += 1
    # what is under the actor
    kids = Counter(p.cls(k) for k in p.children.get(i, []))
    c['children'][' + '.join('%s x%d' % (k, n) if n > 1 else k for k, n in sorted(kids.items())) or '(none)'] += 1
    meshes = sum(n for k, n in kids.items() if 'MeshComponent' in k)
    c['mesh components under the actor'][str(meshes)] += 1
    if meshes > 1:
        t.example('several mesh components', dict(map=map_name, actor=p.name(i).rsplit('.', 1)[-1],
                                                  archetype=arch_name, children=dict(kids)))
    # links that break together
    children = p.refs(p.effective(i, 'AffectedChildren')) if p.effective(i, 'AffectedChildren') else []
    if children:
        c['AffectedChildren']['%d child%s' % (len(children), '' if len(children) == 1 else 'ren')] += 1
        for ch in children:
            c['AffectedChildren classes'][p.cls(ch) if ch else 'None'] += 1
            if ch > 0 and i in (p.refs(p.effective(ch, 'AffectedChildren')) if p.effective(ch, 'AffectedChildren')
                                else []):
                c['AffectedChildren']['a link both ways'] += 1
        t.example('AffectedChildren', dict(map=map_name, actor=p.name(i).rsplit('.', 1)[-1], archetype=arch_name,
                                           children=[p.name(ch).rsplit('.', 1)[-1] for ch in children]))
    else:
        c['AffectedChildren']['none'] += 1
    # the toughness
    tough = p.effective(i, 'Toughness', 0) or 0
    if not tough:
        c['toughness']['none (the class default: 3)'] += 1
        health, flags = 3, []
    elif tough < 0:
        c['toughness']['an import'] += 1
        health, flags = None, []
    else:
        outer = p.exports[tough - 1]['outer']
        t.v['toughness|object'][p.paths[tough - 1].rsplit('.', 1)[-1] if outer not in (i, arch) else '(its own)'] += 1
        c['toughness']['under the actor' if outer == i else 'under its archetype' if outer == arch
                       else 'elsewhere (shared)'] += 1
        for (key, slot), item in p.properties(tough)[0].items():
            t.c['toughness saves'][key] += 1
            t.v['toughness|' + key][value_text(item) if item['kind'] != 'ClassProperty' else p.name(item['value'])] += 1
        health = p.effective(tough, 'Health', 3)
        flags = [k for k in ('bFragile', 'bInvincible', 'bSuccumbsToDamage', 'bImmuneToAreaBurnDamage')
                 if p.effective(tough, k, False)]
    t.v['toughness|Health (effective)'][str(health)] += 1
    # the events and their actions
    states, recipes = prop_looks.states(p, i), {}
    for state, key, slot in STATES:
        found, source = _events(p, i, key)
        c['%s events from' % state][source or 'none'] += 1
        c['%s event count' % state][str(len(found))] += 1
        recipes[state] = []
        for e in found:
            if not e['action']:
                c['event with no action'][state] += 1
                continue
            c['%s actions' % state][e['cls'] + ('' if e['enabled'] else ' (disabled)')] += 1
            t.v['event|%s|%s|Time' % (state, e['cls'])][value_text(dict(value=e['time']))] += 1
            t.v['event|%s|%s|Turns' % (state, e['cls'])][str(e['turns'])] += 1
            c['event struct fields'][state + '|' + '+'.join(e['fields'])] += 1
            recipe = _action(p, t, e['action'], e['cls'], state, map_name, t.effects, t.sounds, owner=i,
                             level=p.by_name.get(LEVEL))
            recipe.update(time=e['time'], turns=e['turns'], enabled=e['enabled'])
            recipes[state].append(recipe)
        kinds = Counter(r['cls'] for r in recipes[state])
        c['%s action sets' % state][' + '.join('%s x%d' % (k, n) if n > 1 else k for k, n in sorted(kinds.items()))
                                    or '(none)'] += 1
        look = (states.get(state) or {}).get('look') or ('same' if found else 'no events')
        c['%s look' % state][look] += 1
    _swap(p, t, i, comp, states, arch_name, map_name)
    _light(p, t, i, comp, states, recipes, arch_name, map_name)
    if any(r['cls'] == 'RadialDamage' and r['enabled'] for r in recipes['destroyed']):
        key = arch_name
        prof = t.blasting.setdefault(key, dict(count=0, maps=[], health=Counter(), flags=Counter(),
                                               recipes=Counter(), surrounding=Counter(), timeBeforeDeath=Counter(),
                                               destroyedLook=Counter()))
        prof['count'] += 1
        if map_name not in prof['maps']:
            prof['maps'].append(map_name)
        prof['health'][str(health)] += 1
        prof['flags']['+'.join(flags) or '(none)'] += 1
        prof['recipes'][json.dumps(dict(damaged=recipes['damaged'], destroyed=recipes['destroyed']),
                                   sort_keys=True)] += 1
        prof['surrounding'][str(p.effective(i, 'bDestroysSurroundingArea', True))] += 1
        prof['timeBeforeDeath'][value_text(dict(value=float(p.effective(i, 'TimeBeforeDeath', 10.0))))] += 1
        prof['destroyedLook'][(states.get('destroyed') or {}).get('look') or 'same'] += 1


def _swap(p, t, i, comp, states, arch_name, map_name):
    """A destroyed mesh swap's settings, its cue, the component's destroyed record and the two meshes' boxes."""
    import prop_looks
    c = t.c
    s = states.get('destroyed') or {}
    if s.get('look') == 'gone':
        c['destroyed hide']['Hide' if any(cls == 'Hide' for _, cls, on in prop_looks.events(p, i, 'DestroyedEvents')[0]
                                          if on) else 'a swap to no mesh'] += 1
        return
    if s.get('look') != 'mesh':
        return
    swaps = [a for a, cls, on in prop_looks.events(p, i, 'DestroyedEvents')[0] if on and cls == 'SwapStaticMesh']
    action = swaps[0]
    cue = p.effective(action, 'MeshCue', 0) or 0
    entries = prop_looks.cue_meshes(p, action)
    c['swap cue'][('under the action' if cue > 0 and p.exports[cue - 1]['outer'] == action else 'elsewhere' if cue > 0
                   else 'an import' if cue < 0 else 'none') + ', %d entr%s' % (len(entries),
                                                                         'y' if len(entries) == 1 else 'ies')] += 1
    if cue > 0:
        raw = p.effective(cue, 'StaticMeshes')
        for st in p.structs(raw) if isinstance(raw, bytes) else []:
            t.v['swap cue entry|fields']['+'.join(sorted(k[0] for k in st))] += 1
            if ('Weight', 0) in st:
                t.v['swap cue entry|Weight'][value_text(st[('Weight', 0)])] += 1
    c['swap mesh where'][_where(p, s['mesh']) or 'none'] += 1
    c['swap collision'][('disabled' if s['collisionOff'] else 'kept (the new mesh collides)')] += 1
    c['swap materials']['kept' if s['keepMaterials'] else 'removed (the class default)'] += 1
    c['swap bRemoveLightmap'][str(s['removeLightmap'])] += 1
    records = prop_looks.swap_records(p, comp) if comp else None
    if not records:
        c['swap record']['the component has none'] += 1
        return
    rec, named = records['swaps'][1], records['swapMeshes'][1]['ref']
    whole = records['lods'][0] if records['lods'] else None
    c['swap record']['names the swap mesh' if named == s['mesh'] else 'names another mesh' if named else 'names none'] += 1
    lm, wlm = LIGHTMAP[rec['lightmap']['type']], LIGHTMAP[whole['lightmap']['type']] if whole else 'no LOD'
    c['swap record lightmap'][lm + ' (the whole LOD: %s)' % wlm] += 1
    c['swap record shadow maps'][str(len(rec['shadowMaps']['refs']))] += 1
    c['swap record shadow vertex buffers'][str(len(rec['shadowVertexBuffers']['refs']))] += 1
    c['swap record painted'][str(rec['overrideVertexColors'])] += 1
    if lm == 'texture':
        c['swap record light GUIDs'][str(len(rec['lightmap']['lightGuids']))] += 1
        same = whole and whole['lightmap']['type'] == 2 and whole['lightmap']['lightGuids'] == rec['lightmap']['lightGuids']
        c['swap record light GUIDs the whole LOD\'s'][str(bool(same))] += 1
        shared = whole and whole['lightmap']['type'] == 2 and \
            whole['lightmap']['slots'][0]['index'] == rec['lightmap']['slots'][0]['index']
        c['swap record lightmap texture'][('the whole LOD\'s texture' if shared else 'another texture')] += 1
    if lm == 'none':
        light_env = p.effective(comp, 'LightEnvironment', 0)
        env_on = p.effective(light_env, 'bEnabled', None) if light_env and light_env > 0 else None
        c['no-lightmap swap: what lights it']['whole LOD %s, LightEnvironment %s (bEnabled %s), '
                                              'bUsePrecomputedShadows %s' % (
                                                  wlm, 'set' if light_env else 'none', env_on,
                                                  p.effective(comp, 'bUsePrecomputedShadows', None))] += 1
        t.example('no-lightmap swap', dict(map=map_name, actor=p.name(i).rsplit('.', 1)[-1], archetype=arch_name,
                                           mesh=p.name(s['mesh']) if s['mesh'] else None, whole=wlm))
    # the boxes: the wreck's height against the whole's, at the actor's scale
    mesh = p.effective(comp, 'StaticMesh', 0) or 0
    a, b = _mesh_box(p, mesh), _mesh_box(p, s['mesh'])
    if a and b:
        k = _scale(p, i, comp)
        top_whole = (a[1] + a[0][2]) * abs(k[2]) - (a[1] - a[0][2]) * abs(k[2])
        top_wreck = (b[1] + b[0][2]) * abs(k[2]) - (a[1] - a[0][2]) * abs(k[2])
        c['wreck height band (whole -> wreck)'][_height_band(top_whole) + ' -> ' + _height_band(top_wreck)] += 1
        ratio = top_wreck / top_whole if top_whole > 1 else None
        if ratio is not None:
            c['wreck height over whole'][('under a third' if ratio < 1 / 3 else 'a third to two thirds'
                                          if ratio < 2 / 3 else 'two thirds to whole' if ratio <= 1.001 else
                                          'taller than whole')] += 1
        body = p.own(s['mesh'], 'BodySetup') if s['mesh'] > 0 else None
        c['wreck mesh BodySetup']['saved' if body else 'none saved' if s['mesh'] > 0 else 'an import'] += 1
    else:
        c['wreck height band (whole -> wreck)']['not read'] += 1


def _light(p, t, i, comp, states, recipes, arch_name, map_name):
    """Stage B1's reading (KB-120, KB-121): whether a prop's component is one of the bake's shadow casters by the
    relight's own rule (shadows.is_caster: shadows on, its LOD 0 lit by Lightmass), by its destroyed look, so whether
    its baked shadow stays on the ground when it is gone; its light environment's settings; and the props that never
    end their destroyed state (TimeBeforeDeath under 0) with what they play."""
    paths.use('bake')
    import shadows
    c = t.c
    look = (states.get('destroyed') or {}).get('look') or 'same'
    if comp:
        cast = p.effective(comp, 'CastShadow', None)
        static = p.effective(comp, 'bCastStaticShadow', None)
        caster = shadows.is_caster(p, comp)
        why = ('a static shadow caster' if caster else 'CastShadow off' if cast is False else
               'bCastStaticShadow off' if static is False else 'not lit by the bake (no lightmap or shadow map on LOD 0)')
        c['bake shadow caster by destroyed look'][look + ': ' + why] += 1
        t.v['component|bCastStaticShadow'][value_text(dict(value=static)) if static is not None else '(class default)'] += 1
        hidden = p.effective(comp, 'bCastHiddenShadow', None)
        t.v['component|bCastHiddenShadow'][value_text(dict(value=hidden)) if hidden is not None else '(class default)'] += 1
        env = p.effective(comp, 'LightEnvironment', 0) or 0
        if env > 0:
            c['light environment (an export)']['bEnabled %s, bCastShadows %s, bDynamic %s' % (
                p.effective(env, 'bEnabled', None), p.effective(env, 'bCastShadows', None),
                p.effective(env, 'bDynamic', None))] += 1
        if caster and look == 'gone' and len(t.examples['gone, a shadow caster']) < EXAMPLES:
            t.example('gone, a shadow caster', dict(map=map_name, actor=p.name(i).rsplit('.', 1)[-1], archetype=arch_name))
    tbd = p.effective(i, 'TimeBeforeDeath', None)
    if isinstance(tbd, (int, float)) and tbd < 0:
        t.example('TimeBeforeDeath under 0', dict(
            map=map_name, actor=p.name(i).rsplit('.', 1)[-1], archetype=arch_name, look=look, timeBeforeDeath=tbd,
            destroyed=[r['cls'] for r in recipes['destroyed']], damaged=[r['cls'] for r in recipes['damaged']],
            plays=sorted({x for r in recipes['destroyed'] + recipes['damaged']
                          for x in (r.get('particleSystems') or []) + ([r['sound']] if r.get('sound') else [])})))
    # what plays on each state that loops (a sound cue holding a looping node): the load replays a destroyed
    # action (ApplyCheckpointRecord: Load), and only a damaged state's end stops its loop (CleanupEvents)
    for state in ('damaged', 'destroyed'):
        for r in recipes[state]:
            if r['cls'] == 'PlaySoundCue' and r.get('sound'):
                cue = p.by_name.get(str(r['sound']))
                loops = bool(cue) and cue > 0 and any(p.cls(k) == 'SoundNodeLooping' for k in p.children.get(cue, []))
                c['sound cues by state'][state + (': looping' if loops else ': plays once')] += 1
                if loops and state == 'destroyed':
                    t.example('a looping sound on a destroyed event', dict(
                        map=map_name, actor=p.name(i).rsplit('.', 1)[-1], archetype=arch_name, sound=r['sound'],
                        timeBeforeDeath=tbd, destroyed=[x['cls'] for x in recipes['destroyed']]))


# -- the merge ------------------------------------------------------------------------------------------------------

def merge(records):
    total = dict(packages=0, failed=[], counts=defaultdict(Counter), values=defaultdict(Counter), effects={},
                 sounds={}, blasting={}, examples=defaultdict(list))
    for r in records:
        if 'error' in r:
            total['failed'].append([r['map'], r['error']])
            continue
        if 'skip' in r:
            continue
        total['packages'] += 1
        for k, v in r['counts'].items():
            total['counts'][k].update(v)
        for k, v in r['values'].items():
            total['values'][k].update(v)
        for kind in ('effects', 'sounds'):
            for path, row in r[kind].items():
                into = total[kind].setdefault(path, dict(uses=0, maps=0, mapNames=[], where=Counter(), top=row['top'],
                                                         group=row['group'], states=Counter()))
                into['uses'] += row['uses']
                into['maps'] += row['maps']
                into['mapNames'] = (into['mapNames'] + [m for m in row['mapNames'] if m not in into['mapNames']])[:6]
                into['where'].update(row['where'])
                into['states'].update(row['states'])
        for arch, prof in r['blasting'].items():
            into = total['blasting'].setdefault(arch, dict(count=0, maps=[], health=Counter(), flags=Counter(),
                                                           recipes=Counter(), surrounding=Counter(),
                                                           timeBeforeDeath=Counter(), destroyedLook=Counter()))
            into['count'] += prof['count']
            into['maps'] += [m for m in prof['maps'] if m not in into['maps']]
            for k in ('health', 'flags', 'recipes', 'surrounding', 'timeBeforeDeath', 'destroyedLook'):
                into[k].update(prof[k])
        for k, rows in r['examples'].items():
            have = total['examples'][k]
            have += rows[:max(0, EXAMPLES - len(have))]
    out = dict(packages=total['packages'], failed=total['failed'],
               counts={k: dict(v.most_common()) for k, v in sorted(total['counts'].items())},
               values={k: dict(v.most_common(VALUES)) for k, v in sorted(total['values'].items())},
               examples=dict(total['examples']))
    for kind in ('effects', 'sounds'):
        rows = sorted(total[kind].items(), key=lambda kv: -kv[1]['uses'])
        out[kind] = {k: dict(v, where=dict(v['where']), states=dict(v['states'])) for k, v in rows}
        groups = defaultdict(lambda: dict(paths=0, uses=0))
        for k, v in rows:
            groups[v['group']]['paths'] += 1
            groups[v['group']]['uses'] += v['uses']
        out[kind + 'ByGroup'] = dict(sorted(groups.items(), key=lambda kv: -kv[1]['uses']))
    out['blasting'] = {}
    for arch, prof in sorted(total['blasting'].items(), key=lambda kv: -kv[1]['count']):
        out['blasting'][arch] = dict(count=prof['count'], maps=len(prof['maps']), mapNames=prof['maps'][:6],
                                     health=dict(prof['health']), flags=dict(prof['flags']),
                                     surrounding=dict(prof['surrounding']),
                                     timeBeforeDeath=dict(prof['timeBeforeDeath']),
                                     destroyedLook=dict(prof['destroyedLook']),
                                     recipes=[dict(json.loads(k), count=n) for k, n in prof['recipes'].most_common(3)])
    return out


def startup_packages(cooked):
    """The top-level packages Startup.upk holds (the game loads them before any map: always loaded)."""
    from package import Package
    path = Path(cooked) / 'Startup.upk'
    if not path.is_file():
        return []
    p = Package(path)
    return sorted(p.name(i) for i, e in enumerate(p.exports, 1) if e['outer'] == 0)


def placement(out, cooked):
    """Where each effect's and sound's top package lives: inside the maps (cooked into each that uses it), in
    Startup.upk (always loaded), or a package of its own in the cooked folder."""
    startup = set(startup_packages(cooked))
    files = {f.stem.lower() for f in Path(cooked).glob('*.upk')}
    out['startupPackages'] = sorted(startup)
    for kind in ('effects', 'sounds'):
        for path, row in out[kind].items():
            top = row['top']
            row['package'] = ('startup (always loaded)' if top in startup else
                              'a cooked package of its own' if top and top.lower() in files and not row['where'].get(
                                  'export') else 'cooked into each map that uses it' if row['where'].get('export')
                              else 'imported from elsewhere')


def closure_job(job):
    """transplant.closure of one asset (a particle system or a sound cue) of a donor map into an empty map: dict(path,
    objects, bytes, classes) or an error."""
    path, donor_path, cooked = job
    try:
        paths.use('bake')
        import schema as schema_module
        import transplant
        global _SCHEMA
        if _SCHEMA is None:
            _SCHEMA = schema_module.Schema(schema_module.build(Path(cooked)))

        class Nowhere:
            assets = {}
        donor = transplant.Donor(donor_path, _SCHEMA)
        p = donor.p
        index = p.by_name.get(path)
        if not index:
            return dict(path=path, error='not an export of %s' % Path(donor_path).stem)
        plan = transplant.closure(donor, [index], Nowhere, assets=True)
        classes = Counter(p.cls(j) for j in plan.bring)
        return dict(path=path, donor=Path(donor_path).stem, objects=len(plan.bring),
                    bytes=sum(p.exports[j - 1]['size'] for j in plan.bring), classes=dict(classes.most_common(8)),
                    cut=len(plan.cut))
    except Exception as error:      # noqa: BLE001
        return dict(path=path, error=repr(error)[:200])


_SCHEMA = None


def run(game, out, jobs, only=None, closures=0):
    import library_donors
    import settings
    donors = [d for d in library_donors.donors(game) if not only or d[0] in only]
    started = time.time()
    with multiprocessing.get_context('spawn').Pool(jobs) as pool:
        records = []
        for k, rec in enumerate(pool.imap_unordered(survey, donors), 1):
            records.append(rec)
            if k % 25 == 0 or k == len(donors):
                print('%3d/%d read (%s)' % (k, len(donors), rec['map']), flush=True)
        result = merge(sorted(records, key=lambda r: r['map']))
        cooked = settings.game_cooked(game)
        placement(result, cooked)
        if closures:
            by_name = {n: p for n, _, p in donors}
            wanted = []
            for kind in ('effects', 'sounds'):
                for path, row in list(result[kind].items())[:closures]:
                    donor = next((by_name[m] for m in row['mapNames'] if m in by_name), None)
                    if donor and row['where'].get('export'):
                        wanted.append((path, str(donor), str(cooked)))
            for k, rec in enumerate(pool.imap_unordered(closure_job, wanted), 1):
                kind = 'effects' if rec['path'] in result['effects'] else 'sounds'
                result[kind][rec['path']]['closure'] = {k2: v for k2, v in rec.items() if k2 != 'path'}
            print('%d closures' % len(wanted), flush=True)
    result.update(read=time.strftime('%Y-%m-%d'), seconds=round(time.time() - started), kind=settings.game_kind(game),
                  maps=len(donors))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(result, indent=1, default=lambda v: sorted(v) if isinstance(v, set) else str(v))
                         + '\n', encoding='utf-8', newline='\n')
    print('written', out, 'in', round(time.time() - started), 's')
    return result


def main(argv=None):
    import settings
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--game', help='the game install (default: the game setting\'s)')
    ap.add_argument('--out', required=True, help='the JSON file to write')
    ap.add_argument('--jobs', type=int, default=6)
    ap.add_argument('--maps', nargs='*', help='only these maps (by name)')
    ap.add_argument('--closures', type=int, default=0, help='measure the N commonest effects and sounds brought over')
    a = ap.parse_args(argv)
    game = Path(a.game) if a.game else settings.game_install(settings.load_settings())[0]
    if game is None:
        raise SystemExit('no game install: give --game')
    run(game, a.out, a.jobs, set(a.maps) if a.maps else None, a.closures)


if __name__ == '__main__':
    main()
