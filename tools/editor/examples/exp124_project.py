"""EXP-124's project (the EXALT missions plan's run R3, private/plans/todo/exalt-missions-plan.md, Part A): Liquor
Store's covert extraction with one radar array and the covert operative's point moved, by today's editor.

URB_LiquorStore's covert extraction streams URB_LiquorStore_CovExt: four radar arrays (XComRadarArrayActor_0..3, each
with event names of its own: Array1Hacked.. and its own reinforcement set), the operative's point (XComSpawnPoint_0,
unit type 10, on a roof), a wave system and 40 drop-in points. This project moves:
- the array ARRAY by whole tiles at the same height to the nearest place at least ARRAY_TILES away whose tiles round
  it (a block of three by three) have floor at the array's floor height and are not filled by a piece, clear of the
  other arrays by MIN_APART tiles;
- the operative's point to the nearest such tile on the ground at least OPERATIVE_TILES away (across, from where it
  stands on the roof), its height over its floor kept.
Nothing else is edited. The Build writes the variant's copy of the level with the two moved in place
(stream_copy.py --moves), which the covert extraction's record streams, and seeds and rebuilds the base map's tiles
under the array where its mesh touches them.

Usage: exp124_project.py <out> [--compile] [--store] [--projects <folder> --builds <folder>]

The project and the build go under <out>; the game and the cache are the settings'. --store saves the project in a
project store and builds it into its builds folder, so that a server's Play in game finds it as the project's last
build: the editor's own (the settings' projects and output folders), or the folders --projects and --builds name (a
test server started with the same --projects and --builds). A plan of the move (plan.json) goes beside it in <out>."""
import hashlib
import json
import math
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[3]
OUT = Path(sys.argv[1])
sys.path[:0] = [str(REPO / 'tools' / 'editor'), str(REPO / 'tools' / 'viewer')]
import build  # noqa: E402
import compiler  # noqa: E402
import projects  # noqa: E402
import settings as settings_module  # noqa: E402

MAP, STREAM = 'URB_LiquorStore', 'URB_LiquorStore_CovExt'
ARRAY, OPERATIVE = 'XComRadarArrayActor_2', 'XComSpawnPoint_0'
PROJECT_ID = '00000000-0000-4000-8000-000000000124'
ARRAY_TILES, OPERATIVE_TILES, MIN_APART, SEARCH = 5, 6, 5, 20


def option(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


s = settings_module.load_settings()
game = settings_module.resolve_game(s['game'])[0]
cache = s['cache']
sha = hashlib.sha256(build.lwr_file(game, 'CookedPCConsole', MAP + '.upk').read_bytes()).hexdigest()
_, scene = compiler.find_export(cache, dict(source=dict(map=MAP, sha256=sha, exporterVersion=51)), minimum=51)
grid = scene['tileGrid']
(ox, oy, oz), (sx, sy, sz) = grid['origin'][:3], (grid.get('size') or [96, 96, 64])[:3]
dims = grid['dimensions']
objects = scene['streams'][STREAM]['missionObjects']
array = next(o for o in objects if o['actor'].endswith('.' + ARRAY))
operative = next(o for o in objects if o['actor'].endswith('.' + OPERATIVE))
others = [o for o in objects if o['kind'] == 'radar' and o is not array]
floors = {}
for f in scene['tactical']['floorTiles']:
    floors.setdefault(tuple(f['tile'][:2]), []).append(f['location'][2])
full = {(x, y, z) for x, y, z0, z1 in scene['tactical'].get('fullTiles') or [] for z in range(z0, z1 + 1)}
column = lambda p: (math.floor((p[0] - ox) / sx), math.floor((p[1] - oy) / sy))  # noqa: E731
level = lambda z: math.floor((z - oz) / sz)  # noqa: E731


def floor_under(p):
    """The height of the floor a thing at p stands on: the highest floor of its column at or under it, or of the
    columns round it when a piece fills its own (an array has no floor tile under it)."""
    c = column(p)
    for reach in (0, 1, 2):
        under = [z for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1)
                 for z in floors.get((c[0] + dx, c[1] + dy), ()) if z <= p[2] + 24]
        if under:
            return max(under)
    raise SystemExit('no floor under %s' % (p,))


def free(t, floor_z):
    """A tile whose floor is at floor_z (within 8) and which no piece fills, nor the tile over it."""
    if not (0 <= t[0] < dims[0] and 0 <= t[1] < dims[1]):
        return False
    if not any(abs(z - floor_z) <= 8 for z in floors.get(t, ())):
        return False
    lv = level(floor_z + 1)
    return (t[0], t[1], lv) not in full and (t[0], t[1], lv + 1) not in full


def block_free(t, floor_z):
    return all(free((t[0] + dx, t[1] + dy), floor_z) for dx in (-1, 0, 1) for dy in (-1, 0, 1))


