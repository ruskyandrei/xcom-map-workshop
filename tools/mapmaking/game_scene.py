"""A game map's export as data, the library of pieces across the game's maps, and the commands that get both ready
and search them (the agent map making plan, sections 4 and 5.2).

    scene = open_scene(ws, 'URB_Bar')           # the newest usable export in the workspace's cache
    scene = scene_of(ws, project_document)      # the export a project was made on, by its map's SHA-256
    for o in scene.by_mesh['1_Curb']: scene.box(o)

`prepare` makes a cold start work: a map not exported yet is exported by the workspace's server, and the piece
library is read when it is not there or the install changed. Every wait is bounded, and a map the install does not
have is named and the step stopped: a similar map is never taken in its place.

Places are in game units (x, y across, z up); a tile is 96 by 96 and a level 64 high, and tile (0, 0)'s low corner is
the map's `tileGrid.origin`.
"""
import math

import paths
paths.use('viewer', 'editor')

from command_results import CONFLICT, FAILED, UNAVAILABLE, Result, Stop, progress
from editor_client import EditorError
import prop_looks
import workspace
import workspace_server

TILE, LEVEL = 96, 64
# the way up of every plan of tiles in text (scene plan, cover map, a build's build-tiles.txt): as shots top draws the
# map, +x to the right and +y down the page
PLAN_WAY = 'i (x) rises to the right and j (y) down the page, as mapmaker shots top shows the map'
EXPORT_SECONDS = 1800       # a large map's first export
SCAN_SECONDS = 3600         # the library's first reading of every map of the install


def short(actor):
    return (actor or '?').split('.')[-1]


class Scene:
    """A map's scene.json with the lookups a generator and the checks use."""

    def __init__(self, data, path=None):
        self.s, self.path = data, path
        self.map = data.get('name')
        self.sha256 = (data.get('source') or {}).get('sha256')
        self.exporter = data.get('exporterVersion')
        self.mesh_names = {key: short(mesh.get('name')) for key, mesh in data['meshes'].items()}
        self.objs = [o for o in data['objects'] if not o.get('hidden')]
        self.by = {short(o['actor']): o for o in data['objects']}
        self.by_mesh = {}
        for o in self.objs:
            self.by_mesh.setdefault(self.mesh_names.get(o['mesh'], '?'), []).append(o)
        grid = data['tileGrid']
        self.origin = list(grid['origin'])
        # (the corner the game counts its tiles from: its world data's, a unit under the level volume's on every axis
        # for an export that names none; the compiler's tile_corner)
        self.tiles = [float(v) for v in grid['tiles'][:3]] if grid.get('tiles') else [float(v) - 1 for v in self.origin[:3]]
        self.dimensions = list(grid['dimensions'])

    def mesh(self, o):
        return self.mesh_names.get(o['mesh'], '?')

    def tile(self, x, y):
        """The tile coordinates of a place, fractions kept: (i, j)."""
        return (x - self.origin[0]) / TILE, (y - self.origin[1]) / TILE

    def place(self, i, j, level=0):
        """The low corner of tile (i, j) at a level, in game units."""
        return self.origin[0] + TILE * i, self.origin[1] + TILE * j, self.origin[2] + LEVEL * level

    def local(self, o, deg=None):
        """The piece's box about its pivot from its mesh's bounds, [x0, x1, y0, y1, z0, z1], at its own turn about
        the vertical (or at `deg`); None for a mesh without bounds. A quick estimate for studying a map: a source's
        measured box (piece_sources.py) is the one a generator places by."""
        b = self.s['meshes'][o['mesh']].get('bounds')
        if not b: return None
        c, e = b[:3], b[3:6]
        sx, sy, sz = o['scale']
        yaw = math.radians(o['rotation'][1] * 360 / 65536 if deg is None else deg)
        pts = [((c[0] + a * e[0]) * sx, (c[1] + bb * e[1]) * sy) for a in (-1, 1) for bb in (-1, 1)]
        xs = [p[0] * math.cos(yaw) - p[1] * math.sin(yaw) for p in pts]
        ys = [p[0] * math.sin(yaw) + p[1] * math.cos(yaw) for p in pts]
        zs = sorted(((c[2] - e[2]) * sz, (c[2] + e[2]) * sz))
        return [min(xs), max(xs), min(ys), max(ys), zs[0], zs[1]]

    def box(self, o):
        """The piece's box in the world, or None."""
        box = self.local(o)
        if not box: return None
        x, y, z = o['location']
        return [x + box[0], x + box[1], y + box[2], y + box[3], z + box[4], z + box[5]]

    def first(self, mesh, cls=None, unscaled=True):
        """One placing of a mesh to copy from: of class `cls` when given, else the class most of its placings in the
        play area have; an unscaled one where there is one."""
        found = [o for o in self.by_mesh.get(mesh, []) if cls is None or o['actorClass'] == cls]
        if not found: return None
        if cls is None:
            counts = {}
            for o in found:
                if o.get('sceneryRole') != 'backdrop': counts[o['actorClass']] = counts.get(o['actorClass'], 0) + 1
            if counts:
                best = max(sorted(counts), key=counts.get)
                found = [o for o in found if o['actorClass'] == best]
        plain = [o for o in found if all(abs(v - 1) < 1e-3 for v in o['scale'])]
        return (plain if unscaled and plain else found)[0]


