"""A research tool (not shipped): how the game's own maps scale and mirror their pieces, and the simple collision of
the meshes they place so (the size tool plan's stage Z0: its count of what the game's maps do, kept).

  python -B tools/upk/audit_scales.py [--cache <cache>] [--game <install>] [--out <folder>] [--no-collision]

The pieces are those of the cache's newest export of each map: catalogue.load_catalogue's choice (each map's newest
generation, as the server takes it with no install file to match), read by catalogue.read_scene. A piece is one
exported mesh component (scene.json's `objects`), classed by its actor. Its scale is its actor's (`scale`: DrawScale
times DrawScale3D), read to ROUND places so float noise counts for nothing. A piece is
- scaled when that scale is other than 1 on some axis, signs aside (a mirror alone is not a size);
- uneven when its axes' sizes differ, signs aside;
- mirrored when its matrix (the actor's and its component's transforms together) has a negative determinant.
Per mesh, map by map (a mesh of one map's export, by its id there): its pieces, and whether they stand at more than
one scale (signs counted) or more than one size (signs aside).

Collision (with the install; --no-collision leaves it out): each mesh placed scaled, uneven or mirrored is read in
the install's package of each map that places it so (maplist.package_of), found by its name, as the install's file
need not be the one exported. Of the StaticMesh: its BodySetup (collision.body_setup), its AggGeom's elements by shape
(SphereElems, BoxElems, SphylElems the capsules, ConvexElems), the body setup's bNoCollision and its count of
pre-cooked physics data (the native array after its properties), and the mesh's UseSimpleLineCollision,
UseSimpleBoxCollision and UseSimpleRigidBodyCollision as saved (unsaved: the class's default, on). With a flag off,
those checks meet the mesh's triangles (research/native-code-notes.md, "Simple or per-triangle collision"). Of each
such piece: its component's and actor's collision switches (COMPONENT_SWITCHES, ACTOR_SWITCHES) as it or its
archetypes save them, or 'unsaved'. In Unreal Engine 3 a sphere or a capsule does not take an uneven scale (general
knowledge of the engine, not checked in this game): the meshes with one that the maps place unevenly or mirrored are
listed.

Writes <out>/scales.txt (the tables) and <out>/scales.json (the tables, every sized or mirrored mesh, the maps read).
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import paths  # noqa: E402
paths.use('upk', 'viewer')

ROUND = 4                   # places a scale is read to
SHAPES = (('sphere', 'SphereElems'), ('box', 'BoxElems'), ('capsule', 'SphylElems'), ('convex', 'ConvexElems'))
MESH_FLAGS = ('UseSimpleLineCollision', 'UseSimpleBoxCollision', 'UseSimpleRigidBodyCollision')
COMPONENT_SWITCHES = ('CollideActors', 'BlockActors', 'BlockZeroExtent', 'BlockNonZeroExtent', 'BlockRigidBody')
ACTOR_SWITCHES = ('bCollideActors', 'bBlockActors')
SETS = ('scaled', 'uneven', 'mirrored')
STATIC = ('StaticMesh', 'FracturedStaticMesh')     # a fracturing mesh is a static one with its fragments after


# ---------------------------------------------------------------- the count (pure)
def det3(m):
    """The determinant of a 4x4 matrix's upper 3x3 (16 numbers, either order: a transpose keeps it)."""
    a = [[m[c * 4 + r] for c in range(3)] for r in range(3)]
    return (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
            + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))


def scale_of(piece):
    """The piece's actor scale read to ROUND places (none saved: 1 on each axis)."""
    return tuple(round(float(v), ROUND) + 0.0 for v in (piece.get('scale') or (1, 1, 1)))


def full_sizes(m):
    """The lengths of a matrix's three axes, read to ROUND places: the actor's and its component's scales together."""
    return [round(sum(m[c * 4 + r] ** 2 for r in range(3)) ** 0.5, ROUND) for c in range(3)]


def classify(piece):
    """dict(scaled, uneven, mirrored) of a piece (the module's notes)."""
    sizes = [abs(v) for v in scale_of(piece)]
    return dict(scaled=any(v != 1 for v in sizes), uneven=len(set(sizes)) > 1, mirrored=det3(piece['matrix']) < 0)


