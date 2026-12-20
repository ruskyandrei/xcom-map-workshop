"""Bake preview (the asset library plan, 9.3 and 9.4; stage L3b; research/editor-contracts.md 27f): the Build's own
relight run on one model standing alone on the game's blank stage, at the asset view's request, so the view can show
the model in the light a baked Build gives it before it is ever placed. Nothing here is automatic (decision D18): a
preview is made when the page asks, and kept by its inputs, reused only where they match exactly.

A job goes the way a prefab test goes (prefab_tests.py), on the same shared build slot and the same stage:

1. its inputs captured whole: the asset as saved (its revision and content digest, which must be the ones the page
   read; a slot's base and backs among it) with the page's unsaved edits over it (`changes`, the edit's fields
   asset_writes.EDITABLE names: size, pivot, each slot's glow, collision, light density, flags), the stage's sun and
   its test light, the map's Lightmass environment in As in map (F-895), the model's turn on
   the stage, and the code that makes it (`tools`: build.py's and its tools' files and their SHA-256, as a Build's
   manifest names them, and the page mesh's and light layout's code), and the textures of each material from pictures
   a slot is bound to, as the store holds it (`materials`: their keys and values on the slot's base, material_pictures;
   the relight reads a slot's pictures and glow, so a material's picture replaced is a new bake, its repeat changed is
   not; none for a model bound to none), and the blank stage's map as the install holds it (`stageMap`, its SHA-256:
   another install's or a changed one's is a new bake; none where no install is set). `key` is the SHA-256 of them as
   canonical JSON;
2. the draft captured as a Build captures an asset (asset_pins.capture with its `edit`) into the job's private folder,
   <builds>/.bake-previews/<short>/assets, so no step reads the library again and the library is never written;
3. a prefab of the one model (and the test light, where it is on) made into a project on the blank stage by the
   prefab test's own preparation (prefab_stage.prepare), without the stage's sky (a backdrop the view does not draw),
   its ground shown, with the stage's sun set by the project's time of day (sun_curve.sun_light's blank stage) and
   named bp_<code>. It is not marked a prefab test: a test's stage has its sun made a live light and a fill light
   added for the game's camera (shell.py --ambient-light), and a preview wants the sun baked;
4. built baked by the Build (builds.BuildRunner.start_pinned, origin 'bake', its models read from the job's capture):
   it never publishes a map (the package stays in the job's folder), never supersedes a project's Build (it is no
   project's), installs nothing, and refuses to start while another build holds the slot;
5. once built, validated and exported: the Build's light read from the package with the one reader
   (build_light.read), the model's light layout made by the Build's own functions for the draft (model_light.made)
   and held to the manifest's modelLight (its key and each cut's layout digest), and the stage's tiles round the model
   read from the built grid (tactical_grid.Grid) as the Tiles view's rows; kept as
   <cache>/assets/<draft digest>/bake-<code>-<key 16>/ (preview.json, layout.bin and the atlases), and the job's
   folder deleted.

    BakePreviews(builds, live, caches)  the jobs; one runs at a time
      .start(aid, request, store)       a job started, or the kept preview of the same inputs (`look`: only that)
      .status(job), .cancel(job)        a job's state, progress and, once ready, its preview
      .overview(aid, store, cache)      what the page says before a bake: one running, the expected time
    answer(previews, method, parts, query, store, body)   the routes under /assets/bakes (viewer.py handle_assets)
    file_path(cache, rel)               a kept preview's file a /cache-assets/ address names, or None

The page's side is asset_bake.js; what it shows of a preview's light is a placed model's (model_light_rules.js
modelBakedArrays, baked_light.js), and its Tiles view draws `tiles` as it draws the forecast.
"""
import hashlib
import json
import math
import re
import shutil
import sys
import threading
import time
from functools import lru_cache
from pathlib import Path
from uuid import UUID, uuid4

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
paths.use('editor', 'bake', 'upk', 'shapes')
import asset_model  # noqa: E402
import asset_page  # noqa: E402
import asset_pins  # noqa: E402
import asset_store  # noqa: E402
import asset_writes  # noqa: E402
import atomic_files  # noqa: E402
from settings import COOKED  # noqa: E402
import build_light  # noqa: E402
import editor_log  # noqa: E402
import made_model  # noqa: E402
import made_store  # noqa: E402
import map_sources  # noqa: E402
import model_file  # noqa: E402
import model_light  # noqa: E402
from projects import ProjectError, now  # noqa: E402

VERSION = 1
FOLDER = '.bake-previews'           # <builds>/.bake-previews/<short>/: a job's private output, deleted once exported
KEPT = re.compile(r'bake-[0-9a-f]{12}-[0-9a-f]{16}')
KEPT_FILE = re.compile(r'(preview\.json|layout\.bin|texture-build-\d+\.(dds|png))')
ACTIVE = ('preparing', 'building', 'exporting')
PL = 'TheWorld.PersistentLevel.'
QUARTER = 16384
STAGE_TIME = 13.0                   # the stage's sun record's time (sun_curve's: a noon light of the game's maps)
LIGHT_RADIUS = (16.0, 4096.0)       # a test light's reach, game units
LIGHT_BRIGHTNESS = (0.0, 16.0)
# what a first bake costs when no preview has been made here yet: seconds, and seconds a thousand triangles (stage
# L3b's trial: a 12-triangle box 9 to 12 s, the 20,988-triangle specimen 14 s in one mesh and 21 s cut in two)
FIRST_SECONDS, PER_THOUSAND = 12.0, 0.5
_TOOLS = None


