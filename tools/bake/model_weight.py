"""What the user's assets add to a built map (the asset library plan, 10.8, its measured side): read from the final
package, compressed, after the Build's last stage, for each asset its exports' bytes by kind, and two totals.

    measure(package, fixture, source, brought) -> table
                                            `package` the built map (its file), `fixture` the copy tool's manifest (its
                                            nativeCopies `generatedWalls`, `models` and `copies`), `source` the map it
                                            was built from (None: no master counted as brought), `brought` the
                                            transplant's `breakAssets` rows (the effects and sounds it brought for
                                            breaking models, with the paths of what each brought; None: none)
    master_rows(q, path, holder) -> [name]  what bringing the master Material `path` of the package `q` adds to a map
                                            that holds the paths `holder` (None: nothing of it): the master, its
                                            subobjects (expressions), the textures they name and its physical
                                            material, each the map lacks
    weigh(rows, data_of) -> table           the same from rows of exports and a reader of their bytes: the forecast's
                                            entry (a later stage weighs what a Build would write with it)
    line(table) -> text                     the build log's one line

The kinds: `mesh` (each distinct mesh of the asset with its body setup: its vertex and index buffers and collision; a
breaking model's wreck is a mesh of the wreck's asset, its pictures and instances the wreck's as any model's),
`material` (each slot's instance, and a base's master the Build brought into a map that lacked it for a slot written by
the recipe: material_bases.needs), `texture` (each distinct texture's mips, DXT1 or DXT5), `light` (each placement's own
lightmaps and shadow map, and a wreck's own shadow map where it is lit), `effect` (the effects and sounds a breaking
model plays that the Build brought into a map lacking them: break_presets.py). Counting: a texture shared by slots or
assets once (with the asset that wrote it), a mesh once a distinct variant (an asset placed at two scales is two
meshes; a slot's backs are triangles of it), a master once a map (with the first asset that needs it), an effect or
sound once a map (with the first asset by id that plays it), light once a placement.

    disk     the asset's exports compressed alone by the Build's compressor (lzo1x in BLOCK blocks, as
             package_edit.compress_written stores a map's): what the asset adds to the file, near enough
    memory   what the game holds while the map is loaded: every mip of every custom texture (they never stream:
             NeverStream, material_make), the meshes' buffers and collision, the instances and the placements' light;
             each export's bytes as the package keeps them
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'upk'))
import lzo1x  # noqa: E402

WEIGHT_VERSION = 5          # 2: each placement's shadow map and its own texture counted (F-695, KB-114); 3: a brought
                            # base master counted (L1d); 4: a wreck's mesh and the brought effects and sounds (B1);
                            # 5: the materials made from pictures, each its own row (L4a)
BLOCK = 0x20000         # the compressed blocks' unpacked size (the game's packages' and the Build's)
BLOCK_HEADER = 8        # each block's entry in its chunk's table (packed and unpacked sizes)
KINDS = ('mesh', 'material', 'texture', 'light', 'effect')


def compressed_alone(data):
    """The bytes of `data` compressed alone as the Build stores a block (the smaller of lzo1x's and its own)."""
    out = 0
    for at in range(0, len(data), BLOCK):
        part = bytes(data[at:at + BLOCK])
        out += min(len(lzo1x.compress(part)), len(part)) + BLOCK_HEADER
    return out


def weigh(rows, data_of):
    """The table of `rows` ([dict(asset, kind, name, placement?, role?)], each export once) with `data_of(name)` its
    bytes (None for one the package lacks: counted nothing, listed in `missing`)."""
    assets, missing = {}, []
    for r in rows:
        data = data_of(r['name'])
        if data is None:
            missing.append(r['name'])
            continue
        # (an asset's row by its kind: a model, or a material made from pictures, `assetKind`)
        a = assets.setdefault((r.get('assetKind', 'model'), r['asset']), dict(
            kind=r.get('assetKind', 'model'), id=r['asset'], exports=[], bytes={k: 0 for k in KINDS}, disk=0, memory=0))
        disk = compressed_alone(data)
        a['exports'].append(dict({k: v for k, v in r.items() if k not in ('asset', 'assetKind')}, bytes=len(data),
                                 disk=disk))
        a['bytes'][r['kind']] += len(data)
        a['disk'] += disk
        a['memory'] += len(data)
    out = sorted(assets.values(), key=lambda a: (a['id'], a['kind']))
    return dict(version=WEIGHT_VERSION, assets=out, disk=sum(a['disk'] for a in out),
                memory=sum(a['memory'] for a in out), **({'missing': missing} if missing else {}))


def rows_of(fixture):
    """The rows weigh() takes, from the copy tool's manifest (the module's notes): each export once."""
    nc = (fixture or {}).get('nativeCopies') or {}
    walls = [r for r in nc.get('generatedWalls') or [] if r.get('kind') == 'model']
    written = nc.get('models') or {}
    copies = {c.get('label'): c for c in nc.get('copies') or []}
    rows, seen = [], set()

    def add(asset, kind, name, **extra):
        if name and name not in seen:
            seen.add(name)
            rows.append(dict(asset=asset, kind=kind, name=name, **extra))
    for r in walls:
        add(r['asset'], 'mesh', r.get('mesh'))
    for r in walls:
        # (a breaking model's wreck: its asset's mesh, once a variant however many placements leave it)
        w = (r.get('breaks') or {}).get('wreck') if isinstance(r.get('breaks'), dict) else None
        if isinstance(w, dict) and w.get('name'):
            add(w['asset'], 'mesh', 'XComMapEdGeo.' + w['name'], wreckOf=r['asset'])
    for t in written.get('textures') or []:
        add(t['asset'], 'texture', 'XComMapEdGeo.Materials.' + t['name'], role=t['role'])
    for i in written.get('instances') or []:
        add(i['asset'], 'material', 'XComMapEdGeo.Materials.' + i['name'])
    # (the materials made from pictures: their textures and instances, each counted once, with the material)
    custom = nc.get('customMaterials') or {}
    for t in custom.get('textures') or []:
        add(t['asset'], 'texture', 'XComMapEdGeo.Materials.' + t['name'], role=t['role'], assetKind='material')
    for i in custom.get('instances') or []:
        add(i['asset'], 'material', 'XComMapEdGeo.Materials.' + i['name'], assetKind='material')
    for r in walls:
        c = copies.get(r.get('label')) or {}
        for name in sorted((c.get('textures') or {}).values()):
            add(r['asset'], 'light', name, placement=r.get('placement'))
        shadow = (r.get('shadowMap') or {}).get('export') if isinstance(r.get('shadowMap'), dict) else None
        if isinstance(shadow, str):
            add(r['asset'], 'light', shadow, placement=r.get('placement'))
    return rows


def master_rows(q, path, holder=None):
    """The names of what bringing the master `path` of `q` adds (the module's notes), [] where `holder` holds it."""
    holder = set() if holder is None else holder
    index = q.by_name.get(path)
    if not index or path in holder:
        return []
    out = [path]
    parents = {}
    for i, e in enumerate(q.exports, 1):
        parents[i] = e['outer']
    under = []
    for i in parents:
        o, seen = parents[i], 0
        while o > 0 and seen < 64:
            if o == index:
                under.append(i)
                break
            o, seen = parents.get(o, 0), seen + 1
    out += [q.name(i) for i in under]
    for i in under:
        t = q.own(i, 'Texture')
        if isinstance(t, int) and t > 0:
            out.append(q.name(t))
    phys = q.own(index, 'PhysMaterial')
    if isinstance(phys, int) and phys > 0:
        out.append(q.name(phys))
    return [n for n in dict.fromkeys(out) if n not in holder]


def effect_rows(fixture, brought):
    """The `effect` rows of what the transplant brought for breaking models (its `breakAssets` rows with `names`), each
    with the first asset by id whose placement plays it (the walls' `breaks.plays`)."""
    walls = [r for r in ((fixture or {}).get('nativeCopies') or {}).get('generatedWalls') or []
             if r.get('kind') == 'model' and isinstance(r.get('breaks'), dict)]
    rows = []
    for b in brought or []:
        users = sorted(r['asset'] for r in walls if b.get('path') in (r['breaks'].get('plays') or []))
        if users and not b.get('already'):
            rows += [dict(asset=users[0], kind='effect', name=n, brought=True, plays=b['path']) for n in b.get('names') or []]
    return rows


def measure(package, fixture, source=None, brought=None):
    """The table (weigh's) of the built map `package` read back (the module's notes)."""
    from package import Package
    q = Package(str(package))
    rows = rows_of(fixture)
    have = {r['name'] for r in rows}
    rows += [r for r in effect_rows(fixture, brought) if r['name'] not in have and not have.add(r['name'])]
    if source is not None:
        # (each base master a recipe's instance names that the map it was built from lacked: brought by the staging)
        import material_bases
        holder = set(Package(str(source)).by_name)
        nc = (fixture or {}).get('nativeCopies') or {}
        written = nc.get('models') or {}
        custom = [dict(i, assetKind='material') for i in (nc.get('customMaterials') or {}).get('instances') or []]
        for i in (written.get('instances') or []) + custom:
            if i.get('route') != 'recipe':
                continue
            for name in master_rows(q, material_bases.master(i['base']), holder):
                if name not in {x['name'] for x in rows}:
                    rows.append(dict(asset=i['asset'], kind='material', name=name, brought=True,
                                     **({'assetKind': 'material'} if i.get('assetKind') else {})))
    # (each mesh's body setup, its collision, with its mesh)
    for r in list(rows):
        if r['kind'] == 'mesh':
            index = q.by_name.get(r['name'])
            body = q.own(index, 'BodySetup') if index else None
            if body:
                rows.append(dict(asset=r['asset'], kind='mesh', name=q.name(body), collision=True))

    # (each placement's own light: its component's lightmap textures and its shadow maps with their textures, read
    # from the component as the relight left it; a quick build's even light is two small textures of its own and its
    # donor's shadow map, whose texture the map's other pieces share)
    users = shadow_users(q)
    for r in [w for w in (fixture.get('nativeCopies') or {}).get('generatedWalls') or [] if w.get('kind') == 'model']:
        actor = q.by_name.get('TheWorld.PersistentLevel.' + str(r.get('copy')))
        comp = q.own(actor, 'StaticMeshComponent') if actor else None
        if not comp:
            continue
        for name in own_light(q, comp, users):
            if name not in {x['name'] for x in rows}:
                rows.append(dict(asset=r['asset'], kind='light', name=name, placement=r.get('placement')))
        # (a lit wreck's own shadow map, in its destroyed record: model_breaks' wreck light)
        shadow = ((r.get('breaks') or {}).get('record') or {}).get('shadowMap')
        if isinstance(shadow, int) and shadow > 0:
            tex = q.own(shadow, 'Texture') if shadow <= len(q.exports) else None
            for name in [q.name(shadow)] + ([q.name(tex)] if tex and tex > 0 and len(users.get(tex, [shadow])) <= 1 else []):
                if name not in {x['name'] for x in rows}:
                    rows.append(dict(asset=r['asset'], kind='light', name=name, placement=r.get('placement'), wreck=True))

    def data_of(name):
        index = q.by_name.get(name)
        if not index:
            return None
        e = q.exports[index - 1]
        return q.data[e['off']:e['off'] + e['size']]
    return weigh(rows, data_of)


def shadow_users(q):
    """{texture export: [shadow map exports]} of the package's ShadowMap2D objects: which share a texture."""
    out = {}
    for i, e in enumerate(q.exports, 1):
        if q.cls(i) == 'ShadowMap2D':
            out.setdefault(q.own(i, 'Texture') or 0, []).append(i)
    return out


def own_light(q, comp, users=None):
    """The names of the exports of a mesh component's own light in the package `q`: its LOD 0 lightmap's textures
    (lightmap_fields) and each shadow map its LOD 0 lists (F-695: a static mesh component keeps its shadow maps in its
    detail levels' light data, not in a ShadowMaps property), with the shadow map's texture where no other shadow map
    shares it (`users`, shadow_users'; a relit placement's is its own, 256 by 1,024 and 341 KB for EXP-192's, where a
    quick build's keeps its donor's, a texture of the map's that 86 pieces share, which the placement adds nothing
    to). The component's own `ShadowMaps` property, where one saves one, is read too."""
    import lightmap_fields
    out = []
    try:
        lods = lightmap_fields.component_fields(q, comp)['lods']
    except (ValueError, KeyError, IndexError):
        lods = []
    for s in ((lods[0].get('lightmap') or {}).get('slots') or []) if lods else []:
        if s.get('index', 0) > 0:
            out.append(q.name(s['index']))
    listed = list(lods[0].get('shadowMaps') or []) if lods else []
    if q.effective(comp, 'ShadowMaps'):
        listed += q.refs(q.effective(comp, 'ShadowMaps'))
    users = shadow_users(q) if users is None else users
    for sm in listed:
        if sm > 0:
            out.append(q.name(sm))
            tex = q.own(sm, 'Texture')
            if tex and tex > 0 and len(users.get(tex, [sm])) <= 1:
                out.append(q.name(tex))
    return list(dict.fromkeys(out))


def line(table):
    """The build log's line: each asset's disk and memory, and the totals."""
    def mb(n):
        return '%.2f MB' % (n / 1048576)
    if not table or not table.get('assets'):
        return ''
    each = '; '.join('%s %s: %s on disk, %s in memory' % (a['kind'], a['id'], mb(a['disk']), mb(a['memory']))
                     for a in table['assets'])
    return 'assets weigh %s on disk and %s in the game\'s memory (%s)' % (mb(table['disk']), mb(table['memory']), each)


__all__ = ['BLOCK', 'KINDS', 'WEIGHT_VERSION', 'compressed_alone', 'line', 'master_rows', 'measure', 'own_light',
           'rows_of', 'shadow_users', 'weigh']
