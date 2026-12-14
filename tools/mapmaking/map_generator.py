"""A map's generator run: the user's own Python script, run by the editor's Python with what it needs handed to it
(the agent map making plan, sections 3 and 5.2).

A generator is `maps/<key>/generator.py` (or another script named on the command line) with one function:

    def generate(ctx):
        d = ctx.doc                                  # the project, starting from the cleared base (map_doc.Doc)
        crate = ctx.sources.name('AlienCrate')       # pieces resolved and measured (piece_sources.Sources)
        d.at_tile(crate, 12, 7, deg=ctx.rng.choice([0, 90]))
        ctx.paste('Yard Workshop', d.x(6), d.y(10), 0)        # a prefab the page pastes after the save
        ctx.intent(rooms=[...], routes=[...])                # what the play checks should prove

`ctx` holds: `doc`; `prefab(name, tiles)` (a prefab of the generator's own, prefab_doc.Prefab); `sources`;
`scene` (the base map's export) and `scene_of(map)` (another prepared map's);
`seed` and `rng` (a random.Random of the seed: the only randomness a generator may use, so a run repeats);
`out` (this run's folder, for files of the generator's own); `key` and `name`.

The script is trusted local code, as any script the user runs. It is run only by `mapmaker generate`, never on
import, on opening a project, by setup or by an update. It runs in a process of its own, with its folder first on
the path so it can import helpers lying beside it (an embedded Python adds no script folder by itself).

`mapmaker generate` then saves the document on the workspace's server with the revision it started from, lets the
page paste the prefabs, reads the saved project back and keeps it in a new run. Generating again from the same base,
seed and sources gives the same layout: each generation starts from the base, never from the last result.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import subprocess
import sys

if str(Path(__file__).resolve().parents[1]) not in sys.path:      # run by path as the generator's process
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import paths  # noqa: E402
paths.use('mapmaking', 'viewer', 'editor', 'shapes')      # (shapes: a generator may import land, make and fit)

from command_results import CONFLICT, FAILED, USAGE, Result, Stop, progress  # noqa: E402
from editor_client import EditorClient, EditorError  # noqa: E402
import game_scene  # noqa: E402
import map_doc  # noqa: E402
import map_runs  # noqa: E402
import piece_sources  # noqa: E402
import workspace  # noqa: E402
import workspace_server  # noqa: E402

OUTPUT = 'generated.json'


class Context:
    def __init__(self, ws, folder, record, base, scene, sources, seed, out):
        self.ws, self.key, self.name = ws, folder.key, record.get('name')
        self.scene, self.sources, self.seed, self.out = scene, sources, seed, out
        self.rng = random.Random(seed)
        self.doc = map_doc.Doc(base, scene, sources)
        self.pastes, self.intents = [], {}

    def scene_of(self, map_id):
        """Another map's export, to study or copy from; it must be prepared (mapmaker prepare <map>)."""
        return game_scene.open_scene(self.ws, map_id)

    def paste(self, prefab, x, y, z=0, deg=0, corner=True, tag=None):
        """A prefab of the workspace's library, pasted by the page after the document is saved, as the editor's own
        paste places it: `prefab` is its name or id. (x, y, z) are game units of the map: where the prefab's own
        corner goes (its origin: the low corner of its footprint, at its height 0, which is its ground), so z is the
        height of the map's ground where it stands (d.z(level), plus what that ground stands over the level: d.z(0)
        only where the ground is the grid's bottom). `deg` turns it about that corner, in degrees from +x toward +y
        (clockwise on the overhead pictures, where +y is down): a point (px, py, pz) of the prefab lands at
        (x + c px - s py, y + s px + c py, z + pz), c and s the cosine and sine of deg. With `corner` (the default)
        and a turn of whole quarter turns, the turned footprint is then moved so its own low corner (least x, least y)
        is at (x, y), and a prefab turned any quarter still takes the tiles from (x, y) on. A prefab w by h tiles (as
        `mapmaker prefab list` measures it) puts (px, py) at (x + 96 h - py, y + px) at deg 90, at
        (x + 96 w - px, y + 96 h - py) at 180 and at (x + py, y + 96 w - px) at 270. `corner=False` leaves its own
        corner at (x, y). `tag` names its pieces for the checks (default: the prefab's name)."""
        self.pastes.append(dict(prefab=prefab, target=[x, y, z], deg=deg, corner=bool(corner), tag=tag or prefab))

    def intent(self, **parts):
        """What the map is meant to give, for the play checks: rooms, doors, routes, sight pairs (check play --help
        says each one's form). Later calls add to earlier ones."""
        for name, value in parts.items():
            if name == 'start':         # one place, not a list of things
                self.intents[name] = value
            else:
                self.intents.setdefault(name, []).extend(value if isinstance(value, list) else [value])

    def prefab(self, name, tiles, prefab_id=None):
        """A prefab the generator makes itself (prefab_doc.Prefab): `tiles` its footprint (x, y) in whole tiles. Lay
        it out from its own corner, `save()` it, then `paste` it by its name. It is saved into the workspace's
        library at once, whatever becomes of the map."""
        import prefab_doc
        return prefab_doc.make(self, name, tiles, prefab_id)


