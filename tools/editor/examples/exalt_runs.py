"""What the EXALT missions plan's run scripts share (private/plans/todo/exalt-missions-plan.md, section 10: the three
combined runs, exp125_project.py to exp127_project.py): the command line, the settings, a map's export, the free floor
a compiled project leaves (Ground), the height an object stands over its floor on its own map (HomeFloor), and a project
saved, compiled and quick-built into a store with what the Build's own reports say of it (build_summary).

A run script makes its project, a document and a plan of what it placed, and hands them to Run.finish, which:
- writes the plan into <out>/plan.json;
- with --store, saves the project in a project store (the settings' projects folder, or --projects) and builds it into
  its builds folder (the settings' output, or --builds), so that a test server started with the same --projects and
  --builds finds it as the project's last build; else writes <out>/project.json and builds into <out>/builds;
- compiles it and prints its errors, warnings and notes, the warnings the script did not expect marked;
- with --compile, stops there; else quick-builds it and prints what the Build's reports show (build_summary), also
  written to <out>/result.json.

  <script> <out> [--compile] [--store] [--projects <folder> --builds <folder>]
"""
import copy
import hashlib
import json
import math
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(REPO / 'tools' / 'editor'), str(REPO / 'tools' / 'viewer')]
import build  # noqa: E402
import compiler  # noqa: E402
from compiler_tables import FLOOR_THICK, HEADROOM, STOREY, tile_corner  # noqa: E402
import projects  # noqa: E402
import settings as settings_module  # noqa: E402
import spawns  # noqa: E402

PL = 'TheWorld.PersistentLevel.'
EXPORT = 54                 # the export with a mission level's EXALT parts and the added kinds' donors
SUNK = STOREY / 4           # a map piece this far under a floor stands on nothing there (mission_edits.BLOCKING_SUNK)


def short(path):
    return str(path).rsplit('.', 1)[-1]


def stream_target(level, actor):
    return dict(package=level, level='stream', actor=actor if actor.startswith(PL) else PL + actor)


