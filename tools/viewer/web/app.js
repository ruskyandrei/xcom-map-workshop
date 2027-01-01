import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { createGizmo } from './gizmo.js';
import { createPieceBrowser } from './pieces.js';
import { createPickStep } from './pick_step.js';
import { createPointerWiring } from './pointer_wiring.js';
import { joinGizmo } from './view_gizmo.js';
import { api as projectApi, SCHEMA_VERSION, uuid } from './project.js';
import { createProjectDialog } from './project_files.js';
import { createProjectManager } from './manager.js';
import { createQueueController } from './build_queue.js';
import { createGameMaps } from './gamemaps.js';
import { createSetupDialog, setupApi } from './setup.js';
import { createGameLook } from './game_look.js';
import { warmShaders } from './warm_shaders.js';
import { viewHeight } from './effects_preview.js';
import { createPrecache } from './precache.js';
import { createPicturePrecache, createTableRelease } from './precache_pictures.js';
import { createLibraryBrowser, THUMB_SIZES, thumbKeys } from './library.js';
import { api as prefabApi, createPrefabTab } from './prefabs.js';
import { createPrefabLibrary } from './prefab_library.js';
import { emptyPrefabScene, orderedWrites } from './prefab_document.js';
import { fromOf, isStream } from './piece_records.js';
import { assemblyPlace } from './link_rule.js';
import { activeMapId, allRoots, areaShown, assigning, builder, builderMode, cachePrefix, coverDrag, data, lighting,
         effectsDirty, effectsOn, eventMemo, floorTileLayer, geometryCache, ghostDirty, gridDrag, gridTool, groupIndex, lastLightSync,
         lastBuild, leaving, library, libraryRecords, libraryScope, lightDrag, lightRoots, lightsDirty, lightsOn, likenessOn,
         lineCollision, lookPicker, mapBrowser, mapCatalogue, missionPickValue, normalEffects,
         pickedSpawn, pickedZone, pieces, placing, prefabLibrary, prefabParameter, prefabPictures, project, reachShown, roots, selected, setActiveMapId, snapMode,
         setAlignTarget, setAreaShown, setAskedPick, setAssigning, setCachePrefix, setData,
         setEffectsDirty, setEffectsOn, setEventMemo, setGhostDirty, setLibrary, setLibraryScopeValue, setLighting,
         setLightsOn, setLiveCache, setLookPicker, setLooksReady, setMapCatalogue,
         setMergedBuildings, setNormalSpawnsValue, setOwnGrid,
         setPickedEffect, setPickedSpawnValue, setModelsTab, setPieces, setPrefabLibrary, setPrefabTab, setReachKey, setReachShown,
         setSpawnRulesData, setSpawnsOn, setSpawnZonePick, setTileKey, setZonesOn, soloOn,
         modelsTab, spawnsOn, streamSet, textureDrag, tipDirty, volumeDrag, volumesOn, wallDrag, sizeDrag,
         zonesOn, diagonalOn } from './editor_state.js';
import { createDocumentSession, projectsAvailable } from './document_session.js';
import { deferredPieces, earlyProject, readProject, startModels, startTemplates } from './project_open.js';
import { createDocumentState } from './document_state.js';
import { createBuildPlay } from './build_play.js';
import { createBuilderSession } from './builder_session.js';
import { createPrefabPlace } from './prefab_place.js';
import { AREA_SHOWN, createLightsWiring, REACH_SHOWN } from './lights_wiring.js';
import { createEffectsWiring } from './effects_wiring.js';
import { createSpawnsWiring } from './spawns_wiring.js';
import { createSpawnSelection } from './spawn_selection.js';
import { createCleanupWiring } from './exalt_cleanup_wiring.js';
import { createExaltWiring } from './exalt_wiring.js';
import { createZonesWiring } from './zones_wiring.js';
import { createSkyrangerWiring } from './skyranger_wiring.js';
import { createBuildingsWiring } from './buildings_wiring.js';
import { createCoverWiring } from './cover_wiring.js';
import { createFlagsPanel } from './flags_panel.js';
import { createSelectKind } from './select_kind.js';
import { cloneGroup, cloneGroups, createGroups, groupChain, memberOf, memberRecord, topLocked } from './groups.js';
import { createAlign } from './align.js';
import { createLibraryTemplates } from './library_templates.js';
import { createClipboard } from './clipboard.js';
import { createMadeLooksWiring } from './made_looks_wiring.js';
import { createZoneWiring } from './made_zone_wiring.js';
import { createZoneRows } from './zone_rows_wiring.js';
import { createMadeDrawing } from './made_drawing.js';
import { createMadeHandles } from './made_handles.js';
import { createMadeMapping } from './made_mapping_wiring.js';
import { createGroundPaint } from './ground_paint_wiring.js';
import { createMadePanel } from './made_panel.js';
import { createMaterialAction } from './material_preview.js';
import { createMadeBreaking } from './made_breaking.js';
import { createMapGrid, gridOrigin, tileCorner } from './map_grid.js';
import { createMapFamilies } from './map_families.js';
import { createClearMap } from './clear_map.js';
import { createMapSettings } from './map_settings.js';
import { createSunWiring } from './sun_wiring.js';
import { actorPose, createScenePieces, movedMatrix } from './scene_pieces.js';
import { isPlain, madeRequest, plainLook } from './made_requests.js';
import { createCutaway } from './cutaway.js';
import { createFloorListings } from './floor_listings.js';
import { createLevelSnap } from './level_snap.js';
import { createDeleteReset } from './delete_reset.js';
import { createPrepare } from './prepare.js';
import { checkHub, editChangedNow, PICK, runHub } from './edit_hub.js';
import { createSelection, rootName, selectionWords } from './selection.js';
import { createTacticalPreview } from './tactical_wiring.js';
import { createViews, restoreNormalSwitches, VIEWS } from './views.js';
import { createEditorLog, frameDrawn, openTimer } from './editor_log.js';
import { createBugReport } from './bug_report.js';
import { kindCounts } from './log_rules.js';
import { createDiagonalWiring } from './diagonal_wiring.js';
import { createPatchesWiring } from './patches_wiring.js';
import { createHandles, HANDLE_PICK } from './handles.js';
import { showImportNotes, showLinked, showSceneMenus, showSceneTitle } from './scene_start.js';
import { createTestApi } from './test_api.js';
import { createAssetView } from './asset_view.js';
import { createMaterialCards } from './material_cards.js';
import { createMaterialView } from './material_view.js';
import { createLookWindow } from './look_window.js';
import { createSavedLooks } from './saved_look_wiring.js';
import { restoreModel } from './asset_api.js';
import { createNavigation } from './navigation.js';
import { createMirror } from './mirror.js';
import { createSizeTool } from './size_tool.js';
import { createLoading } from './loading.js';
import { createHints } from './hints.js';
import { createBusy } from './busy.js';
import { wirePanels } from './panel_layout.js';
import { createPopups } from './popups.js';
import { createMapMenu } from './map_menu.js';
import { createProjectMenu } from './project_menu.js';
import { createPieceStatus } from './piece_status.js';
import { holdModals, releaseAfterChange } from './modal.js';
import { ask, call, sendPng } from './api.js';
import { isFree } from './made_free.js';
import { postedMeshes, waitingWords } from './made_shells.js';
import { createModelWiring, modelMeshes } from './model_wiring.js';
import { isModel, missingNotes as modelNotes } from './made_models.js';
import { createModelsTab } from './models_tab.js';
import { createModelPanel } from './model_panel.js';
import { createModelWreck } from './model_wreck.js';
import { createModelLight } from './model_light.js';
import { moveWords, typedStep } from './snap_steps.js';
import { keepView, recall, remember, rememberView, savingDefault, viewDefault } from './storage.js';
import { segButton, segmented } from './dom_words.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { createMapLighting } from './lighting.js';
import { TILE } from './constants.js';
import { loadLooks, lookTags } from './looks.js';
import { createLookPicker, PICTURE, pictureKey as lookPictureKey } from './look_picker.js';

const $ = id => document.getElementById(id);
// Every dialog keeps the keyboard while open: Tab goes round its controls, the focus goes back when it closes
// (modal.js; put in first, so the build window's own key catcher doesn't keep Tab from it)
holdModals();
wirePanels($);
releaseAfterChange();     // (selects, tick boxes and sliders let the shortcuts work once changed: review finding 33)
const documentWrites = orderedWrites();
const pendingPaint = () => paint.wait();
const viewport = $('viewport');
const renderer = new THREE.WebGLRenderer({ antialias: true });
const limitResolution = $('limitResolution');
limitResolution.checked = viewDefault('limitResolution') === '1';
const drawRatio = () => Math.min(devicePixelRatio, limitResolution.checked ? 1 : 2);
renderer.setPixelRatio(drawRatio());
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
// The sun's shadow map is drawn again when something changed, not every frame (plan "faster editor", P5): an edit,
// a cutaway, pieces coming or going, the lighting. touchShadows() asks for it over the next third of a second (a
// change's frames), and the draw loop asks once a second besides, for what no hook saw (a material still loading).
renderer.shadowMap.autoUpdate = false;
// (the Game look draws a frame in several passes: drawFrame clears the counts once a frame, for the stats line)
renderer.info.autoReset = false;
let shadowsUntil = Infinity, shadowBeat = 0;
const touchShadows = () => { shadowsUntil = performance.now() + 330; };
renderer.localClippingEnabled = true;
viewport.append(renderer.domElement);
const world = new THREE.Scene();
world.background = new THREE.Color('#27333d');
const camera = new THREE.PerspectiveCamera(45, 1, 2, 100000);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
// The editor log (editor_log.js): made as soon as there is a renderer, so an error while the page opens is in it. It
// reads what is on screen and what is picked twice a second; the draw loop gives it each frame's times.
const editorLog = createEditorLog({ renderer, camera, controls,
  view: () => ({ look: $('lighting').value, view: (VIEWS.find(v => v.on()) ?? VIEWS[0]).name, tool: gizmo.mode,
                 floors: $('floor').value, shadows: renderer.shadowMap.enabled }),
  selection: () => {
    const ids = gizmo.picks().ids;
    return { count: ids.length, kinds: kindCounts(ids, id => (lightRoots.has(id) ? (lightRoots.get(id).userData.effect ? 'effect' : 'light')
      : roots.has(id) ? (roots.get(id).userData.source?.added ? 'added piece' : 'piece') : 'other')) };
  } });
const hemisphere = new THREE.HemisphereLight(0xcce3f2, 0x4a4540, 2);
const sun = new THREE.DirectionalLight(0xfff0d9, 3);
sun.position.set(1600, 2600, -1400);
sun.castShadow = true;
sun.shadow.mapSize.set(2048,2048);
sun.shadow.normalBias = 1;
world.add(hemisphere, sun, sun.target);
const content = new THREE.Group(); world.add(content);
const grid = new THREE.Group(); world.add(grid);
const highlight = new THREE.Box3Helper(new THREE.Box3(), 0x96e5d7);
highlight.visible = false; world.add(highlight);
// A selected ladder's climb ends (ladders.js): a square on its foot tile and on its top tile, green where the map's
// original floor data has floor, red where not. Drawn over everything, so the top shows on a roof.
const ladderMarks = new THREE.Group();
ladderMarks.visible = false; world.add(ladderMarks);
for (let k = 0; k < 2; k++) {
  const mark = new THREE.Mesh(new THREE.PlaneGeometry(80, 80).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.55, depthTest: false, side: THREE.DoubleSide }));
  mark.renderOrder = 10; ladderMarks.add(mark);
}
const pickables = [], texturePromises = new Map();
// The layer of the map's lights' roots (editor_state.js: lightRoots; the Lights view: lights_wiring.js, made below).
const lightLayer = new THREE.Group();
world.add(lightLayer);
// The layer of the project's building boxes' roots (editor_state.js: volumeRoots; the Buildings view:
// buildings_wiring.js).
const volumeLayer = new THREE.Group();
// Box select (buildings_wiring.js, with the Buildings view): the tool waiting for a drag, the box, the drag, what the
// box would take, and the pieces' middles while it is up.
// (pickTool, pickBox, pickDrag, pickHits, pickCentres: editor_state.js)
// The three views (11 November 2026): Normal, Buildings (volumesOn) and Lights (lightsOn), one at a time.
// In the Buildings view only boxes are picked, in the Lights view only lights. The Normal view can also pick
// lights (normalLights) and whole buildings by their floor boxes (boxesShown). Both switches default to off
// unless remembered with the other Normal view preferences (views.js).
// (lightsOn, normalLights, boxesShown: editor_state.js)
// the Effects view (effects and sounds plan, FX1; effects_wiring.js): its markers, and only they are picked.
// Since FX3 each effect, sound and lens flare is a root of its own (effectRoots, an original's also by its key in
// effectIndex), moved and turned by the gizmo, copied and deleted as pieces are where its family builds; the Normal
// button's Effects switch (normalEffects) draws and picks them with pieces in the normal view. effectMarkers: the
// markers drawn now, the roots' and the copies a piece's copy carries.
// (effectsOn, pickedEffect, effectsDirty, effectMarkers, normalEffects: editor_state.js)
// the Spawns view (editor spawns plan, SP3; spawns_wiring.js): only its markers are picked; the Normal button's switch
// (normalSpawns, remembered) draws and picks them with pieces
// (spawnsOn, normalSpawns: editor_state.js; whether its layer is made: spawns_wiring.js)
// (the Wave preview's player, wavePlayer: editor_state.js)
world.add(volumeLayer);
const cutMaterials = new Map();
const helperMaterial = new THREE.MeshBasicMaterial({color:0x59d5df,wireframe:true,transparent:true,opacity:0.65,depthWrite:false});
const textureLoader = new THREE.TextureLoader();
// (a made shape's mesh is asked for by POST, its numbers the body: made_shells.js)
// (made shapes the server is making are said on the loading overlay: they hold an opening's count of pieces still)
// (a placed model's mesh at a scale of its own is made on the page from its asset's, and its box drawn here: model_wiring.js)
const gltfLoader = modelMeshes(postedMeshes(new GLTFLoader(), () => data.meshes, (...now) => loadingWait(waitingWords(...now))), () => data.meshes);
// (A streamed piece, isStream, the original a piece is, fromOf, and a map's own piece's key in a project, sourceKey:
// piece_records.js.)
// The looks made walls, slabs and ground shapes can take (custom geometry plan, M4: looks.js), read once; a project
// opens once they are, so its pieces in a donor look are drawn in it. A read that fails isn't kept (review finding
// 31): the banner says why, and Try again reads it again.
setLooksReady(readLooks());
function readLooks() {
  const ready = Promise.all(['wall', 'slab', 'ground'].map(kind => loadLooks(kind)));
  ready.then(lists => {
    const failed = lists.filter(l => l.error);
    if (failed.length)
      banner(`${failed.map(l => l.error).join('; ')}, so pieces made in those looks are drawn as the piece they copy and the look picker lists none of them.`,
             [['Try again', () => { setLooksReady(readLooks()); }]]);
  });
  return ready;
}
// (The map's size as the project sets it, the cleared map, its landing zones, missions, picture and spawn rules, the
// buildings, and the install's landing lines for the map with the read a project waits for: editor_state.js.)
// The scene's pieces (scene_pieces.js): picking, textures and materials, the meshes' and materials' loads, a
// piece's root built, added and taken away, an original's parts and boxes, a piece's box, an added piece made from
// its template, a record's template and an original's recipe pose; made before the gizmo, which is given baseMatrix
// (nothing of it runs as the page loads but a few tables and vectors made).
const { addedObject, addRoots, baseMatrix, boundsOf, boxOf, buildPieces, buildRoot, drawLook, loaded, madeShape, material,
        materialCache, materialKey, movedBox, originalOf, paintVisible, partsOf, pick, pickAll, placeObjects, programFrame, rayAt, recipeOf, removeRoots,
        preparePaintMaterials, releasePaintMaterials, prepareShapes, previewMaterials, restoreGraphics, sourceBounds, templateFor, texture, track, unscaled, vertexBox } = createScenePieces({
  camera, content, gltfLoader, gridOrigin, pickables, renderer, textureLoader, texturePromises,
  lookChanged: () => { setTileKey(null); touchShadows(); refreshBaked(); if (builderMode) refreshBuilder(); },
  // (made further down: called through, since they are not made yet while this runs)
  loadingState: (message, fraction, detail) => loadingState(message, fraction, detail),
  assetUrl: url => assetUrl(url), coverVersion: (version, type) => coverVersion(version, type),
  drawBroken: root => drawBroken(root), flashHint: message => flashHint(message), isMade: o => isMade(o),
  select: (id, add, keep) => select(id, add, keep), wantFaceTemplate: look => wantFaceTemplate(look),
  // (the game materials made pieces name on their zones: made_zone_wiring.js, made further down)
  wantZones: generated => zones.wantZones(generated),
  // (the placed models, made just below: called through)
  builtModel: root => models.builtModel(root), modelShape: (template, generated) => models.modelShape(template, generated) });