def tools_digest():
    """The SHA-256 over the code a preview is made with (the plan's 4.4): build.py and the modules it imports of
    tools/editor, the modules of tools/bake and tools/upk that make a package (build.editor_modules, tool_modules: what
    a Build's manifest names in `tools`), the page mesh's code and the light layout's. Worked out once a process."""
    global _TOOLS
    if _TOOLS is None:
        import build
        h = hashlib.sha256(b'bake preview %d\0' % VERSION)
        for path in list(build.editor_modules()) + list(build.tool_modules()):
            h.update(path.name.encode() + b'\0' + hashlib.sha256(path.read_bytes()).hexdigest().encode() + b'\0')
        h.update(asset_page.code().encode() + model_light.code().encode())
        _TOOLS = h.hexdigest()
    return _TOOLS


def code():
    """The twelve hex naming a kept preview's folder: this module's code and the light layout's."""
    h = hashlib.sha256(b'bake preview folder %d\0' % VERSION)
    h.update(made_store.code_digest(Path(__file__).resolve().parent, ('bake_preview.py', 'build_light.py')))
    h.update(model_light.code().encode())
    return h.hexdigest()[:12]


def problem(code_, message, status=400, **extra):
    return ProjectError(status, message, code=code_, **extra)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'))


def _number(v, lo=-math.inf, hi=math.inf):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and lo <= v <= hi


def _bytes(v):
    return isinstance(v, list) and len(v) == 3 and all(isinstance(c, int) and not isinstance(c, bool) and 0 <= c <= 255 for c in v)


def stage_of(given):
    """The stage's light as a request gives it, checked and in its one form: {sun: {rotation [three whole numbers],
    color [three bytes], brightness}, light: {location [x, y, z], color [three bytes], brightness, radius} | None,
    map?: catalogue id}. Only As in map gives the map whose sky the server reads."""
    if not isinstance(given, dict) or set(given) - {'sun', 'light', 'map'}:
        raise problem('bake-stage', 'Send the sun, the test light and, for As in map, the map name.')
    if 'map' in given and not (isinstance(given['map'], str) and map_sources.NAME.fullmatch(given['map'])):
        raise problem('bake-stage', 'As in map needs a map name from the map list.')
    sun = given.get('sun')
    if not (isinstance(sun, dict) and isinstance(sun.get('rotation'), list) and len(sun['rotation']) == 3
            and all(isinstance(v, int) and not isinstance(v, bool) for v in sun['rotation'])
            and _bytes(sun.get('color')) and _number(sun.get('brightness'), 0, 100)):
        raise problem('bake-stage', 'The stage\'s sun is {rotation (three whole numbers), color (three bytes), brightness 0 to 100}.')
    light = given.get('light')
    if light is not None and not (isinstance(light, dict) and isinstance(light.get('location'), list)
                                  and len(light['location']) == 3 and all(_number(v, -1e5, 1e5) for v in light['location'])
                                  and _bytes(light.get('color')) and _number(light.get('brightness'), *LIGHT_BRIGHTNESS)
                                  and _number(light.get('radius'), *LIGHT_RADIUS)):
        raise problem('bake-stage', 'The test light is {location [x, y, z], color (three bytes), brightness 0 to 16, '
                                    'radius 16 to 4096}, or none.')
    tidy = lambda v: round(float(v), 4) + 0.0  # noqa: E731
    stage = dict(sun=dict(rotation=list(sun['rotation']), color=list(sun['color']), brightness=tidy(sun['brightness'])),
                 light=None if light is None else dict(location=[tidy(v) for v in light['location']], color=list(light['color']),
                                                       brightness=tidy(light['brightness']), radius=tidy(light['radius'])))
    if 'map' in given:
        stage['map'] = given['map']
    return stage


@lru_cache(maxsize=32)
def _map_environment(path, size, modified):
    """Read the sky once per map file, keeping only its four numbers between preview lookups."""
    import relight
    from package import Package
    return relight.environment_of(relight.world_lightmass_settings(Package(path)))


def stage_environment(runner, map_id):
    """The selected map's Lightmass colour and intensity, from the same package the page's exporter reads."""
    if runner is None or not runner.catalogue['maps'].get(map_id, {}).get('installed'):
        raise problem('bake-map', 'Choose an installed or imported map for As in map, or use Stage.', 409)
    try:
        path = runner.package(map_id)
        stat = path.stat()
        environment = _map_environment(path, stat.st_size, stat.st_mtime_ns)
        if not _number(environment[3], 0):
            raise ValueError('Invalid sky intensity.')
        return environment
    except (OSError, ValueError, IndexError, ProjectError) as error:
        raise problem('bake-map', f'Could not read the sky of {map_id}. Check the map or use Stage.', 409) from error


