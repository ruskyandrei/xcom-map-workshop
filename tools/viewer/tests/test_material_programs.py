"""Materials' programs on their export records (material_programs.py, export 43): the shader map matching rule, the
shader cache kept in the cache folder and read back the same, no cache meaning no programs; on the install, an
export of COverseer_TheBarrens whose RocksRiver_VertPaint draws Dirt, Grass and Leaves as the game mixes them
(F-167), every texture its program samples exported, and its painted pieces' colour files as long as their meshes."""
from pathlib import Path
import json
import shutil
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'upk'))
import material_programs  # noqa: E402
import shader_cache  # noqa: E402

sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402
sys.path.insert(0, str(HERE.parents[1] / 'mapmaking'))
import browser_choice  # noqa: E402

BARRENS, NO_BARRENS = labpaths.test_file('XCOM_BARRENS_UPK', labpaths.lwr_cooked('COverseer_TheBarrens.upk'),
                                         'COverseer_TheBarrens.upk')
CACHE, NO_CACHE = labpaths.test_file('XCOM_SHADER_CACHE_UPK', labpaths.lwr_cooked(shader_cache.FILE_NAME),
                                     'the RefShaderCache')


class Map:
    def __init__(self, base, switches):
        self.base, self.switches = base, switches


class Matching(unittest.TestCase):
    def test_exact_then_by_values(self):
        exact = Map(b'a', [('Rock', False, True)])
        loose = Map(b'a', [('Rock', True, False)])
        cache = type('C', (), {'by_base': {b'a': [exact, loose]}})()
        self.assertEqual(material_programs.match(cache, b'a', [('Rock', False, True)]), ('exact', exact))
        self.assertEqual(material_programs.match(cache, b'a', [('Rock', True, True)]), ('values', loose))
        self.assertEqual(material_programs.match(cache, b'b', []), ('none', None))
        self.assertEqual(material_programs.match(cache, b'a', [('Moss', True, True)]), ('base', None))

    def test_no_cache_no_programs(self):
        programs = material_programs.Programs(None)
        folder = Path(tempfile.mkdtemp(prefix='no-cache-'))
        try:
            self.assertIsNone(programs.cache_for(folder / 'Map.upk'))
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    def test_imported_piece_uses_install_shaders_only_when_its_own_are_absent(self):
        from unittest.mock import patch
        import library_assets
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            installed, imported = root / 'cooked', root / 'imported'
            installed.mkdir()
            imported.mkdir()
            local = imported / shader_cache.FILE_NAME
            fallback = installed / shader_cache.FILE_NAME
            fallback.touch()
            shared = {'caches': installed}
            with patch.object(shader_cache, 'open_cache', side_effect=lambda path, **kw: path) as opened:
                programs = library_assets.programs(root, shared)
                self.assertEqual(programs.cache_for(imported / 'A.upk'), fallback)
                self.assertEqual(programs.cache_for(installed / 'B.upk'), fallback)
                self.assertIs(library_assets.programs(root, shared), programs)
                self.assertEqual(opened.call_count, 1)
                local.touch()
                self.assertEqual(programs.cache_for(imported / 'A.upk'), local)
                self.assertIsNone(library_assets.programs(root, {}).cache_for(root / 'C.upk'))

    def test_unlit_colour_is_its_glow(self):
        self.assertTrue(material_programs.gives_colour({'outputs': {'diffuse': {}}, 'refused': {}}))
        self.assertTrue(material_programs.gives_colour({'outputs': {}, 'refused': {}, 'unlit': True}))
        self.assertFalse(material_programs.gives_colour({'outputs': {}, 'refused': {'glow': 'x'}, 'unlit': True}))
        self.assertFalse(material_programs.gives_colour({'outputs': {'normal': {}}, 'refused': {}}))


