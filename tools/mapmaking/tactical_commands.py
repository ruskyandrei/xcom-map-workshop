"""Read-only tactical queries over the workspace's current verified build or ready prefab stage."""
import contextlib

import paths
paths.use('shapes', 'bake', 'upk', 'viewer', 'editor')
import build_checks
from command_results import Result, Stop, UNAVAILABLE, USAGE
import project_checks
from tactical_grid import Grid
from tactical_queries import query
from tactical_source import identity
import workspace


def run_tactical(args):
    if bool(args.key) == bool(args.prefab):
        raise Stop(USAGE, 'Give one map key or --prefab <name>.')
    ws = workspace.current(args)
    context = (contextlib.nullcontext(build_checks.PrefabBuild(ws, args.prefab)) if args.prefab else
               project_checks.BuiltRun(ws, args.key))
    with context as build:
        result = Result(args.command_name, args.key or args.prefab)
        build.label(result)
        placement = dict(translation=build.shift, tile=build.tile) if args.prefab else None
        info = identity(build.manifest, args.mission, placement)
        try:
            grid = Grid.read(build.upk)
        except (ValueError, OSError, KeyError, IndexError) as exc:
            raise Stop(UNAVAILABLE, 'Cannot read this grid: %s' % exc, code='no-grid') from exc
        params = dict(vars(args), op=args.subcommand)
        try:
            if params.get('landing'):
                import play_checks_map
                from types import SimpleNamespace
                spots = play_checks_map.landing_tiles(build.document, build.scene, SimpleNamespace(m=grid.m, floors=grid.standing))
                params['from'] = next((t for z,n,t,_ in spots if [z,n] == params['landing']), None)
                if not params['from']:
                    raise ValueError('No floor under this landing slot.')
            answer = query(grid, params)
        except ValueError as exc:
            raise Stop(USAGE, str(exc)) from exc
        result.data.update(source=info, current=True, gameTested=False, result=answer)
        result.summary = '%s · %s base package · %s stops · %s' % (
            info['variant'], info['mode'], len(grid.stops), answer.get('status', answer.get('coverReason', args.subcommand)))
        result.next = 'mapmaker tactical tile %s %d %d %d --json' % (
            '--prefab "%s"' % args.prefab if args.prefab else args.key, *min(grid.stops)) if grid.stops else None
        build.finish(result)
        if result.status:
            result.data.update(current=False, result=None)
            info['current'] = False
        return result


def add_commands(commands):
    commands.group('tactical', 'Inspect the current built grid. Quick builds work. No save, build or game launch.')
    for op, text in [('scan', 'Review one grid level or all stops for sight, flanks, exposure or bottlenecks'),
                     ('route', 'Least-cost directed soldier path, optionally via a stop'),
                     ('range', 'Stops reached within two movement-cost budgets'),
                     ('pair', 'Predict a grounded shot from shooter to target using stored sight and native flank rules'),
                     ('summary', 'Read grid size, level counts and source identity'),
                     ('tile', 'Read a standing surface, directional cover and soldier links')]:
        p = commands.leaf(op, run_tactical, text, group='tactical')
        p.add_argument('key', nargs='?', help='workspace map key')
        p.add_argument('--prefab', help='newest matching ready test, in stage tile coordinates')
        p.add_argument('--mission', help='label the mission context. Only the base package is predicted')
        if op == 'scan':
            direction = p.add_mutually_exclusive_group(required=True)
            direction.add_argument('--from', type=int, nargs=3, help='fixed shooter or movement start')
            direction.add_argument('--to', type=int, nargs=3, help='fixed inspected target')
            p.add_argument('--only', choices=('visible','flanks','bottlenecks','exposure'), required=True)
            p.add_argument('--basis', choices=('stored','predicted','walking'), default='stored')
            p.add_argument('--budgets', type=float, nargs=2, help='limit sight or exposure to reachable stops')
            p.add_argument('--level', type=int, help='one zero-based grid level')
            p.add_argument('--metres', type=float, default=27)
            p.add_argument('--occupied', type=int, nargs=3)
        if op in ('route', 'range'):
            start = p.add_mutually_exclusive_group(required=True)
            start.add_argument('--from', type=int, nargs=3, help='starting tile')
            start.add_argument('--landing', type=int, nargs=2, help='landing zone and soldier number, both from one')
            p.add_argument('--budgets', type=float, nargs=2, default=[6,14], help='first stop and total cost limits')
            p.add_argument('--basis', choices=('stored','predicted','walking'), default='stored',
                           help='package, reconstructed soldier graph or reciprocal starting links')
            p.add_argument('--occupied', nargs=3, type=int)
        if op == 'route':
            p.add_argument('--to', nargs=3, type=int, required=True)
            stops = p.add_mutually_exclusive_group()
            stops.add_argument('--via', nargs=3, type=int, help='require this legal stop')
            stops.add_argument('--suggest', action='store_true', help='look for cover facing the destination')
        if op == 'pair':
            p.add_argument('--from', nargs=3, type=int, required=True, help='standing shooter tile')
            p.add_argument('--to', nargs=3, type=int, required=True, help='fixed target tile')
            p.add_argument('--both-directions', dest='bothDirections', action='store_true')
            p.add_argument('--metres', type=float, default=27, help='ordinary sight radius in metres')
            p.add_argument('--occupied', nargs=3, type=int, help='temporary blocked step-out')
        if op == 'tile':
            p.add_argument('tile', nargs=3, type=int, metavar='N', help='i j level (zero based)')
            p.add_argument('--explain', action='store_true', help='trace collision and compare predicted links')
