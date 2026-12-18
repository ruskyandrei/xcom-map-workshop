"""made_store.py: what made shapes' numbers come to, kept on disk between processes (the made shapes' store)."""
import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import fixtures  # noqa: E402,F401
import made_shell  # noqa: E402
import made_store  # noqa: E402

BAKE = HERE.parent
SKIN = dict(look=dict(mesh='Pkg.Meshes.Donor', material='Pkg.Materials.Hull'), map=dict(mode='run', repeat=[256, 128]))
# forty runs lit at a texel a unit: seven meshes by what one lightmap holds (test_made_shell.Cuts' LIT)
LIT = dict(skins=[SKIN], light=dict(density=1.0),
           parts=[dict(kind='sweep', path=dict(closed=False, points=[[400 * k, 0, 0] for k in range(40)]),
                       profile=dict(closed=False, points=[[60, 0], [60, 80], [-60, 80], [-60, 0]]))])
# a vault over an L with a plate beside it: one mesh, its collision of both
VAULT = dict(skins=[SKIN], parts=[
    dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [480, 0, 0], [480, 480, 0]]),
         profile=dict(closed=False, points=[[200, 0], [200, 150, dict(arc=0.41421356)], [-200, 150], [-200, 0]]),
         ends=['flat', 'flat']),
    dict(kind='plate', outline=[[0, 0], [300, 0, dict(arc=0.3)], [300, 200], [0, 200]],
         holes=[[[100, 50], [150, 50], [150, 100], [100, 100]]], z0=0, z1=16, at=[0, 600, 0], turn=[0, 30, 0])])


def forget():
    """Nothing kept in this process's memory: what is asked for next comes from the store or is made."""
    made_shell._MADE.clear()
    made_shell._FACTS.clear()


class Counted:
    """made_shell's makers (faces_of, solids, groups) counted while the block runs."""

    def __enter__(self):
        self.calls = dict(faces_of=0, solids=0, groups=0)
        self.real = {name: getattr(made_shell, name) for name in self.calls}

        def counted(name):
            def call(*a, **k):
                self.calls[name] += 1
                return self.real[name](*a, **k)
            return call
        for name in self.calls:
            setattr(made_shell, name, counted(name))
        return self.calls

    def __exit__(self, *exc):
        for name, real in self.real.items():
            setattr(made_shell, name, real)


def everything(numbers):
    """What the Build and the page ask of a shape: its meshes' count, each copy's box, the whole's, each mesh."""
    n = made_shell.cut_count(numbers)
    cuts = [dict(numbers, cut=[k, n]) for k in range(n)] if n > 1 else [numbers]
    return dict(n=n, boxes=[made_shell.local_box(c) for c in cuts], whole=made_shell.local_box(numbers),
                meshes=[made_shell.build(c) for c in cuts], all=made_shell.build_all(numbers))


