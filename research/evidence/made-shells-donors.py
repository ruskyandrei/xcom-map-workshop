"""Read-only audit A1 of the made shells plan (private/plans/todo/made-shells-plan.md, section 9): which placed pieces a
made shell can be cloned from in every base map, and what their meshes' collision flags would give.

A shell is a copy of a donor, as a made ground shape is (tools/bake/frac_walls.py, add_walls' ground branch): a level
actor of GROUND_CLASSES (XComLevelActor, StaticMeshActor, XComOpacityFadeLevelActor) in the persistent level that
saves its own StaticMeshComponent (donor_component), whose mesh (the component's StaticMesh, its own or its
archetype's) is a StaticMesh export of the map that gen_mesh.read reads, with a BodySetup export (add_walls copies
the donor mesh's BodySetup entry for the made one), and a component whose frame lightmap_texels.world_matrix reads
(no Absolute* flags). The made mesh is written on the donor's decoded mesh as a template with two half-float texture
channels (made_mesh.assemble refuses another layout; frac_slab.two_channels rewrites a donor's other layout, so such
a donor still serves: counted apart). A StaticMeshActor is retyped XComLevelActor (frac_walls.retype_ground_copy),
which needs the map's XComGame package (counted).

For every base map the install lists (tools/viewer/library.py donors, role base), or the maps named with --maps,
each donor placing is read, and each donor mesh once a map: its name, class of the actors placing it, vertices,
LODs, texture channels and whether full floats, its BodySetup's elements (convex, box, sphere, capsule), its own
saved UseSimpleRigidBodyCollision, UseSimpleLineCollision and UseSimpleBoxCollision (not saved: the engine's
default, true: tile_world.MeshCollision and viewer/collision.py read it so; StaticMesh has no script default
object), and LightMapCoordinateIndex.

Then: the meshes by how many maps hold a donor of them; the fewest meshes that cover every map (greedy, preferring a
mesh already in two half-float channels with one LOD and the fewest vertices, then an XComLevelActor placing); for
each map its donor count and its best donor (an XComLevelActor with a two-channel mesh first, then the smallest);
and what each donor mesh's flags would have given a copy that kept them (a line or box check meeting the made mesh's
drawn triangles where a flag is false, tile_world's notes) against what a shell saves (both true).

  python -B research/evidence/made-shells-donors.py [--maps CB2_MP_Blank LSmallScout_River] [--output <file.json>]
         [--verbose]

Prints the summary; --output writes the JSON. No game file is written.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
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
import tile_world  # noqa: E402

GROUND_CLASSES = ('XComLevelActor', 'StaticMeshActor', 'XComOpacityFadeLevelActor')     # frac_walls.GROUND_CLASSES
FLAGS = ('UseSimpleRigidBodyCollision', 'UseSimpleLineCollision', 'UseSimpleBoxCollision')
# the placing's own switches as the game loads them (tile_world.Resolver: the actor's or component's value, else its
# archetype's, else the class default's): a donor that draws, casts shadows and collides is the plainer clone
COMPONENT_SWITCHES = ('CastShadow', 'CollideActors', 'BlockRigidBody', 'HiddenGame', 'bAcceptsLights')
ACTOR_SWITCHES = ('bHidden', 'bCollideActors', 'bWorldGeometry')
SHELL_MAPS = ('CB2_MP_Blank', 'LSmallScout_River', 'LSmallScout_Rivervalley', 'CsmallScout_Farm', 'CSmallScout_Badlands',
              'CSmallScout_DirtRoad', 'CSmallScout_Marshlands', 'CSmallScout_NukedCity', 'CSmallScout_Quagmire',
              'CSmallScout_Roadhouse')


def elements(p, body):
    """{convex, box, sphere, capsule} counts of a BodySetup's AggGeom."""
    out = dict(convex=0, box=0, sphere=0, capsule=0)
    agg = p.own(body, 'AggGeom') if body > 0 else None
    if not isinstance(agg, (bytes, bytearray)):
        return out
    geom = p.tagged(Reader(agg))
    for key, name in (('ConvexElems', 'convex'), ('BoxElems', 'box'), ('SphereElems', 'sphere'), ('SphylElems', 'capsule')):
        out[name] = len(p.structs(geom.get((key, 0), {}).get('value')))
    return out


