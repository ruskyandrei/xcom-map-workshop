"""What the editor's page reads of the user's materials made from pictures (the asset library plan, 8.5 and 10.7; stage
L4a): their listing, one material's page record, and the zones' answer's capture of them, each made from the store's
checked files, its textures written into the cache as the DDS files around the exact mip blocks the Build writes
(material_make.encoded's cache, asset_page's page DDS) and served from there (/cache-assets/textures/<key>.dds), never
from the assets folder.

    GET /assets/materials.json (?q=words)   {version, materials: [row]}: each material's name, tags, revision, digest,
                                            its pictures' sides, and its record's address
    GET /assets/materials/<id>.json         one material's page record (below)
    GET /assets/materials/<id>/sample.png   its colour picture as the Build makes it, at its first mip's size (a
                                            swatch for a card)

The record (research/editor-contracts.md section 27g):

    {version, kind: 'material', id, name, tags, revision, savedAt, digest, fields {pictures, normal, repeat, mapping,
     surface, sizes, values}, pictures {role: {file, kind, width, height, alpha}}, built {Diffuse|Normal|Spc_Ems_Mpc_Opc:
     [w, h]}, uses [{use, base, route, phys, works, words}], mapping (the surface a zone takes by default), material
     (its page material's id), materials {id: the page's material record}, textures {id: {url, container 'dds', format,
     srgb, role, side}}, weight (material_weight.card), approximation (words, or null)}

The page material is the Build's instance of the material on its made pieces' base (PROP_Objects by the recipe, its
values material_pictures.values'), drawn by the control's program (asset_page.slot_material, control_material) with
the material's own textures: the Game look draws what the Build writes. Where the control can't be read, a plain
record of its colour texture, labelled in `approximation`.

    Live(store)                     a material's capture by id as the zones' answer asks it (custom_zones.Captured's
                                    form), read from the store as it is now
    answer(parts, query, store, cache, control)   (status, body) of a GET above, or None for another address
"""
import io
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
paths.use('bake')
import material_make  # noqa: E402
import material_pictures  # noqa: E402
from projects import ProjectError  # noqa: E402

PAGE_VERSION = 1
PLAN = dict(base=material_pictures.MADE_BASE, route='recipe', draws='opaque', cutoff=None, backs=False)


def _ids(textures):
    return {role: 'asset:' + t['key'][:24] for role, t in textures.items()}


def material_id(aid, digest):
    """The page material's id of a material at a digest (the zones' answer's slots name it so)."""
    return 'asset:%s:material:%s' % (aid, digest[:16])


def _dds(cache, role, t):
    """The texture's page DDS, made where it is missing (asset_page's form)."""
    import asset_page
    from texture import dds_header
    path = asset_page._texture_path(cache, t['key'])
    if not path.is_file():
        mips = material_make.encoded(cache, role, t['key'], t['make'], None, t['alpha'])
        asset_page._write(path, dds_header(mips[0][0], mips[0][1], t['format'][3:], len(mips[0][2]), len(mips))
                          + b''.join(b for _, _, b in mips))
    return path


def _captured(store, aid):
    if store is None:
        raise ProjectError(404, 'No assets folder is set.', code='missing', id=aid)
    return store.capture('material', aid)


def record(store, cache, aid, control=None):
    """One material's page record (the module's notes)."""
    rec, files, digest = _captured(store, aid)
    return page_record(rec, files, digest, aid, cache, control)


def page_record(rec, files, digest, aid, cache, control=None):
    """The page record of a material's record and its files at its content digest (the module's notes): a saved one's
    (record), or a draft's the material view draws before it is saved (material_writes.draft)."""
    import asset_page
    import material_assets
    made = material_pictures.textures(rec, files, PLAN['base'])
    textures = {}
    for role, t in made.items():
        if cache is not None:
            _dds(cache, role, t)
        textures['asset:' + t['key'][:24]] = dict(url='%s%s/%s.dds' % (asset_page.URL, asset_page.TEXTURES, t['key']),
                                                   container='dds', format=t['format'], role=role,
                                                   side=max(t['width'], t['height']), size=[t['width'], t['height']],
                                                   srgb=material_make.ROLE_PROPERTIES[role]['srgb'])
    ids = _ids(made)
    values = material_pictures.values(rec, PLAN['base'])
    glow = values['scalars'].get('EmsValue', 0.0)
    mid = material_id(aid, digest)
    approximation = None
    base, why = control() if control else (None, 'the game install is not set')
    if base is not None:
        page = asset_page.slot_material(base, ids, rec['name'], textures, glow, PLAN, values)
    else:
        page = asset_page.plain_material(ids, rec['name'], glow, PLAN)
        approximation = ('Drawn in a plain material (its colour texture, lit by the view\'s lights): the game\'s shader '
                         'could not be read here (%s). The Build draws it in the game\'s.' % why)
    facts = material_assets.facts(rec, files) if cache is None else _facts(rec, files, cache, digest)
    for p in facts['pictures'].values():       # (its SHA-256: a saved one's picture is read by it, asset_offers.file_of)
        p['sha256'] = ((rec.get('files') or {}).get(p['file']) or {}).get('sha256')
    return dict(version=PAGE_VERSION, kind='material', id=aid, name=rec['name'], tags=rec.get('tags', []),
                revision=rec['revision'], savedAt=rec.get('savedAt'), digest=digest,
                fields={k: rec[k] for k in ('pictures', 'normal', 'repeat', 'mapping', 'surface', 'sizes', 'values',
                                            'roughness') if k in rec},
                pictures=facts['pictures'], built=facts['built'], uses=facts['uses'], weight=facts['weight'],
                mapping=material_pictures.mapping(rec), material=mid, materials={mid: page}, textures=textures,
                approximation=approximation, origin=rec.get('origin'), licence=rec.get('licence'),
                credits=rec.get('credits'),
                # (the surfaces it may be and each one's physical material: the material view's choice, stage L4b)
                surfaces=dict(material_pictures.SURFACES))


