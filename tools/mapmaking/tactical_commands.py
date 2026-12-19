"""Read-only tactical queries over the workspace's current verified build or ready prefab stage."""
import contextlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import uuid

import paths
paths.use('shapes', 'bake', 'upk', 'viewer', 'editor')
import build_checks
from command_results import CONFLICT, Result, Stop, UNAVAILABLE, USAGE
import project_checks
from tactical_grid import Grid
from tactical_queries import query
from tactical_source import identity, same_prefab
import workspace


def overlay(ws, build, args, grid, answer):
    """Open the installed editor only by explicit request. Check the displayed build and verdict."""
    from page_runner import PageSession
    from tile_pair import lifted_point
    import workspace_server
    target = args.tile if args.subcommand == 'tile' else args.to
    points = [target] + ([getattr(args, 'from')] if args.subcommand == 'pair' else [])
    if any(tuple(t) not in grid.standing for t in points):
        raise Stop(USAGE, 'Overlay capture needs a floor at each endpoint.')
    if args.subcommand == 'pair' and answer['coverReason'] == 'invalid-destination':
        raise Stop(USAGE, 'Overlay capture needs two distinct destinations.')
    offset = build.tile if args.prefab else [0,0]
    translation = build.shift if args.prefab else [0,0,0]
    with workspace_server.session(ws, timeout=600) as client, PageSession(client) as session:
        if args.prefab:
            session.open(None, prefab=build.record['prefab']['id'])
            folder = build.folder
        else:
            session.open(build.document['source']['map'], project=build.document['id'], mission=args.mission)
            folder = build.run.folder
        page = session.page
        page.keyboard.press('Shift+v')
        page.wait_for_function("!document.querySelector('#tacReady').hidden || document.querySelector('#tacActions').innerText.includes('Retry')",
                               timeout=60000)
        panel = page.locator('#tacticalPanel')
        if panel.get_attribute('data-build') != build.manifest['buildId']:
            raise Stop(CONFLICT, 'The editor has no matching overlay. ' + panel.inner_text())
        lifts = [getattr(args, 'toLift', 0), getattr(args, 'fromLift', 0)]
        session.run("""
          const [a,b] = arg, v = viewer, k = v.controls, c = v.camera;
          const d = Math.max(750, 1.5*Math.hypot(...a.map((x,i)=>x-b[i])));
          k.target.set((a[0]+b[0])/2 + d*.07,(a[2]+b[2])/2,(a[1]+b[1])/2);
          c.position.copy(k.target); c.position.y += d; c.position.z += d*.48;
          k.update();
        """, [[v-translation[i] for i,v in enumerate(lifted_point(grid, tuple(t), lift))]
              for t, lift in zip([target, points[-1]], lifts)])

        def pick(tile):
            page.fill('#tacCoords', ','.join(str(v - (offset[i] if i < 2 else 0)) for i, v in enumerate(tile)))
            page.press('#tacCoords','Enter')

        page.click('#tacDetails summary')
        pick(target)
        page.wait_for_function("t=>document.querySelector('#tacticalPanel').dataset.tile===String(t)", arg=target)
        if args.subcommand == 'pair':
            page.fill('#tacRadius',str(args.metres))
            page.locator('#tacRadius').blur()
            if args.occupied:
                page.click('#tacOccupy')
                pick(args.occupied)
                page.wait_for_function("document.querySelector('#tacOccupy').textContent.startsWith('Free ')")
            pick(points[-1])
            page.wait_for_function("document.querySelector('#tacticalPanel').dataset.pair")
            for field, lift in zip(['#tacTargetLift', '#tacShooterLift'], lifts):
                if lift:
                    page.fill(field, str(lift))
                    page.locator(field).blur()
                    page.wait_for_function("document.querySelector('#tacticalPanel').dataset.pair")
            shown = json.loads(panel.get_attribute('data-pair'))
            expected = json.loads(json.dumps({k:v for k,v in answer.items() if k != 'reverse'}))
            if shown != expected:
                raise Stop(CONFLICT, 'The displayed shot changed. No overlay captured.')
        page.click('#tacDetails summary')
        session.settle()
        if panel.get_attribute('data-build') != build.manifest['buildId']:
            raise Stop(CONFLICT, 'The displayed package changed.')
        return session.shot(folder / ('tactical-' + uuid.uuid4().hex[:12] + '.png'))


