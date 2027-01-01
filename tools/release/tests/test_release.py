"""The release tooling (tools/release): what the zip takes of ours (the editor, the map maker and its data, the shape
tools), its launchers and installer files, its notices, the checks it makes of the staged folder, and the README hand
install's reading of a build's README.txt."""
import ast
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = Path(__file__).resolve().parent
RELEASE = HERE.parent
sys.path.insert(0, str(RELEASE))
sys.path.insert(0, str(RELEASE.parent / 'editor'))
import build  # noqa: E402
import make_release  # noqa: E402
from make_release import guide  # noqa: E402
import readme_install_check  # noqa: E402


class ReleaseTests(unittest.TestCase):
    def test_the_zip_takes_the_editors_modules_and_no_lab_or_patch_tools(self):
        names = {p.relative_to(make_release.TOOLS).as_posix() for p in make_release.modules()}
        for needed in ('viewer/viewer.py', 'viewer/gamesetup.py', 'editor/build.py', 'editor/compiler.py',
                       'viewer/map_identity.py', 'viewer/council_pairs.py', 'viewer/blank_source.py', 'viewer/new_map.py',
                       'viewer/asset_packs.py', 'viewer/asset_exchange.py', 'mapmaking/asset_bundle_commands.py',
                       'bake/starter_landing.py', 'bake/starter_lighting.py', 'editor/rope_intro.py',
                       'bake/starter_draw.py', 'bake/starter_routes.py', 'bake/ladder_rebuild.py', 'bake/starter_joins.py',
                       'bake/playable_border.py', 'bake/border_volumes.py',
                       'mapmaking/blank_maps.py', 'mapmaking/identity_settings.py',
                       'bake/native_copy.py', 'bake/relight.py', 'upk/package_grow.py', 'viewer/version.py',
                       'bake/break_actions.py', 'bake/break_links.py', 'bake/live_lights.py', 'bake/live_shadows.py',
                       # the modules named for what they do (review finding 53): the config lines, the lighting
                       # records, the lightmap writer and textures
                       'viewer/mapsini.py', 'upk/lighting_records.py', 'bake/lightmap_writer.py', 'bake/lightmap_textures.py',
                       # pieces from other maps: the library, the transplanter and what it reads objects by
                       'viewer/library.py', 'bake/transplant.py', 'upk/schema.py', 'upk/typed_props.py',
                       'upk/native_fields.py', 'bake/shadowmaps.py', 'viewer/prefabs.py', 'viewer/prefab_bounds.py',
                       'viewer/prefab_tests.py', 'viewer/area_light_bindings.py', 'editor/prefab_stage.py',
                       # what the modules reach the other folders by (review finding 54)
                       'paths.py',
                       # the Kismet links a Build reads, which the map maker's checks read too
                       'upk/kismet_links.py',
                       # the map maker: its command, its generator's process, its workspace, server and page
                       'mapmaking/mapmaker.py', 'mapmaking/map_generator.py', 'mapmaking/workspace.py',
                       'mapmaking/workspace_server.py', 'mapmaking/page_runner.py', 'mapmaking/map_doc.py'):
            self.assertIn(needed, names)
        # nothing shipped imports the lab's tools since the config lines left deploy_fixture (review finding 53)
        self.assertFalse([n for n in names if n.startswith(('patch/', 'udk/', 're/', 'lab/')) or '/tests/' in n])
        # one module per name: the embedded Python's path finds each by name alone
        self.assertEqual(len({Path(n).name for n in names}), len(names))
        for extra in make_release.EXTRAS:
            self.assertTrue((make_release.TOOLS / extra).is_file(), extra)

    def test_every_data_file_a_shipped_module_reads_ships(self):
        # a JSON, text or ini file a shipped module names beside itself goes into the release with it (releases 0.7.0 to
        # 0.7.2 left background_sounds.json out, so the Map settings window could not list the game's sounds)
        # or in a folder beside it that it names (HERE / 'looks' / 'paint.json': the made shapes' paint catalogue was
        # left out, so every shape's compile failed in a release), or in a folder it names from tools/ (the shape
        # tools' band catalogue, tools/ / 'bake' / 'looks' / 'bands.json'); the map maker's data ships whole (DATA)
        missing = set()
        for path in make_release.modules():
            text = path.read_text(encoding='utf-8')
            names = set(re.findall(r"""['"]([\w-]+)['"]""", text))
            folders = {path.parent}
            for start in (path.parent, make_release.TOOLS):
                reached = {start}
                for _ in range(3):
                    reached = {f / n for f in reached for n in names if (f / n).is_dir()}
                    folders |= reached
            for name in re.findall(r"""['"]([\w./-]+\.(?:json|txt|csv|ini))['"]""", text):
                for folder in folders:
                    if (folder / name).is_file():
                        missing.add((folder / name).relative_to(make_release.TOOLS).as_posix())
        data = {p.relative_to(make_release.TOOLS).as_posix() for p in make_release.data_files()}
        self.assertIn('bake/looks/bands.json', missing)     # (the search reaches the shape tools' data)
        self.assertEqual(sorted(missing - set(make_release.EXTRAS) - data), [])

    def test_the_path_file_names_only_folders_that_ship(self):
        # follow-up 3.7: the release's ._pth named tools/lab, which holds nothing the release ships
        names = {p.relative_to(make_release.TOOLS).as_posix() for p in make_release.modules()}
        for folder in make_release.FOLDERS:
            self.assertTrue(any(n.startswith(folder + '/') for n in names), folder)
        self.assertNotIn('lab', make_release.FOLDERS)

    def test_a_shipped_import_of_a_lab_tool_stops_the_release(self):
        # the lab is still searched: an entry that imports one of its tools is refused, not left out of the zip
        with tempfile.TemporaryDirectory() as folder:
            entry = Path(folder) / 'entry.py'
            entry.write_text('import labpaths\n', encoding='utf-8')
            saved = make_release.ENTRIES
            make_release.ENTRIES = (str(entry),)
            try:
                with self.assertRaises(SystemExit) as stop:
                    make_release.modules()
            finally:
                make_release.ENTRIES = saved
        self.assertIn('labpaths', str(stop.exception))
        self.assertIn('tools/lab', str(stop.exception))

    def test_the_look_measurers_ship(self):
        # the Build measures a donor afresh when the catalogue lacks its look (looks.measurer): each measurer the
        # looks name must be in the zip, though it is reached only through that one function
        sys.path.insert(0, str(make_release.TOOLS / 'bake'))
        import looks
        names = {p.relative_to(make_release.TOOLS).as_posix() for p in make_release.modules()}
        for kind, (_, module, _) in looks.KINDS.items():
            self.assertIn('bake/%s.py' % module, names, kind)
            self.assertEqual(looks.measurer(kind).__name__, module)

    def test_the_launcher_and_installer_files(self):
        for name in make_release.TEMPLATES.values():
            data = make_release.template_bytes(RELEASE / name)
            if name.endswith(('.cmd', '.ps1')):
                data.decode('ascii')    # Windows PowerShell 5.1 reads a BOM-less script as the ANSI code page
            if name.endswith('.cmd'):
                # staged with CRLF, whatever the source's (the editor's launcher is kept with CRLF, the map maker's
                # with LF as a new file is): cmd.exe misreads a file of bare LFs
                self.assertEqual(data.count(b'\n'), data.count(b'\r\n'), name)
                self.assertEqual(data.replace(b'\r\n', b'\n'), (RELEASE / name).read_bytes().replace(b'\r\n', b'\n'), name)
        launcher = RELEASE / 'XCOM Map Workshop.cmd'
        self.assertEqual(make_release.template_bytes(launcher), launcher.read_bytes())     # CRLF already: as it is
        self.assertIn(b'serve --reuse', launcher.read_bytes())
        mapmaker = (RELEASE / 'mapmaker.cmd').read_bytes()
        self.assertEqual(mapmaker.count(b'\r'), 0)          # a new file, LF in the repository
        # the editor's own Python and command, the arguments and status passed on, the caller's folder kept (no cd)
        self.assertIn(b'"%~dp0python\\python.exe" -B "%~dp0tools\\mapmaking\\mapmaker.py" %*\nexit /b %ERRORLEVEL%', mapmaker)
        self.assertNotRegex(mapmaker.decode('ascii'), r'(?im)^\s*(cd|chdir|pushd)\b')
        self.assertEqual(make_release.TEMPLATES['mapmaker.cmd'], 'mapmaker.cmd')
        self.assertTrue((make_release.REPO / 'LICENSE').read_text(encoding='utf-8').startswith('MIT License'))
        self.assertRegex(make_release.PYTHON_SHA256 or '', r'^[0-9a-f]{64}$')

    def test_the_installer_script(self):
        text = make_release.INSTALLER.read_bytes().decode('ascii')
        # the game folder page, the settings written by the bundled Python as the user who ran Setup, per-user by default
        for needed in ('CreateInputDirPage', 'tools\\viewer\\gamesetup.py', '" set "', 'ExecAsOriginalUser', 'PrivilegesRequired=lowest',
                       'PrivilegesRequiredOverridesAllowed=dialog', 'DefaultDirName={autopf}', '{param:GAMEDIR|}',
                       'XEW\\XComGame\\CookedPCConsole', 'LicenseFile={#Stage}\\LICENSE.txt',
                       'OutputBaseFilename=XCOM-Map-Workshop-{#Version}-Setup', '[InstallDelete]'):
            self.assertIn(needed, text)
        # an upgrade while the editor runs: Setup asks for it to be closed by the mutex its server holds
        import appmutex
        self.assertIn('AppMutex=%s,Global\\%s' % (appmutex.NAME, appmutex.NAME), text)
        # the user guide: a Start menu shortcut to it, and offered on the last page (the file make_release stages)
        entries = [line for line in text.splitlines() if '{app}\\%s"' % guide.KIT_NAME in line]
        self.assertEqual(len(entries), 2, entries)
        self.assertTrue(entries[0].startswith('Name: "{autoprograms}\\'))
        self.assertTrue(all(flag in entries[1] for flag in ('postinstall', 'shellexec', 'skipifsilent', 'runasoriginaluser')))
        # the file make_release looks for is the one the script names
        self.assertEqual(make_release.installer.__doc__.split()[0], 'XCOM-Map-Workshop-<version>-Setup.exe')
        # a compiler given that doesn't exist is passed over for the usual places (none here, or Inno Setup's)
        found = make_release.find_iscc(make_release.REPO / 'no-such' / 'ISCC.exe')
        self.assertTrue(found is None or found.name.lower() == 'iscc.exe')

    def test_an_upgrade_or_uninstall_keeps_the_users_folders(self):
        """(the asset library plan, 4.2 and 17.4) Setup over an older release and its uninstaller delete what their
        script names: tools and python, and nothing else of {app}; its note says what is kept. Applied here to a
        scratch {app} holding the user's folders, which come through byte for byte. (Setup itself is not run: it
        would register this computer's own installation again.)"""
        text = make_release.INSTALLER.read_bytes().decode('ascii')
        note = text[:text.index('#ifndef')]
        for kept in ('projects', 'builds', 'prefabs', 'assets', 'settings'):
            self.assertIn(kept, note.split('Upgrading or uninstalling preserves', 1)[1])

        def section(name):
            body = text.split('\n[%s]\n' % name, 1)[1]      # (the section, not a comment naming it)
            return [line for line in body.split('\n[', 1)[0].splitlines() if line.strip() and not line.startswith(';')]
        deletes = {name: [re.fullmatch(r'Type: filesandordirs; Name: "\{app\}\\(\w+)"', line) for line in section(name)]
                   for name in ('InstallDelete', 'UninstallDelete')}
        for name, rules in deletes.items():
            self.assertTrue(all(rules), (name, section(name)))
            self.assertEqual(sorted(m.group(1) for m in rules), ['python', 'tools'], name)
        self.assertNotRegex(text.split('\n[Code]\n', 1)[1], r'(?i)deltree|deletefile|removedir')      # (its code deletes nothing)
        self.assertEqual(section('Files'), ['Source: "{#Stage}\\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs '
                                            'createallsubdirs'])
        for folder in ('projects', 'builds', 'prefabs', 'assets'):
            self.assertIn(folder, make_release.REFUSED_FOLDERS)
            self.assertIsNotNone(make_release.refused('%s/x/y.json' % folder))
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp) / 'XCOM Map Workshop'
            users = {'assets/models/crate/model.glb': b'glTF model', 'assets/models/crate/asset.json': b'{}',
                     'assets/materials/tile/diffuse.png': b'\x89PNG picture', 'assets/looks/brick.json': b'{}',
                     'assets/.workshop/previous/model/crate/asset.json': b'{}', 'projects/a.json': b'{}',
                     'prefabs/b.json': b'{}', 'builds/c/manifest.json': b'{}'}
            for rel, data in {**users, 'tools/viewer/viewer.py': b'old', 'python/python.exe': b'old'}.items():
                (app / rel).parent.mkdir(parents=True, exist_ok=True)
                (app / rel).write_bytes(data)
            for name in ('InstallDelete', 'UninstallDelete'):
                for rule in deletes[name]:
                    shutil.rmtree(app / rule.group(1), ignore_errors=True)
                self.assertEqual({p.relative_to(app).as_posix(): p.read_bytes() for p in app.rglob('*') if p.is_file()},
                                 users, name)

    def test_the_installers_game_kind_is_the_editors(self):
        """(review finding 55) The installer's GameKind tells what a game folder holds by the same folder and config
        files, in the same order, as settings.game_kind, and passes over the lab copy by settings' marker, as
        resolve_game does. Its labels are settings.KINDS', plain Enemy Within's said "(plain)" beside the two Long Wars."""
        import settings
        text = make_release.INSTALLER.read_bytes().decode('ascii')
        body = text[text.index('function GameKind('):]
        body = body[:body.index('\nend;')]
        self.assertEqual(re.findall(r"DirExists\(Root \+ '([^']+)'\)", body), ['XEW\\XComGame\\CookedPCConsole'])
        marker, *configs = re.findall(r"FileExists\(Root \+ '([^']+)'\)", body)
        self.assertEqual(marker, settings.LAB_MARKER)
        labels = re.findall(r"Result := '([^']+)'", body)
        self.assertEqual(labels, [settings.KINDS['lwr'], settings.KINDS['longwar'], settings.KINDS['ew'] + ' (plain)'])
        # a folder holding the installer's first config file and the ones after it, then its second..., then none: the
        # kinds settings tells in that order are the ones the installer's labels name in its order
        told = []
        for first in range(len(configs) + 1):
            with tempfile.TemporaryDirectory() as tmp:
                game = Path(tmp)
                Path(game, *'XEW\\XComGame\\CookedPCConsole'.split('\\')).mkdir(parents=True)
                for name in configs[first:]:
                    path = Path(game, *name.split('\\'))
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(b'')
                told.append(settings.game_kind(game))
        self.assertEqual(told, ['lwr', 'longwar', 'ew'])

    def test_a_download_is_checked_before_it_is_kept(self):
        import hashlib
        import tempfile
        good = b'the pinned bytes'
        digest = hashlib.sha256(good).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp)
            with self.assertRaises(SystemExit):
                make_release.download('https://example.invalid/x.zip', cache, digest, fetch=lambda u: b'tampered')
            self.assertEqual(list(cache.iterdir()), [])         # nothing bad stays behind
            self.assertEqual(make_release.download('https://example.invalid/x.zip', cache, digest, fetch=lambda u: good), good)
            (cache / 'x.zip').write_bytes(b'damaged since')      # a damaged cache file is fetched again
            self.assertEqual(make_release.download('https://example.invalid/x.zip', cache, digest, fetch=lambda u: good), good)
            self.assertEqual((cache / 'x.zip').read_bytes(), good)

    def test_the_page_ships_what_git_tracks_and_the_pinned_vendor_files(self):
        web = make_release.TOOLS / 'viewer' / 'web'
        probe = web / 'untracked-probe.tmp'
        probe.write_bytes(b'x')
        try:
            files = make_release.page_files()
        finally:
            probe.unlink()
        names = {p.relative_to(web).as_posix() for p in files}
        self.assertNotIn('untracked-probe.tmp', names)
        self.assertTrue({'index.html', 'app.js', 'style.css', 'new_map.js', 'identity_settings.js'} <= names)
        self.assertTrue({'asset_pack.js', 'asset_pack_rules.js'} <= names)
        vendored = {'vendor/three/' + k for k in make_release.setup_vendor.CHECKSUMS}
        present = {n for n in vendored if (web / n).is_file()}
        self.assertEqual(present, vendored & names)
        self.assertNotIn('upk/map_inventory.py', make_release.EXTRAS)   # nothing shipped runs it

    def test_the_user_guide_is_one_page_with_its_pictures_and_sections(self):
        source = guide.SOURCE
        text = source.read_text(encoding='utf-8')
        # every picture it names is there, and none is left over
        named = set(re.findall(r'src="(shots/[^"]+)"', text))
        self.assertEqual(named, {'shots/' + p.name for p in (source.parent / 'shots').iterdir()})
        # as one page: the pictures inside it, the version in, nothing loaded from beside it or from the net
        page = guide.inline(source, '9.8.7').decode('utf-8')
        self.assertIn('mapmaker blank --help', page)
        self.assertIn('mapmaker settings identity --help', page)
        self.assertEqual(re.findall(r'(?:src|href)="(?!data:image/webp;base64,|#)[^"]*"', page), [])
        self.assertNotRegex(page, r'url\(|@import|<link\b')
        self.assertIn('<span id="guideVersion">9.8.7</span>', page)
        self.assertEqual(page.count('data:image/webp;base64,'), len(re.findall(r'src="shots/', text)))
        # the contents list and the links name sections that are there, each once
        ids = re.findall(r'\bid="([\w-]+)"', text)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertFalse(set(re.findall(r'href="#([\w-]+)"', text)) - set(ids))
        # the controls the pictures mark are the page's own: one renamed there means the guide needs a look
        shots = (source.parent / 'take_shots.py').read_text(encoding='utf-8')
        web = (make_release.TOOLS / 'viewer' / 'web' / 'index.html').read_text(encoding='utf-8')
        marked = {m for m in re.findall(r"'#([A-Za-z]\w*)", shots) if not re.fullmatch(r'[0-9a-f]{6}', m)}
        self.assertGreater(len(marked), 60)
        self.assertFalse(marked - set(re.findall(r'\bid="(\w+)"', web)))
        # the editor's ? menu links to where the server serves it
        self.assertIn('href="guide.html"', web)
        self.assertEqual(guide.KIT_NAME, 'User Guide.html')

    def test_a_build_readme_reads_as_the_hand_install_follows_it(self):
        m = dict(variant='URB_Bar_X_1', patch=None, cache='Lighting_1001', editorVersion='0.1.0', builtAt='now',
                 files={'CookedPCConsole/URB_Bar_X_1.upk': 'a', 'CookedPCConsole/Lighting_1001.tfc': 'b'},
                 project=dict(id='p', name='X', revision=1), source=dict(map='URB_Bar', sha256='s'),
                 intros=[], config=dict(maps=['Maps=( Name="URB_Bar_X_1", bInRotation=False )'], missions=['Abduction'],
                                        streamSlots=[None], landingZones=['LZArray=(MapName="URB_Bar_X_1")'],
                                        miniMods=['Rule=(Map="URB_Bar_X_1")']))
        s = readme_install_check.sections(build.readme(m))
        self.assertEqual(sorted(s['files']), ['Lighting_1001.tfc', 'URB_Bar_X_1.upk'])
        self.assertEqual(s['DefaultMaps.ini'], m['config']['maps'])
        self.assertEqual(s['DefaultLZMutator.ini'], m['config']['landingZones'])
        self.assertEqual(s['DefaultMiniMods.ini'], m['config']['miniMods'])
        # plain EW: no landing-zone or mini-mod lines at all
        m['config'].update(landingZones=None, miniMods=None)
        s = readme_install_check.sections(build.readme(m))
        self.assertEqual(sorted(s), ['DefaultMaps.ini', 'files'])

    def test_the_smoke_tests_read_a_zip_back_against_the_repository(self):
        import tempfile
        import zipfile
        import smoke_release
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / 'repo'
            (repo / 'tools/release').mkdir(parents=True)
            (repo / 'tools/viewer').mkdir(parents=True)
            (repo / 'tools/release/GETTING-STARTED.md').write_bytes(b'readme\n')
            (repo / 'tools/release/INSTALLED-AGENTS.md').write_bytes(b'# installed\n')
            (repo / 'tools/release/INSTALLED-CLAUDE.md').write_bytes(b'@AGENTS.md\n')
            (repo / 'AGENTS.md').write_bytes(b'# for working on the editor\n')
            (repo / 'tools/viewer/viewer.py').write_bytes(b'print(1)\n')
            (repo / 'tools/viewer/a.py').write_bytes(b'a\n')
            (repo / 'tools/mapmaking/skill').mkdir(parents=True)
            (repo / 'tools/mapmaking/mapmaker.py').write_bytes(b'm\n')
            (repo / 'tools/mapmaking/skill/SKILL.md').write_bytes(b's\n')
            review = {'tools/mapmaking/map-review/SKILL.md': b'review\n',
                      'tools/mapmaking/map-review/agents/openai.yaml': b'policy\n',
                      'tools/mapmaking/map-review/references/field-checks.md': b'checks\n'}
            for rel, data in review.items():
                (repo / rel).parent.mkdir(parents=True, exist_ok=True)
                (repo / rel).write_bytes(data)

            def make(v, files):
                path = Path(tmp) / ('%s.zip' % len(list(Path(tmp).glob('*.zip'))))
                with zipfile.ZipFile(path, 'w') as z:
                    for name, data in files.items():
                        z.writestr('XCOM-Map-Workshop-%s/%s' % (v, name), data)
                return path
            good = {'VERSION.txt': '%s 9.9.9\r\n' % smoke_release.NAME, 'README.md': b'readme\n',
                    'User Guide.html': b'<th>New in 9.9.9</th>', 'XCOM Map Workshop.cmd': b'', 'LICENSE.txt': b'',
                    'THIRD-PARTY-NOTICES.txt': b'', 'python/python.exe': b'', 'tools/viewer/viewer.py': b'print(1)\n',
                    'tools/viewer/a.py': b'a\n', 'tools/viewer/__pycache__/a.cpython-312.pyc': b'compiled',
                    'mapmaker.cmd': b'@echo off\r\nexit /b 0\r\n', 'tools/mapmaking/mapmaker.py': b'm\n',
                    'tools/mapmaking/skill/SKILL.md': b's\n', 'AGENTS.md': b'# installed\n', 'CLAUDE.md': b'@AGENTS.md\n',
                    # pip's own folders inside the bundled Python are not ours to judge
                    'python/Lib/site-packages/x/cache/y.txt': b''}
            good.update(review)
            self.assertEqual(smoke_release.check_zip(make('9.9.9', good), '9.9.9', repo), ([], 7))
            for rel in review:
                incomplete = good.copy()
                del incomplete[rel]
                self.assertEqual(smoke_release.check_zip(make('9.9.9', incomplete), '9.9.9', repo)[0], ['missing: ' + rel])
            bad = dict(good, **{'tools/viewer/a.py': b'changed\n', 'tools/viewer/extra.py': b'',
                                'User Guide.html': b'<th>New in 9.9.8</th>', 'VERSION.txt': 'XCOM Map Workshop 9.9.8',
                                'mapmaker.cmd': b'@echo off\nexit /b 0\n', 'tools/mapmaking/skill/shots/a.png': b'',
                                'AGENTS.md': b'# for working on the editor\n'})
            del bad['python/python.exe']
            del bad['CLAUDE.md']
            problems, _ = smoke_release.check_zip(make('9.9.9', bad), '9.9.9', repo)
            self.assertEqual(sorted(problems), sorted([
                'missing: python/python.exe', 'missing: CLAUDE.md', 'AGENTS.md is not tools/release/INSTALLED-AGENTS.md',
                'AGENTS.md is the repository\'s developer instructions', "VERSION.txt says 'XCOM Map Workshop 9.9.8'",
                'the user guide has no "New in 9.9.9" table', 'differs from the repository: tools/viewer/a.py',
                'not in the repository: tools/viewer/extra.py', 'mapmaker.cmd is not ASCII with CRLF line ends',
                'not in the repository: tools/mapmaking/skill/shots/a.png',
                'must never ship: tools/mapmaking/skill/shots/a.png (%s)' % smoke_release.refused('tools/mapmaking/skill/shots/a.png')]))
            # a zip made for another version: its folder isn't the version's
            self.assertIn('missing: VERSION.txt', smoke_release.check_zip(make('9.9.8', good), '9.9.9', repo)[0])

    def test_smoke_checks_both_agents_skill_copies_and_entry_points(self):
        import smoke_release
        with tempfile.TemporaryDirectory() as tmp:
            app, ws = Path(tmp) / 'editor', Path(tmp) / 'workspace'
            for rel in ('skill/SKILL.md', 'map-review/SKILL.md', 'map-review/agents/openai.yaml',
                        'map-review/references/field-checks.md'):
                source = app / 'tools/mapmaking' / rel
                source.parent.mkdir(parents=True, exist_ok=True)
                source.write_bytes(rel.encode('ascii'))
            data = dict(skills=[], reviewSkills=[])
            for client in ('.agents', '.claude'):
                for source, name, field in (('skill', 'map-making', 'skills'), ('map-review', 'map-review', 'reviewSkills')):
                    home = ws / client / 'skills' / name
                    shutil.copytree(app / 'tools/mapmaking' / source, home)
                    data[field].append(str(home / 'SKILL.md'))
                self.assertEqual(smoke_release.skill_copy_problems(app, ws, client, data), [])
            self.assertEqual(smoke_release.skill_copy_problems(app, ws, '.agents', dict(data, reviewSkills=[])),
                             ['init missed .agents/skills/map-review/SKILL.md'])
            missing = '.agents/skills/map-review/agents/openai.yaml'
            changed = '.claude/skills/map-review/references/field-checks.md'
            (ws / missing).unlink()
            (ws / changed).write_bytes(b'old text\n')
            self.assertEqual(smoke_release.skill_copy_problems(app, ws, '.agents', data), [missing])
            self.assertEqual(smoke_release.skill_copy_problems(app, ws, '.claude', data), [changed])

    def test_smoke_servers_use_separate_scratch_asset_libraries(self):
        import smoke_release
        from settings import load_settings
        with tempfile.TemporaryDirectory() as tmp:
            trial = Path(tmp)
            for root in (trial, trial / 'edit'):
                root.mkdir(exist_ok=True)
                path = root / 'settings.json'
                assets = smoke_release.trial_settings(path, root / 'cache', game=trial / 'game')
                self.assertEqual(assets, root / 'assets')
                self.assertEqual(load_settings(path)['assets'], assets)

    def test_the_smoke_tests_stand_in_editor_takes_a_free_test_port(self):
        import socket
        import smoke_release
        port = smoke_release.free_test_port()
        if port is None:
            self.skipTest('no test port of 8790-8799 is free')
        self.assertTrue(8790 <= port <= 8799)               # (never the main editor's)
        self.assertNotEqual(smoke_release.free_test_port({port}), port)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as held:
            held.bind(('127.0.0.1', port))
            held.listen()
            self.assertNotEqual(smoke_release.free_test_port(), port)


