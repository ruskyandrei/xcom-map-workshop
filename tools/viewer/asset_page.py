"""What the editor's page reads of the user's assets (the asset library plan, 10.7 and 8.5): the listing the Add panel's
Models scope shows, one model's page record, and the files the page draws it with, each made from the store's checked
files into the cache under the asset's content digest and served from there, never from the assets folder.

    listing(store, cache, words)        {version, models: [row]}: each model's name, tags, revision, digest and facts
                                        (its size in tiles and storeys, its triangles), and its record's address; its
                                        `drawn`, what its picture shows (drawn_of: its digest, and the content of each
                                        material its slots are bound to), which a card's picture is kept by
    drawn_of(store, digest, ids, memo)  that key: `digest` alone where `ids` (the materials from pictures it shows) is
                                        empty, else a SHA-256 of it and each one's recorded content ('missing' for one
                                        the store can't give)
    model(store, cache, aid, control)   the page record of one model (`record` below), its files made on first asking;
                                        a ProjectError 404 (code missing) with what the deleted assets keep of it
    file_path(cache, rel)               the file a /cache-assets/ address names (translate_path's), or None: only a
                                        digest's page mesh and a texture key's page DDS, each by its exact form
    page_arrays(geo, scale)             the page's triangles of a geometry at a signed scale (the twin of the page's
                                        made_models.js scaledArrays, both held to tests/model_scale_cases.json)

The files (under the server's cache folder):

    <cache>/assets/<digest>/page-<code>.glb     the model's geometry at scale one, written by mesh.py's writer: the
                                                same triangles the Build writes (asset_model.geometry through
                                                made_model.placed, a triangle of no area left out as made_model's faces
                                                leave it), in the page's axes (game x, z, y), each corner's normal and
                                                tangent as the Build makes them (made_mesh's corner frame), UV channel
                                                0, one primitive a slot that has triangles, in slot order
    <cache>/assets/<digest>/page-<code>.json    what the record is made from: the facts, the sections, each slot's
                                                textures' keys, the collision solids at scale one
    <cache>/materials/custom/<key>/page-<v>.dds each slot texture as a DDS file around the exact mip blocks the Build
                                                writes (material_make.encoded's cache beside it, `mips`)

`code` is the first twelve hex of a SHA-256 over this module's and the readers' code, so a changed writer is never
served an old file. Everything here is derived: deleting it costs only the time to make it again. The page applies a
placement's signed scale itself (made_models.js), as made_model.placed applies it in the Build.

The record (GET /assets/models/<id>.json; research/editor-contracts.md section 27):

    {version, kind: 'model', id, name, tags, revision, savedAt, digest, facts {box, size, tiles, levels, storeys,
     triangles, parts, slots, dropped}, mesh {url, sections: [slot], bounds}, slots [{name, source, material}] (the
     record's slots in order, each with its source, the file's material it is, which an edit names it by; a slot
     bound to a material from pictures: its material's id ends with that material's content, so a page that read it
     before draws the new one),
     materials {id: the page's material record}, textures {id: {url, container 'dds', format 'PF_DXT1', srgb, role}},
     collision {mode, solids: [[x, y, z, ...] a solid's triangles, game axes, scale one]}, light {density},
     flags (the asset's own, or null), approximation (words, or null), notes}

A slot's material is the Build's: on its base as the Build plans it (material_bases.plan, the geometry's slot rows:
base, alpha mode as built, cutoff, backs), the control instance (material_control: URB_Bar's ArcadeMachine, an
instance of PROP_Objects) for PROP_Objects, or the base's master for another (PROP_DifOpc_Nrm, PROP_DifEms_Nrm,
PROP_Glass), with its textures the slot's own (DXT5 where its base reads an alpha) and its values the Build's
(material_make.slot_values; EmsValue the slot's glow), its program sliced from the base's compiled shaders with those
values (material_programs, shader_slice), so the Game look draws what the Build writes: a cut-out cut by the program's
mask, glass see-through by its opacity, a slot's backs as the triangles they are. Where the base can't be read (no game
install, or its map not readable) or its program can't be sliced, a plain record of the slot's colour texture (a
cut-out still cut by its colour's alpha where its base cuts by that), labelled in `approximation` with why.
"""
import hashlib
import json
import os
import re
import sys
import threading
from pathlib import Path

import numpy as np

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
paths.use('bake')
import asset_model  # noqa: E402
import atomic_files  # noqa: E402
import made_model  # noqa: E402
import made_store  # noqa: E402
import material_bases  # noqa: E402
import material_make  # noqa: E402
import model_file  # noqa: E402
from mesh import glb_bytes  # noqa: E402
from projects import ProjectError  # noqa: E402
from texture import dds_header  # noqa: E402

PAGE_VERSION = 4            # 2: a solid may be a box, by the asset's collision mode and cell (model_collision.py); 3: each
                            # slot's plan and values, its textures' formats (L1d); 4: notes are the conversions alone
                            # (conversions), the record names its source file (`source`)
URL = '/cache-assets/'
TEXTURES = 'textures'
HERE = Path(__file__).resolve().parent
BAKE = HERE.parent / 'bake'
DIGEST = re.compile(r'[0-9a-f]{64}')
MESH_FILE = re.compile(r'page-[0-9a-f]{12}\.glb')
TEXTURE_FILE = re.compile(r'([0-9a-f]{64})\.dds')
DDS_NAME = 'page-%d.dds' % material_make.WRITER_VERSION
# what a slot's control record has drawn by the Build's instance (material_make: EmsValue GLOW, the textures its own)
CONTROL = ('URB_Bar', 'ArcadeMachine.Materials.ArcadeMachine')
SEE_THROUGH = ('BLEND_Translucent', 'BLEND_Additive', 'BLEND_Modulate')
_LOCKS, _LOCK = {}, threading.Lock()
# the file's pictures each of the Build's textures of a slot is made from (material_make.slot_textures)
ROLE_PICTURES = dict(Diffuse=('baseColor', 'emissive'), Normal=('normal',), Spc_Ems_Mpc_Opc=('metallicRoughness', 'emissive'),
                     Tint=('baseColor',))
DRAWS = dict(OPAQUE='opaque', MASK='cutout', BLEND='glass')


def code():
    """The twelve hex naming this code's files."""
    h = hashlib.sha256(b'asset page %d\0' % PAGE_VERSION)
    h.update(made_store.code_digest(HERE, ('asset_page.py', 'mesh.py')))
    h.update(made_store.code_digest(BAKE, ('asset_model.py', 'made_model.py', 'made_mesh.py', 'model_file.py',
                                           'material_make.py', 'material_bases.py', 'dxt5.py', 'hulls.py')))
    h.update(material_bases.state().encode('ascii'))
    return h.hexdigest()[:12]