def source_folders(ws):
    """The workspace's source folders, including the game an import reads its streams from."""
    import settings
    imported = getattr(ws, 'imported', None)
    game = settings.game_install(ws.settings())[0] if imported and hasattr(ws, 'settings') else None
    return dict(imported=imported, game=game)


def open_scene(ws, map_id):
    """The newest usable export of a map in the workspace's cache. Stop (unavailable) when it has none."""
    import catalogue
    try:
        digest, key = catalogue.local_source(ws.cache, map_id, **source_folders(ws), pin_install=True)
        selected = catalogue.read_map(ws.cache, map_id, digest, key)
    except (OSError, ValueError) as error:
        raise Stop(UNAVAILABLE, 'the workspace\'s cache can\'t be read (%s)' % error)
    if selected is None:
        raise Stop(UNAVAILABLE, 'the map %s is not prepared in this workspace' % map_id, code='not-prepared',
                   next='mapmaker prepare %s' % map_id)
    path, data = selected
    return Scene(data, path)


def scene_of(ws, document):
    """The export a project edits: its source map's, by the SHA-256 the project names (as the Build finds it)."""
    import compiler
    try:
        path, data = compiler.find_export(ws.cache, document, **source_folders(ws))
    except compiler.ExportMissing as error:
        raise Stop(UNAVAILABLE, str(error).split(': prepare')[0] + ' (this workspace\'s cache)', code='not-prepared',
                   next='mapmaker prepare --blank <key> --no-library' if 'blankBase' in document else
                   'mapmaker prepare %s' % (document.get('source') or {}).get('map'))
    return Scene(data, path)


# ---- getting ready -------------------------------------------------------------------------------------------------

def listed(client, map_id):
    """The map's entry in the server's list, by its id in any case. Stop when the install has no such map."""
    maps = client.get('/maps.json').get('maps') or []
    entry = next((m for m in maps if m['id'].lower() == str(map_id).lower()), None)
    if entry is None:
        close = sorted(m['id'] for m in maps if str(map_id).lower()[:4] in m['id'].lower())[:8]
        raise Stop(UNAVAILABLE, 'the game install has no map %r%s' % (map_id, ' (near it: %s)' % ', '.join(close) if close else ''),
                   code='no-map', next='mapmaker maps lists the install\'s maps; an imported map is imported in the editor first')
    return entry


def ensure_export(client, map_id, wait=EXPORT_SECONDS):
    """The map exported by the server if it is not yet, or its export is an older exporter's. Gives its entry."""
    entry = listed(client, map_id)
    if entry.get('ready') and not entry.get('outdated'):
        return entry
    progress('preparing %s (its first export takes a minute or more)' % entry['id'])
    path = '/maps/%s/export' % entry['id']
    try:
        client.post(path, {'prepare': True} if entry.get('ready') else {})
    except EditorError as error:
        if not error.conflict: raise
        # (one map at a time: another is being prepared; its end is waited for, then this one asked again)
        other = (error.body or {}).get('exporting') if isinstance(error.body, dict) else None
        progress('waiting for %s, which is being prepared' % (other or 'another map'))
        try:
            client.follow('/maps/%s/export.json' % (other or entry['id']), lambda a: not a.get('exporting'), wait, every=3)
        except TimeoutError as error:
            raise Stop(FAILED, '%s is still being prepared: %s' % (other or 'another map', error),
                       next='mapmaker prepare %s again when it is done' % entry['id'])
        client.post(path, {'prepare': True} if entry.get('ready') else {})

    def done(answer):
        if answer.get('state') == 'failed' or answer.get('error'):
            raise Stop(FAILED, '%s could not be prepared: %s' % (entry['id'], answer.get('error') or 'its export failed'))
        return answer.get('state') == 'ready' and not answer.get('busy')
    try:
        client.follow('/maps/%s/export.json' % entry['id'], done, wait, every=3,
                      progress=lambda a: a.get('progress') and progress('  %s' % (a['progress'],)))
    except TimeoutError as error:
        raise Stop(FAILED, str(error), next='mapmaker prepare %s again: the export goes on in the server' % entry['id'])
    return listed(client, map_id)


