// A model's own collision boxes in the asset view (the asset library's stage C1): while the edit's collision mode is
// own ("My boxes") and the Collision view is on (Shift+O), the edit's boxes are drawn on the stage over the faint model,
// the picked one in the accent colour. A click picks a box (Ctrl+wheel steps through those under the cursor, nearest
// first), a click on nothing or Esc lets it go; the picked box takes the controls every thing in a view takes
// (UI-GUIDELINES.md, section 2's table): the view's gizmo (view_gizmo.js: G moves it, R turns it about the up axis to any
// angle with Snap off and by Snap's angle with it on, Shift+drag on an arrow drags off a copy), H its white handles on
// its six faces (a face dragged sizes it along its own axis, the opposite face staying, in Snap's steps), V neither, [
// and ] a quarter turn, Delete, Ctrl+C, Ctrl+X and Ctrl+V (the copy beside the one copied); every change one undo step of
// the asset's edit (asset_view.js edit), saved with its Save. The Collision fold's rows (`rows`): the boxes in a line,
// Add box (a tile across at the model's middle), Start from… (the filled boxes or the file's helpers, as boxes of the
// user's own: asset_collision_page.py) and the picked box's numbers (its centre from the pivot, its sides and its turn,
// on the stage at the edit's size), typed under the Snap rule, with Duplicate and Delete. The rules are
// asset_boxes_rules.js'; the server works out the solids, what the boxes close and the forecast of the tiles (`draft`).
//
// createAssetBoxes is made by the asset view (asset_view.js) and given what it needs of it as one argument object.
import * as THREE from 'three';
import { call } from './api.js';
import { besideBox, boxWords, boxesLine, faces, fieldsOf, movedBox, newBox, onStage, sizedBox, turnedBox, typedBox, withBoxes,
         MOST } from './asset_boxes_rules.js';
import { fileBox } from './asset_view_rules.js';
import { createViewGizmo } from './view_gizmo.js';
import { HANDLE_PICK } from './handles.js';
import { scaleMarker } from './lights_view.js';
import { draggedLength, typedLength } from './size_rules.js';
import { moveWords, stepsOf, stepWords, typedStep } from './snap_steps.js';
import { assetCollision, setAssetBoxes, snapMode } from './editor_state.js';

const P = (x, y, z) => new THREE.Vector3(x, z, y);
const ACCENT = 0x82d5ce, SOLID = 0x9be37a, HELD = 0xffe27a;