def count(maps):
    """The count over `maps`, each (map name, scene data): dict(classes: {actor class: row}, total: row, perMesh,
    meshes: {mesh name: record}, componentUneven: [[map, actor]] of pieces uneven only by their component's scale).
    A row: pieces, scaled, uneven, mirrored, mirroredMaps (how many maps have a mirrored
    one). perMesh: placed (meshes counted map by map), moreThanOneScale, moreThanOneSize. A mesh record (only meshes
    placed scaled, uneven or mirrored somewhere): kind, pieces, scaled, uneven, mirrored, maps, classes, scales (the
    distinct scales of its sized or mirrored pieces), places ({map: {source package: [[component, actor, sets,
    actor class]]}}: each sized or mirrored piece, for the collision reading)."""
    rows = defaultdict(Counter)
    mirrored_maps = defaultdict(set)
    scales = defaultdict(set)               # (map, mesh id) -> its pieces' scales
    meshes = {}
    component_uneven = []
    for name, scene in maps:
        mesh_table = scene.get('meshes') or {}
        for piece in scene.get('objects') or []:
            if not piece.get('mesh'):
                continue
            cls = piece.get('actorClass') or '?'
            got = classify(piece)
            row = rows[cls]
            row['pieces'] += 1
            for key in SETS:
                row[key] += got[key]
            if got['mirrored']:
                mirrored_maps[cls].add(name)
            if not got['uneven'] and len(set(full_sizes(piece['matrix']))) > 1:
                component_uneven.append([name, piece.get('actor')])
            scale = scale_of(piece)
            scales[(name, piece['mesh'])].add(scale)
            info = mesh_table.get(piece['mesh']) or {}
            mesh = info.get('name') or 'mesh %s of %s' % (piece['mesh'], name)
            record = meshes.setdefault(mesh, dict(kind=info.get('kind', 'static'), pieces=0, scaled=0, uneven=0,
                                                  mirrored=0, maps=set(), classes=Counter(), scales=set(), places={}))
            record['pieces'] += 1
            record['classes'][cls] += 1
            sets = [key for key in SETS if got[key]]
            if not sets:
                continue
            for key in sets:
                record[key] += 1
            record['maps'].add(name)
            record['scales'].add(scale)
            source = piece.get('sourcePackage') or name
            record['places'].setdefault(name, {}).setdefault(source, []).append(
                [piece.get('component'), piece.get('actor'), sets, cls])
    classes = {}
    for cls, row in sorted(rows.items(), key=lambda kv: (-kv[1]['pieces'], kv[0])):
        classes[cls] = dict({k: row[k] for k in ('pieces',) + SETS}, mirroredMaps=len(mirrored_maps[cls]))
    total = {k: sum(r[k] for r in classes.values()) for k in ('pieces',) + SETS}
    total['mirroredMaps'] = len(set().union(*mirrored_maps.values())) if mirrored_maps else 0
    per_mesh = dict(placed=len(scales), moreThanOneScale=sum(1 for s in scales.values() if len(s) > 1),
                    moreThanOneSize=sum(1 for s in scales.values() if len({tuple(abs(v) for v in x) for x in s}) > 1))
    sized = {}
    for mesh, record in sorted(meshes.items()):
        if any(record[k] for k in SETS):
            sized[mesh] = dict(record, maps=sorted(record['maps']), classes=dict(record['classes']),
                               scales=sorted(record['scales']))
    return dict(classes=classes, total=total, perMesh=per_mesh, meshes=sized, componentUneven=component_uneven)


# ---------------------------------------------------------------- the cache
def newest_exports(cache):
    """[(map name, the generation folder, its scene)] of the cache's newest export of each map."""
    import catalogue
    out = []
    for name, entry in catalogue.load_catalogue(cache)['maps'].items():
        _, data = catalogue.read_scene(entry['root'])
        out.append((name, Path(entry['root']), data))
    return sorted(out, key=lambda m: m[0].casefold())


# ---------------------------------------------------------------- the install's packages
def mesh_collision(p, mesh):
    """What package `p` saves of the simple collision of its mesh export `mesh`: dict(cls, flags: {flag: saved value
    or None}, bodySetup (whether it has one), shapes: {shape: elements}, noCollision (the body setup's bNoCollision,
    None unsaved), cachedPhysData (the body setup's pre-cooked physics data, counted), bodyProperties (the names it
    saves)). Another kind of mesh (a skeletal one): dict(cls) alone."""
    import collision
    from package import Reader
    out = dict(cls=p.cls(mesh))
    if out['cls'] not in STATIC:
        return out
    out['flags'] = {f: p.own(mesh, f) for f in MESH_FLAGS}
    bs = collision.body_setup(p, mesh)
    out.update(bodySetup=bool(bs), shapes={k: 0 for k, _ in SHAPES}, noCollision=None, cachedPhysData=None,
               bodyProperties=[])
    if not bs:
        return out
    if p.cls(bs) != 'RB_BodySetup':
        raise ValueError('%s: its BodySetup is a %s' % (p.name(mesh), p.cls(bs)))
    out['bodyProperties'] = sorted({k for k, _ in p.properties(bs)[0]})
    out['noCollision'] = p.own(bs, 'bNoCollision')
    out['cachedPhysData'] = p.native(bs).count()
    agg = p.own(bs, 'AggGeom')
    if isinstance(agg, (bytes, bytearray)):
        geom = p.tagged(Reader(agg))
        for k, key in SHAPES:
            out['shapes'][k] = len(p.structs(geom.get((key, 0), {}).get('value')))
    return out