def ensure_library(client, wait=SCAN_SECONDS, *, refresh=False):
    """Read the piece library if missing, out of date, or explicitly requested. Give its summary."""
    status = client.get('/library.json')['status']
    running = status['scan'].get('state') == 'running'
    if refresh and running and status['scan'].get('merge'):
        raise Stop(CONFLICT, 'An imported map is being added to the library. Wait for it to finish before a full scan.',
                   next='mapmaker prepare --refresh-library')
    if not refresh and status.get('ready') and not status.get('stale') and not running:
        return status['summary']
    progress('reading the pieces of every map of the install (some minutes)')
    if not running:
        client.post('/library/scan')

    def done(answer):
        if answer.get('state') == 'failed' or answer.get('error'):
            raise Stop(FAILED, 'the piece library could not be read: %s' % (answer.get('error') or 'the scan failed'))
        return answer.get('state') != 'running'
    try:
        client.follow('/library/scan.json', done, wait, every=5, progress=lambda a: a.get('progress') and progress('  %s' % (a['progress'],)))
    except TimeoutError as error:
        raise Stop(FAILED, str(error), next='mapmaker prepare again: the reading goes on in the server')
    status = client.get('/library.json')['status']
    if not status.get('ready'):
        raise Stop(FAILED, 'the piece library is still not there after its scan')
    return status['summary']


def library_index(client):
    """The library's index ({entries, donors, ...}), read after making sure it is there."""
    ensure_library(client)
    answer = client.get('/library.json', query={'index': 1}, timeout=300)
    if not answer.get('index'):
        raise Stop(FAILED, 'the server gave no piece library')
    return answer['index']


# ---- searching the library -----------------------------------------------------------------------------------------

def matches(words, text):
    """Whether every word of `words` (split at spaces) is in `text`, in any case. Plain words, no pattern signs: a
    command line through a .cmd launcher mangles |, ^, & and %."""
    text = text.lower()
    return all(word in text for word in str(words).lower().split())


def of_kind(kind, e):
    """Whether a library entry is of a kind holding `kind` (any case, part of a word): its kind (Scenery,
    Destructible, Car, Door, Fire, Water, ...) or its family (scenery, destructible, car, effect, sound, flare, ...)."""
    return matches(kind, e.get('kind') or '') or matches(kind, e.get('family') or '')


def kinds_of(index):
    """The library's kinds and families, as --kind matches them: ([kinds], [families])."""
    entries = index['entries']
    return (sorted({e.get('kind') for e in entries if e.get('kind')}, key=str.lower),
            sorted({e.get('family') for e in entries if e.get('family')}, key=str.lower))


AFTER_DESTRUCTION = dict(wreckage='mesh', gone='gone', unknown='unknown')
LOOK_LABEL = dict(mesh='leaves wreckage', gone='disappears', unknown='destroyed look unknown')


def add_actor_filters(parser):
    parser.add_argument('--actor-class', metavar='CLASS', help='match the exact actor class (any case), e.g. '
                        'StaticMeshActor or XComLevelActor. For an assembly this describes the primary actor')
    parser.add_argument('--after-destruction', choices=AFTER_DESTRUCTION,
                        help='only XComDestructibleActor props that leave a replacement mesh (wreckage), disappear '
                        '(gone) or have no confirmed outcome (unknown). This describes the appearance only. '
                        'Check collision and cover separately')


def destroyed_look(record):
    """The primary actor's indexed look or a prepared map actor's exported state. Older data can lack both."""
    if record.get('actorClass') != 'XComDestructibleActor':
        return None
    if 'destroyedLook' in record:
        return record['destroyedLook'] if record['destroyedLook'] in LOOK_LABEL else 'unknown'
    return prop_looks.destroyed_look((record.get('destruction') or {}).get('states'))


def look_fields(look):
    return {'destroyedLook': look} if look else {}


def look_label(look):
    return '  [%s]' % LOOK_LABEL[look] if look else ''


