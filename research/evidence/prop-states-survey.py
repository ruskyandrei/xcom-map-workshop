"""Read-only survey for props built already broken (the broken props plan, S21, stage D0): what a destructible prop's
damaged and destroyed states look like, and what the game keeps beside its mesh to draw them.

Over every package with a level in the install's CookedPCConsole (or the maps named with --maps), each placed
destructible of the persistent level (XComDestructibleActor and the classes built on it):

  states      each state's events (DamagedEvents, DestroyedEvents), the actor's own or its archetype's, and its look:
              'mesh' (an enabled SwapStaticMesh to a mesh), 'material' (an enabled SwapMaterial), 'gone' (an enabled
              Hide, or a swap to no mesh), 'same' (none of them); whether it blasts (RadialDamage), burns
              (DamageOverTime) or fires a remote event
  swaps       each mesh swap: its cue's meshes (more than one: which the component names), bDisableCollision,
              bRemoveLightmap, MaterialOverrideMode; the component's two mesh-swap records (Enemy Within keeps two
              LOD records and two meshes after a static mesh component's LODs, slot 0 for the damaged mesh and slot
              1 for the destroyed one: native_fields.mesh_lods): whether the slot names the swap's mesh and what
              lightmap its record holds (none, per vertex, in textures) and whether it has shadow maps; the actor's
              bReuseOriginalMeshLightMap
  uv          the swap mesh's LightMapCoordinateIndex, UV channels and LightMapResolution against the whole mesh's
  premade     actors whose component draws one of their own swap meshes (a piece the map places broken)
  kismet      the uses of SeqAct_SetDestructibleActorState, and Long War's SeqAct_AddDestructibleActorEvent with the
              archetypes its level's filters name (SeqAct_GetActorsByFilter's ArchetypeFilter)

Uses the configured install's CookedPCConsole (XCOM_COOKED names another). Prints a summary; --output saves the JSON
(counts, and a few examples of each). No game file is written.

  python -B research/evidence/prop-states-survey.py [--maps URB_Bar ...] [--jobs 6] [--output <out.json>]
"""
import argparse
from collections import Counter
import json
import multiprocessing
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
for folder in ('upk', 'viewer', 'bake', 'lab'):
    sys.path.insert(0, str(ROOT / 'tools' / folder))

PL = 'TheWorld.PersistentLevel'
DESTRUCTIBLE = ('XComDestructibleActor', 'XComInteractiveLevelActor', 'XComCollectible', 'XComFriendlyDestructibleActor')
STATES = (('damaged', 'DamagedEvents', 0), ('destroyed', 'DestroyedEvents', 1))
LIGHTMAP = {0: 'none', 1: 'vertex', 2: 'texture'}
EXAMPLES = 6


def short(name):
    return name.rsplit('.', 1)[-1] if name else name


def chain(p, i):
    out = []
    while i > 0 and i not in out:
        out.append(i)
        i = p.exports[i - 1]['arch']
    return out


def events(p, actor, key):
    """[(action export, class, enabled)] of the actor's own list, else its nearest archetype's."""
    for i in chain(p, actor):
        raw = p.own(i, key)
        if raw is None:
            continue
        out = []
        for s in p.structs(raw) if isinstance(raw, bytes) else []:
            a = s.get(('Action', 0), {}).get('value') or 0
            if a > 0:
                out.append((a, p.cls(a), p.effective(a, 'bEnabled', True) is not False))
        return out, 'own' if i == actor else 'archetype'
    return [], None


def cue_meshes(p, action):
    cue = p.effective(action, 'MeshCue', 0) or 0
    if cue <= 0:
        return []
    raw = p.effective(cue, 'StaticMeshes')
    return [s.get(('StaticMesh', 0), {}).get('value') or 0 for s in p.structs(raw)] if isinstance(raw, bytes) else []


def mesh_head(p, mesh):
    """(LOD 0's UV channels, its vertex count) of a cooked static mesh, read up to its vertex stream's header."""
    from package import Reader
    e = p.exports[mesh - 1]
    r = Reader(p.data, p.properties(mesh)[1], e['off'] + e['size'])
    r.take(28 + 4 + 24)
    r.array_bytes()
    r.array_bytes()
    r.take(8)
    r.take(r.count() * 7)
    r.take(4)
    if not 1 <= r.count() <= 16:
        raise ValueError('a LOD count out of range')
    r.take(16)
    for _ in range(r.count()):
        r.take(36)
        r.take(r.count() * 8)
        r.take(1)
    r.take(8)
    r.array_bytes()
    texcoords, _, vertices, _ = struct.unpack('<4I', r.take(16))
    return texcoords, vertices


def component_lods(p, comp):
    import native_fields
    from package import Reader
    e = p.exports[comp - 1]
    return native_fields.mesh_lods(Reader(p.data, p.properties(comp)[1], e['off'] + e['size']), p)


