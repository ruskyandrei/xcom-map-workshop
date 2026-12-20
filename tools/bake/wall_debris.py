"""Brick decoration for made masonry walls (F-231, F-851, F-859).

The wall itself only names the meshes. XComDestructionInstData on the level volume maps a wall
to its toggleable chunk and debris components. Their instances use the made wall's fragment
indices and world axes, with translations relative to the volume. A copied donor's positions,
shadow maps and per-instance lighting would all be wrong here.
"""
import struct

import numpy as np


DECO = 'XComFracDecoComponent'
DEBRIS = 'XComFracDebrisComponent'
DRAWN = 0x800000
CHUNK = 'BrickPile.Meshes.destBrickChunk_HD'
PILE = 'BrickPile.Meshes.BrickPile_C'
MATERIALS = {DECO: 'GEN_MaterialParents.Destruction.Building_Fracturable_DecoMesh',
             DEBRIS: 'BrickPile.Materials.BrickPile_C'}


def brick_wall(p, actor):
    return (p.cls(actor) == 'XComDecoFracLevelActor' and
            p.effective(actor, 'ImpactMaterialType') == 'MaterialType_Masonry' and
            p.name(p.effective(actor, 'm_DecoMesh', 0)) == CHUNK and p.effective(actor, 'bEnableDecoMeshes', True))


def material_roots(donor, copies, dest):
    """The mesh assets come with the donor actor. Their materials belong to the volume's
    decoration components, which a transplanted actor never brings along."""
    p = donor.p
    if not any((c.get('generated') or {}).get('kind') == 'fracWall' and
               brick_wall(p, p.by_name['TheWorld.PersistentLevel.' + c['actor']]) for c in copies):
        return []
    return [p.by_name[path] for path in MATERIALS.values()
            if path in p.by_name and donor.key(p.by_name[path]) not in dest.assets]


def layout(fragments, neighbours, matrix, to_volume, gone=(), columns=(), body=None, chunk_extent=None):
    """Two lists of (index with flags, local instance transform). Chunks index fragments.
    Piles index the actor's columns, including any below-ground columns in the numbering."""
    chunks, piles = [], []
    into_volume = (to_volume @ matrix).T
    hidden = set(gone)
    body = body or {}
    ground = min(f['box'][4] for f in fragments)
    ceiling = max(f['box'][5] for f in fragments) - body.get('cap', {}).get('height', 0)
    if ceiling - ground < 24:
        return [], []       # a separate cap or narrow trim cannot carry a full brick pile
    base = 0 if -24 <= ground <= 0 else ground  # donor skirts extend below the wall's pivot
    for i, frag in enumerate(fragments):
        if frag.get('post'):
            continue
        x0, x1, y0, y1, z0, z1 = frag['box']
        z1 = min(z1, ceiling)
        y0, y1 = max(y0, body.get('y0', y0)), min(y1, body.get('y1', y1))
        if min(x1 - x0, z1 - z0) < 10 or y1 <= y0:
            continue
        x, y, z = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
        # The chunk's third axis runs across the thickness, the first two along the broken face.
        # Vary their turn by fragment, independently of the order walls are made in.
        angle = i * 2.399963229728653
        c, s = np.cos(angle), np.sin(angle)
        chunk = np.eye(4)
        # The brick mesh spans roughly 68 by 78 by 15 units. As on a stock wall, let the jagged
        # outline reach just past the edge of its fragment when the next one disappears.
        chunk[:3, :3] = np.array([[c, 0, s], [s, 0, -c], [0, 1, 0]]) * np.minimum(
            [2.1, 1.8, 2.0], [(x1 - x0) / 56, (y1 - y0) / 18, (z1 - z0) / 64])
        if chunk_extent is not None:
            # Keep the jagged edge in the gap. At an intact end slide it inward before
            # shrinking it, so an end fragment still shows brick on the broken side.
            half = np.abs(chunk[:3, :3]).T @ chunk_extent
            left, right = body.get('lean') or (0, 0)
            lo = body.get('x0', x0) + max(left * y0, left * y1)
            hi = body.get('x1', x1) + min(right * y0, right * y1)
            if hi - lo <= 1:
                continue
            limits = [(hi - lo - 1) / 2, (y1 - y0) * 0.49, min(ceiling - z, z - ground) - 0.5]
            scale = np.minimum(1, limits / np.maximum(half, 1e-8))
            chunk[:3, :3] *= scale
            reach = half[0] * scale[0] + 0.5
            x = min(max(x, lo + reach), hi - reach)
        chunk[3, :3] = (x, y, z)
        visible = i not in hidden and any(j in hidden for j in neighbours[i])
        chunks.append((i | (DRAWN if visible else 0), chunk @ into_volume))
    # A pile sits at the horizontal centre of the column that can expose it (the Bar's crown
    # wall uses 0, 3, 6 ... on its three-storey grid). Keep it on the floor, not on a lintel.
    z = matrix[2, 3] + base + 3.8
    for i, col in enumerate(columns):
        x0, x1, y0, y1, z0, z1 = col['box']
        if i > 65535 or matrix[2, 2] < 0.99999 or not z0 <= z < z1:
            continue
        if not any(fragments[k]['box'][4] <= base + 1e-5 for k, _ in col['frags']):
            continue
        angle = i * 2.399963229728653
        c, s = np.cos(angle), np.sin(angle)
        pile = np.eye(4)
        pile[:2, :2] = [[c, s], [-s, c]]
        pile[3, :3] = ((x0 + x1) / 2, (y0 + y1) / 2, z)
        piles.append((i, pile @ to_volume.T))
    return chunks, piles


