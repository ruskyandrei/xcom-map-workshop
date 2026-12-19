// A tree's drawing, placing ghost, contact surfaces, floor boxes and damaged state.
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
const { surfaceDistance } = await import('../web/drop_mesh.js');

const source = { id: 'pine1', actor: 'Pine_1', layer: 'base', sourcePackage: 'Forest',
  mesh: 'pine', materials: ['bark'], tree: { mesh: 'full', materials: ['leaves'] },
  matrix: new T.Matrix4().makeTranslation(10, 0, 20).toArray() };
const geometry = (width, height) => new T.BoxGeometry(width, height, width).translate(0, height / 2, 0);
const shapes = { pine: geometry(2, 6), full: geometry(8, 12), stump: geometry(2, 1) };
const meshes = Object.fromEntries(Object.keys(shapes).map(k => [k, { kind: 'static', url: k }]));
const masked = { vectors: {}, blend: 'BLEND_Masked', render: { opacitySource: 'diffuse-alpha' }, alphaTest: 0.3 };
const glass = { vectors: {}, blend: 'BLEND_Translucent', program: { unlit: true, outputs: { glow: { value: [0.1, 0.2, 0.3] } } } };
setData({ meshes, objects: [source], materials: { leaves: masked, glass } });
const asked = [];
const gltfLoader = { async loadAsync(key) {
  asked.push(key);
  return { scene: new T.Group().add(new T.Mesh(shapes[key])) };
} };
const pieces = createScenePieces({ gltfLoader, assetUrl: url => url });
const tree = await pieces.buildRoot(source), part = tree.userData.parts[0];
const copy = await pieces.buildRoot({ ...source, id: 'pine2' });
const { previewGroup } = createClipboard(pieces);
const preview = previewGroup([{ source, matrix: tree.matrix }], null, new T.Matrix4());
assert.deepEqual(asked.sort(), ['full', 'pine']);
assert.equal(part.material.alphaTest, 0.3);
for (const root of [tree, copy, preview]) {
  root.updateMatrixWorld(true);
  assert.equal(new T.Box3().setFromObject(root).max.y, 12);
}
assert.equal(pieces.boundsOf([source], new T.Matrix4()).max.y, 12);
assert.equal(pieces.boundsOf([source], new T.Matrix4(), false).max.y, 6);
assert.deepEqual(pieces.vertexBox(source), [9, 11, 19, 21, 0, 6]);
tree.matrix.makeScale(2, 2, 2).setPosition(30, 1, 40);
for (const precise of [true, false]) assert.deepEqual(pieces.boxOf(tree, precise), [28, 32, 38, 42, 1, 13]);
assert.equal(pieces.sourceBounds(tree).max.x, 32);   // Keep outside, even with a crown reaching to 38
assert.equal(pieces.sourceBounds(copy).max.x, 11);
const hit = x => new T.Raycaster(new T.Vector3(x, 30, 40), new T.Vector3(0, -1, 0)).intersectObject(tree)[0];
assert.equal(hit(30).object, part);
assert.equal(hit(30).point.y, 13);
assert.equal(hit(35), undefined);   // a gap in the crown cannot intercept a paste
function probe(x, y, span = 1) {
  const mesh = new T.Mesh(geometry(span, 1)), root = new T.Group().add(mesh);
  root.position.set(x, y, 40);
  root.userData = { source: {}, parts: [mesh] };
  root.updateMatrixWorld(true);
  return root;
}
const ground = probe(30, -1, 40), overBranch = probe(35, 30);
assert.equal(surfaceDistance([overBranch], [tree, ground]), 30);
assert.equal(surfaceDistance([probe(30, 30)], [tree, ground]), 17);
assert.equal(surfaceDistance([tree], [ground, probe(35, 0)]), 1);
await pieces.drawLook(tree, { draw: 'look', look: { look: 'mesh', mesh: 'stump', materials: ['bark'] } });
assert.equal(pieces.boxOf(tree, true)[5], 3);
assert.equal(hit(30).point.y, 3);
await pieces.drawLook(tree, { draw: 'whole' });
assert.equal(tree.userData.parts[0], part);
assert.equal(hit(30).point.y, 13);
assert.equal(hit(35), undefined);

// If a newly readable translucent shader needs screen depth to compute opacity, keep the glass fallback.
const material = await pieces.material('glass');
assert.ok(material.userData.program);
assert.ok(material.transparent && !material.depthWrite);
assert.equal(material.opacity, 0.32);
