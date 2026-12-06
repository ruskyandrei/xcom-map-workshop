"""Read-only audits A4 and A6 of the made shells plan (private/plans/todo/made-shells-plan.md, section 9): the collision
the game's own large hull pieces use and the flags the battle reads on them (A4), and how many collision elements
the game's large pieces carry (A6), the range a shell's count is set beside.

Over every base map the install lists (tools/viewer/library.py donors, role base), or the maps named with --maps,
each placed actor of the persistent level with a mesh component drawing a StaticMesh or FracturedStaticMesh export
of the map is read:

  the mesh (once)   its drawn triangles, its BodySetup and that setup's elements by kind (convex hulls, boxes,
                    spheres, capsules) with the hulls' corner count, its own saved UseSimpleRigidBodyCollision,
                    UseSimpleLineCollision and UseSimpleBoxCollision (not saved: the engine's default, true, as
                    tile_world.MeshCollision reads it), its box
  the placing       its actor class, the flags tile_world.World reads (bCollideActors, bWorldGeometry, bBlockActors,
                    bIgnoreForCover, bIsValidDestination, bIgnoreForPathing, bInteractive, bPathColliding,
                    bCanStepUpOn, bAlwaysConsiderForCover, bUseRigidBodyCollisionForCover, bCanClimbOver,
                    bCanClimbOnto, CollisionType, VisibilityBlockingData.bBlockUnitVisibility) and its component's
                    CollideActors, BlockActors, BlockZeroExtent, BlockNonZeroExtent and BlockRigidBody, each as the
                    game loads it (tile_world.Resolver: its own, its archetype's, the class default's); its size in
                    the world (the mesh's box times the placing's scale)
  what is met       tile_world's rule (research/native/cover-build.md section 4): the battle's world trace meets a
                    piece of the cover classes only through a mesh with a BodySetup, and then its simple collision
                    where the mesh's UseSimpleLineCollision (a line) or UseSimpleBoxCollision (a swept box) is true or
                    the actor saves bUseRigidBodyCollisionForCover, else its drawn triangles; nothing where the actor
                    or the component does not collide. The engine's own trace (level geometry) meets a bWorldGeometry
                    actor through a component blocking that extent, by the same two flags.

Families, by the mesh's name: the four ship kits (small scout UFO_SmallScout, large scout UFO_LargeScout with the
overseer's UFO_EtherealScout beside it, the abductor's Abductor* packages, the big ships' SupplyShip*,
AlienSupplyShip*, AlienSupply_*, Battleship* and alienBattleShip*), the alien base's pieces (AlienBase*, AlienColumn*,
AlienIndusFloor*, the temple ship's packages are not read here), the high ground (RockPlateaus, MudPlateaus,
StonePlateaus and any mesh named Plateau, rockBlockingPlateform, BranchRamp), and the large pieces of every other
family (a placing at least 768 across or 384 high, and 64 high at least: buildings, bridges, tall rocks).

A4 is the kits' and the alien base's pieces at least 192 across or high (the hull pieces): per kit, every mesh with
its collision and its placings' classes and flags, and counts of what the traces meet. A6 is every family's
element counts: per family their least, middle and most, and the meshes named in the plan one by one.

  python -B research/evidence/made-shells-collision.py [--maps LSmallScout_River ...] [--output <file.json>] [--verbose]

Prints the summary; --output writes the JSON. No game file is written.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import statistics
import struct
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for folder in ('viewer', 'upk', 'bake'):
    sys.path.insert(0, str(ROOT / 'tools' / folder))
import gen_mesh  # noqa: E402
import lightmap_texels  # noqa: E402
from package import Package, Reader  # noqa: E402
import collision as viewer_collision  # noqa: E402
import tile_world  # noqa: E402

MESH_COMPONENTS = ('StaticMeshComponent', 'FracturedStaticMeshComponent', 'XComMapEdMeshComponent')
FLAGS = ('UseSimpleRigidBodyCollision', 'UseSimpleLineCollision', 'UseSimpleBoxCollision')
ACTOR_FLAGS = tile_world.World.ACTOR_FLAGS + ('CollisionType',)
COMPONENT_FLAGS = ('CollideActors', 'BlockActors', 'BlockZeroExtent', 'BlockNonZeroExtent', 'BlockRigidBody')
FAMILIES = [
    ('small scout', re.compile(r'^UFO_SmallScout\.')),
    ('large scout', re.compile(r'^UFO_LargeScout\.')),
    ('overseer', re.compile(r'^UFO_EtherealScout\.')),
    ('abductor', re.compile(r'^Abductor')),
    ('big ships', re.compile(r'^(SupplyShip|AlienSupply|Battleship|alienBattleShip)', re.I)),
    ('alien base', re.compile(r'^(AlienBase|AlienColumn|AlienIndusFloor)', re.I)),
    ('high ground: plateau pieces', re.compile(r'^(RockPlateaus|MudPlateaus|StonePlateaus?)\.|Plateau_?Piece', re.I)),
    ('high ground: blocking rocks', re.compile(r'rockBlockingPlateform', re.I)),
    ('high ground: branch ramps', re.compile(r'BranchRamp', re.I)),
]
KITS = ('small scout', 'large scout', 'overseer', 'abductor', 'big ships', 'alien base')
HULL_SIZE = 192         # a kit piece at least this across or high is a hull piece (A4)
LARGE_ACROSS, LARGE_HIGH, LARGE_LEAST_HIGH = 768, 384, 64


def family_of(mesh):
    for name, pattern in FAMILIES:
        if pattern.search(mesh):
            return name
    return None


def mesh_collision(p, mi):
    body = viewer_collision.body_setup(p, mi)
    out = dict(bodySetup=bool(body), convex=0, box=0, sphere=0, capsule=0, hullCorners=0)
    for f in FLAGS:
        out[f] = p.own(mi, f)
    if body:
        agg = p.own(body, 'AggGeom')
        if isinstance(agg, (bytes, bytearray)):
            geom = p.tagged(Reader(agg))
            convex = p.structs(geom.get(('ConvexElems', 0), {}).get('value'))
            out['convex'] = len(convex)
            out['hullCorners'] = sum(Reader(e[('VertexData', 0)]['value']).count() for e in convex
                                     if ('VertexData', 0) in e)
            for key, name in (('BoxElems', 'box'), ('SphereElems', 'sphere'), ('SphylElems', 'capsule')):
                out[name] = len(p.structs(geom.get((key, 0), {}).get('value')))
    out['elements'] = out['convex'] + out['box'] + out['sphere'] + out['capsule']
    m = gen_mesh.read(p, mi)
    out['triangles'] = len(m['lods'][0]['indices'][1]) // 3
    out['fracturing'] = m['kind'] == 'fractured'
    out['box'] = out['box']
    out['meshSize'] = [round(2 * v, 1) for v in m['bounds'][3:6]]
    return out


def met(placing, mc):
    """What the battle's world trace and the engine's trace meet of a placing: 'simple', 'triangles' or 'nothing',
    for a line and for a swept box (tile_world.World._place)."""
    f = placing['flags']
    colliding = bool(f['bCollideActors'] and placing['component']['CollideActors'])
    rigid = f['bUseRigidBodyCollisionForCover']
    traced = placing['cls'] in tile_world.COVER_CLASSES
    out = {}
    for kind, flag in (('line', 'UseSimpleLineCollision'), ('box', 'UseSimpleBoxCollision')):
        simple = mc[flag] is not False
        if not colliding or not traced:
            out['battle ' + kind] = 'nothing' if not colliding else 'not a cover class'
        elif not mc['bodySetup']:
            out['battle ' + kind] = 'nothing (no BodySetup)'
        else:
            out['battle ' + kind] = 'simple' if simple or rigid else 'triangles'
        block = placing['component']['BlockZeroExtent' if kind == 'line' else 'BlockNonZeroExtent']
        if not colliding or not f['bWorldGeometry'] or not block:
            out['engine ' + kind] = 'nothing'
        else:
            out['engine ' + kind] = 'simple' if simple else 'triangles'
    return out


def run_map(name, path, meshes, verbose=False):
    p = Package(path)
    rv = tile_world.Resolver(p)
    level = p.by_name.get('TheWorld.PersistentLevel')
    rows = []
    for a in range(1, len(p.exports) + 1):
        if p.exports[a - 1]['outer'] != level:
            continue
        cls = p.cls(a)
        comps = [c for c in p.children.get(a, []) if p.cls(c) in MESH_COMPONENTS]
        for c in comps:
            mi = p.effective(c, 'StaticMesh', 0)
            if not mi or mi < 0 or p.cls(mi) not in ('StaticMesh', 'FracturedStaticMesh'):
                continue
            mn = p.name(mi)
            fam = family_of(mn)
            try:
                m = lightmap_texels.world_matrix(p, c)
            except ValueError:
                continue
            b = struct.unpack_from('<7f', p.data, p.properties(mi)[1])
            ext = np.abs(m[:3, :3]) @ np.array(b[3:6])
            size = [round(float(2 * v), 1) for v in ext]
            across, high = max(size[0], size[1]), size[2]
            if fam in KITS:
                if max(across, high) < HULL_SIZE:
                    continue
            elif fam is None:
                if not ((across >= LARGE_ACROSS or high >= LARGE_HIGH) and high >= LARGE_LEAST_HIGH):
                    continue
                fam = 'other large pieces'
            if mn not in meshes:
                try:
                    meshes[mn] = mesh_collision(p, mi)
                except (ValueError, struct.error, IndexError) as err:
                    meshes[mn] = dict(error='%s: %s' % (type(err).__name__, err))
            if 'error' in meshes[mn]:
                continue
            flags = {k: rv.value(a, k, False) for k in ACTOR_FLAGS}
            flags = {k: (bool(v) if k != 'CollisionType' else v) for k, v in flags.items()}
            flags['bBlockUnitVisibility'] = bool(rv.struct_bool(a, 'VisibilityBlockingData', 'bBlockUnitVisibility',
                                                                True))
            row = dict(map=name, actor=p.name(a).split('.')[-1], cls=cls, mesh=mn, family=fam, size=size,
                       flags=flags, component={k: bool(rv.value(c, k, False)) for k in COMPONENT_FLAGS})
            row['met'] = met(row, meshes[mn])
            rows.append(row)
    return rows


def spread(values):
    values = sorted(values)
    if not values:
        return None
    return dict(least=values[0], middle=statistics.median(values), most=values[-1], count=len(values))


def flag_words(f):
    on = [k for k, v in f.items() if v is True]
    off = [k for k, v in f.items() if v is False]
    return 'on: %s; off: %s; CollisionType %s' % (', '.join(sorted(on)), ', '.join(sorted(off)), f.get('CollisionType'))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--maps', nargs='*', help='map names (default: every base map the install lists)')
    ap.add_argument('--output', type=Path)
    ap.add_argument('--verbose', action='store_true')
    args = ap.parse_args()
    import library
    import settings
    game, _ = settings.game_install(settings.load_settings())
    if game is None:
        raise SystemExit('the game install is not set (python tools/viewer/viewer.py settings)')
    maps = [(n, Path(path)) for n, role, path in library.donors(game) if role == 'base']
    if args.maps:
        want = {m.casefold() for m in args.maps}
        maps = [(n, path) for n, path in maps if n.casefold() in want]
    t0 = time.time()
    meshes, rows = {}, []
    for name, path in maps:
        t = time.time()
        got = run_map(name, path, meshes)
        rows += got
        if args.verbose:
            print('%-28s %5.1fs placings %4d' % (name, time.time() - t, len(got)), flush=True)
    by_mesh = defaultdict(list)
    for r in rows:
        by_mesh[r['mesh']].append(r)
    # A4: the kits' hull pieces
    a4 = {}
    for kit in KITS:
        ms = sorted(m for m, rs in by_mesh.items() if rs[0]['family'] == kit)
        if not ms:
            continue
        placings = [r for m in ms for r in by_mesh[m]]
        a4[kit] = dict(
            meshes=len(ms), placings=len(placings), maps=sorted({r['map'] for r in placings}),
            classes=dict(Counter(r['cls'] for r in placings).most_common()),
            meshFlags=dict(Counter(' '.join('%s=%s' % (f[9:-9], 'unsaved' if meshes[m][f] is None else meshes[m][f])
                                            for f in FLAGS) for m in ms).most_common()),
            withoutBodySetup=sorted(m for m in ms if not meshes[m]['bodySetup']),
            met={k: dict(Counter(r['met'][k] for r in placings).most_common())
                 for k in ('battle line', 'battle box', 'engine line', 'engine box')},
            actorFlags=dict(Counter(flag_words(r['flags']) for r in placings).most_common(8)),
            componentFlags=dict(Counter(' '.join('%s=%s' % kv for kv in sorted(r['component'].items()))
                                        for r in placings).most_common(4)),
            elements=spread([meshes[m]['elements'] for m in ms]),
            pieces=[dict(mesh=m, size=by_mesh[m][0]['size'], triangles=meshes[m]['triangles'],
                         fracturing=meshes[m]['fracturing'],
                         elements={k: meshes[m][k] for k in ('convex', 'box', 'sphere', 'capsule')},
                         hullCorners=meshes[m]['hullCorners'], bodySetup=meshes[m]['bodySetup'],
                         flags={f: meshes[m][f] for f in FLAGS},
                         classes=dict(Counter(r['cls'] for r in by_mesh[m])),
                         placings=len(by_mesh[m]), example='%s %s' % (by_mesh[m][0]['map'], by_mesh[m][0]['actor']),
                         met=dict(Counter('; '.join('%s %s' % kv for kv in sorted(r['met'].items()))
                                          for r in by_mesh[m]).most_common(2)),
                         actorFlags=dict(Counter(flag_words(r['flags']) for r in by_mesh[m]).most_common(2)))
                    for m in ms])
    # A6: element counts by family
    a6 = {}
    for fam in [f for f, _ in FAMILIES] + ['other large pieces']:
        ms = sorted(m for m, rs in by_mesh.items() if rs[0]['family'] == fam)
        if not ms:
            continue
        counts = [meshes[m]['elements'] for m in ms]
        a6[fam] = dict(meshes=len(ms), elements=spread(counts),
                       convexOnly=sum(1 for m in ms if meshes[m]['convex'] and not meshes[m]['box']),
                       boxOnly=sum(1 for m in ms if meshes[m]['box'] and not meshes[m]['convex']),
                       none=sum(1 for m in ms if not meshes[m]['elements']),
                       hullCorners=spread([meshes[m]['hullCorners'] for m in ms if meshes[m]['convex']]),
                       triangles=spread([meshes[m]['triangles'] for m in ms]),
                       most=[dict(mesh=m, elements=meshes[m]['elements'], convex=meshes[m]['convex'],
                                  box=meshes[m]['box'], triangles=meshes[m]['triangles'], size=by_mesh[m][0]['size'],
                                  maps=len({r['map'] for r in by_mesh[m]}))
                             for m in sorted(ms, key=lambda m: -meshes[m]['elements'])[:12]])
        if fam.startswith('high ground'):
            a6[fam]['each'] = [dict(mesh=m, elements=meshes[m]['elements'], convex=meshes[m]['convex'],
                                    box=meshes[m]['box'], hullCorners=meshes[m]['hullCorners'],
                                    triangles=meshes[m]['triangles'], size=by_mesh[m][0]['size'],
                                    flags={f: meshes[m][f] for f in FLAGS},
                                    maps=len({r['map'] for r in by_mesh[m]}))
                               for m in ms]
    large = [m for m, rs in by_mesh.items() if max(rs[0]['size'][0], rs[0]['size'][1]) >= 4 * 96]
    result = dict(
        scope='Read-only: %d base maps of the install, the placed kit pieces at least %d across or high and every '
              'other family\'s pieces at least %d across or %d high (and %d high); nothing written to the game' % (
                  len(maps), HULL_SIZE, LARGE_ACROSS, LARGE_HIGH, LARGE_LEAST_HIGH),
        seconds=round(time.time() - t0, 1),
        summary=dict(maps=len(maps), placings=len(rows), meshes=len(by_mesh),
                     meshesUnread={m: v['error'] for m, v in meshes.items() if 'error' in v},
                     allLargeElements=spread([meshes[m]['elements'] for m in large]),
                     a4={k: dict(meshes=v['meshes'], met=v['met'], meshFlags=v['meshFlags'], elements=v['elements'],
                                 classes=v['classes'], withoutBodySetup=len(v['withoutBodySetup'])) for k, v in a4.items()},
                     a6={k: dict(meshes=v['meshes'], elements=v['elements'], none=v['none']) for k, v in a6.items()}),
        a4=a4, a6=a6)
    print(json.dumps(result['summary'], indent=1, default=str)[:12000])
    if args.output:
        args.output.write_text(json.dumps(result, indent=1, default=str) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
