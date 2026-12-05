"""EXP-122's project: invisible ladders (the invisible ladder plan, stage L5) on URB_Bar.

On the open street south of the bar (its ground at 0), invisible floors as platforms at 1, 2, 3, 5 and 10 storeys
(their tops at 64, 128, 192, 320 and 640), and invisible ladders up to them; on the bar's west wall, where its own
XComLadder_3 climbs (the pavement at 16, the roof at 402 behind its parapet), three more up to its roof.

- L1: a ladder, 3 storeys, from the south onto P3 (the 3 x 3 platform), at the middle of its tile, facing north.
- L2: a drain pipe, 6 storeys, up the bar's west wall to the roof, its top at the roof (over the parapet: 4 loops).
- L3: a drain pipe, a storey taller, beside L2: its top a storey over the roof, the roof under it linked.
- L4: an alien lift, 3 storeys, from the west onto P3.
- L5: an alien lift, 6 storeys, up the bar's west wall.
- L6: a ladder, 2 storeys, onto P2 (the cut get-on).
- L7: a ladder 300 high (between storeys), onto P5, 5 storeys up.
- L8: a ladder, 1 storey, onto P1 (the climb's way chosen by the ladder's middle).
- L9: a ladder, 10 storeys, onto P10.
- L10: a ladder, 3 storeys, from the east onto P3, its place at its foot tile's edge nearest the platform.
- L11: a ladder, 3 storeys, from the north onto P3, turned an eighth.

Usage: exp122_project.py <out> [--full | --compile] [--store]

The project and the build go under <out> (a scratch folder); the game and the cache are the settings'. Bar must have
been opened once in the editor (its export). Without --full the lighting is not baked (hidden pieces change none).
--store saves the project in the editor's own project store instead (its next revision) and builds it into the
editor's builds folder, so that the editor's Play in game finds it as the project's last build."""
import hashlib
import json
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[3]
OUT = Path(sys.argv[1])
sys.path[:0] = [str(REPO / 'tools' / 'editor'), str(REPO / 'tools' / 'viewer')]
import build  # noqa: E402
import compiler  # noqa: E402
import settings as settings_module  # noqa: E402

MAP = 'URB_Bar'
PL = 'TheWorld.PersistentLevel.'
s = settings_module.load_settings()
game = settings_module.resolve_game(s['game'])[0]
cache = s['cache']
sha = hashlib.sha256(build.lwr_file(game, 'CookedPCConsole', MAP + '.upk').read_bytes()).hexdigest()
_, scene = compiler.find_export(cache, dict(source=dict(map=MAP, sha256=sha, exporterVersion=21)))
OX, OY = scene['tileGrid']['origin'][:2]
T, STOREY = 96.0, 64.0
QUARTER = 16384
serial = 0


def middle(tx, ty):
    """The middle of tile (tx, ty) in the world."""
    return OX + T * (tx + 0.5), OY + T * (ty + 0.5)


def ladder(name, kind, height, tx, ty, z, yaw, along=0.0):
    """An invisible ladder at the middle of tile (tx, ty) on the floor at `z`, facing `yaw`; `along`: units from the
    middle along the x axis (its place moved off the middle)."""
    global serial
    serial += 1
    x, y = middle(tx, ty)
    return {'id': '00000000-0000-4000-8000-%012d' % serial, 'actor': PL + 'InvisibleLadder_%s' % name,
            'template': dict(kind='ladder', version=1), 'ladder': dict(type=kind, height=float(height)),
            'location': [x + along, y, float(z)], 'rotation': [0, int(yaw), 0]}


def platform(name, tx0, ty0, nx, ny, top):
    """An invisible floor over tiles tx0.. and ty0.., nx by ny, its top at `top`."""
    global serial
    serial += 1
    return {'id': '00000000-0000-4000-8000-%012d' % serial, 'actor': PL + 'InvisibleFloor_%s' % name,
            'template': dict(kind='cover', version=2), 'cover': dict(type='floor', size=[T * nx, T * ny]),
            'location': [OX + T * tx0, OY + T * ty0, float(top)], 'rotation': [0, 0, 0]}


