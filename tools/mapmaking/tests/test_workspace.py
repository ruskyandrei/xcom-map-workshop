"""A workspace made, found again and updated (workspace.py): what init writes and refuses (the installation above all),
the default folder, a folder an agent client was opened in, an init cut short, the two skill copies equal, an update's
plan for each state a managed file can be in, a hand-changed file kept, an update cut short finished by the next, and
the launcher's text. The doctor's tests are test_workspace_doctor.py's. On a scratch computer; no game install is
read."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest import mock

import mapmaking_fixtures as fx
from command_results import CONFLICT, UNAVAILABLE, USAGE, Stop
import workspace


class Init(fx.Computer):
    def test_corrupt_manifest_has_no_init_loop(self):
        ws = self.workspace()
        ws.manifest_file.write_bytes(b'{')
        with self.assertRaises(Stop) as error:
            ws.load()
        self.assertIn('Restore', error.exception.next)
        self.assertNotIn('mapmaker init', error.exception.next)

    def test_a_new_folder_becomes_a_workspace(self):
        ws = self.workspace()
        manifest = ws.load()
        self.assertEqual(manifest['format'], workspace.FORMAT)
        for name in ('AGENTS.md', 'CLAUDE.md', 'README.md', 'mapmaker.cmd', 'mapmaker.sh', 'LESSONS.md',
                     '.agents/skills/map-making/SKILL.md', '.claude/skills/map-making/SKILL.md'):
            self.assertTrue((ws.root / name).is_file(), name)
        self.assertTrue(ws.maps.is_dir())
        # the lessons are the user's: not among the managed files
        self.assertNotIn('LESSONS.md', manifest['managed'])
        self.assertEqual((ws.root / 'CLAUDE.md').read_text(encoding='utf-8').strip(), '@AGENTS.md')
        # every store of its server is inside the workspace, and the game is the user's editor's
        settings = ws.settings()
        for key in ('cache', 'projects', 'output', 'prefabs', 'imported', 'assets'):
            self.assertTrue(workspace._inside(settings[key], ws.state), key)
        self.assertEqual(settings['game'], self.game.resolve())
        self.assertEqual((settings['assets'], ws.assets.is_dir()), (ws.state / 'assets', True))

    def test_a_workspace_made_before_the_assets_setting_keeps_its_assets_inside(self):
        ws = self.workspace()
        record = json.loads(ws.settings_file.read_text(encoding='utf-8'))
        del record['assets']                    # (as an editor of before the asset library wrote it)
        ws.settings_file.write_text(json.dumps(record), encoding='utf-8', newline='\n')
        shutil.rmtree(ws.assets)
        self.assertEqual(ws.settings()['assets'], ws.state / 'assets')
        self.assertIn('assets', workspace.SETTING_OF)

    def test_both_agents_get_the_same_skill(self):
        ws = self.workspace()
        for homes, source, field in ((workspace.SKILL_HOMES, workspace.SKILL, 'skill'),
                                     (workspace.REVIEW_HOMES, workspace.REVIEW_SKILL, 'reviewSkill')):
            files = workspace.skill_files(source)
            self.assertEqual(ws.load()[field], workspace.skill_version(files))
            for home in homes:
                self.assertEqual(workspace.skill_files(ws.root / home), files, home)
        # nothing of the workspace is a link out of it
        self.assertFalse([p for p in ws.root.rglob('*') if p.is_symlink()])

    def test_init_again_is_harmless(self):
        ws = self.workspace()
        (ws.root / 'LESSONS.md').write_text('mine\n', encoding='utf-8')
        (ws.maps / 'yard').mkdir()
        (ws.maps / 'yard' / 'generator.py').write_text('x = 1\n', encoding='utf-8')
        before = {p.relative_to(ws.root).as_posix(): p.read_bytes() for p in ws.root.rglob('*') if p.is_file()
                  and p.name != 'workspace.json'}
        result = workspace.init(ws.root)
        self.assertEqual(result.outcome(), 'ok')
        after = {p.relative_to(ws.root).as_posix(): p.read_bytes() for p in ws.root.rglob('*') if p.is_file()
                 and p.name != 'workspace.json'}
        self.assertEqual(before, after)

    def test_a_folder_holding_something_else_is_left_alone(self):
        other = self.home / 'other'
        other.mkdir()
        (other / 'notes.txt').write_text('mine', encoding='utf-8')
        with self.assertRaises(Stop) as stop:
            workspace.init(other)
        self.assertEqual(stop.exception.status, CONFLICT)
        self.assertEqual([p.name for p in other.iterdir()], ['notes.txt'])

    def test_a_workspace_stays_clear_of_the_users_stores(self):
        for folder in (self.user / 'projects' / 'ws', self.user / 'builds' / 'deep' / 'ws', self.home):
            with self.assertRaises(Stop) as stop:
                workspace.init(folder)
            self.assertEqual(stop.exception.status, CONFLICT if folder == self.home else USAGE, folder)
        self.assertFalse((self.user / 'projects' / 'ws').exists())
        # ...nor inside the editor's own folder
        with self.assertRaises(Stop) as stop:
            workspace.check_place(fx.REPO / 'tools' / 'mapmaking' / 'scratch-workspace')
        self.assertEqual(stop.exception.status, USAGE)

    def test_no_game_is_said_and_nothing_is_written(self):
        self.user_settings.write_text('{}', encoding='utf-8')
        with self.assertRaises(Stop) as stop:
            workspace.init(self.home / 'ws')
        self.assertEqual((stop.exception.status, stop.exception.code), (UNAVAILABLE, 'no-game'))
        self.assertFalse((self.home / 'ws' / workspace.STATE).exists())
        # --game names it
        workspace.init(self.home / 'ws', game=self.game)
        self.assertEqual(workspace.Workspace(self.home / 'ws').settings()['game'], self.game.resolve())

    def test_a_folder_that_is_not_a_game_is_refused(self):
        with self.assertRaises(Stop) as stop:
            workspace.init(self.home / 'ws', game=self.home / 'user')
        self.assertEqual(stop.exception.code, 'no-game')

    def test_a_newer_workspace_is_not_read(self):
        ws = self.workspace()
        manifest = json.loads(ws.manifest_file.read_text(encoding='utf-8'))
        manifest['format'] = workspace.FORMAT + 1
        ws.manifest_file.write_text(json.dumps(manifest), encoding='utf-8')
        with self.assertRaises(Stop) as stop:
            ws.load()
        self.assertEqual(stop.exception.status, UNAVAILABLE)

    def test_nothing_is_written_inside_the_installation(self):
        # the editor's own folder, a folder in it, a folder holding it, and a workspace that ended up inside it: each
        # refused before anything is read or written, with the default workspace offered instead
        install = self.home / 'Editor é'
        (install / 'tools').mkdir(parents=True)
        made = self.workspace('inside')                 # (a workspace copied into the installation, say)
        before = sorted(p.relative_to(self.home).as_posix() for p in self.home.rglob('*'))
        with mock.patch.object(workspace, 'default_folder', lambda: self.home / 'Docs' / workspace.DEFAULT_NAME):
            for folder in (install, install / 'maps work', install / 'tools' / 'ws', self.home, made.root):
                where = install if folder != made.root else made.root.parent
                with self.assertRaises(Stop) as stop:
                    workspace.init(folder, install=where)
                self.assertEqual((stop.exception.status, stop.exception.code), (USAGE, 'inside-installation'), folder)
                self.assertIn(str(self.home / 'Docs' / workspace.DEFAULT_NAME), stop.exception.next)
        self.assertEqual(sorted(p.relative_to(self.home).as_posix() for p in self.home.rglob('*')), before)
        # the real installation is this checkout: refused the same way
        with self.assertRaises(Stop) as stop:
            workspace.init(fx.REPO / 'agent workspace')
        self.assertEqual(stop.exception.code, 'inside-installation')
        self.assertFalse((fx.REPO / 'agent workspace').exists())

    def test_no_folder_takes_the_default_and_finds_it_again(self):
        default = self.home / 'Documents é' / workspace.DEFAULT_NAME
        with mock.patch.object(workspace, 'default_folder', lambda: default):
            first = workspace.init()
            self.assertEqual((first.target, first.data['found']), (str(default.resolve()), 'new'))
            again = workspace.init()
            self.assertEqual(again.data['found'], 'workspace')
        self.assertTrue(workspace.Workspace(default).exists())
        # the answer names what to read next: the instructions and the skill, which are there
        self.assertTrue(Path(first.data['instructions']).is_file())
        self.assertTrue(all(Path(p).is_file() for p in first.data['skills']))
        self.assertEqual(len(first.data['skills']), 2)
        self.assertEqual(len(first.data['reviewSkills']), 2)
        self.assertTrue(all(Path(p).is_file() for p in first.data['reviewSkills']))
        self.assertIn('AGENTS.md', first.next)
        self.assertIn('SKILL.md', first.next)

    def test_what_an_agent_client_leaves_in_a_folder_keeps_it_empty(self):
        folder = self.home / 'opened here'
        (folder / '.claude').mkdir(parents=True)
        (folder / '.claude' / 'settings.local.json').write_text('{"permissions": {}}', encoding='utf-8')
        (folder / 'desktop.ini').write_text('[.ShellClassInfo]\n', encoding='utf-8')
        result = workspace.init(folder)
        self.assertEqual(result.data['found'], 'empty')
        self.assertEqual((folder / '.claude' / 'settings.local.json').read_text(encoding='utf-8'), '{"permissions": {}}')
        self.assertTrue((folder / '.claude' / 'skills' / 'map-making' / 'SKILL.md').is_file())
        # anything more in it is the user's: left alone
        other = self.home / 'used'
        (other / '.claude' / 'commands').mkdir(parents=True)
        (other / '.claude' / 'commands' / 'mine.md').write_text('mine', encoding='utf-8')
        with self.assertRaises(Stop) as stop:
            workspace.init(other)
        self.assertEqual((stop.exception.status, stop.exception.code), (CONFLICT, 'not-empty'))
        self.assertEqual(sorted(p.name for p in (other / '.claude').iterdir()), ['commands'])

    def test_an_init_cut_short_is_finished_and_nothing_else_is_taken_for_one(self):
        folder = self.home / 'cut short'
        real = workspace.update

        def failing(*args, **kw):
            raise OSError('the disk went away')
        with mock.patch.object(workspace, 'update', failing):
            with self.assertRaises(OSError):
                workspace.init(folder)
        self.assertFalse(workspace.Workspace(folder).exists())
        self.assertEqual(workspace.folder_state(folder), 'unfinished')
        self.assertIs(workspace.update, real)
        result = workspace.init(folder)
        self.assertIn('finished', [f['code'] for f in result.findings])
        self.assertTrue(workspace.Workspace(folder).exists())
        # one with a map in it, or a file of someone else's, is not an init cut short
        for extra in ('maps/yard/generator.py', 'notes.txt'):
            other = self.home / ('other ' + extra.replace('/', ' '))
            (other / workspace.STATE).mkdir(parents=True)
            (other / workspace.STATE / 'settings.json').write_text('{}', encoding='utf-8')
            (other / extra).parent.mkdir(parents=True, exist_ok=True)
            (other / extra).write_text('x', encoding='utf-8')
            self.assertEqual(workspace.folder_state(other), 'other', extra)

    def test_a_maps_key_is_a_safe_folder_name(self):
        self.assertEqual(workspace.check_key('freight-yard_2'), 'freight-yard_2')
        for bad in ('', '..', 'a/b', 'a b', 'x' * 65, 'yard\\x', None):
            with self.assertRaises(Stop):
                workspace.check_key(bad)


class Update(fx.Computer):
    def kit(self):
        """A copy of the skill and templates a test can change, as a newer editor's."""
        kit = self.home / 'kit'
        shutil.copytree(workspace.SKILL, kit / 'skill')
        shutil.copytree(workspace.REVIEW_SKILL, kit / 'map-review')
        shutil.copytree(workspace.TEMPLATES, kit / 'templates')
        return kit

    def update(self, ws, kit, apply=True):
        return workspace.update(ws, apply=apply, skill=kit / 'skill', templates=kit / 'templates', review=kit / 'map-review')

    def test_review_skill_keeps_a_local_edit_and_updates_the_other_copy(self):
        ws, kit = self.workspace(), self.kit()
        old = ws.load()
        mine, other = (home + '/SKILL.md' for home in workspace.REVIEW_HOMES)
        (ws.root / mine).write_bytes(b'local\n')
        (kit / 'map-review' / 'SKILL.md').write_bytes(b'updated\n')
        preview = self.update(ws, kit, apply=False)
        self.assertEqual(preview.data['actions']['conflict'], 1)
        self.assertEqual(preview.data['actions']['update'], 1)
        self.assertFalse((ws.state / 'incoming' / mine).exists())
        self.update(ws, kit)
        self.assertEqual((ws.root / mine).read_bytes(), b'local\n')
        self.assertEqual((ws.state / 'incoming' / mine).read_bytes(), b'updated\n')
        self.assertEqual((ws.root / other).read_bytes(), b'updated\n')
        self.assertEqual(old['skill'], ws.load()['skill'])
        self.assertNotEqual(old['reviewSkill'], ws.load()['reviewSkill'])

    def test_nothing_to_do_when_current(self):
        ws = self.workspace()
        result = workspace.update(ws)
        self.assertEqual(result.summary, 'Nothing to update.')
        self.assertEqual(result.data['actions'], {'current': len(ws.load()['managed'])})

    def test_a_preview_changes_nothing(self):
        ws, kit = self.workspace(), self.kit()
        (kit / 'skill' / 'SKILL.md').write_text('newer\n', encoding='utf-8')
        before = (ws.root / '.claude/skills/map-making/SKILL.md').read_bytes()
        result = self.update(ws, kit, apply=False)
        self.assertEqual(result.data['actions'].get('update'), 2)
        self.assertIn('--apply', result.next)
        self.assertEqual((ws.root / '.claude/skills/map-making/SKILL.md').read_bytes(), before)

    def test_unchanged_files_are_replaced_added_and_removed(self):
        ws, kit = self.workspace(), self.kit()
        (kit / 'skill' / 'SKILL.md').write_text('newer\n', encoding='utf-8')
        (kit / 'skill' / 'references' / 'fresh.md').write_text('a new reference\n', encoding='utf-8')
        self.update(ws, kit)
        for home in workspace.SKILL_HOMES:
            self.assertEqual((ws.root / home / 'SKILL.md').read_text(encoding='utf-8'), 'newer\n')
            self.assertTrue((ws.root / home / 'references' / 'fresh.md').is_file())
        # the reference leaves the editor: it leaves the workspace too, while it is as the editor wrote it
        (kit / 'skill' / 'references' / 'fresh.md').unlink()
        result = self.update(ws, kit)
        self.assertEqual(result.data['actions'].get('remove'), 2)
        for home in workspace.SKILL_HOMES:
            self.assertFalse((ws.root / home / 'references' / 'fresh.md').exists())
        self.assertEqual(self.update(ws, kit).summary, 'Up to date.')

    def test_a_file_changed_by_hand_is_kept(self):
        ws, kit = self.workspace(), self.kit()
        mine = ws.root / 'AGENTS.md'
        mine.write_text('my own instructions\n', encoding='utf-8')
        # nothing new from the editor: kept, with no conflict
        self.assertEqual(self.update(ws, kit).data['actions'].get('kept'), 1)
        (kit / 'templates' / 'AGENTS.md').write_text('the editor\'s newer instructions\n', encoding='utf-8')
        result = self.update(ws, kit)
        self.assertEqual(result.data['actions'].get('conflict'), 1)
        self.assertEqual(result.count('warning'), 1)
        self.assertEqual(mine.read_text(encoding='utf-8'), 'my own instructions\n')
        self.assertEqual((ws.state / 'incoming' / 'AGENTS.md').read_text(encoding='utf-8'), 'the editor\'s newer instructions\n')
        # and it stays a conflict on the next run: the record still says what the editor last wrote
        self.assertEqual(self.update(ws, kit).data['actions'].get('conflict'), 1)

    def test_a_deleted_managed_file_is_put_back(self):
        ws, kit = self.workspace(), self.kit()
        missing = ['.agents/skills/map-making/SKILL.md', '.claude/skills/map-review/references/field-checks.md']
        for name in missing:
            (ws.root / name).unlink()
        result = self.update(ws, kit)
        self.assertEqual(result.data['actions'].get('restore'), len(missing))
        for name in missing:
            self.assertTrue((ws.root / name).is_file())

    def test_lessons_and_maps_are_never_touched(self):
        ws, kit = self.workspace(), self.kit()
        (ws.root / 'LESSONS.md').write_text('what my maps taught\n', encoding='utf-8')
        (ws.maps / 'yard').mkdir()
        (ws.maps / 'yard' / 'generator.py').write_text('x = 1\n', encoding='utf-8')
        (kit / 'templates' / 'LESSONS.md').write_text('a newer starting text\n', encoding='utf-8')
        (kit / 'skill' / 'SKILL.md').write_text('newer\n', encoding='utf-8')
        self.update(ws, kit)
        self.assertEqual((ws.root / 'LESSONS.md').read_text(encoding='utf-8'), 'what my maps taught\n')
        self.assertEqual((ws.maps / 'yard' / 'generator.py').read_text(encoding='utf-8'), 'x = 1\n')

    def test_an_update_cut_short_is_finished_by_the_next(self):
        ws, kit = self.workspace(), self.kit()
        (kit / 'skill' / 'SKILL.md').write_text('newer\n', encoding='utf-8')
        (kit / 'templates' / 'README.md').write_text('newer readme\n', encoding='utf-8')
        real, moved = workspace.atomic_files.replace, []

        def failing(temp, path):
            if len(moved) == 1: raise OSError('the disk went away')
            moved.append(path)
            real(temp, path)
        workspace.atomic_files.replace = failing
        try:
            with self.assertRaises(OSError):
                self.update(ws, kit)
        finally:
            workspace.atomic_files.replace = real
        self.assertEqual(len(moved), 1)
        # one file is the new one, the record still the old: the next run sees it as current and does the rest
        result = self.update(ws, kit)
        self.assertEqual(result.outcome(), 'ok')
        self.assertEqual((ws.root / 'README.md').read_text(encoding='utf-8'), 'newer readme\n')
        for home in workspace.SKILL_HOMES:
            self.assertEqual((ws.root / home / 'SKILL.md').read_text(encoding='utf-8'), 'newer\n')
        self.assertEqual(self.update(ws, kit).summary, 'Up to date.')
        self.assertFalse((ws.state / 'staged').exists())


