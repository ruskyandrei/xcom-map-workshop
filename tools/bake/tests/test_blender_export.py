"""The script an artist runs inside Blender (tools/blender/export_for_workshop.py; the asset library plan, 6.8), tested
without Blender: loaded with a stand-in `bpy`, its options, its collision helpers' names (the reader's own rule), its
reading of a material's inputs for procedural nodes and the exporter's settings; nothing the editor ships imports it,
and the release ships it with its guide page."""
import importlib.util
import re
import sys
import types
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
import model_file  # noqa: E402

SCRIPT = TOOLS / 'blender' / 'export_for_workshop.py'


def load(with_bpy=True):
    """The script as a module, with a stand-in bpy in sys.modules (its `app`, `context`, `data`, `ops` empty)."""
    saved = sys.modules.get('bpy')
    if with_bpy:
        sys.modules['bpy'] = types.SimpleNamespace(app=types.SimpleNamespace(background=True), context=None, data=None,
                                                   ops=None)
    else:
        sys.modules.pop('bpy', None)
    try:
        spec = importlib.util.spec_from_file_location('export_for_workshop_under_test', SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        if saved is not None:
            sys.modules['bpy'] = saved
        else:
            sys.modules.pop('bpy', None)


class Helpers(unittest.TestCase):
    def setUp(self):
        self.s = load()

    def test_its_options(self):
        o = self.s.options(['blender', 'x.blend', '--python', 'e.py', '--', '--out', 'C.glb', '--lightmap-uv', '--force'])
        self.assertEqual(o, dict(out='C.glb', lightmap_uv=True, rest_pose=False, force=True))
        self.assertEqual(self.s.options(['blender'])['out'], None)
        for bad in (['--', '--colour'], ['--', '--out', 'model.gltf']):
            with self.assertRaises(ValueError):
                self.s.options(bad)
        self.assertTrue(self.s.default_out('scenes/crate.blend').endswith('crate.glb'))

    def test_collision_helpers_are_named_by_the_readers_own_rule(self):
        self.assertEqual(self.s.HELPER.pattern, model_file.HELPER.pattern)
        self.assertEqual(self.s.helper_of('UBX_Crate_01'), ('box', 'Crate'))
        self.assertEqual(self.s.helper_of('ucx_Lid.001'), ('hull', 'Lid'))
        self.assertIsNone(self.s.helper_of('Crate'))
        parts, helpers, unmatched = self.s.sort_objects(['Crate', 'Lid.001', 'UBX_Crate_01', 'UCX_Lid_01', 'UCX_Door_01'])
        self.assertEqual((parts, sorted(helpers), unmatched), (['Crate', 'Lid.001'], ['UBX_Crate_01', 'UCX_Door_01',
                                                                                     'UCX_Lid_01'], ['UCX_Door_01']))

    def test_a_material_fed_by_anything_but_pictures_is_procedural(self):
        baked = [('Base Color', ['TEX_IMAGE', 'MAPPING', 'TEX_COORD']), ('Normal', ['NORMAL_MAP', 'TEX_IMAGE']),
                 ('Roughness', ['SEPARATE_COLOR', 'TEX_IMAGE'])]
        self.assertEqual(self.s.procedural_inputs(baked), [])
        noisy = baked + [('Base Color', ['MIX', 'TEX_NOISE', 'TEX_IMAGE']), ('Emission Color', ['TEX_GRADIENT'])]
        self.assertEqual(self.s.procedural_inputs(noisy), ['Base Color', 'Emission Color'])
        self.assertEqual(self.s.procedural_inputs([('Subsurface Weight', ['TEX_NOISE'])]), [])     # (not drawn: no matter)

    def test_the_exporters_settings(self):
        got = self.s.export_settings('out.glb')
        for key, value in (('export_format', 'GLB'), ('use_selection', True), ('export_apply', True), ('export_yup', True),
                           ('export_tangents', True), ('export_skins', False), ('export_morph', False),
                           ('export_animations', False)):
            self.assertEqual(got[key], value, key)
        self.assertEqual(sorted(self.s.export_settings('x.glb', {'filepath', 'export_format'})), ['export_format', 'filepath'])

    def test_outside_blender_it_says_where_to_run_it(self):
        bare = load(with_bpy=False)
        self.assertIsNone(bare.bpy)
        with self.assertRaises(SystemExit) as stopped:
            bare.main([])
        self.assertIn('inside Blender', str(stopped.exception))


class Shipping(unittest.TestCase):
    def test_nothing_of_ours_imports_it_and_the_release_ships_it_with_its_guide(self):
        importer = re.compile(r'^\s*(?:import|from)\s+export_for_workshop\b', re.MULTILINE)
        for path in TOOLS.rglob('*.py'):
            if path == SCRIPT or 'tests' in path.parts:
                continue
            self.assertIsNone(importer.search(path.read_text(encoding='utf-8', errors='replace')), path)
        sys.path.insert(0, str(TOOLS / 'release'))
        import make_release
        self.assertIn('blender/export_for_workshop.py', make_release.EXTRAS)
        self.assertEqual(make_release.TEMPLATES['Models from Blender.md'], 'BLENDER-EXPORT.md')
        guide = (TOOLS / 'release' / 'BLENDER-EXPORT.md').read_text(encoding='utf-8')
        self.assertIn('export_for_workshop.py', guide)
        self.assertIn('Bake procedural materials', guide)


if __name__ == '__main__':
    unittest.main()
