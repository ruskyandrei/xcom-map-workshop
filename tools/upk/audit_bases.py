"""A research tool (not shipped): the asset library plan's L0 audits, over the game install's maps. What a model's
material may be made from, and how heavy the game's own meshes are.

  python -B tools/upk/audit_bases.py [--game <install>] [--out <folder>] [--jobs 8] [--maps <map> ...]

Every base map and stream the install's map list names and Firaxis cooked (library_donors.donors) is read in worker
processes through the shipped readers: the viewer's Package for properties, materials.py for a material's compiled
resource and its own permutation, mesh.read_mesh for a mesh's first level of detail, collision.shape_counts for its
simple collision, lighting_records.component_record for a placed component's lightmap and native_fields.bulk_record
for a texture's mips. The install's one shader cache (shader_cache.py) gives each master's compiled shader maps, and
shader_slice.py what each samples. Nothing is written but the output folder.

Writes <out>/bases.json (A1, A3, A4, A7 and the candidate masters table), <out>/meshes.json (A8) and <out>/scan.json
(every record read, for a later question; large, not evidence). The audits, as the plan names them:

- A1: for each candidate master, its compiled shader maps (one a static permutation) and the vertex factories each
  covers; its instances, those with a permutation of their own and those that are instances of instances; its uses
  on placed plain (StaticMeshComponent and its kin) and fracturing (FracturedStaticMeshComponent) components, by mesh
  section; and the instances that are good to copy (no permutation of their own, few textures, held by a small map).
- A3: one instance of each master (the proof's control first) as a recipe: what it saves, its parent chain, the
  parameters it overrides against the master's defaults, the textures the master's compiled resource lists, its
  ReferencedTextureGuids against its textures' LightingGuid, its parameters' expression GUIDs against the master's
  own expressions, its physical material and the master's static switches.
- A4: the textures the candidates' instances name, by the parameter that names them (their role): format, sRGB,
  compression setting, UnpackMin, texture group, mips, NeverStream, texture cache.
- A7: what each master's compiled program (shader_slice, the page's own slice) reads for each output: which texture
  parameter and channel, which parameters (uniforms the instance can change) and how many constants are folded in;
  what the slice refuses (where the page falls back).
- A8: every distinct static and fracturing mesh: triangles, vertices, sections, levels of detail, lightmap
  resolution, simple collision pieces, by size; every map's placed mesh components, triangles and sections.
"""
import argparse
from collections import Counter, defaultdict
import json
import multiprocessing
from pathlib import Path
import statistics
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import paths  # noqa: E402
paths.use('upk', 'viewer')
from material_facts import (  # noqa: E402  (the readers the material index shares)
    FRACTURING, INSTANCED, LEVEL, MATERIAL_CLASSES, PLAIN, TEXTURE_CLASSES, TEXTURE_FIELDS, chain, component_record,
    material_record, matched_map, mesh_record, shader_maps, texture_record, uniform_defaults,
)

MASTERS = 'GEN_MaterialParents.Master_Materials.'
# The plan's candidate bases (its 2.1), then the fracturing ones its table lacks.
CANDIDATES = ('PROP_Objects', 'PROP_DifEms_Nrm', 'PROP_DifOpc_Nrm', 'PROP_Glass', 'VEH_Objects', 'ALIEN_Base',
              'ALIEN_Exterior', 'BLDG_Enterable', 'BLDG_Accessories', 'BLDG_Floors')
# The proof's copied instance (EXP-146; material_make.py) and the map it came from
CONTROL = ('URB_Bar', 'ArcadeMachine.Materials.ArcadeMachine')
TILE = 96.0
# A mesh's size by the longest side of its box, in tiles
SIZES = ((1, 'under a tile'), (2, '1 to 2 tiles'), (4, '2 to 4 tiles'), (8, '4 to 8 tiles'), (None, '8 tiles or more'))


# ---------------------------------------------------------------------------------------------- one package's records


