"""EXP-120's project: a made floor broken by a rocket (KB-54, F-294; the holding floors plan's A1), on URB_Bar.

In the parking lot (floor 0), as the editor's tools make them, rooms like the main office of the report's map, each:
- a room four by three tiles: free-form made walls of the research outpost's
  outside wall (ROAlphaWallNorth, URB_ResearchOutpost XComDecoFracLevelActor_80), two storeys of separate walls (the
  ground storey from 0 to 200, the upper one from 200 to 392), anticlockwise from the south-west corner, a doorway in
  the second tile of the south side (x -1632 to -1536);
- a made floor over the whole room, the report's look: Core 512 SFloor B (donor URB_PoliceStation
  XComFracLevelActor_1), its plate 200 to 208;
- a made roof on the upper walls' tops (the research outpost's ROBetaRoof, URB_ResearchOutpost XComFracLevelActor_57),
  its plate 392 to 400;
- a building round the room: floor 1 from 0 to 208, floor 2 from 208 to 400, floor 3 (the roof's) from 400 to 592.
The rooms: A at x -1728 to -1344, y -1056 to -768 (its floor as the editor makes it: before the holding floors plan
it broke, since then it holds); with --breaking, B at x 768 to 1152, y -864 to -576, its floor and roof with Breaks in
battle (generated.breaksInBattle), over 2,000 units from A, past a rocket's reach.
Game tiles count from the map's corner (-2784, -1920, 0): tile centres at x -2736 + 96 i, y -1872 + 96 j.

Usage: exp120_project.py --store <projects folder> --builds <builds folder> [--breaking] [--build] [--quick]

The project is saved in the store given (a scratch store). The game and the cache are the settings'; URB_Bar,
URB_ResearchOutpost and URB_PoliceStation must have been opened in the editor."""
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
WALL = ('URB_ResearchOutpost', 'XComDecoFracLevelActor_80', 'FracturedStaticMeshComponent_201',
        'URB_ResearchOutpost_FRAC.Meshes.ROAlphaWallNorth_FRACTURED')
FLOOR = ('URB_PoliceStation', 'XComFracLevelActor_1', 'FracturedStaticMeshComponent_4',
         'ComKit_Meshes.Cores.Core_512SFloorB_FRACTURED')
ROOF = ('URB_ResearchOutpost', 'XComFracLevelActor_57', 'FracturedStaticMeshComponent_247',
        'URB_ResearchOutpost_FRAC.Meshes.ROBetaRoof_FRACTURED')
PROJECT = ('00000000-0000-4000-8000-000000e12000', 'EXP-120 holding floors')
Q = 16384
ROOMS = (('A', -1728.0, -1056.0, False), ('B', 768.0, -864.0, True))   # (label, x0, y0, breaks in battle)
W, D = 384.0, 288.0
DOORWAY = dict(z0=0.0, z1=160.0)


def sides(x0, y0):
    """(label, corner, yaw, length, doorway tile or None) of a room's four walls, anticlockwise from its south-west
    corner, a doorway in the second tile of its south side."""
    x1, y1 = x0 + W, y0 + D
    return (('S', (x0, y0), 0, W, 1), ('E', (x1, y0), Q, D, None), ('N', (x1, y1), 2 * Q, W, None),
            ('W', (x0, y1), 3 * Q, D, None))


STOREYS = ((16.0, -16.0, 184.0), (208.0, -8.0, 184.0))      # (location z, z0, z1): 0 to 200 and 200 to 392


def look(mesh):
    return dict(mesh=mesh, measure=1)


def piece(serial, donor, location, rotation, generated):
    package, actor, component, _ = donor
    return dict(id='00000000-0000-4000-8000-000000e120%02d' % serial, actor=PL + '%s_copy%d' % (actor, serial),
                **{'from': dict(package=package, level='base', actor=PL + actor)},
                components=[PL + actor + '.' + component], location=location, rotation=rotation, prefab=None,
                partner=None, generated=generated)


def added(rooms):
    out, serial = [], 0
    for k, (_, x0, y0, breaks) in enumerate(rooms):
        for storey, (z, z0, z1) in enumerate(STOREYS):
            for label, (x, y), yaw, length, door in sides(x0, y0):
                serial += 1
                # (room A's seeds as they were when it was the only room)
                wall = dict(x0=0.0, x1=length, openings=[], seed=12000 + 100 * k + serial, free=1, y0=-12.0, y1=12.0,
                            z0=z0, z1=z1, tall='repeat', look=look(WALL[3]))
                if door is not None and storey == 0:
                    wall['openings'] = [dict(x0=96.0 * door, x1=96.0 * door + 96.0, **DOORWAY)]
                out.append(piece(serial, WALL, [x, y, z], [0, yaw, 0], dict(kind='fracWall', version=5, wall=wall)))
        for donor, z, seed in ((FLOOR, 208.0, 12101 + 100 * k), (ROOF, 400.0, 12102 + 100 * k)):
            serial += 1
            slab = dict(x0=0.0, x1=W, y0=0.0, y1=D, holes=[], seed=seed, free=1, z0=-8.0, z1=0.0, look=look(donor[3]))
            out.append(piece(serial, donor, [x0, y0, z], [0, 0, 0], dict(kind='fracSlab', version=4, slab=slab,
                                                                         **({'breaksInBattle': True} if breaks else {}))))
    return out


def room_floors(x0, y0):
    return [[x0, y0, z0, x0 + W, y0 + D, z1] for z0, z1 in ((0.0, 208.0), (208.0, 400.0), (400.0, 592.0))]


def main():
    a = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    a.add_argument('--store', type=Path, required=True, help='the projects folder to save it in (a scratch one)')
    a.add_argument('--builds', type=Path, required=True, help='the builds folder to build it into (a scratch one)')
    a.add_argument('--breaking', action='store_true', help='room B too, its floor and roof breaking in battle')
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
    rooms = ROOMS if args.breaking else ROOMS[:1]
    pieces = added(rooms)
    buildings = [dict(id='00000000-0000-4000-8000-000000e120b%d' % (k + 1), name='EXP-120 room ' + label,
                      kind='building', cursorFloors=True, floors=[dict(boxes=[box]) for box in room_floors(x0, y0)])
                 for k, (label, x0, y0, _) in enumerate(rooms)]
    doc = dict(schema='xcom-map-workshop/project', schemaVersion=projects.SCHEMA_VERSION, id=project_id, name=name, mode='edit',
               source=dict(map=MAP, package=MAP + '.upk', sha256=sha, exporterVersion=scene['exporterVersion']),
               output=output, overrides=[], added=pieces, groups=[], buildings=buildings, nextSerial=len(pieces) + 1,
               view=dict(camera=[-1100, 900, -1500], target=[-1500, 0, -900]))
    if current and current.get('created'):
        doc['created'] = current['created']
    spec, report = compiler.compile_project(doc, scene, (), compiler.Library(s['cache'], game), ())
    print('compile ok' if report['ok'] else 'COMPILE ERRORS', [(e['code'], e['message'][:240]) for e in report['errors']])
    print('left out', [(e['code'], e['message'][:240]) for e in report['leftOut']])
    print('warnings', json.dumps([(w['code'], w['message'][:240]) for w in report['warnings']], indent=1))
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
