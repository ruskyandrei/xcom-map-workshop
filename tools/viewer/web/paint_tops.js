// Each planar top has an orthonormal surface frame. A ramp measures X along its
// slope. A joined selection unfolds at full shared edges in the first top's frame.
import * as THREE from 'three';
import { brushTop, paintRequest } from './ground_brush.js';

export async function queryPaint(route, body) {
  const response = await fetch('/generated/' + route + '.json', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  });
  const value = await response.json();
  if (!response.ok) throw Error(value.error ?? 'Cannot paint this selection.');
  return value;
}

const slopes = new WeakMap();
export function slopeFrame(root) {
  const g = root.userData.source.added?.generated?.ground;
  if (g?.shape !== 'ramp') return root;
  const n = paintRequest(root.userData.source.added.generated).ground;
  const { x0, z0, x1, z1 } = n, a = Math.atan2(z1 - z0, x1 - x0);
  let frame = slopes.get(root);
  if (!frame) { frame = new THREE.Group(); slopes.set(root, frame); }
  frame.matrixAutoUpdate = false;
  frame.matrix.makeTranslation(x0, z0, 0).multiply(new THREE.Matrix4().makeRotationZ(a))
    .multiply(new THREE.Matrix4().makeTranslation(-x0, -z1, 0));
  frame.matrix.premultiply(root.matrixWorld);
  frame.updateMatrixWorld(true);
  frame.userData.source = { added: { generated: { kind: 'ground', version: 5, ground: brushTop(n) } } };
  return frame;
}

export function paintSelection({ gizmo, wallState, preparePaint, applyWall }, refresh) {
  let key = '', group = null, problem = '', sequence = 0;
  function pieces(owners) {
    return owners.map(root => {
      const { generated, surfacePaint, location, rotation } = wallState(root);
      return { generated: paintRequest(generated), location, rotation, actor: root.userData.source.actor,
               ...(surfacePaint && { surfacePaint }), ...(root.userData.sizeBy && { sizeBy: root.userData.sizeBy }) };
    });
  }
  function layout(root) {
    const picked = gizmo.selection();
    if (picked.length < 2) {
      if (key) { sequence++; group = null; key = ''; problem = ''; }
      return '';
    }
    const owners = [root, ...picked.filter(r => r !== root)];
    if (owners.some(r => r.userData.source.added?.generated?.kind !== 'ground' || !r.visible || r.userData.deleted))
      return 'Select only visible patches, blocks and ramps to paint across them.';
    const records = pieces(owners), id = JSON.stringify(records.map(({ surfacePaint, ...r }) => r));
    if (key !== id) {
      key = id;
      group = null;
      const token = ++sequence;
      problem = 'Checking the selected joins…';
      queryPaint('paint-selection', { pieces: records }).then(({ offsets }) => {
        if (token !== sequence) return;
        group = { owners, offsets };
        problem = '';
      }, e => { if (token === sequence) problem = e.message; }).finally(() => {
        if (token === sequence) refresh();
      });
    }
    return problem;
  }
  async function commit(stroke, valid, fits) {
    const original = group, { owners } = group;
    const before = owners.map(wallState);
    const { clip, ...operation } = stroke ?? { op: 'reset' };
    const { pieces: next } = await queryPaint('paint-selection', { pieces: pieces(owners), stroke: operation });
    if (!valid() || original !== group) return;
    const after = next.map((p, i) => ({ ...before[i], generated: p.generated, surfacePaint: p.surfacePaint ?? null }));
    if (!fits(after, owners)) throw Error('The joined stroke would exceed the project paint budget.');
    const releases = [];
    try {
      for (const [i, root] of owners.entries()) {
        if (!valid() || original !== group) return;
        if (after[i].surfacePaint) releases.push(await preparePaint(root, after[i]));
      }
      const old = JSON.stringify(before);
      if (!valid() || original !== group || old === JSON.stringify(after) || old !== JSON.stringify(owners.map(wallState))) return;
      const apply = states => { owners.forEach((root, i) => applyWall(root, states[i])); refresh(); };
      gizmo.record({ label: 'Paint selected tops', undo: () => apply(before), redo: () => apply(after) });
    } finally {
      for (const release of releases) release();
    }
  }
  return { layout, group: root => group?.owners[0] === root ? group : null, commit };
}