class Examples(fx.Computer):
    """The worked examples a workspace gets: what the examples folder's EXAMPLES.txt lists, copied by init and kept
    by skill update as its other managed files; and the shipped example itself, a generator that runs."""

    def examples(self, listed, files):
        folder = self.home / 'examples'
        for name, text in files.items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_text(text, encoding='utf-8', newline='\n')
        (folder / 'EXAMPLES.txt').write_text(listed, encoding='utf-8', newline='\n')
        return folder

    def test_init_copies_what_the_list_names_and_update_keeps_it(self):
        from unittest import mock
        folder = self.examples('# made up\nyard   # a folder\nnotes.md\n',
                              {'yard/yard.py': 'def generate(ctx):\n    pass\n', 'yard/README.md': '# Yard\n', 'notes.md': 'notes\n',
                               'unlisted/other.py': 'x = 1\n', 'yard/__pycache__/yard.cpython-312.pyc': 'compiled'})
        with mock.patch.object(workspace, 'EXAMPLES', folder):
            ws = self.workspace()
            got = sorted(p.relative_to(ws.root / 'examples').as_posix() for p in (ws.root / 'examples').rglob('*') if p.is_file())
            self.assertEqual(got, ['notes.md', 'yard/README.md', 'yard/yard.py'])
            self.assertIn('examples/yard/yard.py', ws.load()['managed'])
            # a newer editor's example replaces it; one it no longer lists leaves; one changed by hand is kept
            (folder / 'yard' / 'yard.py').write_text('def generate(ctx):\n    ctx.doc\n', encoding='utf-8', newline='\n')
            (folder / 'EXAMPLES.txt').write_text('yard\n', encoding='utf-8', newline='\n')
            (ws.root / 'examples' / 'yard' / 'README.md').write_text('# My yard\n', encoding='utf-8')
            (folder / 'yard' / 'README.md').write_text('# Yard, newer\n', encoding='utf-8', newline='\n')
            result = workspace.update(ws, apply=True)
            self.assertEqual((ws.root / 'examples' / 'yard' / 'yard.py').read_text(encoding='utf-8'), 'def generate(ctx):\n    ctx.doc\n')
            self.assertFalse((ws.root / 'examples' / 'notes.md').exists())
            self.assertEqual((ws.root / 'examples' / 'yard' / 'README.md').read_text(encoding='utf-8'), '# My yard\n')
            self.assertIn('changed-by-hand', [f['code'] for f in result.findings])

    def test_a_listed_path_missing_or_outside_is_refused(self):
        for listed in ('gone\n', '../outside\n', '..\n'):
            folder = self.examples(listed, {'yard/yard.py': 'x = 1\n'})
            (self.home / 'outside').mkdir(exist_ok=True)
            with self.assertRaises(Stop) as stop:
                workspace.example_files(folder)
            self.assertEqual(stop.exception.status, UNAVAILABLE, listed)
        self.assertEqual(workspace.example_files(self.home / 'nowhere'), {})       # (no list: no examples)

    def test_the_shipped_example_compiles_and_its_kit_is_beside_it(self):
        import ast
        import importlib.util
        import sys
        files = workspace.example_files()
        sources = {name: data for name, data in files.items() if name.endswith('.py')}
        self.assertTrue(sources)
        for name, data in sources.items():
            compile(data, name, 'exec')                    # (a SyntaxError fails the test)
        tree = ast.parse(files['freight-yard/freight_yard.py'])
        generate = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'generate']
        self.assertEqual([a.arg for a in generate[0].args.args], ['ctx'])
        # copied as a workspace has it, the generator imports its kit lying beside it
        copy = self.home / 'example'
        for name, data in files.items():
            (copy / name).parent.mkdir(parents=True, exist_ok=True)
            (copy / name).write_bytes(data)
        saved = list(sys.path)
        sys.path.insert(0, str(copy / 'freight-yard'))
        try:
            spec = importlib.util.spec_from_file_location('freight_yard_example', copy / 'freight-yard' / 'freight_yard.py')
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            self.assertTrue(callable(module.generate))
            self.assertTrue(Path(sys.modules['freight_yard_kit'].__file__).resolve().is_relative_to((copy / 'freight-yard').resolve()))
        finally:
            sys.path[:] = saved
            sys.modules.pop('freight_yard_kit', None)


