// The drawing of the battle's rework areas (the areas a streamed level's rebuild volumes rework at the battle's start:
// KNOWN-BUGS.md KB-22, the patch levels plan's rule 3), shared by the Diagonal cover view (diagonal_wiring.js, the areas
// that take a picked mark) and the Patches view (patches_wiring.js, a level's areas): the dashed lines in the warning
// colour over everything, picked by nothing, and the label of a level's areas as a canvas texture for a sprite.
import * as THREE from 'three';

const WARN = 0xf2c94c;

/** Dashed line segments through `points` (pairs of view-space points), drawn over everything and never picked. */
export function reworkLines(points) {
  const seg = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(points),
                                     new THREE.LineDashedMaterial({ color: WARN, dashSize: 10, gapSize: 7, depthTest: false, transparent: true }));
  seg.computeLineDistances(); seg.renderOrder = 8; seg.raycast = () => {}; seg.userData.reworkArea = true;
  return seg;
}

/** A label on a dark rounded box (40 pixels high), in warning colours unless given its own palette. */
export function labelTexture(text, { background = 'rgba(28, 26, 20, 0.88)', border = '#6f5a35', ink = '#f2c94c' } = {}) {
  const font = '600 26px system-ui, Segoe UI, sans-serif', probe = document.createElement('canvas').getContext('2d');
  probe.font = font;
  const w = Math.ceil(probe.measureText(text).width) + 24, canvas = Object.assign(document.createElement('canvas'), { width: w, height: 40 });
  const c = canvas.getContext('2d');
  c.fillStyle = background; c.beginPath(); c.roundRect(1, 1, w - 2, 38, 7); c.fill();
  c.strokeStyle = border; c.lineWidth = 2; c.stroke();
  c.fillStyle = ink; c.font = font; c.textBaseline = 'middle'; c.fillText(text, 12, 21);
  return new THREE.CanvasTexture(canvas);
}