def matches_actor(record, actor_class, after_destruction):
    if actor_class and (record.get('actorClass') or '').casefold() != actor_class.casefold():
        return False
    return not after_destruction or destroyed_look(record) == AFTER_DESTRUCTION[after_destruction]


def search(index, words, kind=None, placeable=True, *, actor_class=None, after_destruction=None):
    """The library's entries matching the name, mesh, particle system or sound words and optional kind, actor class
    and destruction filters. Only those that can be placed unless `placeable` is False."""
    out = []
    for e in index['entries']:
        if placeable and not e.get('placeable'): continue
        if kind and not of_kind(kind, e): continue
        if not matches_actor(e, actor_class, after_destruction): continue
        if matches(words, '%s %s' % (e['name'], e.get('mesh') or e.get('system') or e.get('cue') or '')):
            out.append(e)
    return sorted(out, key=lambda e: (e['name'].lower(), -e['placed']['count']))


def entry_line(e):
    size, source = e.get('size'), e['source']
    return '%-14s %-40s %-16s %s%s  %s:%s  placed %d in %d map(s)%s%s' % (
        (e.get('kind') or '')[:14], e['name'][:40], ('%.0fx%.0fx%.0f' % tuple(size)) if size else '',
        e.get('actorClass') or '', look_label(destroyed_look(e)),
        source['package'], source['actor'], e['placed']['count'], e['placed']['maps'],
        '' if e.get('placeable') else '  NOT PLACEABLE: %s' % str(e.get('reason'))[:60],
        '  (assembly of %d)' % e['assembly']['members'] if e.get('assembly') else '')


# ---- commands ------------------------------------------------------------------------------------------------------

def maps_with_pieces(index, words):
    """Join all matching library entries to their placing maps, including other copies of the exemplar."""
    donors = index.get('donors') or []
    found = {}
    for e in search(index, words, placeable=False):
        ids = (e.get('placed') or {}).get('in')
        packages = [donors[i]['package'] for i in ids if type(i) is int and 0 <= i < len(donors)] if ids is not None else [
            (e.get('source') or {}).get('package')]
        for package in packages:
            if package:
                found.setdefault(package.casefold(), set()).add(e['name'])
    return {k: sorted(v, key=str.casefold) for k, v in found.items()}


def run_maps(args):
    ws = workspace.current(args)
    result = Result('maps')
    with workspace_server.session(ws) as client:
        maps = [m for m in client.get('/maps.json').get('maps') or [] if not m.get('blankBase')]
        held = None
        if args.contains:
            index = library_index(client)
            for term in args.contains:
                matches_here = maps_with_pieces(index, term)
                held = matches_here if held is None else {
                    name: sorted(set(held[name] + matches_here[name]), key=str.casefold)
                    for name in held.keys() & matches_here.keys()}
    rows = [m for m in maps if not args.words or matches(' '.join(args.words), '%s %s' % (m['id'], m.get('label') or ''))]
    if held is not None:
        rows = [m for m in rows if m['id'].casefold() in held]
    result.data['maps'] = [dict(id=m['id'], label=m.get('label'), prepared=bool(m.get('ready') and not m.get('outdated')),
                                missions=[x.get('type') for x in m.get('missions') or []]) for m in rows]
    result.summary = '\n'.join('%-34s %-28s %s%s' % (m['id'], (m.get('label') or '')[:28], 'prepared' if m.get('ready') and not m.get('outdated') else '-',
                                                     '  ' + ', '.join(x.get('type') or '?' for x in m.get('missions') or []))
                               for m in rows) or (
        'No map\'s name or title has %r: the words are matched against each map\'s file name and its title in the game '
        '(a pier, not "docks"). mapmaker maps alone lists all %d.' % (' '.join(args.words), len(maps)))
    if held is not None:
        for row in result.data['maps']:
            row['matches'] = held[row['id'].casefold()]
        result.summary = '\n'.join('%s  %s  %s' % (m['id'], m['label'] or '', ', '.join(m['matches'][:8]))
                                   for m in result.data['maps']) or 'No listed map contains a matching indexed piece.'
    elif not rows:
        result.next = 'Try mapmaker maps --contains "<piece words>" to search the piece library.'
    return result


