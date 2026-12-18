// The Size tool (the size tool plan, stage Z2; design A of its mock designs): Size (H, the rail's button beside Move and
// Rotate) is a mode of the gizmo in which white handles on stems stand out of the six faces of what is picked, in place
// of the gizmo's arrows, as a made piece's size handles do. Here:
// - what it sizes and why not (sizable, sizeWhy): normal pieces, a level piece, a prop, a destructible, a door, a
//   ladder (the kinds mirror.js calls 'piece' and 'placed'); made pieces, lights, effects, cover blocks and floor
//   boxes keep their own handles, and the Size button is dimmed with the reason;
// - the frame it sizes in: one piece's own axes; several pieces the gizmo's axes as shown (the world's, or the active
//   piece's own), the box round them in it (frameOf, boxOf);
// - the handles (handlesNow, updateSizeHandles, sizeHandleNear, hoverSizeHandle) and a face's drag (startSizeDrag,
//   moveSizeDrag, endSizeDrag): the face moves in the Snap setting's steps (across or up by the face's own direction,
//   counted from where the drag started) and the opposite face stays; with Link axes, the whole sizes in proportion
//   about the gizmo's pivot. Each piece keeps a pose that is a rotation and a size on its own axes (gizmo.js `sizeBy`,
//   size_rules.js ownFactors): where pieces turned in the frame would need shear, the drag stops and says so. One undo
//   step a drag; Esc puts it back;
// - the panel's Size section (sizePanel): the dimensions in units, typed in Snap's steps about the pivot, the factors,
//   Link axes and Reset size (the map's own size, where it stands);
// - a placed model (the asset library plan, 7.3): sized as a piece is, its size kept as its own signed scale
//   (`generated.scale`, never `sizeBy`), its mesh drawn again for it as the drag is let go (model_wiring.js
//   applyModel); one undo step. Models size with models only, a missing one not at all (its size is not known).
//
// createSizeTool takes what it needs of app.js as one argument object, when app.js makes it. The drag under way is
// editor_state.js's (sizeDrag).
import * as THREE from 'three';
import { onHub } from './edit_hub.js';
import { hintTimer, selected, setSizeDrag, sizeDrag, snapMode } from './editor_state.js';
import { placedPose, sizedMatrix, unsizedActor } from './gizmo.js';
import { isModel, scaleOf, sizedModel, withScale } from './made_models.js';
import { HANDLE_PICK } from './handles.js';
import { scaleMarker } from './lights_view.js';
import { mirrorKind } from './mirror.js';
import { sizeOrNull } from './project.js';
import { isStream } from './piece_records.js';
import { PATCH_HINTS } from './patch_rules.js';
import { FLAT, draggedLength, factorText, lengthText, ownFactors, resized, typedLength, unsizedKeepingMirror } from './size_rules.js';
import { stepsOf, stepWords } from './snap_steps.js';
import { text } from './dom_words.js';

// The game's axes on the viewer's (x, y up, z): game x, y, z are the viewer's x, z, y; and back.
const VIEW = [0, 2, 1], GAME_OF_VIEW = ['X', 'Z', 'Y'];
const SIZED = new Set(['piece', 'placed']);
const WHY = { light: 'a light is sized by its reach, in the Lights view', effect: 'an effect keeps its own size',
              cover: 'a cover block keeps its own white handles', made: 'a made piece keeps its own white handles',
              box: 'a floor box keeps its own white handles', ladder: 'an invisible ladder keeps its own white handle at its top' };

