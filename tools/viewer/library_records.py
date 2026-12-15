"""Piece and assembly descriptions shared by a donor scan and a single asset read."""
import hashlib
import json
import struct

from export_math import multiply, transform
from library_donors import LEVEL


# the assemblies that are one entry (compiler.assemblies' families with more than one piece)
GROUPED = ('car', 'van', 'door')


# the families a foreign piece can be of in the first release (the compiler's table names them)
# a reference cut to one of these is a link to another piece (a car's glass, a swap partner): an assembly's part
LINKED = ('XComDestructibleActor', 'XComFracLevelActor', 'XComDecoFracLevelActor', 'XComInteractiveLevelActor',
          'XComCollectible', 'XComLevelActor', 'StaticMeshActor', 'KAsset')


def recipe_key(recipe):
    return hashlib.sha256(json.dumps(recipe, sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:16]


def describe(p, actor, with_box=False):
    """What the scan records of the placed actor `actor` (an export of the package `p`'s level): dict(recipe, key,
    name, size, hidden, partner), with an optional world-space box. None for actors without a mesh or the sky."""
    parts, size, hidden = [], [0.0, 0.0, 0.0], bool(p.effective(actor, 'bHidden', False))
    scale = [v * p.effective(actor, 'DrawScale', 1) for v in p.effective(actor, 'DrawScale3D', [1, 1, 1])]
    box = None
    if with_box:
        actor_matrix = transform(p.effective(actor, 'Location', [0, 0, 0]),
                                 p.effective(actor, 'Rotation', [0, 0, 0]), scale)
    for c in p.children.get(actor, []):
        if 'MeshComponent' not in p.cls(c):
            continue
        mesh = p.effective(c, 'StaticMesh', 0) or p.effective(c, 'SkeletalMesh', 0)
        if mesh <= 0 or p.cls(mesh) not in ('StaticMesh', 'FracturedStaticMesh', 'SkeletalMesh'):
            continue
        overrides = [p.name(m) for m in p.refs(p.effective(c, 'Materials'))]
        parts.append(dict(mesh=p.name(mesh), materials=overrides))
        hidden = hidden or bool(p.effective(c, 'HiddenGame', False))
        bounds = p.native(mesh).unpack('7f')        # the mesh's bounds, read inside its export
        size = [max(a, abs(2 * e * s)) for a, e, s in zip(size, bounds[3:6], scale)]
        if with_box:
            component_scale = [v * p.effective(c, 'Scale', 1) for v in p.effective(c, 'Scale3D', [1, 1, 1])]
            component_matrix = transform(p.effective(c, 'Translation', [0, 0, 0]),
                                         p.effective(c, 'Rotation', [0, 0, 0]), component_scale)
            matrix = multiply(actor_matrix, component_matrix)[:3]
            centre = [row[3] + sum(v * b for v, b in zip(row, bounds[:3])) for row in matrix]
            half = [sum(abs(v * b) for v, b in zip(row, bounds[3:6])) for row in matrix]
            lo = [c - h for c, h in zip(centre, half)]
            hi = [c + h for c, h in zip(centre, half)]
            box = lo + hi if box is None else (
                [min(v, w) for v, w in zip(box[:3], lo)] + [max(v, w) for v, w in zip(box[3:], hi)])
    if not parts or parts[0]['mesh'].startswith('Skybox.'):
        return None
    parts.sort(key=lambda part: (part['mesh'], part['materials']))
    tint = p.effective(actor, 'TintColor', None)
    recipe = dict(actorClass=p.cls(actor), archetype=p.name(p.exports[actor - 1]['arch']), parts=parts,
                  tint=[round(float(v), 4) for v in tint] if tint else None)
    return dict(recipe=recipe, key=recipe_key(recipe), name=parts[0]['mesh'].rsplit('.', 1)[-1],
                size=[round(v, 1) for v in size], hidden=hidden, partner=p.effective(actor, 'HidingPartner', 0) > 0,
                **({'box': box} if with_box else {}))


def floor_piece_actors(p):
    """Use the same saved tile ownership and flat/decorative rules as the editor's floors.js."""
    from scene_metadata import saved_floor_tiles
    container = next((i for i in range(1, len(p.exports) + 1) if p.cls(i) == 'XComWorldDataContainer'), None)
    if container is None:
        return set()
    try:
        owners = {p.by_name.get(t['actor']) for t in saved_floor_tiles(p, container)}
    except (ValueError, IndexError, struct.error):
        return set()
    flat = {}
    for actor in sorted(owners - {None}):
        try:
            info = describe(p, actor, with_box=True)
        except (ValueError, IndexError, struct.error):
            continue
        if info and not info['hidden'] and info['box'][5] - info['box'][2] <= 48:
            flat[actor] = info
    floors = set()
    for actor, info in flat.items():
        x0, y0, z0, x1, y1, z1 = info['box']
        if len(info['recipe']['parts']) != 1 or info['partner']:
            continue
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        neighbours = (piece['box'] for other, piece in flat.items() if other != actor)
        decoration = z1 - z0 <= 8 and any(
            b[0] <= x <= b[3] and b[1] <= y <= b[4] and abs(b[5] - z0) <= 12 for b in neighbours)
        if not decoration:
            floors.add(actor)
    return floors


def level_assemblies(p):
    """The assemblies of a donor's level, as the compiler finds a map's (compiler.assemblies, from what an export says
    of each piece: its prefab, its partner, what its fragment columns break, its door frame, its building), read from
    the package without exporting it: {actor path: assembly}."""
    import compiler
    from scene_metadata import building_metadata, fragment_breaks, prefab_members
    level = p.by_name.get(LEVEL)
    drawn = []
    for actor in p.children.get(level, []) if level else []:
        for c in p.children.get(actor, []):
            if 'MeshComponent' not in p.cls(c):
                continue
            mesh = p.effective(c, 'StaticMesh', 0)
            if mesh <= 0:
                mesh = p.effective(c, 'SkeletalMesh', 0)
            if mesh > 0:
                drawn.append((actor, mesh))
                break
    prefabs = prefab_members(p)
    breaks = fragment_breaks(p, [a for a, _ in drawn])
    objects, meshes = [], {}
    for actor, mesh in drawn:
        partner = p.effective(actor, 'HidingPartner', 0)
        objects.append(dict(sourcePackage=p.path.stem, layer='base', actor=p.name(actor), actorClass=p.cls(actor),
                            location=p.effective(actor, 'Location', [0, 0, 0]), prefab=prefabs.get(actor),
                            partner=p.name(partner) if partner > 0 else None,
                            breaks=[p.name(v) for v in breaks.get(actor, [])], mesh=p.name(mesh)))
        meshes[p.name(mesh)] = dict(name=p.name(mesh))
    scene = dict(objects=objects, meshes=meshes)
    scene['buildings'] = building_metadata(p, objects)
    return compiler.assemblies(scene, p.path.stem)


def grouped(assembly):
    return bool(assembly) and assembly['family'] in GROUPED and len(assembly['members']) > 1


def describe_assembly(p, assembly):
    """describe() for an assembly: its pivot's, with the recipe of every part (so two cars with other parts are two
    entries), the size of the largest. None when a part draws nothing."""
    parts = {a: describe(p, p.by_name[a]) for a in assembly['members']}
    if any(v is None for v in parts.values()):
        return None
    head = parts[assembly['pivot']]
    recipe = dict(head['recipe'], assembly=assembly['family'],
                  members=sorted((parts[a]['recipe'] for a in assembly['members'] if a != assembly['pivot']),
                                 key=lambda r: json.dumps(r, sort_keys=True)))
    return dict(recipe=recipe, key=recipe_key(recipe), name=head['name'],
                size=[max(v['size'][k] for v in parts.values()) for k in range(3)],
                hidden=head['hidden'], partner=False)