added = [
    platform('P3', 30, 3, 3, 3, 3 * STOREY),
    platform('P1', 36, 3, 2, 2, 1 * STOREY),
    platform('P2', 36, 6, 2, 2, 2 * STOREY),
    platform('P5', 40, 3, 2, 2, 5 * STOREY),
    platform('P10', 40, 6, 2, 2, 10 * STOREY),
    ladder('L1', 'ladder', 192, 31, 2, 0, QUARTER),
    ladder('L2', 'pipe', 384, 11, 25, 16, 0),
    ladder('L3', 'pipe', 448, 11, 27, 16, 0),
    ladder('L4', 'lift', 192, 29, 4, 0, 0),
    ladder('L5', 'lift', 384, 11, 21, 16, 0),
    ladder('L6', 'ladder', 128, 35, 6, 0, 0),
    ladder('L7', 'ladder', 300, 39, 3, 0, 0),
    ladder('L8', 'ladder', 64, 35, 3, 0, 0),
    ladder('L9', 'ladder', 640, 39, 6, 0, 0),
    # at the edge of its foot tile nearest the platform (the tile's west edge, 2 units in), facing west
    ladder('L10', 'ladder', 192, 33, 4, 0, 2 * QUARTER, along=-46.0),
    # facing north-east... south: turned an eighth off south, toward the platform's north-east corner
    ladder('L11', 'ladder', 192, 31, 6, 0, -QUARTER + QUARTER // 2),
]
doc = dict(schema='xcom-map-workshop/project', schemaVersion=15, id='00000000-0000-4000-8000-000000000122',
           name='EXP-122 invisible ladders', mode='edit', revision=1, savedAt='2026-12-05T00:00:00Z',
           source=dict(map=MAP, package=MAP + '.upk', sha256=sha, exporterVersion=scene['exporterVersion']),
           output=dict(shipAs='URB_Bar_X122', patch='patch_urb_bar_x122'), overrides=[], added=added,
           nextSerial=len(added) + 1,
           # the viewer's basis (x, up, y): south-east of the street, looking at the platforms
           view=dict(camera=[700, 1400, -2900], target=[400, 200, -1400]))
OUT.mkdir(parents=True, exist_ok=True)
builds = OUT / 'builds'
if '--store' in sys.argv:
    import projects
    store = projects.ProjectStore(s['projects'])
    try:
        revision = store.load(doc['id']).get('revision', 0)
    except projects.ProjectError:
        revision = 0
    saved = store.save(doc['id'], {k: v for k, v in doc.items() if k not in ('revision', 'savedAt')}, revision)
    project, builds = store.path(doc['id']), Path(s['output'])
    doc = store.load(doc['id'])
    print('saved in the editor\'s store as revision %d: %s' % (saved['revision'], project.name))
else:
    project = OUT / 'project.json'
    project.write_text(json.dumps(doc, indent=1), encoding='utf-8', newline='\n')
spec, report = compiler.compile_project(doc, scene, (), compiler.Library(cache, game), ())
print('compile ok' if report['ok'] else 'COMPILE ERRORS', [(e['code'], e['message'][:240]) for e in report['errors']])
print('left out', [(e['code'], e['message'][:200]) for e in report['leftOut']])
print('warnings', json.dumps([(w['code'], w['message'][:240]) for w in report['warnings']], indent=1))
for o in spec['objects'] if spec else []:
    if o.get('type') == 'ladders':
        for l in o['ladders']:
            print('%-20s %-6s height %5g climb %s ends %s' % (l['name'], l['type'], l['height'], l['climb'], l['ends']))
if not report['ok'] or '--compile' in sys.argv:
    sys.exit(0 if report['ok'] else 1)
try:
    m = build.Build(build.BuildInputs(project, cache, builds, game, None, quick='--full' not in sys.argv)).run()
except build.BuildError as error:
    print('build failed:', error)
    sys.exit(1)
print(json.dumps({k: m.get(k) for k in ('variant', 'quick', 'seconds')}))
print('package', builds / m['variant'])