def tables(raw, start):
    """Two multimaps (actor, component), then (actor, fragment, single debris component).
    Keep the last table verbatim. Refuse to write over an unknown layout."""
    at, rows = start, []
    for size in (8, 8, 12):
        if at + 4 > len(raw):
            return None
        n = struct.unpack_from('<i', raw, at)[0]
        end = at + 4 + size * n
        if n < 0 or end > len(raw):
            return None
        rows.append(raw[at + 4:end])
        at = end
    return rows if at == len(raw) else None


def component(g, p, volume, cls, actor, mesh_component, join, visible, rows):
    """A clean instanced component using the map's mesh and material. No baked donor data."""
    from frac_walls import _tag, _none

    def prop(name, kind, value):
        return _tag(g, name, kind, len(value)) + value

    def integer(name, kind, value):
        return prop(name, kind, struct.pack('<i', value))

    mesh = p.by_name[CHUNK if cls == DECO else PILE]
    bits = struct.pack('<i', len(rows)) + b''.join(struct.pack('<i', b) for b, _ in rows)
    data = (struct.pack('<ii', 0, g.next_net_index(volume))
            + integer('m_DecoFracParent', 'ObjectProperty', actor)
            + integer('m_FracturedStaticMeshComponent', 'ObjectProperty', mesh_component)
            + integer('nCachedFragmentsVisible', 'IntProperty', visible)
            + prop('PerInstanceBitfield', 'ArrayProperty', bits)
            + integer('ComponentJoinKey', 'IntProperty', join)
            + integer('StaticMesh', 'ObjectProperty', mesh)
            + prop('Materials', 'ArrayProperty', struct.pack('<ii', 1, p.by_name[MATERIALS[cls]])))
    data += _tag(g, 'bCastStaticShadow', 'BoolProperty', 0) + b'\0' + _none(g)
    # One LOD and two empty swap LODs, then two null swap meshes (native_fields.mesh_lods).
    data += struct.pack('<i', 1) + bytes(17 * 3 + 8)
    data += struct.pack('<ii', 80, len(rows))
    data += b''.join(struct.pack('<20f', *m.ravel(), 0, 0, 0, 0) for _, m in rows)
    kind = g.add_import('Core', 'Class', p.by_name['XComGame'], cls)
    return g.new_export(kind, volume, cls, data, flags=0x7000000000000)


