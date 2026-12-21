// The stock pier water is opaque and unlit. Its scrolling reflection is in glow,
// while the export also supplies a dark colour for viewers without the program.
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';

globalThis.location = { search: '' };
registerHooks({ resolve(name, context, next) {
  if (name !== 'three' && !name.startsWith('three/addons/')) return next(name, context);
  return { url: new URL('../web/vendor/' + (name === 'three' ? 'three/three.module.js' : name), import.meta.url).href, shortCircuit: true };
} });
const T = await import('three');
const { createScenePieces } = await import('../web/scene_pieces.js');
const { setData } = await import('../web/editor_state.js');

const constantColor = [.012, .02, .022];
const program = {
  unlit: true, outputs: { glow: { r: 'out', m: 'xyz' } },
  constants: { clock: { value: [0, 0, 0, 0], scalars: [{ kind: 'Time' }] } },
  textures: { water: { texture: 'reflection', srgb: true } },
  code: [{ op: 'texld', d: 'out', m: 'xyz', s: [{ r: 'clock', w: 'xyzw' }, { r: 'water', w: 'xyzw' }] }],
};
const water = { name: 'FX_Water.Rain_Runoff.M_Water_Opaque_Cheap', render: { family: 'approximate', constantColor },
                blend: 'BLEND_Opaque', program };
const reflection = new T.Texture();
async function preview(info, search = '') {
  location.search = search;
  setData({ textures: { reflection: { url: 'reflection.png', srgb: true } }, materials: { water: info } });
  const pieces = createScenePieces({ assetUrl: url => url, camera: new T.Camera(), texturePromises: new Map(),
    renderer: { capabilities: { getMaxAnisotropy: () => 1 } }, textureLoader: { loadAsync: async () => reflection } });
  return { pieces, mat: await pieces.material('water') };
}

const { pieces, mat } = await preview(water);
assert.ok(mat.userData.program, 'the approximate colour must not hide the water program');
const shader = { ...T.ShaderLib.phong, uniforms: {} };
mat.onBeforeCompile(shader);
assert.match(shader.fragmentShader, /totalEmissiveRadiance \+= progOut_glow\.rgb/);
assert.equal(shader.uniforms.progT_water.value, reflection);
pieces.programFrame(true);
assert.ok(shader.uniforms.progK_clock.value.x > 0);
pieces.programFrame(false);
assert.equal(shader.uniforms.progK_clock.value.x, 0);

for (const [info, query] of [
  [water, '?programs=off'], [water, '?programs=colour'], [{ ...water, program: null }],
  [{ ...water, program: { ...program, unlit: false } }],
  [{ ...water, program: { ...program, outputs: {} } }],
  [{ ...water, program: { ...program, refused: { glow: 'unsupported' } } }],
  [{ ...water, program: { ...program, textures: { water: { texture: 'missing' } } } }],
  [{ ...water, blend: 'BLEND_Translucent' }],
  [{ ...water, name: 'FX_Fire_B.M_Burnt_Debris_Cluster' }],
  [{ ...water, render: { family: 'constant', constantColor } }],
  [{ ...water, render: { family: 'fogged-civilian', constantColor } }],
]) {
  const { mat } = await preview(info, query);
  assert.equal(mat.userData.program, undefined);
  assert.deepEqual(mat.color.toArray(), constantColor);
}
