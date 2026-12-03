// The drag handles' helpers (refactor stage P9): what every area's drag handles share. How near the mouse a handle is
// picked (HANDLE_PICK, in screen pixels), a game point as a point of the view (gameToView: the view's basis is x, up,
// y), screen positions of points in the view, or null behind the camera (projector), and how far along a line the
// mouse's ray passes closest, a handle's drag along its axis (alongLine), and a box's edge near a screen point
// (boxEdgeAt: the normal view picks a floor box and a no-spawn volume by an edge). The Lights, Buildings, Spawns and
// Landing zones views, the cover blocks, the made pieces, the map grid and the test hooks use them.
//
// createHandles takes the camera, the renderer and the scene's pieces' ray when app.js makes it (before the first area
// given its functions; nothing of it runs as the page loads). HANDLE_PICK, gameToView and BOX_EDGES (a box's twelve
// edges) need nothing of it and are plain exports at the top. It keeps no state.
import * as THREE from 'three';

export const HANDLE_PICK = 10;
// A game point (x, y, z) as a point of the view, whose basis is x, up, y (the Buildings, Spawns and Landing zones views
// and the test hooks)
export const gameToView = p => new THREE.Vector3(p[0], p[2], p[1]);
// the twelve edges of a box, as pairs of corners (each a 0 or 1 for x, y and z)
export const BOX_EDGES = [];
for (let axis = 0; axis < 3; axis++) for (let u = 0; u < 2; u++) for (let v = 0; v < 2; v++) {
  const lo = [0, 0, 0], hi = [0, 0, 0], [p, q] = [0, 1, 2].filter(k => k !== axis);
  lo[p] = hi[p] = u; lo[q] = hi[q] = v; hi[axis] = 1;
  BOX_EDGES.push([lo, hi]);
}

export function createHandles({ camera, rayAt, renderer }) {
  // Screen positions (client pixels) for points in the view, or null behind the camera.
  function projector() {
    const rect = renderer.domElement.getBoundingClientRect(), p = new THREE.Vector3();
    return v => {
      p.copy(v).project(camera);
      if (p.z < -1 || p.z > 1) return null;
      return [rect.left + (p.x + 1) / 2 * rect.width, rect.top + (1 - p.y) / 2 * rect.height];
    };
  }
  // How far along a line (origin, unit dir) the mouse's ray passes closest: the handle's drag
  function alongLine(clientX, clientY, origin, dir) {
    const ray = rayAt(clientX, clientY).ray, w = origin.clone().sub(ray.origin);
    const b = dir.dot(ray.direction), c = ray.direction.dot(ray.direction), d = dir.dot(w), e = ray.direction.dot(w);
    const den = c - b * b;
    return Math.abs(den) < 1e-9 ? null : (b * e - c * d) / den;
  }

  // A game box's [x0, y0, z0, x1, y1, z1] edge nearest a screen point, where it passes within `within` pixels:
  // { d (pixels), distance (from the camera, to that edge's nearest point) }, else null. `project`: a projector, made
  // once for many boxes.
  function boxEdgeAt(b, x, y, within = 6, project = projector()) {
    const at = ([i, j, k]) => gameToView([b[i * 3], b[1 + j * 3], b[2 + k * 3]]);
    let best = null;
    for (const [lo, hi] of BOX_EDGES) {
      const p = project(at(lo)), q = project(at(hi));
      if (!p || !q) continue;
      const dx = q[0] - p[0], dy = q[1] - p[1], length = dx * dx + dy * dy;
      const t = length ? Math.max(0, Math.min(1, ((x - p[0]) * dx + (y - p[1]) * dy) / length)) : 0;
      const d = Math.hypot(p[0] + t * dx - x, p[1] + t * dy - y);
      if (d <= within && (!best || d < best.d)) best = { d, distance: at(lo).lerp(at(hi), t).distanceTo(camera.position) };
    }
    return best;
  }

  return { alongLine, boxEdgeAt, projector };
}