class Store(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name) / 'made-shapes'
        environ = mock.patch.dict(os.environ, {made_store.ENV: str(self.folder)})
        environ.start()
        self.addCleanup(environ.stop)
        forget()
        self.addCleanup(forget)

    def entries(self):
        return sorted(p.name.rpartition('.')[2] for p in self.folder.iterdir()) if self.folder.exists() else []

    def test_what_is_read_back_is_what_making_gives(self):
        for numbers in (dict(LIT, tolerance=1.15), dict(VAULT, tolerance=1.15)):
            with mock.patch.dict(os.environ, clear=False) as env:
                env.pop(made_store.ENV)
                made = everything(numbers)              # (made in memory alone, as before the store)
            forget()
            first = everything(numbers)                 # (made, and kept on disk)
            self.assertEqual(first, made)
            forget()
            with Counted() as calls:
                again = everything(numbers)             # (read from the disk: nothing made)
            self.assertEqual(calls, dict(faces_of=0, solids=0, groups=0))
            self.assertEqual(again, made)
            # the faces themselves, to the type: tuples, floats and bytes as made
            faces = made_shell.faces_of(numbers)
            held = made_shell._made(made_shell._whole(numbers))[0]
            self.assertEqual((held.polys, held.charts), (faces.polys, faces.charts))
            self.assertEqual(repr(held.polys), repr(faces.polys))
        self.assertEqual(self.entries(), ['faces', 'faces', 'facts', 'facts', 'solids', 'solids'])

    def test_the_compile_reads_the_facts_alone(self):
        numbers = dict(LIT, tolerance=1.25)
        n = made_shell.cut_count(numbers)
        boxes = [made_shell.local_box(dict(numbers, cut=[k, n])) for k in range(n)]
        forget()
        with Counted() as calls, mock.patch.object(made_store, 'read', wraps=made_store.read) as reads:
            self.assertEqual(made_shell.cut_count(numbers), n)
            self.assertEqual([made_shell.local_box(dict(numbers, cut=[k, n])) for k in range(n)], boxes)
        self.assertEqual(calls, dict(faces_of=0, solids=0, groups=0))
        self.assertEqual([c.args[0] for c in reads.call_args_list], ['facts'])

    def test_other_numbers_or_other_code_miss(self):
        numbers = dict(LIT, tolerance=1.3)
        made_shell.cut_count(numbers)
        forget()
        with Counted() as calls:
            made_shell.cut_count(dict(numbers, tolerance=1.31))
        self.assertEqual(calls['faces_of'], 1)
        # a source file changed by one character: another digest, so another entry
        work = Path(self.tmp.name) / 'code'
        for name in made_store.SOURCES:
            (work / name).parent.mkdir(parents=True, exist_ok=True)
            (work / name).write_bytes((BAKE / name).read_bytes())
        before = made_store.code_digest(work)
        self.assertEqual(before, made_store.code_digest())
        text = (work / 'hulls.py').read_bytes()
        (work / 'hulls.py').write_bytes(text.replace(b'#', b' ', 1))
        made_store._DIGEST.clear()
        self.assertNotEqual(made_store.code_digest(work), before)
        made_store._DIGEST.clear()
        # an entry of other code is not served
        forget()
        with mock.patch.object(made_store, 'code_digest', return_value=b'another code' * 3), Counted() as calls:
            made_shell.cut_count(numbers)
        self.assertEqual(calls['faces_of'], 1)

    def test_a_cut_off_or_damaged_entry_is_made_again_and_written_over(self):
        numbers = dict(VAULT, tolerance=1.4)
        made = everything(numbers)
        files = {p.name.rpartition('.')[2]: p for p in self.folder.iterdir()}
        files['facts'].write_bytes(files['facts'].read_bytes()[:-3])
        data = bytearray(files['faces'].read_bytes())
        data[-10] ^= 0xFF
        files['faces'].write_bytes(bytes(data))
        files['solids'].write_bytes(b'')
        forget()
        with Counted() as calls:
            self.assertEqual(everything(numbers), made)
        self.assertEqual((calls['faces_of'], calls['solids']), (1, 1))
        forget()                # (each written over whole: read back, nothing made)
        with Counted() as calls:
            self.assertEqual(everything(numbers), made)
        self.assertEqual(calls, dict(faces_of=0, solids=0, groups=0))

    def test_an_entry_is_its_kind_and_name_whole(self):
        name = made_store.entry_name('{"a":1}')
        data = made_store.encode('faces', name, ([(1.0, -0.0)], {(0, 1): [1, 2.5, 1.0]}, None))
        self.assertEqual(made_store.decode('faces', name, data), ([(1.0, -0.0)], {(0, 1): [1, 2.5, 1.0]}, None))
        self.assertIsNone(made_store.decode('solids', name, data))
        self.assertIsNone(made_store.decode('faces', made_store.entry_name('{"a":2}'), data))
        for cut in (0, 10, made_store.HEADER.size, len(data) - 1):
            self.assertIsNone(made_store.decode('faces', name, data[:cut]))

    def test_an_unwritable_store_still_shares_new_shapes_inside_a_build(self):
        from unittest.mock import patch
        work = self.folder.parent / 'work'
        self.folder.write_bytes(b'a file, not a folder')
        with patch.dict(os.environ, {made_store.ENV: str(self.folder), made_store.WORK_ENV: str(work)}):
            made_store.write('facts', 'one', [1, 2])
            self.assertEqual(made_store.read('facts', 'one'), [1, 2])
            self.assertIsNone(made_store.read('facts', 'two'))
            self.assertEqual(len(list(work.glob('*.facts'))), 1)

    def test_the_cap_lets_the_entries_read_longest_ago_go(self):
        self.folder.mkdir()
        name = [made_store.entry_name(str(k)) for k in range(8)]
        for k in range(8):
            path = self.folder / ('%s.faces' % name[k].hex())
            path.write_bytes(made_store.encode('faces', name[k], bytes(1000)))
            os.utime(path, (1000 + k, 1000 + k))
        (self.folder / 'left.faces.1.2.tmp').write_bytes(b'x')
        os.utime(self.folder / 'left.faces.1.2.tmp', (1000, 1000))
        os.utime(self.folder / ('%s.faces' % name[0].hex()), (5000, 5000))      # (read last)
        size = (self.folder / ('%s.faces' % name[1].hex())).stat().st_size
        made_store.prune(self.folder, cap=size * 6)
        left = sorted(p.name for p in self.folder.iterdir())
        self.assertEqual(left, sorted('%s.faces' % name[k].hex() for k in (0, 5, 6, 7)))
        made_store.prune(self.folder, cap=size * 6)
        self.assertEqual(len(list(self.folder.iterdir())), 4)
        # a read is a use: the entry read is kept over the others
        with mock.patch.object(made_store, 'entry_name', lambda numbers: name[int(numbers)]):
            self.assertEqual(made_store.read('faces', '5'), bytes(1000))
        self.assertGreater((self.folder / ('%s.faces' % name[5].hex())).stat().st_mtime, 5000)
        # and a write holds the folder to the cap
        with mock.patch.object(made_store, 'entry_name', lambda numbers: name[int(numbers)]):
            made_store.write('faces', '1', bytes(1000), cap=size * 4)
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), sorted('%s.faces' % name[k].hex() for k in (1, 5, 0)))

    def test_no_folder_set_keeps_nothing_on_disk(self):
        with mock.patch.dict(os.environ) as env, mock.patch.object(made_store, '_path', side_effect=AssertionError('on disk')):
            env.pop(made_store.ENV)
            self.assertIsNone(made_store.folder())
            self.assertIsNone(made_store.read('faces', '{}'))
            made_store.write('faces', '{}', [1])
            numbers = dict(LIT, tolerance=1.45)
            with Counted() as calls:
                made_shell.local_box(numbers)
            self.assertEqual(calls['groups'], 0)    # (in memory alone, nothing is worked out ahead)
            self.assertEqual(everything(numbers)['n'], 7)
        self.assertFalse(self.folder.exists())

    def test_two_writers_and_a_reader_at_once(self):
        value = ([(float(k), 0.5, -1.0) for k in range(20000)], {}, [[0, 1]])
        stop, errors, seen = threading.Event(), [], []

        def writer():
            try:
                for _ in range(15):
                    made_store.write('faces', '{"w":1}', value)
            except Exception as error:          # (none expected: a refused replace is passed over)
                errors.append(error)

        def reader():
            while not stop.is_set():
                got = made_store.read('faces', '{"w":1}')
                if got is not None:
                    seen.append(got == value)
        threads = [threading.Thread(target=writer) for _ in range(2)] + [threading.Thread(target=reader)]
        for t in threads:
            t.start()
        for t in threads[:2]:
            t.join()
        stop.set()
        threads[2].join()
        self.assertEqual(errors, [])
        self.assertTrue(seen and all(seen))
        self.assertEqual(made_store.read('faces', '{"w":1}'), value)
        self.assertEqual([p.name for p in self.folder.iterdir() if p.name.endswith('.tmp')], [])
        # and two processes making the same shape at once
        code = ('import sys; sys.path.insert(0, %r); import made_shell, json; '
                'print(made_shell.cut_count(json.loads(sys.argv[1])))' % str(BAKE))
        numbers = json.dumps(dict(LIT, tolerance=1.55))
        procs = [subprocess.Popen([sys.executable, '-B', '-c', code, numbers], stdout=subprocess.PIPE, text=True)
                 for _ in range(2)]
        self.assertEqual([p.communicate(timeout=120)[0].strip() for p in procs], ['7', '7'])
        forget()
        with Counted() as calls:
            self.assertEqual(made_shell.cut_count(json.loads(numbers)), 7)
        self.assertEqual(calls['faces_of'], 0)