def scan_package(args):
    """(map name, role, path) -> the package's records: materials, textures and meshes by path, its placed mesh
    components, and what failed to read (by reason)."""
    name, role, path = args
    from package import Package
    started = time.time()
    out = dict(name=name, role=role, bytes=Path(path).stat().st_size, materials={}, textures={}, meshes={},
               components=[], failed=Counter())
    try:
        p = Package(path)
    except (ValueError, OSError) as error:
        out['failed']['package: %s' % str(error)[:120]] += 1
        return out
    meshes = {}
    for i in range(1, len(p.exports) + 1):
        cls = p.cls(i)
        path_i = p.paths[i - 1]
        try:
            if cls in MATERIAL_CLASSES:
                out['materials'][path_i] = material_record(p, i)
            elif cls in TEXTURE_CLASSES:
                out['textures'][path_i] = texture_record(p, i)
            elif cls in PLAIN + FRACTURING + INSTANCED and path_i.startswith(LEVEL):
                out['components'].append(component_record(p, i, meshes))
            elif cls in ('StaticMesh', 'FracturedStaticMesh') and i not in meshes:
                meshes[i] = mesh_record(p, i)
        except (ValueError, KeyError, IndexError) as error:
            out['failed']['%s: %s' % (cls, str(error)[:100])] += 1
    out['meshes'] = {p.name(i): m for i, m in meshes.items()}
    out['seconds'] = round(time.time() - started, 2)
    out['failed'] = dict(out['failed'])
    return out


# ---------------------------------------------------------------------------------------------- merging the packages
def merge(scans):
    """{'materials', 'textures', 'meshes'}: each path's first record with `holders` (the maps that hold it, by name)
    and `variants` (how many differing records the holders give, the export's size and saved properties aside);
    `uses`: {material path: Counter of component kinds}; `maps`: each map's placed totals."""
    merged = dict(materials={}, textures={}, meshes={}, uses=defaultdict(Counter), maps={}, failed=Counter())
    for scan in sorted(scans, key=lambda s: s['name'].lower()):
        for kind in ('materials', 'textures', 'meshes'):
            for path, rec in scan[kind].items():
                kept = merged[kind].get(path)
                if kept is None:
                    kept = merged[kind][path] = dict(rec, holders=[], variants=1, _seen=[_key(rec)])
                elif _key(rec) not in kept['_seen']:
                    kept['_seen'].append(_key(rec))
                    kept['variants'] += 1
                kept['holders'].append(scan['name'])
        placed = Counter()
        for c in scan['components']:
            placed[c['kind']] += 1
            m = scan['meshes'].get(c['mesh']) if c.get('mesh') else None
            if m and 'triangles' in m:
                key = 'debris' if c['kind'] == 'debris' else ''
                placed[key + ('Triangles' if key else 'triangles')] += m['triangles']
                placed[key + ('Sections' if key else 'sections')] += len(m['sections'])
            for material in c.get('materials') or []:
                if material:
                    merged['uses'][material]['plain' if c['kind'] == 'debris' else c['kind']] += 1
        merged['maps'][scan['name']] = dict(role=scan['role'], bytes=scan['bytes'], **placed)
        merged['failed'].update(scan['failed'])
    for kind in ('materials', 'textures', 'meshes'):
        for rec in merged[kind].values():
            rec.pop('_seen', None)
    return merged


def _key(rec):
    return json.dumps({k: v for k, v in rec.items() if k not in ('size', 'saved', 'holders', 'variants')},
                      sort_keys=True, default=str)


# ---------------------------------------------------------------------------------------------- the survey and A1
def survey(merged):
    """The plan's 2.1 survey over the whole install: materials by class, roots and their instances, roots with one
    material, roots with no texture parameter, instances with a permutation of their own and of other instances, and
    the export's median size with and without a permutation."""
    materials = merged['materials']
    roots = Counter()
    textured = {}
    for path, rec in materials.items():
        root = chain(materials, path)[-1]
        roots[root] += 1
        if rec['cls'] == 'Material':
            textured[path] = any(e['cls'].startswith('TextureSample') for e in rec.get('expressions', {}).values())
    instances = [r for r in materials.values() if r['cls'] == 'MaterialInstanceConstant']
    own = [r for r in instances if 'permutation' in r]
    deep = [r for r in instances if r.get('parent') and materials.get(r['parent'], {}).get('cls') != 'Material']
    return dict(
        packages=len(merged['maps']), materials=len(materials),
        byClass=dict(Counter(r['cls'] for r in materials.values()).most_common()),
        roots=len(roots), rootsWithOneMaterial=sum(1 for n in roots.values() if n == 1),
        rootsWithNoTextureParameter=sum(1 for root in roots if root in textured and not textured[root]),
        rootsNotHeld=sum(1 for root in roots if root not in materials),
        largestRoots=dict(roots.most_common(12)),
        instances=len(instances), ownPermutation=len(own), instancesOfInstances=len(deep),
        medianBytes=dict(withoutPermutation=_median([r['size'] for r in instances if 'permutation' not in r]),
                         withPermutation=_median([r['size'] for r in own])))