def _facts(rec, files, cache, digest):
    import material_weight
    import picture_file
    pictures = {}
    for role, name in (rec.get('pictures') or {}).items():
        f = picture_file.header(files[name])
        pictures[role] = dict(file=name, kind=f['kind'], width=f['width'], height=f['height'], alpha=f['alpha'])
    return dict(pictures=pictures, built=material_pictures.sizes(rec, files), uses=material_pictures.uses(rec),
                weight=material_weight.card(rec, files, cache, digest))


def listing(store, cache, words=()):
    """Every material of the store (its words matched as AssetStore.list matches them)."""
    if store is None:
        return dict(version=PAGE_VERSION, materials=[], folder=False)
    rows = store.list('material', words)
    starred = set(store.favourites())
    out = []
    for r in rows:
        row = {k: r.get(k) for k in ('id', 'name', 'tags', 'revision', 'savedAt', 'state', 'error', 'schemaVersion')
               if k in r}
        row['record'] = '/assets/materials/%s.json' % r['id']
        row['sample'] = '/assets/materials/%s/sample.png' % r['id']
        if 'material/' + r['id'] in starred:
            row['favourite'] = True
        if r.get('state') == 'ok':
            # (what its card says before its record is read: its pictures' roles, repeat, how it repeats, its surface
            # and the sizes chosen; read from its record alone, its pictures unread: stage L4b)
            try:
                rec = store.load('material', r['id'])
                row['facts'] = dict(pictures=sorted(rec.get('pictures') or {}), repeat=rec.get('repeat'),
                                    mapping=rec.get('mapping'), surface=rec.get('surface'), sizes=rec.get('sizes') or {})
            except ProjectError:
                pass
        out.append(row)
    return dict(version=PAGE_VERSION, materials=out, folder=store.root.is_dir(), deleted=len(store.deleted('material')))


def sample(store, cache, aid):
    """Its colour texture's first mip as a PNG (the Build's Diffuse, decoded from its blocks)."""
    import dxt1
    from PIL import Image
    import numpy as np
    rec, files, digest = _captured(store, aid)
    t = material_pictures.textures(rec, files, PLAN['base'])['Diffuse']
    w, h, blocks = material_make.encoded(cache, 'Diffuse', t['key'], t['make'], None, None)[0]
    rgb = dxt1.decode_image(blocks, w, h)
    out = io.BytesIO()
    Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype('uint8'), 'RGB').save(out, 'PNG')
    return out.getvalue()


class Live:
    """A material's capture by id from the store as it is now (custom_zones.Captured's answers), for the page's
    zones' answer (POST /materials/zones.json)."""

    def __init__(self, store):
        self.store = store

    def __call__(self, aid):
        if self.store is None:
            return dict(state='missing', reason='no assets folder is set')
        try:
            rec, files, digest = self.store.capture('material', aid)
        except ProjectError as error:
            return dict(state=error.extra.get('code') or 'unreadable', reason=error.message)
        return dict(state='ok', record=rec, digest=digest, revision=rec['revision'])


class File(bytes):
    """A PNG answer."""


def answer(parts, query, store, cache, control=None):
    """(status, body) of a GET above (`parts` after /assets/), or None for another address."""
    if parts == ['materials.json']:
        words = [w for w in ' '.join(query.get('q', [])).split() if w]
        return 200, listing(store, cache, words)
    if len(parts) == 2 and parts[0] == 'materials' and parts[1].endswith('.json'):
        return 200, record(store, cache, parts[1][:-5], control)
    if len(parts) == 3 and parts[0] == 'materials' and parts[2] == 'sample.png':
        return 200, File(sample(store, cache, parts[1]))
    return None


__all__ = ['File', 'Live', 'PAGE_VERSION', 'answer', 'listing', 'material_id', 'page_record', 'record', 'sample']