class Decorations:
    """Collect new entries across the build and extend the volume's tables once."""
    def __init__(self, g, p, walker):
        import native_copy
        self.g, self.p = g, p
        self.volume = None
        self.chunk_extent = None
        self.added = [[], []]
        if any(name not in p.by_name for name in ('XComGame', CHUNK, MATERIALS[DECO])):
            return
        for v, name in enumerate(p.paths, 1):
            if not name.startswith('TheWorld.PersistentLevel.XComLevelVolume_') or p.cls(v) != 'XComLevelVolume':
                continue
            index = p.effective(v, 'DestructionData', 0)
            if index <= 0 or p.cls(index) != 'XComDestructionInstData':
                continue
            e = p.exports[index - 1]
            raw = g.export_data(index)
            begin = p.native(index).pos - e['off']
            field = native_copy.find_prop(walker, raw, 4, begin, 'MaxJoinKey[0]')
            tab = tables(raw, begin)
            if tab is None or (field is None and any(tab)):
                continue
            self.index, self.prefix, self.rows = index, bytearray(raw[:begin]), tab
            if field is None:
                # With no decorated walls the game omits even the counter.
                from frac_walls import _tag, _none
                self.prefix[-8:] = _tag(g, 'MaxJoinKey', 'IntProperty', 4) + bytes(4) + _none(g)
                self.key_at = len(self.prefix) - 12
            else:
                self.key_at = field[2]
            self.key = struct.unpack_from('<i', self.prefix, self.key_at)[0]
            # A New map resizes its level volume. Instances inherit the entire transform, including
            # the nonuniform grid scale. Merely subtracting its location floats chunks off the wall.
            from export_math import transform
            scale = [a * p.effective(v, 'DrawScale', 1) for a in p.effective(v, 'DrawScale3D', [1, 1, 1])]
            if not all(np.isfinite(s) and abs(s) > 1e-8 for s in scale):
                return
            self.to_volume = np.linalg.inv(transform(p.effective(v, 'Location', [0, 0, 0]),
                                                      p.effective(v, 'Rotation', [0, 0, 0]), scale))
            self.volume = v
            break

    def wall(self, original, actor, mesh_component, out, matrix, gone, columns, body):
        p = self.p
        if not self.volume or not brick_wall(p, original) or len(out['fragments']) > 65536:
            return {}
        neighbours = [f['neighbours'] for f in out['mesh']['fractured']['fragments']]
        if self.chunk_extent is None:
            import gen_mesh
            positions = gen_mesh.read(p, p.by_name[CHUNK])['lods'][0]['positions']
            self.chunk_extent = np.max(np.abs(positions), axis=0)
        chunks, piles = layout(out['fragments'], neighbours, matrix, self.to_volume, gone, columns,
                               body, self.chunk_extent)
        if not chunks:
            return {}
        self.key += 1
        if PILE not in p.by_name or p.name(p.effective(original, 'm_DebrisWholeMesh', 0)) != PILE:
            piles = []
        counts = {}
        for additions, cls, rows in zip(self.added, (DECO, DEBRIS), (chunks, piles)):
            if MATERIALS[cls] not in p.by_name or not rows:
                continue
            new = component(self.g, p, self.volume, cls, actor, mesh_component, self.key, len(neighbours) - len(gone), rows)
            additions.append(struct.pack('<ii', actor, new))
            counts['brickChunks' if cls == DECO else 'rubblePiles'] = len(rows)
        return counts

    def finish(self):
        if not self.added[0]:
            return
        struct.pack_into('<i', self.prefix, self.key_at, self.key)
        for row, more, width in zip(self.rows, [*self.added, []], (8, 8, 12)):
            self.prefix += struct.pack('<i', len(row) // width + len(more)) + row + b''.join(more)
        self.g.relocate(self.index, self.prefix)