def run_prepare(args):
    ws = workspace.current(args)
    result = Result('prepare', args.blank or ', '.join(args.map) or 'the piece library')
    with workspace_server.session(ws) as client:
        if args.blank:
            import blank_maps
            blank_maps.restore(ws, client, args.blank, result)
        for map_id in args.map:
            entry = ensure_export(client, map_id)
            scene = open_scene(ws, entry['id'])
            import map_sources
            import library
            local = map_sources.library_entry(ws.imported, entry['id'])
            if local and local.get('actorListUnreadable') is True:
                result.warn('unreadable-actor-list', map_sources.ACTOR_LIST_NOTE, entry['id'])
            if local and local.get('licensee') == 59 and not library.lends(local):
                result.warn('unconverted-donor', '%s is an unconverted Enemy Unknown map. Its export can be studied, '
                            'but conversion for Enemy Within is required before it can lend pieces.' % entry['id'])
            result.note('prepared', '%s (%s): %d by %d tiles, %d levels, %d pieces' % (
                entry['id'], entry.get('label') or '', *scene.dimensions, len(scene.objs)), entry['id'])
        if not args.no_library:
            summary = ensure_library(client, refresh=args.refresh_library)
            result.note('library', 'the piece library: %d kinds of piece from %d maps' % (summary['entries'], summary['donors']))
    result.summary = 'Ready.'
    return result


def run_library(args):
    ws = workspace.current(args)
    result = Result('library', ' '.join(args.words))
    with workspace_server.session(ws) as client:
        index = library_index(client)
    if args.kind and not any(of_kind(args.kind, e) for e in index['entries']):
        kinds, families = kinds_of(index)
        result.data.update(entries=[], kinds=kinds, families=families)
        result.summary = ('No piece of the library is of a kind holding %r. --kind matches, in any case and as part of a '
                          'word, a piece\'s kind: %s; or its family: %s.' % (args.kind, ', '.join(kinds), ', '.join(families)))
        result.next = ' '.join(['mapmaker library', *args.words, '--kind <one of these>'])
        return result
    found = search(index, ' '.join(args.words), args.kind, placeable=not args.all,
                   actor_class=args.actor_class, after_destruction=args.after_destruction)
    result.data['entries'] = [dict(key=e['key'], name=e['name'], kind=e.get('kind'), size=e.get('size'), source=e['source'],
                                   placeable=e.get('placeable'), placed=e['placed']['count'], maps=e['placed']['maps'],
                                   assembly=bool(e.get('assembly')), actorClass=e.get('actorClass'),
                                   **look_fields(destroyed_look(e))) for e in found[:args.limit]]
    if not index.get('destroyedLooks') and (args.after_destruction or any('destroyedLook' in e for e in result.data['entries'])):
        result.note('older-library', 'This library predates destroyed looks. Run mapmaker prepare --refresh-library '
                    'to include them. Until then, missing outcomes count as unknown.')
    lines = [entry_line(e) for e in found[:args.limit]]
    if len(found) > args.limit: lines.append('... and %d more (add a word, or --limit)' % (len(found) - args.limit))
    result.summary = '\n'.join(lines) if lines else 'No piece matches.'
    return result


def building_rows(scene, boxes_detail=False):
    """Each building of a map: its volume's short name, its floors' boxes and what stands in them."""
    rows = []
    for b in scene.s.get('buildings') or []:
        boxes = [box for f in b['floors'] for box in f['boxes']]
        if not boxes: continue
        lo = [min(box['min'][k] for box in boxes) for k in range(3)]
        hi = [max(box['max'][k] for box in boxes) for k in range(3)]
        inside = [o for o in scene.objs if all(lo[k] - (10 if k < 2 else 70) <= o['location'][k] <= hi[k] + 10 for k in range(3))]
        i0, j0 = scene.tile(lo[0], lo[1])
        rows.append(dict(volume=short(b.get('actor') or b.get('name')), ufo=bool(b.get('isUfo')), floors=len(b['floors']),
                         low=[round(v, 1) for v in lo], high=[round(v, 1) for v in hi], pieces=len(inside),
                         tiles=[round((hi[0] - lo[0]) / TILE, 1), round((hi[1] - lo[1]) / TILE, 1)], at=[round(i0, 1), round(j0, 1)],
                         levels=[round((min((box['min'][2] for box in f['boxes']), default=lo[2]) - scene.origin[2]) / LEVEL, 1)
                                 for f in b['floors']]))
        if boxes_detail:
            from building_edits import fixed_building
            row = rows[-1]
            row['fixed'] = fixed_building(b)
            row['boxes'] = []
            for k, f in enumerate(b['floors'], 1):
                volumes, plain = f.get('volumes') or [], f.get('plain') or []
                if len(volumes) != len(f['boxes']):
                    continue  # missing box, so their order cannot identify the remaining volumes
                for n, (volume, box) in enumerate(zip(volumes, f['boxes'])):
                    row['boxes'].append(dict(floor=k, volume=short(volume), box=box['min'] + box['max'],
                                             plain=plain[n] if n < len(plain) else None))
    return rows


