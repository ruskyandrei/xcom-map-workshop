"""What a material made from pictures adds to a map (the asset library plan, 10.8; stage L4a), worked out as
asset_weight.py works out a model's: its textures as the Build writes them (material_pictures.textures, encoded by
material_make, each export's data as material_make.texture_data makes it), counted once a map however many pieces and
slots name it, and one instance a base its uses need (material_recipe.instance_data on a made-up master of the base's
parameters: only its size counts), each weighed by model_weight.weigh's rule (disk: each export compressed alone;
memory: its bytes, every mip held, as a custom texture never streams).

    exports(record, files, cache, bases)   weigh's export rows of the material's textures and its instances on `bases`
    card(record, files, cache)             one material's figures: {disk, memory, textures [{role, size, top, bytes,
                                           disk}], instances, choices {colour|normal|mask: [{size, memory, disk}]}}: what
                                           it adds to a map at its sizes, and what each size of each picture from the
                                           largest it may be built at (`top`) down would cost instead (the figures a
                                           size's choice shows)
    rows(store, cache, document)           asset_weight's box rows of the materials a document names (its zones' and its
                                           models' slots'), kind 'material', and the ids it lacks
"""
import hashlib
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
paths.use('bake', 'upk')

PREFIX = 'XComMapEdGeo.Materials.'
ROLE_KEYS = dict(Diffuse='colour', Normal='normal', Spc_Ems_Mpc_Opc='mask')


class _Names:
    def __init__(self):
        self.names = {}

    def name(self, text):
        return self.names.setdefault(text, len(self.names) + 1)


def _instance(record, base, aid, digest):
    import material_bases
    import material_pictures
    import material_recipe
    b = material_bases.BASES[base]
    named = [(p, 'texture') for p, _ in b['textures']] + [(p, 'scalar') for p in b['scalars']] + \
        [(p, 'vector') for p in b['vectors']]
    facts = dict(path=material_bases.master(base), lighting=hashlib.md5(base.encode()).digest(), textures=b['guids'],
                 phys=0, parameters={p: dict(kind=k, guid=hashlib.md5(p.encode()).digest()) for p, k in named})
    v = material_pictures.values(record, base)
    values = dict(scalars=v['scalars'], textures={p: 1 for p, _ in b['textures']}, vectors=v['vectors'])
    import custom_materials
    return material_recipe.instance_data(_Names(), 0, 1, facts, values, custom_materials.instance_name(aid, digest, base), -1)


def exports(record, files, cache=None, bases=None, digest=None, paint_roles=None):
    """weigh's export rows of the material (the module's notes): [dict(kind, name, role?, bytes, disk)]."""
    import custom_materials
    import material_make
    import material_pictures
    import model_weight
    aid = record['id']
    digest = digest or hashlib.sha256(repr(sorted((record.get('files') or {}).items())).encode()).hexdigest()
    bases = ([material_pictures.MADE_BASE] if paint_roles is not None else
             bases or sorted({b for b, _ in material_pictures.USE_BASES.values()}))
    rows, blobs, seen = [], {}, set()
    g = _Names()
    for base in bases:
        for role, t in material_pictures.textures(record, files, base).items():
            if paint_roles is not None and role not in paint_roles:
                continue
            if t['key'] in seen:
                continue
            seen.add(t['key'])
            mips = material_make.encoded(cache, role, t['key'], t['make'], None, t['alpha'])
            name = PREFIX + custom_materials.texture_name(aid, t['key'], role)
            blobs[name] = material_make.texture_data(g, mips, role, 0, 0)
            rows.append(dict(asset=aid, kind='texture', name=name, role=role, assetKind='material'))
        if paint_roles is not None:
            continue  # Paint binds a shared instance per set of layers, outside ordinary zone instances.
        name = PREFIX + custom_materials.instance_name(aid, digest, base)
        blobs[name] = _instance(record, base, aid, digest)
        rows.append(dict(asset=aid, kind='material', name=name, assetKind='material'))
    table = model_weight.weigh(rows, blobs.get)
    return table['assets'][0]['exports'] if table['assets'] else []