def _median(values):
    return round(statistics.median(values)) if values else None


def candidates(merged, cache):
    """A1 and the candidate masters table: for each candidate master, its record (blend, usage flags, holders), its
    shader maps (switches, factories, the instances that draw with each), its instances counted (all, own
    permutation, of other instances, used on plain and fracturing components), its parameters (the master's own
    parameter expressions) and the names its instances set that it has no expression of (instanceOnly)."""
    materials, uses = merged['materials'], merged['uses']
    out = {}
    for short in CANDIDATES:
        path = MASTERS + short
        master = materials.get(path)
        if master is None:
            out[short] = dict(path=path, held=False)
            continue
        family = [p for p in materials if p != path and path in chain(materials, p)]
        rows = []
        drawn = Counter()
        for p in family:
            rec = materials[p]
            how, index = matched_map(cache, materials, p)
            drawn[index] += 1
            links = chain(materials, p)
            rows.append(dict(path=p, own='permutation' in rec, direct=rec.get('parent') == path, map=index,
                             match=how, plain=uses[p]['plain'], fracturing=uses[p]['fracturing'],
                             instanced=uses[p]['instanced'], holders=len(rec['holders']), depth=len(links) - 1,
                             permuted=any('permutation' in materials.get(x, {}) for x in links[:-1])))
        maps = shader_maps(cache, master['resource'])
        _, default_map = matched_map(cache, materials, path)
        sampled = {}
        for m in maps:
            sampled[m['index']] = set(uniform_defaults(cache, m['index'])['textures'])
        for m in maps:
            m['instances'] = drawn.get(m['index'], 0)
        names, extra = defaultdict(set), defaultdict(set)
        for name, e in master.get('expressions', {}).items():
            kind = ('textures' if e['cls'].startswith('TextureSample') else 'switches' if 'Switch' in e['cls']
                    else 'masks' if 'Mask' in e['cls'] else 'vectors' if 'Vector' in e['cls'] else 'scalars')
            names[kind].add(name)
        for p in family:
            for kind in ('textures', 'scalars', 'vectors'):
                extra[kind].update(set(materials[p].get(kind, {})) - names[kind])
        out[short] = dict(
            path=path, held=True, holders=len(master['holders']), variants=master['variants'],
            blend=master.get('BlendMode') or 'BLEND_Opaque', lighting=master.get('LightingModel') or 'MLM_Phong',
            twoSided=bool(master.get('TwoSided')), clip=master.get('OpacityMaskClipValue'),
            usage=master.get('usage', []),
            parameters={k: sorted(v) for k, v in sorted(names.items())},
            instanceOnly={k: sorted(v) for k, v in sorted(extra.items()) if v},
            instances=len(rows), ownPermutation=sum(r['own'] for r in rows),
            withoutPermutation=sum(not r['own'] for r in rows),
            ofInstances=sum(not r['direct'] for r in rows),
            unmatched=sum(1 for r in rows if r['map'] is None),
            uses=dict(plain=uses[path]['plain'] + sum(r['plain'] for r in rows),
                      fracturing=uses[path]['fracturing'] + sum(r['fracturing'] for r in rows),
                      instanced=uses[path]['instanced'] + sum(r['instanced'] for r in rows)),
            usedOnFracturing=sum(1 for r in rows if r['fracturing']), usedOnPlain=sum(1 for r in rows if r['plain']),
            defaultMap=default_map, maps=maps,
            copy=copy_candidates(merged, rows, sampled, 'fracturing' if short.startswith('BLDG_') else 'plain'),
            copyWithPermutation=copy_candidates(merged, rows, sampled,
                                                'fracturing' if short.startswith('BLDG_') else 'plain', True))
    return out