def switches(p, path, keys):
    """{switch: 'on', 'off' or 'unsaved'} of the export at `path` (as it or its archetypes save it), or None when the
    package has no such export."""
    index = p.by_name.get(path) if path else None
    if index is None:
        return None
    out = {}
    for key in keys:
        v = p.effective(index, key, None)
        out[key] = 'unsaved' if v is None else ('on' if v else 'off')
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def read_collision(meshes, game, exported):
    """Each sized or mirrored mesh's simple collision and its pieces' switches, read in the install `game`'s packages:
    fills each record's `collision` (the first package's reading; `differsOn`: the maps whose reading differs),
    `switches` ({'component'|'actor': {switch: {value: pieces}}}) and `missing` (pieces whose mesh or component the
    package does not hold). `exported`: {map: the scene's source SHA-256}. Gives [{package, file, sameAsExported,
    read}] for the packages opened."""
    import maplist
    from package import Package
    wanted = defaultdict(lambda: defaultdict(list))     # package name -> mesh -> [[component, actor, sets, cls], ...]
    for mesh, record in meshes.items():
        record.update(collision=None, differsOn=[], switches=dict(component={}, actor={}), missing=0)
        for name, sources in record['places'].items():
            for source, pieces in sources.items():
                wanted[source][mesh].extend(pieces)
    opened = []
    for source in sorted(wanted, key=str.casefold):
        path = maplist.package_of(game, source)
        if path is None:
            opened.append(dict(package=source, file=None, sameAsExported=None, read=0))
            for mesh, pieces in wanted[source].items():
                meshes[mesh]['missing'] += len(pieces)
            continue
        p = Package(path)
        digest = sha256(path)
        opened.append(dict(package=source, file=path.name, sameAsExported=(digest == exported[source]) if exported.get(
            source) else None, read=len(wanted[source])))
        for mesh, pieces in wanted[source].items():
            record = meshes[mesh]
            index = p.by_name.get(mesh)
            if index is None:
                record['missing'] += len(pieces)
                continue
            got = mesh_collision(p, index)
            if record['collision'] is None:
                record['collision'] = dict(got, readIn=source)
            elif {k: v for k, v in record['collision'].items() if k != 'readIn'} != got:
                record['differsOn'].append(source)
            for component, actor, _, _ in pieces:
                for part, path_, keys in (('component', component, COMPONENT_SWITCHES), ('actor', actor, ACTOR_SWITCHES)):
                    found = switches(p, path_, keys)
                    if found is None:
                        record['missing'] += part == 'component'
                        continue
                    for key, value in found.items():
                        tally = record['switches'][part].setdefault(key, {})
                        tally[value] = tally.get(value, 0) + 1
    return opened


# ---------------------------------------------------------------- the summary of shapes
def shape_kinds(c):
    """The kinds a mesh's collision reading counts under: its shapes held, 'none' with no simple collision (no body
    setup, an empty one, or its bNoCollision on), 'triangles <check>' for each check that meets its triangles, 'not
    read' with no reading, 'not static' for another kind of mesh (a skeletal one)."""
    if c is None:
        return ['not read']
    if c['cls'] not in STATIC:
        return ['not static']
    kinds = [k for k, _ in SHAPES if c['shapes'][k]]
    if not kinds or c['noCollision']:
        kinds.append('none')
    for flag, label in zip(MESH_FLAGS, ('line', 'box', 'rigid body')):
        if c['flags'][flag] is False:
            kinds.append('triangles ' + label)
    return kinds


KINDS = ('sphere', 'capsule', 'box', 'convex', 'none', 'triangles line', 'triangles box', 'triangles rigid body',
         'not static', 'not read')


