// The test hooks: window.viewer, what the browser checks (tools/viewer/tests/browser_*.py), the guide's pictures and
// the refactor's scripts drive and read. app.js's startScene sets it once a scene has opened (createTestApi's object).
// Every name a browser check uses is in the recorded list (tools/viewer/tests/viewer_api_names.json, which the api-names
// check holds on the Bar, the blank map and the prefab builder): a name added or taken out on purpose is written into
// it in the same change. The hooks are built from the modules' exports: the shared state (editor_state.js) and the
// pure modules' functions are imported here, a live binding each, and what app.js's factories return (with app.js's
// own objects and helpers, and the streamed objects startScene worked out) is given as one argument object.
import * as THREE from 'three';
import { TILE } from './constants.js';
import { normalCover } from './cover.js';
import { activeMapId, areaBindings, boxesShown, builderMode, buildings, buildTool, cleared, clearedParts,
         clipboard, copySerial, data, derivedCopies, diagonalCarried, diagonalOn, effectMarkers, effectRoots, effectsDirty, effectsOn, families,
         floorTileLayer, geometryCache, gridTool, groupIndex, groups, handleDefs, landingLines, lastBuild, lastClearMs,
         library, lightDrag, lighting, lightRoots, lightsOn, lightsShown, likenessCount, likenessOn,
         likenessThin, lineCollision, lineCollisionFailed, lookPicker, lookPicking, missionIndex, missionMoves,
         missionPickValue, normalEffects, normalLights, normalSpawns, normalZones, ownPicked, ownSet, pickBox, pickedEffect,
         pickedSpawn, pickedZone, pickHits, pickTool, pieces, placing, prefabLibrary, prefabTab, project, projectMissions,
         projectBackgroundSound, projectDiagonal, projectMapInfo, projectSkyranger, projectSpawnRules, reachNow, rockPoint, roots, selected, setPickBoxValue, setPickToolValue, setSpawnFilters,
         soloOn, spawnEntriesNow, spawnFilters, spawnPicks, spawnPlacing, spawnRulesData, spawnsOn, stage, textureDrag, pickedWaveSet,
         texturePicked, volumeRoots, volumesOn, wallDrawing, wavePlayer, zoneActive, zonesOn } from './editor_state.js';
import { catalogued, lookFromEntry } from './looks.js';
import { api as prefabApi } from './prefabs.js';
import { sizeOrNull, stateKey } from './project.js';
import { sizedMatrix, unsizedActor } from './gizmo.js';
import { ownLandings } from './spawns.js';
import { spawnKey } from './spawns_view.js';
import { sizedByBox } from './stream_records.js';
import { gameToView } from './handles.js';
import { CORNERS, marksNow, middleOf } from './diagonal_marks.js';
import { tileCorner } from './map_grid.js';