def draft_of(record, changes):
    """The saved `record` with the page's unsaved `changes` over it (asset_writes.merged_record, as a save would make
    them), its bookkeeping kept, checked by the store's validator: the draft a preview builds."""
    merged = asset_writes.merged_record(record, changes or {})
    draft = dict(merged, **{k: record[k] for k in ('schema', 'schemaVersion', 'id', 'revision', 'savedAt', 'created', 'files')
                           if k in record})
    asset_store.validate('model', draft, record['id'])
    return draft


def inputs_of(aid, record, draft, files, stage, turn, materials=None, stage_map=None, environment=None):
    """The inputs a preview is made from and kept by (the module's notes): (inputs, key, draft digest). `materials`:
    slot_materials' of the draft (none bound: left out); `stage_map`: stage_digest's (None: left out)."""
    file_digests = {n: e['sha256'] for n, e in files.items()}
    digest = asset_store.content_digest('model', draft, file_digests)
    inputs = dict(version=VERSION, asset=aid, revision=record['revision'], base=asset_page._digest_of(record), draft=digest,
                  stage=stage, turn=turn, tools=tools_digest())
    if materials:
        inputs['materials'] = {k: materials[k] for k in sorted(materials)}
    if stage_map:
        inputs['stageMap'] = stage_map
    if environment is not None:
        inputs['environment'] = environment
    return inputs, hashlib.sha256(canonical(inputs).encode()).hexdigest(), digest


def stage_digest(game):
    """The SHA-256 of the blank stage's map in the install `game` (worked out once for the file as it is), or None
    where there is no install or no such map."""
    import prefab_stage
    from library import digest_of
    if not game:
        return None
    try:
        return digest_of(Path(game) / 'XEW' / 'XComGame' / COOKED / (prefab_stage.MAP + '.upk'))
    except OSError:
        return None


def slot_materials(draft, capture):
    """{material id: {textures: {role: texture key}, values}} of the materials from pictures the draft's slots are
    bound to, on the base a slot's use is built on (material_pictures.plan, textures, values: its glow and shine, which
    the relight reads too), each read by `capture(id)` (AssetStore.capture's (record, files, digest), or a Pins'
    material: dict(record, files)); one that can't be read is its state instead ('missing', 'newer', 'unreadable'), so
    its coming back is a new bake too."""
    import material_pictures
    out = {}
    for slot in draft.get('slots') or []:
        ref = slot.get('material') if isinstance(slot, dict) else None
        if not isinstance(ref, dict) or 'asset' not in ref or ref['asset'] in out:
            continue
        try:
            got = capture(ref['asset'])
            record, files = (got['record'], got['files']) if isinstance(got, dict) else got[:2]
            base = material_pictures.plan(record, 'slot')['base']
            out[ref['asset']] = dict(textures={role: t['key'] for role, t in sorted(material_pictures.textures(record, files, base).items())},
                                     values=material_pictures.values(record, base))
        except ProjectError as error:
            out[ref['asset']] = error.extra.get('code') or 'unreadable'
        except asset_pins.PinError as error:
            out[ref['asset']] = error.code
    return out


def kept_folder(cache, digest, key):
    return asset_model.folder_of(cache, digest) / ('bake-%s-%s' % (code(), key[:16]))


