"""The release (preview checklist items 6 and 9): the editor's own tools with everything they need bundled, as a
Windows installer and as a portable zip. No Python, no internet and no UDK are needed on a tester's computer.
- XCOM-Map-Workshop-<version>-Setup.exe: a standard installer wizard (installer.iss, Inno Setup) with a page for the
  game folder and one for where to install; it writes the editor's settings and makes the shortcuts.
- XCOM-Map-Workshop-<version>.zip: the same files to unpack anywhere; "XCOM Map Workshop.cmd" starts the editor,
  whose first run asks for the game folder in the page.

  python tools/release/make_release.py [--out <folder>] [--keep] [--iscc <ISCC.exe>] [--no-installer]

--out is dist/release by default; a trial build in a worktree in a deep folder (an agent's, under .claude/worktrees)
goes to a short one, dist/rf, or its paths pass Windows' 260 characters.

The installer needs Inno Setup's compiler (6 or 7, free for any use: jrsoftware.org): --iscc, else the ISCC
environment variable, else the usual install folders. Without it the zip alone is made, with a note.

What goes in (dist/release/XCOM-Map-Workshop-<version>/, then the zip and the installer beside):
- the editor's modules: every module of ours the editor's entry points import (the server, the Build and the bake
  tools it runs, the map maker's command and the shape tools: ENTRIES, and the map maker's command families, which it
  imports by name: mapmaker.FAMILIES), found by reading their imports, with the folders they sit in (tools/viewer,
  tools/editor, tools/bake, tools/upk, tools/mapmaking, tools/shapes, which the bundled Python's ._pth names; tools/lab
  is searched too, and a shipped module that imports one of its tools stops the release, since the lab ships nothing;
  tools/ itself for paths.py), plus EXTRAS that are run as subprocesses by path or read as data; the map maker's data
  (DATA: its skill and workspace templates, and the examples tools/mapmaking/examples/EXAMPLES.txt lists), as Git
  tracks them; the page (the files Git tracks in tools/viewer/web, so an untracked file there never ships) with its
  pinned three.js (checked against setup_vendor.py's checksums). A working tree with uncommitted changes under tools/
  gets a warning, and a staged file that nothing here names, or that looks like a game package or a workspace's or
  user's data, stops the release (staged_problems);

- Python: the official embeddable package for Windows (python.org, PYTHON_ZIP pinned by SHA-256), its ._pth naming
  the tools' folders (an embedded Python adds no script folder to the path), and requirements.txt's packages installed
  into it as Windows wheels (pip --only-binary, from PyPI): numpy, SciPy, Pillow, embreex, and Playwright, the
  browser driver the map maker's headless page runs on (its own Node.js driver inside it; no browser: the page runs
  in the installed Microsoft Edge);
- the launchers and the getting-started README (tools/release/): "XCOM Map Workshop.cmd" and mapmaker.cmd, the map
  maker's command (both staged with CRLF line ends, whatever their source's); the agent's entry point, an AGENTS.md
  and a CLAUDE.md that imports it (INSTALLED-AGENTS.md, INSTALLED-CLAUDE.md: what the folder is and how an agent
  makes or finds a workspace outside it; never the repository's own); the licence (LICENSE) and
  THIRD-PARTY-NOTICES.txt (Python's licence, each package's licence files, those of its .dist-info and those inside
  the package itself, such as the browser driver's Node.js and bundled libraries'; three.js's, and a line for Inno
  Setup, which makes the installer);
- the user guide as one page, "User Guide.html" (tools/release/guide/guide.html with its pictures put inside it and
  the version filled in: tools/viewer/guide.py), which the installer makes a shortcut to and offers to open, and
  the editor's ? menu links to;
- every module compiled ahead (compileall, unchecked hashes), so the editor and the Build's tools start without
  compiling numpy's and SciPy's code each time, and write nothing beside themselves (the map maker's data folders
  aside: a workspace copies them as they are).

Before the zip is made, check() runs the staged Python alone: its packages and our modules import from the stage, the
editor's first-run doctor, the map maker's help, and the browser probe the map maker's doctor runs (Playwright starts
the installed Edge headless and gets WebGL2). A computer without Edge gets a note saying the browser commands were not
proved there; a driver that will not import or start stops the release.

Nothing from a game install or decoded from one goes in: the modules, the page and the tables of names and
measurements the editor's tools read (the looks' catalogues), never a game package or a texture. Downloads are cached
in dist/.downloads (the Python zip, pip's wheels). The version is tools/viewer/version.py's.
"""
import argparse
import ast
import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
TOOLS = REPO / 'tools'
sys.path.insert(0, str(TOOLS / 'viewer'))
import guide  # noqa: E402
import setup_vendor  # noqa: E402
from version import NAME, VERSION  # noqa: E402

