// The asset view (the asset library plan, section 9 and 10.1; design 2A of its mock designs, with 2C's costs beside
// each picture size and its light chip): a model opens as a document of its own over what was open, the header's
// second button reading "Model · <name>". The map or prefab stays as it was, with its selection, camera and unsaved
// work, out of sight, and comes back on Close. Here:
// - the stage: the model alone on a floor of tiles with the grid, a labelled soldier for scale and a cross on the
//   floor where its pivot is, drawn as a placement is (model_wiring.js, clipboard.js previewGroup) in the Look the dock
//   shows, lit by the open map's light (the dock's chip: Live light);
// - its size (one factor of the file's, 0.01 to 100) by white handles on stems out of its box (H, the rail's Size),
//   and its pivot by moving the model on it with a view gizmo (G, the rail's Move: view_gizmo.js), both under the Snap
//   setting on every axis (Snap off: continuous; nothing is rounded); the explicit commands (its lowest point on the
//   ground; its box's corner, the middle of its foot, the middle of its front edge; the file's origin) in the panel;
// - the Collision view (Shift+O, a row of the Views list: views.js) drawing its collision solids over it, the model
//   faint behind them (design 2A's picture), the mode chosen from those the server says the Build makes; in My boxes
//   (mode own) the user's own boxes, added, picked, moved, turned and sized there (asset_boxes.js, stage C1);
// - the Tiles view (Shift+I: asset_tiles_view.js) drawing on the floor what the Collision section's forecast says, the
//   model faint, turned a quarter by R (its gizmo and handles put away while it is turned);
// - the Lightmap view (Shift+M: asset_lightmap_view.js) drawing the Build's own chart layout on it at the density chosen;
// - the Breaking section (asset_breaking.js): what is left when it breaks, its wreck, hit points, effect, blast (its ring
//   on the stage) and baked shadow, Play (Space), and the Wreck view (Shift+K: asset_wreck_view.js) lining the wreck up;
// - its light (asset_stage_light.js): the stage's own sun, turned by a gizmo, or as in the open map, and a test light
//   moved by one; Bake preview (asset_bake.js) lighting it as the Build's relight of it alone on the blank stage; the
//   Source look and Compare (source_look.js), its file as a glTF viewer draws it; Game camera (C: game_camera.js);
// - the panel: name and tags, size and pivot, materials (each slot's textures, the pictures they are made from and what
//   each size of them costs, and its glow strength, drawn on the stage at that strength where its shader follows it),
//   collision (with what one placement does to the tiles round it and their cover, for the mode and cell looked at:
//   asset_page.tiles), flags (the roles a placement takes), light, weight (asset_weight.py's one placement) and notes;
// - the header's Model menu: Save (Ctrl+S), Save as new…, Reimport… (a new file, what it changes shown first in the
//   Import window: asset_import.js), Export (a bundle: asset_exchange.py), Close; Place, which goes back to what was open and puts the
//   model on the pointer as the Add panel's Models do. An asset saved elsewhere since answers Save with the conflict and
//   the builder's two choices; one of a newer editor opens read only, saying why; one that can't be read says why.
// Its edits are its own undo steps (Ctrl+Z, Ctrl+Y), never the map's. While it is open the map's keys, picks and views
// stand aside (editor_state.js assetOpen: navigation.js, pointer_wiring.js, views.js read it).
//
// createAssetView takes what it needs of app.js as one argument object, when app.js makes it; app.js's draw loop calls
// tick() each frame before it draws. Its own state is the model open (state) and the map's things it put aside (kept).
import * as THREE from 'three';
import { collisionOf, lightLayout, modelWeight, saveModel, tilesOf } from './asset_api.js';
import { createSlotMaterials } from './asset_slot_materials.js';
import { DENSITIES, GLOW_HIGH, GLOW_LOW, MODE_TIPS, MODE_WORDS, ROLES, ROLE_WORDS, boundWith, changesOf, chartsLine, chartsTip, collisionLine, collisionShort, dirtyOf, editOf, factorLine,
         flagsWith, glowTyped, glowWith, liveBox, liveTransform, pivotCommand, pivotLine, pivotMoved, rolesLine, rolesOf, rolesShort, sizeDragged,
         sizeLine, tileLines } from './asset_view_rules.js';
import { ROLE_WORDS as TEXTURE_WORDS, mb, pictureSizes, textureLine, weightWords } from './asset_words.js';
import { drawAssetWeight } from './weight_box.js';
import { activeMapId, assetCollision, assetLightmap, assetTiles, assetTurn, assetWreck, builderMode, data, mapCatalogue, setAssetCollision, setAssetLightmap,
         setAssetOpen, setAssetTiles, setAssetTurn, snapMode } from './editor_state.js';
import { createStageLight } from './asset_stage_light.js';
import { createScaleGuide } from './asset_scale_guide.js';
import { createAssetBake } from './asset_bake.js';
import { SOURCE_WORDS, createSourceLook } from './source_look.js';
import { createLightmapView } from './asset_lightmap_view.js';
import { buildNotes } from './asset_lightmap_rules.js';
import { fitZoom, gameCameraPose } from './game_camera.js';
import { withoutLocalLights } from './lighting.js';
import { TURNS, TURN_WORDS, createTilesView } from './asset_tiles_view.js';
import { createViewGizmo } from './view_gizmo.js';
import { HANDLE_PICK } from './handles.js';
import { scaleMarker } from './lights_view.js';
import { draggedLength } from './size_rules.js';
import { stepsOf, stepWords } from './snap_steps.js';
import { askLeave, modalOpen } from './modal.js';
import { exportAsset } from './asset_library.js';
import { createAssetBreaking } from './asset_breaking.js';
import { createAssetBoxes } from './asset_boxes.js';
import { commitTyping, fieldKey, typingIn } from './view_keys.js';

const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };
// the game's axes on the page's (x, y up, z): game x, y, z are the page's x, z, y
const P = (x, y, z) => new THREE.Vector3(x, z, y);
const TILE = 96;
// the keys the map's own handlers keep while a model is open: the camera's (navigation.js panCamera) and the Look (K)
const PASS = new Set(['w', 'a', 's', 'd', 'q', 'e', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright', 'shift', 'control', 'alt', 'k', 'pageup', 'pagedown']);
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
const when = iso => (iso ? new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }) : '');