def dependencies(merged, rec):
    """What copying an instance brings besides itself: its textures (how many, how many in a texture cache, the bytes
    kept in the package) and its physical material."""
    textures = [t for t in rec.get('textures', {}).values() if t]
    cached = inline = 0
    for t in textures:
        trec = merged['textures'].get(t)
        if trec is None:
            continue
        cached += 1 if trec.get('cache') else 0
        inline += (trec.get('mips') or {}).get('inlineBytes', 0)
    return dict(textures=len(textures), cachedTextures=cached, inlineBytes=inline, phys=rec.get('phys'))


def copy_candidates(merged, rows, sampled, kind, permuted=False, count=4):
    """The instances best to copy, each with its dependencies and its smallest holder. Without `permuted`: those that
    draw with the master's own shader map (no permutation of their own or up their parents), so a copy needs only
    the master; with it, those with a permutation of their own (the copy carries its compiled resource, which the
    shader cache must match). First those that set every texture parameter their shader map samples (a copy can
    point each at a new texture), then those the game's maps place on components of `kind` (plain or fracturing),
    then those whose textures all lie in the shared texture cache (a copy brings their headers only), the master's
    direct children, the most holders, the smallest holder, the smallest export, then by name."""
    maps = merged['maps']
    picks = []
    for r in rows:
        if (not r['own']) if permuted else r['permuted']:
            continue
        rec = merged['materials'][r['path']]
        dep = dependencies(merged, rec)
        smallest = min(rec['holders'], key=lambda h: (maps[h]['bytes'], h.lower()))
        need = sampled.get(r['map'], set())
        missing = sorted(need - {k for k, v in rec.get('textures', {}).items() if v})
        picks.append(dict(path=r['path'], bytes=rec['size'], holders=len(rec['holders']), smallest=smallest,
                          smallestBytes=maps[smallest]['bytes'], depth=r['depth'], map=r['map'],
                          textures=sorted(rec.get('textures', {})), notSet=missing,
                          scalars=rec.get('scalars', {}), vectors=rec.get('vectors', {}), plain=r['plain'],
                          fracturing=r['fracturing'], dependencies=dep))
    picks.sort(key=lambda x: (bool(x['notSet']), not x[kind], x['dependencies']['cachedTextures'] < x['dependencies']['textures'],
                              x['depth'], -x['holders'], x['smallestBytes'], x['bytes'], x['path']))
    return dict(eligible=len(picks), complete=sum(1 for x in picks if not x['notSet']),
                placed=sum(1 for x in picks if x[kind]), best=picks[:count])