def _lock(key):
    with _LOCK:
        return _LOCKS.setdefault(key, threading.Lock())


# ---------------------------------------------------------------- the page's triangles

def _corner_frames(pts, uvs, ns):
    """Each corner's tangent and sign as made_mesh.assemble makes them for a triangle given its corner normals (the
    face's tangent made square to the corner's normal, its binormal's sign against it), or None for a triangle of no
    area (made_model._faces leaves it out)."""
    n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
    length = float(np.linalg.norm(n))
    if length < 1e-12:
        return None
    n = n / length
    if float(np.dot(n, ns.sum(0))) < 0:
        n = -n
    import made_mesh
    t, sign = made_mesh.tangent_frame([tuple(map(float, p)) for p in pts], [tuple(map(float, u)) for u in uvs],
                                      tuple(map(float, n)))
    t = np.array(t, np.float64)
    out = []
    for ck in ns:
        tk = t - ck * float(np.dot(ck, t))
        tl = float(np.linalg.norm(tk))
        tk = tk / tl if tl > 1e-12 else t
        bk = np.cross(n, t) if sign > 0 else np.cross(t, n)
        sk = 1 if float(np.dot(np.cross(ck, tk), bk)) >= 0 else -1
        out.append((tk, sk))
    return out


def page_arrays(geo, scale=(1.0, 1.0, 1.0)):
    """The page's triangles of `geo` (asset_model's) at the signed `scale`: dict(positions, normals, tangents, uvs (flat
    float lists, three corners a triangle), slot (a triangle's slot index)), in the page's axes (game x, z, y), each
    triangle's corners in the order the page draws as its front (the game's second and third corners swapped, the
    axes being a mirror image), its tangent the page's form (game x, z, y and the binormal's sign negated, as the
    export writes a mesh's)."""
    p = made_model.placed(geo, list(scale))
    positions, normals, tangents, uvs, slot = [], [], [], [], []
    for t in range(len(p['positions'])):
        pts, ns, us = p['positions'][t], p['normals'][t], p['uvs'][t]
        frames = _corner_frames(pts, us, ns)
        if frames is None:
            continue
        for k in (0, 2, 1):
            x, y, z = (float(v) for v in pts[k])
            positions += [x, z, y]
            a, b, c = (float(v) for v in ns[k])
            normals += [a, c, b]
            tk, sk = frames[k]
            tangents += [float(tk[0]), float(tk[2]), float(tk[1]), float(-sk)]
            uvs += [float(us[k][0]), float(us[k][1])]
        slot.append(int(p['slot'][t]))
    return dict(positions=positions, normals=normals, tangents=tangents, uvs=uvs, slot=slot)


def glb_of(arrays):
    """The GLB (mesh.glb_bytes) of page arrays: one primitive a slot with triangles, in slot order; and those slots."""
    order = sorted(range(len(arrays['slot'])), key=lambda t: arrays['slot'][t])
    mesh = dict(positions=[], normals=[], tangents=[], uvs=[[]], colors=[], indices=[], sections=[])
    sections = []
    for t in order:
        s = arrays['slot'][t]
        if not mesh['sections'] or mesh['sections'][-1]['slot'] != s:
            mesh['sections'].append(dict(slot=s, first=len(mesh['indices']), count=0))
            sections.append(s)
        base = len(mesh['positions']) // 3
        for k in range(3):
            c = 3 * t + k
            mesh['positions'] += arrays['positions'][3 * c:3 * c + 3]
            mesh['normals'] += arrays['normals'][3 * c:3 * c + 3]
            mesh['tangents'] += arrays['tangents'][4 * c:4 * c + 4]
            mesh['uvs'][0] += arrays['uvs'][2 * c:2 * c + 2]
        mesh['indices'] += [base, base + 1, base + 2]
        mesh['sections'][-1]['count'] += 3
    if not mesh['positions']:
        raise ProjectError(422, 'The model has no triangles to draw.', code='empty')
    return glb_bytes(mesh), sections


# a box's twelve triangles by its corners as model_collision.corners_of numbers them (bit k of a corner's number: its
# high side on axis k); the page draws a solid two-sided, so their winding is not held
BOX_TRIANGLES = (0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3)


def solids_of(geo, mode, cell=None):
    """The collision solids at scale one as the page's ground reads take them (cover_wiring.js collisionMesh): each a
    flat list of its triangles' corners, game axes. A solid is a hull or a box, by the asset's mode and `cell`
    (made_model.solids)."""
    import model_collision
    elements, notes = made_model.solids(geo, [1.0, 1.0, 1.0], mode, cell)
    out = []
    for e in elements:
        if isinstance(e, dict):
            v, tris = e['VertexData'], e['FaceTriData']      # (the triangles' corner indices, three a triangle)
        else:
            v, tris = model_collision.corners_of(e), BOX_TRIANGLES
        out.append([round(float(x), 3) for i in tris for x in v[int(i)]])
    return out, notes


def bounds_of(box):
    """A box (x0, y0, z0, x1, y1, z1) as a scene's mesh bounds: centre, half sizes and the sphere's radius."""
    c = [(box[k] + box[k + 3]) / 2 for k in range(3)]
    h = [(box[k + 3] - box[k]) / 2 for k in range(3)]
    return [round(v, 3) for v in c + h + [float(np.linalg.norm(h))]]


# ---------------------------------------------------------------- the store's side

def _digest_of(record, kind='model'):
    """The asset's content digest from its record alone (its files' SHA-256s are in it)."""
    import asset_store
    return asset_store.content_digest(kind, record, {n: e['sha256'] for n, e in record['files'].items()})


def drawn_of(store, digest, ids, memo=None):
    """What a card's picture shows (the module's notes): `digest` where it shows no material from pictures, else a
    SHA-256 of it and each material of `ids`' recorded content, read once a listing (`memo`)."""
    ids = sorted(set(ids))
    if not ids:
        return digest
    memo = {} if memo is None else memo
    for aid in ids:
        if aid not in memo:
            try:
                memo[aid] = _digest_of(store.load('material', aid), 'material')
            except ProjectError as error:
                memo[aid] = error.extra.get('code') or 'unreadable'
    return hashlib.sha256(('%s\0' % digest + '\0'.join('%s=%s' % (aid, memo[aid]) for aid in ids)).encode()).hexdigest()


def bound_of(record):
    """The material ids a model record's slots are bound to (materials from pictures), each slot's: two slots may be
    named alike (KB-176), so none is keyed by its name."""
    return [s['material']['asset'] for s in record.get('slots') or []
            if isinstance(s, dict) and isinstance(s.get('material'), dict) and 'asset' in s['material']]


def _texture_path(cache, key):
    return Path(cache).joinpath(*material_make.FOLDER, key, DDS_NAME)


