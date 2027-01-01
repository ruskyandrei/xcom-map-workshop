"""A destructible prop's looks in its damaged and destroyed states (the broken props plan, S21, export 52): read from
the actor's events and its mesh component's swap records. The one reader of them, for the export (export.py
`Exporter.prop_states`) and the Build (tools/bake/prop_state.py).

What the game does (<lab>\\reference\\XComGame-decompiled: XComDestructibleActor.uc and its action classes; the
findings register, F-260 to F-262):
- A prop's state is its script state (`_Pristine`, `_Damaged`, `_Destroyed`), entered by damage. What a state does is
  a list of events on the actor, `DamagedEvents` and `DestroyedEvents` (arrays of {Time, Turns, Action}), each action
  an object under the actor. Every placed actor saves its own lists; one that saves none takes its archetype's.
- The actions that change the look: `SwapStaticMesh` (its MeshCue's mesh on the component; collision off with
  bDisableCollision; the component's material overrides cleared with MaterialOverrideMode OVERRIDE_Remove, the
  class's default), `Hide` (the mesh taken away: gone), `SwapMaterial` (MaterialsToSwap on the component). An action
  with bEnabled off does nothing.
- Enemy Within's static mesh component keeps two mesh-swap records after its LODs (native_fields.mesh_lods): slot 0
  the damaged state's mesh, slot 1 the destroyed state's, each with that mesh's own lightmap and shadow maps, baked by
  the game's editor where the piece stands. A swap draws the swap mesh with its record's light unless the actor
  saves bReuseOriginalMeshLightMap.

`states(p, actor)` gives, for each state with events, dict(look, mesh, slot, swapLight, collisionOff, removeLightmap,
keepMaterials, materialSwaps, blast, burns, remoteEvents, source):
  look           'mesh' (an enabled swap to a mesh), 'material' (an enabled material swap), 'gone' (an enabled Hide,
                 or a swap whose cue names no mesh), or None (the look doesn't change: a car's damaged state burns)
  mesh           the swap's mesh (an export index, or an import's negative one), 0 for none: the cue's mesh the
                 component's swap record names, else its first (three cues of the install list more than one)
  slot           the component's swap record of the state (0 damaged, 1 destroyed)
  swapLight      whether that record names the mesh and the actor doesn't reuse its whole mesh's light: the record's
                 lightmap and shadow maps are the swap mesh's own
  keepMaterials  whether the component's material overrides stay on the swap mesh (OVERRIDE_Keep)
  materialSwaps  a material swap's [dict(material, index: its material index, None for all)]
  blast, burns   a RadialDamage, a DamageOverTime among the state's actions
  remoteEvents   the Kismet remote events the state's actions fire (their names)
  source         'own' (the actor's lists) or 'archetype'
"""
from pathlib import Path
import sys
if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py (review finding 54)
import paths  # noqa: E402
paths.use('upk')
import native_fields  # noqa: E402

STATES = (('damaged', 'DamagedEvents', 0), ('destroyed', 'DestroyedEvents', 1))
# the classes whose states the editor builds: doors (XComInteractiveLevelActor) and collectibles (XComCollectible) are
# left out of the first version (the plan's decision 8)
STATE_CLASSES = frozenset({'XComDestructibleActor'})
LOOKS = ('mesh', 'material', 'gone')


def short_class(cls):
    return cls.rsplit('Action_', 1)[-1]


def events(p, actor, key):
    """([(action export, its class's short name, enabled)], 'own' | 'archetype' | None) of the actor's own list `key`,
    else its nearest archetype's that saves one."""
    seen, i = set(), actor
    while i > 0 and i not in seen:
        seen.add(i)
        raw = p.own(i, key)
        if raw is not None:
            out = []
            for s in p.structs(raw) if isinstance(raw, bytes) else []:
                a = s.get(('Action', 0), {}).get('value') or 0
                if a > 0:
                    out.append((a, short_class(p.cls(a)), p.effective(a, 'bEnabled', True) is not False))
            return out, 'own' if i == actor else 'archetype'
        i = p.exports[i - 1]['arch']
    return [], None


def cue_meshes(p, action):
    """The meshes a mesh swap's cue lists (0 for an entry with none), in order."""
    cue = p.effective(action, 'MeshCue', 0) or 0
    if cue <= 0:
        return []
    raw = p.effective(cue, 'StaticMeshes')
    return [s.get(('StaticMesh', 0), {}).get('value') or 0 for s in p.structs(raw)] if isinstance(raw, bytes) else []


def component(p, actor):
    """The actor's own static mesh component (an export under it), or 0."""
    c = p.effective(actor, 'StaticMeshComponent', 0) or 0
    return c if c > 0 and p.exports[c - 1]['outer'] == actor and 'StaticMeshComponent' in p.cls(c) else 0


