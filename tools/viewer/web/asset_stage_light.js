// The asset view's light on its stage (the asset library plan, 9.2; stage L3b): the dock's Light choice, Stage or As in
// the open map, the stage's sun turned by a gizmo (its heading on one ring, its height on the other) and a test light
// moved by one, both under the Snap setting (Snap off: as dragged; nothing rounded), the test light's switch, colour
// and brightness in the panel's Light section. It is a view property kept for the session (storage.js), never written
// into the asset; a Bake preview is given it (asset_stage_rules.js stageInputs).
//
// While a model is open: in Stage, the scene's sun is the stage's (its colour and brightness the time of day's noon,
// its way the gizmo's) with a dim fill for what the stage's floor bounces, and the map's fog and grade are left out
// (the stage's own atmosphere: none); in As in map, the sun, sky light, fog, grade and bloom are the open map's as its
// view draws them. Either way the map's local lights are off (their scenery is not here), and the sun frames the model
// for its shadow. The test light is a point light on the stage, drawn live while no Bake preview lights the model.
//
// The sun and the test light are picked with a click on their markers, as every thing in a view is; a click on the
// model, or Esc, gives the view back to the model's pivot gizmo. createStageLight takes what it needs as one argument
// object, made by asset_view.js.
import * as THREE from 'three';
import { createViewGizmo } from './view_gizmo.js';
import { scaleMarker } from './lights_view.js';
import { activeMapId, snapMode } from './editor_state.js';
import { stepWords, stepsOf } from './snap_steps.js';
import { recallSession, rememberSession } from './storage.js';
import { LIGHT_BRIGHTNESS, STAGE_FILL, STAGE_SUN, bytesOf, hexOf, stageInputs, stageState, stageWords, sunDirection,
         sunOfDirection } from './asset_stage_rules.js';

const KEY = 'workshop.assetStage';
const P = (x, y, z) => new THREE.Vector3(x, z, y);
const linear = bytes => new THREE.Color().setRGB(...bytes.map(v => v / 255), THREE.SRGBColorSpace);

