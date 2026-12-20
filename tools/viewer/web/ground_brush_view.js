// One set of markers across documents. Keep the size grip at the last dab or patch centre so it
// can actually be caught. During a stroke the temporary footprint is a mask on that top alone.
import * as THREE from 'three';
import { scaleMarker } from './lights_view.js';
import { HANDLE_PICK } from './handles.js';
import { paintRequest, scatterSegment } from './ground_brush.js';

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
  const circle = (dashed, square = false) => {
    const v = [];
    for (let i = 0; i < 96; i += dashed ? 3 : 1) for (const n of [i, i + 1]) {
      const a = n * Math.PI / 48;
      const x = Math.cos(a), y = Math.sin(a), d = square ? Math.max(Math.abs(x), Math.abs(y)) : 1;
      v.push(x / d, 0, y / d);
    }
    return marker(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(v, 3)),
                  material(dashed ? 0xffffff : 0x82d5ce));
  };
  const round = [circle(false), circle(true)], box = [circle(false, true), circle(true, true)];
  const dot = marker(new THREE.SphereGeometry(0.5, 16, 12),
    new THREE.MeshBasicMaterial({ color: 0xffffff, depthTest: false, depthWrite: false, transparent: true }), true);
  const stem = marker(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3(1, 0, 0)]),
                      material(0xffffff));
  stem.material.opacity = 0.6;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 512;
  const context = canvas.getContext('2d'), mask = new THREE.CanvasTexture(canvas);
  mask.colorSpace = THREE.SRGBColorSpace;
  mask.generateMipmaps = false;
  mask.minFilter = THREE.LinearFilter;
  const preview = marker(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: mask, transparent: true,
    depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, side: THREE.DoubleSide }), true);
  preview.rotation.x = -Math.PI / 2;
  preview.visible = false;
  preview.renderOrder = 7;

  let operation, scatter, angle, rx, ry, pattern, mapping;
  const pieces = [];
  function clear() {
    preview.visible = false;
    for (const p of pieces) { world.remove(p); p.geometry.dispose(); }
    pieces.length = 0;
  }
  function begin(root, g, stroke, joined = null, picture = null) {
    clear();
    if (joined) {
      const boxes = joined.map(({ top: t, offset: [x, y] }) => [x + t.x0, y + t.y0, x + t.x1, y + t.y1]);
      g = { ...g, x0: Math.min(...boxes.map(b => b[0])), y0: Math.min(...boxes.map(b => b[1])),
        x1: Math.max(...boxes.map(b => b[2])), y1: Math.max(...boxes.map(b => b[3])) };
    }
    operation = stroke;
    scatter = {};
    angle = stroke.turn * Math.PI / 180;
    rx = stroke.size[0] / 2;
    ry = stroke.size[1] / 2;
    const width = g.x1 - g.x0, depth = g.y1 - g.y0;
    context.resetTransform();
    context.clearRect(0, 0, canvas.width, canvas.height);
    context.scale(canvas.width / width, canvas.height / depth);
    context.translate(-g.x0, -g.y0);
    // A quick preview from the swatch while dragging. The full-resolution, feathered
    // images replace it only after the server has accepted the stroke.
    pattern = picture ? context.createPattern(picture.image, 'repeat') : null;
    if (pattern) mapping = context.getTransform().rotate(picture.turn)
      .scale(picture.u / picture.image.naturalWidth, picture.v / picture.image.naturalHeight);
    context.strokeStyle = pattern ?? '#fff';
    context.lineCap = 'round';
    context.fillStyle = pattern ?? '#fff';
    context.lineWidth = 2;
    const colour = stroke.layer === 'earth' ? 0x684d35 : stroke.layer === 'leaves' ? 0xb3954a : 0x62814b;
    preview.material.color.setHex(pattern ? 0xffffff : stroke.layer === 'texture' ? 0x82d5ce : colour);
    preview.material.opacity = stroke.strength * 0.7;
    preview.scale.set(width, depth, 1);
    preview.position.set((g.x0 + g.x1) / 2, g.z1, (g.y0 + g.y1) / 2);
    preview.visible = !joined && !g.geometry;
    if (g.geometry) {
      const geometry = new THREE.BufferGeometry(), position = g.geometry.attributes.position;
      const uv = new THREE.BufferAttribute(new Float32Array(2 * position.count), 2);
      for (let i = 0; i < position.count; i++) uv.setXY(i, (position.getX(i) - g.x0) / width, 1 - (position.getZ(i) - g.y0) / depth);
      geometry.setAttribute('position', position);
      geometry.setAttribute('uv', uv);
      const p = new THREE.Mesh(geometry, preview.material);
      p.matrix.copy(root.matrixWorld);
      p.matrixAutoUpdate = false;
      p.renderOrder = preview.renderOrder;
      p.raycast = () => {};
      world.add(p);
      pieces.push(p);
    }
    for (const { frame, top: t, offset: [x, y] } of joined ?? []) {
      const geometry = new THREE.PlaneGeometry(t.x1 - t.x0, t.y1 - t.y0);
      const uv = geometry.attributes.uv;
      for (let i = 0; i < uv.count; i++) uv.setXY(i,
        (x + t.x0 + uv.getX(i) * (t.x1 - t.x0) - g.x0) / width,
        1 - (y + t.y0 + (1 - uv.getY(i)) * (t.y1 - t.y0) - g.y0) / depth);
      const p = new THREE.Mesh(geometry, preview.material);
      p.position.set((t.x0 + t.x1) / 2, t.z1, (t.y0 + t.y1) / 2);
      p.rotation.x = -Math.PI / 2;
      p.updateMatrix();
      p.matrix.premultiply(frame.matrixWorld);
      p.matrixAutoUpdate = false;
      p.renderOrder = preview.renderOrder;
      p.raycast = () => {};
      world.add(p);
      pieces.push(p);
    }
    group.matrix.copy(root.matrixWorld);
  }
  function sweep(a, b) {
    context.save();
    context.translate(...a);
    context.rotate(angle);
    context.scale(rx, ry);
    // Keep one texture frame across every segment and dab, independent of the brush angle.
    if (pattern) pattern.setTransform(context.getTransform().inverse().multiply(mapping));
    const dx = b[0] - a[0], dy = b[1] - a[1], c = Math.cos(angle), s = Math.sin(angle);
    const u = (dx * c + dy * s) / rx, v = (dy * c - dx * s) / ry;
    context.beginPath();
    if (operation.shape === 'rectangle') {
      // The convex hull of two translated, axis-aligned footprints.
      const x = Math.sign(u) || 1, y = Math.sign(v) || 1;
      context.moveTo(-x, -y);
      for (const p of [[x,-y], [u+x,v-y], [u+x,v+y], [u-x,v+y], [-x,y]]) context.lineTo(...p);
      context.fill();
    } else if (!u && !v) {
      context.arc(0, 0, 1, 0, Math.PI * 2);
      context.fill();
    } else {
      context.moveTo(0, 0);
      context.lineTo(u, v);
      context.stroke();
    }
    context.restore();
  }
  function segment(a, b, first = false, index = 0) {
    if (operation.scatter) scatterSegment(operation, scatter, a, b, first, index, p => sweep(p, p));
    else sweep(a, b);
    mask.needsUpdate = true;
  }
  function draw(root, centre, anchor, brush, holding, height) {
    group.visible = Boolean(root && anchor);
    if (!group.visible) return;
    group.matrixAutoUpdate = false;
    group.matrix.copy(root.matrixWorld);
    group.matrixWorldNeedsUpdate = true;
    const z = centre?.[2] ?? anchor[2] ?? height ?? paintRequest(root.userData.source.added.generated).ground.z1, radius = brush.size / 2;
    const [x, y] = centre ?? anchor;
    const rect = ['rectangle', 'square'].includes(brush.shape);
    const depth = ['rectangle', 'ellipse'].includes(brush.shape) ? brush.depth / 2 : radius;
    for (const line of rect ? round : box) line.visible = false;
    const [rim, core] = rect ? box : round;
    rim.visible = true;
    rim.position.set(x, z, y);
    rim.rotation.y = core.rotation.y = -brush.turn * Math.PI / 180;
    rim.scale.set(radius, 1, depth);
    core.position.copy(rim.position);
    core.scale.copy(rim.scale).multiplyScalar(brush.hardness / 100);
    core.visible = brush.hardness > 0 && brush.hardness < 100;
    stem.position.set(anchor[0], anchor[2] ?? height ?? z, anchor[1]);
    stem.scale.x = radius;
    stem.rotation.y = rim.rotation.y;
    dot.position.set(anchor[0] + radius * Math.cos(rim.rotation.y), stem.position.y, anchor[1] - radius * Math.sin(rim.rotation.y));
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
  return { draw, near, begin, segment, clear };
}