export function createSizeTool({ $, alongLine, camera, editChanged, flashHint, gizmo, models, projector, renderer, restingHint, world }) {
  const layer = new THREE.Group(); layer.visible = false; world.add(layer);
  const meshes = [];
  const stems = new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(3 * 2 * 6), 3)),
                                       new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.55, depthTest: false }));
  stems.renderOrder = 8; stems.raycast = () => {}; stems.frustumCulled = false; layer.add(stems);
  let hover = null;

  const targetsNow = () => gizmo.selection().filter(r => !r.userData.deleted);
  const actorKeyOf = r => { const s = r.userData.source; return `${s.sourcePackage}|${s.layer}|${s.actor}`; };
  /** Why what is picked can't be sized by the tool (words for the dimmed button's tip and the hint), or null. */
  function sizeWhy(list = targetsNow()) {
    if (!list.length) return 'pick a piece to size';
    // (a Long War level's part, moved in the Patches view: never sized, the patch levels plan's decision D7)
    if (list.some(r => isStream(r.userData.source))) return PATCH_HINTS.size;
    // (a placed model's size is its scale: sized with other models, never with pieces sized by sizeBy)
    const placed = list.filter(r => isModel(r.userData.source));
    if (placed.length && placed.length < list.length) return 'a model sizes with other models only: its size is its own scale, a piece\'s is the map\'s';
    if (placed.some(r => models.entryOf(r.userData.source.added.generated.model.asset)?.missing)) {
      return 'its asset is not in your library, so its size is not known here';
    }
    if (placed.length) return null;
    const other = list.find(r => !SIZED.has(mirrorKind(r.userData.source)));
    // (a made shape has no handles: the script that makes it sizes it, made_shells.js)
    if (other?.userData.source.added?.generated?.kind === 'shell') return 'a made shape is sized by the script that makes it';
    return other ? WHY[mirrorKind(other.userData.source)] ?? 'it isn\'t sized here' : null;
  }
  const sizable = (list = targetsNow()) => !sizeWhy(list);
  // A piece's size on its own axes as the panel shows it: a model's scale, else its sizeBy (none: the map's own).
  const factorsOf = r => (isModel(r.userData.source) ? scaleOf(r.userData.source.added.generated) : r.userData.sizeBy ?? null);
  // Sizes kept: pieces' by the gizmo (one undo step `label`), models' in their scale (each one's factors on its own
  // axes `sizes[i]` times its scale, its place from `matrices[i]`), their meshes drawn again, one undo step. False where
  // a model's scale would go past its limits (the hint says so) or nothing changed.
  function keep(list, matrices, sizes, label) {
    if (!list.some(r => isModel(r.userData.source))) return gizmo.transform(list, matrices, sizes, label);
    const steps = [];
    for (const [i, r] of list.entries()) {
      const o = r.userData.source, g = o.added.generated, next = sizedModel(g, sizes[i] ?? [1, 1, 1]);
      if (next.refused) { flashHint(next.refused); return false; }
      steps.push({ root: r, before: { generated: structuredClone(g), ...placedPose(o, r.matrix, null) },
                   after: { generated: next.generated, ...placedPose(o, matrices[i], sizes[i] ?? null) } });
    }
    // (the label is Size: a model is sized by the tool's drag or its typed size alone)
    gizmo.record({ label: 'Size', size: steps.length,
      redo: () => { for (const st of steps) void models.applyModel(st.root, st.after); },
      undo: () => { for (const st of steps) void models.applyModel(st.root, st.before); } });
    return true;
  }

  // The frame: one piece's own axes (its pose's rotation), else the gizmo's axes as shown.
  function frameOf(list) {
    const one = new Set(list.map(actorKeyOf)).size === 1, q = new THREE.Quaternion();
    if (one) {
      const r = list[0], a = unsizedActor(r.userData.source, r.matrix, r.userData.sizeBy ?? null);
      a.decompose(new THREE.Vector3(), q, new THREE.Vector3());
    } else if (gizmo.space === 'local') q.copy(gizmo.pivotFrame()?.quaternion ?? q);
    return { q, inverse: q.clone().invert(), one };
  }
  // The box round the pieces in the frame (the frame's own coordinates): their meshes' boxes' corners.
  function boxOf(list, frame) {
    const box = new THREE.Box3(), corner = new THREE.Vector3(), m = new THREE.Matrix4(), turn = new THREE.Matrix4().makeRotationFromQuaternion(frame.inverse);
    for (const r of list) {
      r.updateMatrixWorld(true);
      for (const part of r.userData.parts ?? []) {
        if (!part.geometry.boundingBox) part.geometry.computeBoundingBox();
        const b = part.geometry.boundingBox;
        m.multiplyMatrices(turn, part.matrixWorld);
        for (let k = 0; k < 8; k++) box.expandByPoint(corner.set(k & 1 ? b.max.x : b.min.x, k & 2 ? b.max.y : b.min.y, k & 4 ? b.max.z : b.min.z).applyMatrix4(m));
      }
    }
    return box;
  }
  // The six handles: one out of the middle of each face the box has a size across, { key, axis (the viewer's 0, 1,
  // 2 in the frame), side (±1), at (the face's middle, the view), dir (out of it) }.
  function handlesNow(list, frame, box) {
    const out = [], c = box.getCenter(new THREE.Vector3()), size = box.getSize(new THREE.Vector3());
    for (let axis = 0; axis < 3; axis++) {
      if (size.getComponent(axis) < FLAT) continue;
      for (const side of [-1, 1]) {
        const p = c.clone(); p.setComponent(axis, side < 0 ? box.min.getComponent(axis) : box.max.getComponent(axis));
        const d = new THREE.Vector3(); d.setComponent(axis, side);
        out.push({ key: `${axis}${side}`, axis, side, at: p.applyQuaternion(frame.q), dir: d.applyQuaternion(frame.q) });
      }
    }
    return out;
  }
  const handlePoint = h => h.at.clone().addScaledVector(h.dir, camera.position.distanceTo(h.at) * 0.06);
  // Whether the handles are up: the Size mode, a selection the tool sizes, no other drag.
  const up = () => gizmo.mode === 'size' && !gizmo.controls.dragging;

  function updateSizeHandles() {
    const list = sizeDrag?.targets ?? targetsNow();
    layer.visible = Boolean(sizeDrag) || (up() && list.length > 0 && sizable(list));
    if (!layer.visible) { if (hover) hoverSizeHandle(null); return; }
    const frame = sizeDrag?.frame ?? frameOf(list), handles = handlesNow(list, frame, boxOf(list, frame)), lit = sizeDrag?.handle.key ?? hover;
    while (meshes.length < 6) {
      const material = new THREE.MeshBasicMaterial({ color: 0xffffff, depthTest: false, transparent: true });
      const mesh = new THREE.Mesh(new THREE.SphereGeometry(0.5, 16, 12), material);
      mesh.renderOrder = 9; mesh.raycast = () => {}; mesh.userData.material = material;
      layer.add(mesh); meshes.push(mesh);
    }
    const line = stems.geometry.attributes.position;
    let n = 0;
    meshes.forEach((mesh, i) => {
      const h = handles[i];
      mesh.visible = Boolean(h);
      if (!h) return;
      mesh.position.copy(handlePoint(h));
      mesh.userData.material.color.setHex(h.key === lit ? 0xffe27a : 0xffffff);
      scaleMarker(mesh, camera, mesh.position);
      line.setXYZ(n++, h.at.x, h.at.y, h.at.z); line.setXYZ(n++, mesh.position.x, mesh.position.y, mesh.position.z);
    });
    for (; n < 12; n++) line.setXYZ(n, 0, 0, 0);
    line.needsUpdate = true;
  }
  function sizeHandleNear(x, y) {
    const list = targetsNow();
    if (!up() || !list.length || !sizable(list)) return null;
    const frame = frameOf(list), project = projector();
    return handlesNow(list, frame, boxOf(list, frame)).map(h => { const s = project(handlePoint(h)); return s && { h, d: Math.hypot(s[0] - x, s[1] - y) }; })
      .filter(c => c && c.d <= HANDLE_PICK + 2).sort((a, b) => a.d - b.d)[0]?.h ?? null;
  }
  const stepOf = dir => (Math.abs(dir.y) > 0.7 ? stepsOf(snapMode).up : stepsOf(snapMode).across);
  function hoverSizeHandle(h) {
    const key = h?.key ?? null;
    if (key === hover) return;
    hover = key;
    renderer.domElement.style.cursor = key ? 'grab' : '';
    renderer.domElement.title = !h ? '' : `${$('sizeLink').checked ? 'Drag to size it in proportion about the pivot' : 'The face: drag to size it, the opposite face staying'} `
      + `(${stepWords(snapMode, { up: Math.abs(h.dir.y) > 0.7 })}, as the snap setting)`;
  }

  // ---- sizing: each piece's matrix and size for factors along the frame's axes about a point (the view)
  // { matrices, sizes } or { shear: true } where a piece turned in the frame would need shear.
  function sized(state, factors, about) {
    const { frame, targets, before, sizesBefore } = state;
    const w = new THREE.Matrix4().makeTranslation(about.x, about.y, about.z)
      .multiply(new THREE.Matrix4().makeRotationFromQuaternion(frame.q)).multiply(new THREE.Matrix4().makeScale(...factors))
      .multiply(new THREE.Matrix4().makeRotationFromQuaternion(frame.inverse)).multiply(new THREE.Matrix4().makeTranslation(-about.x, -about.y, -about.z));
    const matrices = [], sizes = [];
    for (let i = 0; i < targets.length; i++) {
      const s = targets[i].userData.source, actor = unsizedActor(s, before[i], sizesBefore[i]);
      const axes = VIEW.map(v => new THREE.Vector3().setFromMatrixColumn(actor, v).applyQuaternion(frame.inverse).toArray());
      const own = ownFactors(axes, factors);
      if (!own) return { shear: true };
      const was = sizesBefore[i] ?? [1, 1, 1], size = sizeOrNull(was.map((k, g) => k * own[g]));
      const place = new THREE.Vector3().setFromMatrixPosition(actor).applyMatrix4(w);
      matrices.push(sizedMatrix(s, actor.clone().setPosition(place), size)); sizes.push(size);
    }
    return { matrices, sizes };
  }
  function stateOf(list) {
    const frame = frameOf(list);
    return { targets: list, frame, box: boxOf(list, frame), before: list.map(r => r.matrix.clone()), sizesBefore: list.map(r => r.userData.sizeBy ?? null) };
  }
  // The dimensions of a box in the game's axes, X, Y and Z of the frame.
  const dimsOf = box => { const s = box.getSize(new THREE.Vector3()); return VIEW.map(v => s.getComponent(v)); };
  const dimsText = box => dimsOf(box).map(lengthText).join(' × ');
  function hint(message) {
    const el = $('dragHint');
    clearTimeout(hintTimer); el.hidden = false; el.replaceChildren(`${message} · `);
    text(el, 'kbd', 'Esc'); el.append(' puts it back');
  }

  function startSizeDrag(e) {
    if (e.button !== 0 || sizeDrag || gizmo.controls.dragging) return false;
    const h = sizeHandleNear(e.clientX, e.clientY);
    if (!h) return false;
    const state = stateOf(targetsNow()), handle = handlesNow(state.targets, state.frame, state.box).find(x => x.key === h.key);
    const from = alongLine(e.clientX, e.clientY, handle.at, handle.dir);
    if (from == null) return false;
    const link = $('sizeLink').checked, pivot = gizmo.pivotFrame()?.position ?? handle.at.clone();
    setSizeDrag({ ...state, handle, from, link, pivot, pointerId: e.pointerId, after: null });
    renderer.domElement.setPointerCapture(e.pointerId);
    return true;
  }
  function moveSizeDrag(e) {
    const d = sizeDrag, h = d.handle, t = alongLine(e.clientX, e.clientY, h.at, h.dir);
    if (t == null) return;
    const lengths = (() => { const s = d.box.getSize(new THREE.Vector3()); return [s.x, s.y, s.z]; })();
    const length = draggedLength(lengths[h.axis], t - d.from, stepOf(h.dir)), f = length / lengths[h.axis];
    const factors = d.link ? [f, f, f] : [0, 1, 2].map(a => (a === h.axis ? f : 1));
    // (the opposite face stays: the point about which it sizes is on it; with Link axes, the gizmo's pivot)
    const about = d.link ? d.pivot : (() => {
      const c = d.box.getCenter(new THREE.Vector3());
      c.setComponent(h.axis, h.side > 0 ? d.box.min.getComponent(h.axis) : d.box.max.getComponent(h.axis));
      return c.applyQuaternion(d.frame.q);
    })();
    const out = sized(d, factors, about);
    if (out.shear) {
      hint('These pieces are turned differently: sized along one axis they would need shear, which the game can\'t keep. '
        + 'Tick Link axes to size them in proportion, or size them one at a time');
      return;
    }
    d.after = out;
    gizmo.applyMatrices(d.targets, out.matrices, out.sizes);
    const now = d.box.getSize(new THREE.Vector3()).multiply(new THREE.Vector3(...factors));
    const dims = VIEW.map(v => lengthText(now.getComponent(v))).join(' × ');
    hint(`Size ${d.link ? 'all' : GAME_OF_VIEW[h.axis]}: ${lengthText(lengths[h.axis])} → ${lengthText(length)} `
      + `(${stepWords(snapMode, { up: Math.abs(h.dir.y) > 0.7 })}; ${d.link ? 'in proportion about the pivot' : 'the far face stays'}) · ${dims}`);
    editChanged();
  }
  function endSizeDrag(keepIt) {
    const d = sizeDrag;
    if (!d) return false;
    setSizeDrag(null);
    try { renderer.domElement.releasePointerCapture(d.pointerId); } catch { /* released */ }
    renderer.domElement.style.cursor = '';
    gizmo.applyMatrices(d.targets, d.before, d.sizesBefore);
    if (keepIt && d.after) keep(d.targets, d.after.matrices, d.after.sizes, 'Size');
    restingHint(); editChanged();
    return true;
  }
  const cancelSizeDrag = () => endSizeDrag(false);

  // ---- the panel's Size section
  const fields = ['sizeX', 'sizeY', 'sizeZ'].map(id => $(id)), factorsShown = ['sizeKX', 'sizeKY', 'sizeKZ'].map(id => $(id));
  function sizePanel() {
    const list = targetsNow(), box = $('sizeBox');
    box.hidden = !list.length || !sizable(list) || !selected;
    if (box.hidden) return;
    const state = stateOf(list), dims = dimsOf(state.box), one = state.frame.one;
    fields.forEach((input, g) => { if (document.activeElement !== input) input.value = lengthText(dims[g]); input.disabled = dims[g] < FLAT; });
    // (one piece's factors on its own axes; several pieces' differ, so none is shown)
    const k = one ? (factorsOf(list[0]) ?? [1, 1, 1]) : null;
    factorsShown[0].closest('.sizefactors').hidden = !one;
    factorsShown.forEach((input, g) => {
      if (document.activeElement !== input) input.value = k ? factorText(k[g]) : '';
      input.disabled = !one || dims[g] < FLAT;
      input.classList.toggle('changed', Boolean(k) && Math.abs(Math.abs(k[g]) - 1) > 1e-6);
    });
    $('sizeSum').textContent = dimsText(state.box);
    $('sizeSum').classList.toggle('changed', list.some(r => resized(factorsOf(r))));
    $('sizeReset').disabled = !list.some(r => resized(factorsOf(r)));
  }
  // A typed dimension (game axis `g`): the pieces sized along it about the gizmo's pivot (with Link axes, in proportion),
  // the value taken in Snap's steps as a drag is. One undo step.
  function typedSize(g, typed, factor = false) {
    const list = targetsNow();
    if (!list.length || !sizable(list) || !Number.isFinite(typed)) { sizePanel(); return false; }
    const state = stateOf(list), axis = VIEW[g], length = state.box.getSize(new THREE.Vector3()).getComponent(axis);
    if (length < FLAT) { sizePanel(); return false; }
    const dir = new THREE.Vector3(); dir.setComponent(axis, 1); dir.applyQuaternion(state.frame.q);
    if (factor) {
      if (!state.frame.one || typed <= 0) return false;
      typed = length * typed / Math.abs(factorsOf(list[0])?.[g] ?? 1);
      if (!Number.isFinite(typed)) return false;
    }
    const f = typedLength(typed, length, stepOf(dir)) / length;
    const out = sized(state, $('sizeLink').checked ? [f, f, f] : [0, 1, 2].map(a => (a === axis ? f : 1)), gizmo.pivotFrame()?.position ?? new THREE.Vector3());
    if (out.shear) { flashHint('These pieces are turned differently: sized along one axis they would need shear. Tick Link axes, or size them one at a time'); sizePanel(); return false; }
    return keep(list, out.matrices, out.sizes, 'Size');
  }
  // Reset size: each piece back to its map's own size, where it stands (its pose kept), a mirror kept: the Size tool
  // sizes a piece's dimensions, its signs aside, and a mirror is the Mirror command's to undo (size_rules.js
  // unsizedKeepingMirror). Only the pieces sized other than by a mirror; one undo step.
  function resetSize() {
    const list = targetsNow().filter(r => resized(factorsOf(r)));
    if (!list.length) return false;
    // (a model: its scale's signs alone, a mirror kept, where it stands)
    if (list.some(r => isModel(r.userData.source))) {
      const steps = list.filter(r => isModel(r.userData.source)).map(r => {
        const o = r.userData.source, g = o.added.generated, pose = placedPose(o, r.matrix, null);
        return { root: r, before: { generated: structuredClone(g), ...pose },
                 after: { generated: withScale(g, unsizedKeepingMirror(scaleOf(g)) ?? [1, 1, 1]), ...pose } };
      });
      gizmo.record({ label: 'Reset size', size: steps.length,
        redo: () => { for (const st of steps) void models.applyModel(st.root, st.after); },
        undo: () => { for (const st of steps) void models.applyModel(st.root, st.before); } });
      return true;
    }
    const sizes = list.map(r => unsizedKeepingMirror(r.userData.sizeBy));
    return gizmo.transform(list, list.map((r, i) => sizedMatrix(r.userData.source, unsizedActor(r.userData.source, r.matrix, r.userData.sizeBy), sizes[i])),
                           sizes, 'Reset size');
  }
  for (const row of [fields, factorsShown]) row.forEach((input, g) => {
    let initial;
    input.onfocus = () => { initial = input.value; };
    input.onchange = () => {
      if (input.value !== initial && input.value.trim()) typedSize(g, Number(input.value), row === factorsShown);
    };
    input.onblur = sizePanel;
    input.onkeydown = e => {
      if (e.key === 'Escape') input.value = initial;
      if (e.key === 'Enter' || e.key === 'Escape') input.blur();
    };
  });
  $('sizeReset').onclick = () => resetSize();
  onHub('edit', 'size-panel', () => { if (!gizmo.controls.dragging) sizePanel(); });

  return { cancelSizeDrag, endSizeDrag, hoverSizeHandle, moveSizeDrag, resetSize, sizable, sizeHandleNear, sizeWhy, startSizeDrag,
           typedSize, updateSizeHandles,
           // (the handles as the test hooks read them: each one's face and where it is drawn on the screen)
           sizeHandleScreens: () => {
             const list = targetsNow(), frame = frameOf(list), project = projector();
             return list.length && sizable(list) ? handlesNow(list, frame, boxOf(list, frame)).map(h => ({ key: h.key, axis: GAME_OF_VIEW[h.axis], side: h.side, screen: project(handlePoint(h)) })) : [];
           } };
}