export function createAssetBoxes({ alongLine, camera, controls, edit, flashHint, hint, live, now, parent, picked: stagePicked, projector,
                                   render, renderer, restingHint, showView, viewport, world }) {
  let pickedBox = null, extra = null, clip = null, sizing = false, sizeDrag = null, hover = null, gizmoMode = 'translate';
  const layer = new THREE.Group(); layer.name = 'own boxes'; parent.add(layer);
  const unit = new THREE.BoxGeometry(1, 1, 1), edges = new THREE.EdgesGeometry(unit);
  const solidMaterial = new THREE.MeshBasicMaterial({ color: SOLID, transparent: true, opacity: 0.22, depthWrite: false, side: THREE.DoubleSide });
  const pickedMaterial = new THREE.MeshBasicMaterial({ color: ACCENT, transparent: true, opacity: 0.32, depthWrite: false, side: THREE.DoubleSide });
  const edgeMaterial = new THREE.LineBasicMaterial({ color: 0xb8f59a, transparent: true, opacity: 0.9 });
  const pickedEdges = new THREE.LineBasicMaterial({ color: ACCENT, transparent: true, opacity: 1, depthTest: false });

  const state = () => now();
  const editNow = () => state()?.edit ?? null;
  const drawnEdit = () => live() ?? editNow();      // (the asset view's edit with its own drag over it: drawn so)
  const own = () => editNow()?.collision?.mode === 'own';
  const boxes = () => (own() ? editNow().collision.boxes ?? [] : []);
  /** Whether the boxes are drawn and picked: the Collision view on a model whose edit is in mode own. */
  const active = () => Boolean(state()) && assetCollision && own();
  const writable = () => active() && !state().readOnly;
  // (the box as drawn: the edit's, with a drag's move, turn or size over it)
  function boxNow(k, copied = false) {
    const b = boxes()[k];
    if (!b || k !== pickedBox || !extra || Boolean(extra.copy) !== copied) return b;
    if (extra.size) return extra.size;
    if (extra.move) return movedBox(b, extra.move, editNow());
    if (extra.yaw) return turnedBox(b, extra.yaw * 360 / 65536);
    return b;
  }

  // ---- drawn: each box a mesh and its edges, on the stage at the edit's size and pivot
  function draw() {
    for (const c of [...layer.children]) layer.remove(c);
    const on = active();
    layer.visible = on;
    if (pickedBox != null && pickedBox >= boxes().length) pickedBox = null;
    if (on) {
      // (each box, and a Shift+drag's copy where the drag has it, the original staying)
      const drawn = boxes().map((_, k) => [k, false]);
      if (extra?.copy && pickedBox != null) drawn.push([pickedBox, true]);
      drawn.forEach(([k, copied]) => {
        const b = onStage(boxNow(k, copied), drawnEdit()), at = P(...b.centre), mine = k === pickedBox;
        const mesh = new THREE.Mesh(unit, mine ? pickedMaterial : solidMaterial);
        mesh.position.copy(at); mesh.scale.set(b.size[0], b.size[2], b.size[1]); mesh.rotation.y = -b.turn * Math.PI / 180;
        mesh.userData.box = copied ? null : k; mesh.renderOrder = mine ? 4 : 2;
        const lines = new THREE.LineSegments(edges, mine ? pickedEdges : edgeMaterial);
        lines.position.copy(mesh.position); lines.scale.copy(mesh.scale); lines.rotation.copy(mesh.rotation);
        lines.raycast = () => {}; lines.renderOrder = mine ? 10 : 3;
        layer.add(mesh, lines);
      });
    }
    setAssetBoxes(on ? { count: boxes().length, picked: pickedBox } : null);
    handlesLayer.visible = sizing && on && pickedBox != null;
    gizmo.place();
  }

  // ---- picking: a click on a box, Ctrl+wheel through those under the cursor, a click on nothing lets go
  const raycaster = new THREE.Raycaster();
  function hitsAt(x, y) {
    const rect = renderer.domElement.getBoundingClientRect();
    raycaster.setFromCamera(new THREE.Vector2((x - rect.left) / rect.width * 2 - 1, -(y - rect.top) / rect.height * 2 + 1), camera);
    layer.updateMatrixWorld(true);
    const seen = new Set();
    return raycaster.intersectObjects(layer.children.filter(o => o.isMesh && o.userData.box != null), false)
      .filter(h => !seen.has(h.object.userData.box) && seen.add(h.object.userData.box)).map(h => h.object.userData.box);
  }
  function pick(k, words = null) {
    if (sizeDrag) endSize(false);
    gizmo.cancel();
    pickedBox = k;
    draw();
    if (k != null) {
      if (gizmoMode === 'off' || gizmoMode === 'size') setSizing(gizmoMode === 'size');
      flashHint(words ?? `${boxWords(boxes()[k], k, editNow())} · G moves, R turns, H sizes it · Delete · Esc lets it go`);
    }
    render();
  }
  let down = null;
  renderer.domElement.addEventListener('pointerdown', e => {
    down = active() && e.button === 0 && !gizmo.busy() ? [e.clientX, e.clientY] : null;
  }, { capture: true });
  renderer.domElement.addEventListener('pointerup', e => {
    const was = down; down = null;
    if (!was || !active() || Math.hypot(e.clientX - was[0], e.clientY - was[1]) > 4 || gizmo.busy() || sizeDrag) return;
    if (stagePicked() !== 'model') return;      // (the stage's sun or test light took the click: asset_stage_light.js)
    const hits = hitsAt(e.clientX, e.clientY);
    if (hits.length) { if (hits[0] !== pickedBox) pick(hits[0]); }
    else if (pickedBox != null) { pick(null); flashHint('Let go: click a box to pick it'); }
  });
  viewport.addEventListener('wheel', e => {
    if (!(e.ctrlKey || e.metaKey) || !active()) return;
    const hits = hitsAt(e.clientX, e.clientY);
    if (!hits.length) return;
    e.preventDefault(); e.stopPropagation();
    const at = hits.indexOf(pickedBox), next = hits[(at + (e.deltaY < 0 ? -1 : 1) + hits.length) % hits.length];
    pick(at < 0 ? hits[0] : next);
  }, { capture: true, passive: false });

  // ---- the gizmo: G moves the picked box, R turns it about the up axis through its centre, Shift+drag a copy
  const label = () => `box ${pickedBox + 1}`;
  const gizmo = createViewGizmo({
    camera, dom: renderer.domElement, world, orbit: controls, modes: ['translate', 'rotate'], freeTurn: true, flashHint,
    at: () => {
      if (!writable() || pickedBox == null || stagePicked() !== 'model') return null;
      const b = onStage(boxNow(pickedBox), editNow());
      return P(...b.centre);
    },
    what: () => (pickedBox == null ? 'a box' : label()),
    said: mode => (mode === 'translate' ? `Move: drag ${label()} on the model (${moveWords(snapMode)})`
      : mode === 'rotate' ? `Rotate: turn ${label()} about the up axis (${stepsOf(snapMode).turn ? `in steps of ${stepsOf(snapMode).turn}°` : 'to any angle'})` : null),
    preview: (change, copying) => { extra = change ? { ...change, copy: Boolean(copying) } : null; draw(); render(); },
    commit: change => {
      const k = pickedBox, next = change.move ? movedBox(boxes()[k], change.move, editNow()) : turnedBox(boxes()[k], change.yaw * 360 / 65536);
      extra = null;
      put(list => { list[k] = next; return list; }, change.move ? `Moved ${label()}` : `Turned ${label()}`);
    },
    copy: change => {
      const k = pickedBox, next = change.move ? movedBox(boxes()[k], change.move, editNow()) : turnedBox(boxes()[k], change.yaw * 360 / 65536);
      extra = null;
      if (boxes().length >= MOST) { refuseMore(); draw(); return; }
      put(list => [...list, next], `A copy of ${label()}`, boxes().length);
    },
    revert: () => { extra = null; draw(); render(); } });
  gizmo.sizes = true;           // (the rail's Size is the box's own handles)
  const setModeOf = gizmo.setMode;
  Object.defineProperty(gizmo, 'mode', { get: () => gizmoMode });
  gizmo.setMode = next => {
    if (next === 'size') { setSizing(true); return true; }
    setSizing(false);
    gizmoMode = next;
    return setModeOf(next);
  };
  function setSizing(on) {
    sizing = Boolean(on) && writable() && pickedBox != null;
    if (sizing) { gizmoMode = 'size'; setModeOf('off'); flashHint(`Size: drag a white handle to size ${label()} along it, the opposite face staying (${stepWords(snapMode, {})})`); }
    else if (gizmoMode === 'size') gizmoMode = 'off';
    handlesLayer.visible = sizing;
  }

  // ---- the size handles: a white ball on a stem out of each of the picked box's six faces
  // (on the stage with the boxes: the asset view puts the map's things in the world aside each frame)
  const handlesLayer = new THREE.Group(); handlesLayer.name = 'own box handles'; handlesLayer.visible = false; parent.add(handlesLayer);
  const stems = new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(36), 3)),
                                       new THREE.LineBasicMaterial({ color: 0xffffff, depthTest: false, transparent: true, opacity: 0.85 }));
  stems.renderOrder = 9; stems.raycast = () => {}; handlesLayer.add(stems);
  const balls = [];
  for (let i = 0; i < 6; i++) {
    const material = new THREE.MeshBasicMaterial({ color: 0xffffff, depthTest: false, transparent: true });
    const ball = new THREE.Mesh(new THREE.SphereGeometry(0.5, 16, 12), material);
    ball.renderOrder = 9; ball.raycast = () => {}; ball.userData.material = material;
    handlesLayer.add(ball); balls.push(ball);
  }
  const facesNow = () => (pickedBox == null ? [] : faces(boxNow(pickedBox), editNow()));
  const handlePoint = f => P(...f.at).addScaledVector(P(...f.dir), camera.position.distanceTo(P(...f.at)) * 0.06);
  function updateHandles() {
    if (!handlesLayer.visible) return;
    const line = stems.geometry.attributes.position, list = facesNow();
    list.forEach((f, i) => {
      const ball = balls[i], p = handlePoint(f), at = P(...f.at);
      ball.position.copy(p); scaleMarker(ball, camera, p);
      ball.userData.material.color.setHex((sizeDrag?.face.key ?? hover) === f.key ? HELD : 0xffffff);
      line.setXYZ(2 * i, at.x, at.y, at.z); line.setXYZ(2 * i + 1, p.x, p.y, p.z);
    });
    line.needsUpdate = true;
  }
  function handleNear(x, y) {
    if (!sizing || !active()) return null;
    const project = projector();
    return facesNow().map(f => { const s = project(handlePoint(f)); return s && { f, d: Math.hypot(s[0] - x, s[1] - y) }; })
      .filter(c => c && c.d <= HANDLE_PICK + 2).sort((a, b) => a.d - b.d)[0]?.f ?? null;
  }
  viewport.addEventListener('pointerdown', e => {
    if (!active() || e.button !== 0) return;
    const f = handleNear(e.clientX, e.clientY);
    if (!f) return;
    const from = alongLine(e.clientX, e.clientY, P(...f.at), P(...f.dir).normalize());
    if (from == null) return;
    sizeDrag = { face: f, from, box: boxes()[pickedBox], pointerId: e.pointerId };
    e.stopPropagation(); e.preventDefault();
  }, { capture: true });
  window.addEventListener('pointermove', e => {
    if (sizeDrag && e.pointerId === sizeDrag.pointerId) {
      const d = sizeDrag, t = alongLine(e.clientX, e.clientY, P(...d.face.at), P(...d.face.dir).normalize());
      if (t == null) return;
      const steps = stepsOf(snapMode), up = d.face.axis === 2, length = draggedLength(d.face.length, t - d.from, up ? steps.up : steps.across);
      extra = { size: sizedBox(d.box, d.face.axis, d.face.side, length, editNow()) };
      draw();
      hint(`Size: ${boxWords(extra.size, pickedBox, editNow())} (${stepWords(snapMode, { up })}; the opposite face stays)`);
      return;
    }
    if (e.buttons || !sizing || e.target !== renderer.domElement) return;
    const h = handleNear(e.clientX, e.clientY)?.key ?? null;
    if (h !== hover) { hover = h; renderer.domElement.style.cursor = h ? 'grab' : ''; }
  });
  window.addEventListener('pointerup', e => { if (sizeDrag && e.pointerId === sizeDrag.pointerId) endSize(true); });
  function endSize(keep) {
    const d = sizeDrag, sized = extra?.size;
    sizeDrag = null; extra = null; restingHint();
    if (keep && sized && JSON.stringify(sized) !== JSON.stringify(d.box)) put(list => { list[pickedBox] = sized; return list; }, `Sized ${label()}`);
    else draw();
  }

  // ---- the edits: each one undo step of the asset's edit; the picked box after it
  function put(change, words, pickAfter = pickedBox) {
    pickedBox = pickAfter;
    edit(x => withBoxes(x, change([...(x.collision.boxes ?? [])].map(b => ({ ...b })))), null);
    if (pickedBox != null && pickedBox >= boxes().length) pickedBox = null;
    draw(); render();
    flashHint(`${words}${pickedBox != null ? `: ${boxWords(boxes()[pickedBox], pickedBox, editNow())}` : ''} · Ctrl+Z puts it back`);
  }
  const refuseMore = () => flashHint(`A model keeps at most ${MOST} boxes of its own: delete one first`);
  function add() {
    if (!state() || state().readOnly) return;
    if (boxes().length >= MOST) { refuseMore(); return; }
    if (!assetCollision) showView();
    const box = newBox(fileBox(state().record), editNow());
    put(list => [...list, box], 'Added a box a tile across at the model\'s middle', boxes().length);
  }
  function duplicate() {
    if (!writable() || pickedBox == null) return;
    if (boxes().length >= MOST) { refuseMore(); return; }
    put(list => [...list, besideBox(list[pickedBox])], `A copy of ${label()} beside it`, boxes().length);
  }
  function remove() {
    if (!writable() || pickedBox == null) return;
    const k = pickedBox;
    pickedBox = null;
    put(list => list.filter((_, i) => i !== k), `Deleted box ${k + 1}`, null);
  }
  function turnQuarter(way) {
    if (!writable() || pickedBox == null) return;
    put(list => { list[pickedBox] = turnedBox(list[pickedBox], 90 * way); return list; }, `Turned ${label()} a quarter ${way > 0 ? 'right' : 'left'}`);
  }
  function paste() {
    if (!writable() || !clip) return;
    if (boxes().length >= MOST) { refuseMore(); return; }
    put(list => [...list, besideBox(clip)], 'Pasted a copy beside the box copied', boxes().length);
  }
  /** Alt+X, Alt+Y, Alt+Z: the picked box mirrored across the plane through its middle square to that axis (the gizmo's
   *  pivot): a turned box turned the other way across X or Y; Shift a mirrored copy, the original staying. */
  function mirror(axis, keepOriginal) {
    if (!writable() || pickedBox == null) return;
    const b = boxes()[pickedBox], turned = b.turn && b.turn % 180;
    if (axis === 'z' || !turned) { flashHint(`${label()[0].toUpperCase()}${label().slice(1)} is its own mirror about its middle${axis === 'z' ? '' : ' (it is square to the axes)'}`); return; }
    const next = turnedBox(b, -2 * b.turn);
    if (keepOriginal) {
      if (boxes().length >= MOST) { refuseMore(); return; }
      put(list => [...list, next], `A mirrored copy of ${label()}`, boxes().length);
    } else put(list => { list[pickedBox] = next; return list; }, `Mirrored ${label()} across ${axis.toUpperCase()}`);
  }
  /** Start from…: the solids of another mode as boxes of the user's own, in place of the edit's (one undo step). */
  async function startFrom(from, cell = null) {
    const s = state();
    if (!s || s.readOnly) return;
    let got;
    try { got = await call('POST', `/assets/models/${encodeURIComponent(s.aid)}/collision.json`, { start: from, ...(cell ? { cell } : {}) }); }
    catch (e) { flashHint(`Start from: ${e.message}`); return; }
    if (state() !== s) return;
    if (got.over) { flashHint(`Start from: ${got.count} boxes, more than the ${got.most} a model keeps of its own${from === 'boxes' ? ': start from coarser filled boxes' : ''}`); return; }
    if (!got.boxes.length) { flashHint(`Start from: ${from === 'given' ? 'the file gives no helper' : 'that mode makes no solid'} to start from`); return; }
    if (!assetCollision) showView();
    pickedBox = null;
    put(() => got.boxes, `Started from ${from === 'given' ? 'the file\'s helpers' : from === 'boxes' ? `the filled boxes of ${got.cell}` : 'the hulls'}: ${got.boxes.length} ${got.boxes.length === 1 ? 'box' : 'boxes'}${got.said.length ? ` (${got.said.length} taken as the box round a hull)` : ''}`, null);
  }

  // ---- the server's draft: the solids, what they close and the tiles' forecast of the edit's boxes, kept by them
  const drafts = new Map();
  function draft(collision, turn = 0) {
    const s = state();
    const key = `${s.aid}|${s.record.revision}|${turn}|${JSON.stringify(collision.boxes ?? [])}`;
    if (!drafts.has(key)) {
      if (drafts.size > 32) drafts.delete(drafts.keys().next().value);
      drafts.set(key, call('POST', `/assets/models/${encodeURIComponent(s.aid)}/collision.json`,
                           { collision: { mode: 'own', boxes: collision.boxes ?? [] }, tiles: true, turn })
        .catch(e => { drafts.delete(key); throw e; }));
    }
    return drafts.get(key);
  }

  // ---- the Collision fold's rows, while the edit is in mode own
  function rows(el, readOnly) {
    const e = editNow(), list = boxes(), out = [el('p', { className: 'lightnote', textContent: `${boxesLine(list)}.` })];
    const button = (text, title, onclick, disabled = readOnly) => el('button', { type: 'button', textContent: text, title, disabled, onclick });
    out.push(el('div', { className: 'row' },
      button('Add box', 'A box a tile across at the model\'s middle, picked in the Collision view (Shift+O)', add),
      button('Start from…', 'Begin from what the editor makes: the filled boxes or the file\'s helpers, as boxes of your own to trim',
             () => { starting = !starting; render(); })));
    if (starting && !readOnly) {
      const cell = state().record.collision.cell ?? 24, helpers = state().record.collision.helpers ?? 0;
      out.push(el('div', { className: 'row' },
        button(`Filled boxes of ${cell}`, `The filled boxes of ${cell} units the Boxes mode makes, each a box of your own`, () => { starting = false; void startFrom('boxes', cell); }),
        button('The file\'s helpers', helpers ? `Its file's ${helpers} UCX_ and UBX_ helpers, each as a box (a hull as the box round it)` : 'Its file gives no UCX_ or UBX_ helper',
               () => { starting = false; void startFrom('given'); }, readOnly || !helpers),
        button('Cancel', 'Keep the boxes as they are', () => { starting = false; render(); })));
      out.push(el('p', { className: 'lightnote', textContent: 'What it gives takes the place of these boxes; Ctrl+Z puts them back.' }));
    }
    if (pickedBox != null && list[pickedBox]) out.push(...pickedRows(el, list[pickedBox], e, readOnly));
    else if (list.length) out.push(el('p', { className: 'lightnote', textContent: assetCollision ? 'Click a box to pick it.' : 'Show it (Shift+O) to pick a box.' }));
    return out;
  }
  let starting = false;
  function pickedRows(el, box, e, readOnly) {
    const f = fieldsOf(box, e), r = v => String(Math.round(v * 1000) / 1000);
    const field = (key, kind, title) => {
      const input = el('input', { type: 'number', value: r(f[key]), step: kind === 'turn' ? 1 : 0.5, className: 'boxinput', disabled: readOnly, title });
      input.setAttribute('aria-label', `Box ${pickedBox + 1} ${title}`);
      input.onchange = () => {
        const v = Number(input.value);
        if (input.value.trim() === '' || !Number.isFinite(v)) { render(); return; }
        // (Snap on: a change from what it is in the step, as a pose's field; off: as typed, nothing rounded)
        const typed = kind === 'size' ? typedLength(v, f[key], stepsOf(snapMode)[key === 'h' ? 'up' : 'across'])
          : typedStep(v, f[key], snapMode, kind);
        if (typed === f[key]) { render(); return; }
        put(list => { list[pickedBox] = typedBox(list[pickedBox], key, typed, editNow()); return list; }, `Box ${pickedBox + 1} ${title}`);
      };
      input.onkeydown = ev => { if (ev.key === 'Enter') { ev.preventDefault(); input.blur(); } };
      const axis = ({ w: 'x', d: 'y', h: 'z' })[key] ?? key;
      return el('label', { className: `boxfield axis-${axis}` }, el('span', { textContent: key === 'turn' ? '°' : axis.toUpperCase() }), input);
    };
    return [el('div', { className: 'row slotname' }, el('strong', { textContent: `Box ${pickedBox + 1}` }),
      el('span', { className: 'chip boxsnap', textContent: `Snap ${snapMode}` })),
      el('div', { className: 'row boxfields', title: 'Its middle, from the pivot (units)' }, el('span', { className: 'lightnote', textContent: 'Position' }),
         field('x', 'across', 'middle x'), field('y', 'across', 'middle y'), field('z', 'up', 'middle z')),
      el('div', { className: 'row boxfields', title: 'Its sides (units)' }, el('span', { className: 'lightnote', textContent: 'Size' }),
         field('w', 'size', 'width'), field('d', 'size', 'depth'), field('h', 'size', 'height')),
      el('div', { className: 'row boxfields' }, el('span', { className: 'lightnote', textContent: 'Turn' }), field('turn', 'turn', 'turn about the up axis')),
      el('div', { className: 'row' }, el('button', { type: 'button', textContent: 'Copy', title: 'Copy box (Ctrl+C)', disabled: readOnly, onclick: () => key({}, 'c', true) }),
         el('button', { type: 'button', textContent: 'Duplicate', title: 'A copy beside it, picked (Shift+drag on an arrow drags one off)', disabled: readOnly, onclick: duplicate }),
         el('button', { type: 'button', textContent: 'Delete', title: 'Delete the box (Delete); Ctrl+Z brings it back', disabled: readOnly, onclick: remove }))];
  }

  // ---- the keys while a box is picked (the asset view asks first): true where the key was the box's
  function key(e, k, ctrl) {
    if (!active()) return false;
    if (ctrl && k === 'v' && clip) { paste(); return true; }
    if (pickedBox == null) return false;
    if (ctrl && k === 'c') { clip = { ...boxes()[pickedBox] }; flashHint(`Copied ${label()} · Ctrl+V puts a copy beside it`); return true; }
    if (ctrl && k === 'x') { clip = { ...boxes()[pickedBox] }; remove(); return true; }
    if (ctrl) return false;
    if (k === 'delete') { remove(); return true; }
    if (k === '[' || k === ']') { turnQuarter(k === ']' ? 1 : -1); return true; }
    if (e.altKey && ['x', 'y', 'z'].includes(k)) { mirror(k, e.shiftKey); return true; }
    if (e.shiftKey || e.altKey) return false;
    const modes = { g: 'translate', r: 'rotate', h: 'size', v: 'off' };
    if (k in modes) { if (!state().readOnly) gizmo.setMode(modes[k]); return true; }
    return false;
  }

  return {
    draw, draft, rows, key, add, startFrom, duplicate, remove, gizmo,
    get picked() { return pickedBox; },
    get drawing() { return Boolean(sizeDrag) || gizmo.dragging; },
    /** Esc: a size drag or a gizmo drag put back, else the picked box let go. True where there was one. */
    cancel() {
      if (sizeDrag) { endSize(false); return true; }
      if (gizmo.cancel()) return true;
      if (pickedBox != null && active()) { pick(null); flashHint('Let go: click a box to pick it'); return true; }
      return false;
    },
    /** The model opened again, or closed: nothing picked, nothing drawn. */
    reset() { if (sizeDrag) endSize(false); gizmo.cancel(); pickedBox = null; extra = null; starting = false; sizing = false; draw(); },
    /** Each frame: the handles follow the camera, the gizmo its box. */
    tick() { updateHandles(); if (active() && !gizmo.dragging && !sizeDrag) gizmo.place(); },
    /** For a picture: the gizmo and handles put away (true), or back (false). */
    forPicture(on) { if (on) { setSizing(false); setModeOf('off'); } else if (pickedBox != null) gizmo.setMode('translate'); },
    /** The test hooks: what is drawn and picked, and where a box's middle, a face's handle and the gizmo are on the screen. */
    info: () => ({ on: active(), count: boxes().length, picked: pickedBox, mode: gizmoMode, sizing, drawn: layer.children.filter(o => o.isMesh).length,
                   boxes: boxes().map(b => ({ ...b })), clip: Boolean(clip) }),
    boxPoint: k => { const b = boxes()[k]; return b && active() ? projector()(P(...onStage(b, editNow()).centre)) : null; },
    handlePoint: faceKey => { const f = sizing && facesNow().find(x => x.key === faceKey); return f ? projector()(handlePoint(f)) : null; },
    gizmoPoint: () => (gizmo.enabled ? projector()(gizmo.proxy.position) : null),
    /** Where on the screen the turning ring is nearest the camera, as TransformControls sizes it (asset_stage_light.js
     *  ringPoint's way), or null while it is not up. */
    ringPoint() {
      if (!gizmo.enabled || gizmo.controls.mode !== 'rotate' || !gizmo.controls.enabled) return null;
      const at = gizmo.proxy.position, c = gizmo.controls;
      const factor = at.distanceTo(camera.position) * Math.min(1.9 * Math.tan(Math.PI * camera.fov / 360) / camera.zoom, 7);
      const toEye = camera.position.clone().sub(at).setY(0);
      if (toEye.lengthSq() < 1e-9) return null;
      return projector()(at.clone().add(toEye.normalize().multiplyScalar(0.5 * factor * c.size / 4)));
    },
    pick: k => pick(k),
  };
}
