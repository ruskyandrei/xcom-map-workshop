"""What the user's assets add to a map (the asset library plan, 10.8): one module for the forecast before a Build and for
the measured figures after it, each given as one box record the page shows the same way everywhere (the Build options
window, the Build window's result, an asset's card and the asset view's Weight). The server's and the map maker's
(`mapmaker asset show <id>`, through tools/mapmaking/model_forecast.py).

Two figures, each worked out one way: `disk`, what the assets add to the built map's file (each export compressed
alone as the Build stores a block: model_weight.compressed_alone), and `memory`, what the game holds for the whole
battle because of them (each export's bytes as the package keeps them: every mip of a custom texture, which never
streams, the meshes' vertex and index buffers and collision, each slot's instance, each placement's own light).

    table, counted = forecast(record, files, digest, cache, scale, instance)   one placement at `scale` (the asset's
                                     own size by default): the exports the Build's own writers make of its mesh,
                                     collision and textures, and each slot's material instance (`instance`: the
                                     control's data, instance_bytes, which each slot's copy is as long as; None: left
                                     out and said), weighed by model_weight.weigh's rule, the table a build's manifest
                                     keeps as `assetWeight`. Not counted, being a build's alone: each placement's own
                                     light (a baked build's lightmaps; a quick build's the flat light it takes from the
                                     piece nearest it, KB-41: its own textures too). A placement at another scale is
                                     another mesh; two at one scale share one mesh, every texture and every instance.
    instance_bytes(game, shared)     the control instance's data on the install `game` (material_control.resolve's
                                     ArcadeMachine of URB_Bar), read once a process; None without one
    forecast_box(store, cache, document, last, instance)   the box of a document (a project's `added`, a prefab's `pieces`) as
                                     it is: each asset's variants and textures forecast, a placement's light taken
                                     from the last Build's table (`last`, its manifest) where that placement is the
                                     same there (its asset's content and its scale), a quick build's as a baked one's
                                     (said: `light.quick`, a baked Build's being larger), the rest left out and counted;
                                     a breaking model's wreck a row of the wreck's asset (its meshes at the scales of
                                     the placements that leave it, under the model's offset, written again for the swap
                                     with its sections after the model's, its pictures and instances once, `wreckOf`); a
                                     placement built broken a placement of its asset's wreck under that offset, its light
                                     the last Build's where the same, its whole model not counted for it (KB-138); and the
                                     effects and sounds its presets play (those offered: break_presets) `effect` exports
                                     of the first asset by id that plays each, once a document, unless the map is read
                                     on the install and holds it (break_presets.BRING_BYTES and BRING_DISK)
    measured_box(manifest, map_bytes)   the box of a built map: the manifest's `assetWeight`, never weighed again
    asset_box(store, cache, aid, last, instance)   one asset's: what one placement at its size adds, and a placement's light
                                     where a last Build gives it

The box: {version, state: forecast|measured, disk, memory, parts {mesh, material, texture, light: memory by kind},
assets: [{kind, id, name?, placements, sizes, meshes, density?, disk, memory, bytes {by kind}}] heaviest first,
limit (WARN_MEMORY), warn (null, or {id, name?, memory, remedy {what: light|pictures|sizes|triangles, saves, density?,
sizes?}}), and the state's own: a forecast's light {known, left, quick?} and missing [ids]; a measured box's map
{disk} and since {disk, memory} (the change since the build before it, when known)}.

WARN_MEMORY is provisional: past it the box warns (never blocks), naming the heaviest asset and its cheapest remedy.
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
paths.use('bake', 'upk', 'editor')

# Past this much memory in the game for the user's art the box warns. Provisional: 64 MiB until a game run measures
# what the game holds for custom art (the asset library plan's EXP-L5); change it with that run's finding.
WARN_MEMORY = 64 << 20
BOX_VERSION = 1
HERE = Path(__file__).resolve().parent
BAKE = HERE.parent / 'bake'
# the writers a forecast is made with: a change to one makes the kept forecasts anew
WRITERS = ('asset_model.py', 'made_model.py', 'made_mesh.py', 'made_shell.py', 'gen_mesh.py', 'frac_walls.py',
           'cover_blocks.py', 'material_make.py', 'model_writer.py', 'model_weight.py', 'model_file.py', 'hulls.py',
           'material_bases.py', 'material_recipe.py', 'dxt5.py', 'model_charts.py')
KINDS = ('mesh', 'material', 'texture', 'light', 'effect')


class _Names:
    """What the writers ask of a package being grown for its tags: a name's index (any stable number does to weigh)."""

    def __init__(self):
        self.names = {}

    def name(self, text):
        return self.names.setdefault(text, len(self.names) + 1)