def nearest(start, floor_z, least, avoid=()):
    best = None
    for dx in range(-SEARCH, SEARCH + 1):
        for dy in range(-SEARCH, SEARCH + 1):
            d = math.hypot(dx, dy)
            t = (start[0] + dx, start[1] + dy)
            if d < least or not block_free(t, floor_z):
                continue
            if any(math.hypot(t[0] - a[0], t[1] - a[1]) < MIN_APART for a in avoid):
                continue
            if best is None or d < best[0]:
                best = (d, t)
    if best is None:
        raise SystemExit('no free place found near tile %s' % (start,))
    return best[1]


centre = lambda t: (ox + (t[0] + 0.5) * sx, oy + (t[1] + 0.5) * sy)  # noqa: E731
# the array: same height, whole tiles (its own place need not be a tile's middle: the offset is whole tiles)
a_floor = floor_under(array['location'])
a_tile = column(array['location'])
a_new = nearest(a_tile, a_floor, ARRAY_TILES, [column(o['location']) for o in others])
a_offset = [(a_new[0] - a_tile[0]) * sx, (a_new[1] - a_tile[1]) * sy, 0.0]
# the operative's point: onto the ground (the floor level of most of the map), its height over its floor kept
o_floor = floor_under(operative['location'])
ground = min(z for zs in floors.values() for z in zs if abs(z - a_floor) <= 8)
o_tile = column(operative['location'])
o_new = nearest(o_tile, ground, OPERATIVE_TILES, [a_new])
o_offset = [(o_new[0] - o_tile[0]) * sx, (o_new[1] - o_tile[1]) * sy, ground - o_floor]
target = lambda o: dict(package=STREAM, level='stream', actor=o['actor'])  # noqa: E731
moved = lambda o, d: dict(target=target(o), location=[round(o['location'][k] + d[k], 4) for k in range(3)],  # noqa: E731
                          rotation=[int(v) for v in o['rotation']])
overrides = [moved(array, a_offset), moved(operative, o_offset)]
plan = dict(array=dict(actor=ARRAY, old=array['location'], new=overrides[0]['location'], offsetTiles=[a_new[0] - a_tile[0], a_new[1] - a_tile[1]],
                       floor=a_floor),
            operative=dict(actor=OPERATIVE, old=operative['location'], new=overrides[1]['location'],
                           offsetTiles=[o_new[0] - o_tile[0], o_new[1] - o_tile[1]], floorBefore=o_floor, floorAfter=ground),
            otherArrays=[dict(actor=o['actor'].rsplit('.', 1)[-1], at=o['location']) for o in others])
print(json.dumps(plan, indent=1))
look = overrides[0]['location']
doc = dict(schema=projects.SCHEMA, schemaVersion=projects.SCHEMA_VERSION, id=PROJECT_ID, name='EXP-124 moved array',
           mode='edit', revision=1, savedAt='2026-12-05T00:00:00Z',
           source=dict(map=MAP, package=MAP + '.upk', sha256=sha, exporterVersion=scene['exporterVersion']),
           output=dict(shipAs='URB_Liquor_X124', patch='patch_urb_liquor_x124'), overrides=overrides, added=[],
           nextSerial=1, missions=[dict(record=1)],
           view=dict(camera=[look[0] + 1400, 1800, look[1] - 900], target=[look[0], 0, look[1]]))
OUT.mkdir(parents=True, exist_ok=True)
(OUT / 'plan.json').write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8', newline='\n')
builds = OUT / 'builds'
if '--store' in sys.argv:
    store = projects.ProjectStore(option('--projects') or s['projects'])
    try:
        revision = store.load(PROJECT_ID).get('revision', 0)
    except projects.ProjectError:
        revision = 0
    saved = store.save(PROJECT_ID, {k: v for k, v in doc.items() if k not in ('revision', 'savedAt')}, revision)
    project, builds = store.path(PROJECT_ID), Path(option('--builds') or s['output'])
    doc = store.load(PROJECT_ID)
    print('saved in the store as revision %d: %s' % (saved['revision'], project))
else:
    project = OUT / 'project.json'
    project.write_text(json.dumps(doc, indent=1), encoding='utf-8', newline='\n')
spec, report = compiler.compile_project(doc, scene, (), compiler.Library(cache, game), ())
print('compile ok' if report['ok'] else 'COMPILE ERRORS', [(e['code'], e['message'][:240]) for e in report['errors']])
print('warnings', json.dumps([(w['code'], w['message'][:240]) for w in report['warnings']], indent=1))
if not report['ok'] or '--compile' in sys.argv:
    sys.exit(0 if report['ok'] else 1)
try:
    m = build.Build(build.BuildInputs(project, cache, builds, game, None, quick=True)).run()
except build.BuildError as error:
    print('build failed:', error)
    sys.exit(1)
print(json.dumps({k: m.get(k) for k in ('variant', 'quick', 'seconds', 'streamCopies')}))
for line in m['config']['maps']:
    print(' ', line[:400])
print('package', builds / m['variant'])