export function createAssetView({ $, alongLine, banner, camera, content, controls, flashHint, ghostLikeness = null, gizmo, hasExtension, hemisphere, importer,
                                   lightButton, mapName, models, pictureOf = () => document.createElement('canvas'), previewGroup, programFrame, projectId,
                                   projector, relight, renderer, restingHint, restoreSelection, select, setLibraryScope, showPieces, showPop, sun, viewport,
                                   world, onSaved = () => {}, slotMaterials: slotDeps = null }) {
  let state = null, kept = null, sizing = false, hover = null, sizeDrag = null, saving = false;
  // (what is in the world before the view's own parts add theirs: those the parts add are the view's, KEEP's)
  const before = new Set(world.children);
  const stage = new THREE.Group(); stage.name = 'asset stage';
  // (the model and its solids turned together about the pivot while the Tiles view looks at a turn)
  const turnGroup = new THREE.Group(); stage.add(turnGroup);
  const holder = new THREE.Group(); turnGroup.add(holder);
  // (a slot bound to one of the user's materials from pictures, its Choose… and Reset: asset_slot_materials.js, L4b)
  // (a slot by its place in the record's slots, its name for the words: two may be named alike, KB-176)
  const slotMaterials = slotDeps && createSlotMaterials({ holder, flashHint, drawPart, ...slotDeps, onBind: (k, ref) => {
    const name = state?.edit.slots?.[k]?.name ?? 'The slot';
    edit(x => boundWith(x, k, ref), null);
    flashHint(ref ? `${name}: ${slotMaterials.nameOf(ref.asset) ?? ref.asset} (revision ${ref.revision}) · Ctrl+Z puts it back`
      : `${name}: the file's own material again · Ctrl+Z puts it back`);
  } });
  const solidsLayer = new THREE.Group(); turnGroup.add(solidsLayer);
  const tilesView = createTilesView({ camera, parent: stage });
  const handlesLayer = new THREE.Group(); handlesLayer.name = 'asset handles';
  const handleMeshes = [];
  const stems = new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(18), 3)),
                                       new THREE.LineBasicMaterial({ color: 0xffffff, depthTest: false, transparent: true, opacity: 0.85 }));
  stems.renderOrder = 9; handlesLayer.add(stems);
  for (let i = 0; i < 3; i++) {
    const material = new THREE.MeshBasicMaterial({ color: 0xffffff, depthTest: false, transparent: true });
    const mesh = new THREE.Mesh(new THREE.SphereGeometry(0.5, 16, 12), material);
    mesh.renderOrder = 9; mesh.raycast = () => {}; mesh.userData.material = material;
    handlesLayer.add(mesh); handleMeshes.push(mesh);
  }
  handlesLayer.visible = false;
  world.add(handlesLayer);

  // ---- the stage: a floor of tiles, its grid, the pivot's cross and a soldier for scale
  const floorMaterial = new THREE.MeshStandardMaterial({ color: 0x3e4a44, roughness: 1, metalness: 0 });
  const gridMaterial = new THREE.LineBasicMaterial({ color: 0x8fb39a, transparent: true, opacity: 0.35 });
  // (the pivot's cross: bright where it is seen, faint through the model)
  const crossMaterial = new THREE.LineBasicMaterial({ color: 0xffe27a });
  const crossThrough = new THREE.LineBasicMaterial({ color: 0xffe27a, depthTest: false, transparent: true, opacity: 0.3 });
  const guide = createScaleGuide();
  stage.add(guide.group);
  const solidMaterial = new THREE.MeshBasicMaterial({ color: 0x9be37a, transparent: true, opacity: 0.22, depthWrite: false, side: THREE.DoubleSide });
  const solidEdges = new THREE.LineBasicMaterial({ color: 0xb8f59a, transparent: true, opacity: 0.9 });
  // (the Collision view's model: each of its materials as a faint copy, writing no depth and casting no shadow, so the
  // solids read clearly in front of it, as design 2A's picture draws it; made once a material, put back on leaving)
  const FAINT = 0.3, faint = new Map();
  // Changing a glass slot to a picture material (or resetting it) also changes whether it casts a shadow.
  function drawPart(o, base, faded = Boolean(o.userData.drawn)) {
    if (faded) {
      o.userData.drawn = base;
      if (!faint.has(base)) {
        const m = base.clone(); m.transparent = true; m.opacity = FAINT; m.depthWrite = false;
        faint.set(base, m);
      }
      o.material = faint.get(base);
    } else {
      delete o.userData.drawn;
      o.material = base;
    }
    o.castShadow = !o.material.transparent;
  }
  function fadeModel(on) {
    holder.traverse(o => {
      if (!o.isMesh) return;
      if (on || o.userData.drawn) drawPart(o, o.userData.drawn ?? o.material, on);
    });
  }
  function dropFaint() { for (const m of faint.values()) m.dispose(); faint.clear(); }
  let floor = null;
  function buildFloor(box) {
    if (floor) { stage.remove(floor); floor.traverse(o => o.geometry?.dispose()); }
    floor = new THREE.Group();
    const span = Math.max(6, Math.ceil(Math.max(box[3] - box[0], box[4] - box[1]) / TILE) + 6);
    const half = Math.ceil(span / 2) * TILE;
    const plate = new THREE.Mesh(new THREE.PlaneGeometry(2 * half, 2 * half).rotateX(-Math.PI / 2), floorMaterial);
    plate.position.y = -0.5; plate.receiveShadow = true; plate.raycast = () => {};
    const points = [];
    for (let v = -half; v <= half; v += TILE) points.push(P(v, -half, 0), P(v, half, 0), P(-half, v, 0), P(half, v, 0));
    const lines = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(points), gridMaterial);
    const c = 28, crossGeometry = new THREE.BufferGeometry().setFromPoints([P(-c, 0, 0), P(c, 0, 0), P(0, -c, 0), P(0, c, 0), P(0, 0, 0), P(0, 0, c)]);
    const cross = new THREE.LineSegments(crossGeometry, crossMaterial), through = new THREE.LineSegments(crossGeometry, crossThrough);
    through.renderOrder = 8;
    guide.group.position.copy(P(box[0] - TILE * 0.75, (box[1] + box[4]) / 2, 0));
    floor.add(plate, lines, cross, through);
    stage.add(floor);
  }

  // ---- the model drawn at the edit's size and pivot (the mesh is the record's, moved and scaled: asset_view_rules.js)
  let extra = null;       // a drag's move or size not yet committed: { move } or { size }
  const editNow = () => (extra?.size ? { ...state.edit, size: extra.size } : state.edit);
  function apply() {
    if (!state) return;
    const e = editNow(), { k, move } = liveTransform(state.record, e);
    const m = extra?.move ?? [0, 0, 0];
    holder.scale.setScalar(k);
    holder.position.copy(P(move[0] + m[0], move[1] + m[1], move[2] + m[2]));
    solidsLayer.scale.copy(holder.scale); solidsLayer.position.copy(holder.position);
    holder.updateMatrixWorld(true); solidsLayer.updateMatrixWorld(true);
    boxes.draw();           // (its own boxes follow the model on its pivot and its size while they are dragged)
  }
  // (the edit as drawn: with a drag's size, and a move of the model on its pivot as the pivot moved the other way)
  const liveEdit = () => (state && extra?.move ? { ...editNow(), pivot: pivotMoved(state.edit, extra.move) } : state ? editNow() : null);
  // the box the edit stands the model in, with a drag's move
  function boxNow() {
    const b = liveBox(state.record, editNow()), m = extra?.move ?? [0, 0, 0];
    return b.map((v, i) => v + m[i % 3]);
  }
  function drawSolids(solids) {
    for (const child of [...solidsLayer.children]) { solidsLayer.remove(child); child.geometry?.dispose(); }
    if (state?.edit.collision.mode === 'own') solids = [];      // (the edit's own boxes are asset_boxes.js's to draw)
    // (the solids are the record's, at its saved size and pivot, game axes: drawn in the page's under the same move)
    for (const solid of solids ?? []) {
      const positions = [];
      for (let i = 0; i < solid.length; i += 3) positions.push(solid[i], solid[i + 2], solid[i + 1]);
      const g = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
      g.computeVertexNormals();
      const mesh = new THREE.Mesh(g, solidMaterial); mesh.raycast = () => {}; mesh.renderOrder = 2;
      const edges = new THREE.LineSegments(new THREE.EdgesGeometry(g, 20), solidEdges); edges.raycast = () => {}; edges.renderOrder = 3;
      solidsLayer.add(mesh, edges);
    }
    solidsLayer.visible = assetCollision;
  }

  // ---- the pivot's gizmo: the model moved on its pivot (G); size by handles (H); Select (V) neither
  const gizmoPoint = () => {
    if (!state || state.readOnly || stageLight.picked !== 'model' || assetWreck || (assetCollision && boxes.picked != null)) return null;
    const b = boxNow();
    return P((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, b[2]);
  };
  const pivotGizmo = createViewGizmo({
    camera, dom: renderer.domElement, world, orbit: controls, at: gizmoPoint, modes: ['translate'],
    what: 'the model on its pivot', flashHint,
    noTurn: 'A model is not turned here: its placements are turned in the map (R there)',
    noCopy: 'A model is not copied here: Duplicate it on the Open window\'s Assets side',
    said: mode => (mode === 'translate' ? `Move: drag the model on its pivot, the cross on the floor (${stepWords(snapMode, {})})` : null),
    preview: change => { extra = change ? { move: change.move } : null; apply(); },
    commit: change => { extra = null; edit(e => ({ ...e, pivot: pivotMoved(e, change.move) }), 'Move on its pivot'); },
    revert: () => { extra = null; apply(); } });
  pivotGizmo.sizes = true;        // (the rail's Size is this view's own: navigation.js toolButtons)
  const turnOff = pivotGizmo.setMode;
  let gizmoMode = 'translate';
  // (the rail lights Size, Move or Select by the mode: Size is the view's own handles, the gizmo's arrows put away)
  Object.defineProperty(pivotGizmo, 'mode', { get: () => gizmoMode });
  pivotGizmo.setMode = next => {
    if (next === 'size') { setSizing(true); return true; }
    setSizing(false);
    gizmoMode = next === 'rotate' ? gizmoMode : next;
    return turnOff(next);
  };
  function setSizing(on) {
    sizing = on && Boolean(state) && !state.readOnly;
    if (sizing) { gizmoMode = 'size'; turnOff('off'); flashHint(`Size: drag a white handle to size the whole model about its pivot (${stepWords(snapMode, {})})`); }
    else if (gizmoMode === 'size') gizmoMode = 'off';
    handlesLayer.visible = sizing;
  }

  // ---- its light, its Bake preview, its Source look and its Lightmap view (their modules; the view tells them of changes)
  const meshesOf = () => { const out = []; holder.traverse(o => { if (o.isMesh && !o.userData.lightmapLine) out.push(o); }); return out; };
  let builtTiles = null, counts = null;      // (a Bake preview's tiles, the Build's counts of the mesh: the Notes)
  const stageLight = createStageLight({ $, camera, controls, renderer, world, stage, sun, hemisphere, flashHint, mapName, projector,
                                        changed: () => { bake.changed(); render(); } });
  const bake = createAssetBake({ $, flashHint, hasExtension, parts: meshesOf, stage: () => stageLight.inputs(), turn: () => (assetTiles ? assetTurn : 0),
    look: () => $('lighting').value,
    now: () => (state ? { aid: state.aid, record: state.record, base: state.base, edit: state.edit, readOnly: state.readOnly, charts: state.chartsTip } : null),
    shown: tiles => { builtTiles = tiles; stageLight.baked = Boolean(tiles); if (state) { drawTiles(); render(); } } });
  const sourceLook = createSourceLook({ renderer, camera, viewport, follow: () => holder, box: () => (state ? state.record.facts.box : null) });
  const lightmapView = createLightmapView({ holder });
  // its break: the Breaking section, Play and the Wreck view (asset_breaking.js; fold and segOf are made below)
  const breaking = createAssetBreaking({ $, alongLine, camera, controls, edit: (change, label) => edit(change, label),
    fade: on => fadeModel(on || assetCollision || assetTiles), flashHint, fold: (...a) => fold(...a), ghostLikeness, holder,
    leaveOthers: () => { if (assetCollision) setCollision(false); if (assetTiles) setTiles(false); if (assetLightmap) setLightmap(false); if (sizing) setSizing(false); },
    lightButton, models, now: () => state, parent: turnGroup, picked: () => stageLight.picked, pictureOf, previewGroup, projector,
    render: () => render(), renderer, restingHint, segOf: (...a) => segOf(...a), stage, viewport, world });
  // its own collision boxes in the Collision view (asset_boxes.js, stage C1)
  const boxes = createAssetBoxes({ alongLine, camera, controls, edit: (change, label) => edit(change, label), flashHint, hint: words => hint(words),
    now: () => state, live: () => liveEdit(), parent: turnGroup, picked: () => stageLight.picked, projector, render: () => render(), renderer, restingHint,
    showView: () => setCollision(true), viewport, world });
  // (the world's things the view and its parts made: the handles, the gizmos, the stage light's markers and the wreck's
  // size handle; each shows or hides them itself, and the map's are put aside round them, F-819)
  const viewsOwn = world.children.filter(o => !before.has(o));
  before.clear();
  const EDITOR_FOV = camera.fov;
  let cameraTurn = -1;

  // ---- the size handles: out of the box's +x, +y and top faces (the size is one factor: any of them sizes it all)
  function handlesNow() {
    const b = boxNow(), c = [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2];
    return [{ key: 'x', axis: 0, at: P(b[3], c[1], c[2]), dir: P(1, 0, 0) }, { key: 'y', axis: 1, at: P(c[0], b[4], c[2]), dir: P(0, 1, 0) },
            { key: 'z', axis: 2, at: P(c[0], c[1], b[5]), dir: P(0, 0, 1) }];
  }
  const handlePoint = h => h.at.clone().addScaledVector(h.dir, camera.position.distanceTo(h.at) * 0.06);
  function updateHandles() {
    if (!handlesLayer.visible) return;
    const line = stems.geometry.attributes.position, list = handlesNow();
    list.forEach((h, i) => {
      const mesh = handleMeshes[i], p = handlePoint(h);
      mesh.position.copy(p); scaleMarker(mesh, camera, p);
      mesh.userData.material.color.setHex((sizeDrag?.handle.key ?? hover) === h.key ? 0xffe27a : 0xffffff);
      line.setXYZ(2 * i, h.at.x, h.at.y, h.at.z); line.setXYZ(2 * i + 1, p.x, p.y, p.z);
    });
    line.needsUpdate = true;
  }
  function handleNear(x, y) {
    if (!sizing) return null;
    const project = projector();
    return handlesNow().map(h => { const s = project(handlePoint(h)); return s && { h, d: Math.hypot(s[0] - x, s[1] - y) }; })
      .filter(c => c && c.d <= HANDLE_PICK + 2).sort((a, b) => a.d - b.d)[0]?.h ?? null;
  }
  const lengthOf = (b, axis) => b[axis + 3] - b[axis];
  // (a drag's words while it lasts; after it, the resting line: the Collision view's while it is on)
  function hint(words) {
    if (!words) { restingHint(); return; }
    const box = $('dragHint');
    box.hidden = false; box.classList.remove('place');
    box.replaceChildren(`${words} · `, el('kbd', { textContent: 'Esc' }), ' puts it back');
  }
  function startSize(e) {
    const h = handleNear(e.clientX, e.clientY);
    if (!h) return false;
    const from = alongLine(e.clientX, e.clientY, h.at, h.dir);
    if (from == null) return false;
    sizeDrag = { handle: h, from, length: lengthOf(boxNow(), h.axis), size: state.edit.size, pointerId: e.pointerId };
    return true;
  }
  function moveSize(e) {
    const d = sizeDrag, t = alongLine(e.clientX, e.clientY, d.handle.at, d.handle.dir);
    if (t == null) return;
    const steps = stepsOf(snapMode), step = d.handle.axis === 2 ? steps.up : steps.across;
    const length = draggedLength(d.length, t - d.from, step);
    extra = { size: sizeDragged(d.size, d.length, length) };
    apply();
    hint(`Size: ${sizeLine(state.record, editNow())}, ${factorLine(extra.size)} (${stepWords(snapMode, { up: d.handle.axis === 2 })}; about its pivot)`);
  }
  function endSize(keep) {
    const d = sizeDrag, size = extra?.size;
    sizeDrag = null; extra = null; hint('');
    if (keep && size != null && size !== d.size) edit(e => ({ ...e, size }), 'Size');
    else apply();
  }

  // ---- the edit: its undo steps, the panel and header drawn again
  function edit(change, label) {
    if (!state || state.readOnly) return;
    state.undo.push(structuredClone(state.edit)); state.redo = [];
    state.edit = change(structuredClone(state.edit));
    changed(label);
  }
  function changed(label = null) {
    apply();
    pivotGizmo.place();
    if (label) flashHint(`${label}: ${sizeLine(state.record, state.edit)}`);
    if (solidsKey(state.edit.collision) !== state.solidsMode) void solidsFor(state.edit.collision);
    if (state.tilesAsked !== tilesKey(state.edit.collision)) void tilesFor(state.edit.collision);
    boxes.draw();
    glowNow(state.edit);
    if (slotMaterials) void slotMaterials.draw(state);
    bake.changed();
    breaking.changed();
    if (assetLightmap) showLightmap();
    stageLight.boxed(boxNow());
    render();
  }
  // (each slot drawn at the edit's glow strength: the page material's EmsValue, which its program works out its glow
  // from where its shader follows it (asset_page.live_scalar); the saved strengths put back on leaving)
  function glowNow(edit) {
    let moved = false;
    for (const [k, s] of (edit.slots ?? []).entries()) {
      const info = data?.materials[state.record.slots[k]?.material];
      if (info?.scalars && info.scalars.EmsValue !== s.glow) { info.scalars.EmsValue = s.glow; moved = true; }
    }
    if (moved && programFrame) programFrame.still = false;
  }
  const followsGlow = id => /"EmsValue"/.test(JSON.stringify(state.record.materials?.[id]?.program?.constants ?? {}));
  // (what one placement does to the tiles and their cover with a mode and cell: asked of the server once a choice)
  async function tilesFor(collision) {
    const token = state.tilesToken = {}, key = state.tilesAsked = tilesKey(collision);
    let forecast = null, error = null, closed = [];
    try {
      // (the user's own boxes: the server's forecast of the edit's boxes, saved or not: asset_boxes.js draft)
      if (collision.mode === 'own') { const d = await boxes.draft(collision, assetTurn); closed = d.closed ?? []; forecast = d.tiles ?? null; error = d.problem?.words ?? null; }
      else forecast = await tilesOf(state.aid, collision.mode, cellOf(collision), assetTurn);
    } catch (e) { error = e.message; }
    if (!state || state.tilesToken !== token) return;
    state.tiles = { key, forecast, error, closed };
    drawTiles();
    renderReply();
  }
  // (the Tiles view's drawing of the forecast looked at, once it is here)
  function drawTiles() {
    const t = builtTiles ? { forecast: builtTiles } : state?.tiles?.key === tilesKey(state.edit.collision) ? state.tiles : null;
    if (assetTiles && t?.forecast) tilesView.draw(t.forecast); else tilesView.clear();
  }
  function undo(back) {
    if (!state) return;
    const from = back ? state.undo : state.redo, to = back ? state.redo : state.undo;
    if (!from.length) { flashHint(back ? 'Nothing to undo in this model' : 'Nothing to redo in this model'); return; }
    to.push(structuredClone(state.edit));
    state.edit = from.pop();
    changed(back ? 'Undone' : 'Redone');
  }
  // (the solids of a mode and cell: the record's own, or asked of the server for one chosen and not saved yet)
  const cellOf = c => (c.mode === 'boxes' ? c.cell ?? state.record.collision.cell ?? 24 : null);
  const solidsKey = c => `${c.mode}|${cellOf(c) ?? ''}${c.mode === 'own' ? `|${JSON.stringify(c.boxes ?? [])}` : ''}`;
  const tilesKey = c => `${solidsKey(c)}|${assetTurn}`;
  async function solidsFor(collision) {
    const token = state.solidsToken = {}, key = solidsKey(collision);
    state.solidsMode = key;
    let solids = key === solidsKey(state.record.collision) ? state.record.collision.solids : null, notes = null;
    if (solids == null) {
      try {
        if (collision.mode === 'own') ({ solids, notes } = await boxes.draft(collision, assetTurn));
        else ({ solids, notes } = await collisionOf(state.aid, collision.mode, cellOf(collision)));
      } catch { solids = []; }
    }
    if (!state || state.solidsToken !== token) return;
    state.solids = solids; state.solidsNotes = notes;
    drawSolids(solids);
    renderReply();
  }

  // ---- the panel (design 2A's inspector): folded sections, each with its value beside its name
  // (the model whose panel is drawn: a fold opened or shut there whose toggle event has not come yet is drawn again as
  // it shows, since an answer that redraws the panel, the weight's or the light layout's, can come first: F-972)
  let panelFor = null;
  const fold = (name, value, open, ...body) => {
    const shown = state && panelFor === state.aid
      ? [...$('assetPanel').children].find(x => x.tagName === 'DETAILS' && x.querySelector(':scope > summary .headname')?.textContent === name) : null;
    if (shown && shown.open !== open) { open = shown.open; state.open[name] = open; }
    const d = el('details', { className: 'fold assetfold', open });
    d.append(el('summary', {}, el('span', { className: 'headname', textContent: name }), el('span', { className: 'foldval', textContent: value })), ...body);
    // (a fold made open queues its toggle event: one that comes after the view closed has no state to keep it in)
    d.ontoggle = () => { if (state && d.isConnected) state.open[name] = d.open; };
    return d;
  };
  const segOf = (options, value, onPick, disabled = false) => el('div', { className: 'seg' }, ...options.map(([v, label, title]) => {
    const b = el('button', { type: 'button', textContent: label, className: v === value ? 'on' : '', title: title ?? '', disabled });
    b.onclick = () => { if (v !== value) onPick(v); };
    return b;
  }));
  // A forecast or layout can finish while the next number is being typed. Rebuilding the
  // inspector detaches that field before its change event. Edits still redraw immediately.
  function renderReply() {
    const input = document.activeElement;
    if (input?.matches('input, textarea, select') && $('assetPanel').contains(input)) {
      input.addEventListener('blur', afterTyping, { once: true });
    } else render();
  }
  function afterTyping(event) {
    const input = event.currentTarget;
    // Allow change to redraw first. If focus moved to another field, wait for that one too.
    requestAnimationFrame(() => { if (input.isConnected) renderReply(); });
  }
  function sizeAndPivot(record, e, readOnly) {
    const landmarks = [
      ['ground', 'On the ground'], ['corner', 'Box corner'], ['centre', 'Middle of base'],
      ['edge', 'Front edge'], ['origin', 'File origin'],
    ];
    const pivot = el('select', { className: 'matselect', title: pivotLine(record, e), disabled: readOnly },
      el('option', { value: '', disabled: true, textContent: pivotLine(record, e) }),
      ...landmarks.map(([value, textContent]) => el('option', { value, textContent })));
    pivot.value = '';
    pivot.onchange = () => edit(x => ({ ...x, pivot: pivotCommand(state.record, x, pivot.value) }), pivot.selectedOptions[0].textContent);
    const tool = (name, key, mode) => el('button', { type: 'button', textContent: name, title: `${name} model (${key})`,
      disabled: readOnly, onclick: () => pivotGizmo.setMode(mode) }, el('kbd', { textContent: key }));
    const reset = el('button', { type: 'button', textContent: 'Reset size', title: 'Restore the size from the file', disabled: readOnly || e.size === 1 });
    reset.onclick = () => edit(x => ({ ...x, size: 1 }), 'Reset size');
    return el('div', { className: 'modelsize assetfold' },
      el('div', { className: 'row' }, el('strong', { textContent: sizeLine(record, e).replace(', 1 storeys', ', 1 storey') }),
        el('span', { className: 'lightnote', textContent: cap(factorLine(e.size)) })),
      el('label', { className: 'row' }, 'Pivot', pivot),
      el('div', { className: 'row' }, tool('Move', 'G', 'translate'), tool('Size', 'H', 'size'), reset));
  }

  // A gap is measured at the saved scale and pivot, like the solids. Locate it on the live model.
  function collisionWarning(e, saved) {
    const notes = saved ? state.record.facts?.collision?.notes ?? [] : state.solidsNotes ?? [];
    if (!notes.length) return [];
    const words = notes.map(n => n.words ?? n.message ?? n.code ?? n);
    const own = state.tiles?.key === tilesKey(e.collision) ? state.tiles.closed.map(c => c.box) : [];
    const gaps = own.length ? own : notes.filter(n => n.code?.endsWith('-closed')).map(n => n.box).filter(Array.isArray);
    const dimensions = gaps[0]?.[0]?.map((v, i) => Math.round((gaps[0][1][i] - v) * 100) / 100);
    const compact = dimensions && gaps.length === words.length
      ? `${gaps.length} blocked opening${gaps.length === 1 ? '' : 's'} · ${dimensions.join(' × ')} units${gaps.length > 1 ? ' for the first' : ''}. Check the collision boxes.`
      : cap(words[0]) + (words.length > 1 ? ` (+${words.length - 1})` : '');
    const warning = el('div', { className: 'flagsask', title: words.join('\n'), textContent: compact });
    if (!gaps.length || !assetCollision) return [warning];
    let i = 0;
    const locate = el('button', { type: 'button', textContent: 'Locate gap', title: 'Frame a blocked opening. Press F for the full model.' });
    locate.onclick = () => {
      const { k, move } = liveTransform(state.record, e);
      frameModel(gaps[i].flatMap(point => point.map((v, axis) => v * k + move[axis])));
      if (gaps.length > 1) {
        i = (i + 1) % gaps.length;
        locate.textContent = `Locate gap ${i + 1} of ${gaps.length}`;
      }
    };
    return [warning, el('div', { className: 'row' }, locate)];
  }

  function render() {
    if (!state) return;
    const { record, edit: e, readOnly } = state, panel = $('assetPanel');
    const dirty = dirtyOf(state.base, e);
    $('assetTitle').textContent = `${e.name}${dirty ? ' •' : ''}`;
    // the header's Undo and Redo are the model's while it is open (the map's put back on Close)
    $('editUndo').hidden = $('editRedo').hidden = false;
    $('editUndo').disabled = !state.undo.length; $('editRedo').disabled = !state.redo.length;
    const nameInput = el('input', { type: 'text', value: e.name, maxLength: 120, className: 'assetname', spellcheck: false, disabled: readOnly });
    nameInput.setAttribute('aria-label', 'The model\'s name');
    nameInput.onchange = () => { const v = nameInput.value.trim(); if (v && v !== state.edit.name) edit(x => ({ ...x, name: v }), 'Renamed'); else render(); };
    nameInput.onkeydown = ev => { if (ev.key === 'Enter') { ev.preventDefault(); nameInput.blur(); } };
    const tags = el('div', { className: 'importtags' }, ...e.tags.map(t => {
      const x = el('button', { type: 'button', className: 'icon chipx', textContent: '×', title: `Take the tag ${t} off`, disabled: readOnly });
      x.onclick = () => edit(y => ({ ...y, tags: y.tags.filter(z => z !== t) }), `Tag ${t} taken off`);
      return el('span', { className: 'chip' }, t, x);
    }));
    if (!readOnly) {
      const add = el('button', { type: 'button', className: 'textbutton', textContent: '+ Tag', title: 'Add a tag' });
      add.onclick = () => {
        const input = el('input', { type: 'text', maxLength: 40, className: 'taginput', placeholder: 'A tag' });
        input.onkeydown = ev => {
          if (ev.key === 'Enter') { ev.preventDefault(); const v = input.value.trim(); if (v && !state.edit.tags.includes(v)) edit(y => ({ ...y, tags: [...y.tags, v] }), `Tagged ${v}`); else render(); }
          else if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); render(); }
        };
        add.replaceWith(input); input.focus();
      };
      tags.append(add);
    }
    const place = el('button', { type: 'button', className: 'labelled accent', innerHTML: '<svg class="i"><use href="#i-add"/></svg><span>Place</span>',
                                 title: `Back to ${mapName()}, the model on the pointer: a click places it (Shift+click more, Esc stops)` });
    place.onclick = () => void placeIt();
    const mode = assetWreck ? 'Wreck preview' : assetCollision ? 'Collision' : assetTiles ? 'Tiles' : assetLightmap ? 'Lightmap' : '';
    const head = [el('div', { className: 'assethead' }, mode ? el('strong', { textContent: mode }) : nameInput,
      ...(mode ? [] : [el('div', { className: 'row assetacts' }, place)])),
      el('div', { className: 'lightnote', textContent: `${mode ? e.name : 'Model'} · Revision ${record.revision}${dirty ? ' · Unsaved' : ''}` })];
    if (readOnly) head.push(el('div', { className: 'flagsask', textContent: `${readOnly.words} It is shown here as this editor reads it, and never saved from here.` }));
    if (record.approximation) head.push(el('p', { className: 'lightnote', textContent: record.approximation }));
    // materials: each slot's textures with their pictures and what each size costs (read only: chosen at import)
    const pictureCount = (record.pictures ?? []).reduce((n, s) => n + s.textures.reduce((k, t) => k + (t.pictures?.length ?? 0), 0), 0);
    const textureRow = tx => el('div', { className: 'texturerow' },
      el('div', { className: 'posehead' }, el('span', { className: 'headname', textContent: TEXTURE_WORDS[tx.role] ?? tx.role }),
         el('span', { className: 'v', textContent: textureLine(tx) })),
      el('div', { className: 'seg costseg', title: `Stored at ${tx.side} × ${tx.side} for the game (its limit ${tx.limit}): what each size holds in memory, every mip counted` },
         ...pictureSizes(tx).map(c => el('span', { className: c.on ? 'on' : '' }, String(c.side), el('small', { textContent: mb(c.bytes, 2) })))));
    // (each slot's glow strength, 0 to 16, one undo step a change: the game's EmsValue its material instance takes; the
    // slot by its place, k)
    const glowRow = k => {
      const s = e.slots?.[k];
      if (!s) return [];
      const name = s.name;
      const input = el('input', { type: 'number', min: GLOW_LOW, max: GLOW_HIGH, step: 0.1, value: String(s.glow), className: 'glowinput', disabled: readOnly,
                                  title: `How strongly its glow map lights it in the game (${GLOW_LOW} to ${GLOW_HIGH}; 1 as the game's own control material)` });
      input.setAttribute('aria-label', `${name}'s glow strength`);
      input.onchange = () => {
        const v = glowTyped(input.value);
        if (v == null || v === s.glow) { render(); return; }
        edit(x => glowWith(x, k, v), null);
        flashHint(`${name}: glow strength ${v}`);
      };
      input.onkeydown = ev => { if (ev.key === 'Enter') { ev.preventDefault(); input.blur(); } };
      return [el('div', { className: 'row glowrow' }, el('span', { className: 'lightnote', textContent: 'Glow' }), input)];
    };
    const flat = (record.slots ?? []).filter(s => !followsGlow(s.material)).map(s => s.name);
    const matFold = fold('Materials', `${record.slots.length} ${record.slots.length === 1 ? 'slot' : 'slots'} · ${pictureCount} ${pictureCount === 1 ? 'picture' : 'pictures'}`,
      state.open.Materials ?? false,
      // (record.pictures is the record's slots in order: the slot at place k)
      ...(record.pictures ?? []).flatMap((s, k) => [el('div', { className: 'slotname', textContent: s.name }), ...glowRow(k),
        ...(slotMaterials ? slotMaterials.rows(state, k, record.slots[k] ?? { name: s.name }, readOnly) : []), ...s.textures.map(textureRow)]),
      ...(flat.length ? [el('p', { className: 'lightnote', textContent: `The view draws ${flat.length === record.slots.length ? 'it' : flat.join(', ')} at a glow of 1: `
                                                                         + 'its shader here has no glow strength to follow. A Build makes it at the strength set.' })] : []),
      el('p', { className: 'lightnote', textContent: 'The pictures are stored as the import chose, each at the largest size the game takes for it.' }));
    // collision
    // (the modes and cells the server says the store takes; the record's leaks and closed spaces said where the saved
    // collision is shown, a mode chosen and not saved yet saying its own notes)
    const modes = record.collision.modes ?? [record.collision.mode], cells = record.collision.cells ?? [];
    const cell = cellOf(e.collision), saved = solidsKey(e.collision) === solidsKey(record.collision);
    const warning = collisionWarning(e, saved);
    const collision = collisionShort(e.collision.mode, state.solids, cell);
    const modeSelect = el('select', { className: 'matselect', disabled: readOnly, title: MODE_TIPS[e.collision.mode] ?? 'Collision mode' },
      ...modes.map(value => el('option', { value, textContent: MODE_WORDS[value] ?? value, title: MODE_TIPS[value] ?? '' })));
    modeSelect.value = e.collision.mode;
    modeSelect.setAttribute('aria-label', 'Collision mode');
    modeSelect.onchange = () => edit(x => ({ ...x, collision: { ...x.collision, mode: modeSelect.value } }), modeSelect.selectedOptions[0].textContent);
    const showCollision = el('button', { type: 'button', textContent: 'Show collision', title: 'Inspect collision shapes (Shift+O)', onclick: () => setCollision(true) });
    const colBody = [
      el('div', { className: 'row' }, modeSelect),
      ...warning,
      ...(e.collision.mode === 'own' ? boxes.rows(el, readOnly) : [el('p', { className: 'lightnote', textContent: collisionLine(e.collision.mode, state.solids, cell) })]),
      ...(e.collision.mode === 'boxes' && cells.length ? [el('div', { className: 'row cellrow' }, el('span', { className: 'lightnote', textContent: 'Cells' }),
        segOf(cells.map(c => [c, String(c), `Boxes of ${c} units: ${c < 24 ? 'closer to its drawing, more boxes' : c > 24 ? 'fewer, coarser boxes' : 'the start'}`]),
              cell, c => edit(x => ({ ...x, collision: { ...x.collision, cell: c } }), `Collision cells of ${c}`), readOnly))] : []),
    ];
    // flags: the roles a placement takes
    const roles = rolesOf(record.roleDefaults, e);
    const flagFold = fold('Flags', rolesShort(roles), state.open.Flags ?? false,
      el('p', { className: 'lightnote', textContent: `A placement ${rolesLine(roles)}.` }),
      ...ROLES.map(r => {
        const box = el('input', { type: 'checkbox', checked: Boolean(roles[r]), disabled: readOnly });
        box.onchange = () => edit(x => ({ ...x, flags: flagsWith(record.roleDefaults, x, r, box.checked) }), `${ROLE_WORDS[r]} ${box.checked ? 'on' : 'off'}`);
        return el('label', { className: 'check' }, box, ` ${ROLE_WORDS[r]}`);
      }),
      el('p', { className: 'lightnote', textContent: 'What every placement takes, unless its own flags say otherwise.' }));
    // light
    const w = state.weight;
    const lightBody = [
      ...lightmapView.summary(el),
      el('strong', { textContent: 'Density · texels per unit' }),
      segOf(DENSITIES.map(d => [d, String(d), `${d} lightmap texels a unit: ${d < 0.2 ? 'lighter, blurrier shadows' : d > 0.2 ? 'sharper shadows, more memory' : 'the editor\'s start'}`]),
            e.light.density, d => edit(x => ({ ...x, light: { ...x.light, density: d } }), `Light density ${d}`), readOnly),
      ...(w?.light ? [el('p', { className: 'lightnote', textContent: `Last build · ≈${mb(w.light.memory)} per placement` })] : []),
      ...(state.charts ? [el('p', { className: 'lightnote', textContent: `${state.charts}.`, title: `${state.chartsTip}.` })] : []),
      ...stageLight.panel(el, readOnly),
    ];
    // weight
    const ww = weightWords(w);
    const weightBody = el('div');
    drawAssetWeight(weightBody, w);
    weightBody.append(...breaking.weightPart());
    const showLight = el('button', { type: 'button', textContent: 'Lightmap', title: 'Adjust density and stage lighting (Shift+M)', onclick: () => setLightmap(true) });
    const weightFold = fold('Weight', ww ? ww.memory : '…', state.open.Weight ?? false, weightBody);
    // notes
    // (what the Build changes of the file: the record's conversions, and its mesh's from the light layout's counts)
    const notes = [...(record.notes ?? []), ...buildNotes(counts)];
    const noteFold = fold('Details', [e.tags.join(', '), notes.length && `${notes.length} notes`].filter(Boolean).join(' · ') || 'Tags & source', state.open.Details ?? false,
      tags,
      ...(record.savedAt ? [el('div', { className: 'lightnote', textContent: `Saved · ${when(record.savedAt)}` })] : []),
      notes.length ? el('ul', { className: 'notelist' }, ...notes.map(n => el('li', { textContent: n }))) : el('p', { className: 'lightnote', textContent: 'The Build makes it as the file has it.' }),
      ...(counts ? [] : [el('p', { className: 'lightnote', textContent: 'Working out what the Build makes of its mesh…' })]),
      el('p', { className: 'lightnote', textContent: `From ${record.origin?.file ?? 'a file'}${record.origin?.at ? `, imported ${when(record.origin.at)}` : ''} · ${mb(record.bytes ?? 0)} · ${state.aid}` }));
    const breakFold = breaking.fold(e, readOnly);
    const normal = [sizeAndPivot(record, e, readOnly), ...warning, el('div', { className: 'row' }, showCollision, el('small', { textContent: collision })),
      flagFold, breakFold, matFold, el('div', { className: 'row' }, showLight, el('small', { textContent: `Density · ${e.light.density}` })), weightFold, noteFold];
    if (mode) {
      const done = el('button', { type: 'button', textContent: 'Done', title: 'Back to Normal (Shift+N)', onclick: () => {
        if (assetCollision) setCollision(false);
        else if (assetTiles) setTiles(false);
        else if (assetWreck) breaking.wreck.setOn(false);
        else setLightmap(false);
      } });
      const body = assetLightmap ? lightBody : assetWreck ? [...breakFold.children].slice(1)
        : assetTiles ? [el('strong', { textContent: collision }), ...tilesPart(e), ...warning]
        : [...colBody, ...tilesPart(e)];
      const footer = el('div', { className: 'row modefooter' }, ...(assetTiles ? [showCollision] : []),
        el('span', { className: 'spacer' }), done);
      panel.replaceChildren(...head, el('div', { className: 'assetfold modebody' }, ...body), footer);
    } else panel.replaceChildren(...head, ...normal);
    if (panel.dataset.mode !== mode) panel.scrollTop = 0;
    panel.dataset.mode = mode;
    panelFor = state.aid;
    renderMenu();
  }

  // the Collision section's forecast: what one placement does to the tiles round it, for the mode and cell looked at, at
  // the saved size, pivot and flags (said where the edit has changed them)
  function tilesPart(e) {
    const t = state.tiles?.key === tilesKey(e.collision) ? state.tiles : null;
    const forecast = builtTiles ?? t?.forecast;
    const lines = tileLines(forecast), c = forecast?.counts;
    if (!builtTiles && t?.error) lines.push({ warn: true, text: `Tile forecast unavailable · ${t.error}` });
    else if (!forecast) lines.push({ text: 'Calculating tiles…' });
    const changed = ['size', 'pivot', 'flags'].filter(k => k in changesOf(state.base, e));
    if (!builtTiles && forecast && changed.length) lines.push({ warn: true,
      text: `Uses saved ${changed.join(' and ')}. Save for an updated forecast.` });
    const facts = c ? [el('div', { className: 'tilecounts' }, ...[['Full', c.filled], ['Partial', c.partly], ['Cover', c.covered]]
      .map(([label, value]) => el('div', {}, label, el('strong', { textContent: value })))),
      el('p', { className: 'lightnote', textContent: 'Full and partial count occupied tiles. Cover counts neighbouring tiles.' })] : [];
    const turns = assetTiles ? [el('label', { className: 'lightnote', textContent: 'Rotation' }),
      segOf(TURNS.map(k => [k, TURN_WORDS[k], `Show a placement turned ${TURN_WORDS[k]} (R cycles)`]), assetTurn, k => turnTo(k))]
      : [el('button', { type: 'button', textContent: 'Show tiles', title: 'Show tiles on the floor (Shift+I)', onclick: () => setTiles(true) })];
    return [el('strong', { textContent: builtTiles ? 'Built tiles · Bake preview' : 'Tile forecast' }), ...facts,
      el('div', { className: 'tilelines' }, ...lines.filter((l, i) => !c || i > 1 || i === 1 && c.covered)
        .map(l => el('p', { className: `lightnote${l.warn ? ' warn' : ''}`, textContent: l.text }))),
      el('div', { className: 'row tilesrow' }, ...turns)];
  }

  // ---- the header's Model menu
  function renderMenu() {
    if (!state) return;
    const { record, readOnly } = state, dirty = dirtyOf(state.base, state.edit);
    $('assetInfo').replaceChildren(el('strong', { textContent: state.edit.name }),
      el('div', { textContent: `Revision ${record.revision}${record.savedAt ? `, saved ${when(record.savedAt)}` : ''}${dirty ? ' · changed since' : ''}` }));
    $('assetSave').hidden = $('assetSaveAs').hidden = $('assetReimport').hidden = Boolean(readOnly);
    $('assetSave').disabled = !dirty;
    $('assetCloseTo').textContent = `back to ${mapName()}`;
  }
  $('assetSave').onclick = () => { showPop(null); void save(); };
  $('assetSaveAs').onclick = () => {
    const row = $('assetSaveAsRow');
    row.hidden = false;
    $('assetSaveAsName').value = `${state.edit.name} copy`;
    $('assetSaveAsName').focus(); $('assetSaveAsName').select();
  };
  $('assetSaveAsOk').onclick = () => { const name = $('assetSaveAsName').value.trim(); if (name) { showPop(null); $('assetSaveAsRow').hidden = true; void save({ asNew: name }); } };
  $('assetSaveAsName').onkeydown = e => { e.stopPropagation(); if (e.key === 'Enter') { e.preventDefault(); $('assetSaveAsOk').click(); } };
  $('assetClose').onclick = () => { showPop(null); void close(); };
  // Reimport…: a new file for the model (the Import window shows what it changes first); Export: the model as a bundle
  $('assetReimport').onclick = () => {
    showPop(null);
    if (!state || state.readOnly) return;
    if (dirtyOf(state.base, state.edit)) { flashHint('Save or undo this model\'s changes first: a reimport starts from its saved revision'); return; }
    const input = $('assetReimportFile'), target = { id: state.aid, name: state.edit.name, revision: state.record.revision };
    input.value = '';
    input.onchange = () => { const file = input.files[0]; if (file) importer().reimport(target, file); };
    input.click();
  };
  $('assetExport').onclick = async () => {
    showPop(null);
    if (!state) return;
    if (dirtyOf(state.base, state.edit)) flashHint('The bundle holds the model as saved, without the changes not saved yet');
    try { flashHint(`Exported ${await exportAsset('model', state.aid)}`); } catch (e) { flashHint(`Not exported: ${e.message}`); }
  };

  // ---- saving: the edit's changes at the revision they were made on; a conflict answered as the builder's is
  async function save({ asNew = null, over = null } = {}) {
    if (!state || state.readOnly || saving) return false;
    const changes = changesOf(state.base, state.edit);
    if (!asNew && !Object.keys(changes).length) { flashHint('Nothing to save: the model is as saved'); return true; }
    saving = true;
    const aid = state.aid, name = state.edit.name, revision = over ?? state.record.revision;
    try {
      // (sent once the Bake preview's looks of the revision it replaces are answered, none asked until it ends: F-971)
      await bake.saving();
      const saved = await saveModel(aid, revision, changes, asNew ? { name: asNew } : null);
      flashHint(asNew ? `Saved as ${asNew} (a new model)` : `Saved ${name} (revision ${saved.revision})`);
      onSaved(saved.id);
      await reopen(saved.id);
      return true;
    } catch (error) {
      if (error.status === 409 && error.body?.code === 'conflict') {
        const revision = error.body.revision;
        banner(`${name} was saved elsewhere (revision ${revision}).`, [
          ['Overwrite it with this', () => save({ over: revision })],
          ['Open the saved one', () => reopen(aid)]]);
      } else banner(`${name} was not saved: ${error.message}`);
      return false;
    } finally { saving = false; bake.saved(); }
  }
  // the model read again after a save (or the saved one opened): the view keeps its place
  async function reopen(aid) {
    const entry = await models.refreshAsset(aid);
    if (!entry?.record) { banner(`${aid} could not be read again: ${entry?.words ?? 'its files'}`); return; }
    const ready = await models.picture(aid);
    if (!ready || !state) return;
    load(aid, entry.record, ready, { keepCamera: true });
  }

  // ---- the unsaved question (the builder's dialog), and leaving
  async function leave(what) {
    if (!state || state.readOnly || !dirtyOf(state.base, state.edit)) return true;
    const answer = await askLeave($, `Save changes to ${state.edit.name} before ${what}?`);
    if (answer === 'cancel') return false;
    if (answer === 'save') return save();
    return true;
  }

  // ---- opening and closing: the map's things put aside and back
  function KEEP() {
    const keep = new Set([content, ...viewsOwn]);
    for (const o of world.children) if (o.isLight) { keep.add(o); if (o.target) keep.add(o.target); }
    return keep;
  }
  function hideMap() {
    for (const child of [...content.children]) if (child !== stage) { kept.roots.push(child); content.remove(child); }
    const keep = KEEP();
    for (const child of world.children) if (!keep.has(child) && child.visible) { kept.hidden.push(child); child.visible = false; }
  }
  // ---- a model opens over a map or a prefab (the page's scene, whose tables it is drawn from): with none open, it
  // waits for one that is opening, saying so, and with none to come it is not opened, the Assets side saying why (KB-193)
  const sceneComing = () => builderMode || Boolean(mapCatalogue?.maps.some(m => m.id === activeMapId && m.ready));
  const sceneOpen = () => Boolean(data) && $('loading').hidden;
  /** Why a model can't be opened now (words for the Assets side's note), or null. */
  function opensWhy() {
    return data || sceneComing() ? null
      : 'A model opens over a map or a prefab, and none is open: choose a base map on the Maps side (or start a new prefab), then open the model.';
  }
  function sceneOpened() {
    return new Promise(resolve => { const t = setInterval(() => { if (sceneOpen()) { clearInterval(t); resolve(); } }, 200); });
  }
  /** A model opened in the asset view (from the Assets side, a missing model's Open, the weight box's Open). */
  async function open(aid) {
    if (!sceneOpen()) {
      const why = opensWhy();
      if (why) { flashHint(why); return; }
      flashHint(`Opening the model once ${mapName()} has opened…`);
      await sceneOpened();
    }
    if (modalOpen()) return;
    if (state && state.aid !== aid && !await leave('opening another model')) return;
    const entry = await models.refreshAsset(aid);
    if (!entry?.record) {
      // (a damaged record says what is wrong and the way back; a missing one that it is not in the library)
      const damaged = entry?.said?.code === 'unreadable';
      banner(`${aid} can't be opened: ${entry?.words ?? 'it can\'t be read'}.${damaged ? ' Import its file again, or restore an older copy from the Assets side\'s Deleted.' : ''}`);
      return;
    }
    const ready = await models.picture(aid);
    if (!ready) { banner(`${entry.record.name} can't be drawn: its mesh could not be read`); return; }
    if (!state) enterFrame('model');
    load(aid, entry.record, ready, { keepCamera: false });
    pivotGizmo.setMode('translate');
    lightButton();
  }
  function load(aid, record, ready, { keepCamera }) {
    lightmapView.hide();
    for (const child of [...holder.children]) holder.remove(child);
    dropFaint();
    const group = previewGroup(ready.parts, null, new THREE.Matrix4());
    group.traverse(o => { if (o.isMesh) { o.castShadow = !o.material.transparent; o.receiveShadow = true; } });
    holder.add(group);
    const edit = editOf(record);
    if (state) glowNow(state.base);
    if (!keepCamera || state?.aid !== aid) boxes.reset();
    state = { aid, record, base: edit, edit: structuredClone(edit), undo: [], redo: [], open: state?.aid === aid ? state.open : {},
              readOnly: record.readOnly ?? null, solids: record.collision.solids, solidsMode: null, solidsNotes: null, weight: null, tiles: null };
    state.solidsMode = solidsKey(record.collision);
    extra = null;
    buildFloor(record.facts.box);
    drawSolids(record.collision.solids);
    boxes.draw();
    fadeModel(assetCollision || assetTiles);
    glowNow(state.edit);
    void tilesFor(state.edit.collision);
    apply();
    if (!keepCamera) frameModel();
    pivotGizmo.place();
    builtTiles = null; counts = null;
    stageLight.opened(boxNow());
    bake.loaded();
    void sourceLook.load(record).then(ok => {
      if ($('lighting').value === 'source' && state?.record === record) flashHint(ok ? SOURCE_WORDS : `Source look: ${sourceLook.error}`);
    });
    if (assetLightmap) void showLightmap();
    render();
    breaking.loaded();
    void modelWeight(aid, projectId()).then(w => { if (state?.aid === aid && state.record === record) { state.weight = w; renderReply(); } }).catch(() => null);
    // (what the Build makes of its mesh, for the Notes: the light layout's counts at its size)
    void lightLayout(aid, [1, 1, 1]).then(l => {
      if (state?.aid !== aid || state.record !== record) return;
      // (and which light charts, and why: the Light section's line and the light chip's tip, stage C1)
      counts = l.counts ?? null; state.charts = chartsLine(l.charts, l.chartsWhy ?? []); state.chartsTip = chartsTip(l.charts, l.chartsWhy ?? []);
      bake.draw(); renderReply();
    }).catch(() => null);
  }
  function frameModel(bounds = null) {
    if (!state) return;
    camera.fov = EDITOR_FOV; cameraTurn = -1;
    const b = bounds ?? boxNow(), centre = P((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2);
    const radius = Math.max(96, Math.hypot(b[3] - b[0], b[4] - b[1], b[5] - b[2]) / 2);
    const dist = radius / Math.sin((camera.fov * Math.PI / 180) / 2) * 1.15;
    controls.target.copy(centre);
    camera.position.copy(centre).add(new THREE.Vector3(1, 0.75, 1.1).normalize().multiplyScalar(dist));
    camera.near = Math.max(1, dist / 500); camera.updateProjectionMatrix();
    controls.update();
  }
  /** Close: asked first where there are changes; the map or prefab back as it was. */
  async function close() {
    if (!state) return true;
    if (!await leave('closing it')) return false;
    closeNow();
    return true;
  }
  function closeNow() {
    if (!state) return;
    if (sizeDrag) endSize(false);
    pivotGizmo.cancel();
    glowNow(state.base);
    breaking.closed();
    boxes.reset();
    fadeModel(false); dropFaint();
    state = null; sizing = false; handlesLayer.visible = false; extra = null;
    lightmapView.hide(); bake.closed(); bake.suspend(false); stageLight.closed(); setAssetLightmap(false);
    sourceLook.clear(); $('lookCompare').classList.remove('on'); $('lookCompare').setAttribute('aria-pressed', 'false');
    if ($('lighting').value === 'source') $('lighting').querySelector(`[data-value="${lookBefore ?? 'game'}"]`)?.click();
    camera.fov = EDITOR_FOV; camera.updateProjectionMatrix(); cameraTurn = -1;
    builtTiles = null; counts = null;
    leaveTiles(); setAssetTurn(0);
    turnOff('off'); pivotGizmo.place();
    setAssetCollision(false);
    leaveFrame();
  }
  // ---- the document's frame, a model's or a material's (material_view.js, stage L4b, opens a material in it): the
  // map's things put aside (its roots, what the world draws but the lights, its selection, camera and Undo buttons'
  // state) and the stage shown in their place, the header's button of the kind open, the panel; and all of it back
  function enterFrame(kind) {
    lookBefore = $('lighting').value === 'source' ? 'game' : $('lighting').value;
    $('lookCompare').disabled = kind !== 'model';
    kept = { camera: camera.position.clone(), target: controls.target.clone(), picks: gizmo.picks(), roots: [], hidden: [],
             undo: ['editUndo', 'editRedo'].map(id => [$(id).hidden, $(id).disabled]) };
    select(null);
    setAssetOpen(true);
    document.body.classList.add('assetmode');
    document.body.classList.toggle('materialmode', kind === 'material');
    content.add(stage);
    hideMap();
    $('assetPanel').hidden = false;
    $(kind === 'material' ? 'materialButton' : 'assetButton').hidden = false;
    $('mapButton').hidden = true;
    $('projectButton').disabled = true;
    $('projectButton').title = `Close the ${kind} first (its menu, Close): the project is kept as it was`;
  }
  function leaveFrame() {
    camera.fov = EDITOR_FOV; camera.updateProjectionMatrix();
    relight();
    content.remove(stage);
    for (const root of kept.roots) content.add(root);
    for (const o of kept.hidden) o.visible = true;
    camera.position.copy(kept.camera); controls.target.copy(kept.target); controls.update();
    setAssetOpen(false);
    document.body.classList.remove('assetmode', 'materialmode');
    $('assetPanel').hidden = true; $('assetButton').hidden = true; $('materialButton').hidden = true; $('mapButton').hidden = false;
    panelFor = null;      // (opened again, a model's folds are its defaults)
    $('projectButton').disabled = false; $('projectButton').title = 'Project: save, save as, open (Ctrl+S saves, Ctrl+O opens)';
    hint('');
    ['editUndo', 'editRedo'].forEach((id, i) => { [$(id).hidden, $(id).disabled] = kept.undo[i]; });
    restoreSelection(kept.picks);
    kept = null;
    lightButton();
  }
  /** Place: back to what was open, the model on the pointer as the Add panel's Models put it. */
  async function placeIt() {
    if (!state) return;
    const aid = state.aid, name = state.edit.name;
    if (!await leave('placing it')) return;
    closeNow();
    showPieces(true); setLibraryScope('models');
    await models.chooseModel({ model: { id: aid }, key: `model:${aid}`, name });
  }
  /** The Collision view (Shift+O): the solids drawn over the model, the model faint behind them. */
  function setCollision(on) {
    if (on && assetWreck) breaking.wreck.setOn(false);
    if (on && assetLightmap) setLightmap(false);
    setAssetCollision(Boolean(on) && Boolean(state));
    if (assetCollision) leaveTiles();
    if (!assetCollision) boxes.reset(); else boxes.draw();
    solidsLayer.visible = assetCollision;
    fadeModel(assetCollision || assetTiles);
    lightButton();
    if (state) {
      restingHint();          // (the Collision view's line while it is on: hints.js)
      render();
    }
  }

  /** The Tiles view (Shift+I): the forecast drawn on the floor, the model faint and turned as it is looked at. */
  function setTiles(on) {
    if (on && assetWreck) breaking.wreck.setOn(false);
    if (on && assetLightmap) setLightmap(false);
    setAssetTiles(Boolean(on) && Boolean(state));
    if (assetTiles) { setAssetCollision(false); solidsLayer.visible = false; boxes.reset(); } else leaveTiles();
    turnGroup.rotation.y = assetTiles ? -assetTurn * Math.PI / 2 : 0;
    if (assetTiles && assetTurn) pivotGizmo.setMode('off');
    fadeModel(assetCollision || assetTiles);
    lightButton();
    if (state) {
      if (state.tilesAsked !== tilesKey(state.edit.collision)) void tilesFor(state.edit.collision); else drawTiles();
      restingHint();
      render();
    }
  }
  // (out of the Tiles view: its drawing gone, the model unturned)
  function leaveTiles() {
    setAssetTiles(false); tilesView.clear(); turnGroup.rotation.y = 0;
  }
  /** The Lightmap view (Shift+M): the Build's chart layout drawn on the model at the density chosen. */
  function setLightmap(on) {
    const next = Boolean(on) && Boolean(state);
    if (next) { if (assetCollision) setCollision(false); if (assetTiles) setTiles(false); if (assetWreck) breaking.wreck.setOn(false); }
    setAssetLightmap(next);
    // (the Bake preview's light comes off the parts while the Lightmap view draws them, and goes back after)
    if (next) { bake.suspend(true); void showLightmap(); } else { lightmapView.hide(); bake.suspend(false); }
    lightButton();
    if (state) { restingHint(); render(); }
  }
  function showLightmap() {
    if (!state) return Promise.resolve(false);
    const k = editNow().size / state.record.size;
    return lightmapView.show(state.aid, Math.round(k * 1e6) / 1e6, state.edit.light.density).then(ok => { if (state) renderReply(); return ok; });
  }
  /** Game camera (C): the battle camera's view of the model's foot, again turned 45 degrees (the game's turns). */
  /** The battle camera's pose on the model: the next of its eight turns (C), or the turn and zoom given (the test
   *  hooks', `mapmaker shots asset`'s; zoom 'fit': as near as the game's zoom goes with the whole model in sight). */
  function gameCamera(at = null) {
    if (!state) return null;
    const b = boxNow();
    cameraTurn = at?.turn !== undefined ? ((at.turn % 8) + 8) % 8 : (cameraTurn + 1) % 8;
    const radius = Math.hypot(b[3] - b[0], b[4] - b[1], b[5] - b[2]) / 2;
    const zoom = at?.zoom === 'fit' ? fitZoom(radius) : at?.zoom ?? 1;
    const pose = gameCameraPose([(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, b[2]], { turn: cameraTurn, zoom, aspect: camera.aspect });
    camera.fov = pose.fov; camera.near = 2; camera.updateProjectionMatrix();
    camera.position.set(...pose.eye); controls.target.set(...pose.target); controls.update();
    flashHint(`Game camera: the battle camera's view, ${Math.round(pose.fov)}° high (70° across), turn ${cameraTurn * 45}° · C turns it, F frames the model`);
    return { turn: cameraTurn, ...pose };
  }

  /** The forecast at another quarter turn (R steps it; the section's Turn). */
  function turnTo(k) {
    setAssetTurn(((k % 4) + 4) % 4);
    turnGroup.rotation.y = assetTiles ? -assetTurn * Math.PI / 2 : 0;
    if (assetTurn) pivotGizmo.setMode('off'); else pivotGizmo.setMode('translate');
    flashHint(`Tiles: the forecast of a placement turned ${TURN_WORDS[assetTurn]}${assetTurn ? ' (the model is shown turned: back to 0° to move or size it)' : ''}`);
    if (state) { void tilesFor(state.edit.collision); render(); }
  }

  // ---- the keys while a model is open: its own, the camera's and the Look's; the map's stand aside
  window.addEventListener('keydown', e => {
    if (!state || modalOpen() || e.defaultPrevented) return;
    const key = e.key.toLowerCase(), ctrl = e.ctrlKey || e.metaKey, typing = typingIn(e);
    const own = () => { e.preventDefault(); e.stopImmediatePropagation(); };
    // (Ctrl+S saves what is being typed, the field committed first; the field's own Ctrl keys are its: view_keys.js)
    if (ctrl && key === 's') { own(); commitTyping(e.target); void save(); return; }
    if (fieldKey(e, key)) return;
    if (ctrl && (key === 'z' || key === 'y')) { own(); undo(key === 'z' && !e.shiftKey); return; }
    // (a picked box of its own takes the controls every thing takes: asset_boxes.js)
    if (!typing && boxes.key(e, key, ctrl)) { own(); return; }
    if (ctrl && ['o', 'b', 'c', 'v', 'x', 'd', 'a', 'g'].includes(key)) { own(); flashHint('The model is open: Close it (its menu) to work on the map again'); return; }
    if (typing) return;
    if (key === 'escape') {
      own();
      if (sizeDrag) endSize(false);
      else if (!breaking.cancel() && !boxes.cancel() && !pivotGizmo.cancel() && !stageLight.letGo()) {
        if (assetCollision) setCollision(false); else if (assetTiles) setTiles(false); else if (assetLightmap) setLightmap(false); else if (assetWreck) breaking.wreck.setOn(false);
      }
      return;
    }
    if (e.shiftKey && (key === 'n' || key === 'o')) { own(); if (key === 'n') { setTiles(false); setLightmap(false); breaking.wreck.setOn(false); } setCollision(key === 'o'); return; }
    // (the Wreck view, while the model leaves a wreck; Space plays the break)
    if (e.shiftKey && key === 'k' && breaking.wreck.serves) { own(); breaking.wreck.setOn(!assetWreck); return; }
    if (key === ' ' && !e.shiftKey && !ctrl && !e.altKey) { own(); if (!e.repeat) breaking.play(); return; }
    if (assetWreck && !e.shiftKey && !ctrl && !e.altKey && ['g', 'r', 'h', 'v'].includes(key)) {
      own(); breaking.wreck.setMode({ g: 'translate', r: 'rotate', h: 'size', v: 'off' }[key]); return;
    }
    if (e.shiftKey && key === 'i') { own(); setTiles(!assetTiles); return; }
    if (e.shiftKey && key === 'm') { own(); setLightmap(!assetLightmap); return; }
    if (!e.shiftKey && !ctrl && !e.altKey) {
      if ((key === 'g' || key === 'h') && assetTiles && assetTurn) { own(); flashHint('The model is shown turned for the Tiles view: R back to 0° to move or size it'); return; }
      if (key === 'g') { own(); pivotGizmo.setMode('translate'); return; }
      if (key === 'v') { own(); pivotGizmo.setMode('off'); return; }
      if (key === 'h') { own(); pivotGizmo.setMode('size'); return; }
      if (key === 'r') { own(); if (assetTiles) turnTo(assetTurn + 1); else flashHint(pivotGizmo.noTurn); return; }
      if (key === 'f') { own(); frameModel(); return; }
      if (key === 'c') { own(); gameCamera(); return; }
      if (key === 't') { own(); stageLight.pickSun(); return; }
    }
    if (PASS.has(key) || e.key === 'Shift') return;
    own();
  }, { capture: true });
  // ---- the pointer: a size handle takes a press ahead of the camera; the map's picking stands aside (pointer_wiring.js)
  viewport.addEventListener('pointerdown', e => {
    if (!state || e.button !== 0 || !startSize(e)) return;
    e.stopPropagation(); e.preventDefault();
  }, { capture: true });
  window.addEventListener('pointermove', e => {
    if (!state) return;
    if (sizeDrag) { if (e.pointerId === sizeDrag.pointerId) moveSize(e); return; }
    if (e.buttons || !sizing || e.target !== renderer.domElement) return;
    const h = handleNear(e.clientX, e.clientY)?.key ?? null;
    if (h !== hover) { hover = h; renderer.domElement.style.cursor = h ? 'grab' : ''; }
  });
  window.addEventListener('pointerup', e => { if (sizeDrag && e.pointerId === sizeDrag.pointerId) endSize(true); });
  renderer.domElement.addEventListener('dblclick', () => { if (state) frameModel(); });
  // the rail's Size and Frame, and the dock's Frame, are this view's own while it is open
  $('editSize').addEventListener('click', e => {
    if (!state) return;
    e.stopImmediatePropagation();
    (assetWreck ? breaking.wreck : assetCollision && boxes.picked != null ? boxes.gizmo : pivotGizmo).setMode('size');
  }, { capture: true });
  $('frame').addEventListener('click', e => { if (!state) return; e.stopImmediatePropagation(); frameModel(); }, { capture: true });
  for (const [id, back] of [['editUndo', true], ['editRedo', false]]) {
    $(id).addEventListener('click', e => { if (!state) return; e.stopImmediatePropagation(); undo(back); }, { capture: true });
  }

  /** Each frame, before the view is drawn: the map stays aside, the handles follow the camera. */
  let modelShadowKey = null;
  function tick() {
    if (state && assetCollision && boxes.picked != null) {
      const badge = $('assetPanel').querySelector('.boxsnap');
      if (badge && badge.textContent !== `Snap ${snapMode}`) badge.textContent = `Snap ${snapMode}`;
    }
    if (!kept) return;          // (a model's document, or a material's in the same frame)
    hideMap();
    stageLight.tick();
    guide.tick(camera, renderer.domElement.clientHeight);
    if (!state) return;
    updateHandles();
    tilesView.tick();
    breaking.tick();
    boxes.tick();
    if (!pivotGizmo.dragging && !sizeDrag) pivotGizmo.place();
    // (what casts the sun's shadow on the stage, as drawn: the model or its wreck (the Wreck view), their poses (a size,
    // a move of the pivot, the wreck's offset) and the turn; a change asks the stage light for that shadow again, F-870)
    const casters = [turnGroup.rotation.y, ...turnGroup.children.map(c => c.visible && c.matrix.elements.map(v => v.toFixed(3)).join())];
    turnGroup.traverseVisible(o => { if (o.isMesh && o.castShadow) casters.push(o.uuid); });
    const shadowKey = casters.join('|');
    if (shadowKey !== modelShadowKey) { modelShadowKey = shadowKey; stageLight.askShadows(); }
  }
  /** A model reimported (the Import window, from the view or from its card): read again where it is the one open, the
   *  view keeping its place; either way every placement of it drawn in the new mesh (reopen's refreshAsset, KB-187). */
  function reimported(aid) { if (state?.aid === aid) void reopen(aid); else void models.refreshAsset(aid); }
  /** The frame drawn: the map's local lights off (their scenery is not here), the Bake preview's light lent while it
   *  lights the model, and the Source look over the view or left of Compare's divider. */
  function draw(drawFrame) {
    return withoutLocalLights(() => bake.hold(() => sourceLook.draw(() => drawFrame(), { full: $('lighting').value === 'source', background: world.background })));
  }
  // the Look while a model is open: Source chosen (the file as a glTF viewer draws it), Compare's divider beside it
  let lookBefore = null;
  // (after the Look's own handler has set its value: it is made after this view)
  $('lighting').addEventListener('click', () => setTimeout(lookChosen, 0));
  function lookChosen() {
    if (!state) return;
    const source = $('lighting').value === 'source';
    if (!source) lookBefore = $('lighting').value;
    if (source && sourceLook.comparing) setCompare(false);
    $('lookCompare').disabled = source;
    if (source) flashHint(sourceLook.status === 'ready' ? SOURCE_WORDS : `Source look: ${sourceLook.status === 'loading' ? 'reading the file…' : sourceLook.error}`);
    bake.draw();
  }
  function setCompare(on) {
    const next = Boolean(on) && Boolean(state) && $('lighting').value !== 'source';
    sourceLook.setCompare(next);
    $('lookCompare').classList.toggle('on', next); $('lookCompare').setAttribute('aria-pressed', String(next));
    if (next) flashHint(`Compare: the Source look left of the divider, the ${$('lighting').value === 'game' ? 'Game' : 'Neutral'} look right of it · drag the divider`);
  }
  $('lookCompare').onclick = () => setCompare(!sourceLook.comparing);
  $('gameCamera').onclick = () => gameCamera();

  return {
    open, opensWhy, close, tick, draw, setCollision, setTiles, setLightmap, reimported, gameCamera, setCompare,
    /** The Wreck view (Shift+K) on or off, and whether the model open leaves a wreck (its Views row is shown then). */
    setWreck: on => breaking.wreck.setOn(on), wreckServed: () => Boolean(state) && breaking.wreck.serves, breaking,
    /** For a picture (`mapmaker shots asset`): the gizmos, handles and the stage light's markers put away (true), or
     *  the move gizmo back (false). */
    forPicture(on) {
      if (!state) return;
      pivotGizmo.setMode(on ? 'off' : 'translate');
      stageLight.forPicture(on);
      breaking.wreck.forPicture(on);
      boxes.forPicture(on);
    },
    /** The atmosphere the view draws while a model is open: the stage's own (none) in Stage, the map's (undefined). */
    atmosphere: () => (kept && stageLight.mode === 'stage' ? null : undefined),
    stageLight, bake, sourceLook, lightmapView, boxes,
    /** The frame a material's document opens in (material_view.js): its stage, floor and light, entered and left. */
    frame: { enter: enterFrame, leave: leaveFrame, stage, stageLight, buildFloor, hint, fov: EDITOR_FOV, get open() { return Boolean(kept); } },
    /** Whether a document is open in the asset view's frame, a model's or a material's. */
    get isOpen() { return Boolean(kept); },
    /** Whether the model open has edits not saved (app.js's unload check asks before the page is left, KB-190). */
    get unsaved() { return Boolean(state) && !state.readOnly && dirtyOf(state.base, state.edit); },
    get drawing() { return Boolean(sizeDrag) || pivotGizmo.dragging || breaking.wreck.gizmo.dragging || boxes.drawing || stageLight.busy || bake.info().job?.state === 'running'; },
    /** The test hooks' look at it: the model open, its edit and whether it changed. */
    info: () => (state ? { id: state.aid, revision: state.record.revision, edit: structuredClone(state.edit), dirty: dirtyOf(state.base, state.edit),
                           box: boxNow(), readOnly: Boolean(state.readOnly), collision: assetCollision, solids: state.solids?.length ?? 0, mode: pivotGizmo.mode,
                           tiles: state.tiles?.key === tilesKey(state.edit.collision) ? state.tiles.forecast?.counts ?? null : undefined,
                           tilesView: assetTiles, turn: assetTurn, tilesDrawn: tilesView.drawn ? `${tilesView.drawn.mode}|${tilesView.drawn.cell ?? ''}|${tilesView.drawn.turn}` : null,
                           turned: turnGroup.rotation.y,
                           faint: (() => { let n = 0; holder.traverse(o => { if (o.isMesh && o.material.opacity === FAINT && o.material.transparent) n++; }); return n; })(),
                           glow: (state.record.slots ?? []).map(s => data?.materials[s.material]?.scalars?.EmsValue ?? null),
                           builtTiles: builtTiles?.counts ?? null, counts, notes: [...(state.record.notes ?? []), ...buildNotes(counts)],
                           stage: stageLight.info(), bakePreview: bake.info(), source: sourceLook.info(), lightmap: assetLightmap ? lightmapView.info() : null,
                           look: $('lighting').value, breaking: breaking.info(), boxes: boxes.info(), slotsDrawn: slotMaterials ? slotMaterials.drawn(state) : null,
                           camera: { fov: camera.fov, at: camera.position.toArray(), target: controls.target.toArray(), turn: cameraTurn } } : null),
    handlePoint: key => { const h = state && handlesNow().find(x => x.key === key); return h ? projector()(handlePoint(h)) : null; },
    gizmoPoint: () => { const p = gizmoPoint(); return p ? projector()(p) : null; },
    save, undo,
  };
}