PYTHON_VERSION = '3.12.10'
PYTHON_ZIP = 'https://www.python.org/ftp/python/%s/python-%s-embed-amd64.zip' % (PYTHON_VERSION, PYTHON_VERSION)
# SHA-256 of that zip, as downloaded over HTTPS from python.org on 8 November 2026; its MD5 matched the one python.org's
# release page publishes (fe8ef205f2e9c3ba44d0cf9954e1abd3). The pin keeps every later release on the same bytes.
PYTHON_SHA256 = '4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3'
# the folders whose modules the editor imports, in the order its scripts put them on the path
FOLDERS = ('viewer', 'editor', 'bake', 'upk', 'mapmaking', 'shapes')
# folders searched too, whose tools never ship: a shipped module that imports one of them stops the release
UNSHIPPED = ('lab',)
ENTRIES = ('viewer/viewer.py', 'viewer/gamesetup.py', 'viewer/setup_vendor.py', 'editor/build.py', 'bake/native_copy.py',
           'bake/relight.py', 'bake/intro_copy.py', 'bake/stream_copy.py',
           # the map maker's command, and its generator's own process, which the command runs by path
           'mapmaking/mapmaker.py', 'mapmaking/map_generator.py',
           # the shape tools run by path (their checks, kit readings, reports and pictures), and the making libraries a
           # map's generator imports, which no shipped module need import
           'shapes/check.py', 'shapes/kit.py', 'shapes/kit_land.py', 'shapes/make.py', 'shapes/fit.py', 'shapes/land.py')
# the map maker's command imports each family of its commands by name (importlib), which reading imports doesn't find:
# the families are read from its FAMILIES, so one added there ships with no edit here
COMMAND = 'mapmaking/mapmaker.py'
# run by path as subprocesses, which reading imports doesn't find
# and the data the modules read from beside themselves: the looks of made walls, floors and ground, the made shapes'
# paint catalogue, the game's background sounds, the atmosphere's defaults and member kinds, the game's maps' looks, the
# time of day's curve, the landing intro's eight flights and the patch levels' action table (test_release.py finds
# every data file a shipped module names beside itself, or in a folder beside it or under tools/ that it names, and
# checks it is here). The band catalogue (bake/looks/bands.json: written by tools/shapes/bands.py from the game's kit pieces, read by
# the making library, make.catalogue_band) is a table of the same kind as the looks' catalogues: the names of the
# game's materials, meshes, textures and maps, and numbers measured on them (where a texture's bands lie, their shares,
# heights and repeats); no bytes of a game file. It ships as they do.
EXTRAS = ('viewer/requirements.txt', 'viewer/version.py',
          'bake/wall_looks.json', 'bake/slab_looks.json', 'bake/ground_looks.json',
          'bake/looks/walls.json', 'bake/looks/slabs.json', 'bake/looks/ground.json', 'bake/looks/paint.json',
          'bake/looks/bands.json',
          'viewer/background_sounds.json', 'viewer/atmosphere_defaults.json', 'viewer/atmospheres.json',
          'viewer/sun_curve.json', 'viewer/dropship_flights.json', 'viewer/patch_actions.json')
# the map maker's data, copied as Git tracks it (never an untracked file): its skill and the workspace's templates
# whole, and of its examples only what EXAMPLES.txt there lists (one path a line under examples/, a file or a folder of
# them; # starts a comment), with the list, so an example ships once it is named there and not before. None of it is
# imported: a workspace copies these files.
DATA = ('mapmaking/skill', 'mapmaking/templates')
EXAMPLES = 'mapmaking/examples'
EXAMPLES_LIST = 'EXAMPLES.txt'
# what never ships under tools/, whatever list names it: a game's packages and textures, a workspace's state and maps,
# an editor's stores, pictures of checks, the private folder
REFUSED_SUFFIXES = ('.upk', '.umap', '.u', '.tfc', '.bnk', '.dds', '.tga', '.part')
REFUSED_FOLDERS = ('private', '.mapmaker', 'maps', 'runs', 'cache', 'projects', 'builds', 'prefabs', 'shots', 'logs', '.git')
# the launchers, the README and the agent's entry point, {staged name: source in tools/release}; a .cmd is staged with
# CRLF (template_bytes). The entry point is the installed folder's own AGENTS.md and the CLAUDE.md that imports it,
# written for an agent given only this folder; their sources are named apart so that an agent working on this
# repository never reads them as its own, and the repository's developer AGENTS.md and CLAUDE.md never ship.
TEMPLATES = {'XCOM Map Workshop.cmd': 'XCOM Map Workshop.cmd', 'mapmaker.cmd': 'mapmaker.cmd', 'README.md': 'GETTING-STARTED.md',
             'AGENTS.md': 'INSTALLED-AGENTS.md', 'CLAUDE.md': 'INSTALLED-CLAUDE.md'}