def xcomgame_package(p):
    """Whether the map holds XComGame as a package (an import or an export at the top), which retyping needs."""
    if any(i['cls'] == 'Package' and i['name'] == 'XComGame' for i in p.imports):
        return True
    return any(p.cls(i) == 'Package' and p.name(i) == 'XComGame' and p.exports[i - 1]['outer'] == 0
               for i in range(1, len(p.exports) + 1))


def mesh_record(p, mi):
    m = gen_mesh.read(p, mi)
    lod = m['lods'][0]
    body = p.own(mi, 'BodySetup') or m['bodySetup']
    rec = dict(vertices=len(lod['positions']), triangles=len(lod['indices'][1]) // 3, lods=len(m['lods']),
               channels=lod['texcoords'], fullUVs=bool(lod['fullUVs']), sections=len(lod['sections']),
               bodySetup=bool(body and body > 0), elements=elements(p, body) if body and body > 0 else None,
               lightmapIndex=p.own(mi, 'LightMapCoordinateIndex'),
               size=[round(2 * v, 1) for v in m['bounds'][3:6]])
    for f in FLAGS:
        rec[f] = p.own(mi, f)
    rec['template'] = 'two half-float' if lod['texcoords'] == 2 and not lod['fullUVs'] else 'rewritten (two_channels)'
    return rec


def run_map(name, path):
    p = Package(path)
    rv = tile_world.Resolver(p)
    level = p.by_name.get('TheWorld.PersistentLevel')
    meshes, donors, refused = {}, [], Counter()
    for i in range(1, len(p.exports) + 1):
        if p.exports[i - 1]['outer'] != level:
            continue
        cls = p.cls(i)
        if cls not in GROUND_CLASSES:
            continue
        comp = p.own(i, 'StaticMeshComponent') or 0
        if not comp:
            refused['no StaticMeshComponent of its own'] += 1
            continue
        mi = p.own(comp, 'StaticMesh') or p.effective(comp, 'StaticMesh', None)
        if not mi or mi < 0 or p.cls(mi) != 'StaticMesh':
            refused['its mesh is not a StaticMesh export of the map'] += 1
            continue
        try:
            lightmap_texels.world_matrix(p, comp)
        except ValueError:
            refused['an Absolute* frame'] += 1
            continue
        mn = p.name(mi)
        if mn not in meshes:
            try:
                meshes[mn] = mesh_record(p, mi)
            except (ValueError, struct.error, IndexError) as err:
                meshes[mn] = dict(error='%s: %s' % (type(err).__name__, err))
        rec = meshes[mn]
        if 'error' in rec:
            refused['its mesh does not read'] += 1
            continue
        if not rec['bodySetup']:
            refused['its mesh has no BodySetup'] += 1
            continue
        switches = {k: rv.value(comp, k) for k in COMPONENT_SWITCHES}
        switches.update({k: rv.value(i, k) for k in ACTOR_SWITCHES})
        donors.append(dict(actor=p.name(i).split('.')[-1], cls=cls, mesh=mn, switches=switches,
                           plain=plain(switches),
                           scale=scale_of(lightmap_texels.world_matrix(p, comp))))
    return dict(meshes=meshes, donors=donors, refused=dict(refused), xcomGame=xcomgame_package(p))


def scale_of(m):
    """A placing's scale on each of its own axes (its matrix's columns' lengths), the first negative where it
    mirrors."""
    s = [round(float(v), 3) for v in np.linalg.norm(m[:3, :3], axis=0)]
    return [-s[0]] + s[1:] if np.linalg.det(m[:3, :3]) < 0 else s