class PreviewMask(unittest.TestCase):
    """A foliage shader can cut below its own threshold while its master's clip property is zero."""

    def test_zero_clip_with_a_signed_program_mask(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('Playwright is not installed')
        # Serve only the bundled modules in this page. No installed game, map cache or listening server.
        origin = 'http://127.0.0.1:8798/'
        web = HERE.parent / 'web'

        def module(route):
            url = route.request.url
            if url == origin:
                return route.fulfill(content_type='text/html', body=(
                    '<script type="importmap">{"imports":{"three":"/vendor/three/three.module.js",'
                    '"three/addons/":"/vendor/three/addons/"}}</script>'))
            path = (web / url.removeprefix(origin)).resolve()
            if url.startswith(origin) and path.is_relative_to(web) and path.suffix == '.js':
                return route.fulfill(path=path, content_type='text/javascript')
            route.abort()

        with sync_playwright() as pw:
            browser = browser_choice.launch(pw)
            try:
                page = browser.new_page()
                page.route('**/*', module)
                page.goto(origin)
                result = page.evaluate(MASK_PROBE)
            finally:
                browser.close()
        for name in ('leaf', 'packed'):
            self.assertEqual(result[name]['visible'], [False, False, True, True], result)
            self.assertTrue(result[name]['map'], result)  # also used for the sun's depth pass
        self.assertEqual(result['ordinary']['clip'], .4)
        self.assertEqual(result['ordinary']['visible'], [False, False, True, True])
        for name in ('off', 'colour', 'noMask', 'opaque', 'solidSlot', 'missing', 'noProgram'):
            self.assertEqual(result[name]['clip'], 0, name)
            self.assertEqual(result[name]['visible'], [True] * 4, name)


MASK_PROBE = """async () => {
  const T = await import('three');
  const {createScenePieces} = await import('/scene_pieces.js');
  const {setData} = await import('/editor_state.js');
  const renderer = new T.WebGLRenderer(), target = new T.WebGLRenderTarget(16, 4);
  const world = new T.Scene(), camera = new T.OrthographicCamera(-1, 1, 1, -1, .1, 4);
  camera.position.z = 2;
  world.background = new T.Color(0x0000ff);
  const plane = new T.Mesh(new T.PlaneGeometry(2, 2));
  world.add(plane, new T.AmbientLight(0xffffff, Math.PI));
  renderer.setRenderTarget(target);
  // The four texels straddle the native foliage program's 0.0333 threshold.
  const textureLoader = {async loadAsync() {
    const tex = new T.DataTexture(new Uint8Array([0, 8, 9, 255].flatMap(a => [0, 255, 0, a])), 4, 1);
    tex.needsUpdate = true;
    return tex;
  }};
  const diffuse = {r:'r0', m:'xyz'}, mask = {r:'r1', m:'xyzw'};
  const program = {version:2, outputs:{diffuse, mask}, textures:{t0:{texture:'green'}},
    inputs:{i0:[{kind:'uv', channel:0, component:0}, {kind:'uv', channel:0, component:1}, null, null]},
    constants:{k0:{value:[.0333, 0, 0, 0]}}, code:[
      {op:'texld', d:'r0', m:'xyzw', s:[{r:'i0',w:'xyzw'}, {r:'t0',w:'xyzw'}]},
      {op:'add', d:'r1', m:'xyzw', s:[{r:'r0',w:'wwww'}, {r:'k0',w:'xxxx',n:1}]}]};
  const leaf = {blend:'BLEND_Masked', render:{opacitySource:'diffuse-alpha'}, alphaTest:0,
                vectors:{}, diffuse:'green', program};
  const materials = {leaf, packed:{...leaf, render:{opacitySource:'packed-alpha'}},
    ordinary:{...leaf, alphaTest:.4}, noProgram:{...leaf, program:null},
    solidSlot:{...leaf, render:{}},  // an opaque model slot on a masked master
    noMask:{...leaf, program:{...program, outputs:{diffuse}}}, opaque:{...leaf, blend:'BLEND_Opaque'},
    missing:{...leaf, program:{...program, textures:{t0:{texture:'missing'}}}}, off:leaf, colour:leaf};
  setData({materials, textures:{green:{url:'green'}}});
  const results = {};
  for (const name of Object.keys(materials)) {
    history.replaceState(null, '', ['off','colour'].includes(name) ? '?programs='+name : '/');
    const pieces = createScenePieces({renderer, textureLoader, texturePromises:new Map(), assetUrl:url=>url});
    const mat = plane.material = await pieces.material(name);
    renderer.render(world, camera);
    const pixels = new Uint8Array(16 * 4);
    renderer.readRenderTargetPixels(target, 0, 2, 16, 1, pixels);
    results[name] = {clip:mat.alphaTest, map:Boolean(mat.map),
      visible:[2,6,10,14].map(x => pixels[x*4+1] > pixels[x*4+2])};
  }
  renderer.dispose(); renderer.forceContextLoss();
  return results;
}"""


@unittest.skipUnless(CACHE and CACHE.exists(), NO_CACHE)
class Kept(unittest.TestCase):
    def test_charring_plane_keeps_both_game_textures_and_translucency(self):
        import export
        from package import Package
        path, why = labpaths.install_map('CSmallScout_Farm')
        if not path or not path.exists():
            self.skipTest(why)
        p = Package(path)
        actor = p.by_name['TheWorld.PersistentLevel.XComLevelActor_503']
        ci = next(i for i in p.children[actor] if p.cls(i) == 'StaticMeshComponent')
        with tempfile.TemporaryDirectory() as folder:
            exporter = export.Exporter(p, Path(folder), programs=material_programs.Programs())
            plane = exporter.component(actor, ci)
            self.assertNotIn('tree', plane)
            material = exporter.materials[plane['materials'][0]]
            self.assertEqual(material['blend'], 'BLEND_Translucent')
            program = material['program']
            self.assertTrue({'glow', 'opacity'} <= program['outputs'].keys())
            names = {exporter.textures[t['texture']]['name'].split('.')[-1] for t in program['textures'].values()}
            self.assertEqual(names, {'T_FireSmoke_Scrolling', 'T_Destruction_Large_B'})

    def test_kept_cache_reads_the_same(self):
        folder = Path(tempfile.mkdtemp(prefix='kept-cache-'))
        try:
            first = shader_cache._kept(CACHE, folder)
            kept = list(folder.glob('shader-cache-*.bin'))
            self.assertEqual(len(kept), 1)
            again = shader_cache._kept(CACHE, folder)
            self.assertIsNone(again.package)                  # read from the kept file, not the package
            self.assertEqual(len(again.shaders), len(first.shaders))
            m = again.find_maps('172d031942d928ea4848ee82989329c6')[0]
            self.assertEqual(again.name(m), 'ENV_ForestGround')
            sid = next(iter(again.shader_refs(m)['FLocalVertexFactory'].values()))
            self.assertEqual(again.shader_code(sid), first.shader_code(sid))
        finally:
            shutil.rmtree(folder, ignore_errors=True)


@unittest.skipUnless(BARRENS and BARRENS.exists() and CACHE and CACHE.exists(), NO_BARRENS)
class Barrens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import export
        cls.folder = Path(tempfile.mkdtemp(prefix='programs-export-'))
        export.export_map(BARRENS, cls.folder, 'map')
        cls.generation = next((cls.folder / BARRENS.stem).glob('*-v%d-map' % export.EXPORT_VERSION))
        cls.scene = json.loads((cls.generation / 'scene.json').read_text(encoding='utf-8'))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.folder, ignore_errors=True)

    def test_rocks_river_draws_its_layers(self):
        record = next(m for m in self.scene['materials'].values()
                      if m['name'].endswith('RocksRiver_VertPaint'))
        program = record['program']
        named = {t['parameter']: t for t in program['textures'].values() if t.get('parameter')}
        self.assertTrue({'Dirt', 'Grass', 'Leaves'} <= set(named), sorted(named))
        self.assertNotIn('Rock', named)                        # never sampled by its shader
        for t in program['textures'].values():
            texture = self.scene['textures'][t['texture']]
            self.assertTrue((self.generation / texture['url']).is_file(), texture['url'])
        self.assertEqual(record['diffuse'] is not None, True)  # today's fields stay
        kinds = {s['kind'] for sources in program['inputs'].values() for s in sources if s}
        self.assertIn('color', kinds)

    def test_painted_pieces_have_their_colours(self):
        painted = [o for o in self.scene['objects'] if o.get('paint')]
        self.assertTrue(painted)
        for o in painted[:20]:
            vertices = self.scene['meshes'][o['mesh']]['vertices']
            self.assertEqual((self.generation / o['paint']).stat().st_size, 4 * vertices, o['id'])

    def test_atmosphere_is_on_the_scene(self):
        self.assertIn('fog', self.scene['atmosphere']['world'])


if __name__ == '__main__':
    unittest.main()