def verify_stage(build):
    """Also bind the recorded translation to the ready job and the saved prefab to its snapshot."""
    import prefab_tests
    import prefabs
    folder = build.package.parent.parent
    try:
        job = prefab_tests.read(folder / 'test.json')
        snapshot = prefab_tests.read(folder / 'snapshot.json')
        saved = prefabs.PrefabStore(build.ws.prefabs).load(build.record['prefab']['id'])
        placement = job.get('placement') or {}
        if (job.get('id') == build.test and job.get('phase') == 'ready'
                and job.get('buildId') == build.manifest['buildId']
                and job.get('snapshotHash') == prefab_tests.sha(snapshot) == build.record['snapshotHash']
                and job.get('projectHash') == prefab_tests.sha(build.document)
                and placement.get('translation') == build.shift and placement.get('tile') == build.tile
                and same_prefab(saved, snapshot)):
            return
    except (OSError, ValueError, KeyError, prefab_tests.ProjectError):
        pass
    raise Stop(CONFLICT, 'The saved prefab, test or stage placement changed. Prepare a new test.', code='stale-test')


def stage_grid(build):
    import installs
    import publication
    verify_stage(build)
    with TemporaryDirectory(prefix='tactical-') as tmp:
        copy = Path(tmp) / build.upk.name
        with publication.guard(build.package.parent, build.manifest['variant']):
            copy.write_bytes(build.upk.read_bytes())
            if installs.sha256(copy) != build.record['files'][build.upk.name]:
                raise Stop(CONFLICT, 'This prefab stage was replaced.', code='stale-test')
        return Grid.read(copy)


def local_result(value, offset, shift, field=None):
    """Coordinates of query evidence in the builder. Normals, directions, costs and levels do not move."""
    if isinstance(value, dict):
        result = {}
        for k,v in value.items():
            # Collision probe endpoints and link traversal points are world positions.
            name = 'world' if (field == 'probe' and k in ('start','end') or k == 'at' and 'piece' in value
                               or k == 'via' and 'action' in value) else k
            if (k == 'z' and field == 'ground' or k == 'floor' and 'lateral' in value) and type(v) in (float,int):
                result[k] = v - shift[2]
            else:
                result[k] = local_result(v, offset, shift, name)
        return result
    if isinstance(value, (list,tuple)):
        if len(value) == 3 and all(type(v) in (int,float) for v in value):
            if field in ('tile','tiles','start','end','from','to','via','eye','next','examples','openPatches',
                         'occupied','firingTile','failedLeg','holder','at'):
                return [value[0]-offset[0],value[1]-offset[1],value[2]]
            if field in ('location','coverLocation','wall','point','corner','world'):
                return [v-shift[i] for i,v in enumerate(value)]
        return [local_result(v, offset, shift, field) for v in value]
    return value


def describe(op, answer):
    """Put the actual conclusion in the default text answer as well as the JSON evidence."""
    if op == 'ramps':
        return ('%(sampledRampTiles)d/%(rampTiles)d ramp tiles · %(checkedPairs)d pairs' % answer
                + ' · %(oneWay)d one-way · %(blockedBoth)d blocked both ways · %(unknown)d unknown' % answer['counts'])
    if op == 'pair':
        origin = answer.get('firingTile')
        firing = ' · fires from %s (%s)' % (list(origin), answer['shooterLean']) if origin and answer['shooterLean'] != 'none' else ''
        return 'sight %s · flank %s · %s (%s)%s' % (
            answer['los'], answer['flank'], answer['effectiveCover'],
            answer.get('selectedFace') if answer['coverReason'] == 'facing-shooter' else answer['coverReason'], firing)
    if op == 'tile':
        return '%s · %s' % (answer['status'], ', '.join(f['face'] + ' ' + f['height'] for f in answer.get('faces', [])) or 'no shields')
    if op == 'route' and answer.get('legs'):
        return 'cost ' + ' + '.join('%.2f' % l['cost'] for l in answer['legs']) + (' · over budget' if not answer['withinBudget'] else '')
    if op == 'range' and answer.get('status') == 'ok':
        return '%d stops within the total limit' % len(answer['tiles'])
    if op == 'scan':
        return '%s · %d matches from %d stops' % (answer['only'], sum(bool(r.get('matches', True)) for r in answer['tiles']),
                                                 answer['denominator'])
    if op == 'summary':
        return ' × '.join(str(n) for n in answer['dims'])
    return answer.get('reason', answer.get('status', op))