def _write(path, data):
    # (a temporary file of this thread's own: two servers' first reads of one model may write it at once)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_files.write_bytes(path, data, temp='%s.%d.%d.tmp' % (path, os.getpid(), threading.get_ident()))


def _page_file(cache, record, data_of):
    """The page's facts of the asset (its kept page-<code>.json, made with its GLB and DDS files where any is
    missing): dict(digest, facts, sections, slots [{name, textures {role: {key, side}}}], solids, notes)."""
    digest = _digest_of(record)
    folder = asset_model.folder_of(cache, digest)
    stem = 'page-' + code()
    kept = folder / (stem + '.json')
    with _lock(digest):
        try:
            page = json.loads(kept.read_text(encoding='utf-8'))
            if (page.get('version') == PAGE_VERSION and (folder / (stem + '.glb')).is_file()
                    and all(_texture_path(cache, t['key']).is_file() for s in page['slots'] for t in s['textures'].values())):
                return page
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
        data = data_of()
        try:
            geo, _ = asset_model.cached(cache, digest, record, data)
            model = model_file.read(data)
        except model_file.ModelError as error:
            raise ProjectError(422, 'The model %s can\'t be drawn: %s' % (record.get('id'), error), code='unreadable')
        glb, sections = glb_of(page_arrays(geo))
        _write(folder / (stem + '.glb'), glb)
        slots = []
        rows = geo.get('materials') or []
        for k, slot in enumerate(record['slots']):
            textures = {}
            named = _named_pictures(model, slot.get('source'))
            plan = plan_of(rows[k] if k < len(rows) else None)
            for role, t in material_make.slot_textures(model, slot.get('source'), plan).items():
                path = _texture_path(cache, t['key'])
                if not path.is_file():
                    mips = material_make.encoded(cache, role, t['key'], t['make'], None, t['alpha'])
                    _write(path, dds_header(mips[0][0], mips[0][1], t['format'][3:], len(mips[0][2]), len(mips))
                           + b''.join(b for _, _, b in mips))
                # (the file's pictures it is made from, each with its own sides: the asset view's Materials)
                textures[role] = dict(key=t['key'], side=t['side'], limit=material_make.LIMITS[role], format=t['format'],
                                      pictures=[named[n] for n in ROLE_PICTURES[role] if n in named])
            values = material_make.slot_values(model, slot.get('source'), plan)
            slots.append(dict(name=slot['name'], textures=textures, plan=plan, values=values))
        solids, _ = solids_of(geo, record['collision']['mode'], record['collision'].get('cell'))
        helpers = sum(1 for h in geo.get('helpers') or [] if h.get('matched') and not h.get('degenerate'))
        page = dict(version=PAGE_VERSION, digest=digest, facts=asset_model.facts(geo), sections=sections, slots=slots,
                    solids=solids, helpers=helpers, notes=conversions(model, geo, record))
        _write(kept, (json.dumps(page) + '\n').encode())
        return page


def conversions(model, geo, record):
    """What the Build changes of the file or leaves out, in words (the asset view's Notes; the plan's 9.4): the file's
    own notes (a detail level left out, triangles of no area, what it does not read) and each slot's (a see-through or
    cut-out surface drawn opaque, a double-sided one drawn from its front only, its occlusion, metal or vertex colours),
    each once. The Collision section says what its collision does and the Materials section how each picture is stored,
    so neither is said again here; the asset view adds the Build's mesh (its corners joined, its meshes) from the light
    layout's counts (model_light.py)."""
    import model_slots
    out = [str(n.get('message') or n.get('code')) for n in geo['notes'] if isinstance(n, dict)]
    for slot in record.get('slots') or []:
        for n in model_slots.notes(model, slot.get('source'), slot):
            if n['code'] in ('slot-glow', 'slot-glow-bright'):
                continue        # (the Materials section's glow strength says it)
            out.append('%s: %s' % (slot.get('name'), n['words']))
    return list(dict.fromkeys(out))


def plan_of(row):
    """material_make's plan of a slot from its geometry row (model_slots.rows: base, route, built, cutoff, backs); the
    control's opaque slot for none."""
    if not row or not row.get('base'):
        return dict(base='PROP_Objects', route='copy', draws='opaque', cutoff=None, backs=False)
    return dict(base=row['base'], route=row.get('route') or 'copy', draws=DRAWS.get(row.get('built'), 'opaque'),
                cutoff=row.get('cutoff'), backs=bool(row.get('backs')))


def _named_pictures(model, source):
    """{glTF role: {role, name, width, height, bytes}} of the pictures the file's material `source` names."""
    material = model['materials'][source] if source is not None and source < len(model['materials']) else None
    out = {}
    for role, index in ((material or {}).get('images') or {}).items():
        image = model['images'][index]
        out[role] = dict(role=role, name=image['name'], width=image['width'], height=image['height'],
                         bytes=len(image['data']))
    return out


def _cells():
    """The cells a filled box's collision may take (asset_store.COLLISION_CELLS, model_collision.CELLS)."""
    import asset_store
    return asset_store.COLLISION_CELLS


def _most_boxes():
    import asset_store
    return asset_store.OWN_BOXES


def _row(store, cache, summary, memo=None):
    """A listing row: the summary's words, and for a model that reads, its digest, what its picture shows, its facts
    and record's address."""
    row = {k: summary.get(k) for k in ('id', 'name', 'tags', 'revision', 'savedAt', 'state', 'error', 'schemaVersion',
                                       'bytes') if k in summary}
    row['record'] = '/assets/models/%s.json' % summary['id']
    if summary.get('state') != 'ok':
        return row
    try:
        record = store.load('model', summary['id'])
        page = _page_file(cache, record, lambda: store.read_file('model', summary['id'], 'model.glb', record))
    except ProjectError as error:
        return dict(row, state='unreadable', error=error.message)
    return dict(row, digest=page['digest'], drawn=drawn_of(store, page['digest'], bound_of(record), memo),
                facts=page['facts'], **_breaks_row(record))


def _breaks_row(record):
    """A breaking model's record `breaks` and its words (asset_breaks.describe: how it breaks, what it leaves, its
    hit points, its presets with a blast's reach), for the page's rows that say so; none for a model that stays whole."""
    import asset_breaks
    if not isinstance(record.get('breaks'), dict):
        return {}
    return dict(breaks=record['breaks'], breaksWords=asset_breaks.describe(record, page=True))


def listing(store, cache, words=()):
    """The Add panel's Models scope: every model of the store (its words matched as AssetStore.list matches them)."""
    if store is None:
        return dict(version=PAGE_VERSION, models=[], folder=False)
    try:
        rows = store.list('model', words)
    except ProjectError as error:
        raise ProjectError(500, 'The asset library could not be read: %s' % error.message)
    starred, memo = set(store.favourites()), {}
    out = [_row(store, cache, r, memo) for r in rows]
    for row in out:
        if 'model/' + row['id'] in starred:
            row['favourite'] = True
    # (the Open window's Assets side counts the deleted ones it can restore)
    return dict(version=PAGE_VERSION, models=out, folder=store.root.is_dir(), deleted=len(store.deleted('model')))