INSTALLER = HERE / 'installer.iss'
ISCC_PLACES = ('Inno Setup 7', 'Inno Setup 6')


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def families(command=None):
    """The map maker's command families, as paths under tools/ (`command`: mapmaker.py; default COMMAND's): its
    FAMILIES tuple, read from the file without running it. Stops the release when it has none, or names one with no
    module in its folder."""
    command = command or TOOLS / COMMAND
    names = None
    for node in ast.parse(command.read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'FAMILIES' for t in node.targets):
            names = ast.literal_eval(node.value)
    if not names or not all(isinstance(n, str) for n in names):
        raise SystemExit('%s has no FAMILIES tuple of module names: the release cannot tell which command families ship'
                         % command)
    missing = [n for n in names if not (command.parent / ('%s.py' % n)).is_file()]
    if missing:
        raise SystemExit('%s names command families with no module beside it: %s' % (command, ', '.join(missing)))
    return [command.parent / ('%s.py' % n) for n in names]


def modules():
    """Our modules the entries and the map maker's command families import, transitively (repo-relative paths under
    tools/)."""
    def find(name):
        # tools/ itself holds paths.py (review finding 54), which the ._pth lists as it lists the folders
        for path in [TOOLS / folder / ('%s.py' % name) for folder in FOLDERS] + [TOOLS / ('%s.py' % name)]:
            if path.is_file() and path.name != 'run_tests.py': return path
        return None

    def unshipped(name):
        return next((TOOLS / f / ('%s.py' % name) for f in UNSHIPPED if (TOOLS / f / ('%s.py' % name)).is_file()), None)
    seen, todo = set(), [TOOLS / e for e in ENTRIES] + families()
    while todo:
        path = todo.pop()
        if path in seen: continue
        seen.add(path)
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                     else [node.module] if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module else [])
            for name in names:
                found = find(name.split('.')[0])
                if found: todo.append(found)
                elif unshipped(name.split('.')[0]):
                    raise SystemExit('%s imports %s, a tool of %s, which the release does not ship' % (
                        path.name, name, unshipped(name.split('.')[0]).parent.relative_to(REPO).as_posix()))
    names = {}
    for path in seen:
        if path.name in names and names[path.name] != path:
            raise SystemExit('two modules called %s (%s, %s): the embedded path would find one' % (path.name, names[path.name], path))
        names[path.name] = path
    return sorted(seen)


def download(url, cache, expect=None, fetch=None):
    """The file at `url`, kept in `cache`. A download is checked against `expect` before it is kept, so a bad one
    never stays in the cache; a cached file that no longer matches is fetched again."""
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / url.rsplit('/', 1)[1]
    if path.is_file():
        data = path.read_bytes()
        if not expect or sha256(data) == expect:
            return data
        print('%s is not the pinned file: downloading it again' % path)
    print('downloading %s' % url)
    data = (fetch or (lambda u: urllib.request.urlopen(u, timeout=120).read()))(url)
    if expect and sha256(data) != expect:
        raise SystemExit('%s has SHA-256 %s, not the pinned %s (nothing kept)' % (url, sha256(data), expect))
    part = path.with_name(path.name + '.part')
    part.write_bytes(data)
    os.replace(part, path)
    return data