def mesh_facts(p, mesh, heads):
    if mesh not in heads:
        try:
            uvs, vertices = mesh_head(p, mesh) if mesh > 0 and p.cls(mesh) == 'StaticMesh' else (None, None)
        except Exception as error:      # noqa: BLE001  (counted, not fatal)
            uvs, vertices = None, 'unread: %s' % str(error)[:60]
        heads[mesh] = dict(uvs=uvs, vertices=vertices,
                           channel=p.effective(mesh, 'LightMapCoordinateIndex', 0) if mesh > 0 else None,
                           resolution=p.effective(mesh, 'LightMapResolution', 0) if mesh > 0 else None)
    return heads[mesh]


def survey(path):
    try:
        from package import Package
        p = Package(path)
        level = p.by_name.get(PL)
        rec = dict(map=Path(path).stem, actors=0, states=Counter(), swaps=Counter(), uv=Counter(), premade=[],
                   setState=0, addEvents=0, addArchetypes=[], examples={}, records=Counter(), remote=0)
        if level is None:
            return dict(map=rec['map'], skip='no level')
        heads = {}

        def example(key, value):
            rec['examples'].setdefault(key, [])
            if len(rec['examples'][key]) < EXAMPLES:
                rec['examples'][key].append(value)
        for i in range(1, len(p.exports) + 1):
            cls = p.cls(i)
            if cls == 'SeqAct_SetDestructibleActorState':
                rec['setState'] += 1
            elif cls == 'SeqAct_AddDestructibleActorEvent' and 'Default__' not in p.name(i):
                rec['addEvents'] += 1
            if p.exports[i - 1]['outer'] != level or cls not in DESTRUCTIBLE:
                continue
            rec['actors'] += 1
            comp = p.effective(i, 'StaticMeshComponent', 0) or 0
            own_comp = comp > 0 and p.exports[comp - 1]['outer'] == i
            mesh = p.effective(comp, 'StaticMesh', 0) if comp > 0 else 0
            lods = None
            if own_comp and 'MeshComponent' in p.cls(comp):
                try:
                    lods = component_lods(p, comp)
                    rec['records'][('lods', len(lods['lods']), 'swaps', len(lods['swaps']))] += 1
                except Exception as error:  # noqa: BLE001
                    rec['records'][('unread', str(error)[:40])] += 1
            reuse = bool(p.effective(i, 'bReuseOriginalMeshLightMap', False))
            swapped = set()
            for state, key, slot in STATES:
                found, source = events(p, i, key)
                enabled = [(a, c) for a, c, on in found if on]
                kinds = {c.split('Action_')[-1] for _, c in enabled}
                swaps = [a for a, c in enabled if c.endswith('SwapStaticMesh')]
                meshes = [cue_meshes(p, a) for a in swaps]
                if 'Hide' in kinds or (swaps and not any(m for ms in meshes for m in ms)):
                    look = 'gone'
                elif swaps:
                    look = 'mesh'
                elif 'SwapMaterial' in kinds:
                    look = 'material'
                else:
                    look = 'same'
                rec['states'][(cls, state, look)] += 1
                if 'RemoteEvent' in kinds:
                    rec['remote'] += 1
                if look != 'mesh':
                    continue
                action, cue = swaps[0], [m for m in meshes[0] if m]
                swapped.update(cue)
                slot_mesh = lods['swapMeshes'][slot]['ref'] if lods and len(lods['swapMeshes']) == 2 else None
                slot_lod = lods['swaps'][slot] if lods and len(lods['swaps']) == 2 else None
                target = slot_mesh if slot_mesh and slot_mesh in cue else (cue[0] if cue else 0)
                lightmap = LIGHTMAP.get(slot_lod['lightmap']['type']) if slot_lod else 'no record'
                whole_lightmap = LIGHTMAP.get(lods['lods'][0]['lightmap']['type']) if lods and lods['lods'] else None
                row = dict(slot='names the swap mesh' if slot_mesh and slot_mesh in cue else
                           'names another mesh' if slot_mesh else 'names none',
                           cue=len(cue), slotLightmap=lightmap, wholeLightmap=whole_lightmap,
                           shadowMaps=bool(slot_lod and slot_lod['shadowMaps']),
                           painted=bool(lods and lods['lods'] and lods['lods'][0]['overrideVertexColors']),
                           collisionOff=bool(p.effective(action, 'bDisableCollision', False)),
                           removeLightmap=bool(p.effective(action, 'bRemoveLightmap', False)),
                           materials=p.effective(action, 'MaterialOverrideMode', None) or 'OVERRIDE_Remove (default)',
                           reuseOriginal=reuse)
                for k, v in row.items():
                    rec['swaps'][(state, k, str(v))] += 1
                if len(cue) > 1:
                    example('several meshes in a cue', dict(actor=short(p.name(i)), meshes=[p.name(m) for m in cue],
                                                            slot=p.name(slot_mesh) if slot_mesh else None))
                if row['slot'] != 'names the swap mesh':
                    example('slot not the swap mesh', dict(actor=short(p.name(i)), state=state, slot=row['slot']))
                whole, swap = mesh_facts(p, mesh, heads) if mesh else None, mesh_facts(p, target, heads)
                if whole and swap['uvs'] is not None and whole['uvs'] is not None:
                    rec['uv'][(state, 'channel there' if swap['channel'] < swap['uvs'] else 'channel missing')] += 1
                    rec['uv'][(state, 'same channel' if swap['channel'] == whole['channel'] else 'another channel')] += 1
                    rec['uv'][(state, 'resolution same' if swap['resolution'] == whole['resolution'] else
                               'resolution smaller' if swap['resolution'] < whole['resolution'] else 'resolution larger')] += 1
                    rec['uv'][(state, 'vertices same' if swap['vertices'] == whole['vertices'] else 'vertices differ')] += 1
                    if swap['resolution'] != whole['resolution']:
                        example('resolution differs', dict(actor=short(p.name(i)), state=state,
                                                           whole=[p.name(mesh), whole['resolution']],
                                                           swap=[p.name(target), swap['resolution']]))
                else:
                    rec['uv'][(state, 'mesh not read here')] += 1
            if mesh and mesh in swapped:
                rec['premade'].append(dict(actor=short(p.name(i)), mesh=p.name(mesh),
                                           archetype=p.name(p.exports[i - 1]['arch']) or None))
        if rec['addEvents']:
            names = set()
            for i in range(1, len(p.exports) + 1):
                if p.cls(i) == 'SeqAct_GetActorsByFilter' and 'Default__' not in p.name(i):
                    a = p.own(i, 'ArchetypeFilter')
                    if a:
                        names.add(str(a))
            rec['addArchetypes'] = sorted(names)
        for k in ('states', 'swaps', 'uv', 'records'):
            rec[k] = {'|'.join(map(str, key)): n for key, n in rec[k].items()}
        return rec
    except Exception as error:      # noqa: BLE001  (a package the reader can't open: said, not fatal)
        return dict(map=Path(path).stem, error=str(error)[:200])


