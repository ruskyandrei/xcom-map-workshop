"""The XCOM Map Workshop's server and its command line: `serve` runs the editor's server (the one xcom_editor.cmd
starts), `export` exports a map of the install into the cache, and `settings`, `library` and `doctor` do what --help
says of them."""
import argparse
import errno
from functools import partial
import hmac
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import socket
import sys
import threading
import time
import webbrowser
from urllib.parse import parse_qs, unquote, urlsplit
from export import export_map, stream_package, EXPORT_VERSION
from catalogue import PackageDigests, load_catalogue, public_catalogue, with_install
from projects import CONDITIONS, ProjectError, ProjectStore, draft_query
from prefabs import MAX_PICTURE, PrefabStore
from prefab_tests import PrefabTests
from builds import BuildRunner, package_options
import editor_log
from bug_report import BugReports, default_folder as reports_folder
import build_light
from buildqueue import BuildQueue
from exports import ExportRunner
from play import Player
from gamesetup import GameSetup
from families import FamilyCache
from collision import CollisionCache
from audio import OggError, WaveCache, byte_range
import atmosphere
import sun_curve
import background_sound
from generated import GeneratedError, Meshes as GeneratedMeshes
import made_store  # (tools/bake, on the path from generated's import)
import looks as made_looks
from library import LibraryRunner, pieces_root
from precache import PrecacheRunner
import guide
import gamemaps
import manager
import map_sources
import pictures
import project_folders
import texture
from atomic_files import write_bytes as atomic_write
from settings import (IMPORTED_FOLDER, KEYS, doctor, editor_folder, game_config, game_cooked, game_kind, load_settings,
                      resolve_game, save_settings, settings_path)

WEB = Path(__file__).resolve().parent / "web"


class Live:
    """What the server serves that choosing another game install replaces (gamesetup.py): the map list with the
    install's maps, their exporter, and the player (Play in game: its settings)."""

    def __init__(self, catalogue, exports=None, player=None, library=None):
        self.catalogue, self.exports, self.player, self.library = catalogue, exports, player, library


MAIN_PORT = 8768     # the main viewer/editor server (AGENTS.md): the one that prunes old exports (prune.py)


def install_catalogue(catalogue, cache_root, settings, prune=False, imported=None):
    """The exported maps' catalogue with every map the game install plays and every map of the library of imported
    maps (`imported`, its folder, or None; map_sources.maps), each exported on first open, and the exporter for them:
    (catalogue, exports or None). `prune`: the exporter deletes a map's older generations once it has switched the map
    to a new one (the main server's)."""
    if settings['game'] is None: return catalogue, None
    game, note = resolve_game(settings['game'])
    if game is None:
        print(f"Only exported maps are listed: {note}", flush=True)
        return catalogue, None
    try:
        # each exported map serves its export of the install's own file of it, or the library's (review finding 18)
        digests = PackageDigests(cache_root)
        def digest(name):
            path = map_sources.package_of(game, imported, name)
            try: return digests.digest(path) if path else None
            except OSError: return None
        listed = map_sources.maps(game, imported)
        # a map taken out of the library leaves its exports in the cache: they are not listed again (map_import.remove)
        gone = {n.casefold() for n in map_sources.removed_names(imported)} - {n.casefold() for n in listed}
        if gone:
            catalogue = dict(catalogue, maps={n: e for n, e in catalogue['maps'].items() if n.casefold() not in gone})
        catalogue = with_install(catalogue, listed, digest, files=digests)
        digests.save()
        return catalogue, ExportRunner(catalogue, cache_root, settings['game'], prune=prune, digests=digests,
                                       imported=imported)
    except (OSError, ValueError) as error:
        print(f"Only exported maps are listed: {error}", flush=True)
        return catalogue, None


def install_busy(live, precache):
    """Another install is chosen only when nothing works on this one (review finding 48; the build queue has its own
    guard): a map export, a library scan or the cache job would go on into the old install's catalogue, beside a new
    runner that allows a second at once. ProjectError 409 saying what runs."""
    busy = []
    exporting = live.exports.running() if live.exports else None
    if exporting: busy.append(f'{exporting} is being prepared')
    if live.library and live.library.running(): busy.append('the library of pieces is being read')
    if precache and precache.running(): busy.append('Cache everything is running')
    if busy:
        said = '; '.join(busy)
        raise ProjectError(409, f'{said[:1].upper() + said[1:]}: wait for it, or cancel it, before choosing another game '
                                'install.', code='install-busy')


def check_identity_revision(imports, document):
    """A saved page binds its preview to the project revision and package it actually opened.
    Transfers and unsaved maps supply a proposed output without binding to a local project ID."""
    if 'id' not in document and 'revision' not in document:
        return
    current = imports.projects.load(imports.projects.check_id(document.get('id')))
    saved, source = current['source'], document['source']
    if (type(document.get('revision')) is not int or document['revision'] != current.get('revision', 0)
            or document.get('output') != current.get('output') or document.get('blankBase') != current.get('blankBase')
            or any(saved.get(k) != source.get(k) for k in ('map', 'sha256'))):
        raise ProjectError(409, 'The saved project has changed. Reopen it to check its mission records.')
    package = map_sources.package_of(imports.game(), imports.imported, source['map'])
    digests = getattr(imports.live.exports, 'digests', None) or PackageDigests()
    try:
        sha = digests.digest(package)[0] if package else None
    except OSError:
        sha = None
    if sha != source['sha256']:
        raise ProjectError(409, 'The base package changed or is missing. Check the map source and reopen the project.')


def identity_preview(imports, request):
    """Project draft → shared record preview. No name reservation, creation or package preparation."""
    import map_identity
    from projects import OUTPUT_NAME
    if not isinstance(request, dict) or not isinstance(document := request.get('document'), dict):
        raise ProjectError(400, 'Send a project document for the preview.')
    source, output = document.get('source'), document.get('output')
    name = source.get('map') if isinstance(source, dict) else None
    stem = output.get('shipAs') if isinstance(output, dict) else None
    provisional = request.get('provisional', False)
    if not isinstance(provisional, bool):
        raise ProjectError(400, 'The preview needs a boolean provisional flag.')
    if provisional and not stem:
        stem = 'ExampleMap'
    if not isinstance(stem, str) or not OUTPUT_NAME.fullmatch(stem):
        raise ProjectError(422, 'The preview needs an output package name.')
    if not isinstance(name, str) or len(name) > 128 or not map_sources.NAME.fullmatch(name):
        raise ProjectError(422, 'Select a source map to preview.')
    selected = document.get('missions')
    if selected is not None and (not isinstance(selected, list) or len(selected) > 256 or
                                 not all(isinstance(item, dict) for item in selected)):
        raise ProjectError(422, 'Send up to 256 mission selections.')
    game = imports.game() if imports is not None else None
    if game is None:
        raise ProjectError(422, 'Choose a game install before previewing mission records.')
    check_identity_revision(imports, document)
    blank = 'blankBase' in document
    if blank:
        import new_map
        recipe = document['blankBase']
        if issue := new_map.problem(recipe, source):
            raise ProjectError(422, issue)
        records = [new_map.record(game, recipe)]
    else:
        records = map_sources.records_of(game, imports.imported, name)
    answer = map_identity.preview(records, stem, document.get('mapIdentity'), selected, lwr=game_kind(game) == 'lwr',
                                  blank=blank, game=game, loadout_area=document.get('loadoutArea'))
    if request.get('includeLoadoutAreas') is True:
        import loadout_areas
        answer['loadoutAreas'] = loadout_areas.choices(game) if game_kind(game) == 'lwr' else []
    return dict(answer, provisional=provisional, source=name)


def landing_lines(map_id, imported=None):
    """The game install's landing-zone lines for a map (DefaultLZMutator.ini; tools/viewer/spawns.py): dict(kind: the
    install's kind (settings.game_kind), file, lines: [zone without an id, in order]). A plain install, or none set,
    has no lines. A map of the library of imported maps (`imported`, its folder) the install has no lines for takes
    its own (map_sources.landing_zones_of), `file` its map.json."""
    import spawns
    try:
        game, _ = resolve_game(load_settings()['game']) if load_settings().get('game') else (None, None)
    except (OSError, ValueError):
        game = None
    if game is None:
        return dict(kind=None, file=None, lines=[])
    ini = game_config(game) / 'DefaultLZMutator.ini'
    if not ini.is_file():
        return dict(kind=game_kind(game), file=None, lines=[])
    text = ini.read_text(encoding='latin-1')
    zones = spawns.map_lines(text, map_id)
    if not zones and map_sources.is_imported(game, imported, map_id):
        own = map_sources.landing_zones_of(game, imported, map_id)
        if own:
            zones = spawns.map_lines('\n'.join(own), map_id)
            ini = map_sources.library_entry(imported, map_id)['folder'] / map_sources.MAP_FILE
    return dict(kind=game_kind(game), file=str(ini), lines=[z for z in zones if not z.get('verbatim')])


def spawn_rules(map_id):
    """What the game install does with the map's spawn points (spawnrules.rules; editor spawns implementation plan,
    SP2): read each time, as landing_lines is, with `excluded` (whether the install's ExcludeMaps names the map)."""
    import spawnrules
    try:
        game, _ = resolve_game(load_settings()['game']) if load_settings().get('game') else (None, None)
    except (OSError, ValueError):
        game = None
    try:
        found = spawnrules.rules(game)
    except (OSError, ValueError) as error:
        found = dict(spawnrules.rules(None), error=str(error))
    return dict(found, map=map_id, excluded=spawnrules.excluded(found, map_id))


def contained(root, rel):
    """The path `rel` names under the folder `root` (absolute), or root/.denied, worked out from the text alone: a part
    that is absolute, names a drive or a network share, starts with a slash or backslash, or holds a colon or a NUL is
    refused before anything is joined, and the joined path is compared with the root without being resolved (resolving
    opens the path first: a network one would be reached; review finding 45)."""
    root = str(root)
    denied = os.path.join(root, '.denied')
    if rel and (rel[0] in '/\\' or ':' in rel or '\x00' in rel or PureWindowsPath(rel).drive
                or PureWindowsPath(rel).is_absolute() or PurePosixPath(rel).is_absolute()):
        return denied
    target = os.path.normpath(os.path.join(root, rel)) if rel else os.path.normpath(root)
    base = os.path.normcase(os.path.normpath(root))
    try:
        inside = os.path.commonpath([os.path.normcase(target), base]) == base
    except ValueError:
        inside = False
    return target if inside else denied


class LocalServer(ThreadingHTTPServer):
    allow_reuse_address = False
    # connections waiting to be taken: a page (or a script) fetching the page's modules opens dozens at once, and
    # Python's default of 5 had Windows refuse the rest while the server was taking the first
    request_queue_size = 64

    def server_bind(self):
        # Windows SO_REUSEADDR can let a second process bind the same port.
        # Fail clearly instead of serving requests from an obsolete generation.
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def asset_weight_answer(handler, method, parts, query, store):
    """(status, body) of the weight routes under /assets/ (asset_weight.answer: one asset's, a document's forecast), or
    None for another address; a write's same-origin check holds for the forecast's POST too."""
    import asset_weight
    if method != 'GET' and parts == ['weight'] and not handler.same_origin():
        raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
    return asset_weight.answer(method, parts, query, store, handler.builds.cache, handler.body_json, handler.last_manifest,
                               lambda: control_instance(handler))


def control_instance(handler):
    """The control instance's data on the server's game install (asset_weight.instance_bytes), or None without one."""
    import asset_weight
    library = getattr(handler, 'library', None)
    if library is None or library.game is None:
        return None
    try:
        with library.piece_lock:
            return asset_weight.instance_bytes(library.install(), library.shared())
    except ProjectError:
        return None


def asset_weight_one(handler, record, files, digest):
    """One placement's weight table of a model (asset_weight.forecast), for an agent's listing (asset_offers.py)."""
    import asset_weight
    return asset_weight.forecast(record, files, digest, handler.builds.cache, instance=control_instance(handler))[0]