export function createStageLight({ $, camera, controls, renderer, world, stage, sun, hemisphere, flashHint, mapName, projector,
                                   changed = () => {} }) {
  let state = null, picked = 'model', box = [-48, -48, 0, 48, 48, 96], bakedNow = false, saved = null;
  // ---- the markers: the sun in the sky over the model, a line down to it; the test light's bulb
  const helpers = new THREE.Group(); helpers.name = 'asset stage light'; helpers.visible = false;
  world.add(helpers);
  const sunMarker = new THREE.Mesh(new THREE.SphereGeometry(0.9, 16, 12), new THREE.MeshBasicMaterial({ color: 0xffd65a, depthTest: false, transparent: true }));
  sunMarker.renderOrder = 9;
  const sunLine = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()]),
                                 new THREE.LineDashedMaterial({ color: 0xffd65a, transparent: true, opacity: 0.6, depthTest: false, dashSize: 14, gapSize: 10 }));
  sunLine.renderOrder = 8;
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.7, 16, 12), new THREE.MeshBasicMaterial({ color: 0xffffff, depthTest: false, transparent: true }));
  bulb.renderOrder = 9;
  const ring = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.SphereGeometry(1, 12, 6)), new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.25, depthTest: false }));
  helpers.add(sunMarker, sunLine, bulb, ring);
  // the test light itself, on the stage (in the scene's content, so the Game look's frame draws it)
  const point = new THREE.PointLight(0xffffff, 0, 512, 2);
  point.castShadow = false;

  const centre = () => P((box[0] + box[3]) / 2, (box[1] + box[4]) / 2, (box[2] + box[5]) / 2);
  const reach = () => Math.max(320, 1.6 * Math.hypot(box[3] - box[0], box[4] - box[1], box[5] - box[2]));
  // where the sun's marker stands: up the sun's way from the model's middle
  function sunPoint() {
    const d = sunDirection(state.sun);
    return centre().add(P(-d[0], -d[1], -d[2]).multiplyScalar(reach()));
  }
  const lightPoint = () => P(...state.test.at);
  const mapMode = () => state?.mode === 'map';

  // ---- the gizmos (view_gizmo.js): the sun's two rings, the test light's arrows
  const sunGizmo = createViewGizmo({
    camera, dom: renderer.domElement, world, orbit: controls, flashHint,
    at: () => (state && picked === 'sun' && !mapMode() ? sunPoint() : null), modes: ['rotate'],
    what: 'the stage\'s sun', noCopy: 'The sun is not copied', noTurn: null,
    // (its rings: its own up and its side, so one turns its heading and the other its height)
    tilt: () => new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), (90 - state.sun.heading) * Math.PI / 180),
    said: () => `Sun: turn its rings for its heading and height (${stepsOf(snapMode).turn ? `in steps of ${stepsOf(snapMode).turn}°` : 'smoothly'})`,
    preview: change => { dragSun = change ? turned(change.turn) : null; drawSun(); },
    commit: change => { state.sun = turned(change.turn); dragSun = null; keep(`Sun: heading ${Math.round(state.sun.heading)}°, height ${Math.round(state.sun.height)}°`); },
    revert: () => { dragSun = null; drawSun(); } });
  let dragSun = null, dragLight = null;
  // a turn of the gizmo's rings put on the way to the sun: its heading and height from where the marker would go
  function turned(turn) {
    const d = sunDirection(state.sun), to = P(-d[0], -d[1], -d[2]).applyQuaternion(turn);
    return sunOfDirection([-to.x, -to.z, -to.y]);
  }
  const lightGizmo = createViewGizmo({
    camera, dom: renderer.domElement, world, orbit: controls, flashHint,
    at: () => (state && picked === 'light' && state.test.on ? lightPoint() : null), modes: ['translate'],
    what: 'the test light', noCopy: 'The test light is not copied: there is one', noTurn: 'A point light is not turned',
    said: () => `Test light: drag it (${stepWords(snapMode, {})})`,
    preview: change => { dragLight = change ? change.move : null; drawLight(); },
    commit: change => { state.test.at = state.test.at.map((v, i) => v + change.move[i]); dragLight = null; keep('Test light moved'); },
    revert: () => { dragLight = null; drawLight(); } });

  function keep(words) {
    rememberSession(KEY, JSON.stringify(state));
    if (words) flashHint(words);
    askShadows();
    place(); changed();
  }
  // ---- the sun's shadow map. The draw loop draws it only when asked (app.js: an edit of the map asks, and it asks once a
  // second besides), and nothing here is such an edit: so the stage asks for it itself when its sun, the sun's frame or
  // the model under it changes, else the frame drew the shadow from where the sun had been for up to a second (F-870).
  // The sun's own mark is the signal: three clears it once it has drawn that light's shadow (info's `shadows`).
  let shadowKey = null;
  function askShadows() { sun.shadow.needsUpdate = true; renderer.shadowMap.needsUpdate = true; }
  function shadowsNow() {
    const key = [sun.position, sun.target.position].flatMap(v => v.toArray().map(n => n.toFixed(1))).join()
      + `|${sun.shadow.camera.right}|${sun.shadow.camera.far}|${sun.castShadow}`;
    if (key !== shadowKey) { shadowKey = key; askShadows(); }
    if (!sun.castShadow) sun.shadow.needsUpdate = false;           // (no shadow to draw: nothing waits for one)
    else if (sun.shadow.needsUpdate) renderer.shadowMap.needsUpdate = true;
  }
  // ---- what the scene's lights are while the model is open
  function drawSun() {
    if (!state) return;
    const s = dragSun ?? state.sun, d = sunDirection(s), at = centre().add(P(-d[0], -d[1], -d[2]).multiplyScalar(reach()));
    sunMarker.position.copy(at);
    const line = sunLine.geometry.attributes.position;
    line.setXYZ(0, ...centre().toArray()); line.setXYZ(1, ...at.toArray()); line.needsUpdate = true;
    sunLine.computeLineDistances();
  }
  function drawLight() {
    if (!state) return;
    const m = dragLight ?? [0, 0, 0], at = P(state.test.at[0] + m[0], state.test.at[1] + m[1], state.test.at[2] + m[2]);
    bulb.position.copy(at); ring.position.copy(at);
    ring.scale.setScalar(state.test.radius);
    bulb.material.color.copy(linear(state.test.color));
    point.position.copy(at);
  }
  // (a picture of the model: the markers and the gizmos hidden, as `mapmaker shots asset` takes it)
  let hidden = false;
  function place() {
    if (!state) return;
    helpers.visible = !hidden;
    sunMarker.visible = sunLine.visible = !mapMode();
    bulb.visible = ring.visible = state.test.on;
    drawSun(); drawLight();
    sunGizmo.place(); lightGizmo.place();
    if (hidden) { sunGizmo.setMode('off'); lightGizmo.setMode('off'); }
  }
  /** For a picture: the markers and the gizmos hidden (true), or shown again. */
  function forPicture(on) {
    hidden = Boolean(on);
    if (hidden) { letGo(); pick('model'); }
    place();
  }
  /** Each frame while a model is open, after the map's lighting has set the scene's: the stage's sun put in its place. */
  function tick() {
    if (!state) return;
    scaleMarker(sunMarker, camera, sunMarker.position);
    scaleMarker(bulb, camera, bulb.position);
    const c = centre(), r = reach() * 2;
    if (!mapMode()) {
      const d = sunDirection(dragSun ?? state.sun);
      sun.color.copy(linear(STAGE_SUN.color)); sun.intensity = STAGE_SUN.brightness * Math.PI;
      sun.position.copy(c).add(P(-d[0], -d[1], -d[2]).multiplyScalar(r));
      hemisphere.color.setRGB(...STAGE_FILL.sky); hemisphere.groundColor.setRGB(...STAGE_FILL.ground); hemisphere.intensity = STAGE_FILL.strength * Math.PI;
      sun.castShadow = true;
    } else {
      // (the map's sun as its lighting set it, its way kept, moved over the model)
      const way = sun.position.clone().sub(sun.target.position).normalize();
      sun.position.copy(c).addScaledVector(way, r);
    }
    sun.target.position.copy(c); sun.target.updateMatrixWorld();
    const cam = sun.shadow.camera, half = reach();
    if (cam.right !== half || cam.far !== 4 * r) {
      cam.left = cam.bottom = -half; cam.right = cam.top = half; cam.near = 1; cam.far = 4 * r; cam.updateProjectionMatrix();
    }
    // (the test light: drawn live while no Bake preview lights the model; a preview has it in its light)
    point.intensity = state.test.on && !bakedNow ? state.test.brightness * Math.PI * 2 : 0;
    point.distance = state.test.radius;
    point.color.copy(linear(state.test.color));
    shadowsNow();
  }

  /** A model opened: the session's stage light (or the start, the test light by the model's box), the markers up. */
  function opened(modelBox) {
    box = modelBox;
    let kept = null;
    try { kept = JSON.parse(recallSession(KEY) ?? 'null'); } catch { kept = null; }
    if (!saved) {
      const c = sun.shadow.camera;
      saved = { shadow: [c.left, c.right, c.top, c.bottom, c.near, c.far], target: sun.target.position.clone(), position: sun.position.clone() };
    }
    state = stageState(kept, box);
    picked = 'model';
    if (!point.parent) stage.add(point);
    askShadows();
    showMode(); place();
  }
  /** Closed: the markers gone, the sun's frame given back to the map (its lighting sets the rest again). */
  function closed() {
    sunGizmo.cancel(); lightGizmo.cancel();
    picked = 'model'; state = null; helpers.visible = false;
    sunGizmo.place(); lightGizmo.place();
    if (saved) {
      const c = sun.shadow.camera;
      [c.left, c.right, c.top, c.bottom, c.near, c.far] = saved.shadow; c.updateProjectionMatrix();
      sun.target.position.copy(saved.target); sun.position.copy(saved.position); sun.target.updateMatrixWorld();
      saved = null;
    }
  }
  function boxed(modelBox) { box = modelBox; askShadows(); place(); }
  /** Stage or As in map (the dock's Light). */
  function setMode(mode) {
    if (!state || state.mode === mode) return;
    state.mode = mode;
    if (mode === 'map' && picked === 'sun') picked = 'model';
    keep(mode === 'map' ? `Light as in ${mapName()}` : 'The stage\'s own light');
    showMode();
  }
  function showMode() {
    const seg = $('assetLightMode');
    for (const b of seg.querySelectorAll('button')) {
      const on = b.dataset.value === state?.mode;
      b.classList.toggle('on', on); b.setAttribute('aria-pressed', on);
      if (b.dataset.value === 'map') b.title = `As in ${mapName()}: its sun or moon, sky light, fog, grade and bloom as its view draws them`;
    }
    seg.title = stageWords(state?.mode ?? 'stage', mapName());
  }
  $('assetLightMode').addEventListener('click', e => { const b = e.target.closest('button'); if (b) setMode(b.dataset.value); });

  // ---- picking the sun or the test light with a click on its marker (a press that does not drag)
  let down = null;
  renderer.domElement.addEventListener('pointerdown', e => { down = state && e.button === 0 ? [e.clientX, e.clientY] : null; }, { capture: true });
  renderer.domElement.addEventListener('pointerup', e => {
    if (!down || !state || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 4) return;
    if (sunGizmo.busy() || lightGizmo.busy()) return;
    const near = (o, visible) => { if (!visible) return Infinity; const s = projector()(o.position); return s ? Math.hypot(s[0] - e.clientX, s[1] - e.clientY) : Infinity; };
    const dSun = near(sunMarker, !mapMode()), dLight = near(bulb, state.test.on);
    const next = Math.min(dSun, dLight) > 14 ? 'model' : dSun < dLight ? 'sun' : 'light';
    if (next === picked) return;
    pick(next);
  });
  function pick(next) {
    picked = next;
    if (next === 'sun') sunGizmo.setMode('rotate');
    if (next === 'light') lightGizmo.setMode('translate');
    place();
    if (next === 'model') flashHint('The model: Move (G) drags it on its pivot');
  }
  /** T: the stage's sun picked, its rings shown (Stage only: As in map's sun is the map's). */
  function pickSun() {
    if (!state) return;
    if (mapMode()) { flashHint('As in map: the sun is the map\'s. Stage turns the stage\'s own'); return; }
    pick('sun');
    flashHint('The stage\'s sun: drag a ring to turn it (heading or height); Esc lets it go');
  }
  /** Esc: the sun or the test light let go (true where one was picked). */
  function letGo() {
    if (sunGizmo.cancel() || lightGizmo.cancel()) return true;
    if (picked === 'model') return false;
    pick('model');
    return true;
  }

  // ---- the panel's Light section: the test light's switch, colour and brightness
  function panel(el, readOnly) {
    if (!state) return [];
    const t = state.test;
    const on = el('input', { type: 'checkbox', checked: t.on });
    on.onchange = () => { state.test.on = on.checked; if (!on.checked && picked === 'light') picked = 'model'; keep(on.checked ? 'Test light on: click its bulb to move it' : 'Test light off'); };
    const colour = el('input', { type: 'color', value: hexOf(t.color), className: 'colourinput', title: 'The test light\'s colour' });
    colour.onchange = () => { const c = bytesOf(colour.value); if (c) { state.test.color = c; keep('Test light colour'); } };
    const bright = el('input', { type: 'number', min: LIGHT_BRIGHTNESS[0], max: LIGHT_BRIGHTNESS[1], step: 0.1, value: String(t.brightness), className: 'glowinput',
                                 title: `Its brightness, ${LIGHT_BRIGHTNESS[0]} to ${LIGHT_BRIGHTNESS[1]} (a map's lamp is about 1 to 4)` });
    bright.setAttribute('aria-label', 'The test light\'s brightness');
    bright.onchange = () => {
      const v = Number(bright.value);
      if (!Number.isFinite(v)) { bright.value = String(state.test.brightness); return; }
      state.test.brightness = Math.min(LIGHT_BRIGHTNESS[1], Math.max(LIGHT_BRIGHTNESS[0], v)); keep(`Test light brightness ${state.test.brightness}`);
    };
    bright.onkeydown = ev => { if (ev.key === 'Enter') { ev.preventDefault(); bright.blur(); } };
    colour.disabled = bright.disabled = !t.on;
    void readOnly;
    return [el('div', { className: 'row testlight' }, el('label', { className: 'check' }, on, ' Test light'), colour, bright),
            el('p', { className: 'lightnote', title: mapMode() ? stageWords('map', mapName()) : stageWords('stage', mapName()),
              textContent: mapMode() ? `As in ${mapName()} · excludes scenery and lamps` : 'Stage sun · T to turn' })];
  }

  /** The test hooks': where on the screen a ring of the sun's gizmo is nearest the camera ('Y' its heading's, 'X' its
   *  height's), as TransformControls sizes it, or null while the sun is not picked. */
  function ringPoint(axis) {
    if (picked !== 'sun' || !sunGizmo.enabled) return null;
    const at = sunGizmo.proxy.position, q = sunGizmo.proxy.quaternion, c = sunGizmo.controls;
    const factor = at.distanceTo(camera.position) * Math.min(1.9 * Math.tan(Math.PI * camera.fov / 360) / camera.zoom, 7);
    const r = 0.5 * factor * c.size / 4;
    const normal = (axis === 'Y' ? new THREE.Vector3(0, 1, 0) : new THREE.Vector3(1, 0, 0)).applyQuaternion(q);
    const toEye = camera.position.clone().sub(at);
    const inPlane = toEye.sub(normal.clone().multiplyScalar(toEye.dot(normal)));
    if (inPlane.lengthSq() < 1e-9) return null;
    return projector()(at.clone().add(inPlane.normalize().multiplyScalar(r)));
  }

  return {
    opened, closed, boxed, tick, setMode, letGo, panel, pick, pickSun, ringPoint, forPicture,
    /** The test hooks': whether its markers, the sun's rings and the test light's arrows are drawn (open or closed). */
    shown: () => ({ markers: helpers.visible, rings: sunGizmo.helper.visible, arrows: lightGizmo.helper.visible }),
    /** The test hooks': the gizmo's middle on the screen (the test light's), or null. */
    gizmoPoint: () => (picked === 'light' && lightGizmo.enabled ? projector()(lightGizmo.proxy.position) : picked === 'sun' && sunGizmo.enabled ? projector()(sunGizmo.proxy.position) : null),
    /** What a Bake preview is given of it (the sun as the view draws it in As in map). */
    inputs: () => (state ? stageInputs(state, mapMode() ? mapSun() : null) : null),
    /** Whether a Bake preview lights the model (the test light then drawn by it, not live). */
    set baked(on) { bakedNow = Boolean(on); },
    get picked() { return picked; },
    get mode() { return state?.mode ?? null; },
    get busy() { return sunGizmo.dragging || lightGizmo.dragging; },
    /** The test hooks' look at it: the state and the markers' places on the screen. */
    info: () => (state ? { ...structuredClone(state), picked, sunAt: projector()(sunMarker.position), lightAt: state.test.on ? projector()(bulb.position) : null,
                           gizmo: picked === 'sun' ? sunGizmo.mode : picked === 'light' ? lightGizmo.mode : null, inputs: stageInputs(state, mapMode() ? mapSun() : null),
                           // (the sun's shadow map: 'asked' until a frame has drawn it since the last change, F-870)
                           shadows: !sun.castShadow ? 'none' : sun.shadow.needsUpdate ? 'asked' : 'drawn' } : null),
    /** The model under the sun changed (asset_view.js: another one, or its size, pivot or turn): its shadow drawn again. */
    askShadows,
    /** Set the stage light directly (the test hooks and `mapmaker shots asset`): what is given replaces what it names. */
    set: next => { if (!state) return; state = stageState({ ...state, ...next, test: { ...state.test, ...(next.test ?? {}) }, sun: { ...state.sun, ...(next.sun ?? {}) } }, box); keep(null); showMode(); },
  };

  // the open map's sun as the view draws it now (the scene's sun, set by the map's lighting): its way, colour and
  // brightness for a Bake preview As in map
  function mapSun() {
    const way = sun.position.clone().sub(sun.target.position).normalize();
    const c = sun.color.clone().convertLinearToSRGB();
    return { direction: [-way.x, -way.z, -way.y], color: [c.r, c.g, c.b].map(v => Math.round(255 * Math.min(1, Math.max(0, v)))),
             brightness: sun.intensity / Math.PI, map: activeMapId };
  }
}