def local_imports(name, local):
    """The modules of tools/bake that module `name` (a file name) names in an import anywhere in it: at its top or
    inside a function, which a fresh process's import does not run."""
    named = set()
    for node in ast.walk(ast.parse((BAKE / name).read_text(encoding='utf-8'))):
        if isinstance(node, ast.Import):
            named |= {a.name.split('.')[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            named.add(node.module.split('.')[0])
    return {n + '.py' for n in named & local}


class Sources(unittest.TestCase):
    def test_every_file_that_decides_a_shape_is_in_the_digest(self):
        # every module made_shell imports, whole (in a fresh process: one file a line, so a folder with a space in
        # its name is one path), and every module any of them names in an import, inside a function too, at any depth
        code = ('import sys, os; sys.path.insert(0, %r); before = set(sys.modules); import made_shell; '
                'print("\\n".join(sorted(m.__file__ for n, m in sys.modules.items() if n not in before '
                'and getattr(m, "__file__", None))))' % str(BAKE))
        out = subprocess.run([sys.executable, '-B', '-c', code], capture_output=True, text=True, check=True).stdout
        modules = {Path(f).resolve() for f in out.splitlines() if f.strip()}
        loaded = {f.name for f in modules if f.parent == BAKE}
        self.assertIn('made_shell.py', loaded, 'the fresh process\'s modules were not read: %r' % out[:200])
        self.assertFalse({f.name for f in modules if f.parent.parent == BAKE.parent and f.parent != BAKE},
                         'made_shell imports modules of other tool folders')
        local = {p.stem for p in BAKE.glob('*.py')}
        mine, todo = set(), ['made_shell.py']
        while todo:
            name = todo.pop()
            if name in mine:
                continue
            mine.add(name)
            todo.extend(local_imports(name, local) - mine)
        self.assertEqual(sorted(loaded - mine), [], 'modules a fresh import loads that no import names')
        for name in sorted(mine):
            # the data files they read
            for data in re.findall(r"'([\w/]+\.json)'", (BAKE / name).read_text(encoding='utf-8')):
                hits = [p for p in BAKE.rglob(Path(data).name)]
                self.assertTrue(any(str(p.relative_to(BAKE)).replace('\\', '/') in made_store.SOURCES for p in hits),
                                '%s reads %s' % (name, data))
        self.assertEqual(sorted(mine - set(made_store.SOURCES)), [])
        self.assertTrue(all((BAKE / name).is_file() for name in made_store.SOURCES))
        self.assertIn('made_store.py', made_store.SOURCES)

    def test_the_import_closure_reads_imports_inside_functions(self):
        # (the check above once split the process's output on spaces, and in a folder with a space in its name
        # checked nothing: here a module named only inside a function is found)
        local = {p.stem for p in BAKE.glob('*.py')}
        self.assertIn('gen_mesh.py', local_imports('made_shell.py', local))     # (made_shell.build's own import)

    def test_the_digest_holds_the_python_and_the_format(self):
        made_store._DIGEST.clear()
        try:
            first = made_store.code_digest()
            made_store._DIGEST.clear()
            with mock.patch.object(made_store, 'FORMAT', made_store.FORMAT + 1):
                self.assertNotEqual(made_store.code_digest(), first)
            made_store._DIGEST.clear()
            with mock.patch.object(made_store.sys, 'version', sys.version + ' other'):
                self.assertNotEqual(made_store.code_digest(), first)
        finally:
            made_store._DIGEST.clear()


if __name__ == '__main__':
    unittest.main()