class Handler(SimpleHTTPRequestHandler):
    # Reuse browser connections while loading hundreds of mesh/texture files.
    # HTTP/1.0 closed a socket per asset and could exhaust Windows buffers across reloads.
    protocol_version = 'HTTP/1.1'
    # Python's MIME guesses read the Windows registry, which can map .js to text/plain;
    # browsers refuse module scripts served that way. Fix the types the viewer serves.
    extensions_map = {".html": "text/html", ".js": "text/javascript", ".css": "text/css",
                      ".json": "application/json", ".glb": "model/gltf-binary", ".png": "image/png",
                      ".svg": "image/svg+xml", ".dds": "application/octet-stream"}
    # each map's families and assemblies (families.py), worked out once per server
    family_cache = FamilyCache()
    # each map's line-check collision by mesh (collision.py), its package read once per server
    collision_cache = CollisionCache()
    # each wave the Effects view previews (audio.py), read from its package once and kept within a bound
    wave_cache = WaveCache()
    # the meshes of pieces the Build makes from numbers (generated.py), kept by their numbers
    generated_meshes = GeneratedMeshes()

    def __init__(self, *args, catalogue=None, projects=None, builds=None, exports=None, player=None, live=None,
                 setup=None, library=None, prefabs=None, prefab_tests=None, precache=None, queue=None, reports=None,
                 imported=None, imports=None, stop_token=None, bake_previews=None, **kwargs):
        # what a change of the game install replaces (gamesetup.py) is read from `live` on each request, since a
        # kept-alive connection outlives it
        self.live = live or Live(catalogue, exports, player, library)
        self.projects = projects
        self.imported = imported    # the library of imported maps' folder (map_sources.py), or None
        self.imports = imports      # the import's routes (map_import.Imports), or None
        self.prefabs = prefabs
        self.prefab_tests = prefab_tests
        self.bake_previews = bake_previews      # the asset view's Bake preview (bake_preview.py), or None
        self.precache = precache
        self.builds = builds
        self.queue = queue
        self.game_setup = setup
        self.reports = reports      # Save a bug report (bug_report.py)
        self.stop_token = stop_token    # serve --stop-token: what POST /server/stop must name, or None
        # whether the request has its answer started (send_response): a failure after that closes the connection
        # instead of answering twice (answer). Each request a kept-alive connection brings starts unanswered
        # (parse_request); the handler serves its requests inside the base class's __init__, so it is set first.
        self.answered = False
        # what the editor log writes of the request (answer): its status, its answer's length and a refusal's words
        self.status, self.sent, self.refusal = None, None, None
        super().__init__(*args, directory=str(WEB), **kwargs)

    catalogue = property(lambda self: self.live.catalogue)
    library = property(lambda self: self.live.library)
    exports = property(lambda self: self.live.exports)
    player = property(lambda self: self.live.player)
    squads = property(lambda self: getattr(self.live.player, 'squads', None))

    @property
    def scene_root(self):
        default = self.catalogue['maps'].get(self.catalogue['defaultMap']) if self.catalogue['defaultMap'] else None
        return default['root'] if default and default.get('root') else None

    def send_json(self, status, value, body=True, store=True):
        payload = json.dumps(value).encode('utf8')
        if status >= 400 and isinstance(value, dict): self.refusal = value.get('error')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        if not store: self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        if body: self.wfile.write(payload)

    # Projects (by id; projects.py finds each one's file): GET /projects.json lists them; /projects/<id>/project.json (GET, PUT {expectedRevision, document})
    # and /projects/<id>/recovery.json (GET: the kept state or null; PUT; DELETE). Changes are accepted only from the viewer's own page.
    # A tool's write may name what must hold as it is made (projects.conditions): `require` in a save's body, or
    # ?require=<the same object as JSON> on a picture's PUT; the list's `conditions` names those this server checks.
    # Builds (builds.py): POST /projects/<id>/build builds the saved project ({"quick": true}: without baking its
    # lighting); GET /projects/<id>/build.json follows it; POST /builds/reveal {path} shows a builds-folder path in
    # Explorer. GET /projects/<id>/build-light.json is its last baked Build's own light (build_light.py), whose files
    # are served from /cache-builds/<buildId>/.
    def project_route(self):
        parts = urlsplit(self.path).path.strip('/').split('/')
        if parts == ['projects.json']: return ('list', None)
        if parts == ['projects', 'folders']: return ('folders', None)
        if parts == ['projects', 'output-names']: return ('names', None)
        if parts == ['projects', 'map-identity']: return ('identity', None)
        if parts == ['projects', 'new-map']: return ('new-map', None)
        if len(parts) == 3 and parts[0] == 'projects' and parts[2] in ('project.json', 'recovery.json', 'build.json'):
            return (parts[2].split('.')[0] + ('-status' if parts[2] == 'build.json' else ''), parts[1])
        if len(parts) == 3 and parts[0] == 'projects' and parts[2] in ('build', 'build-cancel'): return (parts[2], parts[1])
        # the last package's own light, a baked Build's (builds.py, build_light.py)
        if len(parts) == 3 and parts[0] == 'projects' and parts[2] == 'build-light.json': return ('build-light', parts[1])
        if parts == ['builds', 'reveal']: return ('reveal', None)
        # the project's map picture (pictures.py), and the game's own picture of a map
        if len(parts) == 3 and parts[0] == 'projects' and parts[2] == 'picture.png': return ('picture', parts[1])
        if parts == ['projects', 'picture-preview']: return ('picture-preview', None)
        if len(parts) == 2 and parts[0] == 'map-pictures' and parts[1].endswith('.png'): return ('base-picture', unquote(parts[1][:-4]))
        return None

    def send_png(self, payload):
        self.send_response(200)
        self.send_header('Content-Type', 'image/png')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def game_cooked(self):
        """The CookedPCConsole of the game install the editor reads, or None."""
        from settings import lwr_game
        try: game, _ = lwr_game(self.player.settings) if self.player is not None else (None, None)
        except (OSError, ValueError): game = None
        return None if game is None else game_cooked(game)

    def same_origin(self):
        # A page elsewhere (or a DNS-rebound name) must not reach these routes: the Host must be this server's
        # loopback address, and a browser's Origin, when sent, this server's own.
        host = self.headers.get('Host', '')
        port = self.server.server_port
        if host not in (f'127.0.0.1:{port}', f'localhost:{port}'): return False
        origin = self.headers.get('Origin')
        return origin is None or origin == f'http://{host}'

    def parse_request(self):
        """Every request's Host, and its Origin when sent, checked in one place before any route, reads too: a page
        elsewhere, or one that rebinds its name to 127.0.0.1, reads nothing (review finding 45)."""
        if not super().parse_request(): return False
        self.answered = False
        self.status, self.sent, self.refusal = None, None, None
        if self.same_origin(): return True
        self.body_read = False
        self.drain_body()
        self.send_json(403, dict(error=f'Only the editor\'s own page (http://127.0.0.1:{self.server.server_port}/) '
                                       'may use this server.'), body=self.command != 'HEAD')
        return False

    def send_response(self, *args, **kwargs):
        self.answered = True
        self.has_cache_header = False
        self.status = args[0] if args else kwargs.get('code')
        super().send_response(*args, **kwargs)

    def send_header(self, keyword, value):
        if keyword.lower() == 'cache-control':
            self.has_cache_header = True
        if keyword.lower() == 'content-length':
            try: self.sent = int(value)
            except ValueError: pass
        super().send_header(keyword, value)

    def answer(self, method, route):
        """Run a request's route; any failure it doesn't answer itself is answered as a JSON 500 with its reason, never
        a dropped connection (review finding 46). The traceback goes to the server's window and the editor log, and
        the request to the log as editor_log.Log.request's rules say."""
        began = time.perf_counter()
        try:
            self.route_once(method, route)
        finally:
            editor_log.request(method, self.path, self.status, (time.perf_counter() - began) * 1000, self.sent, self.refusal)

    def route_once(self, method, route):
        try:
            route()
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            self.close_connection = True
        except Exception as error:      # noqa: BLE001 (whatever failed, the page is told why)
            editor_log.server_error(f'{method} {urlsplit(self.path).path}', error)
            if self.answered:
                self.close_connection = True
                return
            try:
                self.send_json(500, dict(error=f'The editor\'s server could not do that: {error}' if str(error)
                                         else f'The editor\'s server could not do that ({type(error).__name__}).'),
                               body=method != 'HEAD')
            except OSError:
                self.close_connection = True

    def body_length(self, limit=32 << 20, too_large='Too large.'):
        """A request body's length from its Content-Length (none: 0): 400 when it is not a whole number of 0 or more,
        413 over `limit` (review finding 46: a bad value raised with no answer, a negative one held the thread)."""
        try: length = int(self.headers.get('Content-Length') or 0)
        except ValueError: raise ProjectError(400, 'Invalid Content-Length.')
        if length < 0: raise ProjectError(400, 'Invalid Content-Length.')
        if length > limit: raise ProjectError(413, too_large)
        return length

    def body_json(self):
        if self.headers.get('Content-Type', '').split(';')[0].strip() != 'application/json':
            raise ProjectError(415, 'Send JSON.')
        length = self.body_length()
        self.body_read = True
        try: return json.loads(self.rfile.read(length) or b'null')
        except ValueError: raise ProjectError(400, 'Malformed JSON.')

    def query_require(self):
        """A raw upload's conditions (?require=<JSON object>, projects.conditions), or None when it names none."""
        given = parse_qs(urlsplit(self.path).query).get('require')
        if not given: return None
        try: return json.loads(given[0])
        except ValueError: raise ProjectError(400, 'require is an object of conditions, as JSON.')

    def drain_body(self):
        """Read a body the route left unread (Build's POST, a refused change): on a kept-alive connection the next
        request would otherwise start with it ('{}GET ...', answered 501). One too large to read closes the
        connection instead."""
        if self.body_read: return
        try: length = int(self.headers.get('Content-Length') or 0)
        except ValueError: length = -1
        if length < 0 or length > 32 << 20: self.close_connection = True
        elif length: self.rfile.read(length)

    def handle_project(self, method):
        route = self.project_route()
        if route is None or self.projects is None: return False
        kind, project_id = route
        self.body_read = False
        try:
            if method != 'GET' and not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
            if kind == 'list' and method == 'GET':
                with self.projects.lock:
                    listing = dict(folder=str(self.projects.root), projects=self.projects.list(),
                                   conditions=list(CONDITIONS), **self.projects.folder_info())
                self.send_json(200, listing)
            elif kind == 'folders' and method == 'POST':
                self.send_json(200, project_folders.change(self.projects, self.body_json()))
            elif kind == 'identity' and method == 'POST':
                self.body_length(65536, 'The map identity preview is too large.')
                self.send_json(200, identity_preview(self.imports, self.body_json()))
            elif kind == 'new-map' and method == 'POST':
                import new_map
                if self.imports is None:
                    raise ProjectError(404, 'New map needs a configured map library.')
                self.body_length(65536, 'The New map request is too large.')
                self.send_json(200, new_map.handle(self.imports, self.body_json()))
            elif kind == 'names' and method == 'POST':
                # the Save dialog: the map name saving under {name} gives (a new project's, or the fixed one of the
                # project {target}, the open one or one replaced), for the map {map} (outputnames.Service.preview)
                request = self.body_json()
                if not isinstance(request, dict): raise ProjectError(400, 'Send {name, map, target}.')
                if self.projects.names is None: raise ProjectError(404, 'This server does not name projects.')
                answer = self.projects.names.preview(request.get('name'), request.get('map'), request.get('target'))
                if 'folder' in request:
                    answer['path'] = self.projects.preview_file(request.get('name'), request.get('target'), request['folder'])
                self.send_json(200, answer)
            elif kind == 'project' and method == 'GET':
                # (a picture sent beside the project's file is found there, and taken in by its next save: a read
                # changes no file)
                self.send_json(200, self.projects.load(project_id))
            # The map picture (pictures.py): PUT /projects/<id>/picture.png keeps an opaque 512 x 256 PNG of up to
            # 1 MB, written again clean, and answers {sha256}; GET serves the kept one (?sha256=<hash>: the kept file
            # with that hash, the current one or the one before it; ?as=game: as the game shows it, after DXT1);
            # DELETE takes it away. GET /map-pictures/<map>.png is the game's own picture of a map (404: it has none).
            elif kind == 'picture' and method == 'PUT':
                length = self.body_length(pictures.MAX_BYTES, 'A map picture is a PNG of up to 1 MB.')
                if length <= 0: raise ProjectError(400, 'Send the picture.')
                require = self.query_require()
                if require is None:
                    saved = pictures.named(self.projects.load(project_id))
                    self.body_read = True
                    self.send_json(200, pictures.save_picture(self.projects, project_id, self.rfile.read(length), saved))
                else:
                    self.body_read = True
                    self.send_json(200, pictures.save_picture_if(self.projects, project_id, self.rfile.read(length), require))
            elif kind == 'picture-preview' and method == 'POST':
                # a cropped picture as the game will show it (after DXT1), for the dialog; nothing is kept
                length = self.body_length(pictures.MAX_BYTES, 'A map picture is a PNG of up to 1 MB.')
                if length <= 0: raise ProjectError(400, 'Send the picture.')
                self.body_read = True
                self.send_png(pictures.shown_png(self.rfile.read(length)))
            elif kind == 'picture' and method == 'GET':
                query = parse_qs(urlsplit(self.path).query)
                wanted = (query.get('sha256') or [None])[0]
                path = pictures.picture_file(self.projects, self.projects.check_id(project_id), wanted)
                if path is None: raise ProjectError(404, 'No picture is kept for that project.')
                self.send_png(pictures.game_png(path) if query.get('as') == ['game'] else path.read_bytes())
            elif kind == 'picture' and method == 'DELETE':
                saved = pictures.named(self.projects.load(project_id))
                self.send_json(200, pictures.remove_picture(self.projects, project_id, saved))
            elif kind == 'base-picture' and method == 'GET':
                payload = pictures.base_png(self.game_cooked(), project_id)
                if payload is None: raise ProjectError(404, 'The game has no picture of that map.')
                self.send_png(payload)
            elif kind == 'project' and method == 'PUT':
                request = self.body_json()
                if not isinstance(request, dict): raise ProjectError(400, 'Send {expectedRevision, document}.')
                doc = request.get('document')
                source = doc.get('source') if isinstance(doc, dict) else None
                name = source.get('map') if isinstance(source, dict) else None
                if isinstance(name, str) and (self.catalogue['maps'].get(name) or {}).get('blankBase') and 'blankBase' not in doc:
                    raise ProjectError(422, 'Keep the New map recipe with this starting map.')
                # owner: the page session saving (its draft for recovery goes); pictureFrom: Save as from that project,
                # whose map picture the document names (copied with the save); require: a tool's conditions
                self.send_json(200, self.projects.save(project_id, request.get('document'), request.get('expectedRevision'),
                                                       owner=request.get('owner'), picture_from=request.get('pictureFrom'),
                                                       require=request.get('require'), folder=request.get('folder'),
                                                       expected_path=request.get('expectedPath')))
            elif kind == 'recovery' and method == 'GET':
                # null when nothing is kept: asking is routine, not an error.
                self.projects.load(project_id)
                self.send_json(200, self.projects.recovery(project_id))
            elif kind == 'recovery' and method == 'PUT':
                self.send_json(200, self.projects.save_recovery(project_id, self.body_json()))
            elif kind == 'recovery' and method == 'DELETE':
                # ?owner=<page session>[&savedAt=<the draft shown>]: that draft alone
                owner, saved_at = draft_query(parse_qs(urlsplit(self.path).query, keep_blank_values=True))
                self.send_json(200, self.projects.drop_recovery(project_id, owner, saved_at))
            elif kind in ('build', 'build-status', 'build-cancel', 'reveal', 'build-light') and self.builds is None:
                raise ProjectError(404, 'This server does not build.')
            elif kind == 'build-light' and method == 'GET':
                # (the textures the Build did not write are the base map's, in the game install's texture caches)
                self.send_json(200, self.builds.light(project_id, self.game_cooked()))
            elif kind == 'build' and method == 'POST':
                # {"quick": true}: a quick build (the edit without its lighting baked); no body or {}: a full one
                request = self.body_json() if self.body_length() else None
                body = request if isinstance(request, dict) else {}
                self.send_json(202, self.builds.start(project_id, quick=body.get('quick') is True,
                                                      options=package_options(body.get('packageOptions', {}))))
            elif kind == 'build-status' and method == 'GET':
                self.send_json(200, self.builds.status(project_id))
            elif kind == 'build-cancel' and method == 'POST':
                # {"attempt": id}: only that launch (a stale page's cancel stops no newer build); none: the running one
                request = self.body_json() if self.body_length() else None
                attempt =request.get('attempt') if isinstance(request, dict) else None
                if attempt is not None and not (isinstance(attempt, str) and self.projects.check_id(attempt)):
                    raise ProjectError(400, 'Send {"attempt": the build\'s attempt id}.')
                self.send_json(200, self.builds.cancel(project_id, attempt))
            elif kind == 'reveal' and method == 'POST':
                request = self.body_json()
                self.send_json(200, self.builds.reveal(request.get('path') if isinstance(request, dict) else None))
            else: raise ProjectError(405, 'Not allowed.')
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra))
        finally:
            self.drain_body()
        return True

    # The prefab library (prefabs.py): GET /prefabs.json lists it; /prefabs/<id>/prefab.json (GET; PUT {expectedRevision,
    # document}; DELETE moves the file to a kept folder); /prefabs/<id>/picture.png (GET, PUT: the picture the page
    # draws); POST /prefabs/import {document, clash: null | "replace" | "copy"} takes a file from elsewhere. A tool's
    # import ({require}) and picture (?require=) name what the library's prefab must be as they are written
    # (projects.conditions); the list's `conditions` names those this server checks.
    def handle_prefabs(self, method):
        parts = urlsplit(self.path).path.strip('/').split('/')
        if parts[0] not in ('prefabs.json', 'prefabs'): return False
        self.body_read = False
        try:
            if self.prefabs is None: raise ProjectError(404, 'This server has no prefab library.')
            if method != 'GET' and not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
            if parts == ['prefabs.json'] and method == 'GET':
                rows = self.prefabs.list_with_sources(self.library)
                self.send_json(200, dict(folder=str(self.prefabs.root), prefabs=rows, conditions=list(CONDITIONS)))
            elif parts == ['prefabs', 'import'] and method == 'POST':
                request = self.body_json()
                if not isinstance(request, dict): raise ProjectError(400, 'Send {document, clash}.')
                # (a replace names the revision it replaces: expectedRevision; a tool's import, what must hold: require)
                answer = self.prefabs.import_file(request.get('document'), request.get('clash'),
                                                  request.get('expectedRevision'), require=request.get('require'))
                # (the models it places that the assets lack, said before the page takes it: asset_exchange.py)
                import asset_exchange
                answer['missingModels'] = asset_exchange.missing_models(request.get('document'), getattr(self.builds, 'assets', None))
                self.send_json(200, answer)
            elif parts == ['prefabs', 'size'] and method == 'POST':
                from prefab_bounds import measure
                request = self.body_json()
                document = request.get('document') if isinstance(request, dict) else None
                # (a read: a prefab saved by an earlier editor is placed as it is, not refused as a stale page's save)
                self.prefabs.validate(document, document.get('id') if isinstance(document, dict) else None, writing=False)
                # (a placed model is boxed by its asset as the store has it now: asset_page.LiveAssets)
                import asset_page, asset_store
                assets = asset_page.LiveAssets(asset_store.AssetStore(self.builds.assets), self.builds.cache) \
                    if self.builds is not None and self.builds.assets else None
                self.send_json(200, measure(document, self.library, assets=assets))
            elif parts == ['prefabs', 'recover-sources'] and method == 'POST':
                request = self.body_json()
                document = request.get('document') if isinstance(request, dict) else None
                self.prefabs.validate(document, document.get('id') if isinstance(document, dict) else None, writing=False)
                if self.library is None: raise ProjectError(409, 'The map catalogue is unavailable.')
                self.send_json(200, self.library.recover_prefab(document))
            elif len(parts) == 3 and parts[2] == 'recovery.json' and method == 'GET':
                self.send_json(200, self.prefabs.recovery(parts[1]))
            elif len(parts) == 3 and parts[2] == 'recovery.json' and method == 'PUT':
                self.send_json(200, self.prefabs.save_recovery(parts[1], self.body_json()))
            elif len(parts) == 3 and parts[2] == 'recovery.json' and method == 'DELETE':
                owner, saved_at = draft_query(parse_qs(urlsplit(self.path).query, keep_blank_values=True))
                self.send_json(200, self.prefabs.drop_recovery(parts[1], owner, saved_at))
            elif len(parts) == 3 and parts[2] == 'prefab.json' and method == 'GET':
                self.send_json(200, self.prefabs.load(parts[1]))
            elif len(parts) == 3 and parts[2] == 'prefab.json' and method == 'PUT':
                self.prefabs.check_id(parts[1])
                request = self.body_json()
                if not isinstance(request, dict): raise ProjectError(400, 'Send {expectedRevision, document}.')
                from prefab_bounds import require_supported
                document = request.get('document')
                self.prefabs.validate(document, parts[1])
                recipes = {}
                size = require_supported(document, self.library, recipes=recipes)
                for piece in document['pieces']:
                    if piece['actor'] in recipes:
                        piece['recipe'] = recipes[piece['actor']]
                if not document['pieces'] and not document.get('buildings'): raise ProjectError(422, 'A prefab is empty.')
                self.send_json(200, dict(self.prefabs.save(parts[1], document, request.get('expectedRevision'),
                                                           owner=request.get('owner')),
                                         size=size, recipes=recipes))
            elif len(parts) == 3 and parts[2] == 'prefab.json' and method == 'DELETE':
                self.send_json(200, self.prefabs.delete(parts[1]))
            elif len(parts) == 3 and parts[2] == 'picture.png' and method == 'PUT':
                length = self.body_length(MAX_PICTURE)
                require = self.query_require()
                self.body_read = True
                self.send_json(200, self.prefabs.save_picture(parts[1], self.rfile.read(length), require=require))
            elif len(parts) == 3 and parts[2] == 'picture.png' and method == 'GET':
                path = self.prefabs.picture_path(parts[1])
                if not path.is_file(): raise ProjectError(404, 'No picture is kept for that prefab.')
                payload = path.read_bytes()
                self.send_response(200)
                self.send_header('Content-Type', 'image/png')
                self.send_header('Content-Length', str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            else: raise ProjectError(405, 'Not allowed.')
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra))
        except OSError as error:
            self.send_json(500, dict(error=f'The prefab library could not be read: {error}'))
        finally:
            self.drain_body()
        return True

    def handle_tactical(self, method):
        parts = urlsplit(self.path).path.strip('/').split('/')
        if parts[0] != 'tactical':
            return False
        self.body_read = False
        try:
            if method == 'POST' and not self.same_origin():
                raise ProjectError(403, 'Use the editor to prepare a preview.', code='origin')
            service = getattr(self.server, 'tactical', None)
            if service is None:
                raise ProjectError(404, 'This server has no preview service.', code='unavailable')
            body = self.body_json() if method == 'POST' else None
            self.send_json(200, service.handle(method, parts[1:], body), store=False)
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra))
        except (ValueError, TypeError, IndexError, KeyError) as error:
            self.send_json(400, dict(error=str(error), code='invalid-query'))
        finally:
            if method == 'POST':
                self.drain_body()
        return True

    def handle_prefab_tests(self, method):
        parts = urlsplit(self.path).path.strip('/').split('/')
        if parts[0] != 'prefab-tests': return False
        self.body_read = False
        try:
            if self.prefab_tests is None:
                raise ProjectError(404, 'This server does not test prefabs.', code='test-unavailable')
            if method == 'POST' and not self.same_origin():
                raise ProjectError(403, 'Changes are only accepted from the viewer itself.', code='test-origin')
            if parts[1:] == ['check'] and method == 'POST':
                # what a test of this snapshot would say, nothing built (PrefabTests.check)
                request = self.body_json()
                snapshot = request.get('snapshot') if isinstance(request, dict) else None
                if not isinstance(snapshot, dict):
                    raise ProjectError(400, 'Send {snapshot}.', code='test-request')
                self.send_json(200, self.prefab_tests.check(snapshot))
            elif len(parts) == 1 and method == 'POST':
                self.send_json(202, self.prefab_tests.start(self.body_json()))
            elif len(parts) == 2 and parts[1].endswith('.json') and method == 'GET':
                self.send_json(200, self.prefab_tests.status(parts[1][:-5]))
            elif len(parts) == 3 and method == 'POST' and parts[2] in ('cancel', 'play'):
                request = self.body_json()
                if parts[2] == 'cancel' and request != {}:
                    raise ProjectError(400, 'Send an empty cancellation request.', code='test-request')
                action = self.prefab_tests.cancel(parts[1]) if parts[2] == 'cancel' else self.prefab_tests.play(parts[1], request)
                self.send_json(200, action)
            else:
                raise ProjectError(405, 'Not allowed.', code='test-route')
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra))
        except OSError as error:
            self.send_json(500, dict(error=str(error), code='test-storage'))
        finally:
            self.drain_body()
        return True

    # Export on first open (exports.py): POST /maps/<id>/export exports a listed map not exported yet;
    # GET /maps/<id>/export.json follows it.
    def handle_map(self, method):
        parts = urlsplit(self.path).path.strip('/').split('/')
        if len(parts) != 3 or parts[0] != 'maps' or parts[2] not in ('export', 'export.json'): return False
        self.body_read = False
        try:
            if self.exports is None: raise ProjectError(404, 'This server does not export maps.')
            if parts[2] == 'export' and method == 'POST':
                if not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
                request = self.body_json() if self.body_length() else None
                self.send_json(202, self.exports.start(parts[1], prepare=bool(isinstance(request, dict) and request.get('prepare'))))
            elif parts[2] == 'export.json' and method == 'GET':
                self.send_json(200, self.exports.status(parts[1]))
            else: raise ProjectError(405, 'Not allowed.')
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra))
        finally:
            self.drain_body()
        return True

    # Import a map (map_import.py): POST /maps/import/browse opens a file dialog on this computer ({file} or {file:
    # null}); POST /maps/import/read {file} says what the import step shows, changing nothing; POST /maps/import {file,
    # name, label, missions} copies the map into the library of imported maps and lists it ({map, notes, folder,
    # library: {merging}}); GET /maps/<id>/uses.json says what uses a library map ({projects, placing, prefabs}:
    # Remove's question); POST /maps/<id>/remove takes it out ({name, kept, projects, placing, prefabs, library}).
    # A map maker's workspace reads a library map to copy it (map_import.shared), and nothing else: GET
    # /maps/<id>/imported.json[?sha256=<its package's>] lists the files its map.json names with their hashes, and GET
    # /maps/<id>/imported/<file>?sha256=<the file's> sends one of them as it is, its bytes checked against the hash first.
    def handle_imports(self, method):
        parts = urlsplit(self.path).path.strip('/').split('/')
        shared = parts[:1] == ['maps'] and ((len(parts) == 3 and parts[2] == 'imported.json') or (len(parts) == 4 and parts[2] == 'imported'))
        if not (parts == ['maps', 'import'] or (len(parts) == 3 and parts[:2] == ['maps', 'import'] and parts[2] in ('browse', 'read'))
                or (len(parts) == 3 and parts[0] == 'maps' and parts[2] in ('remove', 'uses.json')) or shared):
            return False
        self.body_read = False
        try:
            if self.imports is None:
                # (a server with no library of imported maps has none of them: said as such to a workspace reading one)
                raise ProjectError(404, 'This server imports no maps.', **(dict(code='import-missing') if shared else {}))
            if shared:
                if method != 'GET': raise ProjectError(405, 'Not allowed.')
                digest = (parse_qs(urlsplit(self.path).query).get('sha256') or [None])[0]
                if len(parts) == 3: self.send_json(200, self.imports.shared(unquote(parts[1]), digest))
                else: self.send_file(self.imports.shared_file(unquote(parts[1]), unquote(parts[3]), digest))
                return True
            if parts[-1] == 'uses.json':
                if method != 'GET': raise ProjectError(405, 'Not allowed.')
                self.send_json(200, self.imports.uses(unquote(parts[1])))
                return True
            if method != 'POST': raise ProjectError(405, 'Not allowed.')
            if not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
            if parts[-1] == 'browse': self.send_json(200, self.imports.browse())
            elif parts[-1] == 'read': self.send_json(200, self.imports.read(self.body_json()))
            elif parts == ['maps', 'import']: self.send_json(200, self.imports.start(self.body_json()))
            else: self.send_json(200, self.imports.remove(unquote(parts[1])))
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra))
        except OSError as error:
            self.send_json(500, dict(error=f'The map could not be imported: {error.strerror or error}', code='import-storage'))
        finally:
            self.drain_body()
        return True

    # The families of pieces and a map's assemblies (families.py): GET /maps/<id>/families.json, for an exported map.
    def handle_families(self, method):
        parts = urlsplit(self.path).path.strip('/').split('/')
        if parts == ['families.json']:
            from families import table, light_table
            if method != 'GET': self.send_json(405, dict(error='Not allowed.'))
            else: self.send_json(200, dict(table(), **{**light_table({}), 'exportProblem': None}, map=None, assemblies=[], helpers={}, landing=[]))
            return True
        if len(parts) == 3 and parts[0] == 'maps' and parts[2] == 'landing-lines.json':
            # the game install's LZArray lines for the map (Clear map plan, section 4): read each time, never exported
            if method != 'GET': self.send_json(405, dict(error='Not allowed.'))
            else: self.send_json(200, landing_lines(parts[1], self.imported))
            return True
        if len(parts) == 3 and parts[0] == 'maps' and parts[2] == 'spawn-rules.json':
            # the install's spawn mutators and their config (spawns plan SP2): read each time, never exported
            if method != 'GET': self.send_json(405, dict(error='Not allowed.'))
            else: self.send_json(200, spawn_rules(parts[1]))
            return True
        if len(parts) != 3 or parts[0] != 'maps' or parts[2] != 'families.json': return False
        entry = self.catalogue['maps'].get(parts[1])
        if method != 'GET': self.send_json(405, dict(error='Not allowed.'))
        elif not entry or entry.get('root') is None: self.send_json(404, dict(error='That map is not exported.'))
        else:
            try: self.send_json(200, self.family_cache.get(entry['root']))
            except (OSError, ValueError) as error: self.send_json(500, dict(error=f'Could not read the map: {error}'))
        return True

    # The game's collision for line checks by mesh (collision.py): GET /maps/<id>/collision.json, every mesh of the
    # map's own package, or ?mesh=<id>&mesh=<id> those; for an exported map, from its package in the install.
    def handle_collision(self, method):
        split = urlsplit(self.path)
        parts = split.path.strip('/').split('/')
        if len(parts) != 3 or parts[0] != 'maps' or parts[2] != 'collision.json': return False
        entry = self.catalogue['maps'].get(parts[1])
        if method != 'GET': self.send_json(405, dict(error='Not allowed.'))
        elif not entry or entry.get('root') is None: self.send_json(404, dict(error='That map is not exported.'))
        else:
            try:
                root = Path(entry['root'])
                scene = self.collision_cache.scene(root)        # (read once per export, not on every request)
                ids = parse_qs(split.query).get('mesh') or scene['meshes']
                find = (lambda: self.exports.package(parts[1])) if self.exports else (lambda: scene['source']['file'])
                self.send_json(200, dict(meshes=self.collision_cache.get(root, scene, find, ids)))
            except ProjectError as error: self.send_json(error.status, dict(error=error.message, **error.extra))
            except (OSError, ValueError, KeyError) as error: self.send_json(500, dict(error=f'Could not read the map\'s collision: {error}'))
        return True

    # A sound's wave for the Effects view's Wave preview (audio.py): GET or HEAD /maps/<id>/wave.ogg?id=<wave id>, the
    # id a key of the export's soundWaves ('<package>|<path>'). The Ogg stream is read from the package in the install
    # (the map's own only while it is the file the map was exported from), checked, kept, and answered with its length,
    # an ETag (If-None-Match: 304) and one byte range at a time (206; 416 outside it). An id the export doesn't list is
    # 404, a wave it can't serve 422 with why: one bad wave never fails the map.
    # GET or HEAD /library/wave.ogg?package=<map>&id=<wave id> is a wave of an effect or sound of another map (the Add
    # panel's All maps; library.effect_records lists the donor's waves), read from that map in the install as it was
    # when its records were made.
    def handle_wave(self, method):
        split = urlsplit(self.path)
        parts = split.path.strip('/').split('/')
        if parts == ['library', 'wave.ogg']: return self.library_wave(method, split)
        if len(parts) != 3 or parts[0] != 'maps' or parts[2] != 'wave.ogg': return False
        entry = self.catalogue['maps'].get(parts[1])
        wave_id = (parse_qs(split.query).get('id') or [''])[0]
        if method not in ('GET', 'HEAD'): self.send_json(405, dict(error='Not allowed.'))
        elif not entry or entry.get('root') is None: self.send_json(404, dict(error='That map is not exported.'), body=method == 'GET')
        else:
            try:
                root = Path(entry['root'])
                scene = self.wave_cache.scene(root)       # (read once per version of the file, not per wave)
                find = (lambda: self.exports.package(parts[1])) if self.exports else (lambda: scene['source']['file'])
                cooked = lambda: Path(find())
                # (a map of the imported maps finds its streams in the install's cooked folders: stream_package's game)
                game = lambda: self.exports.game() if self.exports else None
                data, etag, record = self.wave_cache.get(
                    root, scene, wave_id, find, lambda name: stream_package(cooked(), name, game()))
            except KeyError: self.send_json(404, dict(error='That wave is not one of this map\'s.'), body=method == 'GET')
            except OggError as error: self.send_json(422, dict(error=f'The wave can\'t be played: {error}'), body=method == 'GET')
            except ProjectError as error: self.send_json(error.status, dict(error=error.message, **error.extra), body=method == 'GET')
            except (OSError, ValueError) as error: self.send_json(500, dict(error=f'Could not read the wave: {error}'), body=method == 'GET')
            else: self.send_wave(data, f'"{etag}"', method == 'GET')
        return True

    def library_wave(self, method, split):
        query = parse_qs(split.query)
        package, wave_id = (query.get('package') or [''])[0], (query.get('id') or [''])[0]
        if method not in ('GET', 'HEAD'): self.send_json(405, dict(error='Not allowed.'))
        elif self.library is None: self.send_json(404, dict(error='This server has no library.'), body=method == 'GET')
        else:
            try:
                path, scene = self.library.wave_scene(package)
                data, etag, _ = self.wave_cache.get('library:' + scene['name'], scene, wave_id, lambda: path, lambda name: None)
            except KeyError: self.send_json(404, dict(error=f'That wave is not one of {package}\'s.'), body=method == 'GET')
            except OggError as error: self.send_json(422, dict(error=f'The wave can\'t be played: {error}'), body=method == 'GET')
            except ProjectError as error: self.send_json(error.status, dict(error=error.message, **error.extra), body=method == 'GET')
            except (OSError, ValueError) as error: self.send_json(500, dict(error=f'Could not read the wave: {error}'), body=method == 'GET')
            else: self.send_wave(data, f'"{etag}"', method == 'GET')
        return True

    # The map's background sound (background_sound.py; the Map settings window): GET /background-sounds.json lists the
    # game's beds the window offers (background_sounds.json: each cue, its label, the map that plays it, its waves); GET
    # or HEAD /background-sound.ogg?cue=<cue>&wave=<n> is a bed's n-th wave, read from the map that plays it in the
    # install, checked and kept as any wave (audio.py). A cue or wave the list lacks is 404, a wave it can't serve 422.
    def handle_background_sound(self, method):
        split = urlsplit(self.path)
        if split.path == '/background-sounds.json':
            if method != 'GET': self.send_json(405, dict(error='Not allowed.'))
            else: self.send_json(200, dict(sounds=background_sound.catalogue()))
            return True
        if split.path != '/background-sound.ogg': return False
        query = parse_qs(split.query)
        cue, index = (query.get('cue') or [''])[0], (query.get('wave') or ['0'])[0]
        if method not in ('GET', 'HEAD'): self.send_json(405, dict(error='Not allowed.'))
        else:
            try:
                path, scene, wave_id = background_sound.wave_source(cue, int(index) if index.isdigit() else -1)
                data, etag, _ = self.wave_cache.get('background:' + scene['name'], scene, wave_id, lambda: path, lambda name: None)
            except KeyError: self.send_json(404, dict(error='That is not one of the background sounds.'), body=method == 'GET')
            except OggError as error: self.send_json(422, dict(error=f'The sound can\'t be played: {error}'), body=method == 'GET')
            except ProjectError as error: self.send_json(error.status, dict(error=error.message, **error.extra), body=method == 'GET')
            except (OSError, ValueError) as error: self.send_json(500, dict(error=f'Could not read the sound: {error}'), body=method == 'GET')
            else: self.send_wave(data, f'"{etag}"', method == 'GET')
        return True

    # The time of day's curve (sun_curve.py; the Map settings window's Sun, moon and sky): GET /sun-curve.json gives it
    # (sun_curve.json: each row a light of the game's own maps, with its sky light, fog and grade).
    def handle_sun_curve(self, method):
        if urlsplit(self.path).path != '/sun-curve.json': return False
        if method != 'GET': self.send_json(405, dict(error='Not allowed.'))
        else:
            try: self.send_json(200, sun_curve.load())
            except (OSError, ValueError) as error: self.send_json(500, dict(error=f"Could not read the time of day's curve: {error}"))
        return True

    # The dropship intro's flights (the Skyranger place plan, S9; the Skyranger's panel and the path drawn from it): GET
    # /dropship-flights.json gives dropship_flights.json's `flights` (each flight's id, name, line and path in the
    # rig's frame: tools/upk/intro_flights.py wrote it), the eight the panel offers first, in order.
    def handle_flights(self, method):
        if urlsplit(self.path).path != '/dropship-flights.json': return False
        if method != 'GET': self.send_json(405, dict(error='Not allowed.'))
        else:
            try:
                flights = json.loads((Path(__file__).resolve().parent / 'dropship_flights.json').read_text(encoding='utf-8'))['flights']
                self.send_json(200, dict(flights=flights))
            except (OSError, ValueError, KeyError) as error: self.send_json(500, dict(error=f"Could not read the dropship's flights: {error}"))
        return True

    # The patch scripts' actions (the patch levels plan; the Patches view's steps): GET /patch-actions.json gives
    # patch_actions.json's `classes` (each op class's role, title and words key: research/editor-contracts.md section 21).
    def handle_patch_actions(self, method):
        if urlsplit(self.path).path != '/patch-actions.json': return False
        if method != 'GET': self.send_json(405, dict(error='Not allowed.'))
        else:
            try:
                classes = json.loads((Path(__file__).resolve().parent / 'patch_actions.json').read_text(encoding='utf-8'))['classes']
                self.send_json(200, dict(classes=classes))
            except (OSError, ValueError, KeyError) as error: self.send_json(500, dict(error=f"Could not read the patch scripts' actions: {error}"))
        return True

    # The game's maps' looks (atmosphere.py's catalogue; the Map settings window's Fog and colour): GET
    # /atmospheres.json lists them (atmospheres.json: each look's fog and grade and the maps that have it).
    def handle_atmospheres(self, method):
        if urlsplit(self.path).path != '/atmospheres.json': return False
        if method != 'GET': self.send_json(405, dict(error='Not allowed.'))
        else:
            try: self.send_json(200, atmosphere.load_catalogue())
            except (OSError, ValueError) as error: self.send_json(500, dict(error=f"Could not read the maps' looks: {error}"))
        return True

    def send_wave(self, data, etag, body):
        if etag in [t.strip() for t in self.headers.get('If-None-Match', '').split(',')]:
            self.send_response(304)
            self.send_header('ETag', etag)
            self.end_headers()
            return
        span = byte_range(self.headers.get('Range'), len(data))
        if span is False:
            self.send_response(416)
            self.send_header('Content-Range', f'bytes */{len(data)}')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        start, end = span or (0, len(data) - 1)
        self.send_response(206 if span else 200)
        self.send_header('Content-Type', 'audio/ogg')
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('ETag', etag)
        if span: self.send_header('Content-Range', f'bytes {start}-{end}/{len(data)}')
        self.send_header('Content-Length', str(end - start + 1))
        self.end_headers()
        if body: self.wfile.write(data[start:end + 1])

    # The looks a made wall, slab or ground shape can take (custom geometry plan, M4: tools/bake/looks.py): GET
    # /looks/walls.json, /looks/slabs.json and /looks/ground.json list each kind's, with the numbers the page draws by.
    def handle_looks(self, method):
        kinds = {'/looks/walls.json': 'wall', '/looks/slabs.json': 'slab', '/looks/ground.json': 'ground'}
        path = urlsplit(self.path).path
        if path not in kinds: return False
        if method != 'GET':
            self.send_json(405, dict(error='Not allowed.'))
            return True
        self.send_json(200, made_looks.listing(kinds[path]))
        return True

    # Pieces the Build makes from numbers, drawn as it makes them (generated.py): GET /generated/fracwall.glb?wall=<the
    # wall's numbers as JSON> is a fracturing wall's mesh (an added copy's `generated`, kind fracWall), in slot order;
    # GET /generated/fracslab.glb?slab=<numbers> a floor or roof slab's (kind fracSlab); /generated/ground.glb?ground=
    # <numbers> a ground shape's (kind ground); GET /generated/ground-corners.json?ground=<a rock's numbers> its points
    # and which are its corners ({points, corners}: the editor's blue dots, look picker and rock points plan R2).
    # POST /generated/shell.glb with a made shape's numbers as the body ({shell: <numbers>}: the made shells plan, 3.3;
    # a shape's numbers can pass the 65,536 bytes a request line may hold, so they go in the body) is its mesh.
    def handle_generated(self, method):
        split = urlsplit(self.path)
        if method == 'GET' and split.path.startswith('/generated/baked-pages/'):
            import baked_preview
            png = baked_preview.image(split.path)
            if png is None:
                self.send_json(404, dict(error='This paint preview has expired.'), store=False)
            else:
                self.send_bytes(png, 'image/png', immutable=True)
            return True
        # A long path can exceed the request line limit. Keep the ordinary ground GET for unpainted
        # pieces and accept a single bounded ground request in the body for painted ones.
        painted = split.path == '/generated/ground.glb' and method == 'POST'
        starter = split.path in ('/generated/starter-layout.json', '/generated/starter-ground.glb')
        joined = split.path == '/generated/paint-selection.json'
        floor = split.path == '/generated/fracslab.glb' and method == 'POST'
        charts = split.path == '/generated/shell-paint.json'
        pages = split.path == '/generated/baked-pages.json'
        if split.path == '/generated/shell.glb' or painted or starter or joined or floor or charts or pages:
            if method != 'POST':
                self.send_json(405, dict(error='Not allowed: a made shape is asked for by POST, its numbers the body.'))
                return True
            self.body_read = False
            try:
                body = self.body_json()
                if pages:
                    import baked_preview
                    if not self.same_origin() or self.imports is None or self.builds is None:
                        raise ProjectError(403, 'Use the editor to preview baked paint.')
                    self.send_json(200, baked_preview.pages(body, self.imports.game(), self.builds.assets, self.library),
                                   store=False)
                    return True
                if charts:
                    import shell_paint_preview
                    self.send_json(200, shell_paint_preview.preview(body))
                    return True
                if joined:
                    import paint_selection
                    self.send_json(200, paint_selection.preview(body))
                    return True
                if floor:
                    if self.imports is None:
                        raise ProjectError(422, 'Choose an LWR install for floor wear.')
                    payload = self.generated_meshes.painted_slab(body, self.imports.game())
                elif starter:
                    import starter_preview
                    if not self.same_origin() or self.imports is None or self.builds is None:
                        raise ProjectError(403, 'Use the editor to preview starter ground.')
                    args = body, self.imports.game(), self.imports.imported, self.builds.cache
                    if split.path.endswith('.json'):
                        self.send_json(200, starter_preview.layout(*args))
                        return True
                    payload = starter_preview.glb(*args)
                elif painted:
                    if not isinstance(body, dict) or body.keys() != {'ground'} or not isinstance(body['ground'], dict):
                        raise GeneratedError('Expected one ground record.')
                    payload = self.generated_meshes.painted_ground(body['ground'])
                else:
                    payload = self.generated_meshes.shell(body.get('shell') if isinstance(body, dict) else None)
            except ProjectError as error:
                self.send_json(error.status, dict(error=str(error)))
                return True
            except (GeneratedError, ValueError) as error:
                self.send_json(400, dict(error=f"The made shape can't be drawn: {error}"))
                return True
            self.send_response(200)
            self.send_header('Content-Type', 'model/gltf-binary')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return True
        if split.path == '/generated/ground-corners.json' and method == 'GET':
            try:
                self.send_json(200, self.generated_meshes.ground_corners((parse_qs(split.query).get('ground') or [''])[0]))
            except (GeneratedError, ValueError) as error:
                self.send_json(400, dict(error=f"The rock's corners can't be read: {error}"))
            return True
        kinds = {'/generated/fracwall.glb': ('wall', 'fracwall'), '/generated/fracslab.glb': ('slab', 'fracslab'),
                 '/generated/ground.glb': ('ground', 'ground')}
        if split.path not in kinds: return False
        if method != 'GET':
            self.send_json(405, dict(error='Not allowed.'))
            return True
        what, maker = kinds[split.path]
        query = parse_qs(split.query)
        try:
            # (a made wall, floor or roof built broken: its blasts beside its numbers, custom geometry editing plan B5)
            more = ((query.get('blasts') or [''])[0],) if what != 'ground' else ()
            payload = getattr(self.generated_meshes, maker)((query.get(what) or [''])[0], *more)
        except (GeneratedError, ValueError) as error:
            self.send_json(400, dict(error=f"The {what} can't be drawn: {error}"))
            return True
        self.send_response(200)
        self.send_header('Content-Type', 'model/gltf-binary')
        self.send_header('Cache-Control', 'no-cache')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)
        return True

    # Play in game (play.py): GET /play.json says which installs the editor works with and what it has installed
    # there; POST /play/start ({project} or {map}) starts the game on a map and POST /play/remove takes the editor's
    # installs back out.
    # The editor log (editor_log.py): POST /log {tab, events} the page's events; GET /log.json whether Record in
    # detail is on, the session's file and its folder; POST /log/detail {on} Record in detail on or off (until the
    # server stops). Save a bug report (bug_report.py): GET /bug-report.json[?project=<id>] the parts it offers,
    # POST /bug-report {words, parts, project} the zip, POST /bug-report/reveal {path} the zip shown in Explorer.
    def handle_log(self, method):
        path = urlsplit(self.path).path
        if path not in ('/log', '/log.json', '/log/detail', '/bug-report.json', '/bug-report', '/bug-report/reveal'): return False
        self.body_read = False
        try:
            log = editor_log.LOG
            if path == '/log.json' and method == 'GET':
                self.send_json(200, dict(log.status(), on=True) if log else dict(on=False, detailed=False), store=False)
            elif path == '/bug-report.json' and method == 'GET':
                if self.reports is None: raise ProjectError(404, 'This server makes no bug reports.')
                project = parse_qs(urlsplit(self.path).query).get('project', [None])[0]
                self.send_json(200, self.reports.parts(project), store=False)
            elif method == 'POST':
                if not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
                if path == '/log':
                    length = self.body_length(editor_log.PAGE_BYTES, f'At most {editor_log.PAGE_BYTES >> 20} MB of events in one post.')
                    # (JSON, or JSON as plain text: the tab's last events, sent as it closes with sendBeacon)
                    if self.headers.get('Content-Type', '').split(';')[0].strip() not in ('application/json', 'text/plain'):
                        raise ProjectError(415, 'Send JSON.')
                    self.body_read = True
                    try: body = json.loads(self.rfile.read(length) or b'null')
                    except ValueError: raise ProjectError(400, 'Malformed JSON.')
                    if log is None: self.send_json(200, dict(written=0, dropped=0, on=False))
                    else:
                        try: self.send_json(200, log.page(body))
                        except ValueError as error: raise ProjectError(400, str(error))
                elif path == '/log/detail':
                    request = self.body_json()
                    if log is None: raise ProjectError(409, 'This server keeps no log.')
                    if not isinstance(request, dict) or not isinstance(request.get('on'), bool): raise ProjectError(400, 'Send {"on": true or false}.')
                    log.set_detailed(request['on'])
                    self.send_json(200, log.status())
                elif self.reports is None: raise ProjectError(404, 'This server makes no bug reports.')
                elif path == '/bug-report': self.send_json(200, self.reports.make(self.body_json()))
                elif path == '/bug-report/reveal':
                    request = self.body_json()
                    self.send_json(200, self.reports.reveal(request.get('path') if isinstance(request, dict) else None))
                else: raise ProjectError(405, 'Not allowed.')
            else: raise ProjectError(405, 'Not allowed.')
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra))
        finally:
            self.drain_body()
        return True

    def handle_play(self, method):
        path = urlsplit(self.path).path
        if path not in ('/play.json', '/play/start', '/play/remove'): return False
        self.body_read = False
        try:
            if self.player is None: raise ProjectError(404, 'This server starts no game.')
            if path == '/play.json' and method == 'GET': self.send_json(200, self.player.status())
            elif path != '/play.json' and method == 'POST':
                if not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
                self.send_json(200, self.player.play(self.body_json()) if path == '/play/start' else self.player.remove())
            else: raise ProjectError(405, 'Not allowed.')
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra))
        finally:
            self.drain_body()
        return True

    # The test squad (squads.py, squadrecords.py): GET /squad.json is the saved squad (or the default) with what the
    # install Play in game uses offers and the squad checked there; PUT /squad.json {expectedRevision, document} saves
    # it; POST /squad/check {document} checks a draft, /squad/import {text} reads a shared file as a draft and
    # /squad/export {document} gives a shared file's name and text.
    def handle_squad(self, method):
        path = urlsplit(self.path).path
        if path not in ('/squad.json', '/squad/check', '/squad/import', '/squad/export'): return False
        self.body_read = False
        try:
            if self.squads is None: raise ProjectError(404, 'This server has no test squad.')
            if path == '/squad.json' and method == 'GET': self.send_json(200, self.squads.get())
            elif (path == '/squad.json' and method == 'PUT') or (path != '/squad.json' and method == 'POST'):
                if not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
                act = {'/squad.json': self.squads.save, '/squad/check': self.squads.check,
                       '/squad/import': self.squads.import_text, '/squad/export': self.squads.export}[path]
                self.send_json(200, act(self.body_json()))
            else: raise ProjectError(405, 'Not allowed.')
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra))
        except OSError as error:
            self.send_json(500, dict(error=f'The squad could not be saved: {error.strerror or error}'))
        finally:
            self.drain_body()
        return True

    # The project manager (manager.py): GET /manager.json lists every project with its last build and what is in the
    # game of it; POST /manager/install and /manager/pack act on {"projects": [id...], "mode": ...}.
    # GET /manager/packs.json lists the saved map packs (packs.py) and DELETE /manager/packs/<folder> forgets one.
    # The Game maps window (gamemaps.py): GET /gamemaps.json lists the install's map records and what the editor
    # changed of them; POST /gamemaps/use {records, use} switches the install's own records on or off and
    # POST /gamemaps/undo {variants} takes builds out.
    def handle_manager(self, method):
        path = urlsplit(self.path).path
        saved_pack = path[len('/manager/packs/'):] if path.startswith('/manager/packs/') else None
        if saved_pack is None and path not in ('/manager.json', '/manager/install', '/manager/pack', '/manager/packs.json',
                                               '/gamemaps.json', '/gamemaps/use', '/gamemaps/undo'): return False
        self.body_read = False
        try:
            if self.projects is None or self.builds is None: raise ProjectError(404, 'This server does not build.')
            if path.startswith('/gamemaps'):
                if path == '/gamemaps.json' and method == 'GET': self.send_json(200, gamemaps.listing(self.player))
                elif path != '/gamemaps.json' and method == 'POST':
                    if not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
                    self.send_json(200, (gamemaps.use if path == '/gamemaps/use' else gamemaps.undo)(self.player, self.body_json()))
                else: raise ProjectError(405, 'Not allowed.')
            elif path == '/manager.json' and method == 'GET':
                self.send_json(200, manager.listing(self.projects, self.builds, self.player))
            elif path == '/manager/packs.json' and method == 'GET':
                self.send_json(200, manager.pack_list(self.projects, self.builds))
            elif saved_pack is not None and method == 'DELETE':
                # DELETE /manager/packs/<folder>: the saved pack forgotten (its zips stay)
                if not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
                self.send_json(200, manager.pack_forget(self.projects, self.builds, unquote(saved_pack)))
            elif saved_pack is not None or path == '/manager/packs.json': raise ProjectError(405, 'Not allowed.')
            elif path != '/manager.json' and method == 'POST':
                if not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
                act = dict(install=manager.install, pack=manager.pack)[path.rsplit('/', 1)[1]]
                self.send_json(200, act(self.projects, self.builds, self.player, self.body_json()))
            else: raise ProjectError(405, 'Not allowed.')
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra))
        finally:
            self.drain_body()
        return True

    # The build queue (buildqueue.py): GET /manager/queue.json is the queue; POST /manager/queue adds projects and
    # /manager/queue/stop, /resume, /remove, /clear and /reset act on it, each with {queueId, expectedRevision,
    # requestId}. A server without a queue (none was made) answers 404.
    QUEUE_ROUTES = {'/manager/queue': 'add', '/manager/queue/stop': 'stop', '/manager/queue/resume': 'resume',
                    '/manager/queue/remove': 'remove', '/manager/queue/clear': 'clear', '/manager/queue/reset': 'reset'}

    def handle_queue(self, method):
        path = urlsplit(self.path).path
        if path != '/manager/queue.json' and path not in self.QUEUE_ROUTES: return False
        self.body_read = False
        try:
            if self.queue is None: raise ProjectError(404, 'This server has no build queue.', code='queue-unsupported')
            if path == '/manager/queue.json' and method == 'GET':
                self.send_json(200, self.queue.view(), store=False)
            elif path in self.QUEUE_ROUTES and method == 'POST':
                if not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
                status, answer = getattr(self.queue, self.QUEUE_ROUTES[path])(self.body_json())
                self.send_json(status, answer, store=False)
            else: raise ProjectError(405, 'Not allowed.')
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra), store=False)
        except OSError as error:
            self.send_json(500, dict(error=f'The build queue could not be read or saved: {error}', code='queue-storage'), store=False)
        finally:
            self.drain_body()
        return True

    # The library of pieces across the game's maps (library.py): GET /library.json is the scan's state and, with
    # ?index=1, the index and the keys of the thumbnails kept; POST /library/scan starts a scan and GET /library/scan.json follows it;
    # GET /library/piece.json?package=&actor= is one piece as a template, exported on first request (its files under
    # /cache-library/); POST /library/pieces {sources: [{package, level, actor}]} exports many at once, each map opened
    # once (a prefab's first use), and answers {errors: [null or why]}; POST /library/pieces.json {sources} (at most 200)
    # answers the records themselves, {pieces: [{record} or {error}]}; GET and PUT /library/thumbs/<key>.png keep the thumbnails the page draws,
    # and /library/pictures/<key>.png the look picker's larger pictures (GET /library/pictures.json: their keys); GET and PUT
    # /library/state.json ({expectedRevision, document}) are the user's favourites and recently used pieces.
    # GET /library/model.json?name= is a model the game gives an actor from a content package (library.content_model: a
    # radar array's), as a template.
    # GET /library/effect.json?package=&actor= is one effect or ambient sound of another map as a template (library.effect:
    # its export 28 record, its particle system or waves), POST /library/effects.json {sources} (at most 200) many,
    # {effects: [{record} or {error}]} (a project's opening). POST /library/materials.json {package, names} is a map's
    # materials by their paths with their textures (library.materials: a made shape's skins drawn in their own
    # materials where no piece of their map is placed).
    def handle_library(self, method):
        split = urlsplit(self.path)
        parts = split.path.strip('/').split('/')
        if parts[0] not in ('library.json', 'library'): return False
        self.body_read = False
        try:
            if self.library is None: raise ProjectError(404, 'This server has no library.')
            if method != 'GET' and not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
            if parts == ['library.json'] and method == 'GET':
                status = self.library.status()
                if 'index=1' in split.query and status['ready']:
                    # the index is some megabytes: its bytes as kept, not parsed and written again
                    payload = (b'{"status":' + json.dumps(status).encode() + b',"thumbs":' + json.dumps(self.library.thumbs()).encode()
                               + b',"index":' + self.library.index()[1] + b'}')
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Content-Length', str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                else: self.send_json(200, dict(status=status, index=None))
            elif parts == ['library', 'scan'] and method == 'POST': self.send_json(202, self.library.start())
            elif parts == ['library', 'scan.json'] and method == 'GET': self.send_json(200, self.library.status()['scan'])
            elif parts == ['library', 'piece.json'] and method == 'GET':
                query = parse_qs(split.query)
                self.send_json(200, self.library.piece({k: (query.get(k) or [''])[0] for k in ('package', 'level', 'actor')}))
            elif parts == ['library', 'pieces'] and method == 'POST':
                request = self.body_json()
                sources = request.get('sources') if isinstance(request, dict) else None
                if not isinstance(sources, list) or len(sources) > 5000 or not all(isinstance(s, dict) for s in sources):
                    raise ProjectError(400, 'Send {sources: [{package, level, actor}]}.')
                self.send_json(200, dict(errors=self.library.pieces(sources)))
            elif parts == ['library', 'pieces.json'] and method == 'POST':
                # the records themselves, for a page that opens many pieces: asked for in chunks, so it can show a count
                request = self.body_json()
                sources = request.get('sources') if isinstance(request, dict) else None
                if not isinstance(sources, list) or len(sources) > 200 or not all(isinstance(s, dict) for s in sources):
                    raise ProjectError(400, 'Send {sources: [{package, level, actor}]}, at most 200.')
                self.send_json(200, dict(pieces=self.library.records(sources)))
            elif parts == ['library', 'model.json'] and method == 'GET':
                # a model the game gives an actor from a content package, by its name (library.CONTENT_MODELS)
                self.send_json(200, self.library.model((parse_qs(split.query).get('name') or [''])[0]))
            elif parts == ['library', 'effect.json'] and method == 'GET':
                query = parse_qs(split.query)
                self.send_json(200, self.library.effect({k: (query.get(k) or [''])[0] for k in ('package', 'level', 'actor')}))
            elif parts == ['library', 'effects.json'] and method == 'POST':
                request = self.body_json()
                sources = request.get('sources') if isinstance(request, dict) else None
                if not isinstance(sources, list) or len(sources) > 200 or not all(isinstance(s, dict) for s in sources):
                    raise ProjectError(400, 'Send {sources: [{package, level, actor}]}, at most 200.')
                self.send_json(200, dict(effects=self.library.effects(sources)))
            elif parts == ['library', 'materials.json'] and method == 'POST':
                request = self.body_json()
                if not isinstance(request, dict): raise ProjectError(400, 'Send {package, names}.')
                self.send_json(200, self.library.materials(request.get('package'), request.get('names')))
            elif parts == ['library', 'state.json'] and method == 'GET': self.send_json(200, self.library.load_state())
            elif parts == ['library', 'state.json'] and method == 'PUT':
                request = self.body_json()
                if not isinstance(request, dict): raise ProjectError(400, 'Send {expectedRevision, document}.')
                self.send_json(200, self.library.save_state(request.get('document'), request.get('expectedRevision')))
            elif parts == ['library', 'pictures.json'] and method == 'GET':
                self.send_json(200, dict(pictures=self.library.thumbs('pictures')))
            elif len(parts) == 3 and parts[:2] in (['library', 'thumbs'], ['library', 'pictures']) and parts[2].endswith('.png') and method in ('GET', 'PUT'):
                folder = parts[1]
                path = self.library.thumb(parts[2][:-4], folder)
                if method == 'PUT':
                    length = self.body_length(4 << 20 if folder == 'pictures' else 1 << 20)
                    self.body_read = True
                    self.send_json(200, self.library.save_thumb(parts[2][:-4], self.rfile.read(length), folder))
                elif not path.is_file(): raise ProjectError(404, 'No picture is kept for that.')
                else:
                    payload = path.read_bytes()
                    self.send_response(200)
                    self.send_header('Content-Type', 'image/png')
                    self.send_header('Content-Length', str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
            else: raise ProjectError(405, 'Not allowed.')
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra))
        except (OSError, ValueError) as error:
            self.send_json(500, dict(error=f'The library could not be read: {error}'))
        finally:
            self.drain_body()
        return True

    # The game's materials by name (material_index.py, the library runner's `material_index`): GET /materials.json is the
    # index's state (ready, summary, stale, the scan, the last scan's end), GET /materials/index.json the index itself;
    # POST /materials/scan starts the scan, GET /materials/scan.json follows it, POST /materials/cancel stops it;
    # POST /materials/search.json {words, setting, tiles, on, imported, limit} finds entries; POST
    # /materials/entries.json {paths} gives a few paths' entries now (on a cold cache too); POST
    # /materials/records.json {paths} the page's records of them, in /library/materials.json's shapes; POST
    # /materials/zones.json {generated} a made piece's named zones as the Build lowers them (the slots, mappings); POST
    # /materials/offer.json {on, paths?} the material picker's list for a kind of made piece (every material judged by
    # the fitness rule, with its kind), or a few paths judged (the eyedropper's); GET
    # /materials/textures/<digest>.dds (or .png) a texture of the index and /materials/swatches/<digest>.png its
    # swatch, made on request (not <digest>.swatch.png: route_GET serves every such path as a DDS file's swatch).
    def handle_materials(self, method):
        split = urlsplit(self.path)
        parts = split.path.strip('/').split('/')
        if parts[0] not in ('materials.json', 'materials'): return False
        self.body_read = False
        try:
            if self.library is None: raise ProjectError(404, 'This server has no library.')
            runner = self.library.material_index
            if method != 'GET' and not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
            if parts == ['materials.json'] and method == 'GET': self.send_json(200, runner.status())
            elif parts == ['materials', 'index.json'] and method == 'GET':
                from material_index import index_path
                if runner.index() is None: raise ProjectError(404, 'The material index has not been built.', code='materials-not-scanned')
                self.send_file(index_path(runner.cache), 'application/json')
            elif parts == ['materials', 'scan'] and method == 'POST': self.send_json(202, runner.start())
            elif parts == ['materials', 'scan.json'] and method == 'GET': self.send_json(200, runner.status()['scan'])
            elif parts == ['materials', 'cancel'] and method == 'POST': self.send_json(200, runner.cancel())
            elif parts in (['materials', 'search.json'], ['materials', 'entries.json'], ['materials', 'records.json'],
                           ['materials', 'zones.json'], ['materials', 'offer.json']) and method == 'POST':
                request = self.body_json()
                if not isinstance(request, dict): raise ProjectError(400, 'Send a JSON object.')
                if parts[1] == 'search.json': self.send_json(200, runner.search(request))
                # (the material picker's list for a kind of made piece, or a few paths judged: material_offer.py)
                elif parts[1] == 'offer.json':
                    # (the user's materials made from pictures beside them, `mine`: material_offer.mine)
                    import asset_store
                    store = asset_store.AssetStore(self.builds.assets) if self.builds is not None and self.builds.assets else None
                    self.send_json(200, runner.offer(request, store))
                elif parts[1] == 'entries.json': self.send_json(200, runner.entries(request.get('paths')))
                # (a made piece's named zones lowered as the Build lowers them: material_index.py zones; a material from
                # pictures read from the asset store as it is now, material_page.Live)
                elif parts[1] == 'zones.json':
                    import asset_store
                    import material_page
                    store = asset_store.AssetStore(self.builds.assets) if self.builds is not None and self.builds.assets else None
                    self.send_json(200, runner.zones(request.get('generated'), material_page.Live(store)))
                else: self.send_json(200, runner.records(request.get('paths')))
            elif len(parts) == 3 and parts[1] in ('textures', 'swatches') and method == 'GET':
                digest, _, suffix = parts[2].partition('.')
                swatch = parts[1] == 'swatches'
                if suffix not in (('png',) if swatch else ('dds', 'png')): raise ProjectError(404, 'No such texture file.')
                path = runner.texture(digest, swatch)
                if not swatch and path.suffix != '.' + suffix: raise ProjectError(404, 'That texture is kept as %s.' % path.name)
                self.send_file(path, 'image/png' if path.suffix == '.png' else 'application/octet-stream')
            else: raise ProjectError(405, 'Not allowed.')
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra))
        except (OSError, ValueError) as error:
            self.send_json(500, dict(error=f'The material index could not be read: {error}'))
        finally:
            self.drain_body()
        return True

    # The user's assets as the page reads them (asset_page.py; the asset library plan, 10.7): GET /assets/models.json
    # (?q=words) lists the models, GET /assets/models/<id>.json is one model's page record, GET
    # /assets/models/<id>/light.json?scale=x,y,z its light layout at a placement's scale (model_light.py). Reads only;
    # the files they name are served by digest from the cache under /cache-assets/ (translate_path), never from the
    # assets folder.
    def handle_assets(self, method):
        parts = urlsplit(self.path).path.strip('/').split('/')
        if parts[0] != 'assets': return False
        self.body_read = False
        try:
            import asset_page
            import asset_store
            import asset_writes
            if self.builds is None: raise ProjectError(404, 'This server has no assets.')
            store = asset_store.AssetStore(self.builds.assets) if self.builds.assets else None
            query = parse_qs(urlsplit(self.path).query)
            # (a model's light layout at a scale, GET /assets/models/<id>/light.json?scale=: model_light.py, L3a)
            import model_light
            lit = model_light.answer(parts[1:], query, store, self.builds.cache) if method == 'GET' else None
            # (the asset view's Bake preview, /assets/bakes: bake_preview.py, L3b; its writes from the page alone)
            import bake_preview
            if method != 'GET' and parts[1:2] == ['bakes'] and not self.same_origin():
                raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
            lit = lit or bake_preview.answer(self.bake_previews, method, parts[1:], query, store, self.body_json)
            # (an agent's reads and offers next: asset_offers.py; a write from the server's own origin only)
            import asset_offers
            if method != 'GET' and parts[1:2] in (['models'], ['materials']) and parts[3:4] == ['offer'] and not self.same_origin():
                raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
            offered = None if lit is not None else asset_offers.answer(
                method, parts[1:], query, store, self.builds.cache, self.body_json,
                lambda record, files, digest: asset_weight_one(self, record, files, digest))
            if offered is not None and isinstance(offered[1], asset_offers.File):
                self.send_bytes(offered[1].data)
                return True
            # (a model reimported, a model or a prefab exported as a bundle, a bundle imported: asset_exchange.py)
            import asset_exchange
            if method != 'GET' and (parts[1:2] in (['bundles'], ['packs']) or parts[3:4] == ['reimport']) and not self.same_origin():
                raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
            exchanged = None if lit is not None or offered is not None else asset_exchange.answer(
                method, parts[1:], query, store, self.builds.cache, self.prefabs, self.projects, self.body_json,
                lambda record, files, digest: asset_weight_one(self, record, files, digest))
            if isinstance(exchanged, asset_exchange.Zip):
                self.send_bytes(exchanged.data, 'application/zip', name=exchanged.name)
                return True
            # (the Breaking fold's choices and a draft's check, /assets/models/<id>/breaks.json, and a placement's blasts,
            # /assets/models/<id>/reach.json?scale=: asset_break_page.py, B2 and B3)
            import asset_break_page
            broke = None if lit or offered or exchanged else asset_break_page.answer(method, parts[1:], store, self.builds.cache, self.body_json, query)
            # (a draft of the Collision section's own boxes, and Start from…: asset_collision_page.py, C1; reads only)
            import asset_collision_page
            broke = broke or (None if lit or offered or exchanged else
                              asset_collision_page.answer(method, parts[1:], store, self.builds.cache, self.body_json))
            weighed = lit or offered or exchanged or broke or asset_weight_answer(self, method, parts[1:], query, store)
            # (saved looks: their listing, one look, a wall's look saved, a look given to walls, Rename, Duplicate, a
            # star, Delete: look_writes.py, stage M6; a write from the viewer's own page only)
            import look_writes
            if weighed is None and method != 'GET' and parts[1:2] in (['looks'], ['looks.json']) and not self.same_origin():
                raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
            weighed = weighed or look_writes.answer(method, parts[1:], query, store, self.body_json)
            # (a material made from pictures: its listing, page record and sample, material_page.py)
            import material_page
            pictured = None if weighed is not None or method != 'GET' else material_page.answer(
                parts[1:], query, store, self.builds.cache, lambda: asset_page.control_material(self.library))
            if pictured is not None and isinstance(pictured[1], material_page.File):
                self.send_bytes(bytes(pictured[1]), 'image/png')
                return True
            weighed = weighed or pictured
            # (a material made from pictures written from the page: its pictures sent and read, a draft's samples, Save,
            # an edit, Duplicate, a star, Delete: material_writes.py, stage L4b; the viewer's own page only)
            import material_writes
            if weighed is None and method != 'GET' and parts[1:2] in (['pictures'], ['materials'], ['materials.json']):
                if not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
                weighed = material_writes.answer(method, parts[1:], query, store, self.builds.cache, self.body_json,
                                                 lambda: (self.rfile, self.body_length(limit=1 << 40),
                                                          lambda: setattr(self, 'body_read', True)),
                                                 lambda: asset_page.control_material(self.library))
            if weighed is not None:
                status, answer = weighed
            elif method == 'GET' and not asset_writes.reads(parts[1:]):
                status, answer = asset_page.answer(parts[1:], query, store, self.builds.cache,
                                                   lambda *base: asset_page.control_material(self.library, *base))
            else:
                # the writes (asset_writes.py): the viewer's own page only, a file's upload streamed from the body
                if method != 'GET' and not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
                status, answer = asset_writes.answer(method, parts[1:], query, store, self.builds.cache, self.body_json,
                                                     lambda: (self.rfile, self.body_length(limit=1 << 40),
                                                              lambda: setattr(self, 'body_read', True)))
            self.send_json(status, answer, store=False)
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra))
        except (OSError, ValueError) as error:
            self.send_json(500, dict(error=f'The assets could not be read: {error}'))
        finally:
            self.drain_body()
        return True

    def last_manifest(self, project_id):
        """The manifest of the project `project_id`'s last package (asset_weight.last_manifest), or None."""
        import asset_weight
        if not project_id or self.projects is None or self.builds is None: return None
        try: variant = (self.projects.cached(project_id).get('output') or {}).get('shipAs')
        except (ProjectError, OSError, ValueError): return None
        return asset_weight.last_manifest(self.builds.output, variant, project_id)

    # The cache filled ahead of use (precache.py): GET /precache.json (?plan=1 adds what there is to do),
    # POST /precache/start {pieces, maps} and POST /precache/cancel.
    def handle_precache(self, method):
        split = urlsplit(self.path)
        if split.path not in ('/precache.json', '/precache/start', '/precache/cancel'): return False
        self.body_read = False
        try:
            if self.precache is None: raise ProjectError(404, 'This server caches nothing ahead.')
            if split.path == '/precache.json' and method == 'GET':
                self.send_json(200, self.precache.status(plan='plan=1' in split.query))
            elif split.path != '/precache.json' and method == 'POST':
                if not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
                if split.path == '/precache/start': self.send_json(202, self.precache.start(self.body_json()))
                else: self.send_json(200, self.precache.cancel())
            else: raise ProjectError(405, 'Not allowed.')
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra))
        except (OSError, ValueError) as error:
            self.send_json(500, dict(error=f'The cache could not be read: {error}'))
        finally:
            self.drain_body()
        return True

    # The game install and the doctor's checks (gamesetup.py): GET /setup.json (?checks=0 leaves the checks out),
    # POST /setup/game {folder} and POST /setup/browse.
    def handle_setup(self, method):
        split = urlsplit(self.path)
        if split.path not in ('/setup.json', '/setup/game', '/setup/browse'): return False
        self.body_read = False
        try:
            if self.game_setup is None: raise ProjectError(404, 'This server sets nothing up.')
            if split.path == '/setup.json' and method == 'GET':
                self.send_json(200, self.game_setup.status(checks='checks=0' not in split.query))
            elif split.path != '/setup.json' and method == 'POST':
                if not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
                self.send_json(200, self.game_setup.choose(self.body_json()) if split.path == "/setup/game" else self.game_setup.browse())
            else: raise ProjectError(405, 'Not allowed.')
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra))
        finally:
            self.drain_body()
        return True

    # A test server its starter can end (serve --stop-token <token>: tools/mapmaking/workspace_server.py): POST
    # /server/stop {token} answers {stopping: true} and ends the server as Ctrl+C would, its queue closed and its log
    # ended. A server started without a token has no such route, the main one among them.
    def handle_stop(self, method):
        if urlsplit(self.path).path != '/server/stop': return False
        self.body_read = False
        try:
            if self.stop_token is None: raise ProjectError(404, 'This server is stopped by closing it.')
            if method != 'POST': raise ProjectError(405, 'Not allowed.')
            if not self.same_origin(): raise ProjectError(403, 'Changes are only accepted from the viewer itself.')
            request = self.body_json()
            token = request.get('token') if isinstance(request, dict) else None
            if not isinstance(token, str) or not hmac.compare_digest(token.encode('utf8'), self.stop_token.encode('utf8')):
                raise ProjectError(403, 'That is not this server\'s stop token.')
            self.send_json(200, dict(stopping=True))
            # (shutdown waits for serve_forever to return, which this request's thread is not part of)
            threading.Thread(target=self.server.shutdown, daemon=True).start()
        except ProjectError as error:
            self.send_json(error.status, dict(error=error.message, **error.extra))
        finally:
            self.drain_body()
        return True

    def map_catalogue(self, body=True):
        # a server that exports maps marks the ones exported by an older exporter (the page exports them again), and
        # serves each map from its export of the install's file as the file is now
        if self.exports: self.exports.recheck()
        payload=json.dumps(public_catalogue(self.catalogue, EXPORT_VERSION if self.exports else None)).encode('utf8')
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(payload)))
        self.end_headers()
        if body:self.wfile.write(payload)

    def send_bytes(self, data, kind='application/octet-stream', name=None, *, immutable=False):
        """Cache only an immutable preview named by the digest of its bytes."""
        self.send_response(200)
        self.send_header('Content-Type', kind)
        self.send_header('Cache-Control', 'private, max-age=31536000, immutable' if immutable else 'no-store')
        if name:
            from urllib.parse import quote
            self.send_header('Content-Disposition', "attachment; filename*=UTF-8''%s" % quote(name))
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        for at in range(0, len(data), 1 << 20):
            self.wfile.write(data[at:at + (1 << 20)])

    def send_file(self, path, kind='application/octet-stream'):
        """A file's bytes as they are, read and sent a block at a time (a large map is never held whole)."""
        with open(path, 'rb') as source:
            size = os.fstat(source.fileno()).st_size
            self.send_response(200)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(size))
            self.end_headers()
            while True:
                block = source.read(1 << 20)
                if not block: break
                self.wfile.write(block)

    def user_guide(self, body=True):
        """GET /guide.html: the user guide as one page (guide.py), which the ? menu links to."""
        payload = guide.page()
        if payload is None:
            self.send_error(404, 'This editor has no user guide')
            return
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        if body: self.wfile.write(payload)

    # The first area to answer owns the response. DELETE tries prefabs before the manager,
    # unlike GET and POST. HEAD has a separate, deliberately narrow set of routes.
    ROUTES = {
        'GET': ('tactical', 'imports', 'map', 'families', 'collision', 'wave', 'background_sound', 'atmospheres', 'sun_curve',
                'flights', 'patch_actions', 'generated', 'looks', 'play', 'squad', 'manager', 'queue', 'setup',
                'precache', 'library', 'materials', 'assets', 'prefabs', 'prefab_tests', 'log', 'project'),
        'HEAD': ('wave', 'background_sound'),
        'PUT': ('squad', 'library', 'assets', 'prefabs', 'project'),
        'POST': ('tactical', 'stop', 'imports', 'map', 'generated', 'play', 'squad', 'manager', 'queue', 'setup', 'precache',
                 'library', 'materials', 'assets', 'prefabs', 'prefab_tests', 'log', 'project'),
        'DELETE': ('squad', 'assets', 'prefabs', 'manager', 'project'),
    }

    def dispatch(self, method):
        return any(getattr(self, 'handle_' + area)(method) for area in self.ROUTES[method])

    def do_GET(self): self.answer('GET', self.route_GET)

    def route_GET(self):
        if urlsplit(self.path).path == '/maps.json': self.map_catalogue()
        elif urlsplit(self.path).path.endswith('.swatch.png'): self.dds_png(swatch=True)
        elif urlsplit(self.path).path.endswith('.dds.png'): self.dds_png()
        elif urlsplit(self.path).path == '/guide.html': self.user_guide()
        elif not self.dispatch('GET'):
            super().do_GET()

    def do_PUT(self): self.answer('PUT', self.route_PUT)

    def route_PUT(self):
        if not self.dispatch('PUT'): self.send_error(405)

    def do_POST(self): self.answer('POST', self.route_POST)

    def route_POST(self):
        if not self.dispatch('POST'): self.send_error(405)

    def do_DELETE(self): self.answer('DELETE', self.route_DELETE)

    def route_DELETE(self):
        if not self.dispatch('DELETE'): self.send_error(405)

    def do_HEAD(self): self.answer('HEAD', self.route_HEAD)

    def route_HEAD(self):
        if urlsplit(self.path).path == '/maps.json': self.map_catalogue(body=False)
        elif urlsplit(self.path).path == '/guide.html': self.user_guide(body=False)
        elif not self.dispatch('HEAD'): super().do_HEAD()

    # A texture the export wrote as DDS, as a PNG, for a GPU without the block formats (texture_file.js asks for it):
    # GET <the .dds file's path>.png. Made from the DDS file when first asked for and kept beside it. `swatch`: a
    # texture (DDS or PNG) as a swatch for the piece panel (texture.swatch_png): GET <its file's path>.swatch.png.
    def dds_png(self, swatch=False):
        tail = '.swatch.png' if swatch else '.png'
        path = Path(self.translate_path(urlsplit(self.path).path[:-len(tail)]))
        if path.suffix not in (('.dds', '.png') if swatch else ('.dds',)) or not path.is_file():
            self.send_error(404)
            return
        kept = path.with_name(path.name + tail)
        if not kept.is_file() or kept.stat().st_mtime < path.stat().st_mtime:
            atomic_write(kept, (texture.swatch_png if swatch else texture.dds_png)(path))
        body = kept.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', 'image/png')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def translate_path(self, path):
        request = unquote(urlsplit(path).path)
        # (only the one slash the request path starts with is taken off: a second one would make it a network path)
        root,rel=WEB,request[1:] if request.startswith('/') else request
        if request.startswith('/cache-library/'):
            # a library piece's meshes and textures (library.py): <donor>/<generation>/<file>
            if self.library is None: return str(WEB / ".denied")
            root,rel=pieces_root(self.library.cache).resolve(),request[len('/cache-library/'):]
        elif request.startswith('/cache-assets/'):
            # a model's page mesh and textures by digest (asset_page.py): only the files it names, never the assets
            import asset_page
            import model_light
            import bake_preview
            cache, wanted = self.builds.cache if self.builds is not None else None, request[len('/cache-assets/'):]
            found = asset_page.file_path(cache, wanted) or model_light.file_path(cache, wanted) or bake_preview.file_path(cache, wanted)
            if found is None: return str(WEB / ".denied")
            root, rel = found.parent, found.name
        elif request.startswith(build_light.URL):
            # a Build's own light's files (build_light.py): <buildId>/<file>
            build_id,_,rel=request[len(build_light.URL):].partition('/')
            root=build_light.folder(self.builds.cache, build_id) if self.builds is not None else None
            if root is None: return str(WEB / ".denied")
        elif request.startswith('/cache/'):
            rel=request[len('/cache/'):]
            map_id,_,asset=rel.partition('/')
            entry=self.catalogue['maps'].get(map_id)
            # a listed map not exported yet has no files to serve
            if entry and entry.get('root') is None: return str(WEB / ".denied")
            root=entry['root'] if entry else self.scene_root
            if root is None: return str(WEB / ".denied")
            if entry:rel=asset
        return contained(root, rel)

    def list_directory(self, path):
        self.send_error(403, "Directory listing is disabled")
        return None

    def log_message(self, format, *args):
        pass

    def end_headers(self):
        if not self.has_cache_header:
            self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()


