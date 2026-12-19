// The material view's stage (the asset library plan, 10.6; mock 5B; stage L4b): a sample of each use a material from
// pictures goes on, drawn in the page's Game look in the material as the Build writes it (the draft's or the saved
// one's page material: material_page.py), on the asset view's stage, lit by its light:
// - a wall panel, its face above a foot band a little proud of it (the band shows how the material repeats: both ways,
//   or along and fitted once up the band, as a dado on a made wall's band is);
// - a floor's patch, a slab, and a ground patch, flat on the stage.
// Each sample's texture coordinates are its own (the pattern starting at the face's foot and left end, or the patch's
// near left corner), so one repeat's box stands on it: an outline in the accent colour from that corner, with a white
// dot at its far corner that sizes the repeat when dragged (the Snap setting's step across, or continuous with Snap
// off), the hint line saying the repeat while it is held.
//
// createMaterialStage takes what it needs as one argument object (the stage's group, the camera and the scene's
// material tables, the page's projection); material_view.js makes it and tells it the material and the repeat.
import * as THREE from 'three';
import { scaledArrays } from './made_models.js';
import { scaleMarker } from './lights_view.js';
import { HANDLE_PICK } from './handles.js';

// the game's axes on the page's (x, y up, z): game x, y, z are the page's x, z, y
const P = (x, y, z) => new THREE.Vector3(x, z, y);
const ACCENT = 0x82d5ce, WHITE = 0xffffff, LIT = 0xffe27a;
// the samples, game units (x along, y toward the camera, z up): a wall panel at the back, its face toward +y, a foot
// band two tiles high (as tall as most bands of the game's breaking walls) two units proud; a floor's patch and a
// ground patch in front
export const BAND = 192;
const WALL = { x0: -288, x1: 288, y0: -208, y1: -192, z0: 0, z1: 480 };
const FLOOR = { x0: -288, x1: -24, y0: -120, y1: 216, z0: 0, z1: 16 };
const GROUND = { x0: 24, x1: 288, y0: -120, y1: 216, z0: -5, z1: 3 };
export const SAMPLES_BOX = [-288, -208, -5, 288, 216, 480];
/** The three samples' boxes (game units), by name: where `mapmaker shots asset` takes each near. */
export const SAMPLES = { wall: WALL, floor: FLOOR, ground: GROUND };