def _texture_bytes(width, height, fmt='PF_DXT1'):
    """A texture's export bytes at a size, its mips as material_make writes them (texture_data on blocks of the right
    length)."""
    import material_make
    block = 8 if fmt == 'PF_DXT1' else 16
    mips, w, h = [], width, height
    while True:
        n = block * max(1, (w + 3) // 4) * max(1, (h + 3) // 4)
        mips.append((max(w, 4), max(h, 4), bytes(n)))
        if w == 1 and h == 1:
            break
        w, h = max(1, w // 2), max(1, h // 2)
    return len(material_make.texture_data(_Names(), mips, 'Diffuse', 0, 0, fmt))


def card(record, files, cache=None, digest=None):
    """One material's figures (the module's notes)."""
    import material_pictures
    import picture_file
    rows = exports(record, files, cache, digest=digest)
    textures = [dict(role=ROLE_KEYS.get(e.get('role'), e.get('role')), bytes=e['bytes'], disk=e['disk']) for e in rows
                if e['kind'] == 'texture']
    sizes = material_pictures.sizes(record, files)
    # (the choices run from the largest its picture may be built at, so a size chosen smaller can be taken up again;
    # a texture made from no picture has its one size)
    tops = material_pictures.tops(record, files)
    for t in textures:
        role = next(r for r, k in ROLE_KEYS.items() if k == t['role'])
        t['size'] = sizes[role]
        t['top'] = tops.get(role, sizes[role])
    choices = {}
    for t in textures:
        ratio = t['disk'] / float(t['bytes']) if t['bytes'] else 1.0
        limit = dict(colour=1024, normal=1024, mask=512)[t['role']]
        out = []
        for size in picture_file.sizes_under(t['top'], limit):
            memory = _texture_bytes(*size)
            out.append(dict(size=size, memory=memory, disk=int(round(memory * ratio))))
        choices[t['role']] = out
    return dict(disk=sum(e['disk'] for e in rows), memory=sum(e['bytes'] for e in rows), textures=textures,
                instances=sum(1 for e in rows if e['kind'] == 'material'), choices=choices,
                words='in a map: about %.2f MB on disk and %.2f MB of memory in the game (its pictures and one '
                      'instance), however many pieces and slots name it' % (
                          sum(e['disk'] for e in rows) / 1048576.0, sum(e['bytes'] for e in rows) / 1048576.0))


def named(document, store=None, extra=(), models=None):
    """{material id: [where]} of the materials from pictures a document names: its made pieces' zones and the slots of
    the models it places and of `extra` models (their wrecks: asset_weight._breaking), read from the store where
    given. `models`: the models the Build makes of the document in place of those it places (asset_weight.forecast_box:
    a placement built broken is its asset's wreck alone, so its whole model's slots name nothing for it, KB-194)."""
    import made_materials
    pieces = list((document or {}).get('added') or []) + list((document or {}).get('pieces') or [])
    zones = [dict(generated=r['generated']) for r in pieces if isinstance(r, dict) and 'generated' in r]
    out = {aid: ['zones'] for aid in made_materials.document_assets(dict(added=zones))}
    for record in pieces:
        for ref in made_materials.paint_sources(record):
            for top in record['surfacePaint']['surfaces']:
                palette = top['palette']
                for layer in palette['layers']:
                    if layer.get('source') is ref:
                        out.setdefault(ref['asset'], []).append('%s %s' % (palette['mode'], layer['id']))
    if store is not None:
        import asset_refs
        seen, ids = set(), []
        for rec in list((document or {}).get('added') or []) + list((document or {}).get('pieces') or []) if models is None else ():
            g = rec.get('generated') if isinstance(rec, dict) else None
            if isinstance(g, dict) and g.get('kind') == 'model' and not asset_refs.model_problem(g):
                ids.append(g['model']['asset'])
        for aid in ids + list(extra) + list(models or ()):
            if aid in seen:
                continue
            seen.add(aid)
            try:
                model = store.load('model', aid)
            except Exception:       # (a missing model is the models' box's to say)
                continue
            for slot in model.get('slots') or []:
                ref = slot.get('material') if isinstance(slot, dict) else None
                if isinstance(ref, dict) and 'asset' in ref:
                    out.setdefault(ref['asset'], []).append('model %s' % aid)
    return out


def rows(store, cache, document, extra=(), models=None):
    """(box rows, missing ids) of the materials a document names (the module's notes); `extra` and `models`, named's."""
    from projects import ProjectError
    out, missing = [], []
    for aid, where in sorted(named(document, store, extra, models).items()):
        try:
            if store is None:
                raise ProjectError(404, 'no assets folder', code='missing')
            record, files, digest = store.capture('material', aid)
        except ProjectError:
            missing.append(aid)
            continue
        paint_roles = None
        if all(key.startswith(('tiled ', 'baked ')) for key in where):
            if not any(key.startswith('tiled ') for key in where):
                # A baked-only source is still required. Its pictures are drawn into pages counted by asset_weight.
                continue
            paint_roles = {'Diffuse'}
            if 'tiled earth' in where or 'tiled leaves' in where:
                paint_roles.add('Normal')
        exp = exports(record, files, cache, digest=digest, paint_roles=paint_roles)
        b = {k: 0 for k in ('mesh', 'material', 'texture', 'light')}
        for e in exp:
            b[e['kind']] += e['bytes']
        out.append(dict(kind='material', id=aid, name=record.get('name'), placements=len(where), sizes=1, meshes=0,
                        disk=sum(e['disk'] for e in exp), memory=sum(e['bytes'] for e in exp), bytes=b))
    return out, missing


__all__ = ['card', 'exports', 'named', 'rows']
