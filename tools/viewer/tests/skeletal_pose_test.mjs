// The reference pose in a map or prefab, its copies, placing preview and Add panel bounds.
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';

globalThis.location = { search: '' };
registerHooks({ resolve(name, context, next) {
  if (name !== 'three' && !name.startsWith('three/addons/')) return next(name, context);
  return { url: new URL('../web/vendor/' + (name === 'three' ? 'three/three.module.js' : name), import.meta.url).href, shortCircuit: true };
} });
const T = await import('three');
const { createScenePieces } = await import('../web/scene_pieces.js');
const { createClipboard } = await import('../web/clipboard.js');
const { setData } = await import('../web/editor_state.js');

// As in a fogged civilian's GLB, a common node holds a skin and its skeleton. Its long axis is game Y.
const scene = new T.Group(), frame = new T.Group(), bone = new T.Bone(), geometry = new T.BufferGeometry();
geometry.setAttribute('position', new T.Float32BufferAttribute([0, 0, 10, 0, 1, 30, 2, 0, 10], 3));
geometry.setAttribute('skinIndex', new T.Uint16BufferAttribute(new Array(12).fill(0), 4));
geometry.setAttribute('skinWeight', new T.Float32BufferAttribute([1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0], 4));
const skin = new T.SkinnedMesh(geometry);
scene.add(frame); frame.add(skin, bone); skin.bind(new T.Skeleton([bone]));
const mesh = { kind: 'skeletal', origin: [0, 0, 0], rotOrigin: [0, -16384, 0], url: 'body.glb' };
setData({ meshes: { body: mesh }, materials: {} });
const pieces = createScenePieces({ gltfLoader: { loadAsync: async () => ({ scene }) }, assetUrl: url => url });
const { previewGroup } = createClipboard(pieces);
const matrix = new T.Matrix4().makeScale(2, 1, 1).setPosition(100, 0, 0);
const source = { id: 'body1', mesh: 'body', materials: [0], matrix: matrix.toArray() };
const root = await pieces.buildRoot(source);
const copy = await pieces.buildRoot({ ...source, id: 'body2' });
const preview = previewGroup([{ source, matrix }], skin.material, new T.Matrix4());
function checkBox(box) {
  // -90 degrees takes game Y to X before the component doubles X and translates.
  assert.ok(box.min.distanceTo(new T.Vector3(120, 0, -2)) < 1e-6, box.min.toArray());
  assert.ok(box.max.distanceTo(new T.Vector3(160, 1, 0)) < 1e-6, box.max.toArray());
}
for (const piece of [root, copy, preview]) {
  piece.updateMatrixWorld(true);
  checkBox(new T.Box3().setFromObject(piece, true));
}
checkBox(pieces.boundsOf([source], new T.Matrix4()));
assert.deepEqual(root.matrix.toArray(), source.matrix);
assert.ok(frame.matrix.equals(new T.Matrix4()));
assert.notEqual(root.userData.parts[0].skeleton.bones[0], copy.userData.parts[0].skeleton.bones[0]);

// Moving the piece turns the corrected mesh with it. Its own yaw cancels the reference turn.
root.matrix.makeRotationY(-Math.PI / 2);
root.updateMatrixWorld(true);
assert.ok(new T.Box3().setFromObject(root, true).max.distanceTo(new T.Vector3(2, 1, 30)) < 1e-6);
