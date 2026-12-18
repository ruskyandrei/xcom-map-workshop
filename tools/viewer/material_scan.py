"""One package of the game's maps read for the material index (the asset library plan, 4.1 and its audits A1 and
A2): what each material it holds is, what a copy of it brings, and where and how the map draws it. A worker of
material_index.scan, importable by a spawned process.

  read_package(job)        the package's record written to the index's packages folder (a worker's whole job)
  locate(job)              the materials a package holds, from its tables alone (exports_of): which maps a caller
                           that needs a few paths before the scan has read everything reads (material_index.resolve)
  record_name(name, sha256)   the record's file name, <Package>-<sha16>-m<MATERIAL_INDEX_VERSION>.json

A package's record (version MATERIAL_INDEX_VERSION):

  {version, package, role (base | stream), imported, sha256, size, mtime, licensee, seconds,
   materials: {path: material},          every Material, MaterialInstanceConstant and MaterialInstanceTimeVarying the
                                         package holds as an export (material_facts.material_record, its GUIDs and its
                                         list of saved properties left out), with
       dependencies: {objects, bytes, textures, cached [texture caches]} | {refused}   what a copy brings into a map
                                         that has none of it (transplant.closure of the material as an asset: the
                                         export sizes summed; `cached` the texture caches its textures stream from)
       uses: [{mesh, slot, kind (plain | debris | fracturing | instanced), count, scale?, repeat [u, v], spread
               [u, v], extent [u, v], area, paint, painted (component | mesh), twin}]
                                         each way the map draws it, counted: a placed mesh component's section by its
                                         mesh, slot, kind and scale (`scale` only where not 1, 1, 1); `repeat` the world
                                         units one repeat of its texture spans along u and v there and `spread` how far
                                         that strays over the section (the 90th percentile's repeats a unit over the
                                         10th's: 1 for an even repeat), both by tools/shapes/kit.py's density rule;
                                         `extent` how many repeats the section's coordinates span (an unwrapped prop's
                                         lie within one); `area` the section's world area; `paint` the colour its
                                         vertices mostly paint (measure_common.main_colour, the bytes as stored: B, G,
                                         R, A), from the component's own painted colours or else the mesh's; `twin`
                                         the material the fracturing component draws the slot with once broken
                                         (its DestroyedMaterials)
   textures: {path: texture},            each texture a material names (its parameters, a Material's expression
                                         defaults and compiled list): material_facts.texture_record and `bytes`, its
                                         export's size
   imports: {path: sections},            materials the map draws that it only imports (it cannot supply them)
   failed: {reason: count}}              what could not be read, by reason

A package that cannot be read at all has the record {version, package, role, imported, sha256, size, mtime, error}.
Raise MATERIAL_INDEX_VERSION for any change to what a record holds: tools/viewer/tests/test_material_index.py fails
when a made-up package's record changes and it was not raised.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))     # tools/, for paths
import paths  # noqa: E402
paths.use('viewer', 'upk', 'bake', 'shapes')

MATERIAL_INDEX_VERSION = 2      # the package records and the index made from them (material_index.py); 2: an entry's root usage
TEXTURE_KEYS = ('format', 'srgb', 'compression', 'group', 'neverStream', 'cache', 'size', 'mips', 'cls')
UNIT = (1.0, 1.0, 1.0)
_SCHEMAS = {}


def record_name(name, sha256):
    return '%s-%s-m%d.json' % (name, sha256[:16], MATERIAL_INDEX_VERSION)


def _schema(folder):
    import schema as schema_module
    if folder not in _SCHEMAS:
        _SCHEMAS[folder] = schema_module.Schema(schema_module.build(Path(folder)))
    return _SCHEMAS[folder]


def _stopped(job):
    return bool(job.get('stop')) and os.path.exists(job['stop'])


def read_package(job):
    """A worker's: the package `job` names read and its record written (record_name, in job['out']), unless a record
    of this version for the same bytes is there. job: dict(name, role, path, imported, out, schema (the folder of the
    script packages a closure is read with: the package's own folder, or the install's for an imported map), stop (a
    file whose appearing skips the package), sha256 (its digest where known)). Gives dict(package, file, sha256,
    materials, kept, skipped, error)."""
    from library_donors import sha256 as digest
    name, path = job['name'], Path(job['path'])
    if _stopped(job):
        return dict(package=name, skipped=True)
    try:
        stat = path.stat()
        sha = job.get('sha256') or digest(path)
    except OSError as error:
        return dict(package=name, error='%s: %s' % (type(error).__name__, error))
    out = Path(job['out']) / record_name(name, sha)
    kept = load_record(out, sha)
    if kept is not None:
        return dict(package=name, file=str(out), sha256=sha, materials=len(kept.get('materials') or {}), kept=True,
                    error=kept.get('error'))
    head = dict(version=MATERIAL_INDEX_VERSION, package=name, role=job['role'], imported=bool(job.get('imported')),
                sha256=sha, size=stat.st_size, mtime=int(stat.st_mtime))
    started = time.monotonic()
    try:
        record = dict(head, **read_records(path, job.get('schema') or str(path.parent)))
    except Exception as error:  # noqa: BLE001 (one unreadable package must not stop the scan: it is marked)
        record = dict(head, error='%s: %s' % (type(error).__name__, str(error)[:300]))
    record['seconds'] = round(time.monotonic() - started, 2)
    write_record(out, record)
    return dict(package=name, file=str(out), sha256=sha, materials=len(record.get('materials') or {}), kept=False,
                error=record.get('error'))


def load_record(file, sha256=None):
    """A package record kept at `file` when it is of this version (and of the package `sha256`, when given)."""
    try:
        record = json.loads(Path(file).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict) or record.get('version') != MATERIAL_INDEX_VERSION:
        return None
    if sha256 is not None and record.get('sha256') != sha256:
        return None
    return record


def write_record(file, record):
    import atomic_files
    from library_donors import part_of
    file = Path(file)
    file.parent.mkdir(parents=True, exist_ok=True)
    atomic_files.write_text(file, json.dumps(record, separators=(',', ':'), sort_keys=True) + '\n', temp=part_of(file))


def locate(job):
    """A worker's: the materials the package `job` names holds as exports, from its tables alone (exports_of: the
    package is not opened): dict(package, sha256, materials [paths]), or dict(package, sha256, error)."""
    import material_facts as facts
    try:
        held = exports_of(job['path'])
    except (OSError, ValueError) as error:
        return dict(package=job['name'], sha256=job.get('sha256'), error='%s: %s' % (type(error).__name__, error))
    return dict(package=job['name'], sha256=job.get('sha256'),
                materials=sorted(x for x, cls in held.items() if cls in facts.MATERIAL_CLASSES))


def exports_of(path):
    """{path: class name} of a package's exports, from its tables alone: of a map compressed in chunks (as the cooker
    leaves them) only its summary and the chunks that hold its tables are read and decoded (a tenth of a second for a
    large map, against a second to open it whole). upkinfo's summary and tables, decomp's chunk reader."""
    import decomp
    import upkinfo
    with open(path, 'rb') as f:
        raw = f.read(1 << 16)
        try:
            h = upkinfo.summary(raw)
        except ValueError:
            h = None
        if h is None or not h['chunks']:
            raw, h = upkinfo.load(path)             # (whole: uncompressed, compressed whole, or a long summary)
        else:
            need = [c for c in h['chunks'] if c[0] < h['dependsoff']]
            f.seek(0)
            raw = f.read(max(coff + csize for _, _, coff, csize in need))
            data = bytearray(raw[:h['chunks'][0][0]])
            for uoff, _, coff, _ in need:
                _, _, _, blocks, at = decomp.read_chunk(raw, coff)
                data[uoff:] = decomp.decode_blocks(raw, blocks, at)
            raw = bytes(data)
    names, imports, exports = upkinfo.tables(raw, h)
    return {upkinfo.objname(k + 1, imports, exports): upkinfo.clsname(e['cls'], imports, exports)
            for k, e in enumerate(exports)}


# ---------------------------------------------------------------------------------------------------- one package
def read_records(path, schema):
    """{materials, textures, imports, failed, licensee} of the package at `path` (the module's record without its
    head)."""
    import material_facts as facts
    import transplant
    donor = transplant.Donor(path, _schema(str(schema)))
    p = donor.p
    failed = Counter()
    materials = {}
    for i in range(1, len(p.exports) + 1):
        cls = p.cls(i)
        if cls not in facts.MATERIAL_CLASSES:
            continue
        try:
            rec = facts.material_record(p, i)
        except (ValueError, KeyError, IndexError) as error:
            failed['%s: %s' % (cls, str(error)[:100])] += 1
            continue
        for key in ('refGuids', 'guids', 'saved'):
            rec.pop(key, None)
        for e in (rec.get('expressions') or {}).values():
            e.pop('guid', None)
        rec['dependencies'] = _dependencies(donor, i)
        rec['uses'] = []
        materials[p.paths[i - 1]] = rec
    textures = _textures(p, materials, failed)
    imports = Counter()
    _uses(p, materials, imports, failed)
    return dict(licensee=p.header['lic'], materials=materials, textures=textures, imports=dict(imports),
                failed=dict(failed))


class _Nowhere:
    """A destination that has nothing: a closure against it is everything a material needs."""
    assets = {}


def _dependencies(donor, index):
    """What a copy of the material `index` brings into a map that has none of it (transplant.closure, as the library's
    scan weighs a piece): dict(objects, bytes, textures, cached), or dict(refused) where it cannot be brought."""
    import transplant
    p = donor.p
    try:
        plan = transplant.closure(donor, [index], _Nowhere, assets=True)
    except transplant.Refused as error:
        return dict(refused=str(error)[:200])
    except ValueError as error:
        return dict(refused='could not be read: %s' % str(error)[:200])
    textures = [i for i in plan.bring if p.cls(i) in ('Texture2D', 'TextureCube')]
    cached = sorted({c for c in (p.effective(i, 'TextureFileCacheName') for i in textures) if c and c != 'None'})
    return dict(objects=len(plan.bring), bytes=sum(p.exports[i - 1]['size'] for i in plan.bring),
                textures=len(textures), cached=cached)


def _named_textures(rec):
    """The texture paths a material record names: its parameters, a Material's expression defaults, its compiled
    list."""
    out = {t for t in (rec.get('textures') or {}).values() if t}
    out |= {e['default'] for e in (rec.get('expressions') or {}).values()
            if e.get('cls', '').startswith('TextureSample') and isinstance(e.get('default'), str)}
    out |= {t for t in rec.get('compiled') or [] if t}
    return out


def _textures(p, materials, failed):
    import material_facts as facts
    out = {}
    for name in sorted(set().union(*(_named_textures(r) for r in materials.values())) if materials else ()):
        i = p.by_name.get(name)
        if not i or p.cls(i) not in facts.TEXTURE_CLASSES:
            continue
        try:
            rec = facts.texture_record(p, i)
        except (ValueError, KeyError, IndexError) as error:
            failed['%s: %s' % (p.cls(i), str(error)[:100])] += 1
            continue
        out[name] = dict({k: rec.get(k) for k in TEXTURE_KEYS}, bytes=p.exports[i - 1]['size'])
    return out


# ---------------------------------------------------------------------------------------------------- uses (A2)
def _uses(p, materials, imports, failed):
    """Each placed mesh component's sections counted into their materials' `uses` (held materials) or `imports`."""
    import material_facts as facts
    import measure_common as mc
    meshes, geometry, rows = {}, {}, Counter()
    for i in range(1, len(p.exports) + 1):
        cls = p.cls(i)
        if cls not in facts.PLAIN + facts.FRACTURING + facts.INSTANCED or not p.paths[i - 1].startswith(facts.LEVEL):
            continue
        try:
            rec = facts.component_record(p, i, meshes)
        except (ValueError, KeyError, IndexError) as error:
            failed['%s: %s' % (cls, str(error)[:100])] += 1
            continue
        ref = p.effective(i, 'StaticMesh', 0) or 0
        if ref <= 0 or not rec.get('materials'):
            continue
        actor = p.exports[i - 1]['outer']
        try:
            scale = tuple(round(v, 4) for v in mc.scale_of(p, actor, i))
        except (ValueError, KeyError, IndexError, TypeError):
            scale = UNIT
        colours = (mc.light_of(p, i) or {}).get('colours') if rec['kind'] != 'instanced' else None
        twins = []
        if rec['kind'] == 'fracturing':
            try:
                twins = [p.name(x) if x else None for x in p.refs(p.effective(i, 'DestroyedMaterials'))]
            except (ValueError, KeyError, IndexError):
                twins = []
        slots = meshes[ref].get('slots') or []
        for k, material in enumerate(rec['materials']):
            if not material:
                continue
            slot = slots[k] if k < len(slots) else k
            if material not in materials:
                imports[material] += 1
                continue
            found = _slot_facts(p, ref, scale, slot, colours, geometry, failed)
            twin = twins[slot] if slot < len(twins) else None
            key = (material, p.name(ref), slot, rec['kind'], scale, found.get('paint'), found.get('painted'), twin)
            rows[key] += 1
            geometry.setdefault(('facts', key), found)
    for key, count in sorted(rows.items(), key=lambda kv: tuple(str(v) for v in kv[0])):
        material, mesh, slot, kind, scale, paint, painted, twin = key
        f = geometry[('facts', key)]
        use = dict(mesh=mesh, slot=slot, kind=kind, count=count, repeat=f.get('repeat'), spread=f.get('spread'),
                   extent=f.get('extent'), area=f.get('area'), paint=paint, painted=painted if paint else None,
                   twin=twin)
        if scale != UNIT:
            use['scale'] = list(scale)
        materials[material]['uses'].append(use)


def _slot_facts(p, mesh, scale, slot, colours, cache, failed):
    """What a mesh's slot is at a scale (kit.density on its triangles: the repeat, its spread, the coordinates' extent
    and the area) and the colour its vertices mostly paint (the component's `colours` where given, else the mesh's):
    dict(repeat, spread, extent, area, paint, painted), kept in `cache` per mesh, scale and slot."""
    import numpy as np
    import gen_mesh
    import kit
    import measure_common as mc
    key = (mesh, scale)
    if key not in cache:
        try:
            decoded = cache.setdefault(('mesh', mesh), None) or gen_mesh.read(p, mesh)
            cache[('mesh', mesh)] = decoded
            T = mc.Tris(decoded, scale)
            piece = kit.Piece(T.pos, T.tris, T.slot, uv0=T.uv0)
            slots = {s['slot']: s for s in kit.density(piece)['slots']}
            cache[key] = (T, slots)
        except Exception as error:  # noqa: BLE001 (a mesh that does not read leaves its uses without a repeat)
            failed['mesh %s: %s' % (type(error).__name__, str(error)[:80])] += 1
            cache[key] = None
    found = cache[key]
    if found is None:
        return {}
    T, slots = found
    s = slots.get(slot)
    sel = T.slot == slot
    out = {}
    if s is not None:
        mid = s['repeatsPerUnit']
        out['repeat'] = [s['worldPerRepeat']['u'], s['worldPerRepeat']['v']]
        out['spread'] = [_ratio(mid['u']), _ratio(mid['v'])]
        out['area'] = s['area']
        verts = T.verts(sel)
        if len(verts):
            uv = T.uv0[verts]
            out['extent'] = [round(float(np.ptp(uv[:, 0])), 3), round(float(np.ptp(uv[:, 1])), 3)]
    if sel.any():
        verts = T.verts(sel)
        source = colours if colours and len(colours) >= len(T.pos) else T.colours
        if source:
            weights = T.vertex_areas(sel)[verts]
            out['paint'] = mc.main_colour([source[v] for v in verts], weights)
            out['painted'] = 'component' if source is colours else 'mesh'
    return out


def _ratio(q):
    """The 90th percentile over the 10th of a slot's repeats a unit (kit.density's [10th, 50th, 90th]), or None."""
    if not q or q[0] is None or q[2] is None or q[0] <= 0:
        return None
    return round(q[2] / q[0], 3)
