"""Basic smoke tests of a made release (the release skill, tools/skills/release): run after make_release.py, before
anything is published. Nothing is installed in the game and nothing outside dist/ is written.

  python tools/release/smoke_release.py [--version <v>] [--dist dist/release] [--port 8795] [--map URB_Bar]
                                        [--cache <scratch cache>] [--only <browser smoke checks>] [--no-browser] [--keep]
                                        [--generator <file>]

1. The files: XCOM-Map-Workshop-<v>.zip and -Setup.exe are there; their sizes and SHA-256s are printed.
2. The zip read back: one folder XCOM-Map-Workshop-<v>; VERSION.txt names the version; README.md is
   tools/release/GETTING-STARTED.md, and AGENTS.md and CLAUDE.md are the agent's entry point (INSTALLED-AGENTS.md,
   INSTALLED-CLAUDE.md), never the repository's developer instructions; "User Guide.html" has the version's "New in
   <v>" table; the launchers (CRLF), the licence files, the bundled Python and the map maker with both skills are there;
   nothing a release must never hold (a game package, a workspace's or editor's stores, the private folder:
   make_release.refused); every file of ours under tools/ (compiled .pyc aside) equals the repository's.
2b. The installed folder as an agent given only its path finds it (install_root_steps), with the bundled Python and
   no development Python: the entry files name the launcher; the folder's mapmaker.cmd, run there, makes a workspace
   at dist/smoke-<v>/agent ws é with both skills for Codex and Claude Code (a stand-in game folder beside it is all
   init reads) and finds it again. It refuses init inside the installation and leaves the installation unchanged.
3. The zip unpacked to dist/smoke-<v> (a short path: the bundled Python's paths pass Windows' 260 characters in the
   scratchpad) and started with its own Python, as its launcher does, on a test port (8790-8799), with scratch
   projects and builds folders, --dry-play and a scratch settings file (XCOM_MAP_WORKSHOP_SETTINGS) naming a scratch
   cache and the game install the user's settings name, read only: nothing lands in the user's folders, and the
   result doesn't hang on what the user's cache holds. Unless --no-browser or --cache <a prepared scratch cache>, the
   map is first exported into dist/smoke-<v>/cache by the release's own Python (about half a minute). /setup.json
   names the version and the editor; / and /maps.json answer; the map is listed, and ready when the browser checks
   are asked for (a map that isn't fails them, saying why).
4. In a headless browser (the same selection as mapmaker doctor): the map opens, the help names
   "XCOM Map Workshop <v>", and the page logs no errors; then tools/viewer/tests/browser_smoke.py --only
   <checks> (read-only checks: light-grid and text-select by default) against the same server.
5. The map maker, as an agent runs it: the unpacked mapmaker.cmd, from folders outside the release, in an
   environment with no development Python (no PYTHON* variables, no folder holding a Python on PATH) and the scratch
   settings file, in a workspace at dist/smoke-<v>/ws é (a short path with a space and a letter outside ASCII). Its
   exit statuses (--help 0, a wrong command 2, outside a workspace 4) and then, each with its --json answer's status
   checked: init <workspace> --game <the game the user's settings name>, doctor (its browser probe too, unless
   --no-browser), skill update (nothing to do), import and check a box model, server start and status, maps.
   Unless --no-browser, prepare <map>,
   new <map> "Smoke Yard" --key yard, generate yard <generator> (--generator, else a small one written here that
   imports a helper beside it), compile yard and build yard --quick; the workspace's own launcher; server stop.
   The workspace's server picks a free test port itself.
5b. A change to a project the user already has (existing_project_steps), from the unpacked release with its own
   Python and no development Python, on a stand-in game folder (so it needs no game install and no browser): a
   stand-in for the user's editor started by the release on a free test port (8790-8799, never the main editor's),
   with empty stores of its own, and a project made in it as a user makes one (saved, a picture set); a fresh
   workspace, which must hold every worked example EXAMPLES.txt lists, file for file; there projects --editor <url>
   finds the project, fetch <id> --key depot takes it, inspect gives the copy's hash (the base map's export stood in
   for by a small made-up one, as prepare would leave it), a change list adding a lamp is applied, put previews it
   (the editor's project unchanged) and puts it; the editor's save is read back: the next
   revision, the lamp alone added, every other field and the picture's bytes as the user saved them. The stand-in
   editor is stopped whatever happened. About 15 seconds.
6. The servers stopped and the unpacked folder (with the workspace) deleted (--keep leaves it).

Prints PASS or FAIL for each step, and exits 1 if any failed. The installer itself isn't run: it writes the editor's
settings and shortcuts on this computer.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / 'tools' / 'viewer'))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / 'tools' / 'mapmaking'))
sys.path.insert(0, str(REPO / 'tools' / 'tests'))
import browser_choice  # noqa: E402
import shared_fixtures  # noqa: E402
from version import NAME, VERSION  # noqa: E402
from make_release import refused  # noqa: E402

# Source folder under tools/mapmaking, skill name in a workspace, required files in both.
SKILLS = (('skill', 'map-making', ('SKILL.md',)),
          ('map-review', 'map-review', ('SKILL.md', 'agents/openai.yaml', 'references/field-checks.md')))
NEEDED = ('VERSION.txt', 'README.md', 'User Guide.html', 'XCOM Map Workshop.cmd', 'mapmaker.cmd', 'LICENSE.txt',
          'THIRD-PARTY-NOTICES.txt', 'python/python.exe', 'tools/viewer/viewer.py', 'tools/mapmaking/mapmaker.py',
          'AGENTS.md', 'CLAUDE.md') + tuple('tools/mapmaking/%s/%s' % (source, name)
                                           for source, _, files in SKILLS for name in files)
# the installed folder's own files that are a source's bytes as they are: {name in the zip: source in tools/release}
AS_SOURCE = {'README.md': 'GETTING-STARTED.md', 'AGENTS.md': 'INSTALLED-AGENTS.md', 'CLAUDE.md': 'INSTALLED-CLAUDE.md'}
# the generator the map maker step runs when --generator names none: a cover block and a lamp in the middle of the
# cleared base, laid out by a helper beside it, which it imports as a user's generator would (the release's Python
# puts no script folder on the path; the map maker puts the generator's own)
SMOKE_GENERATOR = '''"""The release smoke test's yard: laid out by the helper beside this file."""
import smoke_yard_parts