const gizmo = createGizmo({ world, camera, dom: renderer.domElement, orbit: controls, roots: allRoots, baseMatrix, onEdit: editChanged,
                            // a group's lights and buildings move with it, drawn or not; a building is whole (all its boxes)
                            // outside the Buildings view, where each box is on its own
                            lockedGroup: o => {
                              if ((o.isVolume && volumesOn) || lightsOn || effectsOn) return null;
                              const g = groupIndex.get(memberOf(o));
                              return g ? topLocked(g)?.id ?? null : o.isVolume ? memberOf(o) : null;
                            },
                            // (a Long War level's piece or ladder, in the Patches view with its level picked, is moved,
                            // turned and deleted there: patches_wiring.js partEditable, called through)
                            fixed: o => (isStream(o) && !partEditable(o)) || Boolean(o.isLight && lightViewOnly(o)) || Boolean(o.isEffect && effectViewOnly(o, 'move')),
                            // (its place in its assembly: the core always goes with it, the other parts with linked
                            // pieces on, link_rule.js)
                            assemblyOf: o => (o.isLight || o.isVolume || o.isEffect ? null : assemblyPlace(assemblyOf(o), fromOf(o).actor)),
                            // (a free-form made piece stands anywhere: its template's pose rule is not its own)
                            recipe: root => (root.userData.light || root.userData.volume || root.userData.effect || isFree(root.userData.source.added?.generated)
                              ? null : recipeOf(root.userData.source)), gridOrigin,
                            // a building's box: moves as the snap says, turns only by quarter turns about the vertical
                            tiles: root => Boolean(root.userData.volume),
                            // Shift on a move handle drags a copy
                            copyDrag: { begin: () => copyDragBegin(), end: (token, delta) => copyDragEnd(token, delta) } });
// (the pieces' gizmo in the gizmos' list, for the rail's buttons, the keys, the press's busy test and Esc: view_gizmo.js)
joinGizmo(gizmo);
// The placed models of the user's assets (model_wiring.js): their records read, their meshes and materials put in the
// scene's tables, a placement's shape, its template, and a mirror's or a size's change of its numbers.
const models = createModelWiring({ buildRoot, gizmo, gltfLoader, loaded, material, materialCache, materialKey, pickables, track,
  // (made further down: called through, since they are not made yet while this runs)
  flashHint: message => flashHint(message), select: (id, add, keep) => select(id, add, keep),
  sceneChanged: () => {
    sceneChanged();
    // A deferred deck mesh can arrive after the ladder or EXALT hold was picked.
    if (pickedSpawn || roots.get(selected)?.userData.source.actorClass === 'XComLadder') editChanged();
  },
  startPlacing: (clip, entry) => startPlacing(clip, entry), stopPlacing: () => stopPlacing() });
// a placed model's baked light (model_light.js): its light layout asked for, each placement lit by the last Build's
// light part by part or live and why (decided in the Game look's plan, build_light.js)
const modelLight = createModelLight({ models, refresh: () => refreshBaked(), reselect: id => select(id, false, true) });
// a placed model that breaks (model_wreck.js): its presets named, Open the asset, Show the wreck and its blast's ring
const modelWreck = createModelWreck({ $, content, flashHint: message => flashHint(message), models, previewGroup: (...a) => previewGroup(...a),
  selection: () => gizmo.selection(), open: id => assetView.open(id) });
// a placed model's Model section of the piece panel (model_panel.js)
createModelPanel({ $, models, roots, lastBuildOf: () => (lastBuild?.project === project?.doc.id ? lastBuild : null), wreck: modelWreck,
  // (a missing model's ways back: its deleted copy restored, every placement drawn again; or the Assets side's import)
  restore: (entry, aid) => restoreModel(entry).then(() => { flashHint(`Restored ${aid}`); return models.refreshAsset(aid); })
    .then(() => { assetWindow.changed(aid); modelsTab?.refresh(); select(selected, false, true); })
    .catch(error => banner(`${aid} was not restored: ${error.message}`)),
  importer: () => showOpen('assets'),
  lightOf: o => modelLight.words(o) });
// The map's families and assemblies (map_families.js): the families set as the map's arrive, each original's assembly
// with its link tag, and a piece's assembly (the map's own, or another map's as its records are read); made where the
// families' use was, after the gizmo, which it regroups (nothing of it runs as the page loads but its two tables made).
const { assemblyOf, foreignAssemblies, useMapFamilies } = createMapFamilies({
  gizmo });
// (the Map lighting mode, lighting, and the pieces that could not be drawn, loadErrorCount: editor_state.js)
// (the server's map list, mapCatalogue, the map browser, mapBrowser, and cachePrefix: editor_state.js)
// (the lights' reach, lightRadius: editor_state.js)

// The loading overlay (loading.js): its message, bar and detail line, an opening document's steps on it, and a
// JSON file read with its progress; made early, since the document session, the prefab builder's and the scene's
// pieces show it (nothing of it runs as the page loads).
const { fetchJson, loadingState, loadingWait, openingProgress } = createLoading({
  $ });
// The selection's group as a chip beside its name; groupPanel keeps it up to date. (The selection, selection.js,
// puts it in the piece panel; both it and the groups are given it.)
const groupChip = document.createElement('span');
groupChip.hidden = true;
// The Flags group of the piece panel and its chip (flags_panel.js): a piece's flags as the project has them,
// the chip, the group's rows and a change of them (one undo step).
const { flagContract, flagKey, flagView, resetFlags } = createFlagsPanel({
  $, boxOf, gizmo, tileCorner, allBuildings: () => allBuildings(), flashHint: message => flashHint(message),
  // (made further down: called through, since they are not made yet while this runs)
  ownSize: () => ownSize(), listingsNow: root => listingsNow(root), select: (id, add, keep) => select(id, add, keep),
  // (a placed model that stays whole: its Durability row opens its asset, made further down)
  openAsset: id => assetView.open(id) });
const poseInputs = ['posX','posY','posZ','rotP','rotY','rotR'].map($);
// After any trial edit, undo or selection: the highlight, the pose fields, the tool states and the edit status.
// Undo, redo and the "not saved" chip appear only once something has changed.
// One edit event builds the document's state once (plan "faster editor", P2): while editChanged runs, editState,
// builderDocument and builderKey give what they worked out first, where each was built again by every reader (the
// save state, the title, the size line, the recovery timer: six times an event in the builder).
// (that memo, eventMemo: editor_state.js)
function editChanged(reason) {
  const nested = Boolean(eventMemo);
  // Nested calls can finish a mutation whose outer hub run returns STOP.
  const picking = !nested && reason === PICK && !gizmo.controls.dragging;
  wakeView();
  if (!picking) touchShadows();
  setEventMemo({});
  // A nested command may have changed the document underneath the outer refresh.
  try { return editChangedNow(picking ? PICK : undefined); } finally {
    setEventMemo(nested ? {} : null);
    if (!nested && !picking && data) { tactical.changed(); paint.changed(); }
  }
}
// The hint line under the view (hints.js): while a gizmo handle is held, a short notice, and with nothing else to say
// what is being placed; and the busy mark for slow steps (busy.js), the page giving way in a long loop and many pieces
// built a few at a time, whose listeners hold the view's clicks and keys while a mark put up at once is shown. Made
// where their code was: the busy mark's listeners are set here, as before.
const { dragHint, flashHint, restingHint } = createHints({
  $, gizmo });
const { BUSY_PIECES, buildRoots, busy, busyPaint, busyStart, nextFrame } = createBusy({
  $, buildRoot });

function sceneChanged() { touchShadows(); setLiveCache(null); setEffectsDirty(true); runHub('scene'); if (builderMode) refreshBuilder(); }

// Reset all, recovering another state and the Game look can each need the original drawings.
// Share their preparation and keep the edit and undo state intact if it fails.
let loadingOriginals = null;
function restoreOriginals() {
  if (loadingOriginals) return loadingOriginals;
  const pending = restoreGraphics(objects => busy('Loading the original pieces…', step => buildRoots(objects, step),
    { total: objects.length, now: true }), () => $('wire').checked);
  if (!pending) return true;
  // The busy mark protects canvas gestures. Also hold commands such as Save as, which could
  // otherwise bind an in-flight reset or an older draft to a different document.
  const held = document.body.inert;
  document.body.inert = true;
  return loadingOriginals = pending.then(() => true, error => {
    flashHint(`Could not load the original pieces. Try again. ${error.message}`);
    return false;
  }).finally(() => { loadingOriginals = null; document.body.inert = held; });
}
// The pieces and effects of other maps read as templates (library_templates.js): their records read, a
// piece's or an effect's template, the templates a project's records name, and what such a piece costs and
// says.
const { assetUrl, bakeNote, effectTemplate, foreignCost, foreignNote, isForeignTarget, libraryTemplate,
        loadForeignTemplates, loadSkinMaterials, readEffectRecords, readLibraryRecords, recordId, shellsOf } = createLibraryTemplates({
  boundsOf, buildRoot, foreignAssemblies,
  // (made further down: called through, since they are not made yet while this runs)
  collisionMesh: c => collisionMesh(c), effectSource: rec => effectSource(rec),
  lightSource: record => lightSource(record) });
// The outline of a floor box that comes with a clip, while the clip is placed or dragged off (clipboard.js) and as a
// prefab is placed (prefab_place.js, made before the clipboard's module): made here, where it always was, and given to
// both.
const ghostEdges = new THREE.EdgesGeometry(new THREE.BoxGeometry(1, 1, 1));
const ghostLine = new THREE.LineBasicMaterial({ color: 0x82d5ce, transparent: true, opacity: 0.7, depthTest: false });

// Floor pieces (level_snap.js): the floor pieces and their supports, and the Floor picker's floor under a point.
const { chosenStorey, floorBaseOf, floorData, floorSupportOf } = createLevelSnap({
  $,
  // (made further down: called through, since it is not made yet while this runs)
  allBuildings: () => allBuildings() });

// The user's groups (groups.js): a group's pieces on the map now, what the selection is to the groups, the
// piece panel's group section, and the groups changed (each change one undo step).
const { addToGroup, changeGroups, groupShortcut, liveGroup, liveKeys, liveMembers, lockAsGroup,
        selectionGroup, ungroup } = createGroups({
  $, flashHint, gizmo, groupChip, highlight,
  lightViewOnly: o => lightViewOnly(o), effectViewOnly: o => effectViewOnly(o),
  // (made with the document session, further down: called through, since it is not made yet while this runs)
  goTo: change => goTo(change),
  // (made with the selection, further down: called through, since they are not made yet while this runs)
  groupables: () => groupables(), select: (id, add, keep) => select(id, add, keep) });

// Align (align.js): the others of the selection lined up with a target, the selection aligned to the grid, its
// levels or its game pose, the piece panel's Align section and its white box on the target.
const { align, alignPanel, alignToGamePose, alignToGrid, alignToLevel, dropToSurface, saveAlignPrefs } = createAlign({
  $, assemblyOf, flashHint, floorBaseOf, floorSupportOf, gizmo, liveGroup, memberOf, world,
  // a piece's pose rule, as the gizmo has it (Align's Turn says when it turns one off its game pose)
  poseRule: root => (isFree(root.userData.source.added?.generated) ? null : recipeOf(root.userData.source)),
  // the tile grid's corner and lowest level (the world's middle without one): where Align to grid counts from
  gridBase: () => { const o = gridOrigin(); return o ? [o[0], o[1], data?.tileGrid?.origin?.[2] ?? 0] : [0, 0, 0]; },
  // (made with the selection, further down: called through, since it is not made yet while this runs)
  copyablePieces: () => copyablePieces() });

// The Lights view's switches read from its storage keys (lights_wiring.js's; the view is made below).
setAreaShown(recall(AREA_SHOWN) === '1');     // (lightsShown, areaShown: editor_state.js)
setReachShown(recall(REACH_SHOWN) === '1');   // the selected light's reach outlined (View options; off at first)
// The drag handles' helpers (handles.js): screen positions of points in the view (projector) and how far along a line
// the mouse's ray passes (alongLine); made before the areas whose handles use them (nothing of it runs as the page
// loads). The handles' pick distance (HANDLE_PICK) and a game point as a point of the view (gameToView) are its plain
// exports.
const { alongLine, boxEdgeAt, projector } = createHandles({
  camera, rayAt, renderer });
// The header's menus (popups.js): one open at a time, a press elsewhere closing it; made before the first area
// that is given showPop.
const { showPop } = createPopups({
  $, viewport,
  // (made further down: called through, since they are not made yet while this runs)
  refreshInstalls: () => refreshInstalls(), refreshSquadLine: () => refreshSquadLine(),
  renderActorSearch: () => renderActorSearch(), renderMapMenu: () => renderMapMenu(), renderProjectMenu: () => renderProjectMenu() });
// Save a bug report (bug_report.js): the ? menu's window, the build window's way into it and Settings' Record in detail
const { openBugReport } = createBugReport({ $, editorLog, flashHint, showPop, projectId: () => project?.doc.id ?? null });
// The Lights view (lights_wiring.js): the map's lights as roots, the view, the panel's light section, Solo, the
// area lights following their glowing pieces, the reach, the drag handles (the picked effect's and sound's too),
// and the project's light records.
const { addedLight, addedLightOf, addLightRoots, applyLightRecord, applyMapLighting, areaOwner, assignOwner,
        buildLights, changeLight, clearLightEdits, commitChannel, commitColour, commitLightField, endLightDrag, handlesNear,
        hoverHandle, lightClip, lightEdited,
        lightEntries, lightingModes, lightPanel, lightPose, lightRecords, lightsBlocked, lightShapes, lightSource,
        lookOptions, setLook, toggleLook,
        lightState, lightViewOnly, moveLightDrag, ownerRoot, pickLight, lightsAt, reachedPieces, recipeLight,
        refreshLightShapes, refreshLightVisibility, relitPieces, removeLightRoots, scaleMarkers, setBinding,
        setLightsShown, setLightValues, setNormalLights, setSolo, startLightDrag, updateLightHandles, valuesEdited,
        withStorableCone } = createLightsWiring({
  $, actorPose, baseMatrix, camera, editChanged, flashHint, gizmo, HANDLE_PICK, highlight, ladderMarks, lightLayer,
  pickables, projector, renderer, restingHint, showPop, sun, world,
  // (made further down: called through, since they are not made yet while this runs)
  applyLighting: () => applyLighting(), banner: (message, actions, options) => banner(message, actions, options),
  lookChanged: () => { rememberView('look', $('lighting').value); cutaway(); warmLook(); showBuildLight(); },
  // (made with the views' switching, further down: called through)
  syncLights: () => syncLights(),
  // (made with Clear map, further down: called through)
  pointOutside: (x, y, part) => pointOutside(x, y, part),
  // (made with the selection, further down: called through)
  copyable: () => copyable(), select: (id, add, keep) => select(id, add, keep),
  // (made with the Spawns, Landing zones and Buildings views, further down: called through)
  setSpawnsShown: on => setSpawnsShown(on), setVolumesShown: on => setVolumesShown(on),
  setZonesShown: on => setZonesShown(on), stopPickBox: () => stopPickBox(),
  // (made with the Effects view, further down: called through)
  drawEffectShape: () => drawEffectShape(), effectNow: (root, r) => effectNow(root, r), effectsShown: () => effectsShown(),
  effectValuesEditable: root => effectValuesEditable(root), setEffectsShown: on => setEffectsShown(on),
  setEffectValues: (root, values) => setEffectValues(root, values) });
// Prepare (prepare.js): the dialog that exports the map again, and a build or a play waiting for it.
const { needsPrepare, prepareOpened, showPrepare } = createPrepare({
  $, showPop,
  projectsAvailable,
  // (made further down: called through, since they are not made yet while this runs)
  banner: (message, actions, options) => banner(message, actions, options), mapLabel: id => mapLabel(id) });

// Projects: the edits saved, reopened and recovered (first-editor plan E1; project.js, research/editor-contracts.md).
// The scene holds the state; a project records it against the map as exported, and replays it onto the map.
// (The project open, `project`: editor_state.js.)
// Drafts for recovery belong to the page session that keeps them (review finding 3; projects.py): this page's id,
// made as it loads, names its own draft, and the page deletes only that one, or a draft it showed the user and the
// user restored or discarded (the drafts' state: editor_state.js).
const SESSION = uuid();
// The scene to and from a document (document_state.js): the edits on screen as a project records them, and a
// project's state put on the map.
const { applyState, changes, currentStateKey, editState, projectNote } = createDocumentState({
  $, actorPose, addLightRoots, addRoots, addedLightOf, addedObject, applyLightRecord, baseMatrix, buildRoots,
  clearLightEdits, cloneGroups, editChanged, gizmo, lightEdited, lightState, liveMembers,
  // (and the donors of the looks made walls' faces show: made_looks_wiring.js, made further down, called through; and
  // the materials made shapes' skins name: library_templates.js loadSkinMaterials)
  loadForeignTemplates: async (added, progress, templates) => [
    ...(await templates?.(progress) ?? await loadForeignTemplates(added, progress)), ...await loadFaceTemplates(added),
    ...await loadSkinMaterials(shellsOf(added)), ...modelNotes(await models.readModels(models.modelsOf(added))),
    ...await zones.loadZoneMaterials(added)],
  memberOf, modelSource: record => models.modelSource(record), movedMatrix, prepareShapes, removeRoots, sceneChanged, templateFor,
  // (made with the map grid, further down: called through, since they are not made yet while this runs)
  ownSize: () => ownSize(), setStage: next => setStage(next),
  // (made with the cover blocks, further down: called through, since they are not made yet while this runs)
  coverOf: entity => coverOf(entity), coverVersion: (version, type) => coverVersion(version, type), ladderOf: entity => ladderOf(entity),
  // (made with the Effects view, further down: called through, since they are not made yet while this runs)
  addEffectRoots: list => addEffectRoots(list), addedEffectOf: entity => addedEffectOf(entity),
  applyEffectRecord: record => applyEffectRecord(record), clearEffectEdits: () => clearEffectEdits(),
  effectEdited: root => effectEdited(root), effectState: (overrides, added) => effectState(overrides, added),
  // (made with the Spawns view, further down: called through, since they are not made yet while this runs)
  baseSpawnOf: actor => baseSpawnOf(actor), missionKey: (stream, actor) => missionKey(stream, actor),
  missionOverrides: () => missionOverrides(), setMissionMoves: next => setMissionMoves(next),
  spawnCopyRecords: () => spawnCopyRecords(), streamObjects: stream => streamObjects(stream),
  syncSpawnRule: () => syncSpawnRule(),
  // (made with the Landing zones and Buildings views, further down: called through, since they are not made yet while
  // this runs)
  clearedChanged: () => clearedChanged(), savedBuildings: () => savedBuildings(),
  setBuildings: next => setBuildings(next),
  // (made with Break and Repair, further down: called through, since they are not made yet while this runs)
  drawBroken: root => drawBroken(root), mapBreakable: o => mapBreakable(o), redrawStates: list => redrawStates(list) });
