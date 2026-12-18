"""A research tool (not shipped): the asset library plan's audit A5, over the game install's maps. Which pieces carry a
fracturing component's `DestroyedMaterials` (the material each slot draws once the piece is damaged), how each slot's
destroyed material relates to its intact one, and which slots go without one.

  python -B tools/upk/audit_destroyed.py [--game <install>] --out <folder> [--jobs 8] [--maps <map> ...]

Every base map and stream the install's map list names and Firaxis cooked (library_donors.donors) is read in worker
processes through the shipped readers: the viewer's Package for properties, material_facts' records of a material, a
mesh and a placed component. The class defaults the maps' components fall back on (`bUsesDestroyedMaterials` and its
kin of `XComFracLevelActor`, `XComDecoFracLevelActor` and the engine's own fracturing actor) are read from the script
packages. Nothing is written but the output folder.

Writes <out>/destroyed.json: names, counts and sizes only (no GUID or other bytes of the game's files):

- `carriers`: every export that saves DestroyedMaterials, by its class and its owner's class, placed (under a map's
  level) or not (an archetype); every fracturing component, whether it saves one, whether its flags (its own, its
  archetype's, its class default's) switch it on.
- `slots`: each placed fracturing component's slots (by element index, as the game's GetMaterial reads them) with a
  destroyed material, by how it relates to the slot's intact material: the same object, the intact's name with
  `_Destroyed` (and whether it is an instance of the intact one, with the `Damaged` switch on), another, or none; the
  list's length against the mesh's elements.
- `destroyed`: the destroyed materials themselves: their class, root, permutation and switches, how many intact ones
  share each.
- `masters`: by the intact material's root, how its slots are covered.
"""
import argparse
from collections import Counter, defaultdict
import json
import multiprocessing
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import paths  # noqa: E402
paths.use('upk', 'viewer')
from material_facts import FRACTURING, LEVEL, MATERIAL_CLASSES, chain, component_record, material_record  # noqa: E402

FLAGS = ('bUsesDestroyedMaterials', 'bUseVertexColorDestruction', 'bRequiresVertexColorInit', 'bPreventChunkRemoval')
SUFFIX = '_Destroyed'
# the classes whose default fracturing component a map's component may fall back on (read from the script packages)
DEFAULTS = (('XComGame', 'Default__XComDecoFracLevelActor.FracturedStaticMeshComponent0'),
            ('XComGame', 'Default__XComFracLevelActor.FracturedStaticMeshComponent0'),
            ('Engine', 'Default__FracturedStaticMeshActor.FracturedStaticMeshComponent0'),
            ('Engine', 'Default__FracturedStaticMeshComponent'),
            ('Engine', 'Default__FracturedBaseComponent'))


def _flags(p, i):
    """{flag: True/False/None} as the export or its archetypes in the package save them (None: not saved, the class
    default applies)."""
    return {f: p.effective(i, f, None) for f in FLAGS}


def _material(p, path, cache):
    """material_record of `path` in `p` (by path), with its chain's records gathered, or None."""
    if path in cache:
        return cache[path]
    i = p.by_name.get(path)
    rec = None
    if i and p.cls(i) in MATERIAL_CLASSES:
        try:
            rec = material_record(p, i)
        except (ValueError, KeyError, IndexError):
            rec = None
    cache[path] = rec
    return rec


def _chain(p, path, cache):
    records = {}
    link = path
    for _ in range(32):
        rec = _material(p, link, cache)
        if rec is None:
            break
        records[link] = rec
        link = rec.get('parent')
        if not link or link in records:
            break
    return chain(records, path), records


def _switches(records, links):
    """{switch: on} the material draws with: its nearest permutation's overrides (material_rows.switches' rule, without
    the root's defaults)."""
    for link in links[:-1]:
        perm = (records.get(link) or {}).get('permutation')
        if perm:
            return {n: bool(v) for n, v, o in perm.get('switches') or [] if o}
    return {}