def _deleted(store, cache, aid):
    """What the deleted assets keep of `aid`, newest first: {entry, when, name, revision, facts?}, or None."""
    for d in store.deleted('model'):
        if d['id'] != aid:
            continue
        out = dict(entry=d['entry'], name=d.get('name'), revision=d.get('revision'),
                   when=d['entry'].split(' ', 1)[0][:8])
        try:
            # (its box, from the copy kept with it: read, never restored)
            place = store.state('deleted', 'model', d['entry'], aid)
            record = json.loads((place / 'asset.json').read_text(encoding='utf-8'))
            data = (place / 'model.glb').read_bytes()
            if hashlib.sha256(data).hexdigest() == record['files']['model.glb']['sha256']:
                geo, _ = asset_model.cached(cache, _digest_of(record), record, data)
                out['facts'] = asset_model.facts(geo)
        except (OSError, ValueError, KeyError, TypeError, model_file.ModelError, ProjectError):
            pass
        return out
    return None


def model(store, cache, aid, control=None):
    """The page record of the model `aid` (the module's notes). `control()`: the control's page material and its
    textures for a slot's textures (control_material), or None where there is none to read."""
    if store is None:
        raise ProjectError(404, 'No assets folder is set.', code='missing', id=aid)
    read_only = None
    try:
        record = store.load('model', aid)
    except ProjectError as error:
        if error.extra.get('code') == 'missing':
            raise ProjectError(404, error.message, code='missing', id=aid, deleted=_deleted(store, cache, aid))
        if error.extra.get('code') != 'newer':
            raise
        record = _lenient(store, aid, error)
        read_only = dict(code='newer', words=error.message, schemaVersion=error.extra.get('schemaVersion'))
    page = _page_file(cache, record, lambda: store.read_file('model', aid, 'model.glb', record))
    digest = page['digest']
    # (the modes and cells the store takes, every one the Build makes, in model_collision's order)
    import model_collision
    modes = list(model_collision.MODES)
    textures = {}
    for slot in page['slots']:
        for role, t in slot['textures'].items():
            textures['asset:' + t['key'][:24]] = dict(url='%s%s/%s.dds' % (URL, TEXTURES, t['key']), container='dds',
                                                       format=t.get('format', 'PF_DXT1'), role=role, side=t['side'],
                                                       srgb=material_make.ROLE_PROPERTIES[role]['srgb'])
    materials, approximation, plain = {}, None, []
    bases = {}

    def base_of(plan, values):
        # (the control for PROP_Objects, as before; another base's master with the slot's values)
        if plan['base'] == 'PROP_Objects':
            key = 'PROP_Objects'
            if key not in bases:
                bases[key] = control() if control else (None, 'the game install is not set')
            return bases[key]
        if not control:
            return None, 'the game install is not set'
        try:
            return control(plan['base'], values)
        except TypeError:
            return None, 'this page reads no base but the control'
    # (a slot's glow strength is its record's, the Build's EmsValue for it: material_make.instance_data; each slot's
    # own by its place, page['slots'] being the record's in order, since two may be named alike: KB-176)
    kept_slots = [s if isinstance(s, dict) else {} for s in record.get('slots') or []]
    glows = {k: s['glow'] for k, s in enumerate(kept_slots) if s.get('glow') is not None}
    # (a slot bound to a material from pictures is drawn in it, as the Build writes it: material_page.py)
    bound = {k: s['material']['asset'] for k, s in enumerate(kept_slots)
             if isinstance(s.get('material'), dict) and 'asset' in s['material']}
    mids = ['asset:%s:m%d' % (digest[:16], k) for k in range(len(page['slots']))]
    owns = set()
    for k, slot in enumerate(page['slots']):
        ids = {role: 'asset:' + t['key'][:24] for role, t in slot['textures'].items()}
        mid = mids[k]
        glow = glows.get(k, material_make.GLOW)
        plan = slot.get('plan') or plan_of(None)
        values = _with_glow(slot.get('values') or dict(scalars={}, vectors={}), plan, glow)
        base, why = base_of(plan, values)
        if base is not None and (base.get('program') or plan['base'] == 'PROP_Objects'):
            mine = slot_material(base, ids, '%s · %s' % (record['name'], slot['name']), textures, glow, plan, values)
            fell = None
        else:
            mine = plain_material(ids, '%s · %s' % (record['name'], slot['name']), glow, plan)
            fell = (slot['name'], plan['base'], why or 'its program could not be sliced')
        if k in bound:
            import material_page
            try:
                own = material_page.record(store, cache, bound[k], control)
            except ProjectError as error:
                plain.append((slot['name'], 'PROP_Objects', 'its material %s can\'t be read (%s)' % (
                    bound[k], error.message)))
            else:
                # (its id ends with the material's content: a page holding the model's materials by id draws a
                # material saved since as it is now)
                mid = mids[k] = '%s:%s' % (mids[k], own['digest'][:12])
                # (drawn in the material it is bound to; the file's own beside it, `own`, which Reset draws at
                # once)
                materials[mid] = dict(own['materials'][own['material']], name='%s · %s' % (record['name'], slot['name']))
                textures.update(own['textures'])
                materials[mid + ':own'] = mine
                owns.add(k)
                continue
        materials[mid] = mine
        if fell:
            plain.append(fell)
    if plain:
        if all(b == 'PROP_Objects' for _, b, _ in plain) and len({w for _, _, w in plain}) == 1:
            approximation = ('Drawn in a plain material (its colour texture, lit by the view\'s lights): the game\'s '
                             'shader could not be read here (%s). The Build draws it in the game\'s.' % plain[0][2])
        else:
            approximation = ('Drawn in a plain material, its colour texture lit by the view\'s lights (a cut-out cut by '
                             'its colour\'s alpha, glass a fixed see-through): %s. The Build draws it in the game\'s.'
                             % '; '.join('the slot "%s" on %s: %s' % (n, b, w) for n, b, w in plain))
    return dict(version=PAGE_VERSION, kind='model', id=aid, name=record['name'], tags=record.get('tags', []),
                revision=record['revision'], savedAt=record.get('savedAt'), digest=digest, facts=page['facts'],
                mesh=dict(url='%s%s/page-%s.glb' % (URL, digest, code()), sections=page['sections'],
                          bounds=bounds_of(page['facts']['box'])),
                # (each slot with its source, the file's material it is: what the asset view's edits name it by)
                slots=[dict(name=s['name'], source=kept_slots[k].get('source') if k < len(kept_slots) else None,
                            material=mids[k], glow=float(glows.get(k, material_make.GLOW)),
                            **({'bound': bound[k], 'binding': dict(kept_slots[k]['material'])} if k in bound else {}),
                            **({'own': mids[k] + ':own'} if k in owns else {}),
                            **({'base': s['plan']['base'], 'draws': s['plan']['draws'], 'backs': s['plan']['backs']}
                               if s.get('plan') else {}))
                       for k, s in enumerate(page['slots'])],
                materials=materials, textures=textures,
                collision=dict(mode=record['collision']['mode'], cell=record['collision'].get('cell'), solids=page['solids'],
                               modes=modes + ([record['collision']['mode']] if record['collision']['mode'] not in modes else []),
                               cells=list(_cells()),
                               # (the user's own boxes, kept whatever the mode, and how many usable helpers the file
                               # gives: what the Collision section's My boxes edits and starts from, stage C1)
                               boxes=list(record['collision'].get('boxes') or []), helpers=page.get('helpers', 0),
                               most=_most_boxes()),
                light=dict(density=record['light']['density']), flags=record.get('flags'),
                approximation=approximation, notes=page['notes'],
                # (the file as a glTF viewer draws it: the asset view's Source look, source_look.js; the file's frame,
                # metres and y up, to the page's at the saved size and pivot: 64 units a metre, the pivot taken off)
                source=dict(url='/assets/models/%s/file?name=model.glb&sha256=%s' % (aid, record['files']['model.glb']['sha256']),
                            scale=model_file.UNITS_A_METRE * float(record['size']),
                            offset=[-float(record['size']) * float(v) for v in (record['pivot'][0], record['pivot'][2], record['pivot'][1])]),
                # what the asset view edits and shows (contracts section 27a): the record's size and pivot, where it
                # came from, its file's bytes, each slot's textures with the pictures they are made from
                size=record['size'], pivot=record['pivot'], origin=record.get('origin'),
                schemaVersion=record.get('schemaVersion'), bytes=record['files']['model.glb']['bytes'],
                # (the roles a placement takes before the asset's own flags: piece_flags.MADE_SHELL's, a structure's
                # or, with collision none, scenery's)
                roleDefaults=_role_defaults(),
                pictures=[dict(name=s['name'], textures=[dict(role=role, side=t['side'], limit=t.get('limit'),
                                                              pictures=t.get('pictures', []))
                                                         for role, t in s['textures'].items()]) for s in page['slots']],
                **({'readOnly': read_only} if read_only else {}),
                # (a model that breaks in battle: its record's `breaks` and their words, asset_breaks.py; absent, it
                # stays whole)
                **_breaks_row(record))