// The document session (document_session.js): opening, saving and leaving a project, its drafts kept for recovery
// and offered back, and the banner under the header.
const { banner, dirty, discardAndGo, discardDraft, draftWords, dropAdopted, ensureSavedFor, goTo, keepRecovery,
        loadProject, openProject, projectChanged, saveProject, saveState, unsavedDocument } = createDocumentSession({
  $, pendingPaint, SESSION, applyState, camera, changes, controls, currentStateKey, documentWrites, editChanged, editState, flashHint, gizmo,
  loadingState, openingProgress, projectNote, restoreOriginals,
  // (made with the clipboard, further down: called through, since it is not made yet while this runs)
  carryCopy: () => carryCopy(),
  // (made with the Project menu, further down: called through, since it is not made yet while this runs)
  showFileDialog: (mode, waitForSave) => showFileDialog(mode, waitForSave), touchRecent: id => touchRecent(id),
  // (made with the map grid, further down: called through, since it is not made yet while this runs)
  ownSize: () => ownSize(),
  // (made with the Spawns view, further down: called through, since they are not made yet while this runs)
  bombHelperFix: moves => bombHelperFix(moves), setMissionMoves: next => setMissionMoves(next),
  // (made with the Buildings view, further down: called through, since it is not made yet while this runs)
  savedBuildings: () => savedBuildings(),
  // (made with the prefab builder just below, which is given the session's banner and drafts: called through)
  builderDocument: () => builderDocument(), builderKey: () => builderKey(), builderTitle: () => builderTitle(),
  problemsPaint: () => problemsPaint(), refreshBuilder: () => refreshBuilder(), saveBuilder: options => saveBuilder(options),
  // (made with Build and Play just below, which is given the session's banner and save: called through)
  followBuild: (status, id) => followBuild(status, id), renderPlayItems: () => renderPlayItems(),
  setLastBuild: (id, status) => setLastBuild(id, status) });
// The pose fields and the edit status (piece_status.js): the edit hub's piece-status refresh, registered as it is made,
// after the document session, whose save state it shows (nothing of it runs as the page loads but the registration).
createPieceStatus({
  $, changes, gizmo, lightPose, lightViewOnly, poseInputs, saveState, valuesEdited });
// The prefab builder's session (builder_session.js): the prefab's document opened, kept and saved, its size line and
// ground, Align prefab to grid, the missing pieces looked for by recipe, and the Problems check.
const { applyPrefabDocument, builderBounds, builderDocument, builderKey, builderPage, builderRecords, builderTitle,
        openPrefabDocument, physicalBox, problemsPaint, recoverPrefabSources, refreshBuilder, refreshBuilderGround,
        saveBuilder } = createBuilderSession({
  $, pendingPaint, SESSION, actorPose, addRoots, addedObject, applyState, banner, boxOf, buildRoot, controls, dirty, discardAndGo,
  discardDraft, documentWrites, draftWords, dropAdopted, editChanged, editState, flashHint, gizmo, gridOrigin,
  libraryTemplate, lightPose, loadingState, movedMatrix, openingProgress, projectChanged, recipeOf, removeRoots,
  rootName, sceneChanged, templateFor, world,
  // (made with the selection, further down: called through, since they are not made yet while this runs)
  gridNow: root => gridNow(root), selectActors: names => selectActors(names),
  // (made with the camera, further down: called through, since it is not made yet while this runs)
  frame: root => frame(root),
  // (made with the Buildings view and the clipboard, further down: called through, since they are not made yet while
  // this runs)
  snapshot: (selection, own) => snapshot(selection, own), volumeBox: root => volumeBox(root),
  // (made with prefabs saved and placed just below, which is given the builder's records and save: called through)
  prefabRecords: options => prefabRecords(options), showPrefabDialog: whole => showPrefabDialog(whole) });
// Prefabs saved and placed (prefab_place.js): the Save as prefab dialog, the save, and a prefab of the Add panel's
// Prefabs tab placed as a paste is.
const { choosePrefab, drawPrefabPictures, prefabClip, prefabPlacementProblem, prefabRecords, savePrefab,
        showPrefabDialog } = createPrefabPlace({
  $, BUSY_PIECES, actorPose, assetUrl, banner, builderRecords, busy, busyPaint, busyStart, effectTemplate,
  flashHint, ghostEdges, ghostLine, gltfLoader, goTo, isForeignTarget, libraryTemplate, lightPose, lightsBlocked, loadSkinMaterials,
  madeShape, memberOf, movedMatrix, nextFrame, physicalBox, readEffectRecords, readLibraryRecords, recipeLight, recordId,
  rootName, saveBuilder, selectionGroup, shellsOf, templateFor, track, withStorableCone,
  meshFor: generated => models.meshFor(generated), modelSource: record => models.modelSource(record),
  // (the game materials its made pieces name on their zones: made_zone_wiring.js, made further down)
  prepareZones: entries => zones.prepareZones(entries),
  modelsOf: records => models.modelsOf(records), readModels: ids => models.readModels(ids),
  // (made with the selection, further down: called through, since they are not made yet while this runs)
  copyable: () => copyable(), gridNow: root => gridNow(root),
  // (made with the cover blocks, the Effects view and the clipboard, further down: called through, since they are not
  // made yet while this runs)
  boxMatrix: b => boxMatrix(b), coverOf: entity => coverOf(entity),
  coverVersion: (version, type) => coverVersion(version, type), ladderOf: entity => ladderOf(entity), effectViewOnly: (o, cap) => effectViewOnly(o, cap),
  groupTree: (...args) => groupTree(...args), linkOf: e => linkOf(e), mapChain: key => mapChain(key),
  matrixBox: matrix => matrixBox(matrix), previewGroup: (parts, override, frame) => previewGroup(parts, override, frame),
  snapshot: (selection, own) => snapshot(selection, own), startPlacing: (clip, entry) => startPlacing(clip, entry),
  stopPlacing: () => stopPlacing() });
// The menu of the map or prefab that is open and the Open window's opener (map_menu.js): a map's name, the list brought
// up to the server's, the map browser made as the page opens, the menu drawn as it opens with its items' handlers (a
// prefab's Save, Save as, Export and Find missing pieces; Open's two buttons; New prefab).
const { assetImport, assetWindow, makeMapBrowser, mapLabel, refreshMapList, renderMapMenu, showOpen } = createMapMenu({
  $, dirty, flashHint, goTo, recoverPrefabSources, saveProject, showPop, showPrefabDialog,
  // the Assets side's cards and opening (made further down: called through, since they are not made yet while this runs)
  assets: { pictureOf: m => modelsTab.pictureOf(m), placements: id => models.placements(id), usesHere: id => models.usesHere(id),
            projectId: () => project?.doc.id ?? null,
            open: id => assetView.open(id), imported: () => { modelsTab?.refresh(); savedLooks.changed(); }, reimported: id => assetView.reimported(id),
            // (a model deleted or restored from its card: every placement of it drawn again, KB-187; a material: what
            // names it, as a save draws it, materialChanged; why one can't be opened now, with no map or prefab open nor
            // opening, KB-193)
            changed: (kind, id) => {
              if (kind === 'model') void models.refreshIfRead(id);
              else if (kind === 'material') materialChanged(id);
            },
            opensWhy: () => assetView.opensWhy(),
            // (the materials made from pictures: a card's sample, opening one, pictures made into one, the open project's
            // made pieces naming one: material_view.js and material_cards.js, made further down)
            materialPicture: row => materialCards.pictureOf(row), openMaterial: id => materialView.open(id),
            pictures: files => materialView.openPictures(files), materialsHere: (id, ids) => materialCards.named(id, ids),
            // (the saved looks: saved_look_wiring.js and look_window.js, made further down)
            lookPicture: row => savedLooks.pictureOf(row), openLook: id => lookWindow.open(id),
            looksChanged: id => savedLooks.changed(id) },
  // (made further down: called through, since it is not made yet while this runs)
  stopPlacing: () => stopPlacing() });
// Build and Play in game (build_play.js): Build's panel and the window that follows a build, Play in game with its
// dialog and the Game menu's Installs, the header's Build and Play buttons, the test squad's line, the prefab
// builder's Test in game and the build queue's chip.
const { followBuild, followQueueForProject, landHere, openBuild, openPrefabTest, playInGame, prefabTest, refreshInstalls,
        refreshSquadLine, renderPlayItems, renderQueueChip, setLastBuild } = createBuildPlay({
  $, pendingPaint, bakeNote, banner, builderDocument, builderRecords, dirty, dragHint, flashHint, gizmo, mapLabel,
  needsPrepare, openBugReport, projectsAvailable, saveProject, showPop, showPrepare,
  // (the baked light, made further down: the project's last Build's own light follows its build status)
  buildChanged: () => { refreshBaked(); assetWindow.buildChanged(); if (data) tactical.changed(); },
  // (made with Clear map, further down: called through, since they are not made yet while this runs)
  headerMissions: () => headerMissions(), zonesNow: () => zonesNow(),
  // (made with the selection, further down: called through, since it is not made yet while this runs)
  selectActors: names => selectActors(names),
  actorIndex: () => actorIndex(), findActor: name => findActor(name, true),
  // (made with the Project menu, further down: called through, since it is not made yet while this runs)
  showFileDialog: (mode, waitForSave) => showFileDialog(mode, waitForSave),
  // (made with the Spawns and Landing zones views, further down: called through, since they are not made yet while
  // this runs)
  setZones: (next, words) => setZones(next, words), showSpawn: (actor, stream) => showSpawn(actor, stream),
  // (what the user's assets add: the open document's records as the Build reads them, those it carries for a map the
  // install lacks too, and its map (KB-194); and the asset view made further down)
  weightRecords: () => {
    if (builderMode) return { pieces: builderDocument().pieces };
    const { added, stage, starterSurface } = editState();
    return { added: [...added, ...(project?.carried?.added ?? [])], map: activeMapId, starterSurface, stage,
             source: project?.doc.source, blankBase: project?.doc.blankBase, schemaVersion: SCHEMA_VERSION };
  },
  openAsset: (id, kind) => kind === 'material' ? materialView.open(id) : assetView.open(id) });
// The game install and the editor's checks (setup.js): a first run asks for the install before anything else.
const setupDialog = createSetupDialog({
  els: { root: $('setupDialog'), form: $('setupForm'), title: $('setupTitle'), intro: $('setupIntro'), found: $('setupFound'),
         folder: $('setupFolder'), browse: $('setupBrowse'), ok: $('setupOk'), close: $('setupClose'), checks: $('setupChecks'),
         message: $('setupMessage'), version: $('setupVersion') },
  // the server lists the new install's maps: open the page afresh on them
  onChosen: () => setTimeout(() => location.reload(), 600) });
const fileDialog = createProjectDialog({
  els: { root: $('fileDialog'), form: $('fileForm'), title: $('fileTitle'), folder: $('fileFolder'), head: $('fileHead'),
         destination: $('fileDestination'), newFolder: $('fileNewFolder'), folderWarning: $('fileFolderWarning'), path: $('filePath'),
         list: $('fileList'), show: $('fileShow'), name: $('fileName'), ok: $('fileOk'), cancel: $('fileCancel'),
         close: $('fileClose'), confirm: $('fileConfirm'), message: $('fileMessage'), output: $('fileOutput') },
  api: projectApi, mapLabel, onLoad: loadProject,
  onSave: ({ name, target, output, location }) => saveProject({ location,
    ...(!target ? { name, output } : target.id === project?.doc.id ? { rename: name } : { name, replace: target }) }),
});
// The build queue (build_queue.js, tools/viewer/buildqueue.py): one controller for the page asks the server about it,
// for the project manager and for the chip in the top bar, which says where the queue is (and its results, until
// Clear or the next Build) and opens the manager. A row of the open project's that starts or ends refreshes its
// build state (its package), even when the server has gone on to the next row. (The chip and that row:
// build_play.js's renderQueueChip and followQueueForProject.)
const queueCall = (method, url, body) => call(method, url, body, { init: { cache: 'no-store' } });
const buildQueue = createQueueController({
  get: () => queueCall('GET', '/manager/queue.json'),
  post: (action, body) => queueCall('POST', action === 'add' ? '/manager/queue' : `/manager/queue/${action}`, body),
  onChange: (state, info) => { renderQueueChip(state, info); projectManager?.queueChanged(state, info); followQueueForProject(state, info); },
});
$('queueChip').onclick = () => showProjectManager();
window.addEventListener('focus', () => buildQueue.refresh());
// The project manager (manager.js): every project and its last build, to install or zip several at once, or to build.
const projectManager = createProjectManager({
  els: { root: $('managerDialog'), form: $('managerForm'), close: $('managerClose'), search: $('managerSearch'), show: $('managerShow'),
         newFolder: $('managerNewFolder'), move: $('managerMove'), folderWarning: $('managerFolderWarning'),
         sort: $('managerSort'), all: $('managerAll'), shownLabel: $('managerShown'), list: $('managerList'), count: $('managerCount'),
         pickNone: $('managerPickNone'), allModes: $('managerAllModes'), picked: $('managerPicked'), message: $('managerMessage'),
         pack: $('managerPack'), projectFiles: $('managerProjectFiles'), packChoice: $('managerPackChoice'), packName: $('managerPackName'),
         packNameRow: $('managerPackNameRow'), packAuthor: $('managerPackAuthor'), packInfo: $('managerPackInfo'), packForget: $('managerPackForget'), install: $('managerInstall'), where: $('managerWhere'), build: $('managerBuild'),
         paint256: $('managerPaint256'),
         queueBox: $('managerQueue'), queueTitle: $('managerQueueTitle'), queueClock: $('managerQueueClock'),
         queueStep: $('managerQueueStep'), queueStage: $('managerQueueStage'), queueBar: $('managerQueueBar'),
         queueNote: $('managerQueueNote'), queueFailures: $('managerQueueFailures'), queueLive: $('managerQueueLive'),
         queueStop: $('managerQueueStop'), queueResume: $('managerQueueResume'), queueClear: $('managerQueueClear'),
         queueReset: $('managerQueueReset') },
  mapLabel, onOpen: loadProject, onChanged: () => refreshInstalls(),
  reveal: path => projectApi.reveal(path),
  queue: buildQueue, ensureSaved: ensureSavedFor,
});
buildQueue.start();
// The Game maps window (gamemaps.js): what the game install's map records are now, and undoing the editor's changes.
const gameMaps = createGameMaps({
  els: { root: $('gameMapsDialog'), form: $('gameMapsForm'), close: $('gameMapsClose'), search: $('gameMapsSearch'), show: $('gameMapsShow'),
         group: $('gameMapsGroup'), column: $('gameMapsCol'), list: $('gameMapsList'), count: $('gameMapsCount'), offShown: $('gameMapsOff'), onShown: $('gameMapsOn'),
         message: $('gameMapsMessage'), undoAll: $('gameMapsUndoAll'), done: $('gameMapsDone'), where: $('gameMapsWhere') },
  onChanged: () => refreshInstalls(),
});
// The Cache everything window (precache.js): every piece of the game's maps, and every map, read ahead of use, and
// every look's and piece's picture drawn (precache_pictures.js, made further down).
const precache = createPrecache({
  els: { root: $('cacheModal'), close: $('cacheClose'), pieces: $('cachePieces'), maps: $('cacheMaps'), pictures: $('cachePictures'),
         piecesNote: $('cachePiecesNote'), mapsNote: $('cacheMapsNote'), picturesNote: $('cachePicturesNote'), space: $('cacheSpace'),
         bar: $('cacheBar'), barText: $('cacheBarText'), drawBar: $('cacheDrawBar'), drawText: $('cacheDrawText'),
         failures: $('cacheFailures'), status: $('cacheStatus'), cancel: $('cacheCancel'), done: $('cacheDone'), start: $('cacheStart') },
  pictures: () => precachePictures,
  onMapsDone: () => refreshMapList(),
});
// The Project menu (project_menu.js): drawn afresh as it opens, the recent projects kept in the browser, and the
// windows its items open (the file dialog, the project manager, Game maps, Cache everything); made after those
// windows, which it is given (nothing of it runs as the page loads).
const { renderProjectMenu, showFileDialog, showGameMaps, showPrecache, showProjectManager,
        touchRecent } = createProjectMenu({
  $, dirty, fileDialog, gameMaps, loadProject, mapLabel, precache, projectManager, renderPlayItems, showPop,
  showPrefabDialog,
  // (made with the clipboard, further down: called through, since it is not made yet while this runs)
  stopPlacing: () => stopPlacing() });

