"""EXP-170. Compare a reusable stripped stage, a stock-map recipe and a campaign clear.

python -B research/evidence/new-map-comparison.py [--game <game>] [--grid 54 54] [--control] [--port 8796] [--pairs 5]

All writes go to temporary workspaces. --control or --pairs uses the real page on the specified test port.
No game action. The last line is JSON. Counts refer to the base package, not streamed levels.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter
from uuid import uuid4

TOOLS = Path(__file__).resolve().parents[2] / 'tools'
sys.path.insert(0, str(TOOLS))
import paths  # noqa: E402
paths.use('viewer', 'editor', 'bake', 'upk', 'mapmaking')

import build  # noqa: E402
import export  # noqa: E402
import kismet_cut  # noqa: E402
import map_import  # noqa: E402
import map_sources  # noqa: E402
import mapsini  # noqa: E402
import native_copy  # noqa: E402
import package_grow  # noqa: E402
from package import Package  # noqa: E402
import prefab_stage  # noqa: E402
import projects  # noqa: E402
import scene_metadata  # noqa: E402
import settings  # noqa: E402
import shell  # noqa: E402
import workspace  # noqa: E402
import world_grid  # noqa: E402

BASE, CONTROL, TARGET = prefab_stage.MAP, shell.DONOR, 'NewMapSource'
PL = shell.LEVEL + '.'
PROPS = prefab_stage.STOCK_PROPS | {PL + 'XComLevelActor_10'}  # also remove the plane far outside the grid
TRIM = {'PrefabInstance': 4, 'PointInSpace': 2, 'XComAlienPod': 1, 'XComSpawnPoint': 12}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def directory_bytes(directory):
    return sum(p.stat().st_size for p in directory.rglob('*') if p.is_file())


def audit(src, game):
    p = Package(src, caches=settings.game_cooked(game))
    live = shell.listed(p) - {0}
    spawned = sorted(i for i in live if p.cls(i) == 'XComSpawnPoint')
    types = Counter(p.effective(i, 'UnitType') or 'soldier' for i in spawned)
    actors = Counter(p.cls(i) for i in live)
    grid = native_copy.level_grid(p)
    model = world_grid.decode(world_grid.container_of(p)[1])
    floors = {tile: world_grid.floor_actor(raw) for tile, (raw, present) in
              model['stores'][world_grid.FLOOR_STORE].items() if present}
    # Check all four kinds of tile references handled by the native writer, without changing the file.
    removed = set(p.children[p.by_name[shell.LEVEL]]) - live
    stale = world_grid.forget(model, removed)
    return dict(sha256=build.sha256(src), bytes=src.stat().st_size, logical=len(p.data), imports=len(p.imports),
                exports=len(p.exports), live=len(live), actors=dict(sorted(actors.items())),
                grid=[grid[k] for k in ('nx', 'ny', 'nz')], floors=len(floors), floorOwners=len(set(floors.values())),
                stale=stale, missing=shell.needs(p, building=True), spawn=dict(types),
                landings=len(scene_metadata.landing_metadata(p)), ships=len(scene_metadata.skyranger_metadata(p)),
                soldierXY=sorted([round(v, 2) for v in p.effective(i, 'Location')[:2]] for i in shell.soldier_points(p)))


def fresh(game, root):
    workspace.init(root, game=game)
    return workspace.Workspace(root)


def prepare(ws, game, src, records=None):
    start = perf_counter()
    args = {} if records is None else dict(game=game, records=records)
    export_dir, scene = export.export_map(src, ws.cache, 'map', **args)
    stats = dict(seconds=round(perf_counter() - start, 2), bytes=directory_bytes(export_dir),
                 objects=len(scene['objects']), lights=len(scene.get('lights', [])),
                 buildings=len(scene.get('buildings', [])),
                 missions=[m.get('kind') for m in scene.get('missions', [])])
    return scene, stats


def starter(scene, grid, out):
    name = scene['name']
    doc = dict(schema=projects.SCHEMA, schemaVersion=projects.SCHEMA_VERSION,
               id=str(uuid4()), name=out, revision=1, savedAt=projects.now(), mode='edit', nextSerial=1,
               source=dict(map=name, package=name + '.upk', sha256=scene['source']['sha256'],
                           exporterVersion=scene['exporterVersion']),
               output=dict(shipAs=out, patch='patch_' + out), overrides=[], added=[], groups=[], buildings=[])
    if name == BASE:
        require(scene['tileGrid']['dimensions'] == prefab_stage.OWN_GRID, 'unexpected stock grid')
        doc['overrides'] = prefab_stage.stock_overrides(scene)
        doc['overrides'].append(dict(target=dict(package=name, level='base', actor=PL + 'XComLevelActor_10'),
                                     deleted=True))
        require({d['target']['actor'] for d in doc['overrides']} == PROPS, 'unexpected stock assemblies')
        doc.update(missions=[dict(kind='Abduction')], stage=dict(grid=grid, ground=True))
    else:
        require(name == TARGET, name)
        doc['missions'] = [dict(record=0)]  # the single authored mission is enough to request a build
    return doc


def quick(ws, game, doc):
    name = doc['output']['shipAs']
    file = ws.root / (doc['id'] + '.json')
    file.write_bytes(json.dumps(doc).encode('utf-8'))
    start = perf_counter()
    args = [sys.executable, '-B', str(TOOLS / 'editor' / 'build.py'), str(file), '--pinned', '--game', str(game),
            '--cache', str(ws.cache), '--output', str(ws.builds), '--imported', str(ws.imported), '--quick']
    result = subprocess.run(args, env=ws.environment(), capture_output=True, text=True, errors='replace')
    require(result.returncode == 0, f"{name} build failed\n{result.stdout[-1300:]}\n{result.stderr[-1000:]}")
    seconds = round(perf_counter() - start, 2)
    folder = ws.builds / name
    manifest = json.loads((folder / 'manifest.json').read_bytes())
    lines = manifest['config']['maps']
    require(len(lines) == 1 and mapsini.unquoted(lines[0], 'MissionType') == 'eMission_Abduction', str(lines))
    src = folder / settings.COOKED / (name + '.upk')
    stats = audit(src, game)
    stats.update(seconds=seconds, family=mapsini.field(lines[0], 'MapFamily'), streams=mapsini.slot_streams(lines[0]),
                 leftOut=manifest.get('leftOut'))
    require(not stats['leftOut'], f"{name} dropped {str(stats['leftOut'])[:200]}")
    print(name, seconds, 's', stats['sha256'][:12], stats['live'], 'live', flush=True)
    return src, lines[0], stats


def strip(ws, game, src, line):
    """A. Do this only after the stock recipe has copied the spawn layout and refreshed tiles."""
    start = perf_counter()
    p = Package(src, caches=settings.game_cooked(game))
    live = shell.listed(p) - {0}
    gone = {i for i in live if p.cls(i) in TRIM and
            (p.cls(i) != 'XComSpawnPoint' or p.effective(i, 'UnitType') in ('UNIT_TYPE_MPTeamOne', 'UNIT_TYPE_MPTeamTwo'))}
    require(Counter(p.cls(i) for i in gone) == TRIM, 'unexpected actor set on blank map')
    g = package_grow.Grower(str(src))
    native_copy.empty_slots(g, p, gone)
    cuts = kismet_cut.cut_removed(g, p)
    folder = ws.root / 'source'
    folder.mkdir()
    raw = folder / 'intermediate.upk'
    g.write(str(raw))
    out = folder / (TARGET + '.upk')
    build.compress_package(raw, out)
    if not out.is_file():
        shutil.copyfile(raw, out)
    kismet_cut.verify_removed(p, Package(out), cuts)
    # Isolate the one Abduction record. Do not infer a dropship intro for a map with no landing.
    for key, value in [('Name', TARGET), ('MapFamily', TARGET), ('DisplayName', TARGET + ' (Abduction)')]:
        line = mapsini.set_field(line, key, value)
    (folder / 'DefaultMaps.ini').write_bytes((line + '\r\n').encode('latin1'))
    entry = map_import.import_map(out, {}, game, ws.imported)
    require(len(entry['records']) == 1 and all(
        mapsini.unquoted(entry['records'][0], k) == mapsini.unquoted(line, k)
        for k in ('Name', 'MapFamily', 'DisplayName', 'MissionType', 'bInRotation')) and
        not mapsini.slot_streams(entry['records'][0]), 'test record changed: ' + str((entry['records'], line)))
    seconds = round(perf_counter() - start, 2)
    stats = audit(entry['package'], game)
    stats.update(seconds=seconds, unlisted=len(gone))
    require(entry['sha256'] == build.sha256(out), 'import changed package bytes')
    check_deletions(entry['package'])
    return entry, stats


def check_deletions(src):
    # Compare full paths only within the blank family. Bar has unrelated objects of the same names.
    p = Package(src)
    live = shell.listed(p)
    require(all(a in p.by_name and p.by_name[a] not in live for a in PROPS), 'removed pieces changed')


def check_blank(stats, grid, clean):
    require(stats['grid'] == grid, 'grid did not survive')
    require(stats['spawn'].get('soldier') == 6 and len(set(tuple(a) for a in stats['soldierXY'])) == 6,
            'expected six distinct soldier starts')
    require(stats['actors'].get('XComCursorVolume') == 4, 'unexpected number of cursor volumes')
    require(not any(stats['stale'].values()), f"stale tile references {stats['stale']}")
    if clean:
        require(stats['spawn'] == {'soldier': 6} and stats['landings'] == 0, 'multiplayer points still live')
        require(not any(stats['actors'].get(c) for c in TRIM if c != 'XComSpawnPoint'), 'unexpected remnant')


def generate(ws, game, grid):
    scene, export_info = prepare(ws, game, settings.game_cooked(game) / (BASE + '.upk'))
    doc = starter(scene, grid, 'StockRecipe')
    src, line, stock = quick(ws, game, doc)
    check_blank(stock, grid, False)
    check_deletions(src)
    require(stock['floors'] == grid[0] * grid[1], 'unexpected floor count')
    entry, source = strip(ws, game, src, line)
    check_blank(source, grid, True)
    require(stock['soldierXY'] == source['soldierXY'], 'trim changed soldier positions')
    require(source['floors'] == stock['floors'], 'trim changed floor count')
    clean, imported = prepare(ws, game, entry['package'], entry['records'])
    require(imported['missions'] == ['Abduction'], 'unexpected imported mission')
    return scene, clean, dict(stockExport=export_info, recipe=stock, derived=source, derivedExport=imported)


def building(ws, game, scene, grid, name):
    doc = starter(scene, grid, name)
    actor = PL + 'XComLevelActor_4'
    parts = [o for o in scene['objects'] if o['actor'] == actor and o['layer'] == 'base']
    require(len(parts) == 1, 'missing stage plane')
    x, y, z = parts[0]['location']
    doc['added'] = [dict(id=str(uuid4()), actor=actor + '_copy1',
                         **{'from': dict(package=scene['name'], level='base', actor=actor)},
                         components=[parts[0]['component']], location=[x, y, z + 192], rotation=parts[0]['rotation'])]
    doc['nextSerial'] = 2
    doc['buildings'] = [dict(id=str(uuid4()), name='Platform', kind='building',
                             floors=[dict(boxes=[[x - 432, y - 432, z + lo, x + 432, y + 432, z + hi]])
                                     for lo, hi in ((0, 176), (176, 384))])]
    src, line, stats = quick(ws, game, doc)
    check_blank(stats, grid, scene['name'] == TARGET)
    check_deletions(src)
    require(not stats['missing'], 'building templates absent')
    result, stats['export'] = prepare(ws, game, src, [line])
    require(stats['export']['buildings'] == 1, 'expected one building')
    floors = result['buildings'][0]['floors']
    stats['membership'] = [sorted(m['actor'] for m in f['members']) for f in floors]
    require(len(floors) == 2 and len(stats['membership'][1]) == 1, 'new upper floor not occupied')
    return stats


def control(ws, game, grid, port):
    import page_steps
    import workspace_server
    scene, info = prepare(ws, game, settings.game_cooked(game) / (CONTROL + '.upk'))
    print('Control exported', info, flush=True)
    workspace_server.start(ws, ports=(port,))
    try:
        client = workspace_server.client_of(ws)
        with page_steps.PageSession(client) as page:
            start = perf_counter()
            saved = page_steps.clear_map(page, CONTROL, 'CampaignControl', size=grid)
            doc = client.project(saved['id'])
            info['openClearSave'] = round(perf_counter() - start, 2)
    finally:
        workspace_server.stop(ws)
    info['overrides'] = len(doc['overrides'])
    # Replace cleared ground with one asphalt patch from this campaign map.
    actor = PL + 'XComLevelActor_131'
    parts = [o['component'] for o in scene['objects'] if o['actor'] == actor and o['layer'] == 'base']
    require(len(parts) == 1, 'missing asphalt donor')
    shape = dict(shape='patch', x0=0.0, y0=0.0, x1=96.0 * grid[0], y1=96.0 * grid[1])
    doc['added'] = [dict(id=str(uuid4()), actor=actor + '_copy1',
                         **{'from': dict(package=CONTROL, level='base', actor=actor)}, components=parts,
                         location=scene['tileGrid']['origin'][:3], rotation=[0, 0, 0],
                         generated=dict(kind='ground', version=1, ground=shape))]
    doc['nextSerial'] = 2
    require(doc.get('missions') == [dict(record=0)], 'unexpected control missions')
    src, line, stats = quick(ws, game, doc)
    _, stats['export'] = prepare(ws, game, src, [line])
    require(stats['grid'] == grid and stats['landings'] and not any(stats['stale'].values()), 'control readback')
    require(stats['floors'] == grid[0] * grid[1], 'expected a complete floor in the control')
    return dict(preparation=info, cleared=stats)


WATCH = """
performance.setResourceTimingBufferSize(4000);
const sampleReady = () => {
  const v = window.viewer;
  if (!v?.project?.()?.id || !document.querySelector('#loading')?.hidden) {
    requestAnimationFrame(sampleReady);
    return;
  }
  const start = performance.now(), r = v.renderer.domElement.getBoundingClientRect();
  for (let i = 2; i < 9; i++) for (let j = 2; j < 9; j++) {
    const id = v.pick(r.left + i*r.width/10, r.top + j*r.height/10)?.object.userData.objectId;
    if (!id) continue;
    const files = performance.getEntriesByType('resource');
    window.sample = {ready: start, hit: performance.now(), bytes: files.reduce((s, f) => s+f.encodedBodySize, 0),
      files: files.length, planes: [...v.roots.values()].filter(r =>
        r.visible && !r.userData.deleted && r.userData.source.actorClass === 'XComLevelActor').length};
    return;
  }
};
requestAnimationFrame(sampleReady);
"""


def paired_opens(ws, grid, stock, clean, port, pairs):
    import page_steps
    import workspace_server
    docs = dict(A=starter(clean, grid, 'CompareA'), B=starter(stock, grid, 'CompareB'))
    store = projects.ProjectStore(ws.projects)
    for doc in docs.values():
        store.save(doc['id'], doc, 0)
    before = {k: store.load(d['id']) for k, d in docs.items()}
    samples = []
    workspace_server.start(ws, ports=(port,))
    try:
        client = workspace_server.client_of(ws)
        for turn in range(pairs):
            for key in ('BA' if turn % 2 else 'AB'):
                doc = docs[key]
                with page_steps.PageSession(client) as page:
                    page.page.add_init_script(WATCH)
                    for repeat in (False, True):
                        page.open(doc['source']['map'], project=doc['id'], timeout=40)
                        measurement = page.run('return window.sample')
                        require(measurement and not page.errors, f'{key} no clean first hit: {page.errors}')
                        samples.append(dict(route=key, repeat=repeat, **measurement))
            print('Page pair', turn + 1, 'of', pairs, flush=True)
        require(before == {k: store.load(d['id']) for k, d in docs.items()}, 'a saved document changed on open')
    finally:
        workspace_server.stop(ws)
    return samples


def trial(args, game, root):
    grid = [*args.grid, 12]
    cooked = settings.game_cooked(game)
    report = dict(game=settings.game_kind(game), grid=grid, exporter=export.EXPORT_VERSION)
    for label, name in [('blank', BASE), ('campaign', CONTROL)]:
        report[label] = audit(cooked / (name + '.upk'), game)
        records = map_sources.records_of(game, None, name)
        report[label]['missions'] = [mapsini.unquoted(r, 'MissionType') for r in records]
        report[label]['streams'] = [mapsini.slot_streams(r) for r in records]
    ws = fresh(game, root / 'first')
    stock, clean, first = generate(ws, game, grid)
    report.update(first)
    _, _, second = generate(fresh(game, root / 'second'), game, grid)
    for item in ('recipe', 'derived'):
        require(first[item]['sha256'] == second[item]['sha256'], item + ' was not reproducible')
    report['repeat'] = {k: v['seconds'] for k, v in second.items()}
    _, _, copy = quick(ws, game, starter(clean, grid, 'FromSource'))
    require(copy['sha256'] == first['derived']['sha256'], 'rebuilding the generated starter changed its bytes')
    report['rebuilt'] = copy
    a = building(ws, game, clean, grid, 'PlatformA')
    b = building(ws, game, stock, grid, 'PlatformB')
    for key in ('floors', 'floorOwners', 'membership', 'soldierXY'):
        require(a[key] == b[key], 'building changed ' + key)
    report.update(platformA=a, platformB=b)
    if args.pairs:
        report['opens'] = paired_opens(ws, grid, stock, clean, args.port, args.pairs)
    if args.control:
        report['control'] = control(fresh(game, root / 'third'), game, grid, args.port)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', type=Path)
    parser.add_argument('--grid', type=int, nargs=2, default=[54, 54], metavar=('X', 'Y'))
    parser.add_argument('--control', action='store_true', help='also clear the campaign map in the editor')
    parser.add_argument('--port', type=int, default=8796, choices=range(8790, 8800))
    parser.add_argument('--pairs', type=int, default=0, help='paired first and repeat page opens per route')
    args = parser.parse_args()
    if any(n < 36 or n > 64 for n in args.grid) or args.pairs < 0:
        parser.error('this experiment compares sizes of 36 to 64 tiles and a nonnegative pair count')
    game, why = settings.resolve_game(args.game) if args.game else settings.game_install(settings.load_settings())
    if game is None:
        parser.error(why)
    with tempfile.TemporaryDirectory(prefix='stage-') as scratch:
        print(json.dumps(trial(args, game, Path(scratch))))


if __name__ == '__main__':
    main()
