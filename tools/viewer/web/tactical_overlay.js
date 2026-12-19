// All points stay in three.js coordinates here. One surface for every floor that can be picked.
import * as THREE from 'three';
import { floorQuad } from './view_layout.js';
import { samePlace, stackOf, stepIn } from './pick_stack.js';
import { reachBatches } from './tactical_area.js';

function dispose(group) {
  group.traverse(obj => { obj.geometry?.dispose(); obj.material?.dispose(); });
  group.clear();
}

function surface(points, color, opacity) {
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(points, 3));
  return new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color, opacity, transparent: true,
    depthWrite: false, toneMapped: false, side: THREE.DoubleSide }));
}

function line(group, points, color, dashed = false) {
  const geometry = new THREE.BufferGeometry().setFromPoints(points);
  const opts = { color, toneMapped: false, depthWrite: false, transparent: true };
  const stroke = new THREE.Line(geometry, dashed ? new THREE.LineDashedMaterial({ ...opts, dashSize: 12, gapSize: 8 })
    : new THREE.LineBasicMaterial(opts));
  if (dashed) stroke.computeLineDistances();
  group.add(stroke);
}

export function createTacticalOverlay({ camera, world, rayAt, chosenStorey }) {
  const tint = new THREE.Group();
  const layer = new THREE.Group(), base = new THREE.Group(), pins = new THREE.Group(), outline = new THREE.Group();
  layer.add(base, tint, pins, outline);
  let grid, rows, floor, records, stepped;
  const place = (x,y) => ({ x,y,camera:camera.matrixWorld.elements.map(v => v.toFixed(2)).join(',') });
  const V = THREE.Vector3;
  function quad(t) {
    const row = rows.get(String(t));
    return floorQuad(row?.location ? row : { tile: t, normal: [0,0,1], location: [0,0,grid.corner[2] + t[2]*64] },
                     grid.corner, grid.size, 3).map(p => new V(...p));
  }
  function middle(t) {
    const q = quad(t);
    return q[0].lerp(q[2], .5);
  }
  function visible(row) {
    const storey = chosenStorey(row.location[0], row.location[1]);
    return !storey || row.location[2] < storey.z + 64;
  }
  function show(g, data) {
    grid = g; rows = data; stepped = null;
    dispose(base); dispose(pins); dispose(outline);
    if (!layer.parent) world.add(layer);
    const vertices = [];
    records = [];
    for (const row of data.values()) {
      if (!row.location || !visible(row)) continue;
      records.push(row);
      const q = quad(row.tile);
      for (const i of [0,1,2,0,2,3]) vertices.push(...q[i].toArray());
    }
    floor = surface(vertices, 0x73e5e0, .045);
    base.add(floor);
    layer.updateMatrixWorld(true);
  }
  function pick(x, y) {
    if (!floor) return null;
    if (stepped && samePlace(stepped.place, place(x,y))) return stepped.tile;
    stepped = null;
    const ray = rayAt(x, y), hit = ray.intersectObject(floor)[0];
    if (hit) return records[Math.floor(hit.faceIndex / 2)].tile;
    return null;
  }
  function step(x, y, dir) {
    if (!floor) return null;
    const here = place(x,y);
    const hits = rayAt(x,y).intersectObject(floor).map(hit => ({
      distance:hit.distance, tile:records[Math.floor(hit.faceIndex / 2)].tile,
    }));
    const stack = stackOf(hits, h => h.tile.join(','));
    if (!stack.length) return null;
    const at = stepped && samePlace(stepped.place, here) ? stack.findIndex(h => h.tile === stepped.tile) : 0;
    const tile = stack[stepIn(stack.length, dir, at)]?.tile;
    stepped = { place:here, tile };
    return tile;
  }
  function mark(t, color, dotted = false, lift = 0) {
    if (!t) return;
    const row = rows.get(String(t));
    if (row?.location && !visible(row)) return;
    const q = quad(t);
    if (lift) {
      const anchor = middle(t);
      line(pins, [anchor, anchor.clone().add(new V(0, lift * grid.size[2], 0))], color, true);
      for (const p of q) p.y = anchor.y + lift * grid.size[2];
    }
    line(pins, [...q, q[0]], color, dotted);
    if (!dotted) pins.add(surface([0,1,2,0,2,3].flatMap(i => q[i].toArray()), color, .25));
  }
  function shield(row, side, active) {
    const [dx, dz] = side.direction, across = new V(-dz, 0, dx);
    const at = middle(row.tile).add(new V(dx*44, 0, dz*44));
    const pos = (x, y) => at.clone().addScaledVector(across, x).add(new V(0, y, 0));
    const color = active ? 0x72ffd5 : 0x92d3ff;
    const badge = new THREE.Group();
    badge.position.copy(at).y += 22;
    badge.userData.faceCamera = true;
    pins.add(badge);
    const q = [new V(-14,13), new V(14,13), new V(12,-4), new V(0,-15), new V(-12,-4)];
    const indices = [0,1,2,0,2,3,0,3,4];
    const backing = surface(indices.flatMap(i => q[i].clone().multiplyScalar(1.17).toArray()), 0x10212b, .95);
    backing.position.z = -.5; badge.add(backing);
    line(badge, [...q,q[0]], color);
    const filled = side.height === 'low' ? [new V(-13,2), new V(13,2), ...q.slice(2)] : q;
    badge.add(surface(indices.flatMap(i => filled[i].toArray()), color, 1));
    // Draw the whole badge over scenery, keeping the strip below on the tile edge.
    badge.renderOrder = 9;
    for (const part of badge.children) part.material.depthTest = false;
    const edge = [pos(-36,3),pos(36,3),pos(36,active ? 11 : 6),pos(-36,active ? 11 : 6)];
    pins.add(surface([0,1,2,0,2,3].flatMap(i => edge[i].toArray()), color, 1));
  }
  function arrow(a, b, color, dashed = false) {
    const d = b.clone().sub(a).normalize(), right = new V(-d.z, 0, d.x).normalize();
    if (!right.lengthSq()) right.set(1, 0, 0);
    const head = a.clone().lerp(b, .68), tail = head.clone().addScaledVector(d,-25);
    if (!dashed) {
      const edge = [a.clone().addScaledVector(right, -2), a.clone().addScaledVector(right, 2),
                    b.clone().addScaledVector(right, 2), b.clone().addScaledVector(right, -2)];
      pins.add(surface([0,1,2,0,2,3].flatMap(i => edge[i].toArray()), color, 1));
    }
    line(pins, [a,b], color, dashed);
    if (!dashed) pins.add(surface([head,tail.clone().addScaledVector(right,10),tail.addScaledVector(right,-10)]
      .flatMap(p => p.toArray()), color, 1));
  }
  // The two standing pins remain distinct from the dashed firing square, including from above.
  function pin(t, color, lift = 0, role = null) {
    if (!t) return;
    const row = rows.get(String(t));
    if (!row?.location || !visible(row)) return;
    const p = middle(t); p.y += lift * grid.size[2];
    const top = p.clone(); top.y += 55;
    line(pins,[p,top],color);
    const dot = new THREE.Group();
    dot.position.copy(top); dot.userData.faceCamera = true; dot.userData.role = role;
    for (const [size, shade] of [[13,0x0c1921],[9,color]]) {
      const mesh = new THREE.Mesh(new THREE.CircleGeometry(size,20), new THREE.MeshBasicMaterial({color:shade,toneMapped:false}));
      mesh.position.z = size === 9 ? 1 : 0; dot.add(mesh);
    }
    pins.add(dot);
  }
  function markerAt(x, y, canvas) {
    const rect = canvas.getBoundingClientRect();
    let nearest = 22, role = null;
    for (const dot of pins.children) {
      if (!dot.userData.role) continue;
      const p = dot.getWorldPosition(new V()).project(camera);
      if (Math.abs(p.z) > 1) continue;
      const distance = Math.hypot(x - rect.left - (1 + p.x) * rect.width / 2, y - rect.top - (1 - p.y) * rect.height / 2);
      if (distance < nearest) { nearest = distance; role = dot.userData.role; }
    }
    return role;
  }
  function shot(r, shooter, target, fromLift, toLift) {
    const standing = middle(shooter), end = middle(target);
    standing.y += 38 + fromLift * grid.size[2];
    end.y += 38 + toLift * grid.size[2];
    if (r.los === 'blocked') arrow(standing, end, 0xff8c7c, true);
    if (!r.firingTile) return;
    if (r.shooterLean === 'none') return arrow(standing, end, 0x83ffee);
    const start = middle(r.firingTile); start.y += 38;
    mark(r.firingTile, 0x8dfce2, true);
    line(pins,[standing,start],0x9df3ea,true);
    if (!r.standingVisible) line(pins,[standing,end],0xd48773,true);
    arrow(start, end, 0x83ffee);
  }
  function draw(row, applied, result, occupied, shooter, fromLift, toLift) {
    dispose(pins);
    if (shooter) {
      mark(shooter, 0x78eee1, false, fromLift);
      pin(shooter, 0x78eee1, fromLift, 'shooter');
      if (result && row) shot(result, shooter, row.tile, fromLift, toLift);
    }
    if (occupied) mark(occupied, 0xff7b79, true);
    if (!row || row.location && !visible(row)) return;
    mark(row.tile, 0xffca70, false, toLift);
    if (row.status === 'stop') pin(row.tile, 0xffca70, toLift, 'target');
    if (toLift) return;
    for (const side of row.faces) shield(row, side, applied === side.face);
    if (!shooter) for (const link of row.links ?? []) line(pins, [middle(row.tile), middle(link.to)], 0xc5d9eb, true);
  }
  // The asset view's Tiles view (asset_tiles_view.js): a model's forecast with the Inspect marks, every tile at once:
  // filled solid red, filled in part dotted red, a floor on the model teal, each side's cover a shield, a gap amber.
  function forecast(cells) {
    dispose(pins);
    for (const c of cells) {
      if (c.filled) mark(c.tile, 0xff7b79);
      else if (c.partly) mark(c.tile, 0xff7b79, true);
      if (c.floor) mark(c.tile, 0x73e5e0);
      if (c.gap) mark(c.tile, 0xffc069, true);
      const row = rows.get(String(c.tile));
      for (const side of c.faces ?? []) shield(row, side, false);
    }
  }
  function paint(tiles) {
    dispose(tint);
    const batches = reachBatches(tiles, t => {
      const row = rows.get(String(t));
      return row?.location && visible(row) ? quad(t) : null;
    });
    for (const [color, points] of batches) tint.add(surface(points, color, .42));
  }
  function route(start, end, trip) {
    dispose(pins); dispose(outline);
    pin(start, 0x78eee1); pin(end, 0xffca70);
    mark(start, 0x78eee1); mark(end, 0xffca70);
    for (const part of trip?.legs ?? []) for (const step of part.steps) {
      const a = middle(step.start), b = middle(step.to);
      a.y += 12; b.y += 12;
      arrow(a, b, step.action === 'plain' ? 0x85ffe1 : 0xffc069);
      if (step.to[2] !== step.start[2]) mark(step.to, 0xffc069, true);
    }
  }
  function highlight(root) {
    dispose(outline);
    if (root) outline.add(new THREE.BoxHelper(root, 0xffce73));
  }
  function clear() {
    stepped = null; world.remove(layer); dispose(tint); dispose(base); dispose(pins); dispose(outline); floor = rows = records = grid = null;
  }
  function orient(camera) {
    for (const child of pins.children) if (child.userData.faceCamera) child.quaternion.copy(camera.quaternion);
  }
  return { show, pick, step, markerAt, orient, draw, clear, highlight, route, paint, forecast };
}