// (the last pointer position over the view, for paste, pointer: editor_state.js)
// The building floors a piece is listed on (floor_listings.js): the project's buildings' and the map's own,
// as the Build lists them, and the key of the pieces' edits.
const { editedKey, listingsNow, projectListings } = createFloorListings({
  boxOf, movedBox, originalOf, vertexBox,
  // (made further down: called through, since they are not made yet while this runs)
  allBuildings: () => allBuildings(), mapEdits: () => mapEdits(), mapIdOf: b => mapIdOf(b) });
// The Map grid's handles (map_grid.js, made just below) take the press first.
renderer.domElement.addEventListener('pointerdown', e => {
  if (!startGridDrag(e)) return;
  clearPointerStart(); e.stopImmediatePropagation(); e.preventDefault();
}, { capture: true });
renderer.domElement.addEventListener('pointermove', e => {
  if (gridDrag && e.pointerId === gridDrag.pointerId) { moveGridDrag(e); e.stopImmediatePropagation(); return; }
  if (gridTool && !e.buttons) renderer.domElement.style.cursor = gridHit(e.clientX, e.clientY) !== null ? 'grab' : '';
}, { capture: true });
renderer.domElement.addEventListener('pointerup', e => {
  if (!gridDrag || e.pointerId !== gridDrag.pointerId) return;
  e.stopImmediatePropagation(); endGridDrag(true);
}, { capture: true });
renderer.domElement.addEventListener('pointercancel', () => endGridDrag(false));
// The play area, the map's size as the project sets it and the rail's Map grid (map_grid.js): the play area
// drawn, the grid of a size drawn with its new area, and the Map grid's handles, drags and panel (its pointer
// listeners just above call the drags).
const { drawPlayArea, endGridDrag, gridHandleAt, gridHandles, gridHit, moveGridDrag, ownSize, playArea, setGridTool,
        setPlayArea, setStage, startGridDrag, storeysNow } = createMapGrid({
  $, alongLine, boxOf, controls, flashHint, gizmo, projectChanged, rayAt, renderer, showPop, world,
  // (made further down: called through, since they are not made yet while this runs)
  groundWords: levels => groundWords(levels), isMadeSlab: o => isMadeSlab(o),
  refreshGroundGrid: force => refreshGroundGrid(force), sizeNotes: (dims, zoneList) => sizeNotes(dims, zoneList),
  slabStepsOf: (root, z0, z1) => slabStepsOf(root, z0, z1) });

// The render chain and Build light register here, after the grid and before Clear map takes grabView.
// Effects and the sun controls are constructed later.
// (the asset view's stage light, once it is made: its own atmosphere, none, in place of the map's: asset_stage_light.js)
let assetAtmosphere = () => undefined;
const { drawFrame, gameLook, grabView, hasExtension, loadBaked, postHooks, refreshBaked, startBaked, showBuildLight, updateFog,
        updateSunShadows, viewAtmosphere, warmLook } = createGameLook({
  $, assetUrl, camera, content, controls, editState, hemisphere, modelLight, reachedPieces, relitPieces, renderer, restoreOriginals,
  sun, world, likenessLayer: () => likenessLayer, viewSun: () => viewSun(), atmosphereFor: () => assetAtmosphere() });

// Clear map, the missions, the ground grid and the map picture (clear_map.js): the landing zones as the project
// has them and the landing's pieces, the ground's height, the Clear map window and the clear, the Missions
// panel and the header's Mission picker, the Map picture dialog, and the ground grid.
const { chooseMission, clearMap, clearParts, clearPlan, floorStays, groundGrid, groundHeight, groundWords, headerMission,
        headerMissions, isLanding, mapPicture, missionName, missionsPanel, outsideBox, pointOutside,
        readLandingLines, refreshGroundGrid, showClearMap, showMissions, sizeNotes, startMissionPicker,
        zonesNow } = createClearMap({
  $, addLightRoots, addRoots, banner, cloneGroups, editedKey, flashHint, gizmo, grabView, lightViewOnly, ownSize, sourceBounds,
  projectChanged, projectsAvailable, refreshInstalls, removeLightRoots, removeRoots, sceneChanged, setStage, showPop,
  world,
  // (made further down: called through, since they are not made yet while this runs)
  allBuildings: () => allBuildings(), clearedChanged: () => clearedChanged(),
  addEffectRoots: list => addEffectRoots(list), removeEffectRoots: list => removeEffectRoots(list),
  explicitZones: () => explicitZones(), liveVolumes: () => liveVolumes(),
  missionFloorLost: o => missionFloorLost(o), missionReached: o => missionReached(o),
  setMissionMoves: next => setMissionMoves(next),
  spawnFamilyBuilds: () => spawnFamilyBuilds(), spawnsAvailable: () => spawnsAvailable(),
  zoneSoldiers: (z, st) => zoneSoldiers(z, st), zoneState: () => zoneState() });
// The time of day in the view (sun_wiring.js; game-likeness plan, T-S1): the project's sun as the view draws it (its sky
// dome too, T-S6), the one place it changes, the sun or moon's marker (its pointer listeners with the lights' handles; its Escape listener added
// here); made before the Map settings window, which is given its functions, once the gizmo and the handles are made.
const { beginSunEdit, commitSun, endSunDrag, endSunEdit, hoverSun, loadCurve, moveSunDrag, previewSun, previewSunRecord,
        setSunWindow, startSun, startSunDrag, stepSun, sunCurve, sunDrag, sunOwn, sunShown, sunState, viewSun } = createSunWiring({
  $, buildRoot, camera, gizmo, libraryTemplate, projector, renderer, restingHint, sun, touchShadows, world,
  // (made below: called through)
  cutaway: () => cutaway(), sunChanged: () => sunChanged() });
// Map settings (map_settings.js): the window of what the map has everywhere and at no place, its time of day, its fog
// and colour and its background sound chosen, played here and set louder or softer; made after Clear map, beside the
// Map menu's other windows, once the gizmo (its undo steps) is made.
const { mapSettingsState, showMapSettings, startMapSettings, sunChanged } = createMapSettings({
  $, camera, gizmo, projectsAvailable, showPop, zonesNow,
  sun: { beginSunEdit, commitSun, endSunEdit, loadCurve, previewSun, previewSunRecord, setSunWindow, sunCurve, sunOwn, sunShown } });

// The landing zones' layer, shown as the Normal button's Landing zones switch says, in the Landing zones view and in
// the Spawns view (zones_wiring.js showLandingLayer: made below, as the Spawns view's switch, made just below, asks).
const LANDING_SHOWN = 'workshop.landingZones';
const landingLayer = new THREE.Group(); world.add(landingLayer);
// The Spawns view and the mission moves (spawns_wiring.js): the markers, the view (and the EXALT view, its other
// mode), the picked ones' panel and gizmo, the project's moves and edits of spawn points and mission objects, and the
// spawn rule.
const { arrayTemplate, boxEdit, boxEdited, capturePointAt, deletedMoves, exaltModelAt, exaltPickedRoots, markerAt, modelShown, editLevel,
        pickSpawns, placeClips, placedLevel, placeHit, sequenceNow, shownSpawns, spawnDeletable, spawnDonor, spawnFacing, stateKeyOf, togglePick,
        unmirroredWhy,
        spawnClip, baseSpawnOf, bombHelperFix, copySpawn, deleteSpawn, editBaseSpawn, editedCopies,
        editedSpawns, editSpawnCopy, loadSpawnRules, missionFloorLost, missionGizmo, missionGizmoWanted, missionKey,
        missionOverrides, missionProxy, missionReached, moveMissionGroup, NORMAL_SPAWNS, pickSpawnBox, pickSpawnMarker,
        spawnBoxesAt, spawnMarkersAt, placeMissionGizmo, placeSpawn, refreshSpawnMarkers, resetBaseSpawn, scaleSpawnMarkers, setMissionMoves,
        setNormalSpawns, setPickedSpawn, setSpawnRule, setSpawnsShown, showSpawn, spawnAddEntries, spawnAt, spawnBoxNow,
        spawnClick, spawnCopyRecords, spawnDeleted, spawnEntry, spawnFamilyBuilds, spawnLayer, spawnMovable,
        spawnPanel, spawnsAvailable, spawnsShown, startSpawnPlacing, stopSpawnPlacing, streamObjects, syncSpawnFilters,
        syncSpawnRule, TURNED_KINDS, mirrorSpawn } = createSpawnsWiring({
  $, boxEdgeAt, buildRoot, camera, controls, cutaway: () => cutaway(), flashHint, floorStays, gizmo, groundHeight, headerMission, headerMissions,
  movedMatrix, pick, projectsAvailable, rayAt, renderer, restingHint, setLightsShown, tileCorner, world,
  // (made further down: called through, since they are not made yet while this runs)
  select: (id, add, keep) => select(id, add, keep), lightButton: () => lightButton(),
  groundAt: (x, y, fromZ) => groundAt(x, y, fromZ),
  numberField: (parent, label, value, options) => numberField(parent, label, value, options),
  pickZone: id => pickZone(id), setEffectsShown: on => setEffectsShown(on), setVolumesShown: on => setVolumesShown(on),
  setZonesShown: on => setZonesShown(on), showLandingLayer: () => showLandingLayer(), stopPickBox: () => stopPickBox(),
  zoneHit: (clientX, clientY) => zoneHit(clientX, clientY), zoneState: () => zoneState(),
  // (the selection's and the EXALT view's, made just below: called through)
  copyPicks: delta => copyPicks(delta), mirrorPicks: (axis, copy) => mirrorPicks(axis, copy), picksClip: () => picksClip(),
  picksPanel: () => picksPanel(), exaltSection: (e, line) => exaltSection(e, line), markersDrawn: () => markersDrawn(),
  exaltHidden: e => exaltHidden(e), exaltPlace: (placing, clientX, clientY) => exaltPlace(placing, clientX, clientY),
  pointColours: e => pointColours(e) });
// Several markers picked in the Spawns and EXALT views (spawn_selection.js; the EXALT missions plan, D-1): their clip,
// copies, delete, turns, Mirror, box select's take and their panel; right after the Spawns view, whose functions it is
// given (nothing of it runs as the page loads).
const { boxCandidates: spawnBoxCandidates, copyPicks, deletePicks, mirrorPicks, picksClip, picksPanel, takeBox: takeSpawnBox,
        turnPicks } = createSpawnSelection({
  $, deletedMoves, editedCopies, editedSpawns, flashHint, gizmo, markerAt, pickSpawns, placeClips, projectsAvailable, setMissionMoves,
  shownSpawns, spawnClip, spawnDeleted, spawnEntry, spawnFacing, spawnMovable, stateKeyOf, TURNED_KINDS, unmirroredWhy });
// The EXALT cleanup (exalt_cleanup_wiring.js): the EXALT view's cleanup settings, what its missions take out drawn as
// gone, and the piece panel's In EXALT missions row (registered with the hub's select-sections run). Before the
// EXALT view, the Effects view and the cutaway, which are given its functions; as the page loads it only registers that
// row, which the hub calls in its run's order.
const { cleanupFlyout, cleanupGhostly, cleanupHidden } = createCleanupWiring({ $, actorPose, flashHint, gizmo, headerMission, headerMissions,
                                                              isLanding, pointOutside, sceneChanged });
// The EXALT view (exalt_wiring.js; the EXALT missions plan and its stages plan): its switch and row, its list (what
// the mission needs and its reinforcements' stages), the list's place modes, an added mission's parts drawn once
// placed, a point's stage colours, its parts' panel sections and a hold area's floor tiles; after the Spawns view and
// the selection, whose functions it is given (its hold tiles' layer is made as the page loads, after the spawn markers').
const { exaltHidden, exaltOn, exaltPlace, exaltSection, exaltServed, holdBoxWords, holdTilesOf, listNow: exaltListNow, markersDrawn,
        pickWaveSet, pointColours, setExaltShown, startExaltPlacing, syncExaltRow } = createExaltWiring({
  $, cleanupFlyout, refreshSpawnMarkers, arrayTemplate, copySpawn, deleteSpawn, editLevel, flashHint, gizmo, headerMissions, pickSpawns, placedLevel, placeHit,
  currentFloors: () => currentFloors(), spawnPanel,
  placeMissionGizmo, projectsAvailable, renderer, restingHint, sequenceNow, setMissionMoves, setPickedSpawn, setSpawnsShown, shownSpawns,
  spawnAt, spawnBoxNow, spawnDeleted, spawnDonor, spawnEntry, startSpawnPlacing, stopSpawnPlacing, streamObjects, world,
  // (made further down: called through)
  groundAt: (x, y, fromZ) => groundAt(x, y, fromZ),
  lightButton: () => lightButton(), numberField: (parent, label, value, options) => numberField(parent, label, value, options),
  setZonesShown: on => setZonesShown(on), placeLevelLanding: level => placeLevelLanding(level), pickZone: id => pickZone(id),
  zoneState: () => zoneState() });

// The Effects view (effects_wiring.js): the map's effects, sounds and lens flares as roots, the view, the likeness,
// the panel with the Wave preview and the values, and the project's records of effects and sounds.
const { addedEffect, addedEffectOf, addEffectRoots, applyEffectRecord, buildEffects, clearEffectEdits, drawEffectShape,
        drawLikenessPane, effectAt, effectEdited, effectsAt, effectFollows, effectLayer, effectNow, effectPicture,
        effectShapes, effectSource, effectsShown, effectState, effectTip, effectValuesEditable, effectViewOnly,
        frameEffect, ghostLikeness, ghostLikenesses, hoverLikeness, likenesses, likenessLayer, likenessPane,
        numberField, pickEffect, pickEffectAt, playWave, refreshEffects, removeEffectRoots,
        setEffectsShown, setEffectStays, setEffectValues, setLikeness, setNormalEffects, stepGhostLikenesses,
        stepLikenesses, stopWave } = createEffectsWiring({
  $, cleanupGhostly, cleanupHidden, actorPose, assetUrl, baseMatrix, camera, controls, effectTemplate, flashHint, gizmo, gltfLoader, isForeignTarget,
  ownerRoot, pointOutside, renderer, sceneChanged, setLightsShown, setPickedSpawn, setSpawnsShown, texture, track,
  viewport, world,
  // (made further down: called through, since they are not made yet while this runs)
  select: (id, add, keep) => select(id, add, keep), lightButton: () => lightButton(), allBuildings: () => allBuildings(),
  carried: (point, from, to) => carried(point, from, to), setVolumesShown: on => setVolumesShown(on),
  setZonesShown: on => setZonesShown(on), stopPickBox: () => stopPickBox(), zoneState: () => zoneState(),
  skyrangerShifts: () => skyHooks.actorShifts?.() });
// (the Skyranger's hooks the zones' wiring calls: skyranger_wiring.js fills them once it is made, below)
const skyHooks = {};
// The Landing zones view (zones_wiring.js): the zones drawn, the view, a zone picked with its gizmo and panel, the
// zones changed and added, and what follows a change of the cleared mark.
const { zoneClip, carried, clearedChanged, copyZone, deleteZone, explicitZones, movedLandingActors, pickZone,
        placeLevelLanding, placeZone, placeZoneGizmo, refreshLandingZones, setNormalZones, setZones, setZonesShown, showLandingLayer,
        startZonePlacing, stopZonePlacing, turnZone, mirrorZone, zoneEntries, zoneFootprint, zoneGizmo, zoneGizmoHelper,
        zoneGizmoWanted, zoneHit, zoneProxy, zonesAt, zonesPickedHere, zoneSoldiers, zoneState } = createZonesWiring({
  $, banner, camera, controls, editChanged, flashHint, floorStays, gizmo, groundHeight, headerMission, headerMissions,
  isLanding, landHere, LANDING_SHOWN, landingLayer, ownSize, projectChanged, rayAt, renderer, restingHint,
  setEffectsShown, setLightsShown, setPickedSpawn, setSpawnsShown, sourceBounds, world, zonesNow, sky: skyHooks,
  // (made further down: called through, since they are not made yet while this runs)
  select: (id, add, keep) => select(id, add, keep), lightButton: () => lightButton(),
  setVolumesShown: on => setVolumesShown(on), stopPickBox: () => stopPickBox(), copyThing: cut => copyThing(cut) });