def python(stage, cache):
    """The embeddable Python in stage/python, its ._pth naming the tools' folders, and the packages."""
    data = download(PYTHON_ZIP, cache, PYTHON_SHA256)
    print('Python %s embeddable: SHA-256 %s' % (PYTHON_VERSION, sha256(data)))
    target = stage / 'python'
    zipfile.ZipFile(io.BytesIO(data)).extractall(target)
    pth = next(target.glob('python3*._pth'))
    zipname = next(target.glob('python3*.zip')).name
    # relative to the ._pth's folder; `import site` makes Lib\site-packages work as usual
    lines = ([zipname, '.', r'Lib\site-packages'] + [r'..\tools\%s' % f for f in FOLDERS] + [r'..\tools']
             + ['import site'])
    pth.write_text('\r\n'.join(lines) + '\r\n', encoding='ascii', newline='')
    site = target / 'Lib' / 'site-packages'
    site.mkdir(parents=True)
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', '--no-compile', '--target', str(site),
                    '--only-binary=:all:', '--platform', 'win_amd64', '--python-version', PYTHON_VERSION.rsplit('.', 1)[0],
                    '--implementation', 'cp', '--cache-dir', str(cache / 'pip'),
                    '-r', str(TOOLS / 'viewer' / 'requirements.txt')], check=True)
    for junk in site.glob('*/__pycache__'):
        shutil.rmtree(junk)
    shutil.rmtree(site / 'bin', ignore_errors=True)
    return target


def vendor(stage):
    """The page's three.js, as setup_vendor.py pins it (run it once here if it is missing)."""
    root = TOOLS / 'viewer' / 'web' / 'vendor' / 'three'
    for local, digest in setup_vendor.CHECKSUMS.items():
        path = root / local
        if not path.is_file() or sha256(path.read_bytes()) != digest:
            raise SystemExit('%s is missing or not the pinned file: run python tools/viewer/setup_vendor.py' % path)


# a file of licence terms by its name: LICENSE, LICENCE.txt, COPYING_QHULL.txt, NOTICE, ThirdPartyNotices.txt, and a
# bundled script's own, utilsBundle.js.LICENSE
LICENCE_NAME = re.compile(r'(^|[._-])(licen[cs]es?|copying|notices?|thirdpartynotices)([._-]|$)', re.IGNORECASE)


def nested_licences(site, info):
    """The licence files a package keeps inside itself rather than in its .dist-info (the browser driver's Node.js,
    its bundled libraries', SciPy's vendored code's), as its RECORD lists its files: paths relative to `site`."""
    record = info / 'RECORD'
    if not record.is_file():
        return []
    rows = csv.reader(record.read_text(encoding='utf-8', errors='replace').splitlines())
    found = []
    for row in rows:
        path = row[0] if row else ''
        if not path or '.dist-info/' in path or path.startswith('..') or path.endswith(('.py', '.pyc', '.pyi')):
            continue
        if LICENCE_NAME.search(path.rsplit('/', 1)[-1]) and (site / path).is_file():
            found.append(path)
    return sorted(found)


def package_notices(site):
    """[(title, text)] for each package installed in `site`: its .dist-info's licence files and those inside the
    package itself (nested_licences), each under its path."""
    out = []
    for info in sorted(site.glob('*.dist-info')):
        files = sorted(p for p in info.rglob('*') if p.is_file() and any(k in p.name.upper() for k in ('LICEN', 'COPYING', 'NOTICE')))
        meta = (info / 'METADATA').read_text(encoding='utf-8', errors='replace') if (info / 'METADATA').is_file() else ''
        name = next((l.split(':', 1)[1].strip() for l in meta.splitlines() if l.startswith('Name:')), info.name)
        version = next((l.split(':', 1)[1].strip() for l in meta.splitlines() if l.startswith('Version:')), '')
        licence = next((l.split(':', 1)[1].strip() for l in meta.splitlines() if l.startswith(('License-Expression:', 'License:'))), '')
        texts = ['[%s]\n%s' % (p.relative_to(info).as_posix(), p.read_text(encoding='utf-8', errors='replace')) for p in files]
        texts += ['[%s]\n%s' % (path, (site / path).read_text(encoding='utf-8', errors='replace'))
                  for path in nested_licences(site, info)]
        out.append(('%s %s%s (PyPI)' % (name, version, ' - %s' % licence if licence else ''),
                    '\n\n'.join(texts) or '(no licence file in the wheel; see %s)' % licence))
    return out


def notices(stage, pythondir):
    """THIRD-PARTY-NOTICES.txt: Python's licence, each bundled package's licence files, three.js's."""
    parts = ['Third-party software in %s %s' % (NAME, VERSION), '=' * 60, '',
             'The editor itself is under the MIT licence (LICENSE). It bundles the software below, each under its own',
             'licence, reproduced in full.', '']

    def add(title, text):
        parts.extend(['-' * 60, title, '-' * 60, text.strip(), ''])
    add('Python %s (embeddable package, python.org)' % PYTHON_VERSION, (pythondir / 'LICENSE.txt').read_text(encoding='utf-8', errors='replace'))
    for title, text in package_notices(pythondir / 'Lib' / 'site-packages'):
        add(title, text)
    add('three.js %s (github.com/mrdoob/three.js, %s)' % (setup_vendor.VERSION, setup_vendor.TAG),
        (TOOLS / 'viewer' / 'web' / 'vendor' / 'three' / 'LICENSE').read_text(encoding='utf-8'))
    add('Inno Setup (jrsoftware.org)', 'The Windows installer is made with Inno Setup, Copyright (C) 1997-2026 Jordan '
        'Russell, portions Copyright (C) 2000-2026 Martijn Laan. https://jrsoftware.org/')
    (stage / 'THIRD-PARTY-NOTICES.txt').write_text('\r\n'.join('\n'.join(parts).split('\n')), encoding='utf-8', newline='')