def running_viewer(port):
    """Whether a viewer answers on this port (its map list)."""
    from urllib.request import urlopen
    try:
        with urlopen(f"http://127.0.0.1:{port}/maps.json", timeout=5) as response:
            return 'maps' in json.loads(response.read())
    except (OSError, ValueError):
        return False


def compiler_families():
    """The compiler's families (compiler.FAMILIES), for serve --family's choices."""
    import families
    return families.compiler.FAMILIES


def main():
    # a redirected output is in the system's code page: a folder name it lacks (a Cyrillic user name on a Western
    # system) is shown with a stand-in rather than stopping the server as it starts (review finding 35)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            try: stream.reconfigure(errors='backslashreplace')
            except (OSError, ValueError): pass
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="command",required=True)
    exp = sub.add_parser("export",help="Read an original EW package into an external cache")
    exp.add_argument("map",type=Path)
    exp.add_argument("--cache",type=Path,help="The viewer cache to export into (default: the cache setting)")
    exp.add_argument("--scope",choices=("map",),default="map",help="map, the whole map (the only scope)")
    exp.add_argument("--spec",type=Path,action="append",default=[],help="Include a patch spec as an experimental preview (repeatable)")
    exp.add_argument("--records",type=Path,help="A map outside the install (the library of imported maps): its DefaultMaps.ini records, a file of lines or its map.json")
    exp.add_argument("--game",type=Path,help="With --records: the game folder whose cooked folders hold the map's streams and the game's texture caches")
    serve = sub.add_parser("serve",help="Open an exported scene locally")
    serve.add_argument("scene",type=Path,nargs="?",help="Cache root with prepared maps, or one exact cache generation (default: the cache setting)")
    # 8768 is the main viewer/editor server (AGENTS.md); test servers use 8790-8799.
    serve.add_argument("--port",type=int,default=8768)
    serve.add_argument("--no-open",action="store_true")
    serve.add_argument("--reuse",action="store_true",help="If a viewer already serves the port, open the browser on it and stop (the release's launcher)")
    serve.add_argument("--projects",type=Path,help="Projects folder (default: the projects setting); tests use a scratch folder")
    serve.add_argument("--prefabs",type=Path,help="Prefab library folder (default: the prefabs setting; with --projects, a prefabs folder beside it)")
    serve.add_argument("--builds",type=Path,help="Builds folder (default: the output setting); tests use a scratch folder")
    serve.add_argument("--squad",type=Path,help="The test squad's file (default: test-squad.json beside the settings): a test server points it at a scratch file, never the user's")
    serve.add_argument("--dry-play",action="store_true",help="Play in game does everything but start the game: for tests, with --install <a scratch game folder>")
    serve.add_argument("--family",action="append",default=[],choices=sorted(f for f, v in compiler_families().items() if not v['builds']),help="A family the compiler doesn't build for every project that this server's page edits and its Build makes, for an experiment's runs (as build.py --family; the choices are the families still switched off: today 'other', the classes with no family of their own)")
    serve.add_argument("--try-mission-lines",action="store_true",help="Play in game puts in every mission command not yet known to work (missions.LINES: the open line's content options, the civilians' looks, the UFO and council types), for the game runs that try them (EXP-53)")
    serve.add_argument("--install",type=Path,help="The game folder Play in game installs into and starts (default: the install setting, else the game install); tests use a scratch copy")
    serve.add_argument("--logs",type=Path,help="The editor log's folder (default: logs beside the settings file); a test server given a scratch settings file writes there already")
    serve.add_argument("--imported",type=Path,help="The library of imported maps' folder (default: the imported setting); tests use a scratch folder")
    serve.add_argument("--assets",type=Path,help="The user's assets folder its Builds capture models from (default: the assets setting); a test server or a map maker's workspace server names its own")
    serve.add_argument("--no-log",action="store_true",help="Keep no editor log (and make no bug reports)")
    serve.add_argument("--stop-token",help="A test server its starter can end: POST /server/stop {token} with this token stops it as closing it would (the map maker's workspace server); never for the main server")
    conf = sub.add_parser("settings",help="Show the editor settings, or set them (a folder path, or an empty string to clear)")
    for key in KEYS: conf.add_argument(f"--{key}")
    conf.add_argument("--lwr",dest="game",help=argparse.SUPPRESS)      # the game setting's name before plain EW
    lib = sub.add_parser("library",help="The library of pieces across the game's maps: scan the install, or export one piece")
    lib.add_argument("action",choices=("scan","piece","precache"))
    lib.add_argument("names",nargs="*",help="piece: the donor map and the actor")
    lib.add_argument("--cache",type=Path,help="The viewer cache (default: the cache setting)")
    lib.add_argument("--game",type=Path,help="The game install (default: the game setting)")
    lib.add_argument("--jobs",type=int,default=6)
    lib.add_argument("--only",nargs="+",help="scan: these maps only")
    lib.add_argument("--imported",type=Path,help="The library of imported maps, whose maps lend their pieces too (default: the imported setting)")
    lib.add_argument("--merge",action="store_true",help="scan: the --only maps (imported ones) merged into the index alone")
    lib.add_argument("--stop-file",type=Path,help="precache: stop after the pieces in hand once this file appears")
    mat = sub.add_parser("materials",help="The game's materials by name: the index in the cache (material_index.py)")
    mat.add_argument("action",choices=("scan","status","search"))
    mat.add_argument("words",nargs="*",help="search: words its path, root or tags hold")
    mat.add_argument("--cache",type=Path,help="The viewer cache (default: the cache setting)")
    mat.add_argument("--game",type=Path,help="The game install (default: the game setting)")
    mat.add_argument("--imported",type=Path,help="The library of imported maps (default: the imported setting)")
    mat.add_argument("--jobs",type=int,default=6)
    mat.add_argument("--stop-file",type=Path,help="scan: stop between packages once this file appears")
    mat.add_argument("--limit",type=int,default=40)
    doc = sub.add_parser("doctor",help="Check the editor's prerequisites")
    doc.add_argument("--cache",type=Path,help="Also check the game install's maps against this cache's exports")
    args = ap.parse_args()
    if args.command in ("export", "serve") and (args.cache if args.command == "export" else args.scene) is None:
        try: cache = load_settings()['cache']
        except (OSError, ValueError) as error: ap.error(f"Settings: {error}")
        if args.command == "export": args.cache = cache
        else: args.scene = cache
    if args.command == "materials":
        import material_index
        raise SystemExit(material_index.command(args, ap.error))
    if args.command == "library":
        import library
        try:
            settings = load_settings() if args.cache is None or args.game is None or args.imported is None else {}
            cache = args.cache or settings['cache']
            game, note = resolve_game(args.game or settings['game']) if (args.game or settings.get('game')) else (None, 'the game install is not set')
            imported = args.imported or settings.get('imported')
        except (OSError, ValueError) as error: ap.error(f"Settings: {error}")
        if game is None: ap.error(note)
        if args.action == "scan":
            if args.merge and not args.only: ap.error("--merge takes the maps to merge (--only)")
            try:
                index = library.scan(game, cache, args.jobs, only=args.only, imported=imported, merge=args.merge,
                                     progress=lambda done, total, name: print(f"progress: scanning the maps {done}/{total}", flush=True))
            except ValueError as error: ap.error(str(error))
            print(json.dumps(library.summary(index), indent=2))
        elif args.action == "precache":
            # every piece the library lists, written to the cache ahead of use (the page's Settings menu: precache.py);
            # the library is read first when it is not there or the install's maps changed since
            index = library.load_index(cache)
            if index is None or any(library.stale(index, game, imported)):
                library.scan(game, cache, args.jobs, imported=imported,
                             progress=lambda done, total, name: print(f"progress: reading the game's maps {done}/{total}", flush=True))
            result = library.precache(game, cache, args.jobs, stop=args.stop_file, imported=imported,
                                      progress=lambda done, total: print(f"progress: caching the pieces {done}/{total}", flush=True))
            if not result['stopped']:
                # the game's materials by name are made with the rest (material_index.py; the asset library plan, 4.1)
                import material_index
                result['materials'] = material_index.precache_scan(game, cache, args.jobs, args.stop_file, imported)
            print("result: " + json.dumps(result), flush=True)
        else:
            if len(args.names) != 2: ap.error("library piece takes the donor map and the actor")
            try: record = library.piece(cache, game, dict(package=args.names[0], actor=args.names[1]), library.shared_for(imported))
            except ProjectError as error: ap.error(error.message)
            print(json.dumps(dict(base=record['base'], objects=len(record['objects']), meshes=len(record['meshes']),
                                  materials=len(record['materials']), textures=len(record['textures']),
                                  diagnostics=len(record['diagnostics'])), indent=2))
    elif args.command == "export":
        # progress lines for the server's export on first open (exports.py)
        report = lambda what, done, total: print(f"progress: {what} {done}/{total}", flush=True)  # noqa: E731
        records = None
        if args.records:
            import map_sources
            try: records = map_sources.records_file(args.records)
            except (OSError, ValueError) as error: ap.error(f"--records: {error}")
        folder, data = export_map(args.map,args.cache,args.scope,args.spec,progress=report,records=records,game=args.game,
                                  records_path=args.records)
        print(json.dumps({"folder":str(folder),"counts":data["counts"],"diagnostics":len(data["diagnostics"])},indent=2))
    elif args.command == "settings":
        updates = {key: (getattr(args, key) or None) for key in KEYS if getattr(args, key) is not None}
        try: settings = save_settings(updates) if updates else load_settings()
        except (OSError, ValueError) as error: ap.error(str(error))
        print(settings_path())
        for key in KEYS: print(f"  {key:9} {settings[key] if settings[key] is not None else '(not set)'}")
    elif args.command == "doctor":
        try: settings = load_settings()
        except (OSError, ValueError) as error: ap.error(str(error))
        sources = []
        if args.cache:
            for entry in load_catalogue(args.cache)['maps'].values():
                source = json.loads((entry['root'] / 'scene.json').read_text(encoding='utf8')).get('source', {})
                if source.get('sha256'): sources.append(dict(name=entry['name'], sha256=source['sha256']))
        checks = doctor(settings, sources)
        for check in checks:
            print(f"{check['status'].upper():8} {check['name']:15} {check['detail']}")
            if check['fix']: print(f"{'':24} -> {check['fix']}")
        raise SystemExit(0 if all(c['status'] in ('ok', 'warn') for c in checks) else 1)
    else:
        # A cache root may be empty (a first run): the page then asks for the game install and lists its maps.
        exact = (args.scene/"scene.json").is_file()
        if args.stop_token and args.port == MAIN_PORT: ap.error("--stop-token is for a test server (ports 8790-8799), not the main one")
        if not exact:
            try: args.scene.mkdir(parents=True, exist_ok=True)
            except OSError as error: ap.error(f"Cache {args.scene}: {error}")
        # The port first (review finding 16): a second start while the editor runs (the release launcher's --reuse, a
        # double launch) finds it taken before it deletes or reads anything of the cache the running server serves.
        # The socket listens from here; requests wait for the routes, set once everything below is ready.
        try:
            server = LocalServer(("127.0.0.1", args.port), Handler)
        except OSError as error:
            if error.errno not in (errno.EADDRINUSE,) and getattr(error,"winerror",None) != 10048: raise
            if args.reuse and running_viewer(args.port):
                print(f"The editor is already running: http://127.0.0.1:{args.port}/", flush=True)
                if not args.no_open: webbrowser.open(f"http://127.0.0.1:{args.port}/")
                return
            ap.error(f"Port {args.port} is already in use, probably by a viewer that is already running (8768 is the "
                     "main one). Restart that one (xcom_editor.cmd restart) instead of starting a second; tests "
                     "use --port 8790-8799.")
        # while it runs, Setup sees the editor running and asks for it to be closed before an upgrade (finding 60)
        import appmutex
        appmutex.hold()
        try:
            serve_cache(args, ap, server, exact)
        finally:
            server.server_close()