# ---------------------------------------------------------------------------------------------- A3: a recipe
def recipe(merged, cache, path):
    """A3 for one instance: what it saves (in order), its chain, what it overrides against the master's defaults (the
    shader map's uniform defaults), the master's compiled texture list, its ReferencedTextureGuids (how many, whether
    all zero, how many are the LightingGuid of a texture it or its master names, and its parent's count), whether
    each parameter's expression GUID is the master's expression's (no GUID is written out: they are the game's), its
    physical material, and the master's static switches with their defaults."""
    materials = merged['materials']
    rec = materials[path]
    links = chain(materials, path)
    master_path = links[-1]
    master = materials.get(master_path, {})
    how, index = matched_map(cache, materials, path)
    defaults = uniform_defaults(cache, index) if index is not None else {}
    textures = rec.get('textures', {})
    own_guids = {merged['textures'].get(t, {}).get('lightingGuid') for t in textures.values() if t} - {None}
    master_guids = {merged['textures'].get(t, {}).get('lightingGuid') for t in master.get('compiled', []) if t} - {None}
    expressions_ = master.get('expressions', {})
    out = dict(
        path=path, cls=rec['cls'], bytes=rec['size'], saved=rec['saved'], holders=len(rec['holders']),
        chain=[dict(path=p, cls=materials.get(p, {}).get('cls'), own='permutation' in materials.get(p, {}))
               for p in links],
        map=index, match=how,
        textures={k: dict(texture=v, default=defaults.get('textures', {}).get(k)) for k, v in textures.items()},
        scalars={k: dict(value=v, default=defaults.get('scalars', {}).get(k)) for k, v in rec.get('scalars', {}).items()},
        vectors={k: dict(value=v, default=defaults.get('vectors', {}).get(k)) for k, v in rec.get('vectors', {}).items()},
        notSet=dict(textures=sorted(set(defaults.get('textures', {})) - set(textures)),
                    scalars=sorted(set(defaults.get('scalars', {})) - set(rec.get('scalars', {}))),
                    vectors=sorted(set(defaults.get('vectors', {})) - set(rec.get('vectors', {})))),
        compiled=master.get('compiled', []),
        referencedTextureGuids=dict(count=len(rec['refGuids']), zero=all(g == '0' * 32 for g in rec['refGuids']),
                                    textures=sum(1 for g in rec['refGuids'] if g in own_guids),
                                    master=sum(1 for g in rec['refGuids'] if g in master_guids),
                                    parentCount=len(materials.get(links[1], {}).get('refGuids', []))
                                    if len(links) > 1 else None),
        expressionGuids={k: (g == (expressions_.get(k) or {}).get('guid')) if k in expressions_ else None
                         for k, g in rec.get('guids', {}).items()},
        phys=rec.get('phys'), masterPhys=master.get('phys'),
        switches={k: bool(e['default']) for k, e in expressions_.items() if 'Switch' in e['cls']},
        permutation=dict(switches=rec['permutation']['switches']) if 'permutation' in rec else None)
    return out


# ---------------------------------------------------------------------------------------------- A4: textures by role
def roles(merged):
    """{master: {parameter (the role): tallies of its textures' fields}} over every instance of each candidate:
    format, sRGB, compression, texture group, UnpackMin, NeverStream, texture cache, sides, mips."""
    materials, textures = merged['materials'], merged['textures']
    out = {}
    for short in CANDIDATES:
        path = MASTERS + short
        if path not in materials:
            continue
        seen = defaultdict(set)
        for p, rec in materials.items():
            if p != path and path in chain(materials, p):
                for role, t in rec.get('textures', {}).items():
                    if t in textures:
                        seen[role].add(t)
        by_role = {}
        for role, names in sorted(seen.items()):
            tally = defaultdict(Counter)
            for t in names:
                trec = textures[t]
                for field, _, _ in TEXTURE_FIELDS:
                    if field in ('cache', 'addressX', 'addressY', 'filter', 'mipTail'):
                        continue
                    tally[field][str(trec.get(field))] += 1
                tally['cache'][str(trec.get('cache'))] += 1
                tally['unpackMin'][str(trec.get('UnpackMin'))] += 1
                tally['side'][str(max(trec['size']) if trec.get('size') and None not in trec['size'] else None)] += 1
                tally['mips'][str(sum(v for k, v in (trec.get('mips') or {}).items() if k != 'inlineBytes'))] += 1
                tally['class'][trec['cls']] += 1
                tally['lightingGuid'][str(bool(trec.get('lightingGuid')))] += 1
            by_role[role] = dict(textures=len(names), **{k: dict(v.most_common()) for k, v in tally.items()})
        out[short] = by_role
    return out


# ---------------------------------------------------------------------------------------------- A7: what feeds what
def feeds(program, scalars=(), compiled=()):
    """{output: dict(textures {parameter: channels}, uniforms [names], inputs [kinds], literals: count)} of a sliced
    program (shader_slice's form): each output's register followed back through the code, a component at a time, to
    the textures it samples (by the channels read), the parameters it reads (constants with a uniform: what an
    instance can change), the mesh inputs and the constants folded into the program (no uniform). `scalars`: the
    names of the shader map's pixel scalars in order (the program packs them four to a constant, `scalars<n>`);
    `compiled`: the names of the material's compiled texture list (a texture the program samples by its place in
    that list, not by a parameter, is named 'fixed:<its name>')."""
    code = program['code']
    labels = {}
    for reg, t in program['textures'].items():
        if t.get('parameter'):
            labels[reg] = t['parameter']
        elif t.get('index') is not None:
            index = t['index']
            labels[reg] = 'fixed:%s' % (compiled[index] if index < len(compiled) else '#%d' % index)
        else:
            labels[reg] = 'engine:%s' % (t.get('engine') or reg)
    out = {}
    for name, end in program['outputs'].items():
        if 'r' not in end:                       # an output the shader gives as a constant ({'value': ...})
            out[name] = dict(constant=end.get('value'))
            continue
        found = dict(textures=defaultdict(set), uniforms=set(), inputs=set(), literals=set(), labels=labels,
                     scalars=list(scalars))
        _follow(program, code, len(code), end['r'], set(end['m']), found)
        out[name] = dict(textures={k: ''.join(sorted(v, key='xyzw'.index)) for k, v in sorted(found['textures'].items())},
                         uniforms=sorted(found['uniforms']), inputs=sorted(found['inputs']),
                         literals=len(found['literals']))
    return out