def kept(cache, digest, key):
    """The kept preview of these inputs, or None: its preview.json where its key is the one asked for."""
    folder = kept_folder(cache, digest, key)
    try:
        record = json.loads((folder / 'preview.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    if record.get('version') != VERSION or record.get('key') != key or not (folder / 'layout.bin').is_file():
        return None
    return record


def sun_record(stage):
    """The project's time of day (sun_curve's record) that sets the stage's sun as the page draws it."""
    sun = stage['sun']
    return dict(time=STAGE_TIME, heading=0, timeOfDay='day', light=dict(rotation=sun['rotation'], color=sun['color'],
                                                                          brightness=sun['brightness']))


def snapshot_of(job_id, aid, revision, stage, turn, hint, box):
    """The prefab a preview builds (prefab_stage's input): the model at the stage's middle turned `turn` quarters, on
    the donor the rule chose in the stage map as its hint, and the test light where it is on."""
    pieces = [dict(actor=PL + 'BakePreview_model', **{'from': hint['from']}, components=[hint['component']],
                   location=[0.0, 0.0, 0.0], rotation=[0, turn * QUARTER, 0], prefab=None, partner=None,
                   generated=dict(kind='model', version=1, model=dict(asset=aid, revision=revision)))]
    if stage.get('light'):
        light = stage['light']
        pieces.append(dict(actor=PL + 'BakePreview_light', template=dict(kind='point', version=1),
                           light=dict(color=list(light['color']), brightness=light['brightness'], radius=light['radius'],
                                      falloffExponent=2.0, enabled=True),
                           location=list(light['location']), rotation=[0, 0, 0]))
    import prefabs
    tiles = [max(1, int(math.ceil((box[3] - box[0]) / 96.0))), max(1, int(math.ceil((box[4] - box[1]) / 96.0)))]
    return dict(schema=prefabs.SCHEMA, schemaVersion=prefabs.SCHEMA_VERSION, id=job_id, name='Bake preview of %s' % aid,
                floor=dict(tiles=tiles), pieces=pieces, groups=[], buildings=[], donors=[], mission=None)


def built_tiles(package, placed_at, box, actors):
    """The built grid's tiles round the model (the Tiles view's rows, as asset_tiles.rows gives the forecast's), in the
    stage's frame with the model's pivot at its origin: {corner, dims, rows, counts, built: true}. `placed_at` where the
    Build put the pivot, `box` the model's box about its pivot, `actors` its built actors' names."""
    import tactical_grid
    import tile_rule
    from model_tiles import WAYS
    grid = tactical_grid.Grid.read(package)
    corner = grid.corner
    lo = [box[0] + placed_at[0], box[1] + placed_at[1]]
    hi = [box[3] + placed_at[0], box[4] + placed_at[1]]
    i0, j0 = (int(math.floor((lo[k] - corner[k]) / 96.0)) - 1 for k in range(2))
    i1, j1 = (int(math.floor((hi[k] - corner[k]) / 96.0)) + 1 for k in range(2))
    top = box[5] + placed_at[2]
    k1 = min(grid.dims[2] - 1, int(math.ceil((top - corner[2]) / 64.0)) + 1)
    names = {grid.m.p.by_name.get(a) for a in actors if a} - {None} if grid.m.p else set()
    rows, filled, partly, covered, low, high, floors = [], 0, 0, 0, 0, 0, 0
    for k in range(0, max(0, k1) + 1):
        for j in range(max(0, j0), min(grid.dims[1], j1 + 1)):
            for i in range(max(0, i0), min(grid.dims[0], i1 + 1)):
                t = (i, j, k)
                f = grid.flag(t)
                fl = grid.floors.get(t) if t in grid.standing else None
                on = bool(fl and fl.get('actor') in names)
                # (model_tiles._answer's rules: filled where occupied and not in part)
                full = bool(f & tile_rule.OCCUPIED and not f & tile_rule.PARTLY)
                part = bool(f & tile_rule.OCCUPIED and f & tile_rule.PARTLY)
                word = grid.cover.get(t, 0)
                cover = {WAYS[e['name']]: ('low' if word & e['low'] else 'high') for e in tile_rule.TABLE if word & e['cover']}
                if k and not (full or part or on):
                    continue
                if not (full or part or cover or on):
                    continue
                x = corner[0] + 96.0 * i + 48.0 - placed_at[0]
                y = corner[1] + 96.0 * j + 48.0 - placed_at[1]
                z = (fl['loc'][2] if fl else corner[2] + 64.0 * k + 1.0) - placed_at[2]
                row = dict(tile=[i - i0, j - j0, k], at=[round(x, 2), round(y, 2), round(z, 2)], filled=full, partly=part,
                           floor=bool(f & tile_rule.FLOOR), onModel=on)
                if cover:
                    row['cover'] = cover
                    covered += 1
                    low += sum(1 for v in cover.values() if v == 'low')
                    high += sum(1 for v in cover.values() if v == 'high')
                filled += full
                partly += part
                floors += on
                rows.append(row)
    c = [corner[0] + 96.0 * i0 - placed_at[0], corner[1] + 96.0 * j0 - placed_at[1], corner[2] - placed_at[2]]
    return dict(corner=[round(v, 2) for v in c], dims=[i1 - i0 + 1, j1 - j0 + 1, max(1, k1 + 1)], rows=rows, built=True,
                counts=dict(filled=filled, partly=partly, covered=covered, low=low, high=high, floors=floors, gaps=0))


class BakePreviews:
    def __init__(self, builds, live, caches=None, *, prepare=None):
        """`builds` the server's BuildRunner (its slot, its cache, its builds folder), `live` the server's state (its
        settings, the map catalogue's export runner for the stage), `caches()` the game install's folder of maps
        (where the textures a Build did not write are); `prepare` prefab_stage.prepare's stand-in for a test."""
        self.builds, self.live = builds, live
        self.caches = caches or (lambda: None)
        if prepare is None:
            import prefab_stage
            prepare = prefab_stage.prepare
        self.prepare = prepare
        self.root = Path(builds.output).resolve() / FOLDER
        self.lock = threading.RLock()
        self.jobs = {}              # job id -> its record (the routes show `view` of it)
        self.runs = {}              # job id -> the Build's pinned job, while it builds
        self.last = None            # the newest preview made by this server: {asset, seconds, triangles, at}
        self._recover()

    # ------------------------------------------------------------------ the routes' side

    def overview(self, aid, store, cache):
        """{running: the job running (any asset's) or None, estimate: {seconds, from: 'last' | 'size'}}."""
        with self.lock:
            running = next((self.view(j) for j in self.jobs.values() if j['phase'] in ACTIVE), None)
            last = dict(self.last) if self.last else None
        triangles = 0
        try:
            record = store.load('model', aid) if store else None
            if record is not None:
                geo, _ = asset_model.cached(cache, asset_page._digest_of(record), record,
                                            store.read_file('model', aid, 'model.glb', record))
                triangles = int(geo['triangles'])
        except (ProjectError, OSError, ValueError, model_file.ModelError):
            pass
        if last and last.get('seconds'):
            # (the last run's time, scaled by the triangles where it was of another model)
            scale = (triangles / last['triangles']) ** 0.5 if last.get('triangles') and triangles else 1.0
            estimate = dict(seconds=round(last['seconds'] * max(0.5, min(4.0, scale)), 1), **{'from': 'last'},
                            last=dict(seconds=last['seconds'], asset=last['asset']))
        else:
            estimate = dict(seconds=round(FIRST_SECONDS + PER_THOUSAND * triangles / 1000.0, 1), **{'from': 'size'})
        return dict(version=VERSION, running=running, estimate=estimate, triangles=triangles)

    def start(self, aid, request, store):
        """(status, answer): the kept preview of the request's inputs (200, state ready), or a job started for them
        (202); with `look` the kept preview alone, or 200 {state: none, key} where none is kept."""
        if store is None:
            raise problem('missing', 'No assets folder is set.', 404, id=aid)
        if not isinstance(request, dict) or set(request) - {'revision', 'digest', 'changes', 'stage', 'turn', 'look'}:
            raise problem('bake-request', 'Send {revision, digest, changes, stage, turn}.')
        turn = request.get('turn', 0)
        if turn not in (0, 1, 2, 3):
            raise problem('bake-request', 'A turn is 0 to 3 quarter turns.')
        stage = stage_of(request.get('stage'))
        cache = self.builds.cache
        record, files, _ = store.capture('model', aid)
        if record.get('revision') != request.get('revision') or asset_page._digest_of(record) != request.get('digest'):
            raise problem('asset-changed', 'The model was saved again since the page read it: read it again, then bake.', 409,
                          revision=record.get('revision'))
        draft = draft_of(record, request.get('changes'))
        materials = slot_materials(draft, lambda i: store.capture('material', i))
        try:
            stage_map = stage_digest(self._game())
        except ProjectError:
            stage_map = None        # (no install: nothing kept is found, and a bake is refused below)
        environment = stage_environment(self.live.exports, stage['map']) if 'map' in stage else None
        inputs, key, digest = inputs_of(aid, record, draft, record['files'], stage, turn, materials, stage_map, environment)
        found = kept(cache, digest, key)
        if found is not None:
            return 200, dict(state='ready', key=key, asset=aid, kept=True, preview=found)
        if request.get('look'):
            return 200, dict(state='none', key=key, asset=aid)
        with self.lock:
            if busy := next((j for j in self.jobs.values() if j['phase'] in ACTIVE), None):
                if busy['key'] == key:
                    return 202, self.view(busy)
                raise problem('bake-busy', 'A Bake preview is running (%s): cancel it, or wait for it.' % busy['asset'], 409,
                              job=busy['id'])
            if busy := self.builds.busy():
                raise problem('build-slot', '%s is building. One build at a time: try again when it ends.' % busy[1], 409,
                              building=busy[0])
            game = self._game()
            self._recover()         # (a failed job's folder, kept for its log until now)
            job_id = str(uuid4())
            folder = self.folder(job_id)
            folder.mkdir(parents=True)
            job = dict(id=job_id, asset=aid, key=key, inputs=inputs, digest=digest, phase='preparing', createdAt=now(),
                       startedAt=time.monotonic(), progress=None, stage=None, error=None, errorCode=None,
                       cancelRequested=False, game=str(game), udk=self.live.player.settings.get('udk'))
            self.jobs[job_id] = job
        try:
            changes = request.get('changes') or {}
            pins = asset_pins.capture(store, dict(added=[dict(generated=dict(kind='model', version=1,
                                                                              model=dict(asset=aid, revision=record['revision'])))]),
                                      folder / 'assets', tries=1,
                                      # (the draft's edits are the model's: a material its slots are bound to, captured
                                      # with it, is captured as the store keeps it)
                                      edit=lambda kind, i, rec: draft_of(rec, changes) if (kind, i) == ('model', aid) else rec)
            # (its bound materials as captured are those its key names: one saved since the key was made bakes anew)
            if slot_materials(draft, pins.material) != materials:
                raise problem('asset-changed', 'A material its slots are bound to was saved while the bake was being '
                                               'prepared: bake again.', 409)
        except (ProjectError, OSError, ValueError) as error:
            with self.lock:
                self._failed(job, error, 'preparation')
            shutil.rmtree(folder, ignore_errors=True)
            return 202, self.view(job)
        editor_log.write('job', job='bake preview', state='started', asset=aid, key=key[:16])
        threading.Thread(target=self._run, args=(job,), daemon=True, name='bake-preview').start()
        return 202, self.view(job)

    def status(self, job_id):
        with self.lock:
            return self.view(self.get(job_id))

    def cancel(self, job_id):
        with self.lock:
            job = self.get(job_id)
            if job['phase'] in ACTIVE:
                job['cancelRequested'] = True
                run = self.runs.get(job_id)
                if run is not None:
                    self.builds.stop_attempt(run.get('attempt'))
            return self.view(job)

    # ------------------------------------------------------------------ the jobs

    def folder(self, job_id):
        return self.root / UUID(job_id).hex[:12]

    def get(self, job_id):
        try:
            UUID(str(job_id))
        except ValueError:
            raise problem('bake-job', 'Invalid Bake preview id.', 404)
        if job_id not in self.jobs:
            raise problem('bake-job', 'This Bake preview is no longer known (the editor restarted since).', 404)
        return self.jobs[job_id]

    def view(self, job):
        out = {k: job[k] for k in ('id', 'asset', 'key', 'phase', 'progress', 'stage', 'error', 'errorCode', 'createdAt')}
        out['state'] = 'running' if job['phase'] in ACTIVE else job['phase']
        out['seconds'] = round(job.get('seconds') or (time.monotonic() - job['startedAt']), 1)
        if job['phase'] == 'ready':
            out['preview'] = job['preview']
        return out

    def _game(self):
        from settings import lwr_game
        game, note = lwr_game(self.live.player.settings)
        if game is None:
            raise problem('install-unavailable', note, 409)
        return game

    def _cancelled(self, job):
        if job['cancelRequested']:
            raise problem('bake-cancelled', 'Bake preview cancelled.', 409)

    def _failed(self, job, error, phase):
        job.update(phase='failed', failedDuring=phase, error=str(getattr(error, 'message', error)),
                   errorCode=getattr(error, 'extra', {}).get('code') if isinstance(error, ProjectError) else None,
                   seconds=time.monotonic() - job['startedAt'])
        editor_log.write('job', job='bake preview', state='failed', asset=job['asset'], error=job['error'])

    def _stage_export(self, job):
        """The blank stage exported first where the cache lacks it (as a prefab test exports it)."""
        import prefab_stage
        runner = self.live.exports
        if runner is None:
            raise problem('stage-unprepared', 'Prepare the blank map in the map browser first.', 409)
        map_id = next((k for k in runner.catalogue['maps'] if k.casefold() == prefab_stage.MAP.casefold()), None)
        if map_id is None:
            raise problem('stage-missing', 'The blank map is missing from the map catalogue.', 409)
        runner.start(map_id, prepare=True, owner=job['id'])
        while True:
            with self.lock:
                if job['cancelRequested']:
                    runner.cancel_owned(job['id'])
                    self._cancelled(job)
            state = runner.status(map_id)
            if state['state'] == 'ready':
                return
            if state['state'] != 'running':
                raise problem('stage-export', state.get('error') or 'The blank map could not be prepared.', 409)
            time.sleep(0.2)

    def _hint(self, game):
        """The model's donor on the blank stage (model_donor.choose over its export: a project's `from` is a hint)."""
        import compiler
        import model_donor
        import prefab_stage
        from game_files import lwr_file
        from library import digest_of
        base = lwr_file(Path(game), COOKED, prefab_stage.MAP + '.upk')
        binding = dict(source=dict(map=prefab_stage.MAP, sha256=digest_of(base), exporterVersion=prefab_stage.EXPORT_VERSION))
        try:
            _, scene = compiler.find_export(self.builds.cache, binding, minimum=prefab_stage.EXPORT_VERSION)
        except compiler.ExportMissing:
            raise problem('stage-unprepared', 'The blank map needs an export.', 409)
        donor = model_donor.choose(scene['objects'], prefab_stage.MAP)
        if donor is None:
            raise problem('stage-donor', 'The blank map has no piece a model can be copied from.', 409)
        return dict(donor, **{'from': donor['from']})

    def _run(self, job):
        folder = self.folder(job['id'])
        t0 = time.monotonic()
        try:
            self._build(job, folder)
            self._export(job, folder)
            with self.lock:
                self._cancelled(job)
                job['seconds'] = time.monotonic() - t0
                job['phase'] = 'ready'
                job['preview'] = kept(self.builds.cache, job['digest'], job['key'])
                if job['preview'] is None:
                    raise problem('bake-export', 'The exported preview could not be read back.', 500)
                self.last = dict(asset=job['asset'], seconds=round(job['seconds'], 1), at=now(),
                                 triangles=job['preview'].get('triangles'))
            editor_log.write('job', job='bake preview', state='ready', asset=job['asset'], seconds=round(job['seconds'], 1))
        except (ProjectError, OSError, ValueError, KeyError, TypeError, StopIteration, model_file.ModelError,
                made_model.ModelBuildError, build_light.LightError, asset_pins.PinError) as error:
            with self.lock:
                if job['cancelRequested']:
                    job.update(phase='cancelled', seconds=time.monotonic() - t0)
                    editor_log.write('job', job='bake preview', state='cancelled', asset=job['asset'])
                else:
                    self._failed(job, error, 'build' if job['phase'] == 'building' else job['phase'])
        finally:
            with self.lock:
                self.runs.pop(job['id'], None)
                failed = job['phase'] == 'failed'
            # (its temporary output: the capture, the project, the package and the Build's work folder; a failed one's
            # kept until the next job starts, since its error names its log there)
            if not failed:
                shutil.rmtree(folder, ignore_errors=True)

    def _build(self, job, folder):
        import prefab_stage
        game = Path(job['game'])
        try:
            hint = self._hint(game)
        except ProjectError as error:
            if error.extra.get('code') != 'stage-unprepared':
                raise
            self._stage_export(job)
            hint = self._hint(game)
        with self.lock:
            self._cancelled(job)
        pins = asset_pins.Pins(folder / 'assets', cache=self.builds.cache)
        aid, inputs = job['asset'], job['inputs']
        geo = pins.geometry(aid)
        snapshot = snapshot_of(job['id'], aid, inputs['revision'], inputs['stage'], inputs['turn'], hint, geo['box'])
        result = self.prepare(snapshot, job['id'], self.builds.cache, game, assets=folder / 'assets')
        project = result['project']
        code_ = prefab_stage.package_code(job['id'])
        # (the stage's sky is a backdrop for the game's camera, which the view does not draw: left out of the bake)
        project['added'] = [r for r in project['added'] if not r['actor'].startswith(PL + 'PrefabTest_sky')]
        project['sun'] = sun_record(inputs['stage'])
        project['output'] = dict(shipAs='bp_' + code_, patch='bq_' + code_)
        # (not a prefab test's: the shell would make the stage's sun a live light and add a fill light for the game's
        # camera, so nothing of the sun would be baked; and the ground is drawn, since it shadows and bounces light)
        project['stage'] = {k: v for k, v in project.get('stage', {}).items() if k != 'hideGround'}
        document = folder / 'project.json'
        atomic_files.write_text(document, json.dumps(project, indent=1) + '\n')
        output = folder / 'artifacts'
        output.mkdir()
        with self.lock:
            self._cancelled(job)
            job.update(phase='building', placedAt=list(result['placement']['translation']), variant=project['output']['shipAs'],
                       actor=next(r['actor'] for r in project['added'] if (r.get('generated') or {}).get('kind') == 'model'))
            self.runs[job['id']] = self.builds.start_pinned(document, output, game, job['udk'], False, None,
                                                            assets=folder / 'assets', origin='bake', work=folder / 'w',
                                                            preview_environment=inputs.get('environment'))
        while True:
            build = self.builds.pinned_status(self.runs[job['id']])
            with self.lock:
                job['progress'], job['stage'] = build.get('progress'), build.get('running') or build.get('stage')
            if build['state'] != 'running':
                break
            time.sleep(0.25)
        with self.lock:
            self._cancelled(job)
        if build['state'] != 'built' or not build.get('buildId'):
            raise problem('bake-build', build.get('error') or 'The preview\'s build did not finish.', 409)
        job['buildId'] = build['buildId']

    def _export(self, job, folder):
        with self.lock:
            job['phase'] = 'exporting'
            job['progress'], job['stage'] = None, 'reading its light'
        package = folder / 'artifacts' / job['variant']
        m = json.loads((package / 'manifest.json').read_text(encoding='utf-8'))
        if m.get('buildId') != job['buildId'] or not build_light.has_light(m):
            raise problem('bake-export', 'The preview\'s build has no light of its own.', 409)
        row = next((p for p in (m.get('modelLight') or {}).get('placements') or [] if p.get('actor') == job['actor']), None)
        if row is None or not row.get('parts'):
            raise problem('bake-export', 'The preview\'s build made no light of the model (its donor on the stage has no '
                                         'lightmap, or the Build left it out).', 409)
        pins = asset_pins.Pins(folder / 'assets', cache=self.builds.cache)
        captured = pins.model(job['asset'])
        record, data, digest = captured['record'], captured['data'], captured['digest']
        if digest != job['digest'] or row.get('digest') != digest:
            raise problem('bake-export', 'The preview\'s build is not of the draft it was asked for.', 409)
        geo, _ = asset_model.cached(self.builds.cache, digest, record, data)
        scale = [1.0, 1.0, 1.0]
        lay, body = model_light.made(geo, scale, float(record['light']['density']), record['collision']['mode'],
                                     record['light'].get('charts', 'auto'), digest)
        # (the layout the page binds is held to the one the Build baked: its key, its cuts and each cut's digest)
        if lay['key'] != row.get('key') or [c['layout'] for c in lay['cuts']] != [p.get('layout') for p in row['parts']]:
            raise problem('bake-layout', 'The model\'s light layout is not the one its preview\'s build baked.', 409)
        target = kept_folder(self.builds.cache, digest, job['key'])
        temp = target.parent / ('.bake-%s' % uuid4().hex[:8])
        temp.mkdir(parents=True)
        try:
            light = build_light.read(package / COOKED / ('%s.upk' % job['variant']), m, temp, self.caches())
            models = build_light.models_of(m, light)
            placement = next(p for p in models['placements'] if p.get('actor') == job['actor'])
            if any(not part.get('component') or not (light['pieces'].get(part['component']) or {}).get('lightmap')
                   for part in placement['parts']):
                raise problem('bake-export', 'A part of the model has no lightmap in its preview\'s build.', 409)
            actors = [part['actor'] for part in placement['parts']]
            tiles = built_tiles(package / COOKED / ('%s.upk' % job['variant']), job['placedAt'], geo['box'], actors)
            # (only the model's own: the stage's ground pieces' records and atlases are left out, their files deleted)
            mine = {part['component'] for part in placement['parts']}
            pieces = {c: r for c, r in light['pieces'].items() if c in mine}
            used = {k for r in pieces.values() for k in ((r.get('lightmap') or {}).get('colour'),
                                                          (r.get('lightmap') or {}).get('directions'),
                                                          (r.get('sunShadow') or {}).get('texture')) if k}
            for key, t in light['textures'].items():
                if key not in used and t.get('url'):
                    (temp / t['url']).unlink(missing_ok=True)
            textures = {k: t for k, t in light['textures'].items() if k in used}
            atomic_files.write_bytes(temp / 'layout.bin', body)
            rel = '%s%s/%s/' % (asset_page.URL, digest, target.name)
            preview = dict(version=VERSION, key=job['key'], inputs=job['inputs'], asset=job['asset'], digest=digest,
                           buildId=m['buildId'], builtAt=m.get('builtAt'), seconds=round(time.monotonic() - job['startedAt'], 1),
                           triangles=int(geo['triangles']), parts=len(placement['parts']),
                           light=dict(buildId=m['buildId'], pieces=pieces, textures=textures, base=rel,
                                      models=dict(version=models['version'], placements=[placement])),
                           layout=dict(lay, asset=job['asset'], url=rel + 'layout.bin'), tiles=tiles,
                           sun=(m.get('sun') or {}), diagnostics=light.get('diagnostics', []))
            atomic_files.write_text(temp / 'preview.json', json.dumps(preview) + '\n')
            if target.exists():
                shutil.rmtree(target)
            atomic_files.replace(temp, target)
        finally:
            shutil.rmtree(temp, ignore_errors=True)

    def _recover(self):
        """At start, and as a job starts: what the jobs left in their private folders goes (an earlier server's ended
        with it; a failed one's was kept for its log). Called with no job running."""
        if not self.root.is_dir():
            return
        for path in self.root.iterdir():
            if path.is_dir() and re.fullmatch(r'[0-9a-f]{12}', path.name):
                shutil.rmtree(path, ignore_errors=True)


def answer(previews, method, parts, query, store, body):
    """(status, body) of the routes under /assets/bakes (the module's notes), or None for another address:

        GET  /assets/bakes.json?asset=<id>      overview
        POST /assets/bakes {asset, revision, digest, changes, stage, turn, look?}   start
        GET  /assets/bakes/<job>.json           status
        POST /assets/bakes/<job>/cancel         cancel
    """
    if not parts or parts[0] not in ('bakes', 'bakes.json'):
        return None
    if previews is None:
        raise problem('bake-unavailable', 'This server makes no Bake preview.', 404)
    if parts == ['bakes.json'] and method == 'GET':
        aid = (query.get('asset') or [''])[0]
        return 200, previews.overview(aid, store, previews.builds.cache)
    if parts == ['bakes'] and method == 'POST':
        request = body()
        aid = request.pop('asset', None) if isinstance(request, dict) else None
        if not isinstance(aid, str) or not aid:
            raise problem('bake-request', 'Send the model\'s id as `asset`.')
        return previews.start(aid, request, store)
    if len(parts) == 2 and parts[1].endswith('.json') and method == 'GET':
        return 200, previews.status(parts[1][:-5])
    if len(parts) == 3 and parts[2] == 'cancel' and method == 'POST':
        return 200, previews.cancel(parts[1])
    raise problem('bake-route', 'Not a Bake preview route.', 405)


def file_path(cache, rel):
    """The cache file a /cache-assets/ address (`rel`, after the prefix) names, or None: a kept preview's own files
    alone (<digest>/bake-<code>-<key 16>/preview.json, layout.bin or texture-build-<n>.dds|png)."""
    if cache is None:
        return None
    bits = rel.split('/')
    if len(bits) == 3 and asset_page.DIGEST.fullmatch(bits[0]) and KEPT.fullmatch(bits[1]) and KEPT_FILE.fullmatch(bits[2]):
        return asset_model.folder_of(cache, bits[0]) / bits[1] / bits[2]
    return None


__all__ = ['BakePreviews', 'VERSION', 'answer', 'built_tiles', 'code', 'draft_of', 'file_path', 'inputs_of', 'kept',
           'snapshot_of', 'stage_of', 'sun_record', 'tools_digest']
