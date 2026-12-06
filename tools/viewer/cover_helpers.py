"""Long War's hidden cover blocks (KNOWN-BUGS.md KB-39, findings register F-265): the hidden actors on CoverPatch box
meshes in the patch levels a map streams, each with the map's own pieces it stands in.

Long War's patch levels (patch_bar on URB_Bar) put hidden actors on CoverPatch meshes where some of the map's pieces
stand: a 2 by 2 block of high cover on each of the Bar's dumpsters, blocks a tile across filling its moving vans. Their
cover reaches the battle through the patch level's own rebuild volumes, which the battle reworks at its start (each
block lies inside one of its level's, read as the battle reads them: centre and radius, F-150), not through the base
map's baked tiles. A piece deleted or moved leaves its block behind, giving cover where nothing is drawn; the compiler
takes a block out of the variant's copy of its level (streamHides, tools/bake/stream_copy.py) when every piece it
stands in is deleted or moved, as it takes out a ladder's helper (ladders.helpers).

A block is a hidden actor on a CoverPatch mesh that is no floor: CoverPatch.Floor and its kin are hidden floors, and a
Wall laid flat is one too (less than half a storey tall). It stands in a map piece when:
- the piece is the map's own (its base level), not the environment, the backdrop or a volume, and collides and gives
  cover (its flags as the export reads them: piece_flags);
- the piece's box covers a quarter or more of the block's footprint;
- the piece reaches up through the block: they share half a storey of height or more, and the piece's top is above
  the block's middle (a floor, road plate or roof deck the block stands on does not count).
Read on the 40 maps exported on the checking computer: fences, trash piles and road paint give no cover by their flags;
a dumpster's block stands in the dumpster, a van's in its base and cab, a semi's in its cab and sometimes its glass. A
block that stands in no piece is left out: nothing a project does to the map's pieces makes it stale. The page's piece
panel says which pieces have one (families.json's coverHelpers, web/selection.js)."""
from itertools import product

from export_math import multiply, transform

PACKAGE = 'CoverPatch.'
SHARE = 0.25            # the least of the block's footprint a piece's box covers
STOREY = 64.0
TILE = 96.0
IDENTITY = transform([0, 0, 0], [0, 0, 0], [1, 1, 1])
# the cover a block's mesh gives, where its name says (the others' kinds are not named: a car's, a wall's)
COVER_WORDS = {'highcover': 'high', 'high2x2': 'high', 'high3': 'high', 'halfcover': 'low'}


def box_of(obj, meshes):
    """The world box [x0, x1, y0, y1, z0, z1] of one exported component at its actor's pose (compiler_tables.world_box's
    reading of the bounds: origin, extent, radius), or None without bounds."""
    bounds = (meshes.get(obj.get('mesh')) or {}).get('bounds')
    if not bounds:
        return None
    m = multiply(transform(obj['location'], obj['rotation'], obj.get('scale') or [1, 1, 1]),
                 obj.get('componentTransform') or IDENTITY)
    pts = []
    for sx, sy, sz in product((-1, 1), repeat=3):
        v = [bounds[0] + sx * bounds[3], bounds[1] + sy * bounds[4], bounds[2] + sz * bounds[5]]
        pts.append([sum(m[i][k] * v[k] for k in range(3)) + m[i][3] for i in range(3)])
    return [min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts),
            min(p[2] for p in pts), max(p[2] for p in pts)]


def union(boxes):
    return [min(b[0] for b in boxes), max(b[1] for b in boxes), min(b[2] for b in boxes), max(b[3] for b in boxes),
            min(b[4] for b in boxes), max(b[5] for b in boxes)]


def candidates(scene):
    """{actor: its box} for the map's own pieces a block can stand in: its base level's, not the environment, the
    backdrop or a volume, colliding and giving cover by their flags; an actor's components' boxes united."""
    meshes, name, found = scene.get('meshes') or {}, scene.get('name'), {}
    for o in scene.get('objects') or []:
        if o.get('layer') != 'base' or o.get('sourcePackage') != name or o.get('environment') \
                or o.get('sceneryRole') == 'backdrop' or 'Volume' in str(o.get('actorClass')):
            continue
        flags = o.get('pieceFlags') or {}
        if not flags.get('collides') or (flags.get('roles') or {}).get('cover') != 'on':
            continue
        box = box_of(o, meshes)
        if box:
            found.setdefault(o['actor'], []).append(box)
    return {actor: union(boxes) for actor, boxes in found.items()}