def _follow(program, code, before, reg, comps, found, depth=0):
    if depth > 400 or not comps:
        return
    if reg.startswith('t'):
        return
    if reg in program['constants']:
        k = program['constants'][reg]
        uniform = k.get('uniform')
        if uniform and uniform.startswith('scalars') and uniform[7:].isdigit():
            n = int(uniform[7:])
            for c in comps:
                at = 4 * n + 'xyzw'.index(c)
                found['uniforms'].add(found['scalars'][at] if at < len(found['scalars']) else '%s.%s' % (uniform, c))
        elif uniform:
            found['uniforms'].add(uniform)
        elif k.get('engine'):
            found['inputs'].add('engine:' + k['engine'])
        else:
            found['literals'].add(reg)
        return
    if reg in program['inputs']:
        for c in comps:
            source = program['inputs'][reg]['xyzw'.index(c)] if 'xyzw'.index(c) < len(program['inputs'][reg]) else None
            if source:
                found['inputs'].add(source['kind'] + (str(source.get('channel', '')) if source['kind'] == 'uv' else ''))
        return
    left = set(comps)
    for at in range(before - 1, -1, -1):
        ins = code[at]
        if ins.get('d') != reg:
            continue
        written = left & set(ins.get('m', 'xyzw'))
        if not written:
            continue
        left -= written
        op, sources = ins['op'], ins.get('s', [])
        if op == 'texld':
            texture = sources[1]['r']
            parameter = found['labels'].get(texture, texture)
            swizzle = sources[1].get('w', 'xyzw')
            for c in written:
                found['textures'][parameter].add(swizzle['xyzw'.index(c)])
            _follow(program, code, at, sources[0]['r'], set('xy'), found, depth + 1)
        else:
            import shader_slice
            for s in sources:
                w = s.get('w', 'xyzw')
                if op in shader_slice.COMPONENTWISE:
                    need = {w['xyzw'.index(c)] for c in written}
                elif op in ('dp3', 'nrm', 'crs'):
                    need = set(w[:3])
                elif op == 'dp2add':
                    need = set(w[:2]) | {w[0]}
                elif op in shader_slice.SCALAR:
                    need = {w[0]}
                else:
                    need = set(w)
                _follow(program, code, at, s['r'], need, found, depth + 1)
        if not left:
            return


def channels(merged, cache):
    """A7: for each candidate master, each of its shader maps that an instance draws with (and the default one): the
    slice of its program at the uniforms' defaults, what feeds each output (feeds), what the slice refuses and why
    (the page draws those outputs as before), and the program's parameters."""
    import shader_slice
    out = {}
    for short, row in candidates(merged, cache).items():
        if not row.get('held'):
            continue
        blend = row['blend']
        compiled = [c.rsplit('.', 1)[-1] if c else None for c in merged['materials'][row['path']].get('compiled', [])]
        by_map = {}
        for m in row['maps']:
            if not m['instances'] and m['switches']:
                continue
            smap = cache.maps[m['index']]
            try:
                prog = shader_slice.slice_material(cache, smap, dict(vectors={}, scalars={}),
                                                   translucent=blend in ('BLEND_Translucent', 'BLEND_Additive',
                                                                         'BLEND_Modulate'))
            except shader_slice.Refused as why:
                by_map[str(m['index'])] = dict(switches=m['switches'], refusedWhole=str(why))
                continue
            scalars = [shader_slice.uniform_name(e) for e in cache.uniforms(smap)['pixelScalars']]
            outputs = feeds(prog, scalars, compiled)
            by_map[str(m['index'])] = dict(
                switches=m['switches'], instances=m['instances'], outputs=outputs,
                refused={k: v.split(':')[0] + ':' + v.split(':', 1)[1][:120] if ':' in v else v
                         for k, v in prog['refused'].items()},
                unlit=bool(prog.get('unlit')),
                textures={k: v.get('parameter') or ('#%s' % v.get('index')) for k, v in prog['textures'].items()},
                uniforms=sorted({u for o in outputs.values() for u in o.get('uniforms', [])}),
                folded=sum(1 for k in prog['constants'].values() if not k.get('uniform')))
        out[short] = by_map
    return out