export function createTestApi({ $, showOpen, precachePictures, pageTables, models, modelsTab, assetView, assetWindow, materialView, modelLight, modelWreck, zones, setWall, savedLooks, lookWindow, addVolumes, addWallOpening, alignToGamePose, alignToGrid, alignToLevel,
                                allBuildings, applyPrefabDocument, applyState,
                                bombHelperFix, boxOf, BUILD_TOOLS, builderDocument, builderRecords,
                                buildingsFromVolumes, camera, changes, choosePrefab, chosenStorey, clearMap, clearParts, clearPlan,
                                closeLookPicker, controls, copySpawn, copyVolumes, coverFacesNow, coverHandlePoint,
                                coverRecipe, deleteSpawn, deleteVolumes, dirty, dropTarget, dropToSurface, editBaseSpawn,
                                editSpawnCopy, editState, effectNow, effectShapes, effectViewOnly, FACES, fileDialog,
                                floorData, frame, ghostLikenesses, gizmo, goTo, grabView, setLook, post, grid, gridHandleAt, gridHandles,
                                gridNow, groundAt, groundGrid, groundHeight, handleCover, handlePoint, handleWall,
                                headerMissions, hemisphere, highlight, isPlain, keepRecovery, ladderMarks, ladderNow,
                                landingLayer, libraryTemplate, lightPanel, lightRecords, lightShapes, likenesses,
                                likenessPane, stepLikenesses, listingsNow, liveKeys, loaded, madeRoot, mapEdits, mapPicture, mapSettingsState, sunState, previewSun, endSunEdit, memberOf,
                                missionGizmo, missionProxy, missionsPanel, movedLandingActors, moveMissionGroup,
                                newBuilding, openLookPicker, openPrefabDocument, outsideBox, ownVolumeLayer,
                                pasteSnapshot, pasteVolumes, pick, pickAll, sizeHandleScreens, typedSize, resetSize, sizeWhy, pickables, pickBoxEdge, pickEffect, pickLight,
                                pickMovePoint, pickVolumeEdge, pickZone, placeMove, placeSpawn, plainLook, playArea,
                                playWave, pointGizmo, prefabClip, prefabPlacementProblem, prefabRecords, projector,
                                recipeOf, recordVolumes, refreshEffects, refreshPickBox, refreshSpawnMarkers, renderer,
                                resetBaseSpawn, restoreMapBuildings, rockCorners, roomOfSelection, saveBuilder,
                                savedBuildings, savePrefab, saveProject, select, SESSION, setBinding, setBoxesShown,
                                setCover, setLadder, setDiagonalShown, pickedMarks, pickMarks, diagonalGizmo, diagonalWarnings,
                                setPatchesShown, patchesState, patchPartsAt, pickLevel, pickChange, pickArea, setEffectsShown, setEffectStays, setGridTool, setLibraryScope,
                                setLightsShown, setLikeness, setMadeLook, setWallFace, matchFace, setNormalEffects, setNormalLights,
                                setNormalSpawns, setNormalView, setNormalZones, setPickedSpawn, setPickTool, setSnapMode, setSolo,
                                setSpawnRule, setSpawnsShown, setVolumeBox, setVolumesShown, setVolumeTool, setZones,
                                setZonesShown, showClearMap, showMapSettings, showMissions, showPieces, showPrepare, showSpawn, snapshot,
                                textureHandleScreens, textureSurfaceAt, markerAt, modelShown, spawnAddEntries, spawnAt, spawnBoxesAt, spawnBoxNow, spawnDeleted, spawnEntry, spawnLayer, spawnMarkersAt,
                                spawnVolumeHandle, startBuild, startLookPick, startSpawnPlacing, startWallDrawing,
                                stopWallDrawing, stopWave, storedLook, storeysNow, streamObjects, sun, syncSpawnFilters,
                                takePickBox, updateTileGrid, volumeBox, wallHandlePoint, wallHandlesNow,
                                wallState, world, zoneGizmo, zoneGizmoHelper, zoneHit, zoneProxy, zonesNow,
                                skyrangerGizmo, skyrangerHidden, skyrangerPlaceNow, skyrangerProxy, skyrangerFlights,
                                skyrangerZoneFlight, skyrangerZoneShip,
                                copyPicks, deletePicks, editLevel, exaltListNow, exaltModelAt, exaltOn, exaltServed, holdTilesOf, mirrorPicks,
                                pickSpawns, pickWaveSet, setExaltShown, startExaltPlacing, togglePick, turnPicks, zoneState }) {
  // Where a game point is drawn in the view's canvas, in client pixels (clientAt and screenOf). Not the handles'
  // projector, which gives null for a point outside the camera's depth range: a check clicks at, or reads, the point
  // it asked for wherever it is.
  function clientAt(point) {
    const p = gameToView(point).project(camera), r = renderer.domElement.getBoundingClientRect();
    return [r.left + (p.x + 1) / 2 * r.width, r.top + (1 - p.y) / 2 * r.height];
  }
  // a panel section's text with its how-to notes shown (the test hooks read it)
  function sectionText(id) {
    const box = $(id);
    if (box.hidden) return null;
    const had = box.classList.contains('showhow');
    box.classList.add('showhow');
    const words = box.innerText;
    box.classList.toggle('showhow', had);
    return words;
  }
  return {data, mapId:activeMapId, mapPicture, gizmo,
    // the view as the Map picture takes it (no gizmo, grid, markers or handles), as a PNG data URL
    grabView: () => grabView()?.toDataURL('image/png') ?? null,
    // the look: 'game' or 'neutral' (false where the Game look can't be had)
    setLook, renderer, world, camera, controls, roots, select, frame, lighting, sun, hemisphere, grid,
    // the Game look's frame (game-likeness plan, C3): the grade and bloom in effect ({ settings, uniforms }), whether its
    // shaders are compiled, the chain; and the map's fog's shared uniforms (C2)
    post,
    // the selected cover piece's handles on the screen ({ key: [x, y] }, none when they don't show), and a record put on a
    // cover piece as one undo step (for scripts: the guide's shots, the checks)
    // (each [x, y, x', y']: the handle, and where a point `tiles` tiles further out along its face's axis is, in below 0)
    coverHandles: (tiles = 1) => { const r = handleCover(), project = projector();
      return r ? Object.fromEntries(coverFacesNow(r).map(f => { const p = coverHandlePoint(f);
        return [f.face[0], [...project(p), ...project(p.clone().addScaledVector(f.dir, TILE * tiles))]]; })) : {}; },
    setCover: (id, cover) => { const r = roots.get(id); if (r?.userData.source.cover) setCover(r, normalCover(cover, coverRecipe())); },
    // an invisible ladder (the invisible ladder plan): its record ({ type, height }, or null for another piece), a record
    // put on it as one undo step, and its section's text (its top handle is coverHandles' `top`)
    ladderOf: id => { const l = roots.get(id)?.userData.source.ladder; return l ? { ...l } : null; },
    setLadder: (id, ladder) => { const r = roots.get(id); if (r?.userData.source.ladder) setLadder(r, ladder); },
    ladderPanelText: () => sectionText('ladderBox'),
    // made walls (custom geometry plan, M1): the Build menu's tools (B1), drawing, a game point on the screen, the picked
    // wall's handles on the screen ({ key: [x, y, x', y'] }: the handle and a point `units` along its drag axis), its state
    buildTools: () => Object.keys(BUILD_TOOLS), startBuild, buildTool: () => buildTool, startWallDrawing, stopWallDrawing,
    plainLook, isPlain: id => isPlain(roots.get(id)?.userData.source.added?.generated),
    // the group a piece is in: { id, locked, keys (its pieces' and buildings' keys, inner groups' too) } or null
    groupOf: id => { const r = roots.get(id), g = r && groupIndex.get(memberOf(r.userData.source));
                     return g ? { id: g.id, locked: g.locked, keys: liveKeys(g) } : null; },
    roomPicked: () => { const r = roomOfSelection(); return r && { walls: r.walls.map(w => w.userData.source.id), roof: r.roof?.userData.source.id ?? null }; },
    groundPanelText: () => sectionText('groundBox'),
    // looks from any piece (M4c): the picker, the eyedropper, a made piece's look changed, the catalogue read
    openLookPicker, closeLookPicker, startLookPick, lookPicking: () => lookPicking && { kind: lookPicking.kind },
    lookMode: () => (lookPicker?.isOpen ? lookPicker.state().kind : null), lookPickerState: () => lookPicker?.state() ?? null,
    // Cache everything's pictures (precache_pictures.js: plan, start, cancel, state) and how much the page's tables hold
    precachePictures, pageTables,
    setMadeLook: (id, kind, look) => setMadeLook(roots.get(id), kind, look),
    // a made wall's faces (the wall faces from any look plan): face X a side of a look (lookFromEntry's), or matched
    setWallFace: (id, X, look, side) => setWallFace(roots.get(id), X, look, side), matchFace: (id, X) => matchFace(roots.get(id), X),
    // a made piece's zone naming a game material by its path, or none (made_zone_wiring.js: one undo step, through the
    // record's rule), and what a zone names, its row as the Build lowers it and what each of its slots is drawn in
    setZoneMaterial: (id, zone, path, mapping = null) => zones.setZoneMaterial(id, zone, path, { setWall, mapping }),
    zoneMaterialOf: (id, zone) => zones.zoneMaterialOf(id, zone),
    // the zone rows a made piece's section shows (stage M4: zone_rows_wiring.js), the row picked and the picker's side
    zoneRowsState: () => [...document.querySelectorAll('#inspector .lightbox:not([hidden]) .facerow[data-zone]')]
      .filter(el => el.offsetParent !== null || el.closest('details:not([open]), #wallFaceRows:not([hidden])'))
      .map(el => ({ zone: el.dataset.zone, label: el.querySelector('.zonelabel')?.textContent ?? '', name: el.querySelector('.facename')?.textContent ?? '',
                    words: el.querySelector('.facewords')?.textContent ?? '', chip: el.querySelector('.zonechip')?.hidden === false ? el.querySelector('.zonechip').textContent : null,
                    reset: el.querySelector('.facereset')?.hidden === false, choose: el.querySelector('.zonechoose, .facechoose')?.hidden === false,
                    warn: el.querySelector('.zonewarn')?.hidden === false ? el.querySelector('.zonewarn').textContent : null,
                    on: el.classList.contains('on'), later: el.classList.contains('later'), folded: Boolean(el.closest('.zonefold')),
                    update: el.querySelector('.zoneupdate')?.hidden === false ? el.querySelector('.zoneupdate').textContent : null,
                    // (a face's Trims line, stage M3b: the button lit, and whether its line under it shows)
                    trims: el.querySelector('.trimseg button.on')?.dataset.trims ?? null, line: el.querySelector('.trimsline')?.hidden === false })),
    // the Body fold's Fragments choice: the button lit (null: as the look) and its words
    fragmentsState: () => { const el = document.querySelector('#inspector .lightbox:not([hidden]) .fragrow');
      return el && { value: el.querySelector('.fragseg button.on')?.dataset.value || null, words: el.querySelector('.fragwords')?.textContent ?? '' }; },
    zoneActive: () => zoneActive, pickerSide: side => lookPicker?.showSide(side),
    catalogued, lookFromEntry, storedLook,
    wallDrawing: () => wallDrawing && { look: wallDrawing.look.id, donor: wallDrawing.look.donor ?? null, room: wallDrawing.room, slab: wallDrawing.slab, roof: wallDrawing.roof, ground: wallDrawing.ground,
                                        ready: Boolean(wallDrawing.template && (!wallDrawing.roof || wallDrawing.roofTemplate)), drawing: Boolean(wallDrawing.start),
                                        last: wallDrawing.last ? { ...wallDrawing.last } : null },
    // (none while the piece's Texture mapping fold is open: its texture handles show instead)
    wallHandles: (units = TILE) => { const r = handleWall(), project = projector();
      return r && texturePicked?.id !== r.userData.source.id ? Object.fromEntries(wallHandlesNow(r).map(h => { const p = wallHandlePoint(h);
        const way = h.dir ?? h.along;      // (a gap's middle, dragged in the wall's plane: along the wall)
        return [h.key, [...project(p), ...project(way ? p.clone().addScaledVector(way, units) : p)]]; })) : {}; },
    rockPoint: () => (rockPoint ? { ...rockPoint, gizmo: pointGizmo.enabled, up: pointGizmo.showY } : null),
    rockCorners: () => [...rockCorners.entries()].map(([k, v]) => [k, v?.then ? 'asking' : v]),
    wallState: id => { const r = madeRoot(id); return r ? wallState(r) : null; },
    // a made piece's texture mapping (stage 4, design B): the surface picked while its fold is open, whether a handle
    // is dragged, its handles on the screen ({ picked, slide, turn, size: [x, y] or null, reach, corner }, null when
    // the fold is shut), and where the middle of one of its surfaces is drawn (to click it)
    texturePicked: () => (texturePicked ? { ...texturePicked } : null), textureDragging: () => Boolean(textureDrag),
    textureHandles: () => textureHandleScreens(), textureSurfaceAt: (role, side = null, ab = null) => textureSurfaceAt(role, side, ab),
    slabPanelText: () => sectionText('slabBox'),
    buildingsNow: () => buildingsFromVolumes().map(b => ({ name: b.name, floors: b.floors.map(f => f.boxes) })),
    // the map's surface below a point (game x, y, from z down: 4096 when not given), as the wall tool and the Add panel
    // find the floor, and as invisible floors read it (the game's collision once it has come). (One key each for this
    // and screenOf: a second, later in the list, took its place; review finding 34.)
    groundAt: (x, y, fromZ = 4096) => groundAt(x, y, fromZ),
    wallMeshReady: id => { const r = madeRoot(id); return Boolean(r && loaded(geometryCache, r.userData.source.mesh)); },
    addWallOpening, wallPanelText: () => sectionText('wallBox'),
    streamPieces: streamObjects.length, mission: () => missionIndex, missionPick: () => missionPickValue, headerMissions,
    missionMoves: () => [...missionMoves.values()], moveMissionGroup,
    // (a base spawn point: turned, given values, back as the map has it; SP6)
    editBaseSpawn, resetBaseSpawn, spawnEditShown: () => !$('spawnEdit').hidden, copySpawn, deleteSpawn, editSpawnCopy,
    spawnAddEntries, startSpawnPlacing, placeSpawn, spawnPlacing: () => spawnPlacing,
    // where a game point is drawn in the view's canvas (client pixels), for clicks at a tile
    clientAt,
    // a piece's size (the size tool plan): what its root holds, and a size given to every root of its actor about its
    // pivot, its pose kept, as one undo step (false: nothing changed)
    sizeOf: id => roots.get(id)?.userData.sizeBy ?? null,
    // a placed model (model_wiring.js): whether it is drawn in its own mesh (not its box), every placed one drawn so
    // (or missing: its box is all there is), its record's numbers, and the Add panel's Models tab
    // (the map maker's tools/mapmaking/surface_drop.py waits on this name: keep it)
    modelMeshReady: id => models.meshReady(roots.get(id)?.userData.source),
    modelsReady: () => [...roots.values()].filter(r => !r.userData.deleted && r.userData.source.added?.generated?.kind === 'model')
      .every(r => models.meshReady(r.userData.source) || models.entryOf(r.userData.source.added.generated.model.asset)?.missing),
    modelOf: id => { const o = roots.get(id)?.userData.source; return o?.added?.generated?.kind === 'model'
      ? { generated: structuredClone(o.added.generated), from: o.added.from, mesh: o.mesh, box: Boolean(roots.get(id).userData.modelBox) } : null; },
    modelsTab,
    // the asset library (asset_view.js, asset_library.js): the asset view (open(id), close(), info(), handlePoint(key),
    // gizmoPoint(), save(), undo(back)) and the Open window's Assets side; the material view (material_view.js:
    // openPictures(files), open(id), info(), edit(change), undo(back), save(), putPicture(role, file), close())
    assetView, assetWindow, materialView,
    // saved looks (saved_look_wiring.js, look_window.js; stage M6): the listing (list(), changed()), a look given to a
    // wall and those a look change takes (apply(root, row)), how many walls of what is open show one (here(row)), and the
    // Save as look window (save(root), open(id), state(), close())
    savedLooks, lookWindow,
    // a placed model's light (model_light.js, stage L3a): { baked, reason, words, parts, layout } as the last plan
    // decided it (in the Game look: lit by the last Build's light part by part, or live and why)
    modelLight: id => modelLight.hook(id),
    // a placed model that breaks (model_wreck.js, stage B2): info() (the placements whose wreck is shown, the rings of
    // those picked) and toggle(id, on) (Show the wreck)
    modelWreck,
    // the Size tool (size_tool.js): its handles on the screen, a typed dimension (game axis 0, 1, 2), Reset size, and why
    // what is picked isn't sized (null: it is)
    sizeHandles: () => sizeHandleScreens(), typedSize: (g, v) => typedSize(g, v), resetSize: () => resetSize(), sizeWhy: () => sizeWhy(),
    // every piece under a client point, nearest first: its id and its distance from the camera (a mirrored piece is
    // hit on its near face)
    hitsAt: (x, y) => pickAll(x, y).map(h => ({ id: h.object.userData.objectId, distance: h.distance })),
    sizePiece: (id, sizeBy) => {
      const r = roots.get(id), s = r?.userData.source;
      if (!r) return false;
      const list = [...roots.values()].filter(x => x.userData.source.actor === s.actor && x.userData.source.layer === s.layer
                                                  && x.userData.source.sourcePackage === s.sourcePackage);
      const size = sizeOrNull(sizeBy);
      return gizmo.transform(list, list.map(x => sizedMatrix(x.userData.source, unsizedActor(x.userData.source, x.matrix, x.userData.sizeBy ?? null), size)),
                             list.map(() => size), 'Size');
    },
    // (the mission objects' hooks before the Spawns view: a stream object picked by its stream and actor)
    setPickedMission: o => setPickedSpawn(o ? spawnKey(o.stream, o.actor) : null),
    pickedMission: () => { const e = spawnEntry(pickedSpawn); return e && e.layer !== 'base' ? { stream: e.stream, actor: e.record.actor } : null; },
    missionGizmo: () => ({ enabled: missionGizmo.enabled, axis: missionGizmo.axis, mode: missionGizmo.mode,
                           at: [missionProxy.position.x, missionProxy.position.z, missionProxy.position.y] }),
    missions: () => projectMissions, showMissions, missionsPanel,
    tileGrid: () => { updateTileGrid(true); return grid.children[0]?.userData ?? null; },
    // the cursor's floors as the project has them, the made slabs' own over them (map_grid.js storeysNow: [{ floor,
    // box, made, slab }], a turned slab's in steps)
    cursorStoreys: () => storeysNow(),
    // (the dialogs' keys and a state put on the map, for the browser checks: browser_editing.py)
    showPrepare, applyState,
    pick, changes, pickables, pieces, showPieces, library, setLibraryScope, libraryTemplate, setSnapMode, families: () => families, playArea,
    // prefabs (prefab plan stage P), for the browser smoke test
    prefabs: prefabTab, prefabApi, prefabRecords, savePrefab, choosePrefab, prefabClip,
    // the Open window on a side, 'maps' or 'prefabs' (the prefab menus plan), and the library store behind its Prefabs side
    showOpen, prefabLibrary,
    builderMode, builderDocument, builderRecords, saveBuilder, openPrefabDocument, applyPrefabDocument, goTo, keepRecovery,
    pasteSnapshot, snapshot, dirty, copySerial: () => copySerial,
    placementProblem: at => {
      if (!placing) return 'No placement';
      const target = dropTarget(placing.clip, at, placing.turns);
      return target ? prefabPlacementProblem(placing.clip, placeMove(placing.clip, target, placing.turns)) : 'No target';
    },
    gridNow: id => gridNow(roots.get(id)),
    groupList: () => [...groups.values()].map(g => ({ id: g.id, prefab: g.prefab ?? null, members: [...g.members.keys()] })),
    // lights (editor lights plan 4.6), for the browser smoke test
    lightRoots, lightsShown: () => lightsShown, setLightsShown, lightRecords, pickLight, lightPanel, setSolo, soloOn: () => soloOn,
    lightReach: () => reachNow, areaBindings: () => new Map(areaBindings), setBinding, lightShapes, derivedCopies: () => derivedCopies,
    // the selected light's drag handles: each one's value and screen point, and the light's
    lightHandles: () => { const project = projector();
      return handleDefs.map(h => ({ key: h.key, value: h.value, screen: project(h.at(h.value)), origin: project(h.origin) })); },
    lightDragging: () => Boolean(lightDrag),
    alignToGrid, alignToLevel, alignToGamePose, dropToSurface, chosenStorey: (x, y) => chosenStorey(x, y),
    collisionRead: () => (lineCollision ? !lineCollisionFailed : null),
    recipeOf: id => recipeOf(roots.get(id)?.userData.source),
    ladderEnds: id => ladderNow(roots.get(id)), ladderMarks,
    placing: () => placing && { name: placing.clip.name, fromList: Boolean(placing.entry), ghost: placing.ghost, turns: placing.turns, floor: placing.clip.floor },
    editState, projectState: () => stateKey(editState()), saveProject, fileDialog, highlight,
    // Clear map, the ground grid and landing zones (Clear map plan), for the browser smoke test
    clearPlan: keep => { const p = clearPlan(keep ?? null); return { pieces: p.pieces, lights: p.lights, landing: p.landing, script: p.script, deletable: p.originals.length,
                                                       editableLights: p.originalLights.length, boxes: p.boxes.length, outside: p.outside, lightsOutside: p.lightsOutside,
                                                       addedEffects: p.addedEffects.length, movedEffects: p.movedEffects.length }; },
    outsideBox: dims => outsideBox(dims),
    ownLandingCount: () => (data ? ownLandings(data).length : 0),
    gridTool: () => ({ on: gridTool, handles: gridHandles.visible ? gridHandles.children.map(h => h.children[0].userData.gridAxis) : [],
                       dims: [...data.tileGrid.dimensions] }),
    setGridTool, gridHandleAt: axis => { const v = gridHandleAt(axis); return [v.x, v.z, v.y]; },
    zoneGizmo: () => ({ enabled: zoneGizmo.enabled, shown: zoneGizmoHelper.visible, axis: zoneGizmo.axis, mode: zoneGizmo.mode,
                        dragging: zoneGizmo.dragging, at: [zoneProxy.position.x, zoneProxy.position.z, zoneProxy.position.y] }),
    clearMap, clearParts, showClearMap, cleared: () => cleared, clearedParts: () => clearedParts,
    // the Diagonal cover view (diagonal_wiring.js): on or off, the marks as it shows them, the project's own, the picked
    // (and the marks on some tiles picked, as clicks pick them),
    // and a tile's middle or one of its corner dots in game units (at the tile's floor height `z`), for a check to
    // click at with clientAt
    diagonalOn: () => diagonalOn, setDiagonalShown, pickedMarks, pickMarks, diagonalGizmo, diagonalHand: () => projectDiagonal,
    // the warning triangles drawn (KB-22: a mark a streamed level reworks), with their screen points, whether the
    // areas are drawn, and the canvas's tooltip now
    diagonalWarnings,
    diagonalMarks: () => marksNow(data, projectDiagonal, tileCorner(), diagonalCarried),
    diagonalPoint: (tile, z, corner = null) => {
      const m = middleOf(tile, tileCorner()), c = corner === null ? [0, 0] : CORNERS[corner];
      return [m[0] + c[0] * 0.42 * 96, m[1] + c[1] * 0.42 * 96, z + 3];
    },
    // the Patches view (patches_wiring.js): on or off (a level to pick with it), the view as it is (its row, list rows,
    // pieces' looks, outlines, panel and the piece panel's section), what a click at a screen point could pick, and a
    // level, change ({ level, id }'s id) or rework area picked as the list and a click pick them
    setPatchesShown, patches: () => patchesState(), patchPartsAt, pickPatchLevel: pickLevel, pickPatchChange: pickChange,
    pickPatchArea: pickArea,
    backgroundSound: () => projectBackgroundSound, lwrMapInfo: () => projectMapInfo, showMapSettings, mapSettings: () => mapSettingsState(),
    // the time of day (T-S1): the record, the map's own, what the view draws, the marker; a drag of the bar in one step
    timeOfDay: () => { const s = sunState(), r = renderer.domElement.getBoundingClientRect(), p = s.marker && new THREE.Vector3(...s.marker).project(camera);
                       return { ...s, markerAt: p ? [r.left + (p.x + 1) / 2 * r.width, r.top + (1 - p.y) / 2 * r.height] : null }; },
    dragTime: (time, heading) => { previewSun({ time, heading }); endSunEdit(true); },
    stage: () => stage, zones: () => zonesNow(), landingLines: () => landingLines,
    // the mission levels' own landings shown as zones (the EXALT missions plan, B2): each one's id, level, whether a
    // zone of the project's stands for it, and its zone
    levelZones: () => zoneState().levels.map(l => ({ id: l.id, level: l.level, zone: structuredClone(l.zone) })),
    groundGrid: () => ({ shown: groundGrid.visible, ...groundGrid.userData, ground: groundHeight() }), pickZone, pickedZone: () => pickedZone,
    lastClearMs: () => lastClearMs, landingLayer, setZones, setZonesShown, zonesOn: () => zonesOn,
    // each zone drawn: its id, its colour unpicked (a number) and the missions' mark beside its number (EXALT, M) or none
    zoneMarks: () => landingLayer.children.filter(g => g.userData.zoneColor !== undefined)
      .map(g => ({ id: g.userData.zoneId, color: g.userData.zoneColor, mark: g.userData.zoneMark ?? null })),
    normalZones: () => normalZones, setNormalZones,
    // the Spawns view (spawns plan, SP3): the entries drawn now, with where each marker stands and its screen point
    spawnLayer, spawnsOn: () => spawnsOn, setSpawnsShown, normalSpawns: () => normalSpawns, setNormalSpawns, showSpawn,
    pickedSpawn: () => pickedSpawn, pickSpawn: key => setPickedSpawn(key), spawnRules: () => spawnRulesData, bombHelperFix,
    projectSpawnRules: () => projectSpawnRules, setSpawnRule,
    spawns: () => { const project = projector(), shown = new Set(spawnLayer.children.map(m => m.userData.spawn ?? m.userData.spawnBox));
      return spawnEntriesNow.map(e => ({ key: e.key, layer: e.layer, stream: e.stream, kind: e.record.kind, role: e.record.role ?? null,
        group: e.record.group ?? null, actor: e.record.actor, marked: shown.has(e.key), at: spawnAt(e), screen: project(gameToView(markerAt(e))),
        marker: markerAt(e), model: modelShown(e),
        deleted: spawnDeleted(e), box: e.record.kind === 'noSpawn' || sizedByBox(e.record) ? spawnBoxNow(e) : null })); },
    // a no-spawn volume's face handles (the Buildings view's six): where each is on screen, null when none show
    spawnVolumeHandles: () => { const e = spawnVolumeHandle(), b = e && spawnBoxNow(e), project = projector();
      return b ? Object.fromEntries(FACES.map(([key]) => [key, project(gameToView(handlePoint(b, key)))])) : null; },
    // what a click at a screen point could pick of the spawns: the markers near it and the no-spawn volumes' boxes (in
    // the Spawns view those the ray goes into, in the normal view those with an edge near it), each by its key
    spawnPicksAt: (x, y) => ({ markers: spawnMarkersAt(x, y).map(m => m.key), boxes: spawnBoxesAt(x, y).map(b => b.key) }),
    spawnEdits: () => [...missionMoves.values()].map(m => structuredClone(m)),
    spawnPanelText: () => ($('spawnPanel').hidden ? null : { title: $('spawnTitle').textContent, info: $('spawnInfo').textContent,
                                                             edit: $('spawnEdit').hidden ? null : $('spawnEdit').innerText }),
    // the EXALT view (the EXALT missions plan and its stages plan): on or off and its row, the markers picked (several:
    // D-1), a stage's points picked, a hold area's floor tiles (Part C), its values, an array's edits, the list's model
    // (exalt_list.js) and its rows, its place modes
    exaltOn: () => exaltOn(), exaltServed: () => exaltServed(), setExaltShown, exaltRowShown: () => !$('editExalt').hidden,
    // (the EXALT part whose model a click there picks in the normal view, or null: spawns_wiring.js exaltModelAt)
    exaltModelAt: (x, y) => exaltModelAt(x, y),
    spawnPicks: () => [...spawnPicks], pickSpawns, togglePick, pickWaveSet, pickedWaveSet: () => pickedWaveSet,
    editLevel, holdTiles: key => holdTilesOf(spawnEntry(key)).map(f => f.tile), copyPicks, deletePicks, mirrorPicks, turnPicks,
    exaltList: () => { const l = exaltListNow(); return l && { stream: l.stream, kind: l.kind, added: l.added, missing: l.missing,
      parts: l.parts.map(p => ({ id: p.id, ok: p.ok, optional: p.optional, state: p.state, actors: p.actors })),
      stages: l.stages.map(s => ({ key: s.key, words: s.words, colour: s.colour, when: s.when, units: s.units, usual: s.usual, count: s.count,
                                   ok: s.ok, actors: s.actors, added: s.added })) }; },
    startExaltPlacing,
    // the list's rows as drawn: a part's or a stage's words, its state or count, its button, whether it warns, is picked
    exaltFlyout: () => [...$('exaltFlyout').querySelectorAll('.exaltrow')].map(r => ({
      part: r.dataset.part ?? null, stage: r.dataset.stage ?? null, text: r.querySelector('.exaltname')?.innerText.replace(/\s+/g, ' ').trim() ?? '',
      count: r.querySelector('.tickval')?.textContent ?? null, button: r.querySelector('button')?.textContent ?? null,
      warn: r.classList.contains('short'), on: r.classList.contains('on'), width: $('exaltFlyout').closest('.viewrows')?.offsetWidth ?? null })),
    setSpawnFilter: (family, on) => { setSpawnFilters({ ...spawnFilters, [family]: on }); syncSpawnFilters(); refreshSpawnMarkers(); },
    // the Effects view (effects and sounds plan, FX1): each marker's record id, where it stands (game units), its
    // screen point and whether it is a copy the Build makes with a piece
    effectsOn: () => effectsOn, setEffectsShown, pickEffect, pickedEffect: () => pickedEffect, effectShapes,
    // the Wave preview (FX2): what plays, how far it has got and why it failed
    playWave: wave => { const r = effectRoots.get(pickedEffect)?.userData.source; if (r) playWave(r, wave); }, stopWave,
    // effects and sounds edited (FX3): each root's state, the normal view's switch, keep where it is
    likenessPane: () => ({ shown: likenessPane.shown ? likenessPane.shown.source.system : null, hidden: $('likenessPane').hidden,
      particles: likenessPane.shown?.likeness.count() ?? 0 }), ghostLikenesses: () => ghostLikenesses.filter(g => !g.idle).length,
    likenessState: () => ({ on: likenessOn, effects: likenesses.size, particles: likenessCount, thin: likenessThin,
      drawn: [...likenesses].filter(([, k]) => k.likeness.group.visible).map(([owner]) => owner.userData.source?.id ?? null) }), setLikeness,
    // the likenesses stepped by `dt` seconds, as each frame steps them (a headless page draws no frames of its own:
    // perf_probe.py steps them before it times a frame)
    stepLikenesses: dt => stepLikenesses(dt),
    // one effect's likeness, emitter by emitter (effects_preview.js describe)
    likenessOf: id => { const k = likenesses.get(effectRoots.get(id)); return k ? k.likeness.describe() : null; },
    effectRoots, effectState: id => { const r = effectRoots.get(id); return r && { id, kind: r.userData.source.kind, added: Boolean(r.userData.source.added),
      deleted: r.userData.deleted, moved: Boolean(r.userData.edit), stays: r.userData.stays, gone: Boolean(r.userData.derivedGone), visible: r.visible,
      at: (v => [v.x, v.z, v.y])(new THREE.Vector3().setFromMatrixPosition(r.matrix)), viewOnly: effectViewOnly(r.userData.source, 'move'),
      // its values (FX5), as the project keeps them, and its record as edited
      values: r.userData.values ? structuredClone(r.userData.values) : null, now: effectNow(r) }; },
    setNormalEffects, normalEffects: () => normalEffects, setEffectStays: (id, on) => { const r = effectRoots.get(id); if (r) setEffectStays(r, on); },
    seekWave: t => { if (wavePlayer) wavePlayer.audio.currentTime = t; },
    wave: () => wavePlayer && { wave: wavePlayer.wave, record: wavePlayer.record, state: wavePlayer.state, why: wavePlayer.why,
                                time: wavePlayer.audio.currentTime, duration: wavePlayer.audio.duration, paused: wavePlayer.audio.paused, volume: wavePlayer.audio.volume },
    effectMarkers: () => { if (effectsDirty) refreshEffects(); const project = projector();
      return effectMarkers.map(m => ({ id: m.userData.record.id, kind: m.userData.record.kind, derived: Boolean(m.userData.derived),
                                       added: Boolean(m.userData.record.added),
                                       ...(w => ({ at: [w.x, w.z, w.y], screen: project(w) }))(m.getWorldPosition(new THREE.Vector3())) })); },
    zoneHit: (x, y) => zoneHit(x, y), movedLandingActors: () => [...movedLandingActors()],
    // the map's one Skyranger (skyranger_wiring.js): where it stands, the project's record, its panel as shown, the
    // Skyranger pieces the view hides, its gizmo's handle on the screen, the flights read
    skyranger: () => ({ place: skyrangerPlaceNow(), record: projectSkyranger, panel: $('skyrangerPanel').hidden ? null
      : { chip: $('skyrangerChip').textContent, back: !$('skyrangerBack').disabled, info: $('skyrangerInfo').textContent,
          flight: $('skyrangerFlight').value, options: [...$('skyrangerFlight').options].map(o => [o.value, o.textContent]),
          line: $('skyrangerLine').textContent, shown: $('skyrangerShown').checked,
          notes: $('skyrangerNotes').hidden ? null : $('skyrangerNotes').textContent },
      hidden: [...skyrangerHidden()], flights: skyrangerFlights()?.length ?? null }),
    // a zone's own flight (stage 2): where its ship lands, its flight, the landing panel's Flight row as shown, drawn
    zoneFlight: (id = pickedZone) => {
      const f = skyrangerZoneFlight(id);
      return f && { first: f.first, place: f.place, flight: f.flight, row: !$('landingFlightRow').hidden, value: $('landingFlight').value,
                    options: [...$('landingFlight').options].map(o => [o.value, o.textContent]), line: $('landingFlightLine').hidden ? null : $('landingFlightLine').textContent,
                    drawn: Boolean(skyrangerZoneShip()), notes: $('landingNotes').hidden ? null : $('landingNotes').textContent };
    },
    skyrangerGizmo: () => ({ enabled: skyrangerGizmo.enabled, axis: skyrangerGizmo.axis, mode: skyrangerGizmo.mode, dragging: skyrangerGizmo.dragging,
                             at: [skyrangerProxy.position.x, skyrangerProxy.position.z, skyrangerProxy.position.y] }),
    // for the browser smoke test: floor pieces (each carrying actor's kind, and the floor stamps' supports), the
    // screen point of a game point, building-floor listings and the overlay
    floorPieces: () => { const f = floorData(); return { kinds: Object.fromEntries(f.kinds), supports: [...f.stamps.values()].map(v => [v.actor, v.support]) }; },
    screenOf: clientAt,
    // box select, for the browser smoke test
    boxesShown: () => boxesShown, setBoxesShown, pickVolumeEdge,
    ownSelected: () => [...ownSet].map(b => b.name), ownEdge: (x, y) => pickBoxEdge(x, y)?.own?.userData.own.building.name ?? null,
    ownBoxes: () => ownVolumeLayer.children.filter(c => c.userData.own).map(c => ({ building: c.userData.own.building.name, floor: c.userData.own.floor, box: c.userData.own.box,
                                                                                 van: Boolean(c.userData.own.building.van), moved: Boolean(c.userData.own.moved),
                                                                                 copy: Boolean(c.userData.own.building.copyOf) })),
    lightsOn: () => lightsOn, normalLights: () => normalLights, setNormalLights, setNormalView,
    pickBox: () => pickBox && [...pickBox], pickTool: () => pickTool, setPickTool, takePickBox, pickHits: () => pickHits.map(c => c.id),
    setPickBox: box => { setPickBoxValue([...box]); setPickToolValue(false); refreshPickBox(true); },
    pieceBox: id => (roots.get(id) ? boxOf(roots.get(id))?.slice() ?? null : null),
    pickMoveHandle: () => (pickBox ? projector()(gameToView(pickMovePoint())) : null),
    pickFaceHandle: key => (pickBox ? projector()(gameToView(handlePoint(pickBox, key))) : null),
    // the Buildings view, for the browser smoke test
    buildings: () => buildings, allBuildings, volumeRoots, volumesOn: () => volumesOn, setVolumesShown, volumeBox, addVolumes, newBuilding, setVolumeTool,
    volumeHandle: key => { const r = volumeRoots.get(selected); return r ? projector()(gameToView(handlePoint(volumeBox(r), key))) : null; },
    ownPicked: () => ownPicked?.userData.own ?? null,
    // the map's own buildings made editable (map buildings plan), for the browser smoke test
    savedBuildings, restoreMapBuildings, copyVolumes, pasteVolumes, deleteVolumes, clipboard: () => clipboard,
    mapEdits: () => { const e = mapEdits(); return { changed: [...e.changed], gone: [...e.gone] }; },
    putVolume: (id, box) => { const r = volumeRoots.get(id); recordVolumes([r], () => setVolumeBox(r, box)); },
    listingsNow: id => roots.get(id) && listingsNow(roots.get(id)), floorTiles: () => floorTileLayer && floorTileLayer.userData.tiles.length,
    project: () => project && { id: project.doc.id, name: project.doc.name, revision: project.revision, dirty: dirty(), carried: project.carried, doc: project.doc },
    // this page's session (its drafts for recovery are kept under it) and its last build status (the document checks)
    session: SESSION, lastBuild: () => lastBuild };
}