class Run:
    """One run script's command line and settings."""

    def __init__(self, argv=None):
        argv = sys.argv[1:] if argv is None else argv
        if not argv or argv[0].startswith('--'):
            raise SystemExit(__doc__.strip().splitlines()[-1].strip())
        self.out = Path(argv[0])
        self.argv = argv
        self.compile_only = '--compile' in argv
        self.store = '--store' in argv
        self.settings = settings_module.load_settings()
        self.game = settings_module.resolve_game(self.settings['game'])[0]
        if self.game is None:
            raise SystemExit('set the game install first')
        self.cache = self.settings['cache']
        self.library = compiler.Library(self.cache, self.game)
        self.results = []

    def option(self, name):
        return self.argv[self.argv.index(name) + 1] if name in self.argv else None

    def base_sha(self, map_name):
        return hashlib.sha256(build.lwr_file(self.game, 'CookedPCConsole', map_name + '.upk').read_bytes()).hexdigest()

    def scene(self, map_name, minimum=EXPORT):
        """(the install's base map's SHA-256, its export's path, the export) for an export of `minimum` or newer."""
        sha = self.base_sha(map_name)
        path, scene = compiler.find_export(self.cache, dict(source=dict(map=map_name, sha256=sha, exporterVersion=minimum)),
                                           minimum=minimum)
        return sha, path, scene

    def document(self, project_id, name, map_name, sha, scene, ship, **parts):
        """A project document of today's schema on `map_name`, building as `ship` (its patch named after it)."""
        doc = dict(schema=projects.SCHEMA, schemaVersion=projects.SCHEMA_VERSION, id=project_id, name=name, mode='edit',
                   revision=1, savedAt='2026-12-05T00:00:00Z',
                   source=dict(map=map_name, package=map_name + '.upk', sha256=sha, exporterVersion=scene['exporterVersion']),
                   output=dict(shipAs=ship, patch='patch_' + ship.lower()), overrides=[], added=[], nextSerial=1)
        doc.update(parts)
        return doc

    def compiled(self, doc, scene):
        """(the Compiler after its run, spec, report) for a document: the compiler's view of the floor and the pieces
        is read from it (Ground)."""
        c = compiler.Compiler(copy.deepcopy(doc), scene, (), self.library, ())
        spec, report = c.run()
        return c, spec, report

    def finish(self, key, doc, scene, plan, expect=(), baseline=()):
        """Save, compile and (unless --compile) quick-build the project; prints and returns what it found. `key`: its
        word in what is printed; `expect`: warning codes the run means to have; `baseline`: (code, message) warnings
        the project had before the run's edits (a copied project's own), which are not new."""
        folder = self.out
        folder.mkdir(parents=True, exist_ok=True)
        (folder / 'plan.json').write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8', newline='\n')
        builds = folder / 'builds'
        project_id = doc['id']
        if self.store:
            store = projects.ProjectStore(self.option('--projects') or self.settings['projects'])
            try:
                revision = store.load(project_id).get('revision', 0)
            except projects.ProjectError:
                revision = 0
            saved = store.save(project_id, {k: v for k, v in doc.items() if k not in ('revision', 'savedAt')}, revision)
            project, builds = store.path(project_id), Path(self.option('--builds') or self.settings['output'])
            doc = store.load(project_id)
            print('[%s] saved in the store as revision %d: %s' % (key, saved['revision'], project.name))
        else:
            project = folder / 'project.json'
            project.write_text(json.dumps(doc, indent=1), encoding='utf-8', newline='\n')
        _, _, report = self.compiled(doc, scene)
        base = {(w['code'], w['message']) for w in baseline}
        warnings = [w for w in report['warnings'] if (w['code'], w['message']) not in base]
        unexpected = [w for w in warnings if w['code'] not in expect]
        result = dict(key=key, id=project_id, name=doc['name'], ship=doc['output']['shipAs'], ok=report['ok'],
                      errors=[(e['code'], e['message']) for e in report['errors']],
                      warnings=[(w['code'], w['message']) for w in warnings],
                      unexpected=[(w['code'], w['message']) for w in unexpected],
                      baselineWarnings=len(report['warnings']) - len(warnings),
                      notes=[(n['code'], n['message']) for n in report['notes']])
        print('[%s] compile %s; %d errors, %d warnings (%d unexpected, %d the project had before), %d notes' % (
            key, 'ok' if report['ok'] else 'FAILED', len(report['errors']), len(warnings), len(unexpected),
            result['baselineWarnings'], len(report['notes'])))
        for code, message in result['errors']:
            print('   error', code, message[:300])
        for w in warnings:
            print('   %s %s %s' % ('UNEXPECTED' if w in unexpected else 'warning', w['code'], w['message'][:300]))
        for code, message in result['notes']:
            print('   note', code, message[:300])
        if report['ok'] and not self.compile_only:
            try:
                m = build.Build(build.BuildInputs(project, self.cache, builds, self.game, None, quick=True)).run()
            except build.BuildError as error:
                print('[%s] build failed: %s' % (key, error))
                result['buildError'] = str(error)
            else:
                result['variant'] = m['variant']
                result['package'] = str(builds / m['variant'])
                result['build'] = build_summary(builds, m)
                print('[%s] built %s in %ss' % (key, m['variant'], m.get('seconds')))
                print(json.dumps(result['build'], indent=1))
        (folder / 'result.json').write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8', newline='\n')
        self.results.append(result)
        return result