# ---------------------------------------------------------------------------------------------- A8: the meshes
def size_band(longest):
    tiles = longest / TILE
    for top, label in SIZES:
        if top is None or tiles < top:
            return label
    return SIZES[-1][1]


def percentiles(values, at=(50, 90, 99, 100)):
    if not values:
        return {}
    s = sorted(values)
    return {('max' if q == 100 else 'p%d' % q): s[min(len(s) - 1, int(round(q / 100 * (len(s) - 1))))] for q in at}


def census(merged):
    """A8: the distinct meshes (by path) by class and by size band (triangles, vertices, sections, lightmap
    resolution and simple collision pieces at the median, 90th and 99th percentile and the most), how many have more
    than one level of detail, more than one UV set, no simple collision; the heaviest; and every base map's placed mesh
    components (each plain, fracturing and instanced component under its persistent level, hidden and backdrop ones
    among them, an instanced one once), their first level of detail's triangles and their sections, and apart from
    them its debris (XComDebrisStaticMeshComponent: shown once a piece breaks)."""
    meshes = {p: m for p, m in merged['meshes'].items() if 'triangles' in m}
    out = dict(meshes=len(meshes), unreadable=len(merged['meshes']) - len(meshes))

    def stats(group):
        pieces = [sum(m['collision'].values()) for m in group]
        return dict(meshes=len(group), triangles=percentiles([m['triangles'] for m in group]),
                    vertices=percentiles([m['vertices'] for m in group]),
                    sections=percentiles([len(m['sections']) for m in group]),
                    lightmapResolution=percentiles([m['lightmapResolution'] or 0 for m in group]),
                    collisionPieces=percentiles(pieces),
                    noSimpleCollision=sum(1 for n in pieces if n == 0),
                    convexHulls=percentiles([m['collision']['convex'] for m in group]),
                    lods=sum(1 for m in group if m['lods'] > 1), secondUV=sum(1 for m in group if m['uvs'] > 1))
    out['byClass'] = {cls: stats([m for m in meshes.values() if m['cls'] == cls])
                      for cls in sorted({m['cls'] for m in meshes.values()})}
    out['bySize'] = {label: stats([m for m in meshes.values() if size_band(m['longest']) == label])
                     for _, label in SIZES}
    out['all'] = stats(list(meshes.values()))
    out['heaviest'] = [dict(mesh=p, triangles=m['triangles'], vertices=m['vertices'], sections=len(m['sections']),
                            longest=m['longest'], cls=m['cls'])
                       for p, m in sorted(meshes.items(), key=lambda kv: -kv[1]['triangles'])[:12]]
    out['mostSections'] = [dict(mesh=p, sections=len(m['sections']), triangles=m['triangles'])
                           for p, m in sorted(meshes.items(), key=lambda kv: (-len(kv[1]['sections']), kv[0]))[:8]]
    maps = merged['maps']
    out['maps'] = {name: dict(components=r.get('plain', 0) + r.get('fracturing', 0) + r.get('instanced', 0),
                              plain=r.get('plain', 0), fracturing=r.get('fracturing', 0),
                              instanced=r.get('instanced', 0), triangles=r.get('triangles', 0),
                              sections=r.get('sections', 0), debris=r.get('debris', 0),
                              debrisTriangles=r.get('debrisTriangles', 0))
                   for name, r in sorted(maps.items(), key=lambda kv: kv[0].lower()) if r['role'] == 'base'}
    base = list(out['maps'].values())
    out['baseMaps'] = dict(count=len(base), components=percentiles([m['components'] for m in base], (0, 50, 100)),
                           triangles=percentiles([m['triangles'] for m in base], (0, 50, 100)),
                           sections=percentiles([m['sections'] for m in base], (0, 50, 100)),
                           debrisTriangles=percentiles([m['debrisTriangles'] for m in base], (0, 50, 100)))
    return out