export function createMaterialStage({ stage, camera, projector, material, materialCache, materialKey, track }) {
  const group = new THREE.Group(); group.name = 'material samples'; group.visible = false;
  stage.add(group);
  const holding = new THREE.MeshStandardMaterial({ color: 0x6a7378, roughness: 1 });
  // ---- the samples' faces: each a list of quads, game units, its texture coordinates worked out from the repeat
  // a quad: corners [a, b, c, d] counter-clockwise seen from outside, its normal, and how its u and v run
  const quads = { wall: [], band: [], floor: [], ground: [] };
  function box(list, b, uvOf, skipBottom = true) {
    const { x0, x1, y0, y1, z0, z1 } = b;
    const faces = [
      [[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1], [0, 1, 0]],       // front (+y)
      [[x1, y0, z0], [x0, y0, z0], [x0, y0, z1], [x1, y0, z1], [0, -1, 0]],      // back
      [[x1, y1, z0], [x1, y0, z0], [x1, y0, z1], [x1, y1, z1], [1, 0, 0]],       // right end
      [[x0, y0, z0], [x0, y1, z0], [x0, y1, z1], [x0, y0, z1], [-1, 0, 0]],      // left end
      [[x0, y1, z1], [x1, y1, z1], [x1, y0, z1], [x0, y0, z1], [0, 0, 1]],       // top
    ];
    if (!skipBottom) faces.push([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [0, 0, -1]]);
    for (const f of faces) {
      // (its corners turned counter-clockwise seen from outside: their winding's normal its own)
      const [a, b, c] = f, e1 = b.map((v, i) => v - a[i]), e2 = c.map((v, i) => v - a[i]);
      const n = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]];
      const corners = n[0] * f[4][0] + n[1] * f[4][1] + n[2] * f[4][2] > 0 ? f.slice(0, 4) : f.slice(0, 4).reverse();
      list.push({ corners, normal: f[4], uvOf });
    }
  }
  // (each face's u and v, game units over the repeat [ru, rv]: along its run, and up it or away from the camera)
  const along = (o, ru, rv) => p => [(p[0] - o[0]) / ru, -(p[2] - o[2]) / rv];
  const flat = (o, ru, rv) => p => [(p[0] - o[0]) / ru, (o[1] - p[1]) / rv];
  const side = (o, ru, rv) => p => [(p[1] - o[1]) / ru, -(p[2] - o[2]) / rv];
  let repeat = [192, 192], mapping = 'tile';
  const faceOf = (n, o, ru, rv) => (Math.abs(n[2]) > 0.5 ? flat(o, ru, rv) : Math.abs(n[0]) > 0.5 ? side(o, ru, rv) : along(o, ru, rv));
  function layout() {
    for (const k of Object.keys(quads)) quads[k].length = 0;
    const [ru, rv] = repeat;
    // the wall's face above the band: the pattern's foot at the band's top, its left end at the wall's
    const wallFace = n => faceOf(n, [WALL.x0, WALL.y1, BAND], ru, rv);
    box(quads.wall, { ...WALL, z0: BAND }, wallFace);
    // the band: both ways, the pattern from its foot; along, fitted once up its height, its foot at the band's foot
    const bandUv = n => (mapping === 'along' && Math.abs(n[2]) < 0.5
      ? (Math.abs(n[0]) > 0.5 ? p => [(p[1] - WALL.y1) / ru, 1 - p[2] / BAND] : p => [(p[0] - WALL.x0) / ru, 1 - p[2] / BAND])
      : faceOf(n, [WALL.x0, WALL.y1, 0], ru, rv));
    box(quads.band, { ...WALL, y1: WALL.y1 + 2, z1: BAND }, bandUv);
    box(quads.floor, FLOOR, n => faceOf(n, [FLOOR.x0, FLOOR.y1, FLOOR.z1], ru, rv));
    box(quads.ground, GROUND, n => faceOf(n, [GROUND.x0, GROUND.y1, GROUND.z1], ru, rv));
  }
  // a sample's geometry from its quads (the page's triangles with the Build's corner frames: made_models.scaledArrays)
  function geometryOf(list) {
    const base = { positions: [], normals: [], uvs: [] };
    for (const q of list) {
      const uv = q.uvOf(q.normal);
      // (two triangles a quad, their corners in the page's axes as it draws a front)
      for (const tri of [[0, 1, 2], [0, 2, 3]]) {
        for (const k of tri) {
          const p = q.corners[k];
          base.positions.push(p[0], p[2], p[1]); base.normals.push(q.normal[0], q.normal[2], q.normal[1]);
          base.uvs.push(...uv(p));
        }
      }
    }
    // (the page's axes swap y and z, which turns a front's corners the other way: reversed, as a page mesh's are)
    for (let t = 0; t < base.positions.length / 9; t++) {
      for (const [arr, w] of [[base.positions, 3], [base.normals, 3], [base.uvs, 2]]) {
        const a = arr.slice((3 * t + 1) * w, (3 * t + 2) * w), b = arr.slice((3 * t + 2) * w, (3 * t + 3) * w);
        arr.splice((3 * t + 1) * w, w, ...b); arr.splice((3 * t + 2) * w, w, ...a);
      }
    }
    const out = scaledArrays(base, [1, 1, 1]);
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(out.positions, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(out.normals, 3));
    g.setAttribute('tangent', new THREE.Float32BufferAttribute(out.tangents, 4));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(out.uvs, 2));
    // (the game look's programs read a vertex colour: white, as a made piece's)
    g.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(4 * out.positions.length / 3).fill(255), 4, true));
    g.computeBoundingSphere();
    return g;
  }
  const meshes = {};
  for (const k of Object.keys(quads)) {
    const m = new THREE.Mesh(new THREE.BufferGeometry(), holding);
    m.castShadow = true; m.receiveShadow = true; m.raycast = () => {}; m.name = `${k} sample`;
    meshes[k] = m; group.add(m);
  }
  function rebuild() {
    layout();
    for (const [k, m] of Object.entries(meshes)) { m.geometry.dispose(); m.geometry = geometryOf(quads[k]); }
    drawBoxes();
  }

  // ---- the material: its page record's id in the scene's tables, made as a placed piece's are
  let drawnId = null;
  async function setMaterial(id) {
    drawnId = id;
    if (!id) { for (const m of Object.values(meshes)) m.material = holding; return; }
    const [key, tint] = materialKey({}, id);
    track(materialCache, key, () => material(id, tint));
    let mat = null;
    try { mat = await materialCache.get(key); } catch { mat = null; }
    if (drawnId !== id) return;
    for (const m of Object.values(meshes)) m.material = mat ?? holding;
  }

  // ---- one repeat's box on each sample, and its white dot
  const boxLines = new THREE.Group(); boxLines.name = 'repeat boxes'; group.add(boxLines);
  const lineMaterial = new THREE.LineBasicMaterial({ color: ACCENT, transparent: true, opacity: 0.95, depthTest: false });
  const dots = [];
  for (const which of ['wall', 'floor', 'ground']) {
    const mat = new THREE.MeshBasicMaterial({ color: WHITE, depthTest: false, transparent: true });
    const dot = new THREE.Mesh(new THREE.SphereGeometry(0.5, 16, 12), mat);
    dot.renderOrder = 10; dot.raycast = () => {}; dot.userData = { which, mat };
    dots.push(dot); group.add(dot);
  }
  // (each sample's corner the pattern starts from, its plane and the ways its u and v run on the page)
  const corners = {
    wall: { at: [WALL.x0, WALL.y1 + 0.6, BAND], u: [1, 0, 0], v: [0, 0, 1] },
    floor: { at: [FLOOR.x0, FLOOR.y1, FLOOR.z1 + 0.6], u: [1, 0, 0], v: [0, -1, 0] },
    ground: { at: [GROUND.x0, GROUND.y1, GROUND.z1 + 0.6], u: [1, 0, 0], v: [0, -1, 0] },
  };
  const pointOf = (c, a, b) => c.at.map((x, i) => x + c.u[i] * a + c.v[i] * b);
  let boxesShown = true, hot = null;
  function drawBoxes() {
    for (const child of [...boxLines.children]) { boxLines.remove(child); child.geometry.dispose(); }
    const [ru, rv] = repeat;
    for (const dot of dots) {
      const c = corners[dot.userData.which];
      const pts = [[0, 0], [ru, 0], [ru, rv], [0, rv], [0, 0]].map(([a, b]) => P(...pointOf(c, a, b)));
      const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), lineMaterial);
      line.renderOrder = 9; line.raycast = () => {};
      boxLines.add(line);
      dot.position.copy(P(...pointOf(c, ru, rv)));
    }
    boxLines.visible = boxesShown;
    for (const dot of dots) dot.visible = boxesShown;
  }

  // ---- a dot dragged: its plane, the point under the pointer on it, the move along the sample's u and v
  const ray = new THREE.Raycaster();
  function planeHit(dot, x, y, rect) {
    const c = corners[dot.userData.which];
    const ndc = new THREE.Vector2(((x - rect.left) / rect.width) * 2 - 1, -((y - rect.top) / rect.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const normal = P(...[0, 1, 2].map(i => c.u[(i + 1) % 3] * c.v[(i + 2) % 3] - c.u[(i + 2) % 3] * c.v[(i + 1) % 3]));
    const plane = new THREE.Plane().setFromNormalAndCoplanarPoint(normal.normalize(), P(...c.at));
    const hit = ray.ray.intersectPlane(plane, new THREE.Vector3());
    if (!hit) return null;
    const d = [hit.x - P(...c.at).x, hit.z - P(...c.at).z, hit.y - P(...c.at).y];        // (game axes)
    return [d[0] * c.u[0] + d[1] * c.u[1] + d[2] * c.u[2], d[0] * c.v[0] + d[1] * c.v[1] + d[2] * c.v[2]];
  }
  /** The dot under the pointer (screen x, y), or null. */
  function dotNear(x, y) {
    if (!group.visible || !boxesShown) return null;
    const project = projector();
    return dots.map(d => { const s = project(d.position); return s && { d, k: Math.hypot(s[0] - x, s[1] - y) }; })
      .filter(c => c && c.k <= HANDLE_PICK + 2).sort((a, b) => a.k - b.k)[0]?.d ?? null;
  }

  return {
    /** The samples shown (a material open) or put away. */
    show(on) { group.visible = Boolean(on); if (on) rebuild(); },
    /** The material and how it repeats: its page material's id (null: a plain grey while it is made), its repeat
     *  [along, up] in game units and its mapping (tile | along). */
    draw({ id = drawnId, repeat: r = repeat, mapping: m = mapping } = {}) {
      const moved = JSON.stringify(r) !== JSON.stringify(repeat) || m !== mapping;
      repeat = [...r]; mapping = m;
      if (moved || !meshes.wall.geometry.attributes.position) rebuild();
      if (id !== drawnId) void setMaterial(id);
    },
    /** The repeat boxes and their dots shown (the Views list's switch). */
    setBoxes(on) { boxesShown = Boolean(on); drawBoxes(); },
    get boxes() { return boxesShown; },
    dotNear, planeHit,
    /** A dot lit (held or under the pointer), or none. */
    light(dot) { hot = dot; for (const d of dots) d.userData.mat.color.setHex(d === hot ? LIT : WHITE); },
    /** Each frame: the dots kept a size on the screen. */
    tick() { if (!group.visible) return; for (const d of dots) scaleMarker(d, camera, d.position); },
    /** The test hooks' look: each dot's place on the screen, and the material drawn. */
    info: () => ({ id: drawnId, repeat: [...repeat], mapping, boxes: boxesShown,
                   dots: Object.fromEntries(dots.map(d => [d.userData.which, projector()(d.position)])),
                   drawn: Object.values(meshes).every(m => m.material !== holding) }),
    meshes,
  };
}