def relation(intact, destroyed, p, cache):
    """How a slot's destroyed material relates to its intact one: 'none' (no destroyed material), 'same' (the one
    object), 'twin' (the intact's name with _Destroyed), 'other'; with whether the destroyed is an instance of the intact
    (`child`) and the switches it draws with."""
    if not destroyed:
        return dict(kind='none')
    if not intact:
        return dict(kind='no-intact')
    if destroyed == intact:
        return dict(kind='same')
    links, records = _chain(p, destroyed, cache)
    child = len(links) > 1 and links[1] == intact
    kind = 'twin' if destroyed == intact + SUFFIX else 'twin-elsewhere' if destroyed.rsplit('.', 1)[-1] == \
        intact.rsplit('.', 1)[-1] + SUFFIX else 'other'
    return dict(kind=kind, child=child, switches=_switches(records, links), root=links[-1])


def scan_package(args):
    """(map name, role, path) -> what the package's DestroyedMaterials are."""
    name, role, path = args
    from package import Package
    started = time.time()
    out = dict(name=name, role=role, carriers=Counter(), components=[], destroyed={}, failed=Counter())
    try:
        p = Package(path)
    except (ValueError, OSError) as error:
        out['failed']['package: %s' % str(error)[:120]] += 1
        return out
    cache, meshes = {}, {}
    for i in range(1, len(p.exports) + 1):
        cls = p.cls(i)
        try:
            saved = p.own(i, 'DestroyedMaterials')
        except (ValueError, KeyError, IndexError) as error:
            out['failed']['%s: %s' % (cls, str(error)[:100])] += 1
            continue
        placed = p.paths[i - 1].startswith(LEVEL)
        outer = p.exports[i - 1]['outer']
        owner = p.cls(outer) if outer > 0 else None
        if saved is not None:
            out['carriers'][json.dumps([cls, owner, placed])] += 1
        if cls not in FRACTURING or not placed:
            continue
        try:
            rec = component_record(p, i, meshes)
            effective = p.effective(i, 'DestroyedMaterials')
            destroyed = [p.name(x) if x else None for x in p.refs(effective)] if effective is not None else []
            own_materials = [p.name(x) if x else None for x in p.refs(p.effective(i, 'Materials'))]
            flags = _flags(p, i)
        except (ValueError, KeyError, IndexError) as error:
            out['failed']['%s: %s' % (cls, str(error)[:100])] += 1
            continue
        mesh = meshes.get(p.effective(i, 'StaticMesh', 0) or 0) or {}
        # the slots by element index: GetMaterial(i) reads Materials[i], else the mesh's element i
        elements = len(mesh.get('sections') or [])
        intact = []
        for k in range(elements):
            m = own_materials[k] if k < len(own_materials) and own_materials[k] else (mesh.get('sections') or [None])[k]
            intact.append(m)
        slots = []
        for k in range(max(elements, len(destroyed))):
            d = destroyed[k] if k < len(destroyed) else None
            m = intact[k] if k < len(intact) else None
            r = relation(m, d, p, cache)
            r['root'] = r.get('root') or (_chain(p, m, cache)[0][-1] if m else None)
            if m:
                ilinks, irecords = _chain(p, m, cache)
                r['intactRoot'] = ilinks[-1]
                r['intactSwitches'] = _switches(irecords, ilinks)
            r['beyond'] = k >= elements
            slots.append(r)
            if d:
                row = out['destroyed'].setdefault(d, dict(uses=0, intact=Counter()))
                row['uses'] += 1
                row['intact'][m or ''] += 1
        actor = p.exports[i - 1]['outer']
        out['components'].append(dict(owner=p.cls(actor) if actor > 0 else None, mesh=rec.get('mesh'),
                                      archetype=p.name(p.exports[i - 1]['arch']) if p.exports[i - 1]['arch'] else None,
                                      saves=p.own(i, 'DestroyedMaterials') is not None,
                                      inherited=p.own(i, 'DestroyedMaterials') is None and effective is not None,
                                      length=len(destroyed), elements=elements, materials=len(own_materials),
                                      flags=flags, slots=slots))
    for d, row in out['destroyed'].items():
        links, records = _chain(p, d, cache)
        rec = records.get(d) or {}
        row.update(cls=rec.get('cls'), root=links[-1], permutation='permutation' in rec,
                   switches=_switches(records, links), parent=rec.get('parent'))
        row['intact'] = dict(row['intact'])
    out['carriers'] = dict(out['carriers'])
    out['failed'] = dict(out['failed'])
    out['seconds'] = round(time.time() - started, 2)
    return out