def level_packages(cooked, only):
    import upkinfo
    out = []
    for path in sorted(Path(cooked).glob('*.upk')):
        if only and path.stem not in only:
            continue
        if not only:
            try:
                data, header = upkinfo.load(path)
                names, _, _ = upkinfo.tables(data, header)
            except Exception:       # noqa: BLE001
                continue
            if 'PersistentLevel' not in names:
                continue
        out.append(str(path))
    return out


def merge(records):
    total = dict(packages=0, actors=0, states=Counter(), swaps=Counter(), uv=Counter(), records=Counter(), premade=[],
                 setState={}, addEvents={}, remote=0, examples={}, errors=[])
    for r in records:
        if 'error' in r:
            total['errors'].append([r['map'], r['error']])
            continue
        if 'skip' in r:
            continue
        total['packages'] += 1
        total['actors'] += r['actors']
        total['remote'] += r['remote']
        for k in ('states', 'swaps', 'uv', 'records'):
            total[k].update(r[k])
        total['premade'] += [dict(m, map=r['map']) for m in r['premade']]
        if r['setState']:
            total['setState'][r['map']] = r['setState']
        if r['addEvents']:
            total['addEvents'][r['map']] = dict(uses=r['addEvents'], archetypes=r['addArchetypes'])
        for key, rows in r['examples'].items():
            have = total['examples'].setdefault(key, [])
            have += [dict(x, map=r['map']) for x in rows][:max(0, EXAMPLES - len(have))]
    for k in ('states', 'swaps', 'uv', 'records'):
        total[k] = dict(sorted(total[k].items()))
    return total


def main():
    a = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    a.add_argument('--maps', nargs='*')
    a.add_argument('--jobs', type=int, default=6)
    a.add_argument('--output', type=Path)
    args = a.parse_args()
    import labpaths
    cooked = labpaths.lwr_cooked()
    if cooked is None:
        a.error('no CookedPCConsole: set XCOM_COOKED, or the settings (python tools/viewer/viewer.py settings)')
    paths = level_packages(cooked, set(args.maps or ()))
    print(len(paths), 'packages with a level', flush=True)
    with multiprocessing.Pool(max(1, args.jobs)) as pool:
        records = list(pool.imap_unordered(survey, paths))
    total = merge(sorted(records, key=lambda r: r['map']))
    print(json.dumps({k: v for k, v in total.items() if k not in ('premade', 'examples')}, indent=1))
    print('premade', len(total['premade']))
    if args.output:
        args.output.write_text(json.dumps(total, indent=1) + '\n', encoding='utf-8', newline='\n')
        print('written', args.output)


if __name__ == '__main__':
    main()