def generate(ctx):
    smoke_yard_parts.lay_out(ctx.doc)
'''
SMOKE_PARTS = '''def lay_out(d):
    i, j = d.dimensions[0] // 2, d.dimensions[1] // 2
    d.cover('low', d.x(i), d.y(j), d.z(0), 96, 96, tag='smoke cover')
    d.model('smoke-box', d.x(i + 2), d.y(j), d.z(0), tag='smoke model')
    d.light(d.x(i) + 48, d.y(j) + 48, d.z(0) + 192, [255, 214, 170], 1.0, 640, tag='smoke lamp')
'''
PYTHONS = ('python.exe', 'python3.exe', 'py.exe')


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def check_zip(zip_path, version, repo=REPO):
    """Problems found reading the zip back (empty: none), and how many of our files were compared."""
    problems, compared = [], 0
    root = 'XCOM-Map-Workshop-%s/' % version
    with zipfile.ZipFile(zip_path) as z:
        names = [n for n in z.namelist() if not n.endswith('/')]
        if not names:
            return ['the zip is empty'], 0
        outside = [n for n in names if not n.startswith(root)]
        if outside:
            problems.append('%d entries outside %s (first: %s)' % (len(outside), root, outside[0]))
        have = set(names)
        for needed in NEEDED:
            if root + needed not in have:
                problems.append('missing: %s' % needed)
        if root + 'VERSION.txt' in have:
            text = z.read(root + 'VERSION.txt').decode('ascii', 'replace').strip()
            if text != '%s %s' % (NAME, version):
                problems.append('VERSION.txt says %r' % text)
        for name, source in AS_SOURCE.items():
            if root + name in have and z.read(root + name) != (repo / 'tools/release' / source).read_bytes():
                problems.append('%s is not tools/release/%s' % (name, source))
        # the repository's own instructions are for working on the editor: never the installed folder's (each
        # CLAUDE.md only imports the AGENTS.md beside it)
        if root + 'AGENTS.md' in have and (repo / 'AGENTS.md').is_file() and z.read(root + 'AGENTS.md') == (repo / 'AGENTS.md').read_bytes():
            problems.append('AGENTS.md is the repository\'s developer instructions')
        if root + 'User Guide.html' in have and ('New in %s' % version).encode() not in z.read(root + 'User Guide.html'):
            problems.append('the user guide has no "New in %s" table' % version)
        for name in names:
            rel = name[len(root):]
            if '/' not in rel and rel.endswith('.cmd'):
                data = z.read(name)
                if data.count(b'\n') != data.count(b'\r\n') or any(b > 127 for b in data):
                    problems.append('%s is not ASCII with CRLF line ends' % rel)
            if not rel.startswith('python/') and refused(rel):
                problems.append('must never ship: %s (%s)' % (rel, refused(rel)))
            if not rel.startswith('tools/') or rel.endswith('.pyc') or '/__pycache__/' in rel:
                continue
            ours = repo / rel
            if not ours.is_file():
                problems.append('not in the repository: %s' % rel)
            elif z.read(name) != ours.read_bytes():
                problems.append('differs from the repository: %s' % rel)
            else:
                compared += 1
    return problems, compared


def get(url, timeout=10):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.status, r.read()


def trial_settings(path, cache, game):
    """A settings file alone still defaults to the user's Documents asset library."""
    data = dict(cache=str(cache), assets=str(path.parent / 'assets'))
    if game:
        data['game'] = str(game)
    path.write_text(json.dumps(data), encoding='utf-8', newline='\n')
    return path.parent / 'assets'


def check_trial_assets(base, expected, step):
    """Verify both the unpacked server and the stand-in editor have empty private stores."""
    data = json.loads(get(base + 'assets/library.json?weight=0')[1])
    folder = data.get('folder')
    isolated = bool(folder) and Path(folder).resolve() == expected.resolve()
    step('scratch asset library', isolated and all(data.get(k) == [] for k in ('models', 'materials', 'looks')),
         'empty and isolated' if isolated else 'unexpected asset folder')


def wait_up(base, proc, seconds=60):
    end = time.time() + seconds
    while time.time() < end:
        if proc.poll() is not None:
            return False
        try:
            if get(base + 'maps.json', 3)[0] == 200:
                return True
        except OSError:
            time.sleep(0.5)
    return False


def browser_check(url, version):
    """Open the map in a headless browser: the scene opens, the help names the version, no page errors."""
    from playwright.sync_api import sync_playwright
    errors = []
    with sync_playwright() as pw:
        browser = browser_choice.launch(pw)
        page = browser.new_page(viewport=dict(width=1600, height=1000))
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        page.goto(url)
        page.wait_for_function("window.viewer && document.querySelector('#loading').hidden", timeout=180000)
        help_ok = page.locator('#helpVersion').text_content() == f'{NAME} {version}'
        status = page.evaluate("document.getElementById('status')?.textContent || ''")
        browser.close()
    return help_ok, status, errors


def cmd_line(script, args):
    """The command line that runs the command file `script` with `args` as a user's shell would: cmd.exe /s with the
    whole in one more pair of quotes, so a path and arguments with spaces keep their own."""
    return 'cmd /d /s /c "%s"' % subprocess.list2cmdline([str(script)] + [str(a) for a in args])


def scrubbed_env(base, settings=None):
    """The environment of a computer with no development Python: `base` without its PYTHON* variables (and a virtual
    environment's), and its PATH without any folder that holds a Python, so only the release's own can run. With
    `settings`, the editor's settings file the release reads (a scratch one: nothing reads or writes the user's)."""
    env = {k: v for k, v in base.items() if not k.upper().startswith('PYTHON') and k.upper() not in ('VIRTUAL_ENV', 'CONDA_PREFIX')}
    key = next((k for k in env if k.upper() == 'PATH'), 'PATH')

    def has_python(folder):
        try:
            return any((Path(folder) / exe).is_file() for exe in PYTHONS)
        except (OSError, ValueError):
            return False
    env[key] = os.pathsep.join(p for p in env.get(key, '').split(os.pathsep) if p and not has_python(p))
    if settings is not None:
        env['XCOM_MAP_WORKSHOP_SETTINGS'] = str(settings)
    return env


def run_mapmaker(script, cwd, env, args, timeout=600):
    """`script` (a mapmaker.cmd) run with `args` from `cwd`: (exit status, its --json answer or None, the last lines
    it wrote)."""
    try:
        done = subprocess.run(cmd_line(script, args), cwd=str(cwd), env=env, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, None, 'no answer in %d seconds' % timeout
    out, err = done.stdout.decode('utf-8', 'replace'), done.stderr.decode('utf-8', 'replace')
    answer = None
    if '--json' in args and out.strip():
        try:
            answer = json.loads(out.strip().splitlines()[-1])
        except ValueError:
            pass
    tail = ' | '.join((err.strip().splitlines() or out.strip().splitlines() or [''])[-3:])
    return done.returncode, answer, tail


def snapshot(folder):
    """Every file under `folder`, {path: (size, time)}: what a step that must write nothing there is held to."""
    out = {}
    for path in folder.rglob('*'):
        if path.is_file():
            st = path.stat()
            out[path.relative_to(folder).as_posix()] = (st.st_size, st.st_mtime_ns)
    return out


def stand_in_game(folder):
    """A folder the editor takes for a game install (its cooked and config folders, empty): all init reads of one."""
    for sub in ('CookedPCConsole', 'Config'):
        (folder / 'XEW' / 'XComGame' / sub).mkdir(parents=True, exist_ok=True)
    return folder


def skill_copy_problems(app, ws, client, data):
    """Check both entry points advertised by init and their required files in a fresh workspace."""
    problems = []
    for source, skill, files in SKILLS:
        paths = data.get('skills' if skill == 'map-making' else 'reviewSkills') or []
        entry = ws / client / 'skills' / skill / 'SKILL.md'
        if entry.resolve() not in {Path(path).resolve() for path in paths}:
            problems.append('init missed ' + entry.relative_to(ws).as_posix())
        for name in files:
            original = app / 'tools/mapmaking' / source / name
            copy = ws / client / 'skills' / skill / name
            if not original.is_file() or not copy.is_file() or copy.read_bytes() != original.read_bytes():
                problems.append(copy.relative_to(ws).as_posix())
    return problems


def install_root_steps(app, trial, env, step):
    """An agent given only the installed folder, as its AGENTS.md leads one (the module's step 2b): the entry files
    are there and name the launcher; the installed folder's mapmaker.cmd, run from that folder by the bundled Python,
    makes a workspace at a path with a space and a letter outside ASCII, and finds it again; init inside the
    installation is refused; and nothing in the installation changed. A stand-in game folder in `trial` is all init
    needs, so this runs on a computer without the game."""
    entry, claude = app / 'AGENTS.md', app / 'CLAUDE.md'
    text = entry.read_text(encoding='utf-8') if entry.is_file() else ''
    said = [w for w in ('mapmaker.cmd', 'init', 'AGENTS.md', 'SKILL.md', 'nothing inside') if w not in text]
    imports = claude.is_file() and claude.read_text(encoding='utf-8').strip() == '@AGENTS.md'
    step('install root: AGENTS.md, and CLAUDE.md importing it, say how to start', bool(text) and imports and not said,
         'missing: %s' % ', '.join(said) if said else '' if imports else 'CLAUDE.md does not import AGENTS.md')
    before = snapshot(app)
    game = stand_in_game(trial / 'stand-in game')
    launcher, ws = app / 'mapmaker.cmd', trial / 'agent ws é'

    def init(folder):
        code, answer, tail = run_mapmaker(launcher, app, env, ['init', folder, '--game', game, '--json'], timeout=300)
        return code, answer or {}, (answer or {}).get('data') or {}, tail
    code, answer, data, tail = init(ws)
    made = (code == 0 and answer.get('status') == 'ok' and data.get('found') == 'new' and Path(data.get('instructions', '')).is_file()
            and bool(data.get('skills')) and all(Path(p).is_file() for p in data['skills']))
    step('install root: its mapmaker.cmd init makes a workspace at "%s"' % ws.name, made,
         'exit %s, %s' % (code, data.get('instructions')) if made else 'exit %s; %s' % (code, answer.get('summary') or tail))
    if made:
        for client in ('.agents', '.claude'):
            problems = skill_copy_problems(app, ws, client, data)
            step('install root: %s gets map-making and map-review' % client, not problems,
                 ', '.join(problems) if problems else 'init names both skills and required files match the editor')
        code, answer, data, tail = init(ws)
        step('install root: init again finds the workspace', code == 0 and data.get('found') == 'workspace',
             'exit %s, %s' % (code, data.get('found') or answer.get('summary') or tail))
    inside = app / 'agent workspace'
    code, answer, data, tail = init(inside)
    step('install root: init inside the installation is refused', code == 2 and data.get('code') == 'inside-installation'
         and not inside.exists(), 'exit %s, %s' % (code, data.get('code') or tail))
    after = snapshot(app)
    changed = sorted({k for k in set(before) | set(after) if before.get(k) != after.get(k)})
    step('install root: nothing in the installation changed', not changed, ', '.join(changed[:5]))


def mapmaker_steps(app, trial, env, game, map_id, generator, browser, step):
    """The map maker, unpacked, as an agent runs it (the module's step 5); `step(name, ok, detail)` records each."""
    launcher = app / 'mapmaker.cmd'
    ws = trial / 'ws \u00e9'
    python = [shutil.which(name, path=env.get('PATH', '')) for name in ('python', 'python3', 'py')]
    step('map maker: no development Python on the path', not any(python), ', '.join(p for p in python if p) or
         'python, python3 and py are not found; no PYTHON* variable')

    def run(name, args, cwd=ws, expect=0, timeout=600, want=None):
        """One command: its exit status `expect`, and with --json, its answer's status and `want(answer)`."""
        code, answer, tail = run_mapmaker(launcher, cwd, env, args, timeout)
        status = {0: 'ok', 1: 'failed', 2: 'usage', 3: 'conflict', 4: 'unavailable'}.get(expect)
        ok = code == expect and ('--json' not in args or (answer or {}).get('status') == status)
        extra = ''
        if ok and want is not None:
            extra = want(answer)
            ok = extra is True or isinstance(extra, str) and not extra.startswith('not ')
            extra = '' if extra is True else extra
        detail = 'exit %s' % code + (', %s' % (answer or {}).get('summary', '').splitlines()[0][:120]
                                      if answer and answer.get('summary') else '')
        step('map maker: %s' % name, ok, detail + ('; ' + extra if extra else '') + ('' if ok else '; ' + tail))
        return answer if ok else None

    run('--help', ['--help'], cwd=trial)
    run('a wrong command ends with 2', ['no-such-command'], cwd=trial, expect=2)
    run('outside a workspace ends with 4', ['doctor', '--no-browser', '--json'], cwd=trial, expect=4,
        want=lambda a: (a.get('data') or {}).get('code') == 'no-workspace' or 'not no-workspace: %s' % a.get('data'))
    if game is None:
        step('map maker: init', False, 'the settings name no game install: init needs one')
        return
    if not run('init "%s" --game <the game>' % ws.name, ['init', ws, '--game', game, '--json'], cwd=trial):
        return
    run('doctor' + ('' if browser else ' --no-browser'), ['doctor', '--json'] + ([] if browser else ['--no-browser']),
        want=None if not browser else lambda a: next(
            (True for f in a.get('findings') or [] if f.get('code') == 'browser' and f.get('level') == 'note'),
            'not the browser: %s' % '; '.join(f.get('message', '') for f in a.get('findings') or [] if f.get('level') != 'note')[:300]))
    run('skill update (nothing to do)', ['skill', 'update', '--json'],
        want=lambda a: set((a.get('data') or {}).get('actions') or {}) <= {'current'} or 'not up to date: %s' % (a.get('data') or {}).get('actions'))
    model = trial / 'smoke-box.glb'
    model.write_bytes(shared_fixtures.box_model(size=(0.8, 0.8, 1)))
    if run('asset import', ['asset', 'import', model, '--json'],
           want=lambda a: a['data']['id'] == 'smoke-box' or 'not the expected model'):
        run('asset check', ['asset', 'check', 'smoke-box', '--json'])
    started = run('server start', ['server', 'start', '--json'], timeout=420,
                  want=lambda a: (a.get('data') or {}).get('url', 'not a url'))
    try:
        run('server status', ['server', 'status', '--json'],
            want=lambda a: (a.get('data') or {}).get('state') == 'running' or 'not running: %s' % (a.get('data') or {}).get('state'))
        run('maps', ['maps', '--json'], want=lambda a: any(m.get('id') == map_id for m in (a.get('data') or {}).get('maps') or [])
            or 'not listing %s' % map_id)
        if browser:
            if not generator:
                generator = trial / 'gen \u00e9' / 'smoke_yard.py'
                generator.parent.mkdir(parents=True, exist_ok=True)
                generator.write_text(SMOKE_GENERATOR, encoding='utf-8', newline='\n')
                (generator.parent / 'smoke_yard_parts.py').write_text(SMOKE_PARTS, encoding='utf-8', newline='\n')
            done = (run('prepare %s' % map_id, ['prepare', map_id, '--json'], timeout=1800)
                    and run('new %s "Smoke Yard" --key yard' % map_id, ['new', map_id, 'Smoke Yard', '--key', 'yard', '--json'], timeout=1200)
                    and run('generate yard %s' % Path(generator).name, ['generate', 'yard', Path(generator).resolve(), '--json'], timeout=1200)
                    and run('compile yard', ['compile', 'yard', '--json'], timeout=900))
            if done:
                run('build yard --quick', ['build', 'yard', '--quick', '--json'], timeout=2400)
        # the workspace's own launcher, run from another folder: it names its workspace itself
        code, answer, tail = run_mapmaker(ws / 'mapmaker.cmd', trial, env, ['server', 'status', '--json'])
        step('map maker: the workspace\'s own launcher', code == 0 and answer is not None and Path(answer.get('target', '')) == ws.resolve(),
             'exit %s, %s' % (code, (answer or {}).get('target')) if code == 0 else tail)
    finally:
        if started is not None or (ws / '.mapmaker' / 'server.json').is_file():
            run('server stop', ['server', 'stop', '--wait', '120', '--json'], timeout=300)
            run('server stopped', ['server', 'status', '--json'],
                want=lambda a: (a.get('data') or {}).get('state') == 'stopped' or 'not stopped: %s' % (a.get('data') or {}).get('state'))


def free_test_port(taken=()):
    """A test port (8790-8799) that nothing listens on and this computer lets a server take, or None."""
    import socket
    for port in range(8790, 8800):
        if port in taken:
            continue
        try:
            socket.create_connection(('127.0.0.1', port), timeout=0.5).close()
            continue                    # (something answers there)
        except OSError:
            pass
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(('127.0.0.1', port))
            except OSError:
                continue
        return port
    return None


def send(base, method, path, body=None, data=None, timeout=30):
    """A request to an editor at `base` (http://127.0.0.1:<port>/): a JSON `body` or raw PNG `data`; gives its
    answer's JSON, or the bytes when it is no JSON."""
    payload = data if data is not None else (json.dumps(body).encode('utf-8') if body is not None else None)
    kind = 'image/png' if data is not None else 'application/json'
    request = urllib.request.Request(base + path.lstrip('/'), data=payload, method=method,
                                     headers={'Content-Type': kind} if payload is not None else {})
    with urllib.request.urlopen(request, timeout=timeout) as r:
        raw = r.read()
    try:
        return json.loads(raw)
    except ValueError:
        return raw


def users_project(base):
    """A project made in the stand-in editor as a user makes one: saved, then a map picture set and a save naming it.
    It names a deleted piece of its map and a mission: the user's own, which a change must keep. Gives (the saved
    document, the picture's bytes as the editor keeps them)."""
    import io
    import uuid
    from PIL import Image
    import projects
    project_id = str(uuid.uuid4())
    output = send(base, 'POST', '/projects/output-names', dict(name='Smoke Depot', map='URB_Bar', target=None))['output']
    document = dict(schema=projects.SCHEMA, schemaVersion=projects.SCHEMA_VERSION, id=project_id, name='Smoke Depot', mode='edit',
                    source=dict(map='URB_Bar', sha256=hashlib.sha256(b'URB_Bar').hexdigest(), exporterVersion=60),
                    overrides=[dict(target=dict(package='URB_Bar', level='base', actor='TheWorld.PersistentLevel.StaticMeshActor_105'),
                                    deleted=True)],
                    added=[], groups=[], cleared=dict(pieces={}, lights={}, effects={}, triggers={}), landingZones=[],
                    missions=[dict(record=0), dict(kind='TerrorSite')], output=output,
                    view=dict(camera=[0, 3000, 0], target=[0, 0, 0]), nextSerial=0)
    made = send(base, 'PUT', '/projects/%s/project.json' % project_id, dict(document=document, expectedRevision=0))
    picture = io.BytesIO()
    Image.new('RGB', (512, 256), (60, 110, 150)).save(picture, 'PNG')
    digest = send(base, 'PUT', '/projects/%s/picture.png' % project_id, data=picture.getvalue())['sha256']
    send(base, 'PUT', '/projects/%s/project.json' % project_id, dict(document=dict(document, picture=dict(sha256=digest)),
                                                                     expectedRevision=made['revision']))
    saved = send(base, 'GET', '/projects/%s/project.json' % project_id)
    return saved, send(base, 'GET', '/projects/%s/picture.png?sha256=%s' % (project_id, digest))


def stand_in_export(ws, document):
    """What `mapmaker prepare` leaves of the project's base map, made up (a stand-in game has no maps): a small export
    of an empty 30 x 30 tile grid in the workspace's cache (the one its settings name), by the SHA-256 the project
    names, as the exporter publishes one."""
    settings = ws / '.mapmaker' / 'settings.json'
    cache = Path(json.loads(settings.read_text(encoding='utf-8')).get('cache') or ws / '.mapmaker' / 'cache')
    source = document['source']
    scene = dict(schemaVersion=1, exporterVersion=source['exporterVersion'], name=source['map'], scope='map',
                 source=dict(file='<game>/%s.upk' % source['map'], sha256=source['sha256']),
                 tileGrid=dict(origin=[0.0, 0.0, 0.0], dimensions=[30, 30, 4], size=[96, 96, 64]),
                 meshes={}, objects=[], buildings=[])
    folder = cache / source['map'] / ('%s-v%d-map' % (source['sha256'][:16], source['exporterVersion']))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'scene.json').write_text(json.dumps(scene), encoding='utf-8', newline='\n')


EXAMPLES_FILE = 'tools/mapmaking/examples/EXAMPLES.txt'


def existing_project_steps(app, trial, env, taken, step):
    """A change to a project the user already has, from the unpacked release as an agent makes it (the module's step
    5b): a stand-in for the user's editor started by the release's own Python on a free test port, with stores of its
    own and a stand-in game folder (never the main editor's port; stopped at the end, whatever happened); a project
    made in it; then in a fresh workspace (which must hold every worked example the release lists) the release's
    mapmaker.cmd: projects --editor <url> finds the project, fetch takes it, inspect gives the copy's hash (on a
    made-up export of its map: stand_in_export), one change list (a lamp) is applied, put previews it (nothing
    written) and puts it; the editor's save is read back: the lamp there, the user's own fields and picture as they
    were."""
    launcher, home = app / 'mapmaker.cmd', trial / 'edit'
    game = stand_in_game(home / 'stand-in game')
    port = free_test_port(taken)
    if port is None:
        step('existing project: a free test port for the stand-in editor', False, 'none of 8790-8799 is free')
        return
    stores = {name: home / ('editor %s' % name) for name in ('projects', 'builds', 'cache')}
    for folder in stores.values():
        folder.mkdir(parents=True, exist_ok=True)
    settings = home / 'editor settings.json'
    assets = trial_settings(settings, stores['cache'], game)
    base = 'http://127.0.0.1:%d/' % port
    url = base.rstrip('/')
    log = open(home / 'editor.log', 'wb')
    proc = subprocess.Popen([str(app / 'python' / 'python.exe'), '-B', r'tools\viewer\viewer.py', 'serve', '--port', str(port), '--no-open',
                             '--projects', str(stores['projects']), '--builds', str(stores['builds']), '--dry-play'],
                            cwd=app, env=dict(env, XCOM_MAP_WORKSHOP_SETTINGS=str(settings)), stdout=log, stderr=subprocess.STDOUT)
    ws = home / 'fresh ws'
    try:
        up = wait_up(base, proc)
        step('existing project: a stand-in editor from the release, port %d, empty stores' % port, up,
             '' if up else 'no answer on %s' % base)
        if not up:
            return
        check_trial_assets(base, assets, step)
        saved, picture = users_project(base)
        project_id = saved['id']

        def run(name, args, want=None, timeout=600):
            """One command in the fresh workspace, its --json answer held to exit 0 and `want(answer)` (True, or what
            is wrong); gives the answer, or None."""
            code, answer, tail = run_mapmaker(launcher, ws, env, list(args) + ['--json'], timeout)
            problem = None
            if code != 0 or answer is None:
                problem = (answer or {}).get('summary') or tail
            elif want is not None and want(answer) is not True:
                problem = want(answer)
            step('existing project: %s' % name, problem is None, 'exit %s%s' % (code, '; %s' % problem if problem else ''))
            return answer if problem is None else None
        code, answer, tail = run_mapmaker(launcher, home, env, ['init', ws, '--game', game, '--json'], timeout=300)
        step('existing project: init "%s"' % ws.name, code == 0, 'exit %s%s' % (code, '' if code == 0 else '; %s' % tail))
        if code != 0:
            return
        listed = [l.split('#', 1)[0].strip() for l in (app / EXAMPLES_FILE).read_text(encoding='utf-8').splitlines()]
        listed = [n for n in listed if n]
        shipped = {n: sorted(p.relative_to(app / 'tools/mapmaking/examples' / n).as_posix()
                             for p in (app / 'tools/mapmaking/examples' / n).rglob('*') if p.is_file()) for n in listed}
        held = {n: sorted(p.relative_to(ws / 'examples' / n).as_posix() for p in (ws / 'examples' / n).rglob('*') if p.is_file())
                for n in listed}
        step('existing project: the workspace holds the examples (%s)' % ', '.join(listed),
             len(listed) >= 2 and all(shipped[n] and held[n] == shipped[n] for n in listed),
             '; '.join('%s: %d files' % (n, len(held[n])) for n in listed))
        found = run('projects --editor <url>', ['projects', '--editor', url],
                    want=lambda a: any(p.get('id') == project_id for p in a['data']['projects']) or 'not listing %s' % project_id)
        if not found or not run('fetch <id> --editor <url> --key depot', ['fetch', project_id, '--editor', url, '--key', 'depot'],
                                want=lambda a: a['data'].get('revision') == saved['revision'] or 'not revision %s' % saved['revision']):
            return
        stand_in_export(ws, saved)
        seen = run('inspect depot', ['inspect', 'depot'], want=lambda a: bool(a['data'].get('copy', {}).get('sha256')) or 'no copy')
        if not seen:
            return
        at = [480.0, 672.5, 224.0]
        changes = dict(format='mapmaker-changes', version=1, project=project_id, copy=dict(sha256=seen['data']['copy']['sha256'],
                       revision=seen['data']['copy']['revision']), operation='smoke-lamp', snap='off',
                       changes=[dict(op='light', ref='lamp', at=at, color=[255, 214, 170], brightness=1.5, radius=512)])
        listed_changes = home / 'smoke-lamp.json'
        listed_changes.write_text(json.dumps(changes), encoding='utf-8', newline='\n')
        if not run('patch apply depot <changes.json>', ['patch', 'apply', 'depot', listed_changes],
                   want=lambda a: [c['part'] for c in a['data']['diff']['changes']] == ['added', 'nextSerial'] or
                   'not the lamp alone: %s' % [c['part'] for c in a['data']['diff']['changes']]):
            return
        preview = run('put depot --editor <url> (the preview)', ['put', 'depot', '--editor', url],
                   want=lambda a: (send(base, 'GET', '/projects/%s/project.json' % project_id) == saved and 'Nothing was written'
                                   in a.get('summary', '')) or 'the editor\'s project changed')
        if not preview:
            return
        if not run('put depot --editor <url> --proposal <reference> --apply',
                   ['put', 'depot', '--editor', url, '--proposal', preview['data']['proposal'], '--apply'],
                   want=lambda a: a.get('revision') == saved['revision'] + 1 or 'revision %s' % a.get('revision')):
            return
        final = send(base, 'GET', '/projects/%s/project.json' % project_id)
        lamps = [r for r in final.get('added') or [] if (r.get('template') or {}).get('kind') == 'point']
        changed = [k for k in sorted(set(saved) | set(final)) if k not in ('added', 'nextSerial', 'revision', 'savedAt')
                   and final.get(k) != saved.get(k)]
        now = send(base, 'GET', '/projects/%s/picture.png?sha256=%s' % (project_id, saved['picture']['sha256']))
        ok = (final.get('revision') == saved['revision'] + 1 and [r['location'] for r in lamps] == [at] and len(final['added']) == 1
              and not changed and now == picture)
        step('existing project: the editor\'s save read back', ok, 'revision %s, the lamp at %s, the user\'s own fields and '
             'picture kept' % (final.get('revision'), at) if ok else 'revision %s, lamps %s, changed: %s, picture %s'
             % (final.get('revision'), [r['location'] for r in lamps], changed, 'kept' if now == picture else 'changed'))
    finally:
        if (ws / '.mapmaker' / 'server.json').is_file():
            run_mapmaker(launcher, ws, env, ['server', 'stop', '--wait', '60', '--json'], timeout=180)
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()
        log.close()
        step('existing project: the stand-in editor stopped', proc.poll() is not None, 'port %d' % port)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--version', default=VERSION, help='the release to check (default tools/viewer/version.py\'s)')
    ap.add_argument('--dist', type=Path, default=REPO / 'dist' / 'release', help='where the zip and installer are')
    ap.add_argument('--port', type=int, default=8795, help='a test port, 8790-8799 (never 8768, the main server)')
    ap.add_argument('--map', default='URB_Bar', help='the map opened in the browser check, exported into a scratch cache first')
    ap.add_argument('--cache', type=Path, help='a scratch cache holding the map exported by this version (default: made in '
                    'dist/smoke-<v>/cache); never the user\'s own, which a test server writes into')
    ap.add_argument('--only', default='light-grid,text-select', help='browser_smoke.py --only checks to run')
    ap.add_argument('--no-browser', action='store_true', help='skip the browser checks (and the map maker\'s, which need the page)')
    ap.add_argument('--keep', action='store_true', help='leave the unpacked folder (and the map maker\'s workspace in it)')
    ap.add_argument('--generator', type=Path, help='the generator the map maker step runs on its yard (a file with '
                    'def generate(ctx); helpers beside it may be imported). Default: a small one written by this test')
    args = ap.parse_args(argv)
    if not 8790 <= args.port <= 8799:
        raise SystemExit('use a test port, 8790-8799')
    results = []

    def step(name, ok, detail=''):
        results.append(ok)
        print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, ': ' + detail if detail else ''), flush=True)

    v = args.version
    zip_path, setup = args.dist / ('XCOM-Map-Workshop-%s.zip' % v), args.dist / ('XCOM-Map-Workshop-%s-Setup.exe' % v)
    for path in (zip_path, setup):
        if path.is_file():
            step('file ' + path.name, True, '%.1f MB, SHA-256 %s' % (path.stat().st_size / 1e6, sha256(path)))
        else:
            step('file ' + path.name, False, 'missing')
    if not zip_path.is_file():
        return 1

    problems, compared = check_zip(zip_path, v)
    step('zip read back', not problems, '%d of our files equal the repository\'s' % compared if not problems
         else '; '.join(problems[:8]) + (' (and %d more)' % (len(problems) - 8) if len(problems) > 8 else ''))

    trial = REPO / 'dist' / ('smoke-%s' % v)
    shutil.rmtree(trial, ignore_errors=True)
    trial.mkdir(parents=True)
    zipfile.ZipFile(zip_path).extractall(trial)
    app = trial / ('XCOM-Map-Workshop-%s' % v)
    for sub in ('projects', 'builds'):
        (trial / sub).mkdir()
    # the server's settings: a scratch file naming a scratch cache and the user's game install (read only)
    from settings import load_settings, resolve_game
    from installs import cooked
    game = load_settings().get('game')
    cache = args.cache or trial / 'cache'
    settings = trial / 'settings.json'
    assets = trial_settings(settings, cache, game)
    try:
        install_root_steps(app, trial, scrubbed_env(os.environ, settings), step)
    except Exception as e:  # noqa: BLE001 - reported as a failed step
        step('install root', False, '%s: %s' % (type(e).__name__, str(e).splitlines()[0] if str(e) else ''))
    env = dict(os.environ, XCOM_MAP_WORKSHOP_SETTINGS=str(settings))
    if not args.cache and not args.no_browser:
        if game is None:
            step('%s exported into a scratch cache' % args.map, False, 'the settings name no game install: give --cache')
        else:
            package = cooked(resolve_game(game)[0]) / ('%s.upk' % args.map)
            out = subprocess.run([str(app / 'python' / 'python.exe'), '-B', r'tools\viewer\viewer.py', 'export', str(package), '--cache',
                                  str(cache)], cwd=app, env=env, capture_output=True, text=True)
            step('%s exported into a scratch cache by the release' % args.map, out.returncode == 0,
                 '' if out.returncode == 0 else ((out.stdout + out.stderr).strip().splitlines() or [''])[-1])
    base = 'http://127.0.0.1:%d/' % args.port
    try:
        get(base + 'maps.json', 2)
        step('port %d free' % args.port, False, 'something already answers there')
        return 1
    except OSError:
        pass
    log = open(trial / 'server.log', 'wb')
    proc = subprocess.Popen([str(app / 'python' / 'python.exe'), '-B', r'tools\viewer\viewer.py', 'serve', '--port', str(args.port),
                             '--no-open', '--projects', str(trial / 'projects'), '--builds', str(trial / 'builds'), '--dry-play'],
                            cwd=app, env=env, stdout=log, stderr=subprocess.STDOUT)
    try:
        up = wait_up(base, proc)
        step('the release starts with its own Python', up, base if up else 'no answer on %s' % base)
        if up:
            check_trial_assets(base, assets, step)
            setup_json = json.loads(get(base + 'setup.json?checks=0')[1])
            step('/setup.json', setup_json.get('version') == v and setup_json.get('name') == NAME,
                 '%s %s' % (setup_json.get('name'), setup_json.get('version')))
            step('the page', get(base)[0] == 200)
            maps = json.loads(get(base + 'maps.json')[1])
            listed = maps.get('maps', maps) if isinstance(maps, dict) else maps
            entry = next((m for m in listed if args.map in (m.get('id'), m.get('name'))), None)
            step('map %s listed' % args.map, entry is not None, 'ready' if entry and entry.get('ready') else 'not prepared yet'
                 if entry else '')
            if not args.no_browser and not (entry and entry.get('ready')):
                step('browser checks', False, '%s is not %s: the map opens in none of them' % (args.map, 'ready in the cache' if entry else 'listed'))
            if not args.no_browser and entry and entry.get('ready'):
                url = base + '?map=' + args.map
                try:
                    help_ok, status, errors = browser_check(url, v)
                    step('map opens in the browser', bool(status) and not errors, status + ('; errors: %s' % errors[:3] if errors else ''))
                    step('help names %s %s' % (NAME, v), help_ok)
                except Exception as e:  # noqa: BLE001 - reported as a failed step
                    step('map opens in the browser', False, str(e).splitlines()[0])
                if args.only:
                    shot = trial / 'smoke.png'
                    run = subprocess.run([sys.executable, str(REPO / 'tools/viewer/tests/browser_smoke.py'), '--url', url,
                                          '--screenshot', str(shot), '--only', args.only], capture_output=True, text=True)
                    tail = (run.stdout + run.stderr).strip().splitlines()[-1:] or ['']
                    step('browser_smoke --only %s' % args.only, run.returncode == 0, '' if run.returncode == 0 else tail[0])
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()
        log.close()
        if not all(results):
            print('server log: %s' % (trial / 'server.log') if args.keep else
                  'server log (last lines):\n' + '\n'.join((trial / 'server.log').read_text('utf-8', 'replace').splitlines()[-15:]))
    try:
        for name, steps in (('map maker', lambda: mapmaker_steps(app, trial, scrubbed_env(os.environ, settings), game, args.map,
                                                                 args.generator, not args.no_browser, step)),
                            ('existing project', lambda: existing_project_steps(app, trial, scrubbed_env(os.environ, settings),
                                                                                {args.port}, step))):
            try:
                steps()
            except Exception as e:  # noqa: BLE001 - reported as a failed step
                step(name, False, '%s: %s' % (type(e).__name__, str(e).splitlines()[0] if str(e) else ''))
    finally:
        if not args.keep:
            shutil.rmtree(trial, ignore_errors=True)
            if trial.exists():
                print('note: %s could not be deleted whole (a file still held open)' % trial)
    print('%s: %d of %d steps passed' % ('PASS' if all(results) else 'FAIL', sum(results), len(results)))
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
