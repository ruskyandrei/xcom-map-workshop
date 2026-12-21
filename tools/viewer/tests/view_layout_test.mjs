// The selection grid combines every visible mesh, preserving the tile order across pieces and groups.
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';
registerHooks({ resolve(name, context, next) {
  return name === 'three' ? { url: new URL('../web/vendor/three/three.module.js', import.meta.url).href, shortCircuit: true }
    : next(name, context);
} });
const T = await import('three');
const { footprintOf } = await import('../web/view_layout.js');
const scene = { tileGrid: { origin: [0, 0, 0], dimensions: [64, 64, 4], size: [96, 96, 64] } };
const prefab = { ...scene, prefabWorkspace: true };
const box = (x, y, z = 0, width = 80, angle = 0) => {
  const mesh = new T.Mesh(new T.BoxGeometry(width, 8, 80));
  mesh.position.set(x, z + 4, y);
  mesh.rotation.y = angle;
  mesh.updateMatrixWorld(true);
  return mesh;
};

// A narrow overhang initially outlines tile 1. The other piece fills it.
const near = box(54, 48, 128.125, 96), fill = box(144, 48, 64.25);
assert.deepEqual([...footprintOf([near], scene).edges], ['1,0']);
for (const order of [[near, fill], [fill, near]]) {
  const f = footprintOf(order, scene);
  assert.deepEqual([...f.tiles], ['0,0', '1,0']);
  assert.equal(f.edges.size, 0);
  assert.equal(f.base, 64.25);
  assert.equal(f.level, 1);
}
// Touching the inset edge exactly is insufficient. The next fractional move counts.
for (const [x, cover, edge] of [[50, false, false], [50.001, false, true], [72, false, true], [72.001, true, false]]) {
  const f = footprintOf([box(x, 48, 0, 96)], scene);
  assert.equal(f.tiles.has('1,0'), cover);
  assert.equal(f.edges.has('1,0'), edge);
}
const first = box(48, 48), last = box(63 * 96 + 48, 63 * 96 + 48);
assert.deepEqual([...footprintOf([last, first], scene).tiles], ['0,0', '63,63']);
assert.equal(footprintOf([first, last], scene, 4095), null);
const left = box(-48, -48);
assert.equal(footprintOf([left], scene), null);
assert.equal(footprintOf([left, last], prefab), null);
assert.deepEqual([...footprintOf([first, left], prefab).tiles], ['-1,-1', '0,0']);

// A grouped or ghost selection, rotated, mirrored, tilted, partly off-map and including a hidden child.
const group = new T.Group(), hidden = new T.Group();
hidden.visible = false;
hidden.add(last);
group.add(hidden, box(36, 39, 14, 0.125, Math.PI / 7), box(-35, 16, 0, 122), box(241, 240));
group.userData.source = { added: { generated: { kind: 'shell' } } };
group.scale.x = -1;
group.rotation.set(0.04, 0.33, 0.01);
for (const grid of [scene, prefab]) for (const dx of [0, 72.345, 240, 384.5]) {
  group.position.x = dx;
  group.updateMatrixWorld(true);
  const pieces = group.children.map(m => footprintOf([m], grid)).filter(Boolean);
  const whole = footprintOf([group], grid);
  const tiles = new Set(pieces.flatMap(f => [...f.tiles]));
  const edges = new Set(pieces.flatMap(f => [...f.edges]).filter(k => !tiles.has(k)));
  assert.deepEqual(whole.tiles, tiles);
  assert.deepEqual(whole.edges, edges);
  assert.equal(whole.outlines.length, 3);
}