def serve_cache(args, ap, server, exact):
    """The rest of `serve`, once `server` holds the port: the cache pruned and read, the routes set, and served."""
    # the main server deletes old exports before it picks its own (prune.py; a test server never does)
    main_server = args.port == MAIN_PORT and not exact
    if main_server:
        try:
            import prune
            pruned = prune.prune(args.scene)
            if pruned['removed'] or pruned['failed']:
                print(f"Old exports: {len(pruned['removed'])} removed ({pruned['bytes'] / 1e9:.1f} GB)"
                      + (f", {len(pruned['failed'])} could not be removed" if pruned['failed'] else ''), flush=True)
        except OSError as error:
            print(f"Old exports were not removed: {error}", flush=True)
    try: exported=load_catalogue(args.scene, allow_empty=not exact)
    except (OSError,ValueError) as error:ap.error(str(error))
    try:
        settings = load_settings()
        projects = ProjectStore(args.projects or settings['projects'])
        prefabs = PrefabStore(args.prefabs or (args.projects.parent / 'prefabs' if args.projects else settings['prefabs']))
        # the library of imported maps (map_sources.py): beside the projects, as the prefabs
        # (whole, as the page shows it and a Build is given it)
        imported = Path(args.imported or (args.projects.parent / IMPORTED_FOLDER if args.projects else settings['imported'])).absolute()
    except (OSError,ValueError) as error:ap.error(f"Settings: {error}")
    # Build finds a project's export by its map and hash under the cache root (one exact generation's is two up).
    cache_root = args.scene.parent.parent if exact else args.scene
    # made shapes' faces, meshes' boxes and collision kept on disk in the cache, as the Build keeps them: a shape a
    # build made (or this server made before it restarted) is read, not made again (tools/bake/made_store.py)
    os.environ[made_store.ENV] = str(Path(cache_root) / made_store.FOLDER)
    if args.family:
        import families as family_table
        family_table.ENABLED.update(args.family)
    # a scratch projects folder beside the settings' builds folder (a test server given --projects alone) must not
    # make every real variant look abandoned to the prune at start: only each variant's newest are then kept whole
    builds = BuildRunner(projects, cache_root, args.builds or settings['output'], enable=args.family,
                         orphans=not (args.projects and not args.builds), imported=imported,
                         assets=args.assets or settings.get('assets'))
    # the editor log (editor_log.py): the folders as now written as placeholders, those this server was given too
    log_folder = None if args.no_log else (args.logs or editor_log.default_folder())
    log_roots = lambda current: editor_log.roots(current, projects=projects.root, builds=builds.output,  # noqa: E731
                                                 cache=cache_root, prefabs=prefabs.root, imported=imported,
                                                 **({'install': args.install} if args.install else {}),
                                                 **({'logs': log_folder} if log_folder else {}))
    if log_folder:
        try:
            editor_log.start(log_folder, log_roots(settings), port=args.port, main=main_server,
                             editor='release' if editor_folder() else 'repository',
                             game=game_kind(settings['game']) if settings.get('game') else None,
                             exported=sum(1 for e in exported['maps'].values() if e.get('root')))
        except OSError as error:
            print(f"The editor log is not kept: {error}", flush=True)
    if not (WEB/"vendor/three/three.module.js").is_file():
        ap.error("Run python tools/viewer/setup_vendor.py once to install the pinned browser library")
    # Serving a cache root lists every map the game install plays; those not exported yet export on first open.
    catalogue, exports = (exported, None) if exact else install_catalogue(exported, cache_root, settings, main_server, imported)
    # Play in game (play.py): in the install setting's game, else the game install.
    dry = dict(start=lambda argv, cwd=None, how='steam': None, command=lambda game, name, steam: ([], None, 'dry'), appear=0, cleanup=False) if args.dry_play else {}
    live = Live(catalogue, exports, Player(settings, builds, catalogue, projects, install=args.install, try_lines=args.try_mission_lines,
                                           imported=imported, **dry),
                None if exact else LibraryRunner(cache_root, settings['game'], imported=imported))
    # the test squad (squads.py): its file beside the settings, checked against the install Play in game uses
    from squads import SquadService, SquadStore, store_path
    live.player.squads = SquadService(SquadStore(args.squad or store_path()), lambda: live.player.target(),
                                      cache=Path(cache_root) / '.gamedata')
    prefab_tests = PrefabTests(builds, live)
    # the asset view's Bake preview (bake_preview.py): on the prefab tests' stage and the shared build slot
    from bake_preview import BakePreviews

    def install_maps():
        from settings import lwr_game
        try: game, _ = lwr_game(live.player.settings)
        except (OSError, ValueError): game = None
        return None if game is None else game_cooked(game)
    bake_previews = BakePreviews(builds, live, install_maps)
    from tactical_preview import Preview
    server.tactical = Preview(projects, builds.output, prefab_tests, prefabs, live, assets=builds.assets)
    precache = None if exact else PrecacheRunner(live, cache_root)
    # a new project's map name (outputnames.py): checked against the projects, the builds, the game install the
    # editor reads and the one Play in game uses (both followed when the page picks another install)
    import outputnames
    from settings import game_install
    projects.names = outputnames.Service(projects, builds.output, lambda: [
        (game_install(live.player.settings)[0], 'the game install'),
        (live.player.target()[0], 'the install Play in game uses')], imported=imported)
    # Import a map (map_import.py): into the library, the map listed at once in the live catalogue
    import map_import
    imports = None if exact else map_import.Imports(live, imported, projects, prefabs=prefabs)

    def configure(new_settings):
        """Another game install chosen in the page: its maps listed (the exported ones kept), Play in game
        pointed at it."""
        fresh = load_catalogue(cache_root, allow_empty=True) if not exact else exported
        catalogue, exports = (fresh, None) if exact else install_catalogue(fresh, cache_root, new_settings, main_server, imported)
        with live.player.lock:
            live.catalogue, live.exports = catalogue, exports
            live.player.settings, live.player.catalogue = new_settings, catalogue
            if live.library: live.library = LibraryRunner(cache_root, new_settings['game'], imported=imported)
        editor_log.set_roots(log_roots(new_settings))
        editor_log.write('job', job='settings', state='changed',
                         game=game_kind(new_settings['game']) if new_settings.get('game') else None)
    # the build queue (buildqueue.py): its context is what a build would use now, read from the settings file as
    # build.py reads it (and the server's own --install); nothing of its store is touched before activate
    def queue_context():
        from settings import game_install as read_game, install_game
        try: current = load_settings()
        except (OSError, ValueError) as error: raise ProjectError(409, f'The settings can\'t be read: {error}')
        game, note = read_game(current)
        if game is None: raise ProjectError(409, note)
        play = args.install or install_game(current)[0]
        check = [str(Path(play).resolve())] if play and not outputnames.same(play, game) else []
        return dict(projects=str(projects.root.resolve()), output=str(builds.output.resolve()),
                    cache=str(Path(cache_root).resolve()), game=str(Path(game).resolve()),
                    udk=str(Path(current['udk']).resolve()) if current.get('udk') else None, checkGames=check,
                    imported=str(imported.resolve()),
                    # (the user's assets, captured from at each attempt's dispatch: builds.capture_assets)
                    assets=str(Path(args.assets or current['assets']).resolve()) if (args.assets or current.get('assets')) else None)
    queue = BuildQueue(projects, builds, queue_context)

    def settings_guard():
        queue.settings_guard()
        install_busy(live, precache)
    setup = GameSetup(configure, guard=settings_guard)
    from builds import explorer
    reports = BugReports(reports_folder(), log=editor_log.LOG, projects=projects, builds=builds,
                         settings=load_settings, roots=lambda: log_roots(live.player.settings), doctor=doctor,
                         reveal_with=explorer if sys.platform == 'win32' else None,
                         assets=lambda: builds.assets) if editor_log.LOG else None
    server.RequestHandlerClass = partial(Handler, live=live, projects=projects, builds=builds, setup=setup,
                                         prefabs=prefabs, prefab_tests=prefab_tests, bake_previews=bake_previews,
                                         precache=precache, queue=queue,
                                         reports=reports, imported=imported, imports=imports,
                                         stop_token=args.stop_token)
    # the port is this server's: an earlier server's builds proved gone (or kept as busy until they are) and its
    # package swaps settled before any request can build (builds.py recover); a server that could not bind has
    # started nothing
    builds.recover()
    live.player.recover()       # (an earlier server's play left in the game: put back once it has closed)
    if not queue.activate(): print(queue.unavailable, flush=True)
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"{url} (process {os.getpid()}; projects in {projects.root})",flush=True)
    if not args.no_open: webbrowser.open(url)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        server.server_close()
        # a closing server stops its queue (its build drained, the queue left stopped for Resume)
        queue.close()
        editor_log.stop()


if __name__ == "__main__": main()