def _role_defaults():
    import piece_flags
    # (and what one that breaks into a wreck takes over a structure's: asset_view_rules.js rolesOf)
    return dict({k: dict(piece_flags.MADE_SHELL[k]) for k in ('structure', 'scenery')}, wreck=dict(piece_flags.MODEL_WRECK))


def _lenient(store, aid, error):
    """The record of a model saved by a newer editor, its fields this editor knows (and their known fields) read for
    the asset view to show it, never to save: `error` raised again where those don't make a record this editor
    reads."""
    import asset_store
    try:
        raw = json.loads(store.record_path('model', aid).read_text(encoding='utf-8'))
        kept = {k: v for k, v in raw.items() if k in asset_store.COMMON + ('files', 'size', 'pivot', 'slots', 'collision',
                                                                            'light', 'flags')}
        kept['schemaVersion'] = asset_store.SCHEMA_VERSION['model']
        got = raw.get('collision') or {}
        kept['collision'] = dict(mode=got.get('mode'), **({'cell': got['cell']} if 'cell' in got else {}),
                                 **({'boxes': got['boxes']} if 'boxes' in got else {}))
        kept['light'] = dict(density=(raw.get('light') or {}).get('density'))
        kept['slots'] = [dict(name=s.get('name'), source=s.get('source')) for s in raw.get('slots') or [] if isinstance(s, dict)]
        asset_store.validate('model', kept, aid)
    except (OSError, ValueError, TypeError, AttributeError, ProjectError):
        raise error from None
    return kept


def tiles(store, cache, aid, mode=None, cell=None, turn=0, wreck=False):
    """What one placement of the model does to the tiles round it in `mode` with `cell` (None: the record's), at its
    saved size and pivot, on a tile corner, unturned, on flat ground at its foot (model_tiles.of_asset, as `mapmaker
    asset show` says it): {id, mode, cell, counts, words, filled, partly, gaps, covers} or with no solid {..., none}.
    (The Tiles view's: `turn` quarter turns about its pivot, and the answer's `turn`, `corner`, `dims` and `rows`,
    each tile drawn: asset_tiles.py.) `wreck`: the same of what is left after it breaks, its wreck where it stands
    (model_tiles.of_wreck: its collision the wreck's own, its top a floor), with `wreck` the wreck's id; a model that
    leaves none answers {..., wreck: null, none, words}."""
    import asset_store
    record = store.load('model', aid)
    if wreck:
        return _wreck_tiles(store, cache, aid, record, turn)
    mode = mode or record['collision']['mode']
    if mode not in asset_store.COLLISION_MODES:
        raise ProjectError(400, f'No collision mode {mode!r}: they are {", ".join(asset_store.COLLISION_MODES)}.')
    if cell is not None and cell not in asset_store.COLLISION_CELLS:
        raise ProjectError(400, f'No collision cell {cell!r}: they are {", ".join(map(str, asset_store.COLLISION_CELLS))} units.')
    if mode == 'boxes' and cell is None:
        cell = record['collision'].get('cell') or asset_store.COLLISION_CELL
    geo, _ = asset_model.cached(cache, _digest_of(record), record, store.read_file('model', aid, 'model.glb', record))
    return tiles_of(aid, record, own_mode(geo, record, mode), mode, cell, turn)


def tiles_of(aid, record, geo, mode, cell=None, turn=0):
    """tiles()'s answer for the geometry `geo` of the model `record` (its collision made in `mode`: own_mode's, or a
    draft's, asset_collision_page.py)."""
    import asset_tiles
    import model_tiles
    import made_model
    if turn not in asset_tiles.TURNS:
        raise ProjectError(400, f'No turn {turn!r}: a turn is 0, 1, 2 or 3 quarter turns.')
    try:
        f = asset_tiles.forecast(record, geo, mode, cell, turn) if turn else model_tiles.of_asset(record, geo, mode, cell)
    except made_model.ModelBuildError as error:
        raise ProjectError(422, str(error), code=getattr(error, 'code', 'collision'))
    out = dict(id=aid, mode=mode, cell=cell if mode == 'boxes' else None, turn=turn)
    if f is None:
        return dict(out, none=True, counts=None, words='it has no collision: soldiers walk and see through it')
    covers = {}
    for row in f['tiles']:
        for way, kind in (row.get('cover') or {}).items():
            covers.setdefault(kind, []).append(way)
    return dict(out, counts=f['counts'], words=model_tiles.words(f), filled=f['filled'], partly=f['partly'],
                gaps=f['gaps'], covers={k: sorted(set(v)) for k, v in covers.items()}, corner=f['corner'], dims=f['dims'],
                rows=asset_tiles.rows(f))