def class_defaults(game):
    """{object: {flag: value}} of the class defaults (DEFAULTS) as the script packages save them: (flag absent: the
    property's own default, off)."""
    import settings
    from package import Package
    out = {}
    for package, path in DEFAULTS:
        for folder in settings.cooked_folders(game):
            file = Path(folder) / (package + '.upk')
            if not file.is_file():
                continue
            p = Package(file)
            i = p.by_name.get(path)
            if i is None:
                continue
            out['%s.%s' % (package, path)] = {f: p.own(i, f) for f in FLAGS}
            break
    return out


def merge(scans, defaults):
    """The evidence document from the packages' scans."""
    carriers = Counter()
    for s in scans:
        for key, n in s['carriers'].items():
            carriers[key] += n
    deco = defaults.get('XComGame.Default__XComDecoFracLevelActor.FracturedStaticMeshComponent0') or {}
    frac = defaults.get('XComGame.Default__XComFracLevelActor.FracturedStaticMeshComponent0') or {}

    def default_for(owner, flag):
        table = deco if owner == 'XComDecoFracLevelActor' else frac if owner == 'XComFracLevelActor' else {}
        return bool(table.get(flag))
    comps = Counter()
    by_owner = defaultdict(Counter)
    lengths = Counter()
    relations = Counter()
    relations_on = Counter()
    kinds_by_root = defaultdict(Counter)
    child = Counter()
    switches = Counter()
    beyond = Counter()
    intact_damaged_switch = Counter()
    maps_with = Counter()
    others, shorter = Counter(), Counter()
    for s in scans:
        if any(c['length'] for c in s['components']):
            maps_with['with'] += 1
        else:
            maps_with['without'] += 1
        for c in s['components']:
            uses = c['flags']['bUsesDestroyedMaterials']
            on = default_for(c['owner'], 'bUsesDestroyedMaterials') if uses is None else bool(uses)
            vc = c['flags']['bUseVertexColorDestruction']
            vc = default_for(c['owner'], 'bUseVertexColorDestruction') if vc is None else bool(vc)
            comps['components'] += 1
            comps['saves' if c['saves'] else 'inherits' if c['inherited'] else 'none'] += 1
            comps['flagOn' if on else 'flagOff'] += 1
            comps['vertexColourOn' if vc else 'vertexColourOff'] += 1
            if on and not c['length']:
                comps['flagOnNoList'] += 1
            if c['length'] and not on:
                comps['listFlagOff'] += 1
            row = by_owner[c['owner'] or 'none']
            row['components'] += 1
            row['withList'] += bool(c['length'])
            row['flagOn'] += on
            row['vertexColourOn'] += vc
            if c['length'] and c['length'] < c['elements']:
                shorter[json.dumps([c['owner'], c['length'], c['elements']])] += 1
            lengths['equal' if c['length'] == c['elements'] else 'none' if not c['length'] else
                    'shorter' if c['length'] < c['elements'] else 'longer'] += 1
            for r in c['slots']:
                if r['beyond']:
                    beyond[r['kind']] += 1
                    continue
                relations[r['kind']] += 1
                if on:
                    relations_on[r['kind']] += 1
                kinds_by_root[r.get('intactRoot') or 'none'][r['kind']] += 1
                if r['kind'] == 'other':
                    others[json.dumps([r.get('intactRoot'), r.get('root')])] += 1
                if r['kind'] in ('twin', 'twin-elsewhere', 'other'):
                    child['child' if r.get('child') else 'not a child'] += 1
                    for name, value in (r.get('switches') or {}).items():
                        switches['%s %s' % (name, 'on' if value else 'off')] += 1
                if 'Damaged' in (r.get('intactSwitches') or {}):
                    intact_damaged_switch['intact Damaged %s, destroyed %s' % (
                        'on' if r['intactSwitches']['Damaged'] else 'off', r['kind'])] += 1
    destroyed = {}
    for s in scans:
        for path, row in s['destroyed'].items():
            kept = destroyed.setdefault(path, dict(row, holders=0, uses=0, intact=Counter()))
            kept['holders'] += 1
            kept['uses'] += row['uses']
            kept['intact'].update(row['intact'])
    dest_roots = Counter(r['root'] for r in destroyed.values())
    dest_cls = Counter(r['cls'] for r in destroyed.values())
    dest_perm = Counter('own permutation' if r['permutation'] else 'none' for r in destroyed.values())
    dest_damaged = Counter('Damaged %s' % ('on' if (r['switches'] or {}).get('Damaged') else
                                           'off' if 'Damaged' in (r['switches'] or {}) else 'unset')
                           for r in destroyed.values())
    shared = Counter(len([k for k in r['intact'] if k]) for r in destroyed.values())
    masters = {root: dict(sorted(v.items())) for root, v in sorted(kinds_by_root.items(), key=lambda kv: -sum(kv[1].values()))}
    return dict(
        read=time.strftime('%Y-%m-%d'), maps=len(scans), mapsWithLists=dict(maps_with), classDefaults=defaults,
        carriers=[dict(cls=json.loads(k)[0], owner=json.loads(k)[1], placed=json.loads(k)[2], count=n)
                  for k, n in carriers.most_common()],
        components=dict(comps), byOwner={k: dict(v) for k, v in sorted(by_owner.items())}, lengths=dict(lengths),
        slots=dict(relations), slotsFlagOn=dict(relations_on), beyondElements=dict(beyond),
        others=[dict(intactRoot=json.loads(k)[0], destroyedRoot=json.loads(k)[1], slots=n) for k, n in others.most_common()],
        shorter=[dict(owner=json.loads(k)[0], length=json.loads(k)[1], elements=json.loads(k)[2], components=n)
                 for k, n in shorter.most_common()],
        twins=dict(child), twinSwitches=dict(switches), intactDamagedSwitch=dict(intact_damaged_switch),
        destroyed=dict(count=len(destroyed), cls=dict(dest_cls), roots=dict(dest_roots.most_common()),
                       permutation=dict(dest_perm), damaged=dict(dest_damaged),
                       intactShared={str(k): v for k, v in sorted(shared.items())},
                       mostUsed=[dict(path=p, uses=r['uses'], holders=r['holders'], root=r['root'],
                                      intact=[k for k, _ in Counter(r['intact']).most_common(3)])
                                 for p, r in sorted(destroyed.items(), key=lambda kv: -kv[1]['uses'])[:12]]),
        masters=masters,
        failed=dict(sum((Counter(s['failed']) for s in scans), Counter())))