def load(script):
    """The generator's module, loaded from its file with its folder first on the path."""
    script = Path(script).resolve()
    if not script.is_file():
        raise Stop(USAGE, 'no generator at %s' % script)
    folder = str(script.parent)
    if folder not in sys.path:
        sys.path.insert(0, folder)
    spec = importlib.util.spec_from_file_location('map_generator_script', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not callable(getattr(module, 'generate', None)):
        raise Stop(USAGE, '%s defines no generate(ctx)' % script)
    return module


def layout_digest(document):
    """One name for a layout whatever its ids: the hash of every added record's source, place, turn and numbers, and
    of the rest of the document. Two runs with the same digest laid out the same map."""
    def what(a):
        return {k: v for k, v in a.items() if k not in ('id', 'actor', 'prefab', 'partner', 'recipe')}
    added = sorted(json.dumps(what(a), sort_keys=True) for a in document.get('added') or [])
    rest = {k: v for k, v in document.items()
            if k not in ('added', 'groups', 'buildings', 'nextSerial', 'view', 'picture') + map_doc.SERVER_KEYS}
    groups = sorted(len(g.get('members') or []) for g in document.get('groups') or [])
    # (a building the page pasted has an id of the page's making; one of the map keeps its own)
    buildings = sorted(json.dumps({k: v for k, v in b.items() if k != 'id' or str(v).startswith('map:')}, sort_keys=True)
                       for b in document.get('buildings') or [])
    return hashlib.sha256(json.dumps([added, rest, groups, buildings], sort_keys=True).encode('utf-8')).hexdigest()


def run_script(ws, folder, script, seed, out, server):
    """The generator run in this process: gives {document, pastes, intent, tags, boxes}."""
    record, base = folder.record(), folder.base()
    scene = game_scene.scene_of(ws, base)
    sources = piece_sources.Sources(folder.sources_file, EditorClient(server, timeout=600) if server else None)
    ctx = Context(ws, folder, record, base, scene, sources, seed, out)
    module = load(script)
    module.generate(ctx)
    document = ctx.doc.document()
    if (document.get('view') or {}) == (base.get('view') or {}):
        ctx.doc.look_at(ctx.doc.dimensions[0] / 2, ctx.doc.dimensions[1] / 2)     # (the base's view is the headless page's)
    sources.save()
    return dict(document=document, pastes=ctx.pastes, intent=ctx.intents, tags=ctx.doc.tags, boxes=ctx.doc.boxes,
                sources=sorted(sources.used), fallbacks=sorted(sources.fallbacks.values()))


def child_main(argv=None):
    """The generator's own process: map_generator.py --workspace <ws> --key <key> --script <file> --seed N --out <folder>
    [--server <url>]. Writes <out>/generated.json; whatever the script prints goes to the error stream."""
    ap = argparse.ArgumentParser()
    for name in ('--workspace', '--key', '--script', '--out', '--server'): ap.add_argument(name)
    ap.add_argument('--seed', type=int, default=0)
    args = ap.parse_args(argv)
    real = sys.stdout
    sys.stdout = sys.stderr         # (the script's prints are progress; the answer is the file)
    try:
        ws = workspace.Workspace(args.workspace)
        made = run_script(ws, map_runs.MapFolder(ws, args.key), args.script, args.seed, Path(args.out), args.server)
        map_runs.write_json(Path(args.out) / OUTPUT, made)
        return 0
    except Stop as stop:
        map_runs.write_json(Path(args.out) / OUTPUT, dict(stop=dict(status=stop.status, message=stop.message, next=stop.next, code=stop.code)))
        return 1
    finally:
        sys.stdout = real


def generate(ws, key, script=None, seed=None, python=None):
    """`mapmaker generate`: see the module's notes. Gives a Result."""
    import page_steps
    from page_runner import PageSession
    folder = map_runs.map_of(ws, key)
    record = folder.record()
    script = Path(script) if script else folder.generator
    if not script.is_file():
        raise Stop(USAGE, 'the map %r has no generator yet (%s)' % (key, script), next='write it: a file with def generate(ctx)')
    seed = record.get('seed', 0) if seed is None else seed
    result = Result('generate', key)
    run = folder.new_run()
    result.run = run.name
    with workspace_server.session(ws, timeout=600) as client:
        current = client.project_or_none(record['id'])
        if current is None:
            raise Stop(CONFLICT, 'the workspace\'s server no longer has the project %s of this map' % record['id'],
                       next='mapmaker new again under another key (the base is kept in maps/%s/base.json)' % key)
        last = record.get('generated') or {}
        # (a settings command's save is no change by hand: what it set is in the base too, map_settings.keep_in_base)
        if current.get('revision') not in (last.get('revision'), folder.base().get('revision'),
                                           (record.get('settingsSaved') or {}).get('revision')):
            # the workspace's copy was saved by hand (in the page) since the last generation: kept before it is replaced
            kept = run.keep_json('before-by-hand.json', current)
            result.warn('changed-by-hand', 'the project was changed in the page since the last generation (revision %s): that state '
                        'is kept in this run before the new generation replaces it' % current.get('revision'), str(kept))
            result.keep(kept, 'the hand-changed project, kept')
        progress('running %s (seed %d)' % (script.name, seed))
        child = subprocess.run([python or sys.executable, '-B', str(Path(__file__).resolve()), '--workspace', str(ws.root), '--key', key,
                                '--script', str(script), '--seed', str(seed), '--out', str(run.folder), '--server', client.base],
                               env=ws.environment(), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace')
        if child.stderr.strip():
            run.path('generator.log').write_text(child.stderr, encoding='utf-8', newline='\n')
            result.keep(run.path('generator.log'), 'what the generator printed')
        made = map_runs.read_json(run.path(OUTPUT)) if run.path(OUTPUT).is_file() else None
        if made and made.get('stop'):
            stop = made['stop']
            raise Stop(stop['status'], stop['message'], stop.get('next'), stop.get('code'))
        if child.returncode or not made:
            raise Stop(FAILED, 'the generator failed:\n%s' % '\n'.join(child.stderr.strip().splitlines()[-12:]),
                       next='fix %s and generate again' % script)
        document = made['document']
        document['created'] = current.get('created')
        try:
            saved = client.save_project(record['id'], document, current['revision'])
        except EditorError as error:
            if error.unanswered: raise
            raise Stop(CONFLICT if error.conflict else FAILED, 'the server refused the generated project: %s' % error.message,
                       next='fix what it names in the generator and generate again')
        # (noted at once: a paste that fails after this leaves a revision that is still this command's own)
        folder.write_record(seed=seed, generated=dict(revision=saved.get('revision'), run=run.name, layout=None))
        pasted = []
        if made['pastes']:
            progress('pasting %d prefab(s) in the page' % len(made['pastes']))
            with PageSession(client) as page:
                pasted = page_steps.paste_prefabs(page, record['map'], record['id'], made['pastes'])
        final = client.project(record['id'])
        listed = next((p for p in client.get('/projects.json').get('projects') or [] if p.get('id') == record['id']), {})
    file = ws.projects / listed['file'] if listed.get('file') else None
    run.keep_project(final, file.read_bytes() if file is not None and file.is_file() else None)
    digest = layout_digest(final)
    same = digest == last.get('layout')
    run.record.update(seed=seed, script=str(script), layout=digest, pastes=pasted, sources=made['sources'])
    run.keep_json('tags.json', made['tags'])
    run.keep_json('boxes.json', made['boxes'])
    if made['intent']: run.keep_json('intent.json', made['intent'])
    run.save()
    folder.write_record(seed=seed, generated=dict(revision=final.get('revision'), run=run.name, layout=digest))
    result.revision = final.get('revision')
    for words in made.get('fallbacks') or []:
        result.note('other-map', 'a piece from another map than the one the generator preferred: %s' % words)
    counts = {}
    for tag in made['tags'].values(): counts[tag] = counts.get(tag, 0) + 1
    result.data.update(added=len(final.get('added') or []), groups=len(final.get('groups') or []), pasted=pasted,
                       layout=digest, sameAsLast=same if last.get('layout') else None, saved=saved.get('revision'),
                       byTag=dict(sorted(counts.items(), key=lambda kv: -kv[1])[:40]))
    result.summary = '%d added pieces, %d groups%s%s.' % (
        len(final.get('added') or []), len(final.get('groups') or []),
        ', %d prefab(s) pasted' % len(pasted) if pasted else '',
        '; the same layout as the last generation' if same and last.get('layout') else '')
    result.keep(run.folder / 'project.json', 'the saved project')
    result.next = 'mapmaker shots top %s, then mapmaker compile %s' % (key, key)
    return result


def run_generate(args):
    return generate(workspace.current(args), args.key, args.script, args.seed)


def add_commands(commands):
    p = commands.leaf('generate', run_generate, 'Run a map\'s generator and save the result on the workspace\'s server',
                      description='Run maps/<key>/generator.py (or the script named) with the editor\'s Python: its generate(ctx) '
                      'lays the map out on the cleared base. The document is saved on the workspace\'s server, the prefabs it '
                      'asked for are pasted by the page, and the saved project is read back and kept in a new run. The same '
                      'base, seed and sources give the same layout.')
    p.add_argument('key', help='the map\'s key')
    p.add_argument('script', nargs='?', help='another generator script than maps/<key>/generator.py')
    p.add_argument('--seed', type=int, help='the seed of ctx.rng (default: the map\'s last, 0 at first)')


if __name__ == '__main__':
    sys.exit(child_main())