def _wreck_tiles(store, cache, aid, record, turn, draft=None):
    """tiles(..., wreck=True)'s answer (its notes). `draft`: the record whose `breaks` name and place the wreck, an
    unsaved one (the asset view's Wreck view, asset_break_page.py), the saved `record`'s geometry kept."""
    import asset_breaks
    import asset_tiles
    import model_tiles
    import made_model
    if turn not in asset_tiles.TURNS:
        raise ProjectError(400, f'No turn {turn!r}: a turn is 0, 1, 2 or 3 quarter turns.')
    geometry_of, record = record, draft if draft is not None else record
    wid = asset_breaks.wreck_of(record)
    out = dict(id=aid, turn=turn, wreck=wid)
    if not isinstance(record.get('breaks'), dict):
        return dict(out, none=True, counts=None, words='it stays whole in battle: nothing is left of it to stand')
    if not wid:
        return dict(out, none=True, counts=None, words='it breaks and leaves nothing: its tiles are freed')
    try:
        wrec = store.load('model', wid)
        wgeo, _ = asset_model.cached(cache, _digest_of(wrec), wrec, store.read_file('model', wid, 'model.glb', wrec))
    except ProjectError as error:
        return dict(out, none=True, counts=None, missing=True,
                    words='its wreck %s can\'t be read (%s): it breaks and leaves nothing' % (wid, error.message.rstrip('.')))
    geo, _ = asset_model.cached(cache, _digest_of(geometry_of), geometry_of,
                                store.read_file('model', aid, 'model.glb', geometry_of))
    try:
        f = model_tiles.of_wreck(record, geo, wrec, wgeo, turn)
    except made_model.ModelBuildError as error:
        raise ProjectError(422, str(error), code=getattr(error, 'code', 'collision'))
    out.update(mode=wrec['collision']['mode'], cell=wrec['collision'].get('cell'))
    if f is None:
        return dict(out, none=True, counts=None, words='its wreck has no collision: soldiers walk and see through it')
    covers = {}
    for row in f['tiles']:
        for way, kind in (row.get('cover') or {}).items():
            covers.setdefault(kind, []).append(way)
    return dict(out, counts=f['counts'], words='its wreck ' + model_tiles.words(f), filled=f['filled'],
                partly=f['partly'], gaps=f['gaps'], covers={k: sorted(set(v)) for k, v in covers.items()},
                corner=f['corner'], dims=f['dims'], rows=asset_tiles.rows(f))


def collision(store, cache, aid, mode, cell=None):
    """The model's collision solids made in `mode` (one of asset_store.COLLISION_MODES) with `cell` (a filled box's,
    one of asset_store.COLLISION_CELLS; None: the record's), at its saved size and pivot, and their notes: what the
    asset view's Collision shows of a mode chosen and not saved yet."""
    import asset_store
    if mode not in asset_store.COLLISION_MODES:
        raise ProjectError(400, f'No collision mode {mode!r}: they are {", ".join(asset_store.COLLISION_MODES)}.')
    if cell is not None and cell not in asset_store.COLLISION_CELLS:
        raise ProjectError(400, f'No collision cell {cell!r}: they are {", ".join(map(str, asset_store.COLLISION_CELLS))} units.')
    record = store.load('model', aid)
    cell = cell if cell is not None else record['collision'].get('cell')
    geo, _ = asset_model.cached(cache, _digest_of(record), record, store.read_file('model', aid, 'model.glb', record))
    solids, notes = solids_of(own_mode(geo, record, mode), mode, cell)
    return dict(id=aid, mode=mode, cell=cell, solids=solids, notes=[n['words'] for n in notes])


def own_mode(geo, record, mode, collision=None):
    """The geometry with its collision made in mode own from `collision` (a draft's {mode, boxes}: the asset view's)
    or the boxes its record keeps, where `mode` is own and its cached collision is not those; else `geo` itself."""
    if mode != 'own' or (collision is None and (geo.get('collision') or {}).get('mode') == 'own'):
        return geo
    draft = dict(record, collision=dict(collision or record['collision'], mode='own'))
    return dict(geo, collision=asset_model.collision(geo, draft))


# ---------------------------------------------------------------- the materials

def _with_glow(values, plan, glow):
    """The slot's values with its glow strength as its EmsValue where its base takes one (material_make.slot_values)."""
    out = dict(scalars=dict(values.get('scalars') or {}), vectors=dict(values.get('vectors') or {}))
    if plan['base'] == 'PROP_Objects' or 'EmsValue' in out['scalars']:
        out['scalars']['EmsValue'] = float(glow)
    return out


def _parameters(plan, ids):
    """{texture parameter: the slot's texture id} of its base (material_bases.BASES: each parameter's role)."""
    return {param: ids[role] for param, role in material_bases.BASES[plan['base']]['textures'] if role in ids}


def plain_material(ids, name, glow=material_make.GLOW, plan=None):
    """A slot drawn plainly: its colour texture, a little shine, no program (the labelled approximation); a cut-out
    cut by its colour's alpha where its base cuts by that, glass a fixed see-through."""
    plan = plan or dict(base='PROP_Objects', draws='opaque')
    diffuse_cut = plan['draws'] == 'cutout' and material_bases.BASES[plan['base']]['cut'] == 'Diffuse'
    return dict(name=name, parents=[], diffuse=ids.get('Diffuse') or ids.get('Tint'), normal=ids.get('Normal'),
                opacity=None, emissive=None, blend='BLEND_Translucent' if plan['draws'] == 'glass' else
                ('BLEND_Masked' if diffuse_cut else 'BLEND_Opaque'), twoSided=False,
                alphaTest=material_bases.THRESHOLD if diffuse_cut else None,
                vectors=dict(TintColor=[1, 1, 1, 1], SpcColor_SpcGloss=[1, 1, 1, 10]),
                scalars=dict(EmsValue=float(glow)), staticSwitches={},
                render=dict(family='generic', diffuseParameter='Diffuse', uv=dict(channel=0, scale=[1, 1]),
                              **({'glassOpacity': material_bases.GLASS_OPACITY} if plan['draws'] == 'glass' else {}),
                              **({'opacitySource': 'diffuse-alpha'} if diffuse_cut else {})),
                approximation=True)