def shape_table(meshes):
    """{set: {kind: [meshes, pieces]}} over the sized or mirrored meshes, the sets SETS and 'any' (pieces of the set)."""
    table = {s: {k: [0, 0] for k in KINDS} for s in SETS + ('any',)}
    for record in meshes.values():
        kinds = shape_kinds(record.get('collision'))
        counts = dict({s: record[s] for s in SETS}, any=sum(len(pieces) for src in record['places'].values()
                                                            for pieces in src.values()))
        for s, n in counts.items():
            if not n:
                continue
            for k in kinds:
                table[s][k][0] += 1
                table[s][k][1] += n
    return table


def class_shapes(meshes):
    """{actor class: {kind: pieces}}: the sized or mirrored pieces of each class whose mesh has each kind."""
    out = defaultdict(Counter)
    for record in meshes.values():
        kinds = shape_kinds(record.get('collision'))
        for sources in record['places'].values():
            for pieces in sources.values():
                for _, _, _, cls in pieces:
                    for k in kinds:
                        out[cls][k] += 1
    return out


def round_or_capsule(meshes):
    """The meshes placed unevenly or mirrored whose collision has a sphere or a capsule, most pieces first."""
    out = []
    for mesh, record in meshes.items():
        c = record.get('collision') or {}
        shapes = c.get('shapes') or {}
        if (record['uneven'] or record['mirrored']) and (shapes.get('sphere') or shapes.get('capsule')):
            out.append(dict(mesh=mesh, shapes=shapes, flags=c.get('flags'), uneven=record['uneven'],
                            mirrored=record['mirrored'], scaled=record['scaled'], maps=record['maps'],
                            classes=record['classes'], scales=record['scales'], switches=record['switches']))
    return sorted(out, key=lambda r: (-(r['uneven'] + r['mirrored']), r['mesh']))


# ---------------------------------------------------------------- the report
def table(head, rows):
    out = ['| ' + ' | '.join(head) + ' |', '| ' + ' | '.join('---' for _ in head) + ' |']
    out += ['| ' + ' | '.join(str(v) for v in row) + ' |' for row in rows]
    return out


def report(result):
    """The text tables of a result (main's)."""
    lines = ['Scales and mirrors in the game\'s own maps (tools/upk/audit_scales.py)', '',
             '%d maps, the cache\'s newest export of each; %d mesh pieces. Scale read to %d places.' % (
                 len(result['maps']), result['total']['pieces'], ROUND), '']
    cs = result.get('classShapes') or {}
    head = ['Actor class', 'Pieces', 'Scaled', 'Uneven', 'Mirrored', 'Maps with a mirrored one',
            'Sized or mirrored', 'with a sphere', 'with a capsule', 'with a box', 'with a convex hull',
            'with no simple collision']
    rows = []
    sized = result['sizedPieces']
    for cls, r in list(result['classes'].items()) + [('All', result['total'])]:
        everything = cls == 'All'
        shapes = sum((Counter(v) for v in cs.values()), Counter()) if everything else cs.get(cls) or {}
        rows.append([cls] + ['{:,}'.format(r[k]) for k in ('pieces',) + SETS]
                    + ['' if everything else r['mirroredMaps'],
                       '{:,}'.format(sum(sized.values()) if everything else sized.get(cls, 0))]
                    + ['{:,}'.format(shapes.get(k, 0)) if cs else '' for k in ('sphere', 'capsule', 'box', 'convex',
                                                                              'none')])
    lines += table(head, rows)
    pm = result['perMesh']
    lines += ['', 'Per mesh, map by map: %d meshes placed; %d stand at more than one scale on their map (signs '
              'counted), %d at more than one size (signs aside).' % (pm['placed'], pm['moreThanOneScale'],
                                                                      pm['moreThanOneSize'])]
    lines += ['', "Even in the actor's scale but uneven in the full transform (the component's scale): %s." % (
        ', '.join('%s %s' % (m, (a or '?').rsplit('.', 1)[-1]) for m, a in result['componentUneven']) or 'none')]
    if result.get('shapes'):
        lines += ['', 'Collision of the sized or mirrored meshes, by shape (meshes / pieces; a mesh with several '
                  'shapes counts under each):', '']
        head = ['Shape'] + [s.capitalize() for s in SETS] + ['Any of them']
        rows = [[k] + ['%d / %d' % tuple(result['shapes'][s][k]) for s in SETS + ('any',)] for k in KINDS]
        lines += table(head, rows)
        lines += ['', 'Switches of the sized or mirrored pieces (as saved on them or their archetypes):', '']
        for part, tally in sorted(result['switches'].items()):
            for key, values in sorted(tally.items()):
                lines.append('- %s %s: %s' % (part, key, ', '.join('%s %d' % kv for kv in sorted(values.items()))))
        lines += ['', 'Meshes placed unevenly or mirrored with a sphere or a capsule (%d):' % len(
            result['roundOrCapsule']), '']
        head = ['Mesh', 'Spheres', 'Capsules', 'Boxes', 'Convex', 'Uneven', 'Mirrored', 'Scaled', 'CollideActors',
                'Maps']
        rows = [[r['mesh'], r['shapes']['sphere'], r['shapes']['capsule'], r['shapes']['box'], r['shapes']['convex'],
                 r['uneven'], r['mirrored'], r['scaled'], ', '.join('%s %d' % kv for kv in sorted(
                     r['switches']['component'].get('CollideActors', {}).items())), ', '.join(r['maps'])]
                for r in result['roundOrCapsule']]
        lines += table(head, rows) if rows else ['none']
        read = [r['collision'] for r in result['meshes'].values() if r.get('collision')]
        static = [c for c in read if c['cls'] in STATIC]
        lines += ['', 'Body setups: %d of the %d static meshes read have one; %d hold pre-cooked physics data; %d have '
                  'bNoCollision on.' % (sum(1 for c in static if c['bodySetup']), len(static),
                                        sum(1 for c in static if c['cachedPhysData']),
                                        sum(1 for c in static if c['noCollision']))]
        odd = [(m, r) for m, r in result['meshes'].items() if r.get('differsOn') or r.get('missing')]
        lines += ['', 'Packages opened: %d; not the file exported: %s.' % (
            len(result['packages']), ', '.join(o['package'] for o in result['packages'] if o['sameAsExported'] is False)
            or 'none')]
        if odd:
            lines.append('Meshes read differently on another map, or not found: ' + '; '.join(
                '%s (differs on %s; missing %d)' % (m, ', '.join(r['differsOn']) or 'none', r['missing'])
                for m, r in odd))
    return '\n'.join(lines) + '\n'