def run(game, out, jobs, only=None):
    import library_donors
    donors = [d for d in library_donors.donors(game) if not only or d[0] in only]
    started = time.time()
    with multiprocessing.get_context('spawn').Pool(jobs) as pool:
        scans = []
        for k, scan in enumerate(pool.imap_unordered(scan_package, [(n, r, str(p)) for n, r, p in donors]), 1):
            scans.append(scan)
            print('%3d/%d %-32s %5.1f s %s' % (k, len(donors), scan['name'], scan.get('seconds', 0),
                                              scan['failed'] or ''), flush=True)
    scans.sort(key=lambda s: s['name'].lower())
    doc = merge(scans, class_defaults(game))
    doc['seconds'] = round(time.time() - started)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'destroyed.json').write_text(json.dumps(doc, indent=1, sort_keys=True) + '\n', encoding='utf-8', newline='\n')
    print('written', out, 'in', doc['seconds'], 's')
    return doc


def main(argv=None):
    import settings
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--game', help='the game install (default: the game setting\'s)')
    ap.add_argument('--out', required=True, help='the folder to write destroyed.json in')
    ap.add_argument('--jobs', type=int, default=8)
    ap.add_argument('--maps', nargs='*', help='only these maps (by name)')
    a = ap.parse_args(argv)
    game = Path(a.game) if a.game else settings.game_install(settings.load_settings())[0]
    if game is None:
        raise SystemExit('no game install: give --game')
    run(game, a.out, a.jobs, set(a.maps) if a.maps else None)


if __name__ == '__main__':
    main()
