"""The script an artist runs inside Blender (tools/blender/export_for_workshop.py; the asset library plan, 6.8), tested
without Blender: loaded with a stand-in `bpy`, its options, its collision helpers' names (the reader's own rule), its
reading of a material's inputs, the exporter's settings and the original scene after a successful or failed export.
Nothing the editor ships imports it, and the release ships it with its guide page."""
import importlib.util
import re
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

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


class SceneCleanup(unittest.TestCase):
    """A Blender object name is unique until the object is removed, including during a failed export."""
    def setUp(self):
        self.s = load()
        self.live, self.meshes, self.collections = [], [], []
        live = self.live

        class Object:
            type = 'MESH'
            material_slots = modifiers = ()
            matrix_world = [1]

            def __init__(self, name, mesh):
                self.data, self.selected = mesh, False
                self.name = name
                live.append(self)

            @property
            def name(self):
                return self._name

            @name.setter
            def name(self, name):
                names = {obj.name for obj in live if obj is not self}
                while name in names:
                    name += '.001'
                self._name = name

            def select_get(self):
                return self.selected

            def select_set(self, value):
                self.selected = value

            def evaluated_get(self, graph):
                return self

        def remember(items, item):
            items.append(item)
            return item

        self.original = [Object('Crate', None), Object('UBX_Crate_01', None), Object('Other', None)]
        for obj in self.original[:2]:
            obj.select_set(True)
        layer = mock.MagicMock()
        layer.objects.__iter__.side_effect = lambda: iter(live)
        layer.objects.get.side_effect = lambda name: next((o for o in live if o.name == name), None)
        layer.objects.active = self.original[0]
        self.context = mock.MagicMock(mode='OBJECT', view_layer=layer, selected_objects=self.original[:2])
        self.s.bpy.data = data = mock.MagicMock()
        data.objects.new.side_effect = Object
        data.objects.remove.side_effect = lambda obj, **kw: live.remove(obj)
        data.meshes.new_from_object.side_effect = lambda *a, **kw: remember(self.meshes, mock.MagicMock())
        data.meshes.remove.side_effect = self.meshes.remove
        self.collection = mock.MagicMock()
        data.collections.new.side_effect = lambda name: remember(self.collections, self.collection)
        data.collections.remove.side_effect = self.collections.remove
        self.s.bpy.ops = mock.MagicMock()
        self.write = self.s.bpy.ops.export_scene.gltf
        self.armature = types.SimpleNamespace(pose_position='POSE')
        self.original[0].modifiers = [types.SimpleNamespace(type='ARMATURE', object=types.SimpleNamespace(data=self.armature))]

    def export(self):
        with mock.patch.dict(sys.modules, bmesh=mock.MagicMock()):
            self.s.export(self.context, self.s.options(['--', '--out', 'fixture.glb', '--rest-pose']))

    def check_restored(self):
        self.assertEqual(self.live, self.original)
        self.assertEqual([o.name for o in self.live], ['Crate', 'UBX_Crate_01', 'Other'])
        self.assertEqual([o.selected for o in self.live], [True, True, False])
        self.assertIs(self.context.view_layer.objects.active, self.original[0])
        self.assertEqual(self.armature.pose_position, 'POSE')
        self.assertEqual((self.collections, self.meshes), ([], []))

    def test_original_names_and_selection_after_success_or_failure(self):
        def write(**kwargs):
            selected = [o for o in self.live if o.selected]
            self.assertEqual([o.name for o in selected], ['Crate', 'UBX_Crate_01'])
            self.assertTrue(all(o not in self.original for o in selected))
            return {'FINISHED'}
        self.write.side_effect = write
        self.export()
        self.check_restored()
        self.write.side_effect = RuntimeError('export failed')
        with self.assertRaisesRegex(RuntimeError, 'export failed'):
            self.export()
        self.check_restored()
        self.write.side_effect = None
        self.write.return_value = {'CANCELLED'}
        with self.assertRaises(RuntimeError):
            self.export()
        self.check_restored()

    def test_partial_copy_is_removed_after_link_failure(self):
        self.collection.objects.link.side_effect = [None, RuntimeError('link failed')]
        with self.assertRaisesRegex(RuntimeError, 'link failed'):
            self.export()
        self.write.assert_not_called()
        self.check_restored()

    def test_edit_mode_is_left_alone(self):
        self.context.mode = 'EDIT_MESH'
        with self.assertRaisesRegex(RuntimeError, 'Object Mode'):
            self.export()
        self.write.assert_not_called()
        self.check_restored()

    def test_uv_failure_leaves_edit_mode_and_uses_the_new_layer_even_if_the_name_was_taken(self):
        obj = mock.MagicMock()
        layers = obj.data.uv_layers
        layers.active = types.SimpleNamespace(name='Lightmap')
        layers.new.return_value = types.SimpleNamespace(name='Lightmap.001')
        obj.data.polygons = [1]
        self.s.bpy.ops.uv.smart_project.side_effect = RuntimeError('unwrap failed')
        with self.assertRaisesRegex(RuntimeError, 'unwrap failed'):
            self.s._add_lightmap_uv(self.context, obj)
        self.assertIs(layers.active, layers.new.return_value)
        self.assertEqual(self.s.bpy.ops.object.mode_set.call_args_list, [mock.call(mode='EDIT'), mock.call(mode='OBJECT')])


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
