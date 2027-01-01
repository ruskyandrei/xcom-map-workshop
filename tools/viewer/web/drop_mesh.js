// Supply surface_drop.js with the current scene's triangles. Use the same parts as picking,
// including a broken piece's remaining indices. Selection helpers and collision proxies never
// provide support. Measure the full moving pieces, even where the floor picker cuts them away.
import * as THREE from 'three';
import { dropSweep } from './surface_drop.js';

export function dropPiece(root) {
  const { source, deleted, parts, modelBox } = root.userData;
  // (a placed model drawn as its box, its files coming or its asset missing, neither drops nor holds one up: only what
  // is drawn of it does, model_wiring.js)
  return !deleted && !source.hidden && !source.environment && !source.cover && !source.ladder && !modelBox && Boolean(parts?.length);
}

// Keep just the side shown by each cut plane. Interpolate at the cut so even a triangle
// that runs from one side of the view to the other can support a piece at the visible edge.
function* clipped(points, planes) {
  for (const plane of planes) {
    const next = [];
    let prev = points.at(-1), from = plane.distanceToPoint(prev);
    for (const p of points) {
      const to = plane.distanceToPoint(p);
      if ((from < 0) !== (to < 0)) next.push(prev.clone().lerp(p, from / (from - to)));
      if (to >= 0) next.push(p);
      prev = p; from = to;
    }
    if (next.length < 3) return;
    points = next;
  }
  for (let i = 2; i < points.length; i++) yield [points[0], points[i - 1], points[i]];
}

function* triangles(part, planes) {
  const { index, attributes, drawRange } = part.geometry;
  const vertices = new Array(attributes.position.count);
  function vertex(i) {
    const k = index ? index.getX(i) : i;
    return vertices[k] ??= part.getVertexPosition(k, new THREE.Vector3()).applyMatrix4(part.matrixWorld);
  }
  const end = Math.min(index?.count ?? vertices.length, drawRange.start + drawRange.count);
  for (let i = drawRange.start; i + 2 < end; i += 3) {
    const points = [vertex(i), vertex(i + 1), vertex(i + 2)];
    if (planes?.length) yield* clipped(points, planes);
    else yield points;
  }
}

// Leaf cards span empty space. As with picking, use the trunk for contact in either direction.
function* surfaces(root, moving) {
  for (const part of root.userData.parts) {
    if (!part.visible || !part.material.visible || (!moving && part.userData.shadowBeforeGhost !== undefined)) continue;
    if (part.userData.trunk) yield* part.userData.trunk;
    else yield part;
  }
}

function* movingFaces(pieces) {
  for (const root of pieces) {
    root.updateMatrixWorld(true);
    for (const part of surfaces(root, true)) yield* triangles(part);
  }
}

export function surfaceDistance(pieces, scene, up) {
  const sweep = dropSweep(movingFaces(pieces), up);
  if (!sweep) return null;
  const moving = new Set(pieces), box = new THREE.Box3();
  for (const root of scene) {
    if (moving.has(root) || !root.visible || !dropPiece(root)) continue;
    // A pose just set or undone can still be waiting for the next frame.
    if (root.matrixWorldNeedsUpdate) root.updateMatrixWorld(true);
    for (const part of surfaces(root, false)) {
      const g = part.geometry;
      if (!part.isSkinnedMesh && !part.morphTargetInfluences) {
        if (!g.boundingBox) g.computeBoundingBox();
        if (!sweep.inReach(box.copy(g.boundingBox).applyMatrix4(part.matrixWorld))) continue;
      }
      for (const [a, b, c] of triangles(part, root.userData.clippingPlanes)) {
        sweep.consider(a, b, c);
        if (sweep.distance === 0) return 0;
      }
    }
  }
  return sweep.distance;
}