class Launcher(unittest.TestCase):
    def test_bash_preserves_quoted_arguments_in_a_workspace_with_spaces(self):
        import tempfile
        if sys.platform == 'win32':
            git = shutil.which('git')
            bash = Path(git).parents[1] / 'bin' / 'bash.exe' if git else None
        else:
            bash = shutil.which('bash')
        if not bash or not Path(bash).is_file():
            self.skipTest('requires Git Bash on Windows or bash elsewhere')
        with tempfile.TemporaryDirectory(prefix="map maker's ") as folder:
            root = Path(folder).resolve()
            script = root / "editor's helper.py"
            script.write_text('import json, os, sys\nprint(json.dumps([os.getcwd(), *sys.argv[1:]]))\nsys.exit(3)\n',
                              encoding='utf-8')
            files = workspace.managed_files(workspace.launcher_command(script=script))
            launcher = root / 'mapmaker.sh'
            launcher.write_bytes(files['mapmaker.sh'])
            self.assertNotIn(b'\r', files['mapmaker.sh'])
            elsewhere = root / 'another folder'
            elsewhere.mkdir()
            ran = subprocess.run([str(bash), '--noprofile', '--norc', '../mapmaker.sh', 'new', 'URB_Bar',
                                  'Named walls', '--key', 'named', '$(echo quoted)', ''], cwd=elsewhere,
                                 capture_output=True, text=True, timeout=30)
            self.assertEqual(ran.returncode, 3, ran.stderr)
            cwd, option, target, *args = json.loads(ran.stdout)
            self.assertEqual((Path(cwd), option, Path(target)), (elsewhere, '--workspace', root))
            self.assertEqual(args, ['new', 'URB_Bar', 'Named walls', '--key', 'named', '$(echo quoted)', ''])

    def test_it_passes_folder_arguments_and_status(self):
        text = workspace.launcher_text(dict(python=r'C:\Program Files\Editor\python\python.exe',
                                            script=r'C:\Program Files\Editor\tools\mapmaking\mapmaker.py'))
        self.assertTrue(text.isascii())
        self.assertNotIn('\n', text.replace('\r\n', ''))
        self.assertIn(r'"C:\Program Files\Editor\python\python.exe" -B "C:\Program Files\Editor\tools\mapmaking\mapmaker.py" '
                      '--workspace "%~dp0." %*', text)
        self.assertIn('exit /b %ERRORLEVEL%', text)
        self.assertNotIn('cd ', text)       # the caller's folder stays the caller's

    def test_a_path_outside_ascii_runs_under_utf8_and_puts_the_code_page_back(self):
        text = workspace.launcher_text(dict(python='C:\\Users\\\u0410\u043d\u0434\u0440\u0435\u0439\\python.exe', script='C:\\Program Files\\Editor\\mapmaker.py'))
        self.assertIn('chcp 65001 >nul', text)
        self.assertIn('chcp %MAPMAKER_CP% >nul', text)
        self.assertIn('exit /b %MAPMAKER_RC%', text)
        text.encode('utf-8')


if __name__ == '__main__':
    unittest.main()