def _code():
    import made_store
    h = hashlib.sha256(b'asset weight %d\0' % BOX_VERSION)
    h.update(made_store.code_digest(BAKE, WRITERS))
    h.update(made_store.code_digest(HERE, ('asset_weight.py',)))
    import material_bases
    h.update(material_bases.state().encode('ascii'))     # (the slots' bases and backs follow the table)
    return h.hexdigest()[:12]


def _scale(scale):
    return tuple(round(float(v), 6) for v in (scale or (1.0, 1.0, 1.0)))


def _kept(cache, digest, name):
    if cache is None:
        return None, None
    import asset_model
    path = asset_model.folder_of(cache, digest) / name
    try:
        return path, json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return path, None


def _keep(path, value):
    if path is None:
        return
    import atomic_files
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_files.write_text(path, json.dumps(value) + '\n', temp=path.with_name(path.name + '.%d.tmp' % id(value)))
    except OSError:
        pass        # (a cache that can't be written costs only the next forecast's time)


def _mesh_exports(record, data, digest, cache, scale, counts=None, offset=None):
    """weigh's export rows (bytes and disk) of the asset's mesh variant at `scale` with its collision, and how many
    meshes it is made as; kept in the cache under the asset's digest (which holds the record's collision cell, light
    charts and detail) and the variant. `counts`: a dict given the mesh's counts (`counted['mesh']`) as well.
    `offset`: a wreck's, moved, turned and sized by its whole model's offset (model_wrecks), a variant of its own."""
    import asset_model
    import cover_blocks
    import frac_walls
    import gen_mesh
    import made_model
    import model_weight
    import model_wrecks
    density, mode = float(record['light']['density']), record['collision']['mode']
    key = made_model.variant_key(model_wrecks.offset_digest(digest, offset), list(scale), mode, density)
    path, kept = _kept(cache, digest, 'weight-%s-%s.json' % (_code(), made_model.key_digest(key)[:16]))
    if isinstance(kept, dict) and isinstance(kept.get('exports'), list) and isinstance(kept.get('counts'), dict):
        if counts is not None:
            counts.update(kept['counts'])
        return kept['exports'], kept['meshes']
    geo, _ = asset_model.cached(cache, digest, record, data)
    geo = model_wrecks.placed(geo, offset, record)
    g, blobs, rows = _Names(), {}, []
    charts = record['light'].get('charts', 'auto')
    lay = made_model.layout(geo, list(scale), density, key, charts)
    n = len(lay['cuts'])
    made = []
    for k in range(n):
        out = made_model.build(geo, list(scale), density, mode, None, (k, n), key, record['collision'].get('cell'), charts)
        made.append(dict(out['counts']))
        name = made_model.mesh_name(record['id'], key, (k, n))
        blobs[name] = gen_mesh.write(dict(out['mesh'], bodySetup=0), 0)
        rows.append(dict(asset=record['id'], kind='mesh', name=name))
        if out['solids']:
            body = name + '.BodySetup'
            spec = cover_blocks.RECIPES[1]['bodySetup']
            blobs[body] = struct.pack('<i', 0) + frac_walls.body_setup_boxes(g, out['solids'], spec) + struct.pack('<i', 0)
            rows.append(dict(asset=record['id'], kind='mesh', name=body, collision=True))
    exports = model_weight.weigh(rows, blobs.get)['assets'][0]['exports']
    # (the mesh's counts, as the map maker's `asset show` gives them: joined vertices, corners, charts)
    mesh = dict(vertices=sum(m['vertices'] for m in made), corners=lay['counts']['corners'],
                triangles=lay['counts']['triangles'], charts=lay['charts']['count'],
                method=lay['charts']['method'], split=lay['charts']['split'],
                tried=[list(c) for c in lay['charts']['tried']], rects=[list(r) for r in lay['rects']],
                collapsed=sum(m['collapsed'] for m in made),
                thin=[n['words'] for n in lay['charts']['notes'] if n['code'] == 'light-charts-thin'])
    _keep(path, dict(exports=exports, meshes=n, counts=mesh))
    if counts is not None:
        counts.update(mesh)
    return exports, n


def _texture_exports(record, data, digest, cache):
    """weigh's export rows of each slot's textures (each once), kept in the cache under the asset's digest."""
    import material_make
    import model_file
    import model_weight
    import model_writer
    path, kept = _kept(cache, digest, 'weight-%s-textures.json' % _code())
    if isinstance(kept, dict) and isinstance(kept.get('exports'), list):
        return kept['exports']
    import asset_model
    g, blobs, rows, seen = _Names(), {}, [], set()
    model = asset_model.detail_of(model_file.read(bytes(data)), record.get('detail'))
    for slot, plan in zip(record['slots'], _plans(record, data, digest, cache)):
        if isinstance(slot.get('material'), dict) and 'asset' in slot['material']:
            continue        # (a slot bound to a material from pictures: its textures are the material's, material_weight)
        for role, t in material_make.slot_textures(model, slot.get('source'), plan).items():
            if t['key'] in seen:
                continue
            seen.add(t['key'])
            mips = material_make.encoded(cache, role, t['key'], t['make'], None, t['alpha'])
            name = 'XComMapEdGeo.Materials.' + model_writer.texture_name(record['id'], t['key'], role)
            blobs[name] = material_make.texture_data(g, mips, role, 0, 0)
            rows.append(dict(asset=record['id'], kind='texture', name=name, role=role))
    table = model_weight.weigh(rows, blobs.get)
    exports = table['assets'][0]['exports'] if table['assets'] else []
    _keep(path, dict(exports=exports))
    return exports