def swap_records(p, comp):
    """The component's mesh-swap records (native_fields.mesh_lods): dict(lods, swaps, swapMeshes), or None where it
    has none or they don't read."""
    if not comp:
        return None
    try:
        found = native_fields.mesh_lods(p.native(comp), p)
    except ValueError:
        return None
    return found if len(found['swaps']) == 2 and len(found['swapMeshes']) == 2 else None


def material_swaps(p, action):
    out = []
    raw = p.effective(action, 'MaterialsToSwap')
    for s in p.structs(raw) if isinstance(raw, bytes) else []:
        material = s.get(('SwapMaterial', 0), {}).get('value') or 0
        every = str(s.get(('SwapType', 0), {}).get('value') or '') == 'SWAP_AllIndices'
        out.append(dict(material=material, index=None if every else int(s.get(('MaterialIndex', 0), {}).get('value') or 0)))
    return out


def states(p, actor):
    """{state: its record (the module's docstring)} for each state whose list has events; {} for an actor of a class
    whose states aren't built (STATE_CLASSES) or with none."""
    if p.cls(actor) not in STATE_CLASSES:
        return {}
    comp = component(p, actor)
    records = None
    reuse = bool(p.effective(actor, 'bReuseOriginalMeshLightMap', False))
    out = {}
    for state, key, slot in STATES:
        found, source = events(p, actor, key)
        if not found:
            continue
        on = [(a, c) for a, c, enabled in found if enabled]
        kinds = {c for _, c in on}
        swaps = [a for a, c in on if c == 'SwapStaticMesh']
        rec = dict(look=None, mesh=0, slot=slot, swapLight=False, collisionOff=False, removeLightmap=False,
                   keepMaterials=False, materialSwaps=[], blast='RadialDamage' in kinds,
                   burns='DamageOverTime' in kinds,
                   remoteEvents=sorted({str(p.effective(a, 'RemoteEvent', '') or '') for a, c in on if c == 'RemoteEvent'}
                                       - {''}),
                   source=source)
        cue = [m for m in cue_meshes(p, swaps[0]) if m] if swaps else []
        if 'Hide' in kinds or (swaps and not cue):
            rec['look'] = 'gone'
        elif swaps:
            if records is None:
                records = swap_records(p, comp) or {}
            named = records['swapMeshes'][slot]['ref'] if records else 0
            action = swaps[0]
            rec.update(look='mesh', mesh=named if named in cue else cue[0], swapLight=bool(named in cue and not reuse),
                       collisionOff=bool(p.effective(action, 'bDisableCollision', False)),
                       removeLightmap=bool(p.effective(action, 'bRemoveLightmap', False)),
                       keepMaterials=str(p.effective(action, 'MaterialOverrideMode', '') or '') == 'OVERRIDE_Keep')
        elif 'SwapMaterial' in kinds:
            rec.update(look='material', materialSwaps=[s for a, c in on if c == 'SwapMaterial' for s in material_swaps(p, a)])
        out[state] = rec
    return out


def destroyed_look(states):
    """What a prop leaves when destroyed, from the package or export. A mesh swap counts even where the
    exporter cannot draw the named mesh. A damaged mesh, material change or effect alone is inconclusive."""
    look = ((states or {}).get('destroyed') or {}).get('look')
    return look if look in ('mesh', 'gone') else 'unknown'


def swapped_materials(materials, swaps):
    """A component's material per slot (`materials`, references) with a material swap's `swaps` made on it."""
    out = list(materials)
    for s in swaps:
        if s['index'] is None:
            out = [s['material']] * max(1, len(out))
        else:
            out += [0] * (s['index'] + 1 - len(out))
            out[s['index']] = s['material']
    return out


def patch_archetypes(p):
    """The archetypes (short names) a Long War patch level's script picks pieces by (SeqAct_GetActorsByFilter's
    ArchetypeFilter), when the level adds destruction events at load (SeqAct_AddDestructibleActorEvent; findings
    register F-163, F-260); [] for a level that adds none. A piece of one of them built broken gets events again as the
    level loads (the broken props plan, 2.7): the compiler notes it."""
    adds, names = False, set()
    for i in range(1, len(p.exports) + 1):
        cls = p.cls(i)
        if cls not in ('SeqAct_AddDestructibleActorEvent', 'SeqAct_GetActorsByFilter') or 'Default__' in p.name(i):
            continue
        if cls == 'SeqAct_AddDestructibleActorEvent':
            adds = True
        elif p.own(i, 'ArchetypeFilter'):
            names.add(str(p.own(i, 'ArchetypeFilter')))
    return sorted(names) if adds else []