def review_ramps(result, answer, selector):
    """Show a reproducible example even in the short answer. Keep incomplete evidence separate."""
    unsampled = answer['unsampled']
    if not answer['rampTiles']:
        result.skip('ramp-tiles', 'No floor tiles carry the ramp flag. Check intended shots with tactical pair.')
    elif unsampled['count']:
        result.skip('ramp-lanes', '%d ramp tiles had no qualifying walk between stops. Check their links.'
                    % unsampled['count'])
        result.next = 'mapmaker tactical tile %s %d %d %d --explain --json' % (selector, *unsampled['examples'][0])
    if answer['counts']['unknown']:
        result.skip('ramp-unknown', 'Sight was unresolved for %d pairs. Check the reasons in --json.'
                    % answer['counts']['unknown'])
    if answer['candidates']:
        first = answer['candidates'][0]
        if first['kind'] != 'unknown':
            result.judge('ramp-sight', 'Review candidates in --json. Rails or other pieces can block sight.')
        result.next = ('mapmaker tactical pair %s --from %d %d %d --to %d %d %d --both-directions --json'
                       % (selector, *first['from'], *first['to']))


def run_tactical(args):
    if bool(args.key) == bool(args.prefab):
        raise Stop(USAGE, 'Give one map key or --prefab <name>.')
    if args.prefab_space and not args.prefab:
        raise Stop(USAGE, '--prefab-space requires --prefab.')
    ws = workspace.current(args)
    context = (contextlib.nullcontext(build_checks.PrefabBuild(ws, args.prefab)) if args.prefab else
               project_checks.BuiltRun(ws, args.key))
    with context as build:
        result = Result(args.command_name, args.key or args.prefab)
        build.label(result)
        placement = dict(translation=build.shift, tile=build.tile) if args.prefab else None
        info = identity(build.manifest, args.mission, placement)
        try:
            grid = stage_grid(build) if args.prefab else Grid.read(build.upk)
        except (ValueError, OSError, KeyError, IndexError) as exc:
            raise Stop(UNAVAILABLE, 'Cannot read this grid: %s' % exc, code='no-grid') from exc
        params = dict(vars(args), op=args.subcommand)
        if args.prefab_space:
            if not build.tile:
                raise Stop(UNAVAILABLE, 'This test has no prefab tile offset. Prepare a fresh test.')
            for key in ('from','to','tile','via','occupied'):
                if params.get(key):
                    x,y,z = params[key]
                    params[key] = [x + build.tile[0], y + build.tile[1], z]
            info['coordinates'] = 'prefab'
        try:
            if params.get('landing'):
                import play_checks_map
                from types import SimpleNamespace
                spots = play_checks_map.landing_tiles(build.document, build.scene, SimpleNamespace(m=grid.m, floors=grid.standing))
                params['from'] = next((t for z,n,t,_ in spots if [z,n] == params['landing']), None)
                if not params['from']:
                    raise ValueError('No floor under this landing slot.')
            if args.subcommand == 'ramps':
                from tactical_ramps import scan_ramps
                answer = scan_ramps(grid, args.basis)
            else:
                answer = query(grid, params)
        except ValueError as exc:
            raise Stop(USAGE, str(exc)) from exc
        shown = local_result(answer, build.tile, build.shift) if args.prefab_space else answer
        inputs = {k:v for k,v in vars(args).items() if k in (
            'tile','from','to','via','only','metres','profile','occupied','basis','level','budgets','suggest',
            'bothDirections','explain','mission','landing','prefab_space','fromLift','toLift','mobility','mobilityTiles') and v is not None}
        result.data.update(source=info, current=True, gameTested=False, result=shown, inputs=inputs)
        result.summary = '%s · %s %s · %s stops · %s' % (
            info['variant'], info['mode'], 'test stage' if args.prefab else 'base package', len(grid.stops),
            describe(args.subcommand, shown))
        if info['omissions']:
            result.warn('partial-build', '%d records were omitted. See source.omissions.' % len(info['omissions']))
        selector = '--prefab "%s"' % args.prefab if args.prefab else args.key
        if args.prefab_space:
            selector += ' --prefab-space'
        if args.subcommand == 'ramps':
            review_ramps(result, shown, selector)
        elif grid.stops:
            t = params.get('tile') or params.get('to') or params.get('from') or min(grid.stops)
            if args.prefab_space:
                t = local_result(t, build.tile, build.shift, 'tile')
            result.next = 'mapmaker tactical tile %s %d %d %d --explain --json' % (selector, *t)
        if getattr(args, 'overlay', False):
            from argparse import Namespace
            result.keep(overlay(ws, build, Namespace(**params), grid, answer), 'Tactical Preview in the editor')
        if args.prefab:
            verify_stage(build)
        build.finish(result)
        if result.status:
            result.data.update(current=False, result=None)
            info['current'] = False
        return result