def _plans(record, data, digest, cache):
    """Each slot's plan as the Build makes it (the geometry's slot rows: material_bases.plan), material_make's form."""
    import asset_model
    import asset_page
    geo, _ = asset_model.cached(cache, digest, record, data)
    rows = geo.get('materials') or []
    return [asset_page.plan_of(rows[k] if k < len(rows) else None) for k in range(len(record['slots']))]


def _instance_exports(record, digest, instance, data=None, cache=None):
    """weigh's export rows of each slot's material instance (model_writer.instance_name's, one a slot): a copy of the
    control as long as its data `instance` (material_make.instance_data keeps its length; left out without one), an
    instance written by the recipe made as material_recipe makes it on its base's master (its parameters', GUIDs' and
    tags' sizes are its own, material_bases.recipe_length)."""
    import model_weight
    import model_writer
    plans = _plans(record, data, digest, cache) if data is not None else [None] * len(record.get('slots') or [])
    rows, blobs = [], {}
    for k, slot in enumerate(record.get('slots') or []):
        name = 'XComMapEdGeo.Materials.' + model_writer.instance_name(record['id'], digest, k)
        plan = plans[k]
        if plan is not None and plan['route'] == 'recipe':
            blobs[name] = _recipe_bytes(record, data, slot, plan, name)
        elif instance:
            blobs[name] = bytes(instance)
        else:
            continue
        rows.append(dict(asset=record['id'], kind='material', name=name))
    table = model_weight.weigh(rows, blobs.get)
    return table['assets'][0]['exports'] if table['assets'] else []


def _recipe_bytes(record, data, slot, plan, stem):
    """A recipe instance's data for the slot as the Build writes it, on a made-up master of its base's parameters
    (their GUIDs from their names: only their sizes count here)."""
    import asset_model
    import material_bases
    import material_make
    import material_recipe
    import model_file
    model = asset_model.detail_of(model_file.read(bytes(data)), record.get('detail'))
    values = material_make.slot_values(model, slot.get('source'), plan, float(slot.get('glow', material_make.GLOW)))
    base = material_bases.BASES[plan['base']]
    named = [(p, 'texture') for p, _ in base['textures']] + [(p, 'scalar') for p in base['scalars']] + \
        [(p, 'vector') for p in base['vectors']]
    facts = dict(path=material_bases.master(plan['base']), lighting=hashlib.md5(plan['base'].encode()).digest(),
                 textures=base['guids'], phys=0,
                 parameters={p: dict(kind=k, guid=hashlib.md5(p.encode()).digest()) for p, k in named})
    values = dict(scalars=values['scalars'], textures={p: 1 for p, _ in base['textures']}, vectors=values['vectors'])
    return material_recipe.instance_data(_Names(), 0, 1, facts, values, stem, -1 if base['phys'] else None)


class ControlData(bytes):
    """The control's data (instance_bytes'), and the install map it was read from: what a forecast weighs a base's
    master by where a map lacks it (model_weight.master_rows on that map, URB_Bar)."""
    package = None

    def master_exports(self, base, aid):
        """weigh's export rows of what bringing `base`'s master adds to a map that holds nothing of it."""
        key = (str(self.package), base)
        if key not in _MASTERS:
            rows = []
            try:
                import material_bases
                import model_weight
                from package import Package
                q = Package(str(self.package))
                names = model_weight.master_rows(q, material_bases.master(base))

                def data_of(name):
                    i = q.by_name.get(name)
                    e = q.exports[i - 1] if i else None
                    return q.data[e['off']:e['off'] + e['size']] if e else None
                table = model_weight.weigh([dict(asset='_', kind='material', name=n, brought=True) for n in names], data_of)
                rows = table['assets'][0]['exports'] if table['assets'] else []
            except (OSError, ValueError, KeyError, IndexError, TypeError):
                rows = []
            _MASTERS[key] = rows
        return [dict(e) for e in _MASTERS[key]]


_MASTERS = {}


_INSTANCES = {}


