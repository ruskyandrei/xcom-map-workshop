"""The whole shell keeps its chart through native lowering."""
import copy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
import compiler  # noqa: E402
from editor_fixtures import refused  # noqa: E402
import made_shell  # noqa: E402
from test_compiler_paint import painted, compile_patches  # noqa: E402


class CompileShellPaint(unittest.TestCase):
    def test_whole_boundary(self):
        piece = painted()
        look = piece['generated']['ground']['look']
        part = dict(kind='plate', outline=[[0, 0], [384, 0], [384, 384], [0, 384]], z0=-8, z1=32)
        skin = dict(look=look, map=dict(mode='flat', repeat=192), colour='0000ff00')
        piece['generated'] = dict(kind='shell', version=1, shell=dict(role='ground', skins=[skin], parts=[part]))
        piece['surfacePaint']['surfaces'][0]['chart'] = 'part:0:skin:0:top'
        before = copy.deepcopy(piece)
        spec, report = compile_patches([piece], version=26)
        self.assertTrue(report['ok'], refused(report))
        self.assertEqual(before, piece)
        _, native = compiler.native_split(compiler.stream_only(spec))
        copy_one, = native['copies']
        n = copy_one['generated']['shell']
        self.assertEqual(n['surfacePaint'], piece['surfacePaint'])
        colors = made_shell.build(n)['mesh']['lods'][0]['colours']
        self.assertTrue(any(c[2] == 0 for c in colors))
