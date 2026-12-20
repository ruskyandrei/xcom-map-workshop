// One set of markers across documents. Keep the size grip at the last dab or patch centre so it
// can actually be caught. During a stroke the temporary footprint is a mask on that top alone.
import * as THREE from 'three';
import { scaleMarker } from './lights_view.js';
import { HANDLE_PICK } from './handles.js';
import { paintRequest } from './ground_brush.js';

export function groundBrushView(world, camera, projector) {
  const group = new THREE.Group();
  group.visible = false;
  world.add(group);
  const marker = (geometry, material, mesh = false) => {
    const o = mesh ? new THREE.Mesh(geometry, material) : new THREE.LineSegments(geometry, material);
    o.renderOrder = 9;
    o.raycast = () => {};
    group.add(o);
    return o;
  };
  const material = color => new THREE.LineBasicMaterial({ color, transparent: true, depthTest: false, depthWrite: false });
  const circle = dashed => {
    const v = [];
    for (let i = 0; i < 96; i += dashed ? 3 : 1) for (const n of [i, i + 1]) {
      const a = n * Math.PI / 48;
      v.push(Math.cos(a), 0, Math.sin(a));
    }
    return marker(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(v, 3)),
                  material(dashed ? 0xffffff : 0x82d5ce));
  };
  const rim = circle(false), core = circle(true);
  const dot = marker(new THREE.SphereGeometry(0.5, 16, 12),
    new THREE.MeshBasicMaterial({ color: 0xffffff, depthTest: false, depthWrite: false, transparent: true }), true);
  const stem = marker(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3(1, 0, 0)]),
                      material(0xffffff));
  stem.material.opacity = 0.6;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 512;
  const context = canvas.getContext('2d'), mask = new THREE.CanvasTexture(canvas);
  mask.generateMipmaps = false;
  mask.minFilter = THREE.LinearFilter;
  const preview = marker(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: mask, transparent: true,
    depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, side: THREE.DoubleSide }), true);
  preview.rotation.x = -Math.PI / 2;
  preview.visible = false;
  preview.renderOrder = 7;

  function begin(root, g, stroke) {
    const width = g.x1 - g.x0, depth = g.y1 - g.y0;
    context.resetTransform();
    context.clearRect(0, 0, canvas.width, canvas.height);
    context.scale(canvas.width / width, canvas.height / depth);
    context.translate(-g.x0, -g.y0);
    context.strokeStyle = '#fff';
    context.lineCap = 'round';
    context.lineWidth = stroke.size[0];
    preview.material.color.setHex(stroke.layer === 'earth' ? 0x684d35 : 0x62814b);
    preview.material.opacity = stroke.strength * 0.7;
    preview.scale.set(width, depth, 1);
    preview.position.set((g.x0 + g.x1) / 2, g.z1, (g.y0 + g.y1) / 2);
    preview.visible = true;
    group.matrix.copy(root.matrixWorld);
  }
  function segment(a, b) {
    context.beginPath();
    context.moveTo(...a);
    context.lineTo(...b);
    context.stroke();
    mask.needsUpdate = true;
  }
  function draw(root, centre, anchor, brush, holding) {
    group.visible = Boolean(root && anchor);
    if (!group.visible) return;
    group.matrixAutoUpdate = false;
    group.matrix.copy(root.matrixWorld);
    group.matrixWorldNeedsUpdate = true;
    const z = paintRequest(root.userData.source.added.generated).ground.z1, radius = brush.size / 2;
    const [x, y] = centre ?? anchor;
    rim.position.set(x, z, y);
    rim.scale.setScalar(radius);
    core.position.copy(rim.position);
    core.scale.setScalar(radius * brush.hardness / 100);
    core.visible = brush.hardness > 0 && brush.hardness < 100;
    stem.position.set(anchor[0], z, anchor[1]);
    stem.scale.x = radius;
    dot.position.set(anchor[0] + radius, z, anchor[1]);
    dot.visible = stem.visible = !holding;
    // Keep the grip on its own radius when the hover outline follows the pointer.
    stem.material.opacity = centre && centre !== anchor ? 0.35 : 0.65;
    scaleMarker(dot, camera, dot.position.clone().applyMatrix4(root.matrixWorld));
    dot.scale.multiplyScalar(0.85);
  }
  function near(root, e) {
    if (!group.visible || !dot.visible) return false;
    const p = projector()(dot.position.clone().applyMatrix4(root.matrixWorld));
    return p && Math.hypot(p[0] - e.clientX, p[1] - e.clientY) <= HANDLE_PICK;
  }
  return { draw, near, begin, segment, clear() { preview.visible = false; } };
}
