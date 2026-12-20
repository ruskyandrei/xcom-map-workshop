// The asset view's Wreck view (the asset library plan, 32.1 and section 40's answer 5; mock design 7A's "Wreck view";
// stage B2): a row of views.js's Views list (Shift+K) while the model open leaves a wreck. The wreck is drawn solid
// over the whole model, pivot on pivot, the whole one as an outline (or faint: the list's switch), so the two are lined
// up; the model's own offset to its wreck (`breaks.wreckOffset`: a move, a turn about the up axis and one size factor)
// is edited here with the view's gizmo (view_gizmo.js: G moves, R turns it to any angle with Snap off, by the Snap
// setting's step with it on) and a white size handle (H), each change one undo step of the asset's edit, saved with its
// Save. The wreck asset's own pivot is never edited here. The tiles and cover of either (the whole model's, or the
// wreck's where it stands: the list's switch) are drawn on the floor as the Tiles view draws them (asset_tiles_view.js),
// from the server's forecasts (asset_page.tiles; the wreck's of the draft's offset, asset_break_page.py), and said in
// the Breaking fold. The rules are asset_breaks_rules.js's. The wreck is drawn here too while Play plays the break
// (asset_breaking.js), and as a picture for `mapmaker shots asset <id> --wreck`.
import * as THREE from 'three';
import { call } from './api.js';
import { tilesOf } from './asset_api.js';
import { coverWords, leftOf, movedOffset, offsetOf, offsetWords, sizedOffset, turnedOffset, wreckPose, withOffset } from './asset_breaks_rules.js';
import { createTilesView } from './asset_tiles_view.js';
import { createViewGizmo } from './view_gizmo.js';
import { HANDLE_PICK } from './handles.js';
import { scaleMarker } from './lights_view.js';
import { draggedLength } from './size_rules.js';
import { stepsOf, stepWords } from './snap_steps.js';
import { assetWreck, setAssetWreck, snapMode } from './editor_state.js';

const P = (x, y, z) => new THREE.Vector3(x, z, y);
export const TILES_OF = [['none', 'None'], ['whole', 'Whole'], ['wreck', 'Wreck']];