// The map's one Skyranger (skyranger_wiring.js; the Skyranger place plan, stage 1): drawn on the landing zones' layer,
// picked there as a zone is, moved and turned by its gizmo, its panel; the zones' wiring calls it through skyHooks.
const { hiddenActors: skyrangerHidden, placeNow: skyrangerPlaceNow, skyrangerGizmo, skyrangerGizmoWanted,
        skyrangerProxy, view: skyrangerView, flights: skyrangerFlights, zoneFlightOf: skyrangerZoneFlight,
        zoneShip: skyrangerZoneShip } = Object.assign(skyHooks, (() => {
  const w = createSkyrangerWiring({ $, camera, controls, editChanged, flashHint, floorStays, frame: root => frame(root), gizmo, isLanding, landingLayer,
                                    projectChanged, redraw: () => refreshLandingZones(), renderer, sourceBounds, world, zonesNow });
  return { ...w, why: w.skyrangerWhy };
})());
// The Buildings view and box select (buildings_wiring.js): the project's buildings as boxes and the map's own, the
// view, its handles, drags and panel, the Normal button's Floor boxes, and box select.
const { addVolumes, allBuildings, buildingsFromVolumes, copyVolumes, deleteVolumes, drawCursorRings, endPickDrag,
        endVolumeDrag, FACES, handlePoint, hoverVolumeHandle, liveVolumes, makeVolume, mapEdits, mapIdOf,
        mapRestoreChange, movePickDrag, moveVolumeDrag, newBuilding, newBuildingId, ownVolumeLayer, pasteVolumes,
        PICK_SLACK, boxEdgesAt, pickBoxEdge, pickMoveNear, pickMovePoint, pickOwn, pickVolumeEdge, recordVolumes, refreshPickBox,
        refreshVolumes, restoreMapBuildings, savedBuildings, setBoxesShown, setBuildings, setOwnPicked, setPickTool,
        setVolumeBox, setVolumesShown, setVolumeTool, spawnVolumeHandle, startPickDrag, startVolumeDrag, stopPickBox,
        takePickBox, updateVolumeHandles, volumeBox, volumeClick, volumeCopy, volumeHandleNear, volumeHint, volumesAt,
        volumePanel } = createBuildingsWiring({
  $, boxEdit, boxEdited, boxOf, builderBounds, camera, capturePointAt, chosenStorey, editChanged, editedKey, effectsShown, effectViewOnly,
  flashHint, gizmo, holdBoxWords, lightViewOnly, missionGizmo, pick, projectListings, pickZone, projector, boxEdgeAt, rayAt,
  renderer, restingHint, setEffectsShown, setZonesShown, showPop, spawnBoxCandidates, spawnBoxNow, spawnEntry, spawnMovable,
  spawnsShown, storeysNow, takeSpawnBox, volumeLayer, world,
  // (made with the selection and the views' switching, just below: called through, since they are not made yet while
  // this runs)
  select: (id, add, keep) => select(id, add, keep), syncLights: () => syncLights(),
  // (made with Select all of a kind and the clipboard, below: called through, since they are not made yet while this
  // runs)
  copySelection: cut => copySelection(cut), kindButton: () => kindButton(),
  // (made with Delete and Reset, below: called through, since it is not made yet while this runs)
  deleteSelection: quiet => deleteSelection(quiet),
  // (made with the cutaway, below: called through, since it is not made yet while this runs)
  floorOptions: () => floorOptions() });
// The selection (selection.js): select and the piece panel it fills, a cover piece's too, the selected piece's marks
// (its highlight, its ladder's ends, its grid chip), and the selection's pieces that can be copied, lined up or
// grouped; after the Buildings view, the last factory whose functions it calls (nothing of it runs as the page loads).
const { actorIndex, findActor, renderActorSearch, copyable, copyablePieces, currentFloors, gridNow, groupables, ladderNow, refreshHighlight, select, selectActors,
        selectedBoxes, selectStepped } = createSelection({
  $, actorPose, allBuildings, AREA_SHOWN, areaOwner, boxOf, editChanged, effectViewOnly, flagContract, flagView,
  flashHint, foreignCost, foreignNote, gizmo, gridOrigin, groupChip, highlight, isLanding, ladderMarks, lightViewOnly,
  listingsNow, missionName, modelDeck: root => modelDeck(root), ownSize, pickEffect, pickZone, recipeOf, setEffectsShown, setLightsShown, setPickedSpawn,
  setVolumesShown, setZonesShown, showPop, tileCorner,
  // (the Diagonal cover view and the Patches view are made after the views: called through)
  setDiagonalShown: on => setDiagonalShown(on), patchesAside: id => patchesAside(id), tacticalAside: id => { if (id) tactical.toggle(false); },
  // (made with the camera, further down: called through, since it is not made yet while this runs)
  frame: root => frame(root) });
// Switching the views (views.js): the normal view, whether lights are drawn and what stays selected after a view or a
// switch changed, and the views' buttons; after the selection, the last factory whose functions it calls (nothing of
// it runs as the page loads), so the five views made before it are given its functions as functions that call them.
const { lightButton, rememberNormalSwitches, setNormalView, syncLights, viewByKey } = createViews({
  $, exaltServed, gizmo, pickZone, refreshLightShapes, refreshLightVisibility, refreshPickBox, refreshVolumes, select,
  setEffectsShown, setExaltShown, setLightsShown, setSpawnsShown, setVolumesShown, setZonesShown, spawnLayer, spawnPanel, spawnsShown,
  zonesPickedHere, setDiagonalShown: on => setDiagonalShown(on), patchesServed: () => patchesServed(),
  setPatchesShown: on => setPatchesShown(on), setTacticalShown: on => tactical.toggle(on), setCollisionShown: on => assetView.setCollision(on),
  setTilesShown: on => assetView.setTiles(on), setLightmapShown: on => assetView.setLightmap(on),
  setWreckShown: on => assetView.setWreck(on), wreckServed: () => assetView.wreckServed() });
// The Diagonal cover view (diagonal_wiring.js): the marks drawn, picked, switched, turned, moved with its gizmo and
// deleted, the Add panel's Diagonal cover entry and its placing, its panel; after
// the views, whose switches it calls.
const { deletePicked, markClip, diagonalClick, diagonalEntries, diagonalGizmo, diagonalKey, drawDiagonal, hoverDiagonal,
        diagonalWarnings, mirrorPicked, pickedMarks, pickMarks, setDiagonalShown, startDiagonalPlacing, stopDiagonalPlacing } = createDiagonalWiring({
  $, camera, controls, flashHint, gizmo, groundAt: (x, y, fromZ) => groundAt(x, y, fromZ), lightButton, pickables, projector,
  projectsAvailable, rayAt, renderer, restingHint: () => restingHint(), select, setEffectsShown,
  setLightsShown, setSpawnsShown, setVolumesShown, setZonesShown, stopPickBox, world });
// The Patches view (patches_wiring.js; the patch levels plan, Parts C and D): the Long War levels the header's mission
// streams, its list with each level's tick, a level isolated, its parts picked, moved and deleted, its areas' gizmo and
// reach handle, a change's targets outlined, its panel and the piece panel's Long War patch section; after the views and
// the Diagonal cover view, whose switches it calls.
const { areaNameOf, chooseArea, partEditable, patchClick, patchDelete, patchesAside, patchesServed, patchesState, patchFill, patchKey, patchLook,
        patchMirror, patchPartsAt, pickArea, pickChange, pickLevel, setPatchesShown, updatePatchHandle } = createPatchesWiring({
  $, alongLine, boxEdgeAt, camera, clearedChanged, controls, editedKey, flashHint, gizmo, headerMission, headerMissions, lightButton, pickAll,
  projector, rayAt, renderer, restingHint: () => restingHint(), sceneChanged, select, setDiagonalShown, setEffectsShown, setExaltShown,
  setLightsShown, setSpawnsShown, setVolumesShown, setZonesShown, showLandingLayer, sourceBounds, stopPickBox, world,
  // (made further down: called through)
  cutaway: () => cutaway() });
// Select all of a kind (select_kind.js): every drawn piece or effect of a picked one's kind, the button and the
// selection made; after the Buildings view, whose box select's slack it reads.
const { kindButton, selectKind } = createSelectKind({
  $, boxOf, effectsShown, effectViewOnly, flagKey, flashHint, gizmo, PICK_SLACK, select, stopPickBox });
// Cover blocks, invisible floors and invisible ladders (cover_wiring.js): a cover piece's recipe, template and the Add
// panel's Invisible kind, the ground under an invisible floor, the piece panel's cover section, and the handles on a
// picked cover piece and their drags; an invisible ladder's template, its section and its top handle (after the
// selection, whose ladder ends its section reads).
const { askLineCollision, collisionMesh, commitCover, coverEntries, coverFacesNow, coverHandleNear, coverHandlePoint,
        coverOf, coverPanel, coverRecipe, coverVersion, endCoverDrag, fitFloor, groundAt, modelDeck,
        handleCover, hoverCoverHandle, ladderOf, moveCoverDrag, placedFloorTop, setCover, setLadder, startCoverDrag,
        updateCoverHandles } = createCoverWiring({
  $, alongLine, camera, editChanged, gizmo, gridOrigin, HANDLE_PICK, ladderNow, materialCache, pickables, projector, renderer,
  restingHint, sceneChanged, select, showPop, track, volumeHint, world, solidsOf: mesh => models.solidsOf(mesh) });
// Copy, paste and placing (clipboard.js): a clip of the selection, a paste, the preview placed with a click,
// the Add panel shown and an entry of it placed, and a copy dragged off with Shift; after the cover blocks,
// whose floor's clearance it reads, and the Buildings view, whose own buildings' layer it reads.
const { addLarge, announceCarried, boxMatrix, carryCopy, chooseEntry, chooseLibraryEntry, copyThing, copyDragBegin, copyDragEnd, copySelection, dropTarget, entryParts,
        groupTree, LIBRARY_SCOPES, linkOf, mapChain, matrixBox, moveGhost, paste, pasteSnapshot,
        pieceRecipes, placeAt, placeMove, previewGroup, setAddLarge, setLibraryScope, showPieces, snapshot, startPlacing,
        stopPlacing } = createClipboard({
  $, actorPose, addedEffect, addedLight, addedObject, addEffectRoots, addLightRoots, addRoots, askLineCollision,
  assemblyOf, banner, boundsOf, buildRoots, busy, BUSY_PIECES, busyStart, cloneGroup, cloneGroups,
  copyVolumes, coverEntries, effectFollows, effectTemplate, effectViewOnly, flashHint, floorSupportOf,
  ghostEdges, ghostLikeness, ghostLine, gizmo, gridOrigin, groundHeight, groupChain, hoverLikeness,
  isForeignTarget, libraryTemplate, lightClip, lightEntries, lightViewOnly, loaded, madeShape, recipeLight,
  makeVolume, materialCache, materialKey, memberOf, memberRecord, newBuildingId, nextFrame, ownerRoot, ownVolumeLayer,
  partsOf, pasteVolumes, pick, placedFloorTop, prefabClip, prefabPlacementProblem, prefabRecords, rayAt, removeEffectRoots, removeLightRoots,
  removeRoots, restingHint, sceneChanged, selectionWords, setLightsShown, setNormalLights, setVolumeBox,
  spawnAddEntries, spawnsAvailable, startSpawnPlacing, startZonePlacing, stopSpawnPlacing, stopZonePlacing, unscaled,
  volumeBox, volumeCopy, world, zoneEntries, diagonalEntries, startDiagonalPlacing, stopDiagonalPlacing, zoneClip, spawnClip, markClip,
  deleteZone, deleteSpawn, deletePicked, deletePicks,
  // (made further down: called through, since they are not made yet while this runs)
  deleteSelection: quiet => deleteSelection(quiet), stopWallDrawing: () => stopWallDrawing() });
// The pictures of the user's materials (material_cards.js): the Assets side's Materials cards and the picker's Mine cards.
const materialCards = createMaterialCards({ material, materialCache, materialKey, track });
// The asset view (asset_view.js): a model of the user's open as a document over the map or prefab, which stays as it
// is, with its selection and camera, until it is closed; after the clipboard, whose drawn copy and placing it uses.
const assetView = createAssetView({
  $, alongLine, banner, camera, content, controls, flashHint, gizmo, hasExtension, hemisphere, models, previewGroup, programFrame, projector,
  renderer, restingHint, select, setLibraryScope, showPieces, sun, viewport, world, importer: () => assetImport, ghostLikeness,
  // (a model's card picture for the Breaking section's pop-over: the Models tab's, made further down)
  pictureOf: m => modelsTab.pictureOf(m),
  // (the map's lights, sun and fog set again as its look has them: the asset view's stage light leaves them on Close)
  relight: () => { applyLighting(); updateFog(); },
  mapName: () => (builderMode ? builder.doc?.name ?? 'the prefab' : mapLabel(activeMapId) || 'the map'),
  projectId: () => project?.doc.id ?? null,
  restoreSelection: picks => { gizmo.setSelection(picks.ids, picks.active, picks.loose); select(picks.active, false, true); },
  onSaved: id => { assetWindow.changed(id); modelsTab?.refresh(); },
  // (a slot bound to one of the user's materials from pictures: its sample in the picker, its page material drawn)
  slotMaterials: { material, materialCache, materialKey, track, prepare: materialCards.prepare },
  // (made further down: called through, since they are not made yet while this runs)
  lightButton: () => lightButton(), showPop: id => showPop(id) });
assetAtmosphere = () => assetView.atmosphere();
// A material from pictures saved (the material view), or deleted or restored from its card on the Assets side: its
// card's sample, the zone rows' offers, the made pieces naming it, the models bound to it and the looks naming it drawn
// and listed as it is now (a gone one's pieces in their look's own and slots in their file's own, as the document opened
// again draws them; the made wiring modules below, called through).
function materialChanged(id) {
  materialCards.changed(id); zoneRows.forgetOffers(); zones.materialSaved(id);
  void models.materialSaved(id); modelsTab?.refresh(); savedLooks.materialSaved();
}
// The material view (material_view.js, stage L4b): a material made from the user's pictures open in the asset view's
// frame; pictures dropped on the view, the Assets side or its Import… open it as a draft.
const materialView = createMaterialView({
  $, banner, camera, controls, flashHint, mapName: () => (builderMode ? builder.doc?.name ?? 'the prefab' : mapLabel(activeMapId) || 'the map'),
  material, materialCache, materialKey, projector, renderer, track, viewport, frame: assetView.frame, importer: () => assetImport,
  closeModel: () => assetView.close(), onSaved: id => { materialChanged(id); assetWindow.changed(id); },
  // (made further down: called through, since they are not made yet while this runs)
  lightButton: () => lightButton(), showPop: id => showPop(id) });
// The made pieces (made_handles.js and the four modules below, made in their code's order: ARCHITECTURE.md, "The
// page"). A made piece: what it is, its look's donor, its state and its changes (each one undo step), and its
// handles and drags; the modules below are given its functions.
const { applyWall, applyWallSoon, cancelPointDrag, changeWall, dropQueuedWall, endWallDrag, handleWall, hoverWallHandle,
        isMade, isMadeGround, isMadeSlab, isMadeWall, lookWall, madeRoot, madeWallRoot, moveWallDrag, placePointGizmo,
        pointGizmo, preparePaint, previewMade, releaseRockPoint, rockCorners, seedPointsOf, setWall, slabStepsOf, slabTilesOf, startWallDrag, updateWallHandles,
        wallHandleNear, wallHandlePoint, wallHandlesNow, wallLookOf, wallPiecesWords, wallState, wallTemplate } = createMadeHandles({
  actorPose, alongLine, assetUrl, camera, controls, drawLook, editChanged, flashHint, gizmo, gltfLoader, HANDLE_PICK,
  libraryTemplate, material, materialCache, materialKey, preparePaintMaterials, releasePaintMaterials, movedMatrix, partsOf, pickables, projector, rayAt, refreshHighlight, renderer, restingHint,
  sceneChanged, select, showPop, track, volumeHint, world,
  // (made further down: called through, since they are not made yet while this runs)
  groundPanel: root => groundPanel(root), painting: root => paint.active(root), refreshMadePanel: root => refreshMadePanel(root),
  slabPanel: root => slabPanel(root), startWallDraw: e => startWallDraw(e),
  wallPanel: root => wallPanel(root), zoneAnswer: g => zones.zoneAnswer(g) });
// The game materials made pieces name on their zones (made_zone_wiring.js): asked of the server as they are drawn.
const zones = createZoneWiring({ applyWall: (root, state) => applyWall(root, state), wallState: root => wallState(root),
                                 madeShape, material, materialCache, materialKey, track });
// The made pieces' looks (made_looks_wiring.js): the look each tool draws in, the look picker's samples and choice,
// the eyedropper, a made piece's look changed and its Look row.
const { changeWallFaces, closeLookPicker, faceTemplate, loadFaceTemplates, lookPickAt, lookRow, lookTargets, matchFace, openLookPicker, prepareSample,
        samplePainter, setMadeLook, setWallFace, startLookPick, stopLookPick, storedLook, wantFaceTemplate } = createMadeLooksWiring({
  $, applyWall, assetUrl, boundsOf, camera, changeGroups, flashHint, gizmo, gltfLoader, isMadeGround, isMadeSlab, isMadeWall, isPlain,
  madeRequest, madeRoot, madeShape, material, materialCache, materialKey, memberOf, memberRecord, movedMatrix,
  pasteSnapshot, pick, plainLook, previewGroup, renderer, setWall, showPieces, stopPlacing, track, wallState, wallTemplate,
  // (made further down: called through, since they are not made yet while this runs)
  deleteNow: (quiet, only) => deleteNow(quiet, only),
  startWallDrawing: (look, options) => startWallDrawing(look, options), stopWallDrawing: () => stopWallDrawing(),
  // (a made wall's saved looks on the picker's Looks side: saved_look_wiring.js, made just below)
  savedSide: root => savedLooks.pickerSide(root) });
// A made piece's game materials by zone, picked (zone_rows_wiring.js): the panel's zone rows, the look picker's
// Materials side for a zone, Reset, the row picked and the eyedropper's material (I).
const zoneRows = createZoneRows({ $, changeWallFaces, flashHint, gizmo, lookTargets, madeRoot, material, materialCache, materialKey,
                                  mineSample: materialCards.prepare, openLookPicker, previewMade, select, setMadeLook, setWall, setWallFace, startLookPick, track,
                                  wallState, zones });
// Saved looks (saved_look_wiring.js, look_window.js; stage M6): a made wall's look kept as the user's own, its samples,
// the look given to walls in one undo step, the picker's Yours, and the Save as look window (its Wall section's Save as
// look…; the Assets side's Open shows one read-only).
const savedLooks = createSavedLooks({ faceTemplate, flashHint, lookTargets, prepareZones: entries => zones.prepareZones(entries),
                                      samplePainter, setMadeLook, wallTemplate });