def tracked(folder, root=REPO):
    """The files Git tracks under `folder` (absolute paths) in the checkout at `root`, or None without Git."""
    try:
        out = subprocess.run(['git', 'ls-files', '-z', '--', str(folder.relative_to(root).as_posix())], cwd=root,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    return [root / f for f in out.decode('utf-8').split('\0') if f]


def data_files(root=REPO):
    """The map maker's data that ships (DATA, and the examples EXAMPLES_LIST names), as Git tracks it in the checkout
    at `root`: an untracked file there never ships. Stops the release when Git can't say, or the list names an example
    Git doesn't track."""
    tools = root / 'tools'
    files = []
    for folder in DATA:
        found = tracked(tools / folder, root)
        if found is None:
            raise SystemExit('the map maker\'s data is copied from what Git tracks: run make_release.py in a Git checkout')
        files += [p for p in found if p.is_file()]
    examples = tools / EXAMPLES
    have = set(tracked(examples, root) or [])
    listed = examples / EXAMPLES_LIST
    if listed in have:
        files.append(listed)        # (the list goes too, for whatever offers the examples)
        for line in listed.read_text(encoding='utf-8').splitlines():
            name = line.split('#', 1)[0].strip()
            if not name: continue
            path = (examples / name).resolve()
            if path == examples.resolve() or examples.resolve() not in path.parents:
                raise SystemExit('%s names %r, which is not a path under %s' % (listed, name, examples))
            chosen = [p for p in have if p.resolve() == path or path in p.resolve().parents]
            if not chosen:
                raise SystemExit('%s names %s, of which Git tracks nothing' % (listed, name))
            files += [p for p in chosen if p.is_file()]
    return sorted(set(files))


def refused(rel):
    """Why a file staged at `rel` (a path under the stage, with /) must never ship, or None."""
    parts = rel.split('/')
    if rel.lower().endswith(REFUSED_SUFFIXES):
        return 'a game package, texture or unfinished download (%s)' % rel.rsplit('.', 1)[-1]
    folder = next((p for p in parts[:-1] if p.lower() in REFUSED_FOLDERS), None)
    if folder:
        return 'in a %s folder: a workspace\'s, an editor\'s or a private store' % folder
    return None


def staged_problems(stage, expected):
    """What is wrong with the staged folder: a file under tools/ that `expected` (the files of ours that ship, paths
    under the stage) doesn't name, other than the compiled modules; a file nothing names at its top; and anything
    refused(). Empty when it is as made."""
    top = set(TEMPLATES) | {guide.KIT_NAME, 'LICENSE.txt', 'THIRD-PARTY-NOTICES.txt', 'VERSION.txt'}
    problems = []
    for path in sorted(p for p in stage.rglob('*') if p.is_file()):
        rel = path.relative_to(stage).as_posix()
        if rel.startswith('python/'):
            continue        # the embeddable Python and the pinned wheels, as pip installed them
        if rel.startswith('tools/'):
            if rel not in expected and not (path.suffix == '.pyc' and path.parent.name == '__pycache__'):
                problems.append('not named by any list here: %s' % rel)
        elif rel not in top:
            problems.append('not named by any list here: %s' % rel)
        why = refused(rel) or developer_instructions(rel, path)
        if why:
            problems.append('%s: %s' % (rel, why))
    return problems


def template_bytes(path):
    """A launcher's or the README's bytes as the release stages them: a .cmd file in ASCII with CRLF line ends (cmd.exe
    misreads labels and blocks in a file of bare LFs), whatever its source's; the others as they are."""
    data = path.read_bytes()
    if path.suffix.lower() == '.cmd':
        data.decode('ascii')
        data = data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
    return data


def stage_templates(stage):
    """The launchers, the README and the agent's entry point (TEMPLATES) written at the stage's top."""
    for dst, src in TEMPLATES.items():
        (stage / dst).parent.mkdir(parents=True, exist_ok=True)
        (stage / dst).write_bytes(template_bytes(HERE / src))


# the instructions files agents read by name: one ships at the top (the entry point, TEMPLATES) and the workspace's
# starter texts ship as data; any other, the repository's own above all, is for working on the editor and never ships
INSTRUCTION_NAMES = ('agents.md', 'claude.md')
INSTRUCTIONS_DATA = 'tools/mapmaking/templates/'


def developer_instructions(rel, path):
    """Why the staged file `rel` is instructions that must not ship, or None: an AGENTS.md or CLAUDE.md anywhere but
    the top (where it must be the entry point's own bytes) and the workspace's templates."""
    if Path(rel).name.lower() not in INSTRUCTION_NAMES or rel.startswith(INSTRUCTIONS_DATA):
        return None
    if '/' not in rel:
        source = next((HERE / src for dst, src in TEMPLATES.items() if dst.lower() == rel.lower()), None)
        if source is not None and path.read_bytes() == template_bytes(source):
            return None
        return 'not the installed entry point (%s): the repository\'s own instructions are for working on the editor' % (
            source.name if source else 'none is named')
    return 'instructions for working on the editor, which never ship'


def page_files():
    """The page: the files Git tracks in tools/viewer/web (an untracked file there doesn't ship), and the vendored
    three.js that setup_vendor.py pins and vendor() checks (Git ignores it)."""
    web = TOOLS / 'viewer' / 'web'
    files = tracked(web)
    if files is None:
        raise SystemExit('the page is copied from what Git tracks: run make_release.py in a Git checkout')
    vendor_root = web / 'vendor' / 'three'
    files += [vendor_root / local for local in setup_vendor.CHECKSUMS]
    return sorted(p for p in set(files) if p.is_file())


def dirty():
    """The working tree's changes (git status lines) that would ship or be missed, or [] when clean."""
    try:
        out = subprocess.run(['git', 'status', '--porcelain', '--', 'tools', 'LICENSE'], cwd=REPO,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    return [line for line in out.splitlines() if line.strip()]


def copy_tools(stage):
    files = [p for p in modules()] + [TOOLS / e for e in EXTRAS] + data_files() + page_files()
    for path in files:
        dst = stage / path.relative_to(REPO)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dst)
    return files


def not_compiled():
    """compileall's -x pattern: the map maker's data folders (DATA, EXAMPLES), which a workspace copies as they are, so
    no compiled file is written into them."""
    return r'[\\/]tools[\\/](%s)[\\/]' % '|'.join(re.escape(f).replace('/', r'[\\/]') for f in DATA + (EXAMPLES,))


def precompile(stage):
    """Every module compiled ahead, with hashes the interpreter doesn't check against the sources' times (installers
    and zips don't keep them reliably), so nothing is compiled or written at run time."""
    exe = stage / 'python' / 'python.exe'
    subprocess.run([str(exe), '-m', 'compileall', '-q', '-j', '0', '--invalidation-mode', 'unchecked-hash',
                    '-x', not_compiled(), str(stage / 'python' / 'Lib' / 'site-packages'), str(stage / 'tools')],
                   check=True, cwd=str(stage))


def find_iscc(given=None):
    """Inno Setup's compiler: --iscc, the ISCC environment variable, else the usual install folders."""
    candidates = [given, os.environ.get('ISCC')]
    for base in (os.environ.get('ProgramFiles(x86)'), os.environ.get('ProgramFiles'),
                 os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs')):
        if base: candidates += [os.path.join(base, place, 'ISCC.exe') for place in ISCC_PLACES]
    candidates.append(REPO / 'dist' / '.downloads' / 'innosetup' / 'ISCC.exe')
    return next((Path(c) for c in candidates if c and Path(c).is_file()), None)


def installer(stage, out, iscc):
    """XCOM-Map-Workshop-<version>-Setup.exe from the staged folder (installer.iss)."""
    subprocess.run([str(iscc), '/Q', '/DVersion=%s' % VERSION, '/DStage=%s' % stage, '/DOutput=%s' % out, str(INSTALLER)],
                   check=True)
    return out / ('XCOM-Map-Workshop-%s-Setup.exe' % VERSION)


def staged_env(base=None):
    """The environment the staged Python is checked in: without the PYTHON* variables of a development setup (the
    embedded Python's ._pth ignores PYTHONPATH and PYTHONHOME, but nothing is left to chance)."""
    return {k: v for k, v in (os.environ if base is None else base).items() if not k.upper().startswith('PYTHON')}


def edge_installed(env=None):
    """The installed Microsoft Edge where Playwright's msedge channel looks for it, or None: the map maker's own
    answer (page_runner.installed_edge), which its doctor gives too."""
    if str(TOOLS / 'mapmaking') not in sys.path:
        sys.path.insert(0, str(TOOLS / 'mapmaking'))
    import page_runner
    return page_runner.installed_edge(env)


def browser_verdict(probe, edge):
    """(stop, words) for the staged browser probe's answer (page_runner.probe's dict) on a computer whose Edge is
    `edge` (a path, or None): a driver that is missing or does not start stops the release; an Edge that is installed
    and fails, or gives no WebGL2, stops it too, since the release is then not proved; an Edge that is absent is a
    note, the map maker's other commands needing no browser."""
    if probe.get('ok'):
        return False, 'the browser driver starts the installed Edge headless with WebGL2 (%s)' % probe.get('detail')
    if probe.get('code') in ('no-driver', 'driver-failed'):
        return True, 'the staged Python has no working browser driver: %s' % probe.get('detail')
    if edge is None:
        return False, ('note: Microsoft Edge is not installed on this computer, so the browser commands (new, generate '
                       'with pasted prefabs, shots) were not proved here; the rest of the release was (%s)' % probe.get('detail'))
    return True, 'Microsoft Edge is installed (%s) but the staged driver could not use it: %s' % (edge, probe.get('detail'))


def check(stage):
    """The bundled Python imports the packages and the editor's modules, the doctor runs, the map maker answers, and
    the browser driver starts the installed Edge headless with WebGL2 (a note when Edge is absent)."""
    exe = stage / 'python' / 'python.exe'
    env = staged_env()
    subprocess.run([str(exe), '-B', '-c', 'import numpy, scipy.ndimage, scipy.spatial, PIL.Image, embreex.rtcore_scene; '
                    'import viewer, build, native_copy, relight, gamesetup, prefabs, prefab_stage, prefab_tests; '
                    'print("imports ok")'], check=True, cwd=str(stage), env=env)
    # the map maker's modules and the shape tools, each imported, and the packages found in the stage, never elsewhere
    names = sorted(p.stem for p in modules() if p.parent.name in ('mapmaking', 'shapes'))
    out = subprocess.run([str(exe), '-B', '-c', 'import importlib, os, sys\n'
                          'for n in sys.argv[2:]: importlib.import_module(n)\n'
                          'import numpy, playwright.sync_api\n'
                          'stage = os.path.normcase(os.path.abspath(sys.argv[1]))\n'
                          'away = [m.__name__ for m in (numpy, playwright) if not os.path.normcase(m.__file__).startswith(stage)]\n'
                          'print("away: %s" % away if away else "imports ok")', str(stage), *names],
                         capture_output=True, text=True, cwd=str(stage), env=env)
    if out.returncode or 'imports ok' not in out.stdout:
        raise SystemExit('the staged Python does not import the map maker and the shape tools from the stage: %s'
                         % (out.stderr.strip().splitlines()[-1:] or out.stdout.strip()))
    out = subprocess.run([str(exe), '-B', str(stage / 'tools' / 'mapmaking' / 'mapmaker.py'), '--help'],
                         capture_output=True, text=True, cwd=str(stage), env=env)
    if out.returncode or 'init' not in out.stdout:
        raise SystemExit('the staged map maker does not answer --help: %s' % (out.stderr or out.stdout))
    out = subprocess.run([str(exe), '-B', '-c', 'import json, page_runner; print(json.dumps(page_runner.probe()))'],
                         capture_output=True, text=True, cwd=str(stage), env=env, timeout=300)
    try:
        probe = json.loads(out.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise SystemExit('the staged browser probe failed (the driver itself): %s' % (out.stderr.strip() or out.stdout))
    stop, words = browser_verdict(probe, edge_installed())
    if stop:
        raise SystemExit(words)
    print(words)
    viewer = [str(exe), '-B', str(stage / 'tools' / 'viewer' / 'viewer.py')]
    with tempfile.TemporaryDirectory(dir=stage.parent, prefix='setup-check-') as temp:
        root = Path(temp)
        settings = root / 'settings.json'
        config = {key: str(root / name) for key, name in [('projects', 'projects'), ('output', 'builds'), ('cache', 'cache')]}
        settings.write_text(json.dumps(config), encoding='utf-8', newline='\n')
        env = dict(staged_env(), XCOM_MAP_WORKSHOP_SETTINGS=str(settings))
        out = subprocess.run(viewer + ['settings'], capture_output=True, text=True, cwd=stage, env=env)
        if out.returncode or str(root / 'prefabs') not in out.stdout:
            raise SystemExit('the staged editor does not resolve its prefab library: %s' % (out.stderr or out.stdout))
        out = subprocess.run(viewer + ['doctor'], capture_output=True, text=True, cwd=stage, env=env)
        statuses = {fields[1]: fields[0] for line in out.stdout.splitlines() if len(fields := line.split()) >= 2}
        if out.returncode != 1 or statuses.get('game') != 'MISSING' or statuses.get('prefabs') != 'OK':
            raise SystemExit('the staged editor failed its first-run doctor check: %s' % (out.stderr or out.stdout))
    # the editor there serves the release's own guide (the ? menu's link)
    out = subprocess.run([str(exe), '-B', '-c', 'import guide, sys; sys.stdout.write(str(len(guide.page() or b"")))'],
                         capture_output=True, text=True, cwd=str(stage))
    if out.returncode or int(out.stdout or 0) != (stage / guide.KIT_NAME).stat().st_size:
        raise SystemExit('the staged editor does not find %s: %s' % (guide.KIT_NAME, out.stderr or out.stdout))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--out', type=Path, default=REPO / 'dist' / 'release',
                    help='where the folder and zip go (default dist/release). In a worktree in a deep folder (an agent\'s '
                         'under .claude/worktrees) give a short one, dist/rf: with a longer name the compiled files of '
                         'SciPy\'s tests pass Windows\' 260 characters and the build stops')
    ap.add_argument('--keep', action='store_true', help='keep the unzipped folder beside the zip')
    ap.add_argument('--iscc', type=Path, help='Inno Setup\'s compiler, ISCC.exe (default: the ISCC variable, else its usual folders)')
    ap.add_argument('--no-installer', action='store_true', help='make the zip only')
    args = ap.parse_args(argv)
    args.out = args.out.resolve()       # the staged Python runs from the staged folder, where a relative path leads nowhere
    iscc = None if args.no_installer else find_iscc(args.iscc)
    name = 'XCOM-Map-Workshop-%s' % VERSION
    stage = args.out / name
    changes = dirty()
    if changes:
        # the modules are copied from the working tree, so these changes ship (or are missed) as they stand
        print('warning: the working tree has %d uncommitted change(s) under tools/; the release takes the files as they '
              'are on disk:\n  %s' % (len(changes), '\n  '.join(changes[:20])))
    if stage.exists(): shutil.rmtree(stage)
    stage.mkdir(parents=True)
    vendor(stage)
    files = copy_tools(stage)
    pythondir = python(stage, REPO / 'dist' / '.downloads')
    print('packages: %s' % ', '.join(info.name[:-len('.dist-info')].replace('-', ' ', 1)
                                     for info in sorted((pythondir / 'Lib' / 'site-packages').glob('*.dist-info'))))
    stage_templates(stage)
    (stage / guide.KIT_NAME).write_bytes(guide.inline(version=VERSION))
    shutil.copyfile(REPO / 'LICENSE', stage / 'LICENSE.txt')
    notices(stage, pythondir)
    (stage / 'VERSION.txt').write_text('%s %s\r\n' % (NAME, VERSION), encoding='ascii', newline='')
    precompile(stage)
    check(stage)
    problems = staged_problems(stage, {p.relative_to(REPO).as_posix() for p in files})
    if problems:
        raise SystemExit('the staged folder holds what must not ship:\n  %s' % '\n  '.join(problems[:20]))
    zpath = args.out / ('%s.zip' % name)
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(stage.rglob('*')):
            if path.is_file():
                z.write(path, '%s/%s' % (name, path.relative_to(stage).as_posix()))
    print('%s: %d of our files, %.1f MB, SHA-256 %s' % (zpath, len(files), zpath.stat().st_size / 1e6, sha256(zpath.read_bytes())))
    if iscc:
        setup = installer(stage, args.out, iscc)
        print('%s: %.1f MB, SHA-256 %s (Inno Setup: %s)' % (setup, setup.stat().st_size / 1e6, sha256(setup.read_bytes()), iscc))
    elif not args.no_installer:
        print('No installer made: Inno Setup\'s compiler (ISCC.exe, Inno Setup 6 or 7 from jrsoftware.org) was not found. '
              'Install it, or pass --iscc <ISCC.exe>.')
    if not args.keep: shutil.rmtree(stage)
    return 0


if __name__ == '__main__':
    sys.exit(main())
