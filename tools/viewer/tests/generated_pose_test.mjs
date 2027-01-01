// Placement of a made piece on a scaled, offset donor. The compiler checks the same cases against the writer.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';

globalThis.location = { search: '' };
registerHooks({ resolve(name, context, next) {
  if (name !== 'three' && !name.startsWith('three/addons/')) return next(name, context);
  return { url: new URL('../web/vendor/' + (name === 'three' ? 'three/three.module.js' : name), import.meta.url).href, shortCircuit: true };
} });
const T = await import('three');
const { actorPose, createScenePieces } = await import('../web/scene_pieces.js');
const { actorMatrix, movedMatrix, sizeMatrix } = await import('../web/gizmo.js');
const { setData } = await import('../web/editor_state.js');
setData({ objects: [], meshes: { donor: { name: 'Ground', sections: [] } }, materials: {} });
const pieces = createScenePieces({});
const generated = { kind: 'ground', version: 1, ground: { shape: 'block', x0: 0, x1: 192, y0: 0, y1: 96, height: 64 } };
const box = m => {
  const { min, max } = new T.Box3(new T.Vector3(), new T.Vector3(192, 64, 96)).applyMatrix4(m);
  return [min.x, max.x, min.z, max.z, min.y, max.y].map(x => Number(x.toFixed(5)) || 0);
};

for (const row of JSON.parse(readFileSync(new URL('generated_pose_cases.json', import.meta.url)))) {
  const component = actorMatrix(row.offset, [0, row.turn, 0]).multiply(sizeMatrix(row.component));
  const location = [87, 55, 42], rotation = [0, 4096, 0];
  const source = { actor: 'A', layer: 'base', mesh: 'donor', materials: [], location, rotation, scale: row.actor,
    matrix: actorMatrix(location, rotation).multiply(sizeMatrix(row.actor)).multiply(component).toArray() };
  for (const matrixOnly of [true, false]) {
    if (!matrixOnly) {
      const order = [0, 2, 1, 3];
      source.componentTransform = order.map(i => order.map(j => component.elements[j * 4 + i]));
    }
    const original = structuredClone(source);
    const pose = { location: row.at, rotation: [0, row.yaw, 0] };
    const placed = movedMatrix(source, pose.location, pose.rotation);
    const plain = pieces.addedObject(source, placed, { ...pose, actor: 'ordinary' });
    assert.deepEqual(plain.matrix, placed.toArray());
    const made = pieces.addedObject(source, placed, { ...pose, generated, actor: 'block' });
    const m = new T.Matrix4().fromArray(made.matrix);
    assert.deepEqual(box(m), row.box, row.name);
    const shift = new T.Matrix4().makeTranslation(96, 7.25, 0).multiply(m);
    const copiedPose = actorPose(made, shift);
    assert.deepEqual(copiedPose.location, [row.at[0] + 96, row.at[1], row.at[2] + 7.25]);
    assert.deepEqual(copiedPose.rotation, pose.rotation);
    const copy = pieces.addedObject(made, shift, { ...copiedPose, generated, actor: 'copy' });
    assert.deepEqual(box(new T.Matrix4().fromArray(copy.matrix)), box(shift));
    const reopen = pieces.addedObject(source, movedMatrix(source, copiedPose.location, copiedPose.rotation),
                                      { ...copiedPose, generated, actor: 'reopened' });
    assert.deepEqual(box(new T.Matrix4().fromArray(reopen.matrix)), box(shift));
    assert.deepEqual(source, original);
  }
}