def sized_pieces(meshes):
    """{actor class: the pieces of the class placed scaled, uneven or mirrored}."""
    out = Counter()
    for record in meshes.values():
        for sources in record['places'].values():
            for pieces in sources.values():
                for _, _, _, cls in pieces:
                    out[cls] += 1
    return dict(out)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    a.add_argument('--cache', type=Path, help='the viewer cache (default: the settings\' cache)')
    a.add_argument('--game', type=Path, help='the game install (default: the settings\' game install)')
    a.add_argument('--out', type=Path, default=Path('.scratch') / 'audit', help='the folder written into')
    a.add_argument('--no-collision', action='store_true', help='count only; read no package')
    args = a.parse_args(argv)
    import settings
    cache = args.cache or settings.configured('cache')
    if cache is None:
        sys.exit('no cache: give --cache, or set it (python tools/viewer/viewer.py settings)')
    exports = newest_exports(cache)
    result = count((name, data) for name, _, data in exports)
    result['maps'] = [dict(map=name, generation=folder.name, exporterVersion=data.get('exporterVersion'),
                           sha256=(data.get('source') or {}).get('sha256')) for name, folder, data in exports]
    if not args.no_collision:
        game = args.game or settings.game_install(settings.load_settings())[0]
        if game is None:
            sys.exit('no game install: give --game, or set it (python tools/viewer/viewer.py settings --game <folder>)')
        exported = {m['map']: m['sha256'] for m in result['maps']}
        result['packages'] = read_collision(result['meshes'], Path(game), exported)
        result['game'] = settings.kind_label(game)
        result['shapes'] = shape_table(result['meshes'])
        result['classShapes'] = {k: dict(v) for k, v in class_shapes(result['meshes']).items()}
        result['roundOrCapsule'] = round_or_capsule(result['meshes'])
        tally = dict(component={}, actor={})
        for record in result['meshes'].values():
            for part, keys in record['switches'].items():
                for key, values in keys.items():
                    for value, n in values.items():
                        tally[part].setdefault(key, {})
                        tally[part][key][value] = tally[part][key].get(value, 0) + n
        result['switches'] = tally
    result['sizedPieces'] = sized_pieces(result['meshes'])
    args.out.mkdir(parents=True, exist_ok=True)
    text = report(result)
    (args.out / 'scales.txt').write_bytes(text.encode('utf-8'))
    for record in result['meshes'].values():
        record.pop('places')
    (args.out / 'scales.json').write_bytes((json.dumps(dict(tool='tools/upk/audit_scales.py', round=ROUND, **result),
                                                       indent=1, sort_keys=True) + '\n').encode('utf-8'))
    sys.stdout.write(text)


if __name__ == '__main__':
    main()
