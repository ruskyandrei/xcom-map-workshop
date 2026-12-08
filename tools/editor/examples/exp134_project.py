"""EXP-134's project (F-363, KB-70): three copies of the pier maps' barge hook on URB_PierA's pier, to see in the game
which of them close the tile under them.

The hook (XComLevelActor_261, DeckBarge.Materials.DeckBargeHook: an XComLevelActor 128 long, 31 wide, 40 high, at
(-673, 407, 2), rotation [0, 16384, 0], so its length runs along y) saves bCanStepUpOn off and takes bPathColliding on
from its class. The game's tile corner on this map is (-1345, -3073, -65): tile middles are at x = -1297 + 96 i,
y = -3025 + 96 j. The copies keep the hook's z (2) and rotation, on open pier (floor 0, XComLevelActor_6) south of it,
on tiles with nothing standing on them:
- A: its middle on tile (10, 30)'s middle (-337, -145), flags walking and sight off (what the editor saved before the
  fix): expected to close that tile, and the compiler to warn flags-closes-tile;
- B: its middle on tile (10, 25)'s middle (-337, -625), flags walking, sight and floor off: Floor off is kept and
  writes bPathColliding off, so the tile stays open;
- C: its middle on the tile line between tiles (11, 27) and (12, 27) (x -193, y -433), flags as A: no tile's middle
  is under it (as the map stands its own hooks), so both tiles stay open.
Reaching 64 each way along y, a copy on a tile's middle covers only that tile's middle.

Usage: exp134_project.py <out> [--game <install>] [--compile]

The project goes to <out>/project.json and its quick build under <out>/builds (no lighting baked); the cache is the
settings', the game the settings' unless --game names one. URB_PierA must be exported at export 58 or later
(`viewer.py export <the map's .upk>`)."""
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

MAP = 'URB_PierA'
PL = 'TheWorld.PersistentLevel.'
HOOK = 'XComLevelActor_261'
s = settings_module.load_settings()
game = Path(sys.argv[sys.argv.index('--game') + 1]) if '--game' in sys.argv else settings_module.resolve_game(s['game'])[0]
cache = s['cache']
sha = hashlib.sha256(build.lwr_file(game, 'CookedPCConsole', MAP + '.upk').read_bytes()).hexdigest()
_, scene = compiler.find_export(cache, dict(source=dict(map=MAP, sha256=sha, exporterVersion=58)), minimum=58)
parts = {o['actor']: o for o in scene['objects'] if o['layer'] == 'base'}
hook = parts[PL + HOOK]
OX, OY = -1345.0, -3073.0          # the game's tile corner (tileGrid.tiles)
Z, ROTATION = hook['location'][2], [int(v) for v in hook['rotation']]


def middle(i, j):
    return OX + 48 + 96 * i, OY + 48 + 96 * j


def copy(serial, x, y, flags):
    return {'id': '00000000-0000-4000-8000-%012d' % (134000 + serial), 'actor': PL + '%s_copy%d' % (HOOK, serial),
            'from': dict(package=MAP, level='base', actor=PL + HOOK), 'components': [hook['component']],
            'location': [float(x), float(y), float(Z)], 'rotation': list(ROTATION), 'flags': dict(flags)}


PLACES = {
    'A': copy(1, *middle(10, 30), dict(walking=False, sight=False)),
    'B': copy(2, *middle(10, 25), dict(walking=False, sight=False, floor=False)),
    'C': copy(3, OX + 96 * 12, middle(11, 27)[1], dict(walking=False, sight=False)),
}
added = list(PLACES.values())
for k, a in PLACES.items():
    b = compiler.world_box(hook, scene['meshes'], a['location'], a['rotation'])
    print(k, a['actor'].rsplit('.', 1)[-1], a['location'], a['flags'], 'box', [round(v, 1) for v in b])
doc = dict(schema=compiler.SCHEMA, schemaVersion=compiler.SCHEMA_VERSION, id='00000000-0000-4000-8000-000000000134',
           name='EXP-134 barge hooks', mode='edit', revision=1, savedAt='2026-12-08T00:00:00Z',
           source=dict(map=MAP, package=MAP + '.upk', sha256=sha, exporterVersion=scene['exporterVersion']),
           output=dict(shipAs='URB_PierA_X134', patch='patch_urb_piera_x134'), overrides=[], added=added, groups=[],
           nextSerial=len(added) + 1,
           # the viewer's basis (x, up, y): east of the copies, looking west at them
           view=dict(camera=[600, 1400, -400], target=[-300, 0, -400]))
OUT.mkdir(parents=True, exist_ok=True)
project = OUT / 'project.json'
project.write_text(json.dumps(doc, indent=1), encoding='utf-8', newline='\n')
spec, report = compiler.compile_project(doc, scene, (), compiler.Library(cache, game), ())
print('compile ok' if report['ok'] else 'COMPILE ERRORS', [(e['code'], e['message'][:240]) for e in report['errors']])
print('left out', [(e['code'], e['message'][:240]) for e in report['leftOut']])
print('warnings', json.dumps([(w['code'], w.get('actor') or w.get('target'), w['message'][:300]) for w in report['warnings']],
                             indent=1, default=str))
print('notes', json.dumps([(n['code'], n['message'][:200]) for n in report['notes'] if n['code'].startswith('flags')], indent=1))
print('flags', json.dumps(report['counts'].get('flags')))
if not report['ok'] or '--compile' in sys.argv:
    sys.exit(0 if report['ok'] else 1)
builds = OUT / 'builds'
try:
    m = build.Build(build.BuildInputs(project, cache, builds, game, None, quick=True)).run()
except build.BuildError as error:
    print('build failed:', error)
    sys.exit(1)
print(json.dumps({k: m.get(k) for k in ('variant', 'quick', 'seconds')}))
print('package', builds / m['variant'])