def slot_material(base, ids, name, textures, glow=material_make.GLOW, plan=None, values=None):
    """A slot's page material: its base's record (control_material's `record`: the control's for PROP_Objects, the
    master's for another) naming the slot's textures, its program's samplers of the base's parameters the slot's (with
    their roles' sRGB reading), any other the base's own (its texture records added to `textures`), its values the
    Build's. A slot built opaque on a base that cuts (PROP_Objects') is drawn whole; a cut-out keeps the base's cut,
    which its program's mask makes."""
    plan = plan or dict(base='PROP_Objects', draws='opaque')
    params = _parameters(plan, ids)
    rec = json.loads(json.dumps(base['record']))
    rec.update(name=name, diffuse=params.get(rec.get('render', {}).get('diffuseParameter') or 'Diffuse',
                                             ids.get('Diffuse')),
               normal=ids.get('Normal'), opacity=None, emissive=None)
    vals = values or _with_glow(dict(scalars={}, vectors={}), plan, glow)
    rec['scalars'] = dict(rec.get('scalars') or {}, **vals['scalars'])
    if plan['base'] == 'PROP_Objects':
        rec['scalars']['EmsValue'] = float(glow)
    rec['vectors'] = dict(rec.get('vectors') or {}, **vals['vectors'])
    if plan['draws'] != 'cutout':
        # (an opaque slot on a base that cuts by its packed mask's alpha: the slot's DXT1 mask is opaque throughout, so
        # nothing is cut, and the page draws it whole)
        rec['render'] = {k: v for k, v in (rec.get('render') or {}).items() if not k.startswith('opacity')}
    if plan['draws'] == 'glass':
        # The plain fallback also needs the tint and fixed opacity when a shader output is unavailable.
        rec['render']['glassOpacity'] = material_bases.GLASS_OPACITY
        rec['diffuse'] = ids['Tint']
    rec['textureParameters'] = dict(params)
    prog = base.get('program')
    if prog:
        prog = json.loads(json.dumps(prog))
        roles = dict(material_bases.BASES[plan['base']]['textures'])
        for t in prog['textures'].values():
            if t.get('engine'):
                continue
            if t.get('parameter') in params:
                t.update(texture=params[t['parameter']],
                         srgb=material_make.ROLE_PROPERTIES[roles[t['parameter']]]['srgb'])
            elif t.get('texture') in base['textures']:
                textures.setdefault(t['texture'], base['textures'][t['texture']])
        rec['program'] = prog
    else:
        rec.pop('program', None)
    return rec


def control_material(library, base=None, values=None):
    """(dict(record, program, textures), None) of a slot's base as the page draws its instance, or (None, why not):
    the control for PROP_Objects (`base` None), its program sliced again with the instance's values (EmsValue GLOW); a
    master of another base (material_bases.BASES) with its program sliced from its compiled shaders with the slot's
    `values` (dict(scalars, vectors): material_make.slot_values')."""
    if library is None:
        return None, 'this server reads no game install'
    import library_assets
    path = CONTROL[1] if base in (None, 'PROP_Objects') else material_bases.master(base)
    try:
        with library.piece_lock:
            game, shared = library.install(), library.shared()
            if game is None:
                return None, 'the game install is not set'
            answer = library_assets.materials(library.cache, game, CONTROL[0], [path], shared)
            key = answer['found'].get(path)
            if key is None:
                return None, 'the material %s is not in %s' % (path, CONTROL[0])
            record = answer['materials'][key]
            textures = {k: dict(v, url=v['url'] if v['url'].startswith('/') else answer['base'] + v['url'])
                        for k, v in answer['textures'].items()}
            if path == CONTROL[1]:
                program = _resliced(library, game, shared, record) if record.get('program') else None
            else:
                program = _base_program(library, game, shared, path, record, values or {})
    except (ProjectError, OSError, ValueError, KeyError, TypeError) as error:
        what = 'the control material' if path == CONTROL[1] else 'the material %s' % path
        return None, '%s could not be read (%s)' % (what, getattr(error, 'message', None) or error)
    rec = {k: v for k, v in record.items() if k != 'program'}
    return dict(record=rec, program=program, textures=textures), None


_SLICED = {}


def _base_program(library, game, shared, path, record, values):
    """A base master's program sliced from its own compiled shaders (its default shader map: a master has no
    permutation of its own) with the slot's values over the master's (material_programs, shader_slice); EmsValue worked
    out on the page from each slot's (live_scalar). Its textures are its parameters (the slot's, slot_material's).
    ValueError where its shaders can't be followed (the page then draws the slot plainly, saying why)."""
    import library_assets
    import material_programs
    import shader_slice
    merged = {'vectors': dict(record.get('vectors') or {}, **(values.get('vectors') or {})),
              'scalars': dict(record.get('scalars') or {}, **(values.get('scalars') or {}))}
    donor = library_assets.donor_path(game, CONTROL[0], shared)
    key = (str(donor), path, json.dumps(merged, sort_keys=True))
    if key not in _SLICED:
        try:
            p = library_assets._open(shared, donor)
            index = p.by_name.get(path) or {k.lower(): v for k, v in p.by_name.items()}.get(path.lower())
            cache = library_assets.programs(library.cache, shared).cache_for(p.path)
            _, base, switches, _ = material_programs.shader_key(p, index)
            matched, smap = material_programs.match(cache, base, switches)
            prog = shader_slice.slice_material(cache, smap, merged, translucent=record.get('blend') in SEE_THROUGH)
            if 'EmsValue' in merged['scalars']:
                live_scalar(prog, cache.uniforms(smap).get('pixelScalars') or [], 'EmsValue')
            for t in prog['textures'].values():
                if not t.get('engine') and not t.get('parameter'):
                    raise ValueError('its texture %s is fixed in its master' % t.get('index'))
            hexed = lambda v: v.hex() if isinstance(v, (bytes, bytearray)) else v  # noqa: E731
            prog['map'] = dict(base=hexed(base), switches=[hexed(v) for v in switches or []], matched=matched, by='root')
            json.dumps(prog)        # (the page's record is JSON: anything else is no program to draw)
            _SLICED[key] = (prog, None)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, shader_slice.Refused) as error:
            _SLICED[key] = (None, str(error))
    prog, why = _SLICED[key]
    if prog is None:
        raise ValueError('its program could not be sliced: %s' % why)
    return prog