def lightmap_census(scans):
    """The lightmap rectangles of the placed components (texels, the longer side), by component kind."""
    sides = defaultdict(list)
    vertex = Counter()
    for scan in scans:
        for c in scan['components']:
            lm = c.get('lightmap')
            if lm == 'vertex':
                vertex[c['kind']] += 1
            elif lm:
                sides[c['kind']].append(max(lm))
    return {kind: dict(textured=len(v), vertex=vertex[kind], longerSide=percentiles(v)) for kind, v in sides.items()}


# ---------------------------------------------------------------------------------------------- the run
def run(game, out, jobs, only=None):
    import library_donors
    import shader_cache
    import settings
    donors = [d for d in library_donors.donors(game) if not only or d[0] in only]
    started = time.time()
    with multiprocessing.get_context('spawn').Pool(jobs) as pool:
        scans = []
        for k, scan in enumerate(pool.imap_unordered(scan_package, [(n, r, str(p)) for n, r, p in donors]), 1):
            scans.append(scan)
            print('%3d/%d %-32s %5.1f s %s' % (k, len(donors), scan['name'], scan.get('seconds', 0),
                                              scan['failed'] or ''), flush=True)
    merged = merge(scans)
    cache = shader_cache.open_cache(settings.game_cooked(game) / shader_cache.FILE_NAME)
    table = candidates(merged, cache)
    control = merged['materials'].get(CONTROL[1])
    recipes = {}
    if control:
        recipes['control'] = recipe(merged, cache, CONTROL[1])
    for short, row in table.items():
        best = (row.get('copy') or {}).get('best') or (row.get('copyWithPermutation') or {}).get('best')
        if best and short != 'PROP_Objects':
            recipes[short] = recipe(merged, cache, best[0]['path'])
    bases = dict(read=time.strftime('%Y-%m-%d'), seconds=round(time.time() - started), kind=settings.game_kind(game),
                 survey=survey(merged), candidates=table, recipes=recipes, roles=roles(merged),
                 channels=channels(merged, cache), failed=dict(merged['failed'].most_common()))
    meshes = dict(read=bases['read'], census=census(merged), lightmaps=lightmap_census(scans))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name, doc in (('bases.json', bases), ('meshes.json', meshes)):
        (out / name).write_text(json.dumps(doc, indent=1, default=_json) + '\n', encoding='utf-8', newline='\n')
    (out / 'scan.json').write_text(json.dumps(dict(materials=merged['materials'], textures=merged['textures'],
                                                   meshes=merged['meshes'], uses=merged['uses'], maps=merged['maps']),
                                              default=_json) + '\n', encoding='utf-8', newline='\n')
    print('written', out, 'in', round(time.time() - started), 's')
    return bases, meshes


def _json(value):
    if isinstance(value, (set, frozenset)):
        return sorted(value)
    if isinstance(value, (bytes, bytearray)):
        return '<%d bytes>' % len(value)
    if isinstance(value, Counter):
        return dict(value)
    return str(value)


def main(argv=None):
    import settings
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--game', help='the game install (default: the game setting\'s)')
    ap.add_argument('--out', required=True, help='the folder to write bases.json, meshes.json and scan.json in')
    ap.add_argument('--jobs', type=int, default=8)
    ap.add_argument('--maps', nargs='*', help='only these maps (by name)')
    a = ap.parse_args(argv)
    game = Path(a.game) if a.game else settings.game_install(settings.load_settings())[0]
    if game is None:
        raise SystemExit('no game install: give --game')
    run(game, a.out, a.jobs, set(a.maps) if a.maps else None)


if __name__ == '__main__':
    main()
