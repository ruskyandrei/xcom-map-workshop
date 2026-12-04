"""EXP-120's posts project: made walls meeting in an L, a T and a crossing, for the game check of the posts at their
joints (the holding floors plan, Part D), on URB_Bar.

In the parking lot (floor 0), away from EXP-120's room (x -1728 to -1344, y -1056 to -768), free-form made walls in
the office park's outside wall look (Wall ExtCROWN 256B, URB_IndustrialOffice XComDecoFracLevelActor_25), 24 thick,
on the tile edges:
- the L, east of the room: a wall from (-1152, -960) two tiles along x and one from the same corner three tiles along
  y, their ends mitred; a doorway in the second tile of the longer one (y -864 to -768), clear of the post;
- the T, east of the L: a wall from (-864, -960) three tiles along y, and a stem from its middle (-864, -768) two tiles
  along x, which stops against it;
- the crossing, west of the moving van: a wall from (-2592, -1056) four tiles along x and one from (-2400, -1248) four
  tiles along y, crossing in their middles.
The L and the T are two storeys of separate walls, as the office park's are (the ground storey from 0 to 200, the
upper one from 200 to 392), so each storey has its own posts, in line; the crossing's two walls are each one wall two
storeys tall (0 to 392), so its posts are cut at the storey between.
Game tiles count from the map's corner (-2784, -1920, 0): tile centres at x -2736 + 96 i, y -1872 + 96 j.

Usage: exp120_posts_project.py --store <projects folder> --builds <builds folder> [--build] [--quick]

The project is saved in the store given (a scratch store). The game and the cache are the settings'; URB_Bar and
URB_IndustrialOffice must have been opened in the editor."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
import build  # noqa: E402
import compiler  # noqa: E402
import outputnames  # noqa: E402
import projects  # noqa: E402
import settings as settings_module  # noqa: E402

MAP, PL = 'URB_Bar', 'TheWorld.PersistentLevel.'
WALL = ('URB_IndustrialOffice', 'XComDecoFracLevelActor_25', 'FracturedStaticMeshComponent_38',
        'ComKit_Meshes.Walls_ExtCROWN.Wall_ExtCROWN_256B_FRACTURED')
PROJECT = ('00000000-0000-4000-8000-000000e12100', 'EXP-120 joint posts')
Q, TILE = 16384, 96.0
DOORWAY = dict(z0=0.0, z1=160.0)
WALLS = (
    # (label, start, yaw, tiles long, doorway tile or None, separate storeys)
    ('L-x', (-1152.0, -960.0), 0, 2, None, True),
    ('L-y', (-1152.0, -960.0), Q, 3, 1, True),
    ('T-through', (-864.0, -960.0), Q, 3, None, True),
    ('T-stem', (-864.0, -768.0), 0, 2, None, True),
    ('X-x', (-2592.0, -1056.0), 0, 4, None, False),
    ('X-y', (-2400.0, -1248.0), Q, 4, None, False),
)
STOREYS = ((16.0, -16.0, 184.0), (208.0, -8.0, 184.0))      # (location z, z0, z1): 0 to 200 and 200 to 392
TALL = (16.0, -16.0, 376.0)                                 # one wall from 0 to 392


def look(mesh):
    return dict(mesh=mesh, measure=1)


def piece(serial, donor, location, rotation, generated):
    package, actor, component, _ = donor
    return dict(id='00000000-0000-4000-8000-000000e121%02d' % serial, actor=PL + '%s_copy%d' % (actor, serial),
                **{'from': dict(package=package, level='base', actor=PL + actor)},
                components=[PL + actor + '.' + component], location=location, rotation=rotation, prefab=None,
                partner=None, generated=generated)


def added():
    out, serial = [], 0
    for label, (x, y), yaw, tiles, door, storeys in WALLS:
        for storey, (z, z0, z1) in enumerate(STOREYS if storeys else (TALL,)):
            serial += 1
            wall = dict(x0=0.0, x1=TILE * tiles, openings=[], seed=12100 + serial, free=1, y0=-12.0, y1=12.0, z0=z0,
                        z1=z1, tall='repeat', look=look(WALL[3]))
            if door is not None and storey == 0:
                wall['openings'] = [dict(x0=TILE * door, x1=TILE * door + TILE, **DOORWAY)]
            out.append(piece(serial, WALL, [x, y, z], [0, yaw, 0], dict(kind='fracWall', version=5, wall=wall)))
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    a.add_argument('--store', type=Path, required=True, help='the projects folder to save it in (a scratch one)')
    a.add_argument('--builds', type=Path, required=True, help='the builds folder to build it into (a scratch one)')
    a.add_argument('--build', action='store_true')
    a.add_argument('--quick', action='store_true', help='with --build: without baking')
    args = a.parse_args()
    s = settings_module.load_settings()
    game = settings_module.resolve_game(s['game'])[0]
    if game is None:
        raise SystemExit('set the game install first')
    base = build.lwr_file(game, 'CookedPCConsole', MAP + '.upk')
    sha = build.sha256(base)
    export, scene = compiler.find_export(s['cache'], dict(source=dict(map=MAP, sha256=sha, exporterVersion=build.EXPORT_MINIMUM)),
                                         minimum=build.EXPORT_MINIMUM)
    print('base map %s (SHA-256 %s), export %s' % (base.name, sha[:12], export.parent.name))
    store = projects.ProjectStore(args.store)
    project_id, name = PROJECT
    try:
        current = store.load(project_id)
    except projects.ProjectError:
        current = None
    if current and outputnames.valid_output(current.get('output')):
        output = current['output']
    else:
        claims = outputnames.Claims(store.root, str(args.builds), [game])
        output = outputnames.allocate(name, claims.taken, outputnames.base_streams(game, MAP))
        output.pop('reason', None)
    pieces = added()
    doc = dict(schema='xcom-map-workshop/project', schemaVersion=projects.SCHEMA_VERSION, id=project_id, name=name, mode='edit',
               source=dict(map=MAP, package=MAP + '.upk', sha256=sha, exporterVersion=scene['exporterVersion']),
               output=output, overrides=[], added=pieces, groups=[], buildings=[], nextSerial=len(pieces) + 1,
               view=dict(camera=[-1500, 900, -1500], target=[-1700, 0, -950]))
    if current and current.get('created'):
        doc['created'] = current['created']
    spec, report = compiler.compile_project(doc, scene, (), compiler.Library(s['cache'], game), ())
    print('compile ok' if report['ok'] else 'COMPILE ERRORS', [(e['code'], e['message'][:240]) for e in report['errors']])
    print('left out', [(e['code'], e['message'][:240]) for e in report['leftOut']])
    print('warnings', json.dumps([(w['code'], w['message'][:240]) for w in report['warnings']], indent=1))
    # (the posts each wall has, as the compiler gives the Build: its copy's numbers)
    for o in spec.get('objects', []):
        for label, g in zip(o.get('labels') or [], o.get('generated') or []):
            if g and g.get('kind') == 'fracWall':
                print('  %-34s ends %-42s posts %s' % (label.split('.')[-1], json.dumps(g['wall'].get('ends')),
                                                        json.dumps(g['wall'].get('posts'))))
    if not report['ok'] or report['leftOut']:
        raise SystemExit(1)
    saved = store.save(project_id, doc, current['revision'] if current else 0)
    print('saved %s as revision %d (%s): builds as %s' % (name, saved['revision'], saved['file'], output['shipAs']))
    if not args.build:
        return
    try:
        m = build.Build(build.BuildInputs(store.path(project_id), s['cache'], args.builds, game, s['udk'],
                                          quick=args.quick)).run()
    except build.BuildError as error:
        raise SystemExit('build failed: %s' % error)
    print(json.dumps({k: m.get(k) for k in ('buildId', 'variant', 'quick', 'seconds')}))


if __name__ == '__main__':
    main()