def run_scene_buildings(args):
    ws = workspace.current(args)
    scene = open_scene(ws, args.map)
    result = Result('scene buildings', scene.map)
    rows = building_rows(scene, boxes_detail=args.boxes)
    result.data['buildings'] = rows
    lines = []
    for r in rows:
        lines.append('%-26s %5.1f x %-5.1f tiles at tile (%.1f, %.1f), %d floor(s) at levels %s, %d pieces%s' % (
            r['volume'], *r['tiles'], *r['at'], r['floors'], ', '.join('%g' % v for v in r['levels']), r['pieces'], '  (UFO)' if r['ufo'] else ''))
        if args.boxes:
            if r['fixed']:
                lines.append('  Read only because %s.' % r['fixed'])
            for entry in r['boxes']:
                lines.append('  Floor %d  %s  %s%s' % (entry['floor'], entry['volume'], entry['box'],
                                                       '  (notched)' if entry['plain'] is False else ''))
    result.summary = '\n'.join(lines) or 'This map has no buildings.'
    return result


def add_commands(commands):
    p = commands.leaf('maps', run_maps, 'List the maps of the game install, and which are prepared here')
    p.add_argument('--contains', action='append', metavar='WORDS', help='find maps by indexed piece or mesh name without exporting them. Repeat for different pieces on the same map')
    p.add_argument('words', nargs='*', help='only maps whose id or label holds every word (any case)')
    p = commands.leaf('prepare', run_prepare, 'Prepare missing maps and changed imports, then read the piece library',
                      description='Make sure each named map is exported into this workspace\'s cache by the current exporter '
                      'and that the library of pieces across the game\'s maps is read. Both are slow the first time and '
                      'quick afterwards. A scan in progress includes pending imports. A map the install does not have '
                      'is named, and nothing is prepared in its place. '
                      'Check the warnings if Import could not verify which objects are active.')
    p.add_argument('map', nargs='*', help='map ids as mapmaker maps lists them (the base map, and maps to study or copy from)')
    p.add_argument('--blank', metavar='KEY', help='restore the local New map package and export from this project recipe. '
                   'Older starters may need up to three builds to match the saved digest. See starterBuild in --json.')
    scan = p.add_mutually_exclusive_group()
    scan.add_argument('--no-library', action='store_true', help='leave the piece library as it is')
    scan.add_argument('--refresh-library', action='store_true', help='read every map again to update the workspace '
                      'piece index, including destroyed looks on older libraries. This can take several minutes')
    p = commands.leaf('library', run_library, 'Search all maps by piece name, kind, actor class or destroyed look',
                      description='Search the library of pieces across the game\'s maps. Each line gives the kind, the name, the '
                      'size in game units (x by y by z), actor class, destroyed look where applicable, a source to copy '
                      'from (map:actor) and how often the game places it.')
    p.add_argument('words', nargs='*', help='words the name, mesh, particle system or sound must all hold (any case)')
    add_actor_filters(p)
    p.add_argument('--kind', help='only pieces whose kind or family holds this word (any case, part of a word). The kinds '
                   'are the library\'s own, as each line\'s first column shows them: by the piece\'s class (Scenery, '
                   'Destructible, Fracturing, Collectible, ...), an assembly\'s (Car, Van, Door), an effect\'s or sound\'s '
                   'group (Fire, Water, Smoke and steam, Machines, ...); the families are scenery, destructible, car, '
                   'effect, sound, flare and the like. A word that names none answers with them all')
    p.add_argument('--all', action='store_true', help='also pieces that cannot be placed, with why')
    p.add_argument('--limit', type=int, default=60, help='how many to list (default 60)')
    commands.group('scene', 'Study a prepared map: its pieces, buildings and plan')
    p = commands.leaf('buildings', run_scene_buildings, 'List a map\'s buildings: size, place, floors and how much stands in each',
                      group='scene')
    p.add_argument('map', help='a prepared map')
    p.add_argument('--boxes', action='store_true', help='show each floor volume and its box in game units, floor 1 first. '
                   'Use mapmaker api base_floor_box to edit one in a generator')