export function createWreckView({ $, alongLine, camera, changed = () => {}, controls, fade, flashHint, holder, leaveOthers = () => {}, lightButton, models,
                                  now, edit, parent, picked, previewGroup, projector, render, renderer, restingHint, stage, viewport, world }) {
  // the wreck: drawn under a group that takes its offset (and a drag's, not yet committed)
  const pose = new THREE.Group(); pose.name = 'wreck'; pose.visible = false; parent.add(pose);
  let wid = null, asked = null, drawn = null, extra = null, playing = false;
  let outlineOn = true, outline = null, tilesOfNow = 'wreck', sizing = false, sizeDrag = null, hover = false, gizmoMode = 'translate';
  const forecasts = { whole: null, wreck: null, wreckKey: null };
  const tilesView = createTilesView({ camera, parent: stage });
  const outlineMaterial = new THREE.LineBasicMaterial({ color: 0xdfe8ec, transparent: true, opacity: 0.75 });

  const breaksNow = () => now()?.edit.breaks ?? null;
  const serves = () => leftOf(breaksNow()) === 'wreck';
  // (the offset as drawn: the edit's, with a drag's move, turn or size over it)
  function offsetNow() {
    let o = offsetOf(breaksNow());
    if (extra?.move) o = movedOffset(o, extra.move);
    if (extra?.yaw) o = turnedOffset(o, extra.yaw * 360 / 65536);
    if (extra?.size) o = sizedOffset(o, extra.size);
    return o;
  }
  function placePose() {
    const p = wreckPose(offsetNow());
    pose.position.set(...p.position); pose.rotation.set(0, p.turnY, 0); pose.scale.setScalar(p.scale);
    pose.updateMatrixWorld(true);
  }
  /** The model's edit read again (opened, changed, undone): the wreck it names drawn, at its offset. */
  async function sync() {
    const b = breaksNow(), next = leftOf(b) === 'wreck' ? b.wreck.asset : null;
    if (next !== wid) {
      wid = next; drawn = null; forecasts.wreck = null; forecasts.wreckKey = null;
      for (const c of [...pose.children]) pose.remove(c);
      if (wid) {
        const token = asked = {};
        const ready = await models.picture(wid).catch(() => null);
        if (asked !== token || wid !== next) return;
        if (ready) {
          drawn = { group: previewGroup(ready.parts, null, new THREE.Matrix4()), box: ready.box, name: ready.name };
          drawn.group.traverse(o => { if (o.isMesh) { o.castShadow = !o.material.transparent; o.receiveShadow = true; } });
          pose.add(drawn.group);
        } else drawn = { group: null, box: null, name: wid, failed: true };
        render();
      }
    }
    if (assetWreck && !serves()) setOn(false);
    placePose();
    showWreck();
    if (assetWreck) { askTiles(); drawTiles(); }
    gizmo.place();
  }
  const showWreck = () => { pose.visible = Boolean(drawn?.group) && (assetWreck || playing); };

  // ---- the gizmo: G moves the wreck against the model, R turns it about its pivot, H sizes it (one factor)
  const gizmoPoint = () => {
    if (!assetWreck || !serves() || !drawn?.group || now()?.readOnly || picked() !== 'model') return null;
    const o = offsetNow();
    return P(o.move[0], o.move[1], o.move[2]);
  };
  const commit = (change, label) => {
    extra = null;
    edit(x => ({ ...x, breaks: withOffset(x.breaks, change(offsetOf(x.breaks))) }), null);
    flashHint(`${label}: the wreck ${offsetWords(offsetOf(breaksNow()))} against this model`);
  };
  const gizmo = createViewGizmo({
    camera, dom: renderer.domElement, world, orbit: controls, at: gizmoPoint, modes: ['translate', 'rotate'], freeTurn: true,
    what: 'the wreck against this model', flashHint,
    noCopy: 'The wreck is not copied: it is the one model left where this one breaks',
    said: mode => (mode === 'translate' ? `Move: drag the wreck against this model only (${stepWords(snapMode, {})}); its own asset is not changed`
      : mode === 'rotate' ? `Rotate: turn the wreck about its pivot (${stepsOf(snapMode).turn ? `in steps of ${stepsOf(snapMode).turn}°` : 'to any angle'})` : null),
    preview: change => { extra = change; placePose(); },
    commit: change => commit(o => (change.move ? movedOffset(o, change.move) : turnedOffset(o, change.yaw * 360 / 65536)), change.move ? 'Moved' : 'Turned'),
    revert: () => { extra = null; placePose(); } });
  gizmo.sizes = true;        // (the rail's Size is this view's own handle)
  const setModeOf = gizmo.setMode;
  Object.defineProperty(gizmo, 'mode', { get: () => gizmoMode });
  gizmo.setMode = next => {
    if (next === 'size') { setSizing(true); return true; }
    setSizing(false);
    gizmoMode = next;
    return setModeOf(next);
  };
  function setSizing(on) {
    sizing = Boolean(on) && assetWreck && Boolean(drawn?.group) && !now()?.readOnly;
    if (sizing) { gizmoMode = 'size'; setModeOf('off'); flashHint(`Size: drag the white handle to size the wreck against this model, about its pivot (${stepWords(snapMode, {})})`); }
    else if (gizmoMode === 'size') gizmoMode = 'off';
    handle.visible = sizing;
  }

  // ---- the size handle: a white ball on a stem out of the wreck's box, on its longest side
  const handleMaterial = new THREE.MeshBasicMaterial({ color: 0xffffff, depthTest: false, transparent: true });
  const handle = new THREE.Mesh(new THREE.SphereGeometry(0.5, 16, 12), handleMaterial);
  const stem = new THREE.Line(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(6), 3)),
                              new THREE.LineBasicMaterial({ color: 0xffffff, depthTest: false, transparent: true, opacity: 0.85 }));
  handle.renderOrder = stem.renderOrder = 9; handle.raycast = stem.raycast = () => {};
  handle.visible = false; handle.add(stem);
  world.add(handle);
  function handleNow() {
    if (!drawn?.group) return null;
    pose.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(drawn.group), c = box.getCenter(new THREE.Vector3()), s = box.getSize(new THREE.Vector3());
    const axis = s.x >= s.y && s.x >= s.z ? 'x' : s.z >= s.y ? 'z' : 'y';
    const dir = new THREE.Vector3(axis === 'x' ? 1 : 0, axis === 'y' ? 1 : 0, axis === 'z' ? 1 : 0);
    const at = c.clone(); at[axis] = box.max[axis];
    return { at, dir, length: Math.max(1, s[axis]), up: axis === 'y' };
  }
  const handlePoint = h => h.at.clone().addScaledVector(h.dir, camera.position.distanceTo(h.at) * 0.06);
  function updateHandle() {
    if (!handle.visible) return;
    const h = handleNow();
    if (!h) { handle.visible = false; return; }
    const p = handlePoint(h);
    handle.position.copy(p); scaleMarker(handle, camera, p);
    handleMaterial.color.setHex(sizeDrag || hover ? 0xffe27a : 0xffffff);
    // (the stem from the box's side to the ball, in the ball's own frame)
    const local = handle.worldToLocal(h.at.clone()), line = stem.geometry.attributes.position;
    line.setXYZ(0, local.x, local.y, local.z); line.setXYZ(1, 0, 0, 0); line.needsUpdate = true;
  }
  function handleNear(x, y) {
    if (!sizing) return null;
    const h = handleNow(), s = h && projector()(handlePoint(h));
    return s && Math.hypot(s[0] - x, s[1] - y) <= HANDLE_PICK + 2 ? h : null;
  }
  viewport.addEventListener('pointerdown', e => {
    if (!assetWreck || e.button !== 0) return;
    const h = handleNear(e.clientX, e.clientY);
    if (!h) return;
    const from = alongLine(e.clientX, e.clientY, h.at, h.dir);
    if (from == null) return;
    sizeDrag = { handle: h, from, size: offsetOf(breaksNow()).size, pointerId: e.pointerId };
    e.stopPropagation(); e.preventDefault();
  }, { capture: true });
  window.addEventListener('pointermove', e => {
    if (sizeDrag && e.pointerId === sizeDrag.pointerId) {
      const d = sizeDrag, t = alongLine(e.clientX, e.clientY, d.handle.at, d.handle.dir);
      if (t == null) return;
      const steps = stepsOf(snapMode), length = draggedLength(d.handle.length, t - d.from, d.handle.up ? steps.up : steps.across);
      extra = { size: d.size * (length / d.handle.length) };
      placePose();
      hintWords(`Size: the wreck × ${Math.round(offsetNow().size * 1000) / 1000} against this model (${stepWords(snapMode, { up: d.handle.up })}; about its pivot)`);
      return;
    }
    if (e.buttons || !sizing || e.target !== renderer.domElement) return;
    const near = Boolean(handleNear(e.clientX, e.clientY));
    if (near !== hover) { hover = near; renderer.domElement.style.cursor = near ? 'grab' : ''; }
  });
  window.addEventListener('pointerup', e => { if (sizeDrag && e.pointerId === sizeDrag.pointerId) endSize(true); });
  function endSize(keep) {
    const d = sizeDrag, size = extra?.size;
    sizeDrag = null; extra = null; restingHint();
    if (keep && size != null && size !== d.size) commit(o => sizedOffset(o, size), 'Sized');
    else placePose();
  }
  function hintWords(words) {
    const box = $('dragHint');
    box.hidden = false; box.classList.remove('place');
    const k = document.createElement('kbd'); k.textContent = 'Esc';
    box.replaceChildren(`${words} · `, k, ' puts it back');
  }

  // ---- the whole model as an outline (or faint), and the tiles and cover of either
  function drawOutline(on) {
    if (outline) { holder.remove(outline); outline.traverse(o => o.geometry?.dispose()); outline = null; }
    holder.traverse(o => { if (o.isMesh && o.userData.wreckHidden) { o.visible = true; delete o.userData.wreckHidden; } });
    if (!on) return;
    outline = new THREE.Group(); outline.name = 'whole model outline';
    holder.updateMatrixWorld(true);
    const inverse = holder.matrixWorld.clone().invert();
    holder.traverse(o => {
      if (!o.isMesh || !o.visible) return;
      const lines = new THREE.LineSegments(new THREE.EdgesGeometry(o.geometry, 30), outlineMaterial);
      lines.matrixAutoUpdate = false; lines.matrix.multiplyMatrices(inverse, o.matrixWorld); lines.raycast = () => {};
      outline.add(lines);
      o.visible = false; o.userData.wreckHidden = true;
    });
    holder.add(outline);
  }
  function drawWhole() {
    const on = assetWreck && !playing;
    drawOutline(on && outlineOn);
    fade(on && !outlineOn);
  }
  const aid = () => now()?.aid ?? null;
  const tilesKey = () => JSON.stringify(breaksNow() ?? null);
  let tilesTimer = null;
  function askTiles() {
    const a = aid();
    if (!a) return;
    if (!forecasts.whole) {
      forecasts.whole = { asked: true };
      const c = now().record.collision;
      tilesOf(a, c.mode, c.mode === 'boxes' ? c.cell ?? null : null, 0).then(f => { forecasts.whole = f; drawTiles(); render(); }, e => { forecasts.whole = { none: true, words: `not worked out: ${e.message}` }; render(); });
    }
    const key = tilesKey();
    if (forecasts.wreckKey === key) return;
    clearTimeout(tilesTimer);
    tilesTimer = setTimeout(() => {
      forecasts.wreckKey = key;
      const breaks = breaksNow();
      call('POST', `/assets/models/${encodeURIComponent(a)}/breaks.json`, { breaks, tiles: true, turn: 0 })
        .then(answer => { if (forecasts.wreckKey !== key) return; forecasts.wreck = answer.tiles ?? { none: true, words: answer.problem?.words ?? 'no wreck' }; drawTiles(); render(); },
              e => { if (forecasts.wreckKey === key) { forecasts.wreck = { none: true, words: `not worked out: ${e.message}` }; render(); } });
    }, 150);
  }
  function drawTiles() {
    const f = !assetWreck || tilesOfNow === 'none' ? null : tilesOfNow === 'whole' ? forecasts.whole : forecasts.wreck;
    if (f?.rows) tilesView.draw(f); else tilesView.clear();
  }

  // ---- on and off (the Views row, Shift+K; one view at a time: the asset view's others go off)
  function setOn(on) {
    const next = Boolean(on) && Boolean(now()) && serves();
    if (on && !next) flashHint(now() ? 'The Wreck view shows a model that leaves a wreck: pick its wreck in the Breaking section first' : 'Open a model first');
    if (sizeDrag) endSize(false);
    gizmo.cancel();
    if (next && !assetWreck) leaveOthers();
    setAssetWreck(next);
    if (!next) setSizing(false);
    drawWhole();
    showWreck();
    if (next) { askTiles(); gizmo.setMode(gizmoMode === 'size' || gizmoMode === 'off' ? 'translate' : gizmoMode); } else { tilesView.clear(); setModeOf('off'); }
    drawTiles();
    changed();
    lightButton();
    restingHint();
    if (now()) render();
    return next;
  }
  /** Play's break (asset_breaking.js): the wreck shown in the model's place while it plays, or put back. */
  function playing_(on) { playing = on; showWreck(); if (assetWreck) drawWhole(); }

  // the Views list's switches of the Wreck view
  $('wreckOutline').onchange = e => { outlineOn = e.target.checked; drawWhole(); e.target.blur(); };
  for (const b of $('wreckTilesOf').querySelectorAll('button')) {
    b.onclick = () => { tilesOfNow = b.dataset.of; for (const x of $('wreckTilesOf').querySelectorAll('button')) { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', String(x === b)); } drawTiles(); };
  }

  return {
    sync, setOn, gizmo, playing: playing_,
    get on() { return assetWreck; },
    get serves() { return serves(); },
    get ready() { return Boolean(drawn?.group); },
    get name() { return drawn?.name ?? wid; },
    /** Esc: a size drag or a gizmo drag put back. True where there was one. */
    cancel() { if (sizeDrag) { endSize(false); return true; } return gizmo.cancel(); },
    setMode: next => gizmo.setMode(next),
    /** Each frame: the handle follows the camera, the tiles' shields turn to it. */
    tick() { updateHandle(); tilesView.tick(); if (assetWreck && !gizmo.dragging && !sizeDrag) gizmo.place(); },
    /** The model's holder drawn anew (a load): the outline made again on it. */
    reloaded() { outline = null; if (assetWreck) drawWhole(); forecasts.whole = null; forecasts.wreckKey = null; },
    /** The Breaking fold's lines of the cover each gives, while the view is on. */
    cover: () => coverWords(forecasts.whole?.asked ? null : forecasts.whole, forecasts.wreck),
    /** Closed: drawn nothing, off. */
    closed() { if (assetWreck) setOn(false); wid = null; drawn = null; for (const c of [...pose.children]) pose.remove(c); pose.visible = false; forecasts.whole = null; forecasts.wreck = null; forecasts.wreckKey = null; },
    forPicture(on) { if (assetWreck) { if (on) { setSizing(false); setModeOf('off'); } else gizmo.setMode('translate'); } },
    handlePoint: () => { const h = sizing && handleNow(); return h ? projector()(handlePoint(h)) : null; },
    gizmoPoint: () => { const p = gizmoPoint(); return p ? projector()(p) : null; },
    info: () => ({ on: assetWreck, wreck: wid, drawn: Boolean(drawn?.group), shown: pose.visible, offset: offsetNow(), pose: wreckPose(offsetNow()),
                   mode: gizmoMode, sizing, handleShown: handle.visible, outline: Boolean(outline), outlineOn, tilesOf: tilesOfNow,
                   tilesDrawn: tilesView.drawn ? (tilesOfNow === 'whole' ? 'whole' : 'wreck') : null,
                   forecasts: { whole: forecasts.whole?.counts ?? null, wreck: forecasts.wreck?.counts ?? null },
                   wreckForecast: Boolean(forecasts.wreck) }),
  };
}
