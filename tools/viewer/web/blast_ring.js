// A blast's reach drawn (the asset library plan, 32.1; mock design 7A's ring; stage B2): each of its blasts a ring on
// the ground in the ember colour (the stylesheet's --ember, the one colour nothing else in the editor has), and on the
// asset view's stage and round a placement in the map the tiles whose middles a ring reaches tinted with it. The asset
// view's Breaking fold (asset_breaking.js) and a placed model's selection (model_wreck.js) draw it; the rings and tiles
// are asset_breaks_rules.js's (ringsOf, tilesReached), the rings on a model the server's (the Build's blasts there).
import * as THREE from 'three';

const P = (x, y, z) => new THREE.Vector3(x, z, y);

/** The ember colour, as the stylesheet has it. */
export function emberColour() {
  const css = typeof document !== 'undefined' ? getComputedStyle(document.documentElement).getPropertyValue('--ember').trim() : '';
  return new THREE.Color(css || '#ff8a5c');
}

/** A group drawing `rings` ([{ at: [x, y], radius }], game units in the frame it is put in) on the ground at `lift`, and
 *  `tiles` ([[i, j]], `tile` across from `origin` [x, y] of that frame) tinted. Picks nothing; drawn over what stands
 *  there. dispose() lets its geometry and materials go. */
export function makeBlastRing(rings, { tiles = [], tile = 96, lift = 1.5, origin = [0, 0] } = {}) {
  const group = new THREE.Group(); group.name = 'blast reach';
  const colour = emberColour();
  const line = new THREE.LineBasicMaterial({ color: colour, transparent: true, opacity: 0.95, depthTest: false });
  const faint = new THREE.LineBasicMaterial({ color: colour, transparent: true, opacity: 0.35, depthTest: false });
  for (const r of rings) {
    const points = [];
    for (let k = 0; k <= 120; k++) {
      const a = (k / 120) * Math.PI * 2;
      points.push(P(r.at[0] + r.radius * Math.cos(a), r.at[1] + r.radius * Math.sin(a), lift));
    }
    const ring = new THREE.Line(new THREE.BufferGeometry().setFromPoints(points), line);
    // (its middle: a small cross, so two blasts read as two)
    const c = Math.min(16, r.radius / 6), cross = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints([
      P(r.at[0] - c, r.at[1], lift), P(r.at[0] + c, r.at[1], lift), P(r.at[0], r.at[1] - c, lift), P(r.at[0], r.at[1] + c, lift)]), faint);
    for (const o of [ring, cross]) { o.renderOrder = 7; o.raycast = () => {}; group.add(o); }
  }
  if (tiles.length) {
    const positions = [], inset = 3;
    for (const [i, j] of tiles) {
      const x0 = origin[0] + i * tile + inset, x1 = origin[0] + (i + 1) * tile - inset, y0 = origin[1] + j * tile + inset, y1 = origin[1] + (j + 1) * tile - inset;
      for (const [x, y] of [[x0, y0], [x1, y0], [x1, y1], [x0, y0], [x1, y1], [x0, y1]]) positions.push(x, lift - 0.5, y);
    }
    const g = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
    const fill = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: colour, transparent: true, opacity: 0.18, depthWrite: false, side: THREE.DoubleSide }));
    fill.renderOrder = 6; fill.raycast = () => {};
    group.add(fill);
  }
  group.userData.rings = rings.map(r => ({ at: [...r.at], radius: r.radius }));
  group.userData.tiles = tiles.length;
  group.userData.tileList = tiles.map(([i, j]) => [i, j]);
  group.dispose = () => group.traverse(o => { o.geometry?.dispose(); o.material?.dispose?.(); });
  return group;
}