def instance_bytes(game, shared=None):
    """The data of the control instance a model's slot materials are copies of (material_control.resolve on the install
    `game`: a folder, or the game setting's text), each copy as long (material_make.instance_data); read once a
    process. None without an install or where it can't be read: a forecast then leaves the instances out, and says so."""
    if not game:
        return None
    key = str(game)
    if key not in _INSTANCES:
        data = None
        try:
            import material_control
            from package import Package
            from settings import resolve_game
            folder = Path(game) if shared is not None else resolve_game(game)[0]
            if folder is not None:
                found = material_control.resolve(folder, shared)
                q = Package(found['package'])
                e = q.exports[found['index'] - 1]
                data = ControlData(q.data[e['off']:e['off'] + e['size']])
                data.package = found['package']
        except (OSError, ValueError, KeyError, IndexError, TypeError):
            data = None
        _INSTANCES[key] = data
    return _INSTANCES[key]


def _table(by_asset):
    """model_weight.weigh's table of export rows already weighed: {asset id: [export]} (the same sums, each export once)."""
    import model_weight
    assets = []
    for aid, exports in by_asset.items():
        a = dict(kind='model', id=aid, exports=list(exports), bytes={k: 0 for k in model_weight.KINDS}, disk=0, memory=0)
        for e in exports:
            a['bytes'][e['kind']] += e['bytes']
            a['disk'] += e['disk']
            a['memory'] += e['bytes']
        assets.append(a)
    out = sorted(assets, key=lambda a: a['id'])
    return dict(version=model_weight.WEIGHT_VERSION, assets=out, disk=sum(a['disk'] for a in out),
                memory=sum(a['memory'] for a in out))


def forecast(record, files, digest, cache=None, scale=(1.0, 1.0, 1.0), instance=None):
    """(the weight table of one placement at `scale`, what it counts) for the model of `record` (its asset's record)
    and `files` (its files' bytes, model.glb's among them) of content `digest`; `instance` the control's data
    (instance_bytes), None to leave the slots' material instances out (the module's notes)."""
    data = files['model.glb']
    mesh = {}
    meshes, n = _mesh_exports(record, data, digest, cache, _scale(scale), mesh)
    textures = _texture_exports(record, data, digest, cache)
    instances = _instance_exports(record, digest, instance, data, cache)
    table = _table({record['id']: meshes + textures + instances})
    left = ([] if instances else ['each slot\'s material instance (a copy of a game material the Build finds in the map: '
                                  'no game install to read it from)'])
    counted = dict(meshes=n, textures=len(textures), instances=len(instances),
                   collision=bool(any(e.get('collision') for e in meshes)), mesh=mesh,
                   left=left + ['each placement\'s own light (the last build\'s, where the document is the same there)'])
    return table, counted


# ---------------------------------------------------------------- the boxes

def placements(document):
    """[(placement id, asset id, scale, built broken)] of the models a project (`added`) or a prefab (`pieces`) places,
    each a request asset_refs.model_problem takes; `built broken` true for one whose `state` is 'destroyed' (stage
    B3), which the Build makes as its asset's wreck alone (KB-138)."""
    import asset_refs
    out = []
    for rec in list((document or {}).get('added') or []) + list((document or {}).get('pieces') or []):
        g = rec.get('generated') if isinstance(rec, dict) else None
        if not isinstance(g, dict) or g.get('kind') != 'model' or asset_refs.model_problem(g) or rec.get('deleted'):
            continue
        out.append((rec.get('id'), g['model']['asset'], _scale(g.get('scale')), rec.get('state') == 'destroyed'))
    return out