def stands_in(block, piece):
    """Whether a block's box stands in a piece's box (the module's rule)."""
    area = (block[1] - block[0]) * (block[3] - block[2])
    shared = max(0.0, min(block[1], piece[1]) - max(block[0], piece[0])) * max(0.0, min(block[3], piece[3]) - max(block[2], piece[2]))
    height = min(block[5], piece[5]) - max(block[4], piece[4])
    return area > 0 and shared >= SHARE * area and height >= STOREY / 2 and piece[5] > (block[4] + block[5]) / 2


def kind_of(mesh_name):
    """(whether a CoverPatch mesh is a cover block's, the cover its name says or None)."""
    if not str(mesh_name).startswith(PACKAGE):
        return False, None
    own = mesh_name[len(PACKAGE):].lower()
    return 'floor' not in own, COVER_WORDS.get(own)


def tiles_of(box):
    """A block's footprint in whole tiles, the smaller first ([2, 2]; [0, 1] for a wall a tile wide)."""
    return sorted(int(round((box[k + 1] - box[k]) / TILE)) for k in (0, 2))


def reworked(box, spheres):
    """The rebuild volumes of a block's level whose area (centre ± radius on each axis, as the battle reads them,
    F-150) holds its footprint: the tiles the battle reworks at its start, with or without the block."""
    return [str(s['actor']).rsplit('.', 1)[-1] for s in spheres or []
            if all(s['centre'][k] - s['radius'] <= box[2 * k] + 1 and box[2 * k + 1] - 1 <= s['centre'][k] + s['radius']
                   for k in range(2))]


def blocks(scene):
    """The map's Long War cover blocks that stand in its pieces: [dict(stream, actor (its path), mesh (its name),
    cover ('high', 'low' or None), tiles (tiles_of), box, pieces (the actor paths it stands in, sorted), reworked)],
    sorted by stream and actor. Only Long War's patch levels (a stream of kind lwr), only hidden blocks."""
    meshes = scene.get('meshes') or {}
    pieces, out = None, []
    for stream, info in sorted((scene.get('streams') or {}).items()):
        if not isinstance(info, dict) or info.get('kind') != 'lwr':
            continue
        seen = set()
        for o in info.get('objects') or []:
            mesh = str((meshes.get(o.get('mesh')) or {}).get('name'))
            block, cover = kind_of(mesh)
            if not block or not o.get('hidden') or o.get('actor') in seen:
                continue
            seen.add(o['actor'])
            box = box_of(o, meshes)
            if box is None or box[5] - box[4] < STOREY / 2:
                continue        # (no bounds, or a wall laid flat: a floor)
            if pieces is None:
                pieces = candidates(scene)
            held = sorted(a for a, b in pieces.items() if stands_in(box, b))
            if held:
                out.append(dict(stream=stream, actor=o['actor'], mesh=mesh, cover=cover, tiles=tiles_of(box),
                                box=[round(v, 2) for v in box], pieces=held, reworked=reworked(box, info.get('rebuildSpheres'))))
    return out


def by_piece(found):
    """{piece actor: [the blocks that stand in it, as blocks() gives them]}: the page's coverHelpers."""
    out = {}
    for b in found:
        for actor in b['pieces']:
            out.setdefault(actor, []).append(b)
    return out


def stale(found, gone):
    """The blocks a project's edits leave standing in nothing, and those it leaves half held. `gone`: {actor path:
    'deleted' or 'moved'} of the map's own pieces. Returns (out: [block] whose every piece is gone, held: [(block,
    [its pieces gone], [its pieces kept])] whose pieces are only partly gone)."""
    out, held = [], []
    for b in found:
        lost = [a for a in b['pieces'] if a in gone]
        if not lost:
            continue
        kept = [a for a in b['pieces'] if a not in gone]
        if kept:
            held.append((b, lost, kept))
        else:
            out.append(b)
    return out, held


def words(block):
    """'high cover, 2 × 2 tiles': what a block gives and how far it reaches, for a note or the page."""
    a, b = block['tiles']
    reach = ('%d tile%s wide' % (b, 's' if b != 1 else '')) if a == 0 else '1 tile' if a == b == 1 else '%d × %d tiles' % (a, b)
    return '%s, %s' % ('%s cover' % block['cover'] if block['cover'] else 'cover', reach)