const lookWindow = createLookWindow({ $, flashHint, pictureOf: (row, side) => savedLooks.pictureOf(row, side),
  settings: () => loadLooks('wall').then(l => [...new Set((l.looks ?? []).map(e => e.setting).filter(Boolean))]),
  onSaved: answer => { savedLooks.changed(); assetWindow.changed(answer.id); } });
$('wallLookSave').onclick = () => { const root = madeRoot(selected); if (root) void lookWindow.save(root); };
// The made pieces' drawing (made_drawing.js): the Build menu, and a wall, room, floor, roof or ground shape drawn.
const { BUILD_TOOLS, endWallDraw, moveWallDraw, startBuild, startWallDraw, startWallDrawing, stopWallDrawing, wallGhost,
        wallHint } = createMadeDrawing({
  $, addVolumes, askLineCollision, busyStart, camera, flashHint, gizmo, gridOrigin, groundAt, groundHeight, isMadeWall,
  lockAsGroup, lookWall, madeRequest, movedMatrix, newBuilding, pasteSnapshot, pick, plainLook, rayAt, renderer,
  restingHint, showPieces, stopPlacing, stopSpawnPlacing, stopZonePlacing, wallTemplate, world });
// A made piece's texture mapping (made_mapping_wiring.js): the Texture mapping fold of the Wall, Floor and Ground
// sections, the surface picked by a click or Tab while it is open, and that surface's handles in the view; made after
// the made pieces' handles and before their panel sections, which fill the fold (nothing of it runs as the page loads
// but its fold's and fields' handlers, on elements of its own).
const { endTextureDrag, hoverTextureHandle, moveTextureDrag, pickSurface, showFace, startTextureDrag, stepSurface,
        textureHandleNear, textureHandleScreens, texturePanel, textureSurfaceAt, updateTextureHandles } = createMadeMapping({
  $, applyWall, applyWallSoon, camera, changeWall, dropQueuedWall, editChanged, flashHint, gizmo, handleWall, pick,
  projector, rayAt, renderer, restingHint, setWall, showPop, volumeHint, wallState, world,
  wantZones: (g, fresh) => zones.wantZones(g, fresh) });
// The Mirror command (mirror.js, the size tool plan): what is picked reflected across the gizmo's pivot plane, one undo
// step; the Place fold's Mirror buttons and Alt+X, Alt+Y and Alt+Z start it (Shift: a mirrored copy).
const { mirror } = createMirror({
  coverRecipe: () => coverRecipe(), flashHint, gizmo, pasteSnapshot, snapshot, wallState, seedPointsOf,
  // (a placed model's numbers are its scale's: its mesh drawn again for it, model_wiring.js)
  applyWall: (root, state) => (isModel(root.userData.source) ? models.applyModel(root, state) : applyWall(root, state)),
  gridOrigin,
  // (what the game keeps per tile, picked in its own view: the marks, a landing zone, a spawn point mirror themselves,
  // or with Shift make their mirrored copies, `copy`, each saying what it did or why it did nothing; one thing is picked
  // at a time, selection.js, and the Diagonal cover view picks its marks alone)
  // (the Patches view's parts and areas are not mirrored: the hint says so)
  perTile: (axis, copy) => patchMirror() || (selected && gizmo.selection().length ? null
    : diagonalOn ? (pickedMarks().length ? mirrorPicked(axis, copy) : null)
    : (pickedZone && mirrorZone(axis, copy)) || (pickedSpawn && mirrorSpawn(pickedSpawn, axis, copy)) || null) });
for (const [k, axis] of [['mirrorX', 0], ['mirrorY', 1], ['mirrorZ', 2], ['volumeMirrorX', 0], ['volumeMirrorY', 1]])
  $(k).onclick = e => mirror(axis, { copy: e.shiftKey });
// The Size tool (size_tool.js, the size tool plan): the gizmo's Size mode's white face handles, their drags and the piece
// panel's Size section.
const { cancelSizeDrag, endSizeDrag, hoverSizeHandle, moveSizeDrag, resetSize, sizeHandleNear, sizeHandleScreens, sizeWhy, startSizeDrag,
        typedSize, updateSizeHandles } = createSizeTool({ $, alongLine, camera, editChanged, flashHint, gizmo, models, projector, renderer, restingHint, world });
// The piece panel's sections of a made piece (made_panel.js): the Wall, Floor, Ground and Room sections, with the
// openings and holes, and what their buttons do.
const paint = createGroundPaint({ $, applyWall, assetUrl, camera, controls, flashHint, gizmo, handleWall, paintVisible, preparePaint, zoneRows,
                                  drawLook, editState, gltfLoader, libraryTemplate, projectChanged, wakeView, touchShadows, refreshBaked,
                                  projector, rayAt, renderer, setWall, wallState, world });
const { addWallOpening, deleteWallOpening, groundPanel, refreshMadePanel, roomOfSelection, slabPanel,
        wallPanel } = createMadePanel({
  openMaterial: createMaterialAction({ zoneRows, getPicker: () => lookPicker, showFace, sourceBounds, projector, wakeView, camera, viewport }),
  $, boxOf, changeWall, flashHint, gizmo, handleWall, isMadeGround, isMadeSlab, isMadeWall, isPlain, liveKeys,
  liveMembers, lookRow, madeRoot, madeWallRoot, matchFace, openLookPicker, originalOf, plainLook, selectionGroup, setMadeLook,
  setWall, setWallFace, showFace, slabTilesOf, texturePanel, paintPanel: paint.panel, paintSelect: paint.select, wallLookOf, wallPiecesWords, wallState, zones: zoneRows,
  removeCap: root => deleteNow(true, [root]),
  // (made further down: called through, since it is not made yet while this runs)
  breakRow: (kind, g, keeps) => breakRow(kind, g, keeps),
  // (a face's picker's Yours: the user's saved looks, each setting the whole wall, saved_look_wiring.js)
  savedSide: root => savedLooks.pickerSide(root) });
// Break and Repair (made_breaking.js): blasts set off on a made wall, floor or roof, or on one of the map's own
// fracturing pieces, the Break rows and tool, and a broken piece drawn.
const { breakAt, breakRow, drawBroken, mapBreakable, propBreakable, redrawStates, startBreak, stopBreak } = createMadeBreaking({
  $, assemblyOf, changeWall, drawLook, flashHint, gizmo, isMadeSlab, isMadeWall, madeRoot, modelBroken: modelWreck, pick, renderer, select,
  stopLookPick, stopPlacing, stopWallDrawing, world });
// Delete, Reset piece and Reset all (delete_reset.js): a large step under the busy mark, Delete, Reset piece and
// Reset all, each one undo step; made after the factories whose functions they call (nothing of them runs as
// the page loads).
const { deleteNow, deleteSelection, resetAll, resetSelected, undoStep } = createDeleteReset({
  addEffectRoots, addLightRoots, addRoots, addedObject, baseMatrix, buildRoot, busy, BUSY_PIECES, clearedChanged, copyable, deleteVolumes, movedMatrix,
  drawBroken, effectViewOnly, flashHint, gizmo, liveVolumes, mapEdits, mapRestoreChange, nextFrame, patchDelete, redrawStates, removeEffectRoots,
  removeLightRoots, removeRoots, restingHint, sceneChanged, selectedBoxes, setLightValues, setMissionMoves, setStage,
  syncSpawnRule, valuesEdited });
$('playAreaToggle').onchange = e => { setPlayArea(e.target.checked); e.target.blur(); };
// The cutaway, the tile grid and the Floor tiles overlay (cutaway.js): which pieces are drawn and how each is cut,
// the tile grid round the selection, the saved floor tiles overlay, and the Floor picker's buttons.
const { cutaway, drawFloorTiles, floorOptions, floorTileSelect, floorTip, sceneViewOptions,
        updateTileGrid } = createCutaway({
  $, cleanupGhostly, cleanupHidden, allBuildings, cutMaterials, editedKey, flashHint, gizmo, grid, helperMaterial, listingsNow, movedLandingActors,
  exaltPickedRoots, painting: paint.active, patchFill, patchLook, rayAt, refreshPickBox, segButton, select, slabTilesOf, touchShadows, viewport, world,
  zoneFootprint });
// While a project opens the loading overlay stays up. Do not draw or upload the base layout
// underneath it. The final shader warmup and first frame use the saved camera and current pieces.
let restoringProject = false;
// The loading label itself lets clicks through. Do not allow edits, navigation shortcuts or
// recovery actions on a partially filled scene, especially while warming the final look.
function holdProject(hold) {
  restoringProject = hold;
  document.body.inert = hold;
}
window.addEventListener('keydown', event => { if (restoringProject || loadingOriginals) event.stopImmediatePropagation(); }, true);
async function open() {
  stopPickBox();
  setLightsOn(false); setZonesOn(false);
  setEffectsOn(false); setPickedEffect(null); effectLayer.visible = false; setEffectsDirty(true); stopWave();
  setSpawnsOn(false); setPickedSpawnValue(null); setSpawnZonePick(null); setNormalSpawnsValue(recall(NORMAL_SPAWNS) === '1'); setSpawnRulesData(null);
  const parameters=new URLSearchParams(location.search);
  loadingState('Opening the map list…');
  // A portable blank project can recreate its own local base after a cache reset or transfer.
  // Only the stored document can authorise a recipe. Ordinary projects never need this request.
  let missingBase = '';
  if (!builderMode && parameters.get('project') && /^NMap_[0-9a-f]{20}$/.test(parameters.get('map'))) {
    loadingState('Checking the project’s starting map…');
    try { await projectApi.newMap({ restore: parameters.get('project') }); }
    catch (error) { missingBase = error.message; }
  }
  const catalogue = await ask('/maps.json');
  if (!catalogue) throw Error('Could not load the base map list. Restart the viewer server after updating it.');
  setMapCatalogue(catalogue);
  // A first run: no game install set and nothing exported yet. Ask for the install before anything else.
  const setup = await setupApi.status(false).catch(() => null);
  if (setup) $('helpVersion').textContent = `${setup.name} ${setup.version}`;
  if (setup && !setup.game.folder && !mapCatalogue.maps.some(map => map.ready)) {
    loadingState('Choose your game install to start.');
    $('status').textContent = 'No game install';
    $('mapTitle').textContent = 'None';
    setupDialog.show({ firstRun: true });
    return new Promise(() => {});
  }
  setActiveMapId(builderMode ? null : parameters.get('map') || mapCatalogue.defaultMap);
  const activeMap=mapCatalogue.maps.find(map=>map.id===activeMapId && (!map.blankBase || parameters.get('project')));
  makeMapBrowser(activeMap, parameters);
  if (missingBase) {
    loadingState(missingBase);
    mapBrowser.show(null, { message: missingBase });
    return new Promise(() => {});
  }
  if (builderMode) {
    setData(emptyPrefabScene());
    await startScene({ parameters, familiesAsked: call('GET', '/families.json'), mapName: 'Prefab', opening: openTimer('prefab builder', null, 0) });
    return;
  }
  $('mapTitle').textContent=activeMap?.label ?? 'None';
  $('mapButton').title=activeMap ? `The map that is open: ${activeMap.label} (${activeMap.name})${activeMap.checked ? ', checked in the game' : ''}. Its settings, missions and picture, and Open: another map or a prefab` : 'Open a map or a prefab';
  if(!activeMap || !activeMap.ready) {
    // A map not listed, or listed and not exported yet: the browser opens on it and prepares it (export on first open).
    loadingState(activeMap ? `Preparing ${activeMap.label}: the first open of a map takes about half a minute.` : 'Choose a base map.');
    $('status').textContent = activeMap ? 'Preparing the map' : 'No map';
    mapBrowser.show(activeMap ? activeMapId : null, activeMap ? { prepare: true }
      : { message: activeMapId ? `No map called ${activeMapId} is listed. Choose one.`
        : 'Choose a base map to start. A map opens in about half a minute the first time, while the editor prepares it.' });
    return new Promise(() => {});
  }
  setCachePrefix('/cache/'+encodeURIComponent(activeMapId)+'/');
  const requestedScene = parameters.get('scene') || 'scene.json';
  if (!/^(scene|preview-\d+)\.json$/.test(requestedScene)) throw Error('Invalid scene selection');
  // The bar: the layout file's download is the first tenth, building the pieces (their meshes and textures
  // downloading meanwhile) the rest.
  const mapName = activeMap.label;
  // (timed from the page's own start: its modules' load is part of what the user waits for)
  const opening = openTimer('map', activeMapId, 0);
  loadingState(`Opening ${mapName}: reading its layout…`, 0);
  const id = parameters.get('project');
  const read = id && requestedScene === 'scene.json' ? readProject(id, projectApi.load) : null;
  if (read) holdProject(true);
  const familiesAsked = ask(`/maps/${encodeURIComponent(activeMapId)}/families.json`);
  setData(await fetchJson(cachePrefix+requestedScene, share => loadingState(`Opening ${mapName}: reading its layout…`, 0.1 * share)));
  opening.step('layout');
  // A cached layout can beat the document by a frame. Give it a short head start without
  // blocking map construction on a slow read. openProject always awaits that same request.
  if (read && !read.result && !activeMap.outdated)
    await Promise.race([read.done, new Promise(resolve => setTimeout(resolve, 80))]);
  await startScene({ parameters, familiesAsked, mapName, opening, read, early: earlyProject(read, activeMap, data) });
}
// Both maps and the prefab workspace start the same editor on a scene. Each part of the scene is started by the
// module that owns it (scene_start.js: the page's own parts), in the order the page always started them.
async function startScene({ parameters, familiesAsked, mapName, opening, read = null, early = null }) {
  setMergedBuildings(null);
  // No layout menu any more (chosen 7 November): a patch preview (Bar's EXP-07 and EXP-08 layouts)
  // opens only from its address, ?scene=preview-<n>.json.
  showSceneTitle($);
  // Configure light data before the first lit material compiles.
  setLighting(createMapLighting({ world, sun, hemisphere, scene: data, maxTextureSize:renderer.capabilities.maxTextureSize,
                                  atmosphere: () => viewAtmosphere(), timeOfDay: () => viewSun() }));
  showSceneMenus($);
  restoreNormalSwitches();
  startMapSettings();
  setOwnGrid(null);
  readLandingLines();
  drawPlayArea();
  lightingModes();
  // What the original layout's missions stream into the map (export 13), shown for reference and never edited.
  const streamObjects = data.preview ? [] : Object.values(data.streams || {}).flatMap(s => s.objects);
  chooseMission(parameters.get('mission') ?? '0');
  if (parameters.get('project') && parameters.get('mission')?.startsWith('kind:')) setAskedPick(parameters.get('mission'));
  const templates = startTemplates(early, loadForeignTemplates);
  startModels(early, placed => models.readAhead(placed));     // (the project's models read meanwhile: model_wiring.js)
  const skip = early && !gameLook() ? deferredPieces(early, data, await familiesAsked) : new Set();
  await buildPieces(streamObjects, mapName, skip);
  opening.step('pieces');
  const streamLights = data.preview ? [] : Object.values(data.streams || {}).flatMap(s => s.lights || []);
  // A patch preview's layout is not the map's: its pieces keep their classes' families, without assemblies.
  const familyTable = await familiesAsked;
  if (!familyTable) console.warn('No families from the server: restart the viewer server after updating it');
  useMapFamilies(familyTable && (data.preview ? { ...familyTable, assemblies: [] } : familyTable));
  // the map's own buildings that can be edited, as boxes (a project's records replace them when it opens)
  setBuildings([]);
  if (data.scope === 'map' && !data.preview) buildLights(streamLights);
  // the time of day: the map's own sun or moon, and the curve made its own (sun_wiring.js)
  await startSun();
  buildEffects();
  lightButton();
  startMissionPicker();
  sceneViewOptions(streamObjects);
  placeObjects(); floorOptions(); frame();
  opening.step('lights and effects');
  // the map's baked light (B2): nothing fetched until the Game look is first on (warmLook)
  startBaked();
  applyLighting = applyMapLighting;
  applyLighting();
  const counts = { pieces: roots.size, lights: lightRoots.size, ...(data.counts ?? {}) };
  if (!read) await finishOpening(opening, counts);
  else if (gameLook()) await loadBaked();
  // the ground grid and the landing zones, now that the pieces are on the map (Clear map plan, sections 3 and 4), and
  // the mission's objects (mission types plan, C2)
  refreshGroundGrid(); refreshLandingZones(); refreshSpawnMarkers(); loadSpawnRules(); syncExaltRow();
  showImportNotes($);
  showLinked($);
  void refreshInstalls();     // the header's Play button goes by them
  if (!projectsAvailable()) $('projectButton').title = 'Project: open one (Ctrl+O). Saving needs the map\'s original layout: open the map from the map browser (M)';
  prepareOpened(familyTable, mapCatalogue);
  if (read) {
    const saved = await openProject(read, opening, templates);
    if (saved) {
      applyLighting();
      opening.step('saved view');
    }
    await finishOpening(opening, counts, saved ? { ...saved, baseCounts: counts, early: Boolean(early), deferred: skip.size }
      : { projectFallback: read.result?.error ? 'read failed' : 'not applicable', readMs: read.result?.ms });
    holdProject(false);
  }
  if (builderMode) {
    builderPage();
    setLibraryScope('all');
    await openPrefabDocument(prefabParameter);
    void prefabTest.reconnect();
  } else if (!read && parameters.get('project')) banner('Projects edit a map\'s original layout, so this layout opened without the project.');
  // a copy carried from the last map or prefab: the hint says once that Ctrl+V places it here (clipboard.js)
  announceCarried();
  window.viewer = createTestApi({
    modelWreck, setDiagonalShown, pickedMarks, pickMarks, diagonalGizmo, diagonalWarnings, showOpen, precachePictures,
    setPatchesShown, patchesState, patchPartsAt, pickLevel, pickChange, pickArea,
    pageTables: () => ({ meshes: geometryCache.size, materials: materialCache.size, textures: texturePromises.size, records: libraryRecords.size }),
    models, modelsTab, assetView, assetWindow, materialView, modelLight, zones, setWall, savedLooks, lookWindow,
    $, addVolumes, addWallOpening, allBuildings, applyPrefabDocument, bombHelperFix, boxOf, BUILD_TOOLS, pickAll, sizeHandleScreens, typedSize, resetSize, sizeWhy,
    applyState: async (...args) => {
      if (!await restoreOriginals()) throw Error('Could not restore the original pieces.');
      return applyState(...args);
    },
    builderDocument, builderRecords, buildingsFromVolumes, camera, changes, choosePrefab, chosenStorey, clearMap,
    clearParts, clearPlan, closeLookPicker, controls, copySpawn, copyVolumes, coverFacesNow, coverHandlePoint, coverRecipe,
    deleteSpawn, deleteVolumes, dirty, dropTarget, editBaseSpawn, editSpawnCopy, editState, effectNow, effectShapes,
    effectViewOnly, FACES, fileDialog, floorData, frame, ghostLikenesses, gizmo, goTo, grabView, setLook, grid, gridHandleAt,
    // the Game look's frame (C3) and the map's fog (C2), for the checks and the perf probe
    post: postHooks(),
    gridHandles, gridNow, groundAt, groundGrid, groundHeight, handleCover, handlePoint, handleWall, headerMissions,
    hemisphere, highlight, isPlain, keepRecovery, ladderMarks, ladderNow, landingLayer, libraryTemplate, lightPanel,
    lightRecords, lightShapes, likenesses, likenessPane, stepLikenesses, listingsNow, liveKeys, loaded, madeRoot, mapEdits, mapPicture,
    mapSettingsState, sunState, previewSun, endSunEdit, alignToGamePose, alignToGrid, alignToLevel, dropToSurface,
    memberOf, missionGizmo, missionProxy, missionsPanel, movedLandingActors, moveMissionGroup, newBuilding,
    openLookPicker, openPrefabDocument, outsideBox, ownVolumeLayer, pasteSnapshot, pasteVolumes, pick, pickables,
    pickBoxEdge, pickEffect, pickLight, pickMovePoint, pickVolumeEdge, pickZone, placeMove, placeSpawn, plainLook,
    playArea, playWave, pointGizmo, prefabClip, prefabPlacementProblem, prefabRecords, projector, recipeOf,
    recordVolumes, refreshEffects, refreshPickBox, refreshSpawnMarkers, renderer, resetBaseSpawn, restoreMapBuildings,
    rockCorners, roomOfSelection, saveBuilder, savedBuildings, savePrefab, saveProject, select, SESSION, setBinding,
    setBoxesShown, setCover, setEffectsShown, setEffectStays, setGridTool, setLadder, setLibraryScope,
    setLightsShown, setLikeness, setMadeLook, setWallFace, matchFace, setNormalEffects, setNormalLights, setNormalSpawns, setNormalView, setNormalZones,
    setPickedSpawn, setPickTool, setSnapMode, setSolo, setSpawnRule, setSpawnsShown, setVolumeBox, setVolumesShown,
    setVolumeTool, setZones, setZonesShown, showClearMap, showMapSettings, showMissions, showPieces, showPrepare, showSpawn, snapshot,
    textureHandleScreens, textureSurfaceAt, markerAt, modelShown, spawnAddEntries, spawnAt, spawnBoxesAt, spawnBoxNow, spawnDeleted, spawnEntry, spawnLayer, spawnMarkersAt, spawnVolumeHandle, startBuild,
    startLookPick, startSpawnPlacing, startWallDrawing, stopWallDrawing, stopWave, storedLook, storeysNow, streamObjects,
    sun, syncSpawnFilters, takePickBox, updateTileGrid, volumeBox, wallHandlePoint, wallHandlesNow, wallState,
    world, zoneGizmo, zoneGizmoHelper, zoneHit, zoneProxy, zonesNow,
    skyrangerGizmo, skyrangerHidden, skyrangerPlaceNow, skyrangerProxy, skyrangerFlights, skyrangerZoneFlight, skyrangerZoneShip,
    // (the EXALT view and several markers picked: the EXALT missions plan)
    copyPicks, deletePicks, editLevel, exaltListNow, exaltModelAt, exaltOn, exaltServed, holdTilesOf, mirrorPicks, pickSpawns, pickWaveSet,
    setExaltShown, startExaltPlacing, togglePick, turnPicks, zoneState });
  // every refresh the edit hub's runs list is registered by now (edit_hub.js): a lost one fails here, not silently
  checkHub();
}