def names_of(paths):
    return {p.relative_to(make_release.TOOLS).as_posix() for p in paths}


def git(root, *args):
    subprocess.run(['git', *args], cwd=root, check=True, capture_output=True)


class MapMakerShips(unittest.TestCase):
    """The map maker and the shape tools in the release: their modules, data, launcher, browser driver and notices."""

    def test_the_command_families_ship_and_a_missing_one_stops_the_release(self):
        # the command imports its families by name (importlib), which reading imports doesn't find
        sys.path.insert(0, str(make_release.TOOLS))
        import paths
        paths.use('mapmaking', 'viewer')
        import mapmaker
        names = names_of(make_release.modules())
        self.assertEqual([n for n in mapmaker.FAMILIES if 'mapmaking/%s.py' % n not in names], [])
        self.assertEqual([p.stem for p in make_release.families()], list(mapmaker.FAMILIES))
        with tempfile.TemporaryDirectory() as folder:
            command = Path(folder) / 'mapmaker.py'
            (Path(folder) / 'one.py').write_text('x = 1\n', encoding='utf-8')
            command.write_text("FAMILIES = ('one', 'gone')\n", encoding='utf-8')
            with self.assertRaises(SystemExit) as stop:
                make_release.families(command)
            self.assertIn('gone', str(stop.exception))
            command.write_text("FAMILIES = ()\n", encoding='utf-8')
            with self.assertRaises(SystemExit):
                make_release.families(command)

    def test_every_module_of_the_map_maker_ships(self):
        # a module of the command that nothing ships (a family not in FAMILIES) would be missing from the release
        names = names_of(make_release.modules())
        here = sorted('mapmaking/%s' % p.name for p in (make_release.TOOLS / 'mapmaking').glob('*.py'))
        self.assertEqual([n for n in here if n not in names], [], 'not shipped: a module of the map maker ships when '
                         'it is a family in mapmaker.FAMILIES or a shipped module imports it')

    def test_the_shape_tools_ship_whole(self):
        # their 14 modules: the three run by path (check, kit, kit_land), the making libraries a generator imports
        # (make, fit, land) and what those import
        names = names_of(make_release.modules())
        shapes = ('tactical_scan', 'tactical_routes', 'tactical_grid', 'tactical_queries', 'build_tiles', 'bands', 'belong', 'check', 'fit', 'geometry', 'ground_checks', 'kit', 'kit_family', 'kit_land', 'land',
                  'make', 'play_checks', 'sheets', 'texture_checks')
        self.assertEqual([s for s in shapes if 'shapes/%s.py' % s not in names], [])
        self.assertEqual(sorted(p.stem for p in (make_release.TOOLS / 'shapes').glob('*.py')), sorted(shapes))
        self.assertIn('shapes', make_release.FOLDERS)
        self.assertIn('mapmaking', make_release.FOLDERS)

    def test_an_import_of_mark_shots_takes_it_into_the_release(self):
        # the pictures module draws its marks with the viewer's mark_shots: reading imports takes it in by itself
        with tempfile.TemporaryDirectory() as folder:
            entry = Path(folder) / 'pictures_probe.py'
            entry.write_text('def shoot():\n    import mark_shots\n', encoding='utf-8')
            saved = make_release.ENTRIES
            make_release.ENTRIES = (str(entry),)
            try:
                names = names_of(p for p in make_release.modules() if p != entry)
            finally:
                make_release.ENTRIES = saved
        self.assertIn('viewer/mark_shots.py', names)

    def test_mark_shots_ships_once_the_pictures_module_imports_it(self):
        pictures = make_release.TOOLS / 'mapmaking' / 'map_pictures.py'
        if not pictures.is_file():
            self.skipTest('tools/mapmaking/map_pictures.py is not there yet')
        imports = {a.name for n in ast.walk(ast.parse(pictures.read_text(encoding='utf-8'))) if isinstance(n, ast.Import)
                   for a in n.names} | {n.module for n in ast.walk(ast.parse(pictures.read_text(encoding='utf-8')))
                                       if isinstance(n, ast.ImportFrom) and n.module}
        if 'mark_shots' not in imports:
            self.skipTest('map_pictures.py does not import mark_shots')
        names = names_of(make_release.modules())
        self.assertTrue('mapmaking/map_pictures.py' in names, 'map_pictures.py ships only once a command family imports '
                        'it, or it is a family in mapmaker.FAMILIES')
        self.assertTrue('viewer/mark_shots.py' in names, 'mark_shots.py is not in the release')

    def test_examples_and_data_stay_out_of_the_import_graph(self):
        names = names_of(make_release.modules())
        self.assertEqual([n for n in names if n.startswith(('mapmaking/examples/', 'mapmaking/skill/',
                                                           'mapmaking/map-review/', 'mapmaking/templates/'))], [])
        # the structure test refuses a shipped module that imports an example
        structure = json.loads((make_release.REPO / 'tools/repo/structure.json').read_text(encoding='utf-8'))
        self.assertIn('tools/mapmaking/examples/*', [p for ps in structure['not shipped'].values() for p in ps])
        self.assertFalse([p for ps in structure['not shipped'].values() for p in ps if p.startswith('tools/shapes/')])
        # and nothing compiled is written into the data folders, which a workspace copies as they are
        pattern = re.compile(make_release.not_compiled())
        for path in (r'C:\x\tools\mapmaking\skill\a.py', r'C:\x\tools\mapmaking\templates\b.py',
                     'C:/x/tools/mapmaking/map-review/a.py', 'C:/x/tools/mapmaking/examples/y/g.py'):
            self.assertTrue(pattern.search(path), path)
        for path in (r'C:\x\tools\mapmaking\mapmaker.py', r'C:\x\tools\shapes\make.py', r'C:\x\python\Lib\site-packages\skill\a.py'):
            self.assertFalse(pattern.search(path), path)

    def test_the_data_is_what_git_tracks_and_examples_only_as_listed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / 'tools' / 'mapmaking'
            files = {'skill/SKILL.md': 'x', 'skill/references/a.md': 'a', 'templates/AGENTS.md': 'g',
                     'map-review/SKILL.md': 'review', 'map-review/agents/openai.yaml': 'policy',
                     'map-review/references/field-checks.md': 'checks',
                     'examples/yard/generator.py': 'def generate(ctx): pass\n', 'examples/yard/yard_parts.py': 'p = 1\n',
                     'examples/other/generator.py': 'o = 1\n'}
            for rel, text in files.items():
                (base / rel).parent.mkdir(parents=True, exist_ok=True)
                (base / rel).write_text(text, encoding='utf-8')
            git(root, 'init', '-q')
            git(root, 'add', '.')
            (base / 'skill' / 'scratch.md').write_text('not tracked', encoding='utf-8')
            (base / 'map-review' / 'scratch.md').write_text('not tracked', encoding='utf-8')
            (base / 'examples' / 'yard' / 'notes.txt').write_text('not tracked', encoding='utf-8')
            rel = lambda ps: sorted(p.relative_to(base).as_posix() for p in ps)  # noqa: E731
            # no list: no example ships; an untracked file never does
            managed = sorted(name for name in files if not name.startswith('examples/'))
            self.assertEqual(rel(make_release.data_files(root)), managed)
            listed = base / 'examples' / make_release.EXAMPLES_LIST
            listed.write_text('# the examples that ship\nyard   # the tutorial\n', encoding='utf-8')
            self.assertNotIn('examples/yard/generator.py', rel(make_release.data_files(root)))     # (the list is untracked)
            git(root, 'add', str(listed))
            self.assertEqual(rel(make_release.data_files(root)), [
                'examples/EXAMPLES.txt', 'examples/yard/generator.py', 'examples/yard/yard_parts.py', *managed])
            # a path that leaves the examples, or names nothing Git tracks, stops the release
            for wrong in ('../skill', 'missing'):
                listed.write_text(wrong + '\n', encoding='utf-8')
                with self.assertRaises(SystemExit):
                    make_release.data_files(root)
        # in this checkout: both skills and the templates, nothing from elsewhere; and both worked examples whole (making
        # a new map, and changing a project the user has), every file Git tracks of each
        data = names_of(make_release.data_files())
        examples = make_release.TOOLS / make_release.EXAMPLES
        listed = [l.split('#', 1)[0].strip() for l in (examples / make_release.EXAMPLES_LIST).read_text(encoding='utf-8').splitlines()]
        self.assertLessEqual({'freight-yard', 'depot-gate'}, set(listed))
        for name in filter(None, listed):
            files = names_of(p for p in make_release.tracked(examples / name) or [])
            self.assertTrue(files, name)
            self.assertLessEqual(files, data, name)
        self.assertIn('mapmaking/skill/SKILL.md', data)
        self.assertLessEqual({'mapmaking/map-review/SKILL.md', 'mapmaking/map-review/agents/openai.yaml',
                              'mapmaking/map-review/references/field-checks.md'}, data)
        self.assertTrue({'mapmaking/templates/%s' % n for n in ('AGENTS.md', 'CLAUDE.md', 'LESSONS.md', 'README.md')} <= data)
        self.assertEqual([n for n in data if not n.startswith(('mapmaking/skill/', 'mapmaking/map-review/',
                                                              'mapmaking/templates/', 'mapmaking/examples/'))], [])

    def test_the_staged_tools_hold_what_ships_and_nothing_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            stage = Path(tmp) / 'stage'
            files = make_release.copy_tools(stage)
            expected = {p.relative_to(make_release.REPO).as_posix() for p in files}
            self.assertEqual(make_release.staged_problems(stage, expected), [])
            for needed in ('mapmaking/mapmaker.py', 'mapmaking/map_generator.py', 'mapmaking/skill/SKILL.md',
                           'mapmaking/map-review/SKILL.md', 'mapmaking/map-review/agents/openai.yaml',
                           'mapmaking/map-review/references/field-checks.md',
                           'mapmaking/templates/AGENTS.md', 'mapmaking/examples/EXAMPLES.txt',
                           'mapmaking/examples/freight-yard/README.md', 'mapmaking/examples/depot-gate/README.md',
                           'mapmaking/examples/depot-gate/changes.json', 'shapes/make.py', 'shapes/fit.py', 'shapes/land.py',
                           'shapes/check.py', 'shapes/kit.py', 'shapes/kit_land.py', 'upk/kismet_links.py',
                           'bake/looks/bands.json', 'bake/looks/walls.json', 'viewer/requirements.txt'):
                self.assertTrue((stage / 'tools' / needed).is_file(), needed)
            # what must never ship, planted: each is named
            planted = {'tools/viewer/stray.py': 'not named by any list here',
                       'tools/mapmaking/skill/shots/check.png': 'shots folder',
                       'tools/mapmaking/templates/.mapmaker/workspace.json': '.mapmaker folder',
                       'tools/bake/looks/URB_Bar.upk': 'game package',
                       'private/plan.md': 'private folder',
                       'tools/mapmaking/maps/yard/base.json': 'maps folder',
                       'tools/viewer/assets/models/crate/model.glb': 'assets folder',
                       'assets/models/crate/asset.json': 'assets folder',
                       'tools/viewer/__pycache__/viewer.cpython-312.pyc': None}
            for rel in planted:
                (stage / rel).parent.mkdir(parents=True, exist_ok=True)
                (stage / rel).write_bytes(b'x')
            problems = make_release.staged_problems(stage, expected)
            for rel, words in planted.items():
                said = [p for p in problems if rel in p]
                if words is None:
                    self.assertEqual(said, [], rel)          # a compiled module is the release's own
                else:
                    self.assertTrue(any(words in p for p in said), (rel, said))
        self.assertIsNone(make_release.refused('tools/viewer/web/prefabs.js'))
        self.assertIsNone(make_release.refused('tools/mapmaking/skill/references/missions.md'))
        self.assertIsNotNone(make_release.refused('tools/upk/x/Lighting_1.tfc'))

    def test_agent_help_reaches_both_workflows(self):
        page = (RELEASE.parent / 'viewer/web/index.html').read_text(encoding='utf-8')
        guide = (RELEASE / 'guide/guide.html').read_text(encoding='utf-8')
        self.assertIn('href="guide.html#agent-maps"', page)
        self.assertIn('<h2 id="agent-maps">', guide)
        agents = guide.split('<h2 id="agent-maps">', 1)[1].split('<h2', 1)[0]
        contents = guide.split('</nav>', 1)[0]
        for slug in ('maps', 'setup', 'first', 'edit', 'prompts', 'review', 'resume'):
            self.assertIn('href="#agent-%s"' % slug, contents)
            self.assertEqual(guide.count('id="agent-%s"' % slug), 1)
        for phrase in ('mapmaker.cmd init', 'mapmaker.cmd doctor', 'freight-yard', 'depot-gate',
                       'mapmaker validate', 'prefab recover', 'open yard --start', 'skill update --apply',
                       'XCOM_MAP_BROWSER', 'Brave', 'WebGL2', 'map-review'):
            self.assertIn(phrase, agents)
        for slug in ('setup', 'first', 'edit', 'prompts', 'review', 'resume'):
            section = agents.split('id="agent-%s"' % slug, 1)[1].split('<h3', 1)[0]
            self.assertIn('<div class="prompt"><p>', section)
        self.assertNotIn('Only four commands reach', guide)
        for phrase in ('game-test', 'separate lab setup', 'href="#play">Play</a>', 'offline'):
            self.assertIn(phrase, agents)

    def test_the_installed_folder_has_an_agents_entry_point(self):
        # an agent given only the installed folder: a short AGENTS.md there, and a CLAUDE.md importing it
        self.assertEqual(make_release.TEMPLATES['AGENTS.md'], 'INSTALLED-AGENTS.md')
        self.assertEqual(make_release.TEMPLATES['CLAUDE.md'], 'INSTALLED-CLAUDE.md')
        self.assertEqual((RELEASE / 'INSTALLED-CLAUDE.md').read_bytes(), b'@AGENTS.md\n')
        data = (RELEASE / 'INSTALLED-AGENTS.md').read_bytes()
        self.assertNotIn(b'\r', data)
        text = data.decode('ascii')
        self.assertLessEqual(len(text.splitlines()), 30, 'the entry point stays a few lines')
        # what the folder is; nothing written inside it; the sibling launcher's init (a named folder, the default one);
        # the workspace's instructions and skill read in the same session, and the work done from there
        for words in ('installed XCOM Map Workshop editor', 'Write nothing inside this folder', 'mapmaker.cmd init "<folder>"',
                      '`mapmaker.cmd init` with no folder', 'XCOM map workspace', 'In this same session, read the workspace\'s `AGENTS.md`',
                      r'.claude\skills\map-making\SKILL.md', r'.agents\skills\map-making\SKILL.md',
                      r'.claude\skills\map-review\SKILL.md', r'.agents\skills\map-review\SKILL.md', 'workspace\'s own `mapmaker.cmd`'):
            self.assertIn(words, text)
        # the default it names is the map maker's own
        sys.path.insert(0, str(make_release.TOOLS))
        import paths
        paths.use('mapmaking', 'viewer')
        import workspace
        self.assertIn('`%s`' % workspace.DEFAULT_NAME, text)
        # the names an agent reads by itself are never this repository's source files' own: no agent working on the
        # editor takes the installed entry point for its instructions
        self.assertFalse((RELEASE / 'AGENTS.md').exists() or (RELEASE / 'CLAUDE.md').exists())
        # the README carries a prompt to copy for an agent opened elsewhere
        readme = (RELEASE / 'GETTING-STARTED.md').read_text(encoding='utf-8')
        self.assertIn('> Read AGENTS.md in my XCOM Map Workshop folder, `<the editor\'s folder>`, and follow it', readme)

    def test_the_developer_instructions_never_ship(self):
        with tempfile.TemporaryDirectory() as tmp:
            stage = Path(tmp) / 'stage'
            files = make_release.copy_tools(stage)
            make_release.stage_templates(stage)
            expected = {p.relative_to(make_release.REPO).as_posix() for p in files}
            self.assertEqual(make_release.staged_problems(stage, expected), [])
            for name in ('AGENTS.md', 'CLAUDE.md'):
                self.assertEqual((stage / name).read_bytes(), (RELEASE / make_release.TEMPLATES[name]).read_bytes())
            # (each CLAUDE.md only imports the AGENTS.md beside it: the AGENTS.md is what differs)
            self.assertNotEqual((stage / 'AGENTS.md').read_bytes(), (make_release.REPO / 'AGENTS.md').read_bytes())
            named = sorted(p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.name.lower() in ('agents.md', 'claude.md'))
            self.assertEqual(named, ['AGENTS.md', 'CLAUDE.md', 'tools/mapmaking/templates/AGENTS.md', 'tools/mapmaking/templates/CLAUDE.md'])
            # the repository's own put at the top, or anywhere else, is named
            (stage / 'AGENTS.md').write_bytes((make_release.REPO / 'AGENTS.md').read_bytes())
            (stage / 'tools' / 'viewer' / 'CLAUDE.md').write_bytes((make_release.REPO / 'CLAUDE.md').read_bytes())
            problems = make_release.staged_problems(stage, expected | {'tools/viewer/CLAUDE.md'})
            self.assertTrue(any(p.startswith('AGENTS.md: not the installed entry point') for p in problems), problems)
            self.assertTrue(any(p.startswith('tools/viewer/CLAUDE.md: instructions for working on the editor') for p in problems), problems)

    def test_the_band_catalogue_ships_as_names_and_numbers(self):
        # the shape tools' band catalogue is the same kind of table as the looks' catalogues the release has shipped:
        # names of the game's pieces and maps, and numbers measured on them; no encoded bytes of a game file
        self.assertIn('bake/looks/bands.json', make_release.EXTRAS)
        sys.path.insert(0, str(make_release.TOOLS))
        import paths
        paths.use('shapes', 'bake', 'viewer', 'upk')
        import bands
        self.assertEqual(bands.CATALOGUE.relative_to(make_release.TOOLS).as_posix(), 'bake/looks/bands.json')
        encoded = re.compile(r'^[A-Za-z0-9+/=]{120,}$')
        for name in ('bands', 'walls', 'slabs', 'ground', 'paint'):
            with self.subTest(catalogue=name):
                self.assertIn('bake/looks/%s.json' % name, make_release.EXTRAS)
                data = json.loads((make_release.TOOLS / 'bake' / 'looks' / ('%s.json' % name)).read_text(encoding='utf-8'))
                leaves = []

                def walk(value):
                    if isinstance(value, dict):
                        for v in value.values(): walk(v)
                    elif isinstance(value, list):
                        for v in value: walk(v)
                    else:
                        leaves.append(value)
                walk(data)
                self.assertTrue(all(v is None or isinstance(v, (str, int, float, bool)) for v in leaves))
                self.assertEqual([v[:40] for v in leaves if isinstance(v, str) and encoded.match(v)], [])
                self.assertEqual([v[:40] for v in leaves if isinstance(v, str) and len(v) > 3000], [])

    def test_the_browser_driver_is_the_releases_own_requirement(self):
        def pins(path):
            out = {}
            for line in path.read_text(encoding='utf-8').splitlines():
                line = line.split('#', 1)[0].strip()
                if line and not line.startswith('-'):
                    name, _, version = line.partition('==')
                    out[name.strip().lower().replace('_', '-')] = version.strip()
            return out
        release = pins(make_release.TOOLS / 'viewer' / 'requirements.txt')
        self.assertEqual(release.get('playwright'), '1.64.1')
        for name in ('greenlet', 'pyee', 'typing-extensions'):
            self.assertRegex(release.get(name) or '', r'^\d+(\.\d+)+$', name)
        self.assertTrue(all(release.values()), release)     # every package pinned exactly
        dev = make_release.TOOLS / 'requirements-dev.txt'
        self.assertIn('-r viewer/requirements.txt', dev.read_text(encoding='utf-8').splitlines())
        self.assertEqual(set(pins(dev)) & set(release), set())      # pinned once, in the release's file

    def test_the_notices_take_the_licences_inside_a_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            info = site / 'driverpkg-1.0.dist-info'
            info.mkdir()
            (info / 'METADATA').write_text('Name: driverpkg\nVersion: 1.0\nLicense: Apache-2.0\n', encoding='utf-8')
            (info / 'LICENSE').write_text('the wheel licence', encoding='utf-8')
            inside = {'driverpkg/driver/LICENSE': 'node licence', 'driverpkg/driver/package/NOTICE': 'notice text',
                      'driverpkg/driver/package/ThirdPartyNotices.txt': 'third parties',
                      'driverpkg/driver/package/lib/bundle.js.LICENSE': 'bundle licence',
                      'driverpkg/driver/package/lib/bundle.js': 'code', 'driverpkg/licence_check.py': 'code',
                      'driverpkg/vendored/COPYING_LIB.txt': 'copying'}
            for rel, text in inside.items():
                (site / rel).parent.mkdir(parents=True, exist_ok=True)
                (site / rel).write_text(text, encoding='utf-8')
            (info / 'RECORD').write_text('\n'.join('%s,sha256=x,1' % r for r in list(inside) + ['driverpkg-1.0.dist-info/LICENSE',
                                                                                              '../../bin/tool.exe']) + '\n', encoding='utf-8')
            self.assertEqual(make_release.nested_licences(site, info), [
                'driverpkg/driver/LICENSE', 'driverpkg/driver/package/NOTICE', 'driverpkg/driver/package/ThirdPartyNotices.txt',
                'driverpkg/driver/package/lib/bundle.js.LICENSE', 'driverpkg/vendored/COPYING_LIB.txt'])
            (title, text), = make_release.package_notices(site)
            self.assertEqual(title, 'driverpkg 1.0 - Apache-2.0 (PyPI)')
            for words in ('the wheel licence', 'node licence', 'notice text', 'third parties', 'bundle licence', 'copying',
                          '[driverpkg/driver/package/ThirdPartyNotices.txt]'):
                self.assertIn(words, text)
            self.assertNotIn('code', text)

    def test_the_notices_find_the_browser_drivers_own_licences(self):
        # on Playwright's own wheel as installed here (tools/viewer/requirements.txt): the driver's Node.js licence and
        # its package's NOTICE and ThirdPartyNotices.txt are inside the package, not in its .dist-info
        try:
            from importlib import metadata
            dist = metadata.distribution('playwright')
        except Exception:   # noqa: BLE001 (not installed)
            self.skipTest('Playwright is not installed here (python -m pip install -r tools/viewer/requirements.txt)')
        site = Path(dist.locate_file(''))
        info = next(site.glob('playwright-%s.dist-info' % dist.version))
        found = make_release.nested_licences(site, info)
        for needed in ('playwright/driver/LICENSE', 'playwright/driver/package/NOTICE',
                       'playwright/driver/package/ThirdPartyNotices.txt', 'playwright/driver/package/LICENSE'):
            self.assertIn(needed, found)

    def test_the_browser_probe_stops_the_release_only_for_what_it_ships(self):
        self.assertIn(make_release.TOOLS / 'mapmaking/browser_choice.py', make_release.modules())
        for name in ('Edge', 'Chrome', 'Brave', 'Chromium', 'Playwright Firefox', 'Playwright WebKit'):
            stop, words = make_release.browser_verdict(dict(ok=True, code='browser', detail=name + ' 140, WebGL2'))
            self.assertFalse(stop)
            self.assertIn(name, words)
        stop, words = make_release.browser_verdict(dict(ok=False, code='no-browser-installed', detail='not found'))
        self.assertFalse(stop)
        self.assertTrue(words.startswith('note: no supported browser'))
        for code in ('no-driver', 'driver-failed', 'browser-choice', 'no-browser', 'no-webgl2', 'page-failed', 'unknown'):
            stop, words = make_release.browser_verdict(dict(ok=False, code=code, detail='reason'))
            self.assertTrue(stop, code)
            self.assertIn('reason', words)
        self.assertEqual(make_release.staged_env({'PYTHONPATH': 'a', 'PythonHome': 'b', 'PATH': 'p', 'ISCC': 'i'}),
                         {'PATH': 'p', 'ISCC': 'i'})