def _resliced(library, game, shared, record):
    """The control's program sliced from its compiled shaders with the Build's instance's values: its own vectors and
    scalars, EmsValue material_make.GLOW (material_programs.program's steps, its textures the control's as exported).
    The control's own program where its shaders can't be followed again."""
    import library_assets
    import material_programs
    import shader_slice
    old = record['program']
    path = library_assets.donor_path(game, CONTROL[0], shared)
    key = (str(path), json.dumps(old.get('map'), sort_keys=True), material_make.GLOW)
    if key in _SLICED:
        return _SLICED[key]
    try:
        p = library_assets._open(shared, path)
        index = p.by_name.get(CONTROL[1]) or {k.lower(): v for k, v in p.by_name.items()}.get(CONTROL[1].lower())
        cache = library_assets.programs(library.cache, shared).cache_for(p.path)
        _, base, switches, _ = material_programs.shader_key(p, index)
        _, smap = material_programs.match(cache, base, switches)
        values = {'vectors': record.get('vectors') or {}, 'scalars': dict(record.get('scalars') or {}, EmsValue=material_make.GLOW)}
        prog = shader_slice.slice_material(cache, smap, values, translucent=record.get('blend') in SEE_THROUGH)
        live_scalar(prog, cache.uniforms(smap).get('pixelScalars') or [], 'EmsValue')
        by_parameter = {t.get('parameter'): t for t in old['textures'].values() if t.get('parameter')}
        by_index = {t.get('index'): t for t in old['textures'].values()}
        for t in prog['textures'].values():
            if t.get('engine'):
                continue
            was = by_parameter.get(t.get('parameter')) or by_index.get(t.get('index'))
            if was is None or 'texture' not in was:
                raise ValueError('its texture %s has no export' % (t.get('parameter') or t.get('index')))
            t.update(texture=was['texture'], srgb=was.get('srgb'))
        prog['map'] = old.get('map')
    except (OSError, ValueError, KeyError, TypeError, AttributeError, shader_slice.Refused) as error:
        prog = dict(old, note='sliced with the control\'s own values: %s' % error)
    _SLICED[key] = prog
    return prog


def _mentions(expr, name):
    return (expr.kind == 'ScalarParameter' and expr.fields.get('name') == name) or any(_mentions(a, name) for a in expr.args)


def live_scalar(prog, scalars, name):
    """The program's constants the scalar parameter `name` feeds (its pixel scalars' expressions, `scalars`) marked to
    be worked out from the material's own values on the page (a constant's `scalars`: one expression a component,
    material_program.js constantAt), so one program sliced at the control's glow draws each slot at its record's
    EmsValue (slot_material's): the asset view's glow strength, and a placement's. Gives how many components."""
    marked = 0
    for record in (prog.get('constants') or {}).values():
        uniform = record.get('uniform') or ''
        if not uniform.startswith('scalars') or not uniform[7:].isdigit():
            continue
        n = int(uniform[7:])
        parts = scalars[4 * n:4 * n + 4]
        marks = (list(record.get('scalars') or []) + [None] * 4)[:4]
        hit = False
        for c, expr in enumerate(parts):
            if marks[c] is None and _mentions(expr, name):
                marks[c], hit = expr.to_json(), True
                marked += 1
        if hit:
            record['scalars'] = marks
    return marked


# ---------------------------------------------------------------- the files' addresses

def file_path(cache, rel):
    """The cache file a /cache-assets/ address (`rel`, after the prefix) names, or None for any other: a digest's page
    mesh (<digest>/page-<code>.glb) or a texture's page DDS (textures/<key>.dds)."""
    if cache is None:
        return None
    parts = rel.split('/')
    if len(parts) != 2:
        return None
    if parts[0] == TEXTURES:
        m = TEXTURE_FILE.fullmatch(parts[1])
        return _texture_path(cache, m.group(1)) if m else None
    if DIGEST.fullmatch(parts[0]) and MESH_FILE.fullmatch(parts[1]):
        return asset_model.folder_of(cache, parts[0]) / parts[1]
    return None


def answer(parts, query, store, cache, control=None):
    """(status, body) of a GET under /assets/ (`parts` the path's parts after `assets`)."""
    if parts == ['models.json']:
        words = [w for w in ' '.join(query.get('q', [])).split() if w]
        return 200, listing(store, cache, words)
    if len(parts) == 2 and parts[0] == 'models' and parts[1].endswith('.json'):
        return 200, model(store, cache, parts[1][:-5], control)
    if len(parts) == 3 and parts[0] == 'models' and parts[2] == 'collision.json':
        if store is None:
            raise ProjectError(404, 'No assets folder is set.', code='missing', id=parts[1])
        cell = (query.get('cell') or [''])[0]
        if cell and not cell.isdigit():
            raise ProjectError(400, f'No collision cell {cell!r}.')
        return 200, collision(store, cache, parts[1], (query.get('mode') or [''])[0], int(cell) if cell else None)
    if len(parts) == 3 and parts[0] == 'models' and parts[2] == 'tiles.json':
        if store is None:
            raise ProjectError(404, 'No assets folder is set.', code='missing', id=parts[1])
        cell = (query.get('cell') or [''])[0]
        if cell and not cell.isdigit():
            raise ProjectError(400, f'No collision cell {cell!r}.')
        turn = (query.get('turn') or ['0'])[0]
        if not turn.isdigit():
            raise ProjectError(400, f'No turn {turn!r}.')
        wreck = (query.get('wreck') or ['0'])[0] in ('1', 'true')
        return 200, tiles(store, cache, parts[1], (query.get('mode') or [''])[0] or None, int(cell) if cell else None, int(turn),
                          wreck)
    raise ProjectError(404, 'No such asset address.')


class LiveAssets:
    """The user's assets as they are now, read as a build's captured assets are (asset_pins.Pins' interface: row,
    model, geometry), for what boxes a prefab's placed model without a build: the prefab's size the page asks for and a
    saved prefab's (prefab_bounds.measure). A model the store can't give raises as Pins does (asset_pins.PinError)."""

    def __init__(self, store, cache=None):
        self.store, self.cache, self._kept = store, cache, {}

    def model(self, aid):
        import asset_pins
        if aid not in self._kept:
            try:
                record = self.store.load('model', aid)
                data = self.store.read_file('model', aid, 'model.glb', record)
            except (ProjectError, OSError, ValueError) as error:
                raise asset_pins.PinError('missing', 'the asset %s can\'t be read (%s)' % (aid, error)) from None
            self._kept[aid] = dict(record=record, data=data, digest=_digest_of(record), row=None)
        return self._kept[aid]

    def row(self, kind, aid):
        return dict(kind=kind, id=aid, state='ok', digest=self.model(aid)['digest']) if kind == 'model' else None

    def geometry(self, aid):
        m = self.model(aid)
        return asset_model.cached(self.cache, m['digest'], m['record'], m['data'])[0]


__all__ = ['PAGE_VERSION', 'URL', 'LiveAssets', 'answer', 'bounds_of', 'code', 'control_material', 'file_path', 'glb_of', 'listing',
           'model', 'page_arrays', 'plain_material', 'slot_material', 'solids_of', 'tiles']