// Warm only the final layout, including the Game look's target. One timer owns every request,
// including those that began before the map was ready for the project's edits.
async function finishOpening(opening, counts, saved = null) {
  await warmShaders(renderer, world, camera).catch(error => console.warn(`shaders not compiled ahead: ${error.message}`));
  opening.step('shaders');
  await warmLook();
  opening.step('look');
  if (restoringProject) drawFrame();
  $('loading').hidden = true;
  opening.done({ counts, look: $('lighting').value, ...saved });
}

$('keepView').checked = keepView();
$('keepView').onchange = e => {
  remember('workshop.keepView', e.target.checked ? '1' : '0');
  rememberView('snap', snapMode);
  rememberView('limitResolution', limitResolution.checked ? '1' : '0');
  rememberNormalSwitches();
  if (!$('lookGroup').hidden) rememberView('look', $('lighting').value);
  if (!$('sceneryGroup').hidden) rememberView('scene', $('scenery').value);
};
$('saveDefault').checked = savingDefault();
$('saveDefault').onchange = e => remember('workshop.saveDefault', e.target.checked ? '1' : '0');
$('statsToggle').checked = recall('workshop.stats') === '1';
$('statsLine').hidden = !$('statsToggle').checked;
$('statsToggle').onchange = e => { $('statsLine').hidden = !e.target.checked; remember('workshop.stats', e.target.checked ? '1' : '0'); };
$('sourceDetails').open = recall('workshop.sourceDetails') === '1';
// The piece panel's folding sections (Damage, Flags, Place, Size) keep how they were left; a section's info button
// shows or hides its how-to text (the .how notes), which is out of sight until asked for.
for (const fold of document.querySelectorAll('details[data-fold]')) {
  const key = `workshop.fold.${fold.dataset.fold}`, kept = recall(key);
  if (kept) fold.open = kept === '1';
  fold.addEventListener('toggle', () => remember(key, fold.open ? '1' : '0'));
}
for (const button of document.querySelectorAll('.howbutton')) {
  button.onclick = e => {
    e.preventDefault(); e.stopPropagation();
    const box = button.closest('.lightbox, .fold, .panel'), on = box.classList.toggle('showhow');
    button.setAttribute('aria-expanded', String(on));
    if (on && box.tagName === 'DETAILS') box.open = true;
  };
}
$('sourceDetails').ontoggle = e => remember('workshop.sourceDetails', e.target.open ? '1' : '0');
// Typed pose: a changed field moves the selection there (one undo step); Escape puts the field back. With snap on the
// value is taken as a move or turn from where the piece stands in the snap setting's steps (snap_steps.js typedStep),
// said in the hint line while it is typed; with snap off, as typed.
const POSE_KINDS = ['across', 'across', 'up', 'turn', 'turn', 'turn'];
const typedPose = (i, value) => { const pose = gizmo.pose(); return pose && typedStep(value, [...pose.location, ...pose.rotation][i], snapMode, POSE_KINDS[i]); };
poseInputs.forEach((input, i) => {
  input.addEventListener('input', () => {
    const value = Number(input.value), taken = input.value.trim() === '' || !Number.isFinite(value) ? null : typedPose(i, value);
    if (taken != null && Math.abs(taken - value) > 1e-6)
      flashHint(`${input.value.trim()} goes to ${Math.round(taken * 100) / 100}: a move ${moveWords(snapMode)} from where it stands, as the snap setting (snap off takes a value as typed)`);
  });
  input.addEventListener('change', () => {
    const pose = gizmo.pose(), raw = Number(input.value);
    if (!pose || input.value.trim() === '' || !Number.isFinite(raw)) { editChanged(); return; }
    const value = typedPose(i, raw);
    if (i < 3) { const location = [...pose.location]; location[i] = value; gizmo.setPose(location, null); }
    else { const rotation = [...pose.rotation]; rotation[i - 3] = value; gizmo.setPose(null, rotation); }
  });
  input.addEventListener('keydown', e => {
    if (e.key === 'Enter') input.blur();
    else if (e.key === 'Escape') { input.blur(); editChanged(); }
  });
});
$('mission').onchange = e => {
  chooseMission(e.target.value); tactical.changed();
  const parameters = new URLSearchParams(location.search);
  if (missionPickValue !== '0') parameters.set('mission', missionPickValue); else parameters.delete('mission');
  history.replaceState(null, '', `${location.pathname}?${parameters}`);
  // a streamed piece that goes out of view leaves the selection
  if (isStream(allRoots.get(selected)?.userData.source) && !streamSet.has(allRoots.get(selected).userData.source.stream)) select(null);
  setEffectsDirty(true);     // (the Effects view shows the streams of the mission picked)
  // the lights drawn, the spawn markers (a marker of the mission before goes, with its gizmo) and the cutaway: the edit
  // hub's mission run (edit_hub.js)
  runHub('mission');
};
segmented($('floor'), () => { cutaway(); setGhostDirty(true); restingHint(); });
$('hideHelpers').onchange = () => cutaway();
segmented($('scenery'), () => { rememberView('scene', $('scenery').value); cutaway(); frame(); refreshLightVisibility(); setEffectsDirty(true); });
$('frame').onclick = () => frame();
$('selected').onclick = () => selected && frame(allRoots.get(selected));
$('grid').onchange = e => { grid.visible = e.target.checked; setTileKey(null); };
let applyLighting = () => {};
// (the asset view's Source look is the Look's third choice while a model is open: never remembered as the look)
segmented($('lighting'), () => { if ($('lighting').value !== 'source') rememberView('look', $('lighting').value); lookOptions(); applyLighting(); cutaway(); warmLook(); showBuildLight(); });
$('areaLights').onchange = () => applyLighting();
// Update every base and cutaway material, not only those currently assigned, so
// changing the floor cut afterwards keeps the chosen wireframe state.
$('wire').onchange = e => {
  for (const mat of new Set([...pickables.map(p => p.userData.baseMaterial), ...cutMaterials.values()])) mat.wireframe = e.target.checked;
};
$('exposure').oninput = e => {
  renderer.toneMappingExposure = Number(e.target.value);
  $('exposureValue').value = e.target.value + '×';
};
// Handle drags, sun and lights get capture priority before ordinary picking. The grid was registered first.
const tactical = createTacticalPreview({
  $, camera, world, renderer, rayAt, chosenStorey, flashHint, restingHint, dirty: unsavedDocument, drawFloorTiles,
  setNormalView, setGridTool, setPickTool, select, lightButton, showPop, saveProject, openBuild,
  actorPose, showPieces, stopPickBox, prefabTest });
const { clearPointerStart } = createPointerWiring({
  tactical, paint,
  assignOwner, breakAt, controls, coverHandleNear, diagonalClick, effectAt, effectsShown, endCoverDrag, endLightDrag,
  endPickDrag, endSizeDrag, endSunDrag, endTextureDrag, endVolumeDrag, endWallDrag, endWallDraw, exaltModelAt,
  flashHint, floorTileSelect, frameEffect, gizmo, handlesNear, hoverCoverHandle, hoverDiagonal, hoverHandle,
  hoverSizeHandle, hoverSun, hoverTextureHandle, hoverVolumeHandle, hoverWallHandle, isLanding, lookPickAt,
  moveCoverDrag, moveLightDrag, movePickDrag, moveSizeDrag, moveSunDrag, moveTextureDrag, moveVolumeDrag,
  moveWallDrag, moveWallDraw, patchClick, pick, pickBoxEdge, pickEffectAt, pickLight, pickMoveNear, pickOwn,
  pickSpawnBox, pickSpawnMarker, pickSurface, pickZone, placeAt, placeSpawn, placeZone, renderer, select,
  setPickedSpawn, sizeHandleNear, spawnClick, spawnVolumeHandle, spawnsShown, startCoverDrag, startLightDrag,
  startPickDrag, startSizeDrag, startSunDrag, startTextureDrag, startVolumeDrag, startWallDrag, sunDrag,
  textureHandleNear, volumeClick, volumeHandleNear, wallGhost, wallHandleNear, wallHint, zoneHit,
  frame: root => frame(root),     // navigation is made after the wheel handler
});
// Snap and linked pieces are toggle buttons: .on and aria-pressed carry the state.
function toggleButton(button, onChange) {
  button.onclick = () => {
    const on = !button.classList.contains('on');
    button.classList.toggle('on', on); button.setAttribute('aria-pressed', on);
    onChange(on);
  };
}
setPieces(createPieceBrowser({
  els: { panel: $('library'), list: $('libList'), filter: $('libFilter'), kind: $('libKind'), where: $('libWhere'),
         actor: $('libActor'), destroyed: $('libDestroyed'), sort: $('libSort'), foot: $('libFoot') },
  renderer, prepare: previewMaterials, preview: entry => previewGroup(entryParts(entry), null, entry.frame), onChoose: chooseEntry,
}));
// What Cache everything's pictures loaded, let go between its batches (precache_pictures.js createTableRelease); the
// panels that draw pictures of their own begin none while it does, and carry on after
const pictureTables = createTableRelease({
  tables: { meshes: geometryCache, materials: materialCache, textures: texturePromises, records: libraryRecords },
  loaded, collision: () => lineCollision, world, roots: () => roots,
  busy: () => library.busy() || lookPicker.busy() || prefabPictures.length > 0 || Boolean(modelsTab?.busy()),
  resume: () => { library.resume(); lookPicker.resume(); },
});
// A piece of another map's picture and an effect's (its likeness), drawn as the Add panel draws them (library.js; and
// Cache everything's, precache_pictures.js)
function paintLibraryPiece(t, thumb) {
  return pieces.paintThumbs([{ object: previewGroup(t.sources.map(source => ({ source, matrix: new THREE.Matrix4().fromArray(source.matrix) })), null, t.frame),
                               box: t.box, thumb }]);
}
function paintLibraryObject(object, box, thumb) {
  // (an effect's picture: its sprites' least size is the picture's pixels, not the view's)
  const height = viewHeight.value;
  viewHeight.value = 96;
  try { return pieces.paintThumbs([{ object, box, thumb }]); } finally { viewHeight.value = height; }
}
setLibrary(createLibraryBrowser({
  els: { box: $('libAll'), scan: $('libScan'), filter: $('libAllFilter'), kind: $('libAllKind'), home: $('libAllHome'),
         actor: $('libAllActor'), destroyed: $('libAllDestroyed'), sort: $('libAllSort'),
         placeable: $('libAllPlaceable'), elsewhere: $('libAllElsewhere'),
         favourites: $('libAllFavourites'), list: $('libAllList'), foot: $('libAllFoot') },
  mapName: () => data?.name ?? '', pixelRatio: () => renderer.getPixelRatio(), template: libraryTemplate,
  paint: (t, thumb) => paintLibraryPiece(t, thumb),
  recipesForScene: pieceRecipes,
  paintRecipe: (entry, thumb) => pieces.paintThumbs([{ object: previewGroup(entryParts(entry), null, entry.frame), box: entry.box, thumb }]),
  onChoose: chooseLibraryEntry, onChooseRecipe: chooseEntry, hint: flashHint, recall, remember,
  // an effect's picture and its moving preview (the likeness, stage FXV3)
  effectPicture: entry => (likenessOn ? effectPicture(entry) : null), onHover: hoverLikeness,
  paintObject: (object, box, thumb) => paintLibraryObject(object, box, thumb),
  held: () => pictureTables.holding,
}));
setLookPicker(createLookPicker({ prepare: prepareSample, tagsOf: lookTags, recall, remember, hint: flashHint,
                                 held: () => pictureTables.holding }));