def build_summary(builds, m):
    """What a quick build's reports say (its work folder, builds/.work/<build id>): each stream copy's moved actors (old
    and new places), hidden actors, valued and added actors; the base map's native edit (its landings moved, the actors
    retagged, the tiles seeded and rebuilt under moved mission objects); each intro copy's flight places moved or filled;
    the compile's warnings and notes as the Build saw them."""
    work = Path(builds) / '.work' / m['buildId']
    read = lambda p: json.loads(p.read_text(encoding='utf-8')) if p.is_file() else None  # noqa: E731
    rnd = lambda v: [round(float(x), 1) for x in v]  # noqa: E731
    out = dict(work=str(work), variant=m['variant'], seconds=m.get('seconds'), records=len(m['config']['maps']),
               replaceStreams=m.get('replaceStreams'), intros=m.get('intros'))
    copies = []
    for path in sorted(work.glob('stream-copy-*.json')):
        r = read(path) or {}
        copies.append(dict(stream=path.stem[len('stream-copy-'):], actors=r.get('actors'), hidden=r.get('hidden'),
                           moved=[dict(actor=x['actor'], old=rnd(x['old']['location']), new=rnd(x['new']['location']),
                                       yaw=[x['old']['rotation'][1], x['new']['rotation'][1]],
                                       **({'box': x['box']} if x.get('box') else {}))
                                  for x in r.get('moved') or []],
                           valued=r.get('valued'), added=r.get('added'), renamed=r.get('renamed'),
                           talk=r.get('talk')))
    out['streamCopies'] = copies
    fixture = read(work / 'lit' / ('%s.fixture.json' % m['variant'])) or {}
    native = fixture.get('nativeCopies') or {}
    out['native'] = {k: native.get(k) for k in ('landings', 'retagged', 'landingsOut', 'streamTiles', 'cleared')
                     if native.get(k)}
    if out['native'].get('retagged') is not None:
        out['retagCount'] = len(out['native']['retagged'])
    intros = []
    for path in sorted(work.glob('intro-copy-*.json')):
        r = read(path) or {}
        intros.append(dict(stream=path.stem[len('intro-copy-'):], moved=r.get('moved'), notFound=r.get('notFound'),
                           filled=r.get('filled'), renamed=r.get('renamed')))
    out['introCopies'] = intros
    report = read(work / 'compile-report.json') or {}
    out['compileWarnings'] = [w['code'] for w in report.get('warnings') or []]
    out['stages'] = [s for s in m.get('stages') or [] if s.get('stage') in ('intro', 'stream', 'native', 'warning')]
    return out


class HomeFloor:
    """An object's height over the floor it stands on, on the map whose export it comes from: the highest of that map's
    saved floors in its column at or under it (or in the columns round it, where a piece fills its own)."""

    def __init__(self, scene):
        grid = scene['tileGrid']
        self.corner = tile_corner(grid)
        self.size = (grid.get('size') or [96, 96, 64])[:3]
        self.floors = {}
        for f in (scene.get('tactical') or {}).get('floorTiles') or []:
            self.floors.setdefault(tuple(f['tile'][:2]), []).append(f['location'][2])

    def column(self, p):
        return (math.floor((p[0] - self.corner[0]) / self.size[0]), math.floor((p[1] - self.corner[1]) / self.size[1]))

    def floor_under(self, p):
        c = self.column(p)
        for reach in (0, 1, 2):
            under = [z for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1)
                     for z in self.floors.get((c[0] + dx, c[1] + dy), ()) if z <= p[2] + 24]
            if under:
                return max(under)
        return None

    def height(self, o, default=16.0):
        """How far over its floor an object stands (its own map's), or `default` where no floor is under it."""
        z = self.floor_under(o['location'])
        return float(o['location'][2] - z) if z is not None else default