def add_commands(commands):
    commands.group('tactical', 'Inspect movement, sight and ramps on the current built grid. Quick builds work. '
                   'No save, build or game launch.')
    for op, text in [('scan', 'Review one grid level or all stops for sight, flanks, exposure or bottlenecks'),
                     ('ramps', 'Check sight both ways along ramps and stairs, up to six straight walking steps. '
                               'Review candidates with --json. Rails and other pieces may explain blocked shots.'),
                     ('route', 'Least-cost directed soldier path, optionally via a stop'),
                     ('range', 'Show move and dash reach for soldier mobility or explicit cost limits'),
                     ('pair', 'Predict sight and shot type with straight or diagonal cover, optionally lifting either endpoint'),
                     ('summary', 'Read grid size, level counts and source identity'),
                     ('tile', 'Read a standing surface, directional cover and soldier links')]:
        p = commands.leaf(op, run_tactical, text, group='tactical')
        p.add_argument('key', nargs='?', help='workspace map key')
        p.add_argument('--prefab', help='newest matching ready test, in stage tile coordinates')
        p.add_argument('--prefab-space', action='store_true', help='use builder tile numbers and world positions instead of stage coordinates')
        p.add_argument('--mission', help='label the mission context. Only the base package is predicted')
        if op in ('tile', 'pair'):
            p.add_argument('--overlay', action='store_true', help='also capture the displayed overlay in this workspace (needs a browser)')
        if op == 'ramps':
            p.add_argument('--basis', choices=('stored', 'predicted'), default='stored',
                           help='Use reciprocal plain steps in the package or rebuild movement links (slower).')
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
            limits = p.add_mutually_exclusive_group()
            limits.add_argument('--mobility-tiles', dest='mobilityTiles', type=float,
                                help='Mobility shown in LWR and Tactical Preview, for example 8.6')
            limits.add_argument('--mobility', type=int, help='internal mobility stat, for example 13 for a displayed 8.6')
            limits.add_argument('--budgets', type=float, nargs=2, help='explicit cost limits (default 6 and 14)')
            p.add_argument('--basis', choices=('stored','predicted','walking'), default='stored',
                           help='stored uses package links (default), predicted rebuilds them as in Tactical Preview '
                                'on built maps and prefab stages, walking uses reciprocal starting links')
            p.add_argument('--occupied', nargs=3, type=int)
        if op == 'route':
            p.add_argument('--to', nargs=3, type=int, required=True)
            stops = p.add_mutually_exclusive_group()
            stops.add_argument('--via', nargs=3, type=int, help='require this legal stop')
            stops.add_argument('--suggest', action='store_true', help='look for cover facing the destination')
        if op == 'pair':
            p.add_argument('--from', nargs=3, type=int, required=True, help='standing shooter tile')
            p.add_argument('--to', nargs=3, type=int, required=True, help='fixed target tile')
            p.add_argument('--from-lift', dest='fromLift', type=int, default=0, help='shooter offset in grid levels from the picked floor')
            p.add_argument('--to-lift', dest='toLift', type=int, default=0, help='target offset in grid levels. Nonzero offsets have no cover or lean')
            p.add_argument('--both-directions', dest='bothDirections', action='store_true')
            p.add_argument('--metres', type=float, default=27, help='ordinary sight radius in metres')
            p.add_argument('--occupied', nargs=3, type=int, help='temporary blocked step-out')
        if op == 'tile':
            p.add_argument('tile', nargs=3, type=int, metavar='N', help='i j level (zero based)')
            p.add_argument('--explain', action='store_true', help='trace collision and compare predicted links')