def _remedy(a):
    """The cheapest way to make the asset `a` (a box row) lighter: what is biggest of it and what halving it saves."""
    b = a['bytes']
    biggest = max(('light', 'texture', 'mesh'), key=lambda k: b.get(k, 0))
    if biggest == 'light':
        out = dict(what='light', saves=b['light'] * 3 // 4)
        if a.get('density'):
            out['density'] = round(a['density'] / 2, 4)
        return out
    if biggest == 'texture':
        return dict(what='pictures', saves=b['texture'] * 3 // 4)
    if a.get('sizes', 1) > 1:
        return dict(what='sizes', sizes=a['sizes'], saves=b['mesh'] * (a['sizes'] - 1) // a['sizes'])
    return dict(what='triangles', saves=b['mesh'] // 2)


def _box(state, rows, **extra):
    rows = sorted(rows, key=lambda a: (-a['memory'], a['id']))
    parts = {k: sum(a['bytes'].get(k, 0) for a in rows) for k in KINDS}
    memory = sum(a['memory'] for a in rows)
    warn = None
    if memory > WARN_MEMORY and rows:
        top = rows[0]
        warn = dict(id=top['id'], memory=top['memory'], remedy=_remedy(top), **({'name': top['name']} if top.get('name') else {}))
    return dict(version=BOX_VERSION, state=state, disk=sum(a['disk'] for a in rows), memory=memory, parts=parts,
                assets=rows, limit=WARN_MEMORY, warn=warn, **extra)


def _row(aid, exports, kind='model', **fields):
    b = {k: 0 for k in KINDS}
    for e in exports:
        b[e['kind']] = b.get(e['kind'], 0) + e['bytes']
    return dict(kind=kind, id=aid, disk=sum(e['disk'] for e in exports), memory=sum(e['bytes'] for e in exports),
                bytes=b, **fields)


def _last_light(last, pid, aid, digest, scale, offset=None):
    """The light exports of placement `pid` in the last Build (`last`: its manifest) where it is the same there (its
    asset's content and its scale, and built broken under the same offset), else None."""
    import model_wrecks
    if not isinstance(last, dict) or not pid:
        return None
    same = [r for r in last.get('models') or [] if r.get('placement') == pid and r.get('asset') == aid]

    def offset_of(r):
        b = r.get('builtBroken')
        return model_wrecks.canonical(b['offset']) if isinstance(b, dict) and b.get('offset') else None
    want = model_wrecks.canonical(offset) if offset else None
    if not same or any(r.get('digest') != digest or _scale(r.get('scale')) != scale or offset_of(r) != want for r in same):
        return None
    for a in (last.get('assetWeight') or {}).get('assets') or []:
        if a.get('id') == aid:
            return [e for e in a.get('exports') or [] if e.get('kind') == 'light' and e.get('placement') == pid]
    return []


def _paint_counts(document):
    """Exact drawn patch counts, plus an upper bound over the original and grown starter layout."""
    import paint_mesh
    import baked_paint
    import shell_paint
    import slab_paint
    import starter_surface
    from projects import ProjectError
    painted = [r for key in ('added', 'pieces') for r in (document or {}).get(key) or []
               if isinstance(r, dict) and 'surfacePaint' in r and not r.get('deleted')]
    has_starter = isinstance(document, dict) and 'starterSurface' in document
    if not painted and not has_starter:
        return {}
    try:
        starter_surface.validate(document)
        counts, plain, tiled = [], [], set()
        for r in painted:
            g = r['generated']
            if g['kind'] in ('fracSlab', 'shell'):
                forecast = slab_paint.forecast if g['kind'] == 'fracSlab' else shell_paint.forecast
                counts.append(forecast(r['surfacePaint'], g))
                plain.append(forecast(None, g))
            elif baked_paint.is_baked(r['surfacePaint']):
                counts.append(baked_paint.forecast(r['surfacePaint'], g))
                plain.append(dict(vertices=20, triangles=10))
            else:
                palette = r['surfacePaint']['surfaces'][0]['palette']
                if palette['mode'] == 'tiled':
                    slots = tuple((l['slot'], l['source']['asset']) for l in palette['layers'] if 'source' in l)
                    if slots:
                        tiled.add(slots)
                counts.append(paint_mesh.forecast(r['surfacePaint'], g))
                plain.append(dict(vertices=14, triangles=6) if g['ground']['shape'] == 'ramp'
                             else dict(vertices=20, triangles=10))
        starter = starter_surface.forecast(document) if has_starter else None
    except ValueError as error:
        raise ProjectError(422, f'Cannot forecast surface paint. {error}') from None
    vertices = sum(c['vertices'] for c in counts)
    triangles = sum(c['triangles'] for c in counts)
    totals = dict(placements=len(painted), vertices=vertices, triangles=triangles,
                  extraVertices=vertices - sum(c['vertices'] for c in plain),
                  extraTriangles=triangles - sum(c['triangles'] for c in plain))
    if any('pages' in c for c in counts):
        totals.update(pages=sum(c.get('pages', 0) for c in counts),
                      pageBytes=sum(c.get('bytes', 0) for c in counts))
        # Three DXT1 chains per original page, before clean slots, sharing and final compression.
        totals['pageBytes256'] = totals['pages'] * 3 * baked_paint.BYTES_256
    if tiled:
        totals['tiledInstances'] = len(tiled)
        totals['tiledInstanceBytes'] = 1333 * len(tiled)  # EXP-217 Rock Plateaus holder, before package compression
    if starter:
        totals['starter'] = starter
        totals['placements'] += starter['blocks']
        totals['vertices'] += starter['vertices']
        totals['triangles'] += starter['triangles']
        totals['extraVertices'] += starter['vertices'] - 24 * starter['blocks']
        totals['extraTriangles'] += starter['triangles'] - 12 * starter['blocks']
    return dict(surfacePaint=totals)


def forecast_box(store, cache, document, last=None, instance=None):
    """The box of `document` as it is (the module's notes); `instance` the control's data, as forecast's."""
    from projects import ProjectError
    import model_wrecks
    by_asset, broken = {}, []
    for pid, aid, scale, built_broken in placements(document):
        if built_broken:
            broken.append((pid, aid, scale))
        else:
            by_asset.setdefault(aid, []).append((pid, scale, None))
    wrecks, plays = _breaking(store, by_asset)
    for wid, scales in wrecks.items():
        by_asset.setdefault(wid, [])
    # (a placement built broken is a placement of its asset's wreck under the asset's offset, lit as one: its whole
    # model is not built for it and plays nothing, KB-138; nothing where the asset leaves nothing)
    early_missing = []
    for pid, aid, scale in broken:
        got = _broken_wreck(store, aid)
        if got is None:
            early_missing.append(aid)
        elif got:
            by_asset.setdefault(got[0], []).append((pid, scale, got[1]))
    rows, missing, known, left = [], list(early_missing), 0, 0
    map_name = ((document or {}).get('source') or {}).get('map')
    brought = set()
    # (a quick build's placements carry light too, the flat light each takes: counted as the last build made it)
    quick = bool(isinstance(last, dict) and last.get('quick'))
    for aid, placed in sorted(by_asset.items()):
        try:
            if store is None:
                raise ProjectError(404, 'no assets folder', code='missing')
            record, files, digest = store.capture('model', aid)
        except ProjectError:
            missing.append(aid)
            continue
        exports, names, meshes = [], set(), 0
        # (each variant once: its scale and offset; a wreck swapped in by a break is its variant written again with its
        # sections after its whole model's slots, model_breaks.wreck_mesh's `_W<n>`)
        variants = {(scale, model_wrecks.canonical(off) if off else None): (off, None) for _, scale, off in placed}
        for scale, off, first in wrecks.get(aid, {}).get('swaps', ()):
            variants.setdefault((scale, model_wrecks.canonical(off) if off else None, first), (off, first))
        for (scale, *_), (off, first) in sorted(variants.items(), key=lambda kv: json.dumps(kv[0], default=str)):
            made, n = _mesh_exports(record, files['model.glb'], digest, cache, scale, offset=off)
            meshes += n
            exports += [dict(e, name=_swapped(e['name'], first)) for e in made] if first is not None else made
        exports += _texture_exports(record, files['model.glb'], digest, cache)
        exports += _instance_exports(record, digest, instance, files['model.glb'], cache)
        # (a base's master a slot's recipe instance needs, brought into a map that is not URB_Bar: counted once a
        # document, with the first asset that needs it, as if the map held nothing of it)
        if map_name and map_name.lower() != 'urb_bar' and isinstance(instance, ControlData):
            for plan in _plans(record, files['model.glb'], digest, cache):
                if plan['route'] == 'recipe' and plan['base'] not in brought:
                    brought.add(plan['base'])
                    exports += [dict(e, name=e['name']) for e in instance.master_exports(plan['base'], aid)]
        for pid, scale, off in placed:
            light = _last_light(last, pid, aid, digest, scale, off)
            if light is None:
                left += 1
                continue
            known += 1
            exports += light
        exports += _effect_exports(plays.get(aid), map_name, instance)
        unique = []
        for e in exports:
            if e['name'] not in names:
                names.add(e['name'])
                unique.append(e)
        rows.append(_row(aid, unique, name=record.get('name'), placements=len(placed), sizes=len(variants), meshes=meshes,
                         density=float(record['light']['density']),
                         **({'wreckOf': wrecks[aid]['of']} if aid in wrecks else {})))
    # (the materials made from pictures its zones and the slots of the models the Build makes name, each once: those it
    # places whole, their breaks' wrecks and the wrecks of those built broken, never the whole model of one built broken
    # alone, KB-194: material_weight.py)
    import material_weight
    paint = _paint_counts(document)
    pictured, gone = material_weight.rows(store, cache, document, models=sorted(by_asset))
    return _box('forecast', rows + pictured, light=dict(known=known, left=left, **({'quick': True} if quick else {})),
                missing=missing + gone, **paint)


def _swapped(name, first):
    """A swap's mesh export's name: its variant's with `_W<first>` (model_breaks.wreck_mesh), its body setup's after it."""
    tail = '.BodySetup'
    return (name[:-len(tail)] + '_W%d' % first + tail) if name.endswith(tail) else name + '_W%d' % first


def _broken_wreck(store, aid):
    """(wreck id, offset) a placement built broken of the model `aid` is built as (model_breaking.built_broken's rule),
    () where it builds nothing (its asset leaves nothing, or its wreck breaks itself or can't be read: the compile says
    why), or None where the model can't be read (the box's `missing`)."""
    import asset_breaks
    import model_wrecks
    try:
        record = store.load('model', aid) if store is not None else None
    except Exception:       # noqa: BLE001  (a model that can't be read is the box's `missing`)
        record = None
    if record is None:
        return None
    wid = asset_breaks.wreck_of(record) if isinstance(record.get('breaks'), dict) else None
    if not wid:
        return ()
    try:
        wrecord = store.load('model', wid)
    except Exception:       # noqa: BLE001
        return ()
    if isinstance(wrecord.get('breaks'), dict):
        return ()
    return wid, model_wrecks.offset_of(record['breaks'])


def _breaking(store, by_asset):
    """({wreck id: {scales, swaps {(scale, offset, its whole's slots)}, of [model ids]}}, {asset id: [paths it is first
    by id to play]}) of the document's breaking models (their records' `breaks`: asset_breaks.py), the presets those the
    compiler offers."""
    import asset_breaks
    import break_presets
    import model_wrecks
    wrecks, first = {}, {}
    if store is None:
        return wrecks, {}
    for aid, placed in sorted(by_asset.items()):
        try:
            record = store.load('model', aid)
        except Exception:       # noqa: BLE001  (a model that can't be read is the box's `missing`)
            continue
        b = record.get('breaks')
        if not isinstance(b, dict):
            continue
        wid = asset_breaks.wreck_of(record)
        if wid:
            w = wrecks.setdefault(wid, dict(scales=set(), swaps=[], of=[]))
            w['scales'] |= {scale for _, scale, _ in placed}
            off = model_wrecks.offset_of(b)
            for scale in sorted({scale for _, scale, _ in placed}):
                w['swaps'].append((scale, off, len(record.get('slots') or [])))
            w['of'].append(aid)
        effect = b.get('effect') if break_presets.known('effect', b.get('effect')) and break_presets.offered(
            'effect', b.get('effect')) else None
        blast = b.get('blast') if break_presets.known('blast', b.get('blast')) and break_presets.offered(
            'blast', b.get('blast')) else None
        for path in break_presets.assets_of(effect, blast, b.get('burnsFirst') if blast else None):
            first.setdefault(path, aid)
    plays = {}
    for path, aid in first.items():
        plays.setdefault(aid, []).append(path)
    return wrecks, plays


_HOLDS = {}


def _map_holds(instance, map_name):
    """The paths of the map `map_name` of the install the control was read from, or None where it can't be read."""
    if not isinstance(instance, ControlData) or not instance.package or not map_name:
        return None
    key = (str(instance.package), map_name.lower())
    if key not in _HOLDS:
        try:
            import transplant
            from package import Package
            _HOLDS[key] = set(Package(str(transplant.donor_file(Path(instance.package).parent, map_name))).by_name)
        except (OSError, ValueError, KeyError, IndexError):
            _HOLDS[key] = None
    return _HOLDS[key]


def _effect_exports(paths_of, map_name, instance):
    """The `effect` export rows of `paths_of` (an asset's break presets' effects and sounds) a Build brings into the
    map: each one the map, read on the install, lacks (all where it can't be read), at the presets' figures."""
    import break_presets
    holds = _map_holds(instance, map_name) if paths_of else None
    return [dict(kind='effect', name=path, bytes=break_presets.bring_bytes(path) or 0,
                 disk=break_presets.bring_disk(path) or 0, brought=True)
            for path in paths_of or [] if holds is None or path not in holds]


def pictured_zones(manifest):
    """Materials from pictures are assigned to zones, independently of model placements."""
    counts = {}
    for row in (manifest.get('namedMaterials') or {}).get('pictured') or []:
        if isinstance(row, dict):
            aid = row.get('asset')
            counts[aid] = counts.get(aid, 0) + len(row.get('zones') or [])
    return counts


def measured_box(manifest, map_bytes=None, names=None):
    """The box of a built map from its manifest's `assetWeight` (never weighed again), None when it has none.
    `map_bytes`: the built map's file's size, for the share; `names`: {asset id: its name in the library now}, for the
    rows (the manifest keeps ids only)."""
    table = (manifest or {}).get('assetWeight')
    if not isinstance(table, dict) or not isinstance(table.get('assets'), list):
        return None
    models = [r for r in (manifest.get('models') or []) if isinstance(r, dict)]
    rows = []
    zones = pictured_zones(manifest)
    for a in table['assets']:
        mine = [r for r in models if r.get('asset') == a.get('id')]
        exports = [e for e in a.get('exports') or [] if isinstance(e, dict) and e.get('kind') in KINDS]
        rows.append(_row(a.get('id'), exports, kind=a.get('kind', 'model'),
                         placements=len({r.get('placement') or r.get('actor') for r in mine}),
                         sizes=len({_scale(r.get('scale')) for r in mine}) or 1,
                         meshes=sum(1 for e in exports if e['kind'] == 'mesh' and not e.get('collision')),
                         **({'name': names[a.get('id')]} if names and names.get(a.get('id')) else {})))
        if a.get('kind') == 'material':
            if a.get('id') == 'paint' and 'paint' not in zones:
                rows[-1]['paint'] = True  # the writer's generated pages have no library entry
            elif a.get('id') in zones:
                rows[-1]['zones'] = zones[a['id']]
    extra = {}
    if map_bytes:
        extra['map'] = dict(disk=int(map_bytes))
    before = manifest.get('assetWeightBefore')
    if isinstance(before, dict) and isinstance(before.get('disk'), int) and isinstance(before.get('memory'), int):
        extra['since'] = dict(disk=table.get('disk', 0) - before['disk'], memory=table.get('memory', 0) - before['memory'])
    box = _box('measured', rows, **extra)
    # (the table's own totals, which its rows sum to: the measured figures are the Build's)
    box.update(disk=table.get('disk', box['disk']), memory=table.get('memory', box['memory']), quick=bool(manifest.get('quick')))
    return box


def asset_box(store, cache, aid, last=None, instance=None):
    """One asset's weight (its card, the asset view): one placement at its own size, and a placement's light where the
    last Build (`last`) holds one of it the same: {disk, memory, bytes, meshes, light: {disk, memory} or null}."""
    record, files, digest = store.capture('model', aid)
    table, counted = forecast(record, files, digest, cache, instance=instance)
    a = table['assets'][0]
    light = None
    if isinstance(last, dict):
        rows = [r for r in last.get('models') or [] if r.get('asset') == aid and r.get('digest') == digest]
        for t in (last.get('assetWeight') or {}).get('assets') or []:
            if t.get('id') == aid and rows:
                lit = [e for e in t.get('exports') or [] if e.get('kind') == 'light']
                each = len({e.get('placement') for e in lit}) or 1
                if lit:
                    light = dict(disk=sum(e['disk'] for e in lit) // each, memory=sum(e['bytes'] for e in lit) // each,
                                 **({'quick': True} if last.get('quick') else {}))
    disks = {k: sum(e['disk'] for e in a['exports'] if e['kind'] == k) for k in KINDS}
    return dict(version=BOX_VERSION, id=aid, name=record.get('name'), disk=a['disk'], memory=a['memory'], bytes=a['bytes'], disks=disks,
                meshes=counted['meshes'], textures=counted['textures'], instances=counted['instances'],
                density=float(record['light']['density']),
                light=light, limit=WARN_MEMORY)


def names_of(assets, ids):
    """{id: name} of the models `ids` in the user's assets folder `assets` as they are now (those that can be read)."""
    if not assets:
        return {}
    from asset_store import AssetStore
    store, out = AssetStore(Path(assets)), {}
    for aid in ids:
        try:
            out[aid] = store.load('model', aid)['name']
        except Exception:
            pass        # (deleted, damaged or newer: the row keeps its id)
    return out


def last_manifest(output, variant, project_id):
    """The manifest of the project's last package (the builds folder `output`, its variant), or None."""
    if not output or not variant or not project_id:
        return None
    try:
        m = json.loads((Path(output) / variant / 'manifest.json').read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    return m if isinstance(m, dict) and (m.get('project') or {}).get('id') == project_id else None


def map_bytes(folder, variant):
    """The size of a package's built map (<cooked>/<variant>.upk: settings.COOKED), or None."""
    from settings import COOKED
    try:
        return (Path(folder) / COOKED / ('%s.upk' % variant)).stat().st_size
    except (OSError, TypeError):
        return None


def answer(method, parts, query, store, cache, json_body, last_of, instance=lambda: None):
    """(status, body) of the weight routes (`parts` after `assets`), or None for another address:
    GET /assets/models/<id>/weight.json?project=<id> (asset_box), POST /assets/weight {document, project?}
    (forecast_box). `last_of(project id)`: that project's last manifest, or None; `instance()`: the control's data
    (instance_bytes), or None."""
    from projects import ProjectError
    if method == 'GET' and len(parts) == 3 and parts[0] == 'models' and parts[2] == 'weight.json':
        if store is None:
            raise ProjectError(404, 'No assets folder is set.', code='missing', id=parts[1])
        return 200, asset_box(store, cache, parts[1], last_of((query.get('project') or [None])[0]), instance())
    if method == 'POST' and parts == ['weight']:
        body = json_body()
        if not isinstance(body, dict) or not isinstance(body.get('document'), dict):
            raise ProjectError(400, 'Send {document, project?}.')
        return 200, forecast_box(store, cache, body['document'], last_of(body.get('project')), instance())
    return None


__all__ = ['BOX_VERSION', 'WARN_MEMORY', 'answer', 'asset_box', 'forecast', 'forecast_box', 'instance_bytes', 'last_manifest',
           'map_bytes', 'measured_box', 'placements']