class Ground:
    """The floor a project leaves, as its compile counts it (a Compiler after its run): the map's saved floor tiles that
    stay and the floor the project's flat copies give, each with its height; what stands on a tile (the project's copies
    taller than a floor, the map's own pieces it leaves that the game counts for walking, and on a map whose pieces are
    not cleared the map's filled tiles); what covers it overhead (the project's copies, and the map's building volumes
    where its pieces stay). Tiles are counted from the game's corner (tileGrid.tiles), as the compiler counts a mission
    object's and a soldier point's."""

    def __init__(self, c):
        self.c = c
        scene = c.scene
        grid = scene['tileGrid']
        self.corner = tile_corner(grid)
        self.origin = [float(v) for v in grid['origin'][:3]]
        self.size = [float(v) for v in (grid.get('size') or [96, 96, 64])[:3]]
        g = c.mission_edits.grid_box()
        self.grid = g
        self.dims = [int(round((g[3 + k] - g[k]) / self.size[k])) for k in range(3)]
        self.floor = {}
        for f in c.floor_edits.floor_records_now():
            self.floor[tuple(f['tile'])] = float(f['location'][2])
        tops = {}
        for cp in c.copies:
            if cp.get('box'):
                tops.setdefault(cp['label'], float(cp['box'][5]))
        added, _ = c.floor_edits.added_floors()
        for t, label in added.items():
            self.floor.setdefault(tuple(t), tops.get(label, self.corner[2] + t[2] * self.size[2] + 1.0))
        self.cleared = bool(c.mission_edits.pieces_cleared)
        self.blockers = [(cp['box'], False) for cp in c.copies
                         if cp.get('box') and cp.get('actorClass') != 'XComLadder' and not cp.get('ladder')
                         and cp['box'][5] - cp['box'][4] > FLOOR_THICK]
        self.blockers += [(b, True) for b, _, _ in c.mission_edits.map_blockers()]
        self.covers = [cp['box'] for cp in c.copies if cp.get('box') and cp.get('actorClass') != 'XComLadder']
        self.full = set()
        self.rooms = []
        if not self.cleared:
            self.full = {(x, y, z) for x, y, z0, z1 in (scene.get('tactical') or {}).get('fullTiles') or []
                         for z in range(z0, z1 + 1)}
            for b in scene.get('buildings') or []:
                for f in b.get('floors') or []:
                    self.rooms += [box for box in f.get('boxes') or []]
        levels = {}
        for t in self.floor:
            levels[t[2]] = levels.get(t[2], 0) + 1
        self.ground_level = max(levels, key=lambda lv: (levels[lv], -lv)) if levels else 0

    # ------------------------------------------------------------ places
    def centre(self, t):
        return (self.corner[0] + (t[0] + 0.5) * self.size[0], self.corner[1] + (t[1] + 0.5) * self.size[1])

    def column(self, p):
        return (int(math.floor((p[0] - self.corner[0]) / self.size[0])), int(math.floor((p[1] - self.corner[1]) / self.size[1])))

    def tile_of(self, p):
        return self.column(p) + (int(math.floor((p[2] - self.corner[2]) / self.size[2])),)

    def stand(self, t, over):
        """The height for a thing `over` units over the floor of tile t (its height over its floor on its own map), held
        within the two levels the compiler finds its floor in (the tile's level and the one over it): a thing sunk into
        its floor on its own map (an array's or a pod's place under a pavement's top) is sunk no further than the
        tile's level reaches."""
        z = self.floor[t] + over
        bottom = self.corner[2] + t[2] * self.size[2]
        return round(min(max(z, bottom + 0.5), bottom + 2 * self.size[2] - 0.5), 4)

    def in_grid(self, t):
        return 0 <= t[0] < self.dims[0] and 0 <= t[1] < self.dims[1]

    def clamp(self, p, margin=1):
        """A place's column held inside the grid, `margin` tiles in from its sides."""
        c = self.column(p)
        return (min(max(c[0], margin), self.dims[0] - 1 - margin), min(max(c[1], margin), self.dims[1] - 1 - margin))

    def levels_of(self, column):
        if not hasattr(self, '_columns'):
            self._columns = {}
            for t in self.floor:
                self._columns.setdefault(t[:2], []).append(t[2])
        return self._columns.get(tuple(column), [])

    # ------------------------------------------------------------ what a tile holds
    def blocked(self, t, z):
        x, y = self.centre(t)
        for b, own in self.blockers:
            if own and b[4] < z - SUNK:
                continue
            if b[0] <= x <= b[1] and b[2] <= y <= b[3] and b[4] < z + HEADROOM and b[5] > z + 8:
                return True
        return (t[0], t[1], t[2]) in self.full or (t[0], t[1], t[2] + 1) in self.full

    def covered(self, t, z):
        """Whether something stands over the tile (a roof, an upper floor): the project's copies over it, or a room of
        the map's buildings it is in."""
        x, y = self.centre(t)
        if any(b[0] <= x <= b[1] and b[2] <= y <= b[3] and b[4] > z + 8 for b in self.covers):
            return True
        return any(r['min'][0] <= x <= r['max'][0] and r['min'][1] <= y <= r['max'][1] and r['min'][2] - 8 <= z <= r['max'][2]
                   for r in self.rooms)

    def free(self, t, outdoor=False):
        """Whether a floor tile (x, y, level) can take a thing: in the grid, floor at that level, nothing standing on it,
        and (outdoor) nothing over it."""
        if not self.in_grid(t) or t not in self.floor:
            return False
        z = self.floor[t]
        return not self.blocked(t, z) and not (outdoor and self.covered(t, z))

    def block_free(self, t, outdoor=False, reach=1):
        """A tile and the tiles round it (reach) free at the tile's floor height (within 8)."""
        z = self.floor.get(t)
        if z is None:
            return False
        for dx in range(-reach, reach + 1):
            for dy in range(-reach, reach + 1):
                u = next(((t[0] + dx, t[1] + dy, lv) for lv in self.levels_of((t[0] + dx, t[1] + dy))
                          if abs(self.floor[(t[0] + dx, t[1] + dy, lv)] - z) <= 8), None)
                if u is None or not self.free(u, outdoor):
                    return False
        return True

    def nearest(self, column, used=(), avoid=(), level=None, outdoor=False, reach=0, least=0.0, most=None, apart=()):
        """The free floor tile (x, y, level) nearest a column: on `level` (default the map's ground level, the level
        most of its floor is on; any level when no such tile is found), not in `used`, nor in `avoid` (columns), at
        least `least` and at most `most` tiles away, at least apart[k][1] tiles from each column apart[k][0]; `reach`:
        the tiles round it free too. None when there is none."""
        used, avoid = set(used), set(avoid)
        for want in (self.ground_level if level is None else level, None):
            best = None
            for t, z in self.floor.items():
                if want is not None and t[2] != want:
                    continue
                if t in used or t[:2] in avoid:
                    continue
                d = math.hypot(t[0] - column[0], t[1] - column[1])
                if d < least or (most is not None and d > most) or (best is not None and d >= best[0]):
                    continue
                if any(math.hypot(t[0] - a[0], t[1] - a[1]) < far for a, far in apart):
                    continue
                if not (self.block_free(t, outdoor, reach) if reach else self.free(t, outdoor)):
                    continue
                best = (d, t)
            if best is not None:
                return best[1]
        return None

    # ------------------------------------------------------------ landings
    def zone_warnings(self, zone, label='zone'):
        """The compiler's own landing checks for a zone (mission_edits.check_zones: outside the grid, soldier points over
        no floor, a piece on one, too near the grid's middle for LWR's pods on a cleared map): the warnings' codes."""
        before = len(self.c.warnings)
        self.c.mission_edits.check_zones([dict(zone, id=zone.get('id') or 'probe')], labels=[label])
        out = [w['code'] for w in self.c.warnings[before:]]
        del self.c.warnings[before:]
        return out

    def landing_tiles(self, zone):
        """The tiles a zone's landing takes, at its ground's level: its six soldier points' and its evac box's."""
        ground = spawns.ground(zone)
        tiles = [self.tile_of([p[0], p[1], ground + 1]) for p, _ in spawns.place(zone)['soldiers']]
        box = spawns.evac_box(zone)
        c0, c1 = self.column([box[0], box[1]]), self.column([box[3], box[4]])
        for x in range(c0[0], c1[0] + 1):
            for y in range(c0[1], c1[1] + 1):
                cx, cy = self.centre((x, y))
                if box[0] <= cx <= box[3] and box[1] <= cy <= box[4]:
                    tiles.append(self.tile_of([cx, cy, ground + 1]))
        return tiles

    def zone_fits(self, zone):
        """Whether a zone's landing fits where it stands: the compiler's landing checks pass, and its soldier points' and
        evac box's tiles are free floor with nothing over them."""
        return not self.zone_warnings(zone) and all(self.free(t, outdoor=True) for t in self.landing_tiles(zone))

    def place_landing(self, start, height, directions, least, most, avoid=(), keep=None, kind='normal', **fields):
        """The nearest zone (a tile's middle, at `height`) to the column `start`, between `least` and `most` tiles from it,
        facing one of `directions` (tried in that order at each distance), that fits (zone_fits), none of whose tiles is
        in `avoid` (columns), and that `keep` (a test of the zone, or None) takes. None when none does."""
        best = None
        avoid = set(avoid)
        for dx in range(-int(most), int(most) + 1):
            for dy in range(-int(most), int(most) + 1):
                d = math.hypot(dx, dy)
                if d < least or d > most or (best is not None and d > best[0]):
                    continue
                cx, cy = self.centre((start[0] + dx, start[1] + dy))
                for k, direction in enumerate(directions):
                    if best is not None and (d, k) >= best[:2]:
                        continue
                    zone = dict(fields, location=[cx, cy, float(height)], direction=direction, kind=kind)
                    if any(t[:2] in avoid for t in self.landing_tiles(zone)):
                        continue
                    if not self.zone_fits(zone) or (keep is not None and not keep(zone)):
                        continue
                    best = (d, k, zone)
        return best[2] if best else None