def not_plain(switches):
    """The switches that make a placing not plain (plain())."""
    out = [k for k in ('CastShadow', 'CollideActors', 'bCollideActors') if not switches[k]]
    out += [k for k in ('HiddenGame', 'bHidden') if switches[k]]
    out += ['bAcceptsLights'] if switches['bAcceptsLights'] is False else []
    return out


def plain(switches):
    """Whether a placing draws in the game, casts shadows, takes lights and collides (its clone then needs no switch
    turned)."""
    return bool(switches['CastShadow'] and switches['CollideActors'] and not switches['HiddenGame']
                and switches['bAcceptsLights'] is not False and not switches['bHidden'] and switches['bCollideActors'])


def kept_would_give(rec):
    """What a copy keeping this mesh's flags would meet, and what a shell meets (both true)."""
    line = rec.get('UseSimpleLineCollision')
    box = rec.get('UseSimpleBoxCollision')
    return dict(line='drawn triangles' if line is False else 'simple collision',
                box='drawn triangles' if box is False else 'simple collision',
                rigidBody='drawn triangles' if rec.get('UseSimpleRigidBodyCollision') is False else 'simple collision')


def preference(rec, classes, plainly=True):
    return (not plainly, rec['template'] != 'two half-float', rec['lods'] != 1, 'XComLevelActor' not in classes,
            rec['vertices'])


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
    per_map = {}
    mesh_maps = defaultdict(set)
    mesh_rec = {}
    mesh_classes = defaultdict(Counter)
    mesh_plain = defaultdict(set)      # the maps where a placing of the mesh is plain
    mesh_why = defaultdict(Counter)     # the switches that make its placings not plain
    refused = Counter()
    for name, path in maps:
        t = time.time()
        r = run_map(name, path)
        per_map[name] = r
        refused.update(r['refused'])
        for d in r['donors']:
            mesh_maps[d['mesh']].add(name)
            mesh_classes[d['mesh']][d['cls']] += 1
            if d['plain']:
                mesh_plain[d['mesh']].add(name)
            mesh_why[d['mesh']].update(not_plain(d['switches']))
            mesh_rec.setdefault(d['mesh'], r['meshes'][d['mesh']])
        if args.verbose:
            print('%-28s %5.1fs donors %4d meshes %3d' % (name, time.time() - t, len(r['donors']),
                                                      len({d['mesh'] for d in r['donors']})), flush=True)
    # the fewest meshes covering every map (greedy), by plain placings first, then by any
    cover = []
    for pool, how in ((mesh_plain, 'plain'), (mesh_maps, 'any')):
        left = {n for n in per_map if per_map[n]['donors']} - {n for c in cover for n in c['mapsNew']}
        while left:
            best = min(pool, key=lambda m: (-len(pool[m] & left), preference(mesh_rec[m], mesh_classes[m]), m))
            gain = pool[best] & left
            if not gain:
                break
            cover.append(dict(mesh=best, maps=len(gain), placing=how, mapsNew=sorted(gain)))
            left -= gain
    # the same by any placing, plain or not (a shell sets its own switches; what else a clone keeps of its donor
    # is the coordinator's to judge)
    any_cover, left = [], {n for n in per_map if per_map[n]['donors']}
    while left:
        best = min(mesh_maps, key=lambda m: (-len(mesh_maps[m] & left), preference(mesh_rec[m], mesh_classes[m]), m))
        gain = mesh_maps[best] & left
        if not gain:
            break
        any_cover.append(dict(mesh=best, maps=len(gain), mapsNew=sorted(gain)))
        left -= gain
    widest = sorted(mesh_maps, key=lambda m: (-len(mesh_maps[m]), preference(mesh_rec[m], mesh_classes[m]), m))
    flag_counts = Counter()
    for m, rec in mesh_rec.items():
        flag_counts[tuple('%s=%s' % (f.replace('UseSimple', '').replace('Collision', ''),
                                     'unsaved' if rec[f] is None else rec[f]) for f in FLAGS)] += 1
    by_map = {}
    for name, r in sorted(per_map.items()):
        ds = r['donors']
        best = min(ds, key=lambda d: preference(r['meshes'][d['mesh']], {d['cls']}, d['plain']) + (d['actor'],))             if ds else None
        by_map[name] = dict(donors=len(ds), meshes=len({d['mesh'] for d in ds}),
                            classes=dict(Counter(d['cls'] for d in ds)), refused=r['refused'], xcomGame=r['xcomGame'],
                            best=dict(best, record=r['meshes'][best['mesh']],
                                      keptFlagsWouldMeet=kept_would_give(r['meshes'][best['mesh']])) if best else None)
    shell_maps = {}
    for name in SHELL_MAPS:
        r = per_map.get(name)
        if not r:
            continue
        ranked = sorted(r['donors'], key=lambda d: preference(r['meshes'][d['mesh']], {d['cls']}, d['plain']) + (d['actor'],))
        seen, rows = set(), []
        for d in ranked:
            if d['mesh'] in seen:
                continue
            seen.add(d['mesh'])
            rec = r['meshes'][d['mesh']]
            rows.append(dict(d, vertices=rec['vertices'], lods=rec['lods'], template=rec['template'],
                             flags={f: rec[f] for f in FLAGS}, elements=rec['elements'], size=rec['size']))
            if len(rows) == 8:
                break
        shell_maps[name] = rows
    result = dict(
        scope='Read-only: %d base maps of the install, their persistent levels\' placed %s with a StaticMeshComponent '
              'of their own; nothing written to the game' % (len(per_map), ', '.join(GROUND_CLASSES)),
        seconds=round(time.time() - t0, 1),
        summary=dict(maps=len(per_map), mapsWithDonors=sum(1 for r in per_map.values() if r['donors']),
                     mapsWithout=sorted(n for n, r in per_map.items() if not r['donors']),
                     donors=sum(len(r['donors']) for r in per_map.values()), meshes=len(mesh_rec),
                     refused=dict(refused.most_common()),
                     templates=dict(Counter(r['template'] for r in mesh_rec.values())),
                     meshFlags={' '.join(k): v for k, v in flag_counts.most_common()},
                     meshesWithAFalseFlag=sorted(m for m, r in mesh_rec.items() if any(r[f] is False for f in FLAGS)),
                     mapsWithoutXComGamePackage=sorted(n for n, r in per_map.items() if not r['xcomGame']),
                     fewestToCoverAll=[dict(mesh=c['mesh'], maps=c['maps'], placing=c['placing']) for c in cover],
                     fewestToCoverAllAnyPlacing=[dict(mesh=c['mesh'], maps=c['maps'], mapsNew=c['mapsNew'] if c['maps'] < 12 else None)
                                                 for c in any_cover],
                     widest=[dict(mesh=m, maps=len(mesh_maps[m]), mapsPlain=len(mesh_plain[m]),
                                  notPlainBecause=dict(mesh_why[m]),
                                  classes=dict(mesh_classes[m]), **{
                         k: mesh_rec[m][k] for k in ('vertices', 'lods', 'template', 'size', 'elements') + FLAGS})
                             for m in widest[:25]]),
        cover=cover,
        coverAnyPlacing=any_cover,
        shellMaps=shell_maps,
        byMap=by_map,
        meshes={m: dict(rec, maps=len(mesh_maps[m]), mapsPlain=len(mesh_plain[m]), classes=dict(mesh_classes[m]),
                        keptFlagsWouldMeet=kept_would_give(rec)) for m, rec in sorted(mesh_rec.items())})
    s = result['summary']
    print(json.dumps({k: v for k, v in s.items() if k not in ('widest', 'meshesWithAFalseFlag')}, default=str))
    for w in s['widest'][:12]:
        print('  %-62s maps %3d plain %3d %s %s v%d %s' % (w['mesh'], w['maps'], w['mapsPlain'], w['template'],
                                                     w['size'], w['vertices'], w['elements']))
    for name, rows in shell_maps.items():
        print(name, [(r['actor'], r['mesh'], r['vertices'], r['template']) for r in rows[:3]])
    if args.output:
        args.output.write_text(json.dumps(result, indent=1, default=str) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
