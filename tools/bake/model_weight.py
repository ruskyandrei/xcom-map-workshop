"""What the user's assets add to a built map (the asset library plan, 10.8, its measured side): read from the final
package, compressed, after the Build's last stage, for each asset its exports' bytes by kind, and two totals.

    measure(package, fixture) -> table     `package` the built map (its file), `fixture` the copy tool's manifest (its
                                            nativeCopies `generatedWalls`, `models` and `copies`)
    weigh(rows, data_of) -> table           the same from rows of exports and a reader of their bytes: the forecast's
                                            entry (a later stage weighs what a Build would write with it)
    line(table) -> text                     the build log's one line

The kinds: `mesh` (each distinct mesh of the asset with its body setup: its vertex and index buffers and collision),
`material` (each slot's instance), `texture` (each distinct texture's mips), `light` (each placement's own lightmaps and
shadow map). Counting: a texture shared by slots or assets once (with the asset that wrote it), a mesh once a distinct
variant (an asset placed at two scales is two meshes), light once a placement.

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

WEIGHT_VERSION = 2          # 2: each placement's shadow map and its own texture counted (F-695, KB-114)
BLOCK = 0x20000         # the compressed blocks' unpacked size (the game's packages' and the Build's)
BLOCK_HEADER = 8        # each block's entry in its chunk's table (packed and unpacked sizes)
KINDS = ('mesh', 'material', 'texture', 'light')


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
        a = assets.setdefault(r['asset'], dict(kind='model', id=r['asset'], exports=[],
                                               bytes={k: 0 for k in KINDS}, disk=0, memory=0))
        disk = compressed_alone(data)
        a['exports'].append(dict({k: v for k, v in r.items() if k != 'asset'}, bytes=len(data), disk=disk))
        a['bytes'][r['kind']] += len(data)
        a['disk'] += disk
        a['memory'] += len(data)
    out = sorted(assets.values(), key=lambda a: a['id'])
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
    for t in written.get('textures') or []:
        add(t['asset'], 'texture', 'XComMapEdGeo.Materials.' + t['name'], role=t['role'])
    for i in written.get('instances') or []:
        add(i['asset'], 'material', 'XComMapEdGeo.Materials.' + i['name'])
    for r in walls:
        c = copies.get(r.get('label')) or {}
        for name in sorted((c.get('textures') or {}).values()):
            add(r['asset'], 'light', name, placement=r.get('placement'))
        shadow = (r.get('shadowMap') or {}).get('export') if isinstance(r.get('shadowMap'), dict) else None
        if isinstance(shadow, str):
            add(r['asset'], 'light', shadow, placement=r.get('placement'))
    return rows


def measure(package, fixture):
    """The table (weigh's) of the built map `package` read back (the module's notes)."""
    from package import Package
    q = Package(str(package))
    rows = rows_of(fixture)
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


__all__ = ['BLOCK', 'KINDS', 'WEIGHT_VERSION', 'compressed_alone', 'line', 'measure', 'own_light', 'rows_of',
           'shadow_users', 'weigh']