// Cache everything's pictures (precache_pictures.js): the look picker's and the Add panel's, drawn in this page with
// their own drawing, a few maps at a time, what each batch loaded let go after it (the Cache everything window,
// precache.js)
const precachePictures = createPicturePrecache({
  readIndex: () => ask('/library.json?index=1'), readLookPictures: () => ask('/library/pictures.json'), loadLooks,
  keysOf: thumbKeys, lookKeyOf: lookPictureKey, effects: () => likenessOn,
  pieceTemplate: libraryTemplate, paintPiece: paintLibraryPiece, effectPicture, paintEffect: paintLibraryObject,
  lookSample: prepareSample,
  canvasSize: size => (size === 'look' ? [PICTURE.width, PICTURE.height]
    : Array(2).fill(Math.round(THUMB_SIZES[size] * renderer.getPixelRatio()))),
  send: (url, blob) => sendPng('PUT', url, blob),
  onKept: (kind, key) => (kind === 'look' ? lookPicker : library).markKept(key),
  release: pictureTables,
  onChange: () => precache.picturesChanged(),
});
// The prefab library (prefab_library.js): one list behind the Add panel's Prefabs tab, the Open window's Prefabs side
// and the menu's count, with the actions on a prefab; made before the tab, which draws from it.
setPrefabLibrary(createPrefabLibrary({
  api: prefabApi,
  download: (name, doc) => {
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([`${JSON.stringify(doc, null, 1)}\n`], { type: 'application/json' }));
    link.download = name; link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  },
}));
setPrefabTab(createPrefabTab({
  els: { box: $('libPrefabs'), filter: $('prefabFilter'), list: $('prefabList'), foot: $('prefabFoot'), note: $('prefabNote'),
         all: $('prefabAll') },
  library: prefabLibrary, onChoose: choosePrefab, onEdit: id => goTo({ prefab: id }), onAll: () => showOpen('prefabs'),
  currentMap: () => data?.name,
}));
// The Add panel's Models tab (models_tab.js): the user's models, each placed as a piece of the panel is; its pictures
// drawn a frame at a time and what they loaded let go after, as Cache everything's are
setModelsTab(createModelsTab({
  els: { box: $('libModels'), filter: $('modelFilter'), tag: $('modelTag'), sort: $('modelSort'), favourites: $('modelFavourites'),
         inMap: $('modelInMap'), note: $('modelNote'), list: $('modelList'), foot: $('modelFoot'), all: $('modelAll') },
  listing: () => models.listing(), onChoose: entry => models.chooseModel(entry), prepare: id => models.picture(id),
  paint: (ready, canvas) => pieces.paintThumbs([{ object: previewGroup(ready.parts, null, new THREE.Matrix4()), box: ready.box, thumb: canvas }]),
  placements: id => models.placements(id), release: pictureTables, onAll: () => showOpen('assets'), flashHint,
  document: () => (builderMode ? 'prefab' : 'map') }));
segmented($('libScope'), () => setLibraryScope($('libScope').value));
setLibraryScopeValue(LIBRARY_SCOPES[recall('workshop.libraryScope')] ? recall('workshop.libraryScope') : 'map');
$('libScope').value = libraryScope;
$('editAdd').onclick = () => data && showPieces(!pieces.open);
$('floorTiles').onchange = e => { drawFloorTiles(); e.target.blur(); };
$('diagonalCover').onchange = e => { drawDiagonal(); e.target.blur(); };
$('editDiagonal').onclick = () => data && setDiagonalShown(!diagonalOn);
$('libraryClose').onclick = () => showPieces(false);
$('libraryLarge').onclick = () => setAddLarge(!addLarge());
toggleButton($('editLinked'), on => { gizmo.setLinked(on); select(selected, false, true); });
$('projectSave').onclick = () => { showPop(null); saveProject(); };
$('projectSaveAs').onclick = () => showFileDialog('save');
$('projectBuild').onclick = () => { showPop(null); openBuild(); };
$('projectPlay').onclick = () => playInGame();
$('prefabTest').onclick = openPrefabTest;
$('projectMaps').onclick = showGameMaps;
$('projectLoad').onclick = () => showFileDialog('load');
$('prefabNew').onclick = () => goTo({ prefab: 'new' });
$('projectManage').onclick = showProjectManager;
$('projectCache').onclick = showPrecache;
$('projectClose').onclick = () => {
  showPop(null);
  goTo(project?.doc.blankBase ? { map: null, project: null, mission: null, scene: null } : { project: null });
};
$('projectSetup').onclick = () => { showPop(null); setupDialog.show(); };
$('editUndo').onclick = () => undoStep();
$('editRedo').onclick = () => undoStep(true);
$('editReset').onclick = () => resetSelected();
$('editResetAll').onclick = () => {
  const active = project;
  const ready = restoreOriginals();
  if (ready === true) resetAll();
  else ready.then(ok => { if (ok && project === active) resetAll(); });
};
$('flagsReset').onclick = () => resetFlags();
$('editKind').onclick = e => selectKind(e.shiftKey);
$('effectKind').onclick = e => { selectKind(e.shiftKey); e.target.blur(); };
$('editCopy').onclick = () => copySelection();
$('editDelete').onclick = () => deleteSelection();
for (const id of ['alignX', 'alignY', 'alignZ', 'alignTurn', 'alignBy']) $(id).onchange = e => { saveAlignPrefs(); e.target.blur(); };
$('alignGo').onclick = () => align();
$('alignGrid').onclick = e => { alignToGrid(); e.currentTarget.blur(); };
$('alignDrop').onclick = e => { dropToSurface(); e.currentTarget.blur(); };
$('alignLevel').onclick = e => { alignToLevel(); e.currentTarget.blur(); };
$('alignPose').onclick = e => { alignToGamePose(); e.currentTarget.blur(); };
$('alignTarget').onchange = e => { setAlignTarget(e.target.value); e.target.blur(); alignPanel(); };
$('groupMake').onclick = () => lockAsGroup();
$('groupAdd').onclick = () => addToGroup();
$('groupDissolve').onclick = () => { const { group } = selectionGroup(); if (group) ungroup(group); };
$('groupBreak').onchange = e => {
  const { group } = selectionGroup(), on = e.target.checked;
  e.target.blur();   // the shortcuts (Ctrl+G, Ctrl+C) ignore keys typed in a field
  if (!group) return;
  changeGroups(next => { next.get(group.id).breakTogether = on; },
               on ? 'Break together is on for this group' : 'Break together is off for this group');
};
gizmo.controls.addEventListener('dragging-changed', e => { dragHint(e.value); if (!e.value) editChanged(); });
// The light section's fields: a typed value commits on Enter or when the field is left (one undo step); Escape puts it back.
for (const [id, key] of [['lightBrightness', 'brightness'], ['lightRadius', 'radius'], ['lightFalloff', 'falloffExponent'],
                         ['lightInner', 'innerConeAngle'], ['lightOuter', 'outerConeAngle']])
  $(id).addEventListener('change', e => commitLightField(key, e.target));
for (const [k, id] of ['lightR', 'lightG', 'lightB'].entries())
  $(id).addEventListener('change', e => commitChannel(k, e.target.value));
$('lightColor').addEventListener('change', e => {
  const hex = e.target.value;
  commitColour([1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16)));
});
for (const id of ['lightBrightness', 'lightRadius', 'lightFalloff', 'lightInner', 'lightOuter', 'lightR', 'lightG', 'lightB'])
  $(id).addEventListener('keydown', e => {
    if (e.key === 'Enter') e.target.blur();
    else if (e.key === 'Escape') { lightPanel(); e.target.blur(); }
  });
$('lightOn').onchange = e => { changeLight({ enabled: e.target.checked }); e.target.blur(); };
// The cover section's Cover: a new cover when chosen (the size is the handles').
for (const id of ['coverHeight']) {
  $(id).addEventListener('change', commitCover);
  $(id).addEventListener('keydown', e => {
    if (e.key === 'Enter') e.target.blur();
    else if (e.key === 'Escape') { const root = roots.get(selected); if (root?.userData.source.cover) coverPanel(root); e.target.blur(); }
  });
}
$('coverFit').onclick = fitFloor;
$('lightSolo').onclick = () => setSolo(!soloOn);
$('lightAssign').onclick = () => {
  if (assigning) { setAssigning(null); lightPanel(); return; }
  setAssigning(selected); lightPanel(); flashHint('Click the piece this light glows from · Esc cancels');
};
$('lightKeep').onclick = () => { const root = lightRoots.get(selected); if (root) setBinding(root, null); };
$('lightAuto').onclick = () => { const root = lightRoots.get(selected); if (root) setBinding(root, undefined); };
$('editLights').onclick = () => data && setLightsShown(!lightsOn);
$('editZones').onclick = () => data && setZonesShown(!zonesOn);
$('editEffects').onclick = () => data && setEffectsShown(!effectsOn);
$('editSpawns').onclick = () => data && setSpawnsShown(!(spawnsOn && !exaltOn()));
$('editExalt').onclick = () => data && setExaltShown(!exaltOn());
$('editNormal').onclick = () => data && setNormalView();
$('normalLights').onchange = e => { setNormalLights(e.target.checked); e.target.blur(); };
$('areaToggle').onchange = e => { setAreaShown(e.target.checked); remember(AREA_SHOWN, areaShown ? '1' : '0'); refreshLightVisibility(); e.target.blur(); };
$('reachToggle').onchange = e => {
  setReachShown(e.target.checked); remember(REACH_SHOWN, reachShown ? '1' : '0'); e.target.blur();
  setReachKey(''); refreshLightShapes(); lightPanel();   // drawn again with or without the outlines
};

// Ctrl and the wheel stepping through what is under the cursor (pick_step.js): each notch selects the next thing a
// click there could pick, the panel filled once the wheel rests; made after the views whose candidates it asks, before
// navigation, whose wheel asks it first (it sets its Ctrl key's listeners up as the page loads; nothing else listens to
// that key).
const { wheel: stepWheel } = createPickStep({
  areaNameOf, boxEdgesAt, camera, chooseArea, effectsAt, effectsShown, flashHint, gizmo, lightsAt, patchPartsAt, pickAll, pickOwn, pickZone,
  select, selectStepped, setOwnPicked, setPickedSpawn, spawnBoxesAt, spawnEntry, spawnMarkersAt, spawnsShown, volumesAt, zonesAt });
// The camera, snap and keys (navigation.js): the framing, the camera's keys, look-drag, wheel and speeds, the gizmo's
// buttons with the pivot and snap (and the edit hub's tools refresh), and the editor's keys; made where the camera's
// keys were, the last of its runs, after every factory whose functions the keys call.
const { frame, panCamera, setSnapMode, syncTools } = createNavigation({
  $, tactical, paint, builderRecords, camera, cancelPointDrag, content, controls,
  copyPicks, copySelection, copySpawn, copyZone, deletePicks, deleteSelection, deleteSpawn, deleteWallOpening, deleteZone, dragHint,
  editBaseSpawn, editSpawnCopy, endCoverDrag, endGridDrag, endLightDrag, endPickDrag, endTextureDrag, endVolumeDrag,
  endWallDrag, flashHint, frameEffect, gizmo, groupShortcut, isMadeSlab, isMadeWall, lightPanel, madeRoot,
  breakable: o => mapBreakable(o) || propBreakable(o),
  openBuild, paste, pick, pickEffect, pickZone, playArea, projectsAvailable, rayAt,
  refreshVolumes, releaseRockPoint, renderer, restingHint, saveProject, select, setEffectsShown,
  alignToGrid, dropToSurface, toggleLook, setGridTool, setLightsShown, setNormalView, setOwnPicked, setPickedSpawn, setPickTool, setPlayArea,
  setSolo, setSpawnsShown, setVolumesShown, setVolumeTool, setZonesShown, showFileDialog, stepWheel: e => tactical.wheel(e) || stepWheel(e), addLarge, setAddLarge,
  showOpen, showPieces, showPop, spawnDeletable, spawnDeleted, spawnEntry, spawnMovable, startBreak, startLookPick, stepSurface, stopBreak,
  stopLookPick, stopPickBox, stopPlacing, stopSpawnPlacing, stopWallDrawing, stopZonePlacing, sun, takePickBox,
  TURNED_KINDS, turnPicks, turnZone, undoStep, viewByKey, volumePanel, wallGhost, wallHint, diagonalKey, patchKey, mirror, sizeWhy,
  cancelSizeDrag, zoneRows,
  // (a let startScene sets: called through)
  applyLighting: () => applyLighting() });
// (the map's or the prefab's changes, and a model's open in the asset view: KB-190; a material's asks itself)
window.addEventListener('beforeunload', e => { if (!leaving && (paint.busy() || unsavedDocument() || assetView.unsaved)) e.preventDefault(); });
function fitResolution() {
  if (renderer.getPixelRatio() === drawRatio()) return;
  renderer.setPixelRatio(drawRatio());
  pieces.refit(); library.refit();
  wakeView();
}
limitResolution.onchange = () => {
  rememberView('limitResolution', limitResolution.checked ? '1' : '0');
  fitResolution();
};
new ResizeObserver(() => {
  const w = viewport.clientWidth, h = viewport.clientHeight;
  wakeView();
  renderer.setSize(w,h); camera.aspect=w/h; camera.updateProjectionMatrix();
}).observe(viewport);
// Keep delivering callbacks for controls, logging, animation and queued jobs. In a stationary
// Neutral view with no moving effects, allow the last frame to stand between occasional redraws.
// A thumbnail also draws on this canvas, so always repaint the world after one.
let awakeUntil = 0, lastDraw = 0, lastRender = -1;
function wakeView() { awakeUntil = performance.now() + 400; }
for (const event of ['pointerdown', 'pointerup', 'pointermove', 'wheel', 'keydown', 'input', 'change', 'visibilitychange']) {
  document.addEventListener(event, wakeView, { capture: true, passive: true });
}
controls.addEventListener('change', wakeView);
function needsDraw(now) {
  return now < awakeUntil || now - lastDraw >= 100 || lastRender !== renderer.info.render.frame ||
    renderer.shadowMap.needsUpdate || gameLook() || likenesses.size || placing || gizmo.controls.dragging || assetView.drawing || materialView.drawing ||
    lightDrag || wallDrag || gridDrag || volumeDrag || sizeDrag || textureDrag || coverDrag || paint.busy() ||
    !$('loading').hidden || !$('busyMark').hidden;
}
let lastFrame = performance.now();
let builderRefresh = 0, builderTarget = '';
renderer.setAnimationLoop(() => {
  const began = performance.now();
  fitResolution();     // a monitor change need not change the CSS size
  if (zoneGizmo.enabled !== zoneGizmoWanted() && !zoneGizmo.dragging) placeZoneGizmo();     // (a view or placing began or ended)
  if (skyrangerGizmo.enabled !== skyrangerGizmoWanted() && !skyrangerGizmo.dragging) skyrangerView.place();
  if (missionGizmo.enabled !== missionGizmoWanted() && !missionGizmo.dragging) placeMissionGizmo();
  syncTools();     // (the rail's gizmo buttons and snap by what is picked: navigation.js)
  const now = performance.now(), sinceFrame = Math.min(0.05, (now - lastFrame) / 1000);
  panCamera(sinceFrame);
  lastFrame = now;
  controls.update();
  if (builderMode && now - builderRefresh > 250) {
    const at = `${Math.round(controls.target.x / TILE)},${Math.round(controls.target.z / TILE)}`;
    if (at !== builderTarget) { builderTarget = at; refreshBuilderGround(); }
    builderRefresh = now;
  }
  scaleMarkers();
  scaleSpawnMarkers();
  updateLightHandles();
  updateVolumeHandles();
  updateCoverHandles();
  updatePatchHandle();
  updateWallHandles();
  updateSizeHandles();
  updateTextureHandles();
  paint.update();
  placePointGizmo();
  drawCursorRings();
  if (lightsDirty && !soloOn && $('lighting').value !== 'neutral' && now - lastLightSync > 120) applyLighting();
  if (placing && ghostDirty) moveGhost();
  if (effectsDirty) refreshEffects();
  stepLikenesses(sinceFrame);
  stepGhostLikenesses(sinceFrame);
  drawLikenessPane(sinceFrame);
  if (tipDirty && (effectsOn || (normalEffects && effectsShown()))) effectTip();
  else if (tipDirty && floorTileLayer) floorTip();
  updateTileGrid();
  pieces.drawThumbs();
  library.drawThumbs();
  lookPicker.drawFrame();
  precachePictures.drawFrame();
  drawPrefabPictures();
  modelsTab.drawThumbs();
  if (now < shadowsUntil || now - shadowBeat > 1000) {
    renderer.shadowMap.needsUpdate = true; shadowBeat = now;
    if (shadowsUntil === Infinity && data) touchShadows();      // (every frame until a scene is open)
  }
  viewHeight.value = Math.max(1, renderer.domElement.clientHeight);     // (a sprite's least size: effects_preview.js)
  programFrame($('lighting').value === 'game');
  // the lights a light function pulses or flickers, at the programs' time (F1; the Game look only)
  lighting?.flicker(performance.now() / 1000);
  // the project's fog and colour changed (a control of the Map settings window, an undo, a project opened): the fog's
  // uniforms set again from the view's atmosphere (the Game look's frame follows it by itself)
  updateFog();
  // the time of day changed (a drag, an undo, a project opened): the view lit again and the sun's shadows asked for, every
  // frame while the bar is dragged; its marker drawn (sun_wiring.js)
  stepSun();
  // the map's baked shadows of its sun stand for its own light alone: a turned sun takes the live shadow map (B3)
  updateSunShadows();
  tactical.tick(now);
  assetView.tick();     // (the asset view: the map kept aside, its handles following the camera)
  materialView.tick();  // (the material view in its frame: its repeat dots kept a size on the screen)
  materialCards.drawFrame();     // (a material's card picture, one a frame)
  savedLooks.drawFrame();        // (a saved look's card picture, one a frame)
  modelWreck.tick();    // (a placed model's shown wreck kept on it, its blast's ring while it is picked)
  if (!restoringProject && needsDraw(now)) {
    // (the asset view draws its model its own way: its Bake preview's light, its Source look and Compare's divider)
    if (assetView.isOpen) assetView.draw(drawFrame); else drawFrame();
    lastDraw = now; lastRender = renderer.info.render.frame;
  }
  frameDrawn(began, performance.now());      // (the editor log's frame times)
});
setInterval(() => {
  if (!$('statsLine').hidden) $('stats').textContent = `${renderer.info.render.calls} draw calls · ${renderer.info.render.triangles.toLocaleString()} triangles`;
}, 1000);
open().catch(e => {
  if (restoringProject) holdProject(false);
  loadingState(`Could not open scene: ${e.message}`); $('status').textContent = 'Open failed'; console.error(e);
});