@unittest.skipUnless(sys.platform == 'win32', 'the launcher is a Windows command file')
class MapMakerLauncher(unittest.TestCase):
    """The release's mapmaker.cmd as staged, run by the release's own embeddable Python (the copy make_release.py
    keeps in dist/.downloads), in a folder whose path holds spaces and a letter outside ASCII, with a stand-in
    mapmaker.py that says what it was given."""
    STAND_IN = ('import json, os, sys\n'
                'print(json.dumps(dict(args=sys.argv[1:], cwd=os.getcwd(), exe=sys.executable)))\n'
                'sys.exit(int(sys.argv[1][5:]) if sys.argv[1:] and sys.argv[1].startswith("exit=") else 0)\n')

    def setUp(self):
        embed = make_release.REPO / 'dist' / '.downloads' / make_release.PYTHON_ZIP.rsplit('/', 1)[1]
        if not embed.is_file():
            self.skipTest('no embeddable Python in dist/.downloads (make_release.py downloads it on its first run)')
        self.tmp = tempfile.TemporaryDirectory()
        self.app = Path(self.tmp.name) / 'XCOM Map Workshop \u00e9'
        zipfile.ZipFile(embed).extractall(self.app / 'python')
        (self.app / 'mapmaker.cmd').write_bytes(make_release.template_bytes(RELEASE / 'mapmaker.cmd'))
        (self.app / 'tools' / 'mapmaking').mkdir(parents=True)
        (self.app / 'tools' / 'mapmaking' / 'mapmaker.py').write_text(self.STAND_IN, encoding='utf-8')
        self.caller = Path(self.tmp.name) / 'caller folder \u00fc'
        self.caller.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def run_launcher(self, *args):
        import smoke_release
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith('PYTHON')}
        return subprocess.run(smoke_release.cmd_line(self.app / 'mapmaker.cmd', args), cwd=str(self.caller), env=env,
                              capture_output=True)

    def test_arguments_folder_and_status_pass_through(self):
        done = self.run_launcher('init', str(self.caller / 'a workspace \u00e9'), '--game', 'the game folder', '--json')
        self.assertEqual(done.returncode, 0, done.stderr)
        said = json.loads(done.stdout.decode('ascii'))
        self.assertEqual(said['args'], ['init', str(self.caller / 'a workspace \u00e9'), '--game', 'the game folder', '--json'])
        self.assertEqual(Path(said['cwd']), self.caller)                    # the caller's folder, not the launcher's
        self.assertEqual(Path(said['exe']), self.app / 'python' / 'python.exe')
        for code in (2, 4, 0):
            self.assertEqual(self.run_launcher('exit=%d' % code).returncode, code)

    def test_a_missing_python_is_said_with_status_4(self):
        shutil.rmtree(self.app / 'python')
        done = self.run_launcher('doctor')
        self.assertEqual(done.returncode, 4)
        self.assertIn(b"The editor's Python is missing", done.stderr)
        self.assertEqual(done.stdout, b'')


if __name__ == '__main__': unittest.main()
