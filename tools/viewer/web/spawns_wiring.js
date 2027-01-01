// The Spawns view and the mission objects' moves (refactor stage P6; editor spawns plan, SP3 to SP9; mission types
// plan, Part E; spawns_view.js makes the markers and says what each record is, spawn_rules.js what the game does with
// a spawn point). The base map's spawn points, the objects of the streams the header's mission streams, an added
// bomb's donor objects and an LWR patch's spawn points are drawn as markers. Here:
// - the view on or off (setSpawnsShown, setNormalSpawns) and its families' flyout; a marker picked (setPickedSpawn,
//   spawnClick), shown from the build window (showSpawn), kept one size on screen;
// - the markers drawn (refreshSpawnMarkers), the picked one's panel (spawnPanel) and its controls (turns, values,
//   Copy, Delete, back as the map has it);
// - the project's moves and edits of them (missionMoves: a stream object's group moved; a base pod, Meld point,
//   drop-in point or no-spawn volume moved, turned, given values or deleted; a copy), each one undo step, and what
//   the project records of them (missionOverrides, spawnCopyRecords);
// - the picked marker's gizmo, whose arrows move it by whole tiles and levels (a no-spawn volume's in the Snap
//   setting's steps, as a box's: the game reads a volume as it stands, F-125);
// - a spawn point added from the Add panel (spawnAddEntries, startSpawnPlacing, placeSpawn);
// - the project's spawn rule (Scripted drop-ins land where placed) and what the install does with spawn points
//   (loadSpawnRules);
// - the EXALT view (the EXALT missions plan; exalt_wiring.js has its switch, list, place modes and panel sections: an
//   added mission's parts drawn once placed, exaltHidden; a reinforcement point in its stage's colour, pointColours;
//   the list's place modes take the next click, exaltPlace; a point added to a stage as an array is, the EXALT stages
//   plan): the same
//   markers, gizmo and panel, showing an EXALT level's parts alone (spawns_view.js exaltPart) where the Spawns view
//   shows the rest (the normal view's switch shows both): a hold area drawn as its box tinted by its order and sized by the Buildings view's face handles
//   (boxEdit), its values, an array's number, an array deleted or added (stream_records.js the records); several
//   markers picked (spawnPicks; spawn_selection.js the selection's controls) moved as one by the gizmo (movedPicks);
// - the EXALT parts drawn as their models (exalt_models.js): a capture point and an array, in every view once they
//   stand in the map, a click on one in the normal view picking it as a piece (exaltModelAt), the tile grid round the
//   picked ones (exaltPickedRoots).
//
// createSpawnsWiring takes what it needs of app.js as one argument object, when app.js makes it: the camera, the
// renderer and the scene, the Landing zones view's functions (its layer's rule among them), the other views' switches,
// the header's missions and the Effects view's number field. Its own state is inside it (the gizmo's drag); what other
// areas read or set (the Normal button's switch, the families shown,
// the moves and their drag, the entries drawn, the install's rules, a spawn point being placed, the zone described)
// is editor_state.js's.
import * as THREE from 'three';
import { ask } from './api.js';
import { LEVEL, PL, QUARTER, TILE } from './constants.js';
import { onHub } from './edit_hub.js';
import { activeMapId, builderMode, clearedParts, data, effectsOn, families, lightsOn, missionDragView, missionIndex, missionMoves,
         missionPickValue, nextCopySerial, normalSpawns, pickedSpawn, pickedWaveSet, pickedZone, pieces, placing,
         projectPatches, projectSpawnRules, roots, selected, setMissionDragView, setMissionMovesValue, setNormalSpawnsValue,
         setPickedSpawnValue, setPickedWaveSet, setPlaceBanner, setProjectSpawnRules, setSpawnEntriesNow, setSpawnFilters, setSpawnPicks,
         setSpawnPlacing, setSpawnRulesData, setSpawnsModeValue, setSpawnsOn, setSpawnZonePick, snapMode, spawnEntriesNow,
         spawnFilters, spawnPicks, spawnPlacing, spawnRulesData, spawnsMode, spawnsOn, spawnZonePick, streamSet, volumesOn,
         zonesOn } from './editor_state.js';
import { scaleMarker } from './lights_view.js';
import { uuid, validSpawnRules } from './project.js';
import { mirroredYaw } from './mirror_rules.js';
import { consumerWords, fromWords, useLines } from './spawn_rules.js';
import { addFacingPointer, addPlace, addTemplate, baseEditWords, donorTemplate, boxMiddle, boxWords, copyEntry, copyMarkerRecord,
         copyRecord, copyTemplateWhy, deletedEntry, editCopy, editSpawn, exaltPart, exaltStreams, FAMILIES, familyOf,
         HOLD_TINTS, identityLines, KINDS, levelOf, makeSpawnBox, makeSpawnMarker, NEW_VOLUME, paintSpawnMarker, recordBox,
         ringSpawnMarker, shownEntries, SPAWN_COPY_KINDS, SPAWN_MARKER_SIZE, SPAWN_VALUE_KEYS, spawnEditable, spawnKey,
         spawnMoveWords, spawnNamed, spawnOverride, spawnRecords, titleOf, volumePasteDelta, volumePlace } from './spawns_view.js';
import { addedArray, addedPoint, addedRecord, arrayNumbers, heldMove, isCapturePoint, movedAdded, sizedByBox, streamEntry,
         streamOverride } from './stream_records.js';
import { pointStages, setDestinations, unplacedHolds } from './exalt_list.js';
import { follow, landingUsed } from './spawns.js';
import { forget, recall, remember } from './storage.js';
import { plural, short, text } from './dom_words.js';
import { isStream } from './piece_records.js';
import { patchesDropped } from './clear_parts.js';
import { levelOff } from './patch_rules.js';
import { gameToView } from './handles.js';
import { createViewGizmo } from './view_gizmo.js';
import { createExaltModels } from './exalt_models.js';
import { stepsOf } from './snap_steps.js';

export function createSpawnsWiring({ $, boxEdgeAt, buildRoot, camera, controls, copyPicks, cutaway, exaltHidden, exaltPlace, exaltSection, flashHint, floorStays, gizmo,
                                    groundAt, groundHeight, headerMission, headerMissions, lightButton, markersDrawn,
                                    mirrorPicks, movedMatrix, numberField, pick, picksClip, picksPanel, pickZone, pointColours,
                                    projectsAvailable, rayAt, renderer, restingHint, select, setEffectsShown,
                                    setLightsShown, setVolumesShown, setZonesShown, showLandingLayer, stopPickBox,
                                    tileCorner, world, zoneHit, zoneState }) {
  // ---------------------------------------------------------------- spawn points and objectives (spawns plan, SP3)
  // The Spawns view (Shift+U, the rail's button) and the Normal button's "Spawn points and objectives" switch draw one
  // list of markers (spawns_view.js spawnRecords): the base map's spawn points (export 33), the objects of the streams
  // the header's mission streams, an added bomb's donor objects, an LWR patch's spawn points. A click on one opens its
  // panel (spawnPanel): what it is, its values and where each comes from, its group, what uses it and what it uses, and
  // what the game does with it (spawn_rules.js, from /maps/<id>/spawn-rules.json). In the view a click picks a marker,
  // or a landing zone to describe it, or lets the picked one go, never a piece; in Normal with the switch on, a marker
  // is picked ahead of the piece behind it. A stream object's arrows move its group by whole tiles (mission types plan,
  // Part E: missionMoves). The switch replaced View options' Mission objects (decision D2): a saved choice carries over.
  const NORMAL_SPAWNS = 'workshop.normalSpawns', SPAWN_FILTERS = 'workshop.spawnFilters';
  {
    const old = recall('workshop.missionObjects');
    if (old !== null && recall(NORMAL_SPAWNS) === null) remember(NORMAL_SPAWNS, old === '0' ? '0' : '1');
    forget('workshop.missionObjects');
  }
  setNormalSpawnsValue(recall(NORMAL_SPAWNS) === '1');
  const spawnLayer = new THREE.Group(); world.add(spawnLayer);
  spawnLayer.visible = false;
  setSpawnFilters((() => { try { return JSON.parse(recall(SPAWN_FILTERS) || '{}') || {}; } catch { return {}; } })());
  // (the families shown, spawnFilters, and the picked marker's key, pickedSpawn: editor_state.js)
  // (a landing zone picked in the Spawns view, described only (decision D3), spawnZonePick: editor_state.js)
  // (what the install does with spawn points (spawn-rules.json), read as a map opens, spawnRulesData: editor_state.js)
  // (spawnRecords' entries for the mission the header shows, spawnEntriesNow: editor_state.js)
  const spawnsAvailable = () => Boolean(data) && data.scope === 'map' && !data.preview && !builderMode;
  const spawnsShown = () => spawnsAvailable() && (spawnsOn || (normalSpawns && !volumesOn && !lightsOn && !zonesOn && !effectsOn));
  // the normal view: no view of its own on
  const normalView = () => spawnsAvailable() && !spawnsOn && !volumesOn && !lightsOn && !zonesOn && !effectsOn;
  // whether the picked marker shows: where the markers do, or in the normal view an EXALT part drawn as its model, which
  // a click picks there as a piece (9 December 2026: exaltModelAt; modelsNow, the EXALT parts drawn as models)
  let modelsNow = [];
  const pickShown = () => spawnsShown() || (normalView() && Boolean(pickedSpawn) && modelsNow.some(e => e.key === pickedSpawn));
  // A mission's objects moved in their streams (mission types plan, Part E): `${stream}|${actor}` -> {stream, actor,
  // location, rotation}, saved as overrides of `level: "stream"` (the stream as the package). The Build moves each in
  // place in the variant's copy of the stream. An object moves with its group (a capture point with its volume, a bomb
  // or a power node with its button, emitters, rebuild volume and, for the bomb, its helper point), by whole tiles and
  // levels, one undo step a drag. The key is the marker's (spawnKey).
  // The base map's pods, Meld points and drop-in points the project edits (the editor spawns plan, SP6) are kept here
  // too, as `base|${actor}` -> {stream: null, actor, location, rotation, spawn}: where each stands and faces now and the
  // values it changes (spawns_view.js editSpawn), saved as overrides of `level: "base"`. Each moves alone, by whole tiles
  // and levels, a drop-in point turns by quarters in its panel, and each takes its values there; the Build edits it in place.
  // (missionMoves, and missionDragView while a drag lasts: editor_state.js)
  const missionKey = (stream, actor) => spawnKey(stream, actor);
  const missionMoveOf = (stream, actor) => (missionDragView ?? missionMoves).get(missionKey(stream, actor));
  const missionAt = (stream, o) => missionMoveOf(stream, o.actor)?.location ?? o.location;
  // a stream's mission objects: a stream of the export's, else the donor stream an added kind takes them from
  const streamObjects = stream => data?.streams?.[stream]?.missionObjects
    ?? Object.values(data?.donors ?? {}).find(d => d.stream === stream)?.missionObjects ?? [];
  function missionMembers(stream, o) {
    const objects = streamObjects(stream);
    return o.group ? objects.filter(x => x.group === o.group) : [o];
  }
  // (a level object's: its place, box, values or delete, stream_records.js streamOverride; an array added is an added
  // record, spawnCopyRecords)
  function missionOverrides() {
    return [...missionMoves.values()].filter(m => m.stream !== 'copy' && !m.added).map(m => (m.stream === null ? spawnOverride(data.name, baseSpawnOf(m.actor), m)
      : streamOverride(streamObjects(m.stream).find(o => o.actor === m.actor) ?? null, m)));
  }
  // the project's copies of the map's pods and Meld points (SP7), and the arrays and reinforcement points it adds to a
  // mission's level (F1; the EXALT stages plan, A2), as its added records
  const spawnCopyRecords = () => [...missionMoves.values()].filter(m => m.stream === 'copy' || m.added)
    .map(m => (m.added ? addedRecord(m) : copyRecord(data.name, m)));
  // an added array's or point's template: the level's array or drop-in point it copies
  const addedTemplateOf = m => (m?.added ? streamObjects(m.stream).find(o => o.actor === m.added.from) ?? null : null);
  // a base spawn point's record (export 33), but a landing's
  const baseSpawnOf = actor => (data?.spawns ?? []).find(r => r.actor === actor && !r.landing) ?? null;
  const spawnFamilyBuilds = () => Boolean(families?.families?.spawn?.builds);
  // The moves with an object's group shifted by `delta` (game units): a member back at its own place is no move. A base
  // spawn point (stream null) moves alone.
  function movedMissions(stream, actor, delta, from = missionMoves) {
    if (stream === null) return editedSpawns(actor, { delta }, from);
    if (stream === 'copy') return editedCopies(actor, { delta }, from);
    const next = new Map(from), k0 = missionKey(stream, actor), added = from.get(k0);
    if (added?.added) { const t = addedTemplateOf(added); if (t) next.set(k0, movedAdded(added, t, { delta })); return next; }
    const o = streamObjects(stream).find(x => x.actor === actor);
    if (!o) return next;
    // (each member's edit moved, its box and values kept: stream_records.js streamEntry)
    for (const m of missionMembers(stream, o)) {
      const k = missionKey(stream, m.actor), entry = streamEntry(stream, m, from.get(k) ?? null, { delta });
      if (entry) next.set(k, entry); else next.delete(k);
    }
    return next;
  }
  // A hold area's capture point (the encoder, the transmitter: stream_records.js isCapturePoint) picked alone moves by
  // itself within its area, by whole tiles and levels, with the rest of its group but the volume (its camera point,
  // which the script looks at and lifts the fog round: F-335); the volume's own arrows move the whole area (8 December
  // 2026). In a level object's stream, not an added array's.
  const capturePointIn = (stream, o) => Boolean(stream) && stream !== 'copy' && isCapturePoint(o);
  // the box of the hold area whose capture point is `o`, as the moves `from` leave it ([x0, y0, z0, x1, y1, z1]), or null
  function holdBoxOf(stream, o, from = missionMoves) {
    const v = streamObjects(stream).find(x => x.group === o.group && x.role === 'volume' && sizedByBox(x));
    const m = v ? from.get(missionKey(stream, v.actor)) : null, b = v ? recordBox(v) : null;
    if (!b || m?.box || !m) return m?.box ?? b;
    return b.map((val, k) => val + m.location[k % 3] - v.location[k % 3]);
  }
  // what a hold area's capture point takes up now (the drag's, the project's, else the level's place; its model's box
  // across, else its place), [x0, y0, z, x1, y1, z], for its sides' drags (buildings_wiring.js: a side stops at it);
  // null for a box that holds none
  function capturePointAt(e) {
    const o = e?.record.group ? streamObjects(e.stream).find(x => x.group === e.record.group && isCapturePoint(x)) : null;
    if (!o) return null;
    const at = missionAt(e.stream, o), point = spawnEntry(missionKey(e.stream, o.actor)), b = point ? modelBox(point, at) : null;
    return b ? [b[0], b[1], at[2], b[2], b[3], at[2]] : [at[0], at[1], at[2], at[0], at[1], at[2]];
  }
  // The moves with capture point `o` moved by `delta` held inside its area by its model's footprint (heldMove), in the
  // Snap setting's steps, with its group but the volume.
  function movedCapture(stream, o, delta, from = missionMoves) {
    const k0 = missionKey(stream, o.actor), at = from.get(k0)?.location ?? o.location, e = spawnEntry(k0);
    const s = stepsOf(snapMode), foot = e && modelled(e) ? exaltModels.footprint(e, rotationNow(e)) : null;
    const d = heldMove(at, holdBoxOf(stream, o, from), delta, { step: s.across ? [s.across, s.across, s.up] : null, foot, level: LEVEL });
    const next = new Map(from);
    for (const m of missionMembers(stream, o)) {
      if (m.role === 'volume') continue;
      const k = missionKey(stream, m.actor), entry = streamEntry(stream, m, from.get(k) ?? null, { delta: d });
      if (entry) next.set(k, entry); else next.delete(k);
    }
    return next;
  }
  // what goes with a capture point when it moves alone, in words: ", with its camera point"
  function withWords(stream, o) {
    const rest = missionMembers(stream, o).filter(m => m.role !== 'volume' && m.actor !== o.actor);
    return rest.length === 1 && rest[0].role === 'camera' ? ', with its camera point' : rest.length ? `, with ${plural(rest.length, 'part')} of its group` : '';
  }
  // the picked marker's drag: a capture point within its area, anything else with its group
  const movedPicked = (e, delta) => (capturePointIn(e.stream, e.record) ? movedCapture(e.stream, e.record, delta)
    : movedMissions(e.stream, e.record.actor, delta));
  // The moves with every marker picked moved by `delta` (game units), each group once (a mission group in the
  // selection moves whole; spawn_selection.js picks them): the gizmo's drag of several (D-1). Those that don't move (a
  // Long War patch's point, the evac, a deleted one) stay.
  function movedPicks(delta, from = missionMoves, keys = spawnPicks) {
    let next = new Map(from);
    const done = new Set();
    for (const key of keys) {
      const e = spawnEntry(key);
      if (!spawnMovable(e)) continue;
      const g = e.record.group && ['stream', 'donor'].includes(e.layer) ? `${e.stream}|${e.record.group}` : key;
      if (done.has(g)) continue;
      done.add(g);
      next = movedMissions(e.stream, e.record.actor, delta, next);
    }
    return next;
  }
  // A level object's edit after a change of its box, values or delete (stream_records.js streamEntry; an added array's
  // number, movedAdded), as moves.
  function editedLevel(stream, actor, change, from = missionMoves) {
    const next = new Map(from), k = missionKey(stream, actor), m = from.get(k);
    if (m?.added) { const t = addedTemplateOf(m); if (t) next.set(k, movedAdded(m, t, { array: change.values?.array, stage: change.stage })); return next; }
    const o = streamObjects(stream).find(x => x.actor === actor);
    if (!o) return next;
    const entry = streamEntry(stream, o, m ?? null, change);
    if (entry) next.set(k, entry); else next.delete(k);
    return next;
  }
  // One undo step: a level object's box, values or delete changed (the EXALT view's panel and face handles; the test's
  // way in), or several at once (`changes`: [[stream, actor, change]], a hold area put first with the other second); the
  // hint says what changed.
  function editLevel(changes, hint) {
    const before = new Map(missionMoves);
    let after = before;
    for (const [stream, actor, change] of changes) after = editedLevel(stream, actor, change, after);
    if (stateKeyOf(after) === stateKeyOf(before)) return false;
    gizmo.record({ label: 'Change mission object', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    if (hint) flashHint(hint);
    return true;
  }
  // A box sized by a face handle (buildings_wiring.js, the picked no-spawn volume's or hold area's): the moves it gives,
  // drawn while the face is dragged, and one undo step at the release.
  function boxEdited(e, box) {
    return e.layer === 'copy' ? editedCopies(e.record.actor, { box }) : e.layer === 'base' ? editedSpawns(e.record.actor, { box })
      : editedLevel(e.stream, e.record.actor, { box });
  }
  function boxEdit(e, box) {
    const hint = `${e.record.kind === 'noSpawn' ? 'No-spawn volume' : 'Hold area'} ${boxWords(box)}`;
    return e.layer === 'copy' ? editSpawnCopy(e.record.actor, { box }, hint) : e.layer === 'base' ? editBaseSpawn(e.record.actor, { box }, hint)
      : editLevel([[e.stream, e.record.actor, { box }]], hint);
  }
  // A project saved before export 33 moved the bomb without its helper point (F-124; decision D6): the helper gets the
  // group's move where every other part of the bomb shares one offset and the helper has none. Returns the moves with
  // it added, or null when nothing needs it.
  function bombHelperFix(moves = missionMoves) {
    let next = null;
    for (const stream of new Set([...moves.values()].map(m => m.stream))) {
      const parts = streamObjects(stream).filter(o => o.group === 'bomb');
      const helpers = parts.filter(o => o.role === 'point'), others = parts.filter(o => o.role !== 'point');
      if (!helpers.length || !others.length || helpers.some(h => moves.has(missionKey(stream, h.actor)))) continue;
      const offsets = new Set(others.map(o => { const m = moves.get(missionKey(stream, o.actor));
        return (m ? m.location.map((v, i) => v - o.location[i]) : [0, 0, 0]).map(v => Math.round(v * 10) / 10).join(','); }));
      if (offsets.size !== 1) continue;
      const delta = [...offsets][0].split(',').map(Number);
      if (delta.every(v => !v)) continue;
      next = next ?? new Map(moves);
      for (const h of helpers) next.set(missionKey(stream, h.actor), { stream, actor: h.actor,
        location: h.location.map((v, i) => Math.round((v + delta[i]) * 1000) / 1000), rotation: (h.rotation ?? [0, 0, 0]).map(v => Math.round(v)) });
    }
    return next;
  }
  // The streamed pieces of the moved objects (a power node's mesh, the bomb's) drawn where they stand now.
  function placeStreamRoots() {
    const moves = missionDragView ?? missionMoves;
    for (const root of roots.values()) {
      const s = root.userData.source;
      if (!isStream(s)) continue;
      const key = missionKey(s.stream ?? s.sourcePackage, s.actor);
      root.userData.unplacedHold = hiddenHolds.has(key);
      const m = moves.get(key);
      if (!m && !root.userData.streamMoved) continue;
      root.matrix.copy(m ? movedMatrix(s, m.location, m.rotation) : new THREE.Matrix4().fromArray(s.matrix));
      root.matrixWorldNeedsUpdate = true;
      root.userData.streamMoved = Boolean(m);
    }
  }
  let hiddenHolds = new Set();
  function setMissionMoves(next) {
    setMissionMovesValue(next); setMissionDragView(null);
    const hidden = unplacedHolds(data?.streams, next);
    const changed = hidden.size !== hiddenHolds.size || [...hidden].some(k => !hiddenHolds.has(k));
    hiddenHolds = hidden;
    placeStreamRoots();
    if (changed) cutaway();
    refreshSpawnMarkers(); placeMissionGizmo();
  }
  // The edits with a base spawn point's changed (spawns_view.js editSpawn: delta, turn, spawn values).
  function editedSpawns(actor, change, from = missionMoves) {
    const o = baseSpawnOf(actor), next = new Map(from), k = missionKey(null, actor);
    if (!o) return next;
    const entry = editSpawn(o, from.get(k) ?? null, change);
    if (entry) next.set(k, entry); else next.delete(k);
    return next;
  }
  // One undo step: a base spawn point turned or given values (its panel's controls; also the test's way in).
  function editBaseSpawn(actor, change, hint) {
    const before = new Map(missionMoves), after = editedSpawns(actor, change);
    if (stateKeyOf(after) === stateKeyOf(before)) return false;
    gizmo.record({ label: 'Move spawn point', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    if (hint) flashHint(hint);
    return true;
  }
  const stateKeyOf = moves => JSON.stringify([...moves.entries()]);
  // The edits with a copy's changed (spawns_view.js editCopy), and one undo step of it (SP7).
  function editedCopies(actor, change, from = missionMoves) {
    const k = spawnKey('copy', actor), entry = from.get(k), o = copyTemplateOf(entry), next = new Map(from);
    if (o) next.set(k, editCopy(o, entry, change));
    return next;
  }
  function editSpawnCopy(actor, change, hint) {
    const before = new Map(missionMoves), after = editedCopies(actor, change);
    if (stateKeyOf(after) === stateKeyOf(before)) return false;
    gizmo.record({ label: 'Move spawn copy', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    if (hint) flashHint(hint);
    return true;
  }
  // One undo step: a copy of a base pod or Meld point (or of a copy: its template's, with its values and turn), a tile
  // east of it, picked (SP7). Returns the copy's key, or null where it can't be copied.
  function copySpawn(key, delta = [TILE, 0, 0]) {
    const e = spawnEntry(key);
    if (levelPart(e)) return copyArray(e, delta);
    const o = e?.layer === 'copy' ? copyTemplateOf(missionMoves.get(key)) : e?.layer === 'base' ? e.record : null;
    if (!o || copyTemplateWhy(o) || missionMoves.get(key)?.deleted) return null;
    const at = spawnAt(e), now = missionMoves.get(key);
    const actor = copyName(o), k = spawnKey('copy', actor), box = o.kind === 'noSpawn' ? spawnBoxNow(e) : null;
    const entry = copyEntry(o, { id: uuid(), actor, location: [0, 1, 2].map(k => at[k] + delta[k]), box: box && box.map((v, k) => v + delta[k % 3]),
                                 rotation: now?.rotation ?? (o.rotation ?? [0, 0, 0]).map(v => Math.round(v)), spawn: now?.spawn ?? {} });
    const before = new Map(missionMoves), after = new Map(missionMoves).set(k, entry);
    gizmo.record({ label: 'Copy spawn point', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    setPickedSpawn(k);
    flashHint(`Copied ${short(e.record.actor)} a tile east · drag its arrows to place it`);
    return k;
  }
  // The picked spawn point as a copy carries it (Ctrl+C, Ctrl+X): its template, its values and turn and where it stands,
  // so a cut one is placed again; { why } where it isn't copied (a mission's object, a kind not copied), null with none
  // picked.
  function spawnClip(key = pickedSpawn, one = false) {
    if (!one && key === pickedSpawn && spawnPicks.length > 1) return picksClip();
    const e = key ? spawnEntry(key) : null;
    if (!e) return null;
    if (levelPart(e)) return arrayClip(e);
    const o = e.layer === 'copy' ? copyTemplateOf(missionMoves.get(key)) : e.layer === 'base' ? e.record : null;
    if (!o) return { why: 'a mission\'s object is the mission\'s own' };
    if (copyTemplateWhy(o)) return { why: copyTemplateWhy(o) };
    const now = missionMoves.get(key);
    return { thing: 'spawn', name: `${KINDS[o.kind]?.label ?? 'spawn point'} ${short(e.record.actor)}`, o, at: spawnAt(e),
             box: o.kind === 'noSpawn' ? spawnBoxNow(e) : null, rotation: now?.rotation ?? (o.rotation ?? [0, 0, 0]).map(v => Math.round(v)),
             spawn: now?.spawn ?? {} };
  }
  // An array of a mission's level (one of its own, or one the project adds): copied as an array added (F1), its
  // template the level's array it is or copies; the clip carries its level, number and place. A reinforcement point of
  // an EXALT level the same (levelPoint; the EXALT stages plan): its copy serves the stage it serves (its first, for one
  // of the level's that serves two).
  const levelArray = e => e?.record.kind === 'radar' && ['stream', 'donor', 'added'].includes(e.layer);
  const levelPoint = e => e?.record.kind === 'dropIn' && ['stream', 'donor', 'added'].includes(e.layer) && exaltStreams(data).has(e.stream);
  const levelPart = e => levelArray(e) || levelPoint(e);
  // (the two EXALT kinds, whose added mission's donor parts are used once placed)
  const EXALT_DONORS = ['CaptureAndHold', 'CovertOpsExtraction'];
  const arrayTemplate = e => (e.layer === 'added' ? addedTemplateOf(missionMoves.get(e.key)) : e.record);
  // the stage a level point serves, or an added point's own: {system, set}, or null
  function pointStage(e) {
    if (e.layer === 'added') return missionMoves.get(e.key)?.added?.stage ?? null;
    const s = pointStages(e.record.actor, levelOf(data, e.stream)?.waveSets)[0];
    return s ? { system: s.system, set: s.set } : null;
  }
  function arrayClip(e) {
    const t = arrayTemplate(e), now = missionMoves.get(e.key), point = levelPoint(e);
    if (!t) return { why: `the ${point ? 'point' : 'array'} it copies is not in this export` };
    if (spawnDeleted(e)) return { why: 'it is deleted (its panel\'s Restore brings it back)' };
    const stage = point ? pointStage(e) : null;
    if (point && !stage) return { why: 'it serves no wave set of its level' };
    return { thing: 'spawn', name: `${point ? 'reinforcement point' : 'radar array'} ${short(e.record.actor)}`, o: t, stream: e.stream, at: spawnAt(e),
             rotation: now?.rotation ?? (t.rotation ?? [0, 0, 0]).map(v => Math.round(v)), values: now?.values ?? null, mode: 'exalt',
             ...(stage ? { stage } : {}) };
  }
  // an added array's or point's edit from a clip at `location` (a point's: its stage's)
  const addedOf = (stream, clip, location, actor) => (clip.stage
    ? addedPoint(stream, clip.o, { id: uuid(), actor, location, rotation: clip.rotation, stage: clip.stage })
    : addedArray(stream, clip.o, { id: uuid(), actor, location, rotation: clip.rotation, values: clip.values }));
  // One undo step: a copy of an array or point a tile east (Ctrl+D, Copy) or where a Shift+drag ends, picked.
  function copyArray(e, delta) {
    const clip = arrayClip(e);
    if (clip.why) { flashHint(`Not copied: ${clip.why}`); return null; }
    const actor = `${clip.o.actor}_copy${nextCopySerial()}`, k = spawnKey(e.stream, actor);
    const entry = addedOf(e.stream, clip, clip.at.map((v, i) => v + delta[i]), actor);
    const before = new Map(missionMoves), after = new Map(missionMoves).set(k, entry);
    if (clip.stage) gizmo.record({ label: 'Copy reinforcement point', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    else gizmo.record({ label: 'Copy array', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    setPickedSpawn(k);
    flashHint(`Copied ${short(e.record.actor)} · the Build clones it in the variant's copy of ${e.stream}${clip.stage ? ', a point of the same stage' : ', with its components'}`);
    return k;
  }
  // The array the Add panel's Radar array copies (F1): the picked one, else the first of the level the header's
  // mission shows that has arrays: { o, stream }, or null.
  function arrayToAdd() {
    const picked = spawnEntry(pickedSpawn);
    if (levelArray(picked) && arrayTemplate(picked)) return { o: arrayTemplate(picked), stream: picked.stream };
    const e = spawnEntriesNow.find(x => x.record.kind === 'radar' && ['stream', 'donor'].includes(x.layer) && exaltStreams(data).has(x.stream));
    return e ? { o: e.record, stream: e.stream } : null;
  }
  // The number a new array of a covert extraction's level takes (the EXALT stages plan): the first of its level's
  // reinforcement sets' numbers no array of it standing (its own kept or placed, those added) has, so that each calls
  // reinforcements of its own; null on a level whose arrays carry none (a data recovery's) or with every number taken.
  function freeArrayNumber(stream) {
    const numbers = arrayNumbers(levelOf(data, stream)?.waveSets);
    if (!numbers.length) return null;
    const used = new Set(spawnEntriesNow.filter(e => e.stream === stream && e.record.kind === 'radar' && !spawnDeleted(e) && !exaltHidden(e))
      .map(e => missionMoves.get(e.key)?.values?.array ?? e.record.array));
    return numbers.find(n => !used.has(n)) ?? null;
  }
  // a copy's template: the base record it copies, or NEW_VOLUME for a no-spawn volume made fresh (no `from`)
  const copyTemplateOf = m => (m?.stream !== 'copy' ? null : m.copy.from ? baseSpawnOf(m.copy.from) : m.copy.kind === 'noSpawn' ? NEW_VOLUME : null);
  // a new copy's name: its template's with a serial (a fresh volume's after the class)
  const copyName = o => `${o.actor ?? `${PL}${o.actorClass}`}_copy${nextCopySerial()}`;
  // a no-spawn volume's or a hold area's box now (the drag's, the project's, else the map's; a hold area moved with
  // its group, the map's moved with it): [x0, y0, z0, x1, y1, z1]
  function spawnBoxNow(e) {
    const m = missionMoveOf(e.stream, e.record.actor), b = recordBox(e.record);
    if (m?.box || !b || !m || e.record.kind === 'noSpawn') return m?.box ?? b;
    return b.map((v, k) => v + m.location[k % 3] - e.record.location[k % 3]);
  }
  // A new pod or Meld point from the Add panel (its Spawn points kind): the Spawns view is shown with the kind's family,
  // and the next click places a copy of the kind's template (spawns_view.js addTemplate) on the tile under it
  // (the kind being placed, spawnPlacing: editor_state.js)
  // (`clip`: a pasted copy, spawnClip's: its kind's family shown, and the next click places it)
  function startSpawnPlacing(kind, clip = null) {
    const first = clip?.many?.[0] ?? clip;
    if (clip) kind = first.o.kind;
    const radar = kind === 'radar', array = radar && !clip ? arrayToAdd() : null;
    const template = clip ? first.o : radar ? array?.o : addTemplate(data?.spawns, kind);
    if (radar && !template) { flashHint('No level of an EXALT mission the project serves has an array to copy: add a data recovery or covert extraction (the Map menu\'s Missions)'); return; }
    if (radar && !spawnEntriesNow.some(e => e.stream === (first?.stream ?? array.stream))) {
      flashHint(`The array is ${first?.stream ?? array.stream}'s: pick the mission that has that level in the header first`); return;
    }
    if (!template || (!radar && !spawnFamilyBuilds())) return;
    setSpawnsShown(true, clip?.mode ?? (radar ? 'exalt' : 'spawns'));
    const family = KINDS[kind].family;
    if (!radar && spawnFilters[family] === false) {
      setSpawnFilters({ ...spawnFilters, [family]: true }); remember(SPAWN_FILTERS, JSON.stringify(spawnFilters)); syncSpawnFilters(); refreshSpawnMarkers();
    }
    // (the picked point goes, so its arrows are never under the click)
    if (pickedSpawn) setPickedSpawn(null);
    const free = radar && !clip ? freeArrayNumber(array.stream) : null;
    setSpawnPlacing(clip ?? (radar ? { kind, ...array, ...(free !== null ? { values: { array: free } } : {}) } : kind)); renderer.domElement.style.cursor = 'crosshair';
    placeMissionGizmo();
    setPlaceBanner({ icon: radar ? 'i-exalt' : 'i-spawn',
                     words: `Click ${kind === 'noSpawn' && snapMode !== 'tile' ? 'where' : 'the tile'} the ${clip ? `copy of ${clip.name}` : `new ${KINDS[kind].label.toLowerCase()}`} is to stand ${kind === 'noSpawn' ? 'over' : 'on'}` });
    restingHint();
  }
  function stopSpawnPlacing() {
    if (!spawnPlacing) return;
    setSpawnPlacing(null); renderer.domElement.style.cursor = ''; pieces.setChosen?.(null); restingHint();
    placeMissionGizmo();
  }
  const volumeGrid = () => ({ origin: data?.tileGrid?.origin ?? [0, 0, 0], size: data?.tileGrid?.size ?? [TILE, TILE, LEVEL] });
  // One undo step: the copy placed where the click falls (on a piece, else on the ground grid's plane), on the tile under
  // it by whole tiles from its template, at the template's height above its own floor; then picked
  // (a pasted copy, spawnPlacing a clip: its template where it stood, with its values and turn, placed as the kind's is)
  function placeSpawn(clientX, clientY) {
    const placing = spawnPlacing;
    if (placing?.many) return placeMany(placing.many, clientX, clientY);
    if (placing?.o?.kind === 'noSpawn') return placeMany([placing], clientX, clientY)[0] ?? null;
    if (placing?.exalt) return exaltPlace(placing, clientX, clientY);
    if (placing?.kind === 'radar' || placing?.o?.kind === 'radar' || (placing?.o?.kind === 'dropIn' && placing.stage)) return placeArray(placing, clientX, clientY);
    const clip = typeof placing === 'object' ? placing : null, kind = clip ? clip.o.kind : placing;
    const template = clip ? { ...clip.o, location: clip.at, rotation: clip.rotation }
      : addTemplate(data?.spawns, kind);
    stopSpawnPlacing();
    if (!template) return null;
    const hit = placeHit(clientX, clientY);
    if (!hit) return null;
    const actor = copyName(template), k = spawnKey('copy', actor);
    let entry;
    if (kind === 'noSpawn') {
      // a volume: its box round the click as the snap setting says (over whole tiles at tile, its bottom on the level of
      // the surface under it; else its middle over the click, its bottom on that surface, in the setting's steps)
      const box = volumePlace(template, [hit.x, hit.z, hit.y], groundAt(hit.x, hit.z, hit.y + 64), volumeGrid(), snapMode);
      entry = copyEntry(template, { id: uuid(), actor, box, spawn: clip?.spawn ?? {} });
    } else {
      const [tx, ty, tz] = template.location;
      const place0 = addPlace(template, [hit.x, hit.z, hit.y], null, null);
      const at = addPlace(template, [hit.x, hit.z, hit.y], groundAt(place0[0], place0[1], hit.y + 64), groundAt(tx, ty, tz + 64));
      entry = copyEntry(template, { id: uuid(), actor, location: at, rotation: (template.rotation ?? [0, 0, 0]).map(v => Math.round(v)), spawn: clip?.spawn ?? {} });
    }
    const before = new Map(missionMoves), after = new Map(missionMoves).set(k, entry);
    gizmo.record({ label: 'Place spawn point', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    setPickedSpawn(k);
    if (clip) flashHint(`Placed a copy of ${clip.name} · its arrows move it`);
    else flashHint(kind === 'noSpawn' ? `Added a no-spawn volume${template.fresh ? '' : `, a copy of ${short(template.actor)}`} · its arrows move it, its white handles stretch a side`
      : `Added a ${KINDS[kind].label.toLowerCase()}, a copy of ${short(template.actor)} · its arrows move it`);
    return k;
  }
  // where a click places: on a piece, else on the ground grid's plane (a view point), or null
  const placeHit = (clientX, clientY) => pick(clientX, clientY)?.point
    ?? rayAt(clientX, clientY).ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), -groundHeight()), new THREE.Vector3());
  // One undo step: an array added where the click falls (the Add panel's Radar array, `placing` {kind, o, stream}, or a
  // pasted one, arrayClip's), on the tile under it by whole tiles from its template, at its template's height above its
  // own floor; then picked.
  function placeArray(placing, clientX, clientY) {
    stopSpawnPlacing();
    const hit = placeHit(clientX, clientY), t = placing.o;
    if (!hit || !t) return null;
    // (an added mission's own array, not one pasted from this map, stands on its donor's map: its floor there is not this map's)
    const from = placing.at ?? t.location, [tx, ty, tz] = from, away = !placing.at && spawnDonor()?.stream === placing.stream;
    const { template, floor } = away ? donorTemplate(t, from, data?.tileGrid) : { template: { ...t, location: from }, floor: groundAt(tx, ty, tz + 64) };
    const place0 = addPlace(template, [hit.x, hit.z, hit.y], null, null);
    const at = addPlace(template, [hit.x, hit.z, hit.y], groundAt(place0[0], place0[1], hit.y + 64), floor);
    const actor = `${t.actor}_copy${nextCopySerial()}`, k = spawnKey(placing.stream, actor);
    const entry = addedOf(placing.stream, { o: t, rotation: placing.rotation ?? (t.rotation ?? [0, 0, 0]).map(v => Math.round(v)),
                                            values: placing.values ?? null, stage: placing.stage ?? null }, at, actor);
    const before = new Map(missionMoves), after = new Map(missionMoves).set(k, entry);
    if (placing.stage) gizmo.record({ label: 'Place reinforcement point', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    else gizmo.record({ label: 'Place array', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    setPickedSpawn(k);
    flashHint(placing.stage ? `Placed a copy of ${short(t.actor)}, a reinforcement point of the same stage · its arrows move it`
      : `Added a radar array, a copy of ${short(t.actor)} · the Build clones it in the variant's copy of ${placing.stream} · its arrows move it`);
    return k;
  }
  // Move all copies together. Volumes alone follow Snap. A selection with a point moves by whole tiles and levels.
  function placeMany(clips, clientX, clientY) {
    stopSpawnPlacing();
    const hit = placeHit(clientX, clientY), first = clips[0];
    if (!hit) return [];
    const target = [hit.x, hit.z, hit.y], floor = groundAt(hit.x, hit.z, hit.y + 64);
    let delta;
    if (clips.every(c => c.o.kind === 'noSpawn')) delta = volumePasteDelta(first.box, target, floor, volumeGrid(), snapMode);
    else {
      const at = first.at, own = groundAt(at[0], at[1], at[2] + 64);
      const place = addPlace({ location: at }, target, floor, own);
      delta = [place[0] - at[0], place[1] - at[1], Math.round((place[2] - at[2]) / LEVEL) * LEVEL];
    }
    const keys = placeClips(clips, delta);
    flashHint(keys.length === 1 ? `Placed a copy of ${first.name} · its arrows move it` : `Placed ${keys.length} copies · their arrows move them as one`);
    return keys;
  }
  // One undo step: a copy of each clip (spawnClip's: a pod, Meld point, no-spawn volume or copy of one, an array) where
  // it stood moved by `delta`, the copies picked; their keys.
  function placeClips(clips, delta) {
    const before = new Map(missionMoves), after = new Map(missionMoves), keys = [];
    for (const c of clips) {
      if (c.o.kind === 'radar' || (c.o.kind === 'dropIn' && c.stage)) {
        const actor = `${c.o.actor}_copy${nextCopySerial()}`, k = spawnKey(c.stream, actor);
        after.set(k, addedOf(c.stream, c, c.at.map((v, i) => v + delta[i]), actor));
        keys.push(k);
        continue;
      }
      const actor = copyName(c.o), k = spawnKey('copy', actor);
      after.set(k, copyEntry(c.o, { id: uuid(), actor, location: c.at.map((v, i) => v + delta[i]), box: c.box && c.box.map((v, i) => v + delta[i % 3]),
                                    rotation: c.rotation, spawn: c.spawn ?? {} }));
      keys.push(k);
    }
    if (!keys.length) return keys;
    gizmo.record({ label: 'Copy spawn points', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    pickSpawns(keys, keys[0]);
    return keys;
  }
  // One undo step: a base pod, Meld point, drop-in point or no-spawn volume deleted (its moves and values go with it), or
  // a copy taken away (SP7); an array of a mission's level deleted, or one the project adds taken away (F2).
  function deleteSpawn(key) {
    const e = spawnEntry(key), after = e ? deletedMoves(e) : null;
    if (!after) return false;
    const before = new Map(missionMoves);
    if (levelArray(e)) gizmo.record({ label: 'Delete array', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    else gizmo.record({ label: 'Delete spawn point', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    flashHint(e.layer === 'added' ? 'Added ' + (levelPoint(e) ? 'reinforcement point' : 'array') + ' removed'
      : levelPart(e) && e.layer === 'donor' ? 'Off the map · Ctrl+Z to undo'
      : levelPart(e) ? 'Deleted · Use Show deleted in EXALT to restore it, or Ctrl+Z to undo'
      : e.layer === 'copy' ? 'Copy taken away' : spawnNamed(e.record) ? 'Deleted · something names it, so the Build keeps it and warns' : 'Deleted · the Build takes it out of the level\'s list');
    return true;
  }
  // The moves with one marker deleted (a base point, a copy taken away, an array of a level deleted, an added one taken
  // away), or null where it isn't deleted (a mission's other objects, the evac, one deleted already).
  function deletedMoves(e, from = missionMoves) {
    const after = new Map(from);
    if (levelPart(e)) {
      if (e.layer === 'added') { after.delete(e.key); return after; }
      // (an added EXALT mission's part placed: back where its donor has it, which takes it out of the Build's copy and
      // off the view, the EXALT stages plan D2)
      if (e.layer === 'donor' && EXALT_DONORS.includes(e.donor)) {
        if (!from.has(e.key)) return null;
        after.delete(e.key); return after;
      }
      return from.get(e.key)?.deleted ? null : editedLevel(e.stream, e.record.actor, { deleted: true }, from);
    }
    if (!['base', 'copy'].includes(e.layer) || (e.layer === 'base' && (!spawnEditable(e.record) || from.get(e.key)?.deleted))) return null;
    if (e.layer === 'copy') after.delete(e.key);
    else after.set(e.key, deletedEntry(e.record));
    return after;
  }
  // One undo step: the picked object's group moved by `delta` (also the test's way in).
  function moveMissionGroup(stream, actor, delta) {
    if (!delta.some(v => Math.abs(v) > 1e-6)) return false;
    if (stream === null) return editBaseSpawn(actor, { delta }, 'Moved the spawn point · the Build moves it in place');
    if (stream === 'copy') return editSpawnCopy(actor, { delta }, 'Moved the copy');
    const o = streamObjects(stream).find(x => x.actor === actor), before = new Map(missionMoves);
    if (capturePointIn(stream, o)) {
      const after = movedCapture(stream, o, delta);
      if (stateKeyOf(after) === stateKeyOf(before)) { flashHint('It stays in its hold area: there is no room that way'); return false; }
      gizmo.record({ label: 'Move capture point', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
      flashHint(`Moved the capture point within its hold area${withWords(stream, o)} · the Build moves it in the stream's copy`);
      return true;
    }
    const after = movedMissions(stream, actor, delta);
    gizmo.record({ label: 'Move mission group', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    const n = o ? missionMembers(stream, o).length : 1;
    flashHint(`Moved ${n > 1 ? `the group of ${n}` : 'the mission object'} · the Build moves ${n > 1 ? 'them' : 'it'} in the stream's copy`);
    return true;
  }
  // One undo step: every marker picked moved by `delta` as one (the gizmo's drag of several, D-1).
  function movePicks(delta) {
    if (!delta.some(v => Math.abs(v) > 1e-6)) return false;
    const before = new Map(missionMoves), after = movedPicks(delta);
    if (stateKeyOf(after) === stateKeyOf(before)) return false;
    gizmo.record({ label: 'Move spawn points', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    const tiles = Math.round(Math.hypot(delta[0], delta[1]) / TILE), levels = Math.round(delta[2] / LEVEL);
    flashHint(`Moved ${plural(spawnPicks.length, 'marker')} ${tiles ? `${plural(tiles, 'tile')} across` : ''}${tiles && levels ? ' and ' : ''}${levels ? `${plural(Math.abs(levels), 'level')} ${levels > 0 ? 'up' : 'down'}` : ''} as one`);
    return true;
  }
  // the donor an added kind's objects come from (an added council bomb: Slaughterhouse's stream), or null
  function spawnDonor() {
    if (missionIndex >= 0 || !missionPickValue.startsWith('kind:')) return null;
    const kind = missionPickValue.slice(5), d = data?.donors?.[kind];
    return d ? { kind, ...d } : null;
  }
  const spawnEntry = key => (key ? spawnEntriesNow.find(e => e.key === key) ?? null : null);
  // where a marker stands now: where the project's move puts it (a stream's or donor's object, a base spawn point), else
  // where its map has it
  // (a no-spawn volume's: its box's middle)
  // (a no-spawn volume's or a hold area's: its box's middle)
  // (the evac's: where the landing its mission uses puts it: evacAt)
  const spawnAt = e => ((e.record.kind === 'noSpawn' && (e.record.box || missionMoveOf(e.stream, e.record.actor)?.box)) || sizedByBox(e.record)
    ? boxMiddle(spawnBoxNow(e)) : e.record.kind === 'evac' ? evacAt(e) : missionAt(e.stream, e.record));
  // The EXALT parts drawn as their models (exalt_models.js, 8 December 2026): a capture point and a radar array show
  // their model in place of their marker, and their marker (still what a click near it picks), gizmo and box select go
  // by the model's middle: a capture point's mesh has its origin at a corner of the tile it fills.
  // (9 December: drawn in every view once they stand in the map, as pieces are: modelsNow, the EXALT parts of the
  // header's mission placed and not deleted, whatever the markers show; a click in the normal view picks one,
  // exaltModelAt, and the tile grid goes round the picked ones, exaltPickedRoots)
  const exaltModels = createExaltModels({ buildRoot, world, redraw: () => refreshSpawnMarkers() });
  const rotationNow = e => missionMoveOf(e.stream, e.record.actor)?.rotation ?? e.record.rotation ?? [0, 0, 0];
  const modelled = e => e?.record.kind === 'radar' || isCapturePoint(e?.record);
  // an entry's model's box across now ([x0, y0, x1, y1], game units), or null with no model drawn
  function modelBox(e, at = spawnAt(e)) {
    const f = modelled(e) ? exaltModels.footprint(e, rotationNow(e)) : null;
    return f && [at[0] + f[0], at[1] + f[1], at[0] + f[2], at[1] + f[3]];
  }
  /** Where an entry's marker and gizmo stand: its model's middle across at its place's height, else its place. */
  function markerAt(e) {
    const at = spawnAt(e), b = modelBox(e, at);
    return b ? [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2, at[2]] : at;
  }
  // The evac's marker (B1, B2): its floor marker turned about the frame of the landing its mission uses as that
  // landing's zone moves it (spawns.js landingUsed and follow, the twins of stream_edits.py landing_used and
  // spawns.py follow): the level's own landing where it brings one, else the map's landing the first zone marked
  // Plain EW holds
  function evacAt(e) {
    const at = missionAt(e.stream, e.record), st = data ? zoneState() : null;
    const frame = st ? landingUsed(e.stream, levelOf(data, e.stream), st.zones, st.own, data.tileGrid?.origin?.[2] ?? null) : null;
    return frame ? follow(frame, at).location : at;
  }
  // the spawn points the panel turns: a drop-in point's facing picks the side its units drop from (a unit dropped from a
  // height, as a wave's are from 768 up, starts a tile behind it and lands on it facing its way:
  // XGAISpawnMethod_DropIn.OnActivate_UpdateSpawnPoint, XComWaveSystem's DropHeight); a pod's only says where on a ring
  // round it its other aliens start (XComAlienPod.GetDistributedLocationAround), which aims nothing, so the panel has no
  // turn for it, nor for any other point (18 November 2026: only where it changes the game)
  const TURNED_KINDS = ['dropIn'];
  // which way a base drop-in point faces now (its yaw), or null for one that isn't edited here or saves no rotation
  function spawnFacing(e) {
    if (!['base', 'copy'].includes(e.layer) || !TURNED_KINDS.includes(e.record.kind)) return null;
    const m = missionMoveOf(e.stream, e.record.actor);
    if (m?.deleted) return null;
    return m ? m.rotation[1] : e.record.savesRotation || spawnMovable(e) ? Math.round(e.record.rotation?.[1] ?? 0) : null;
  }
  // The Mirror command (mirror.js, the size tool plan) on a picked spawn point: it stays on its tile (the plane goes
  // through it), and a drop-in point faces the mirrored way across the world's upright plane square to `axis`; one
  // undo step. A pod's facing aims nothing, and a no-spawn volume mirrored on itself is the same box: the hint says so.
  // With `copy` (Shift), a mirrored copy would stand on the point's own tile: none is made, the point staying as it
  // was, the hint saying why (only a drop-in point has a facing, and drop-in points are moved, not copied; any other
  // copy would be the point again, as a Shift+drag that doesn't move makes none). A mission's object, a Long War
  // patch's point and a point the project doesn't edit are left as they are, the hint saying why. False with no point.
  function mirrorSpawn(key, axis, copy = false) {
    if (key === pickedSpawn && spawnPicks.length > 1) return mirrorPicks(axis, copy);
    const e = spawnEntry(key);
    if (!e) return false;
    if (levelArray(e) && copy) { flashHint('Not copied: mirrored on its own tile it stands as it stood, so its copy would stand on it · Shift+drag an arrow drags off a copy'); return true; }
    if (!['base', 'copy'].includes(e.layer) || !spawnMovable(e)) { flashHint(unmirroredWhy(e, copy)); return true; }
    if (axis > 1) { flashHint('A spawn point stands on its tile: Mirror X or Y mirrors its facing'); return true; }
    if (copy) {
      const o = e.layer === 'copy' ? copyTemplateOf(missionMoves.get(key)) : e.record, why = o ? copyTemplateWhy(o) : 'it isn\'t copied';
      flashHint(why ? `Not copied: ${why}` : 'Not copied: mirrored on its own tile it stands as it stood, so its copy would stand on it · Shift+drag an arrow drags off a copy');
      return true;
    }
    const yaw = spawnFacing(e);
    if (yaw === null) { flashHint('Mirrored on its own tile, it stands as it stood: only a drop-in point has a facing to mirror'); return true; }
    const turn = ((mirroredYaw(yaw, axis) - yaw) % 65536 + 98304) % 65536 - 32768;
    if (!turn) { flashHint('Mirrored on its own tile, it faces as it faced'); return true; }
    const words = `Mirrored: it faces the mirrored way (${axis === 0 ? 'X' : 'Y'})`;
    if (e.layer === 'copy') editSpawnCopy(e.record.actor, { turn }, words); else editBaseSpawn(e.record.actor, { turn }, words);
    return true;
  }
  // Why Mirror leaves a picked point as it is: a mission's object moves with its group and isn't turned (nor copied:
  // the mission's own, as its gizmo's Shift+drag says), a Long War patch's point is shown, not edited, and a point of the
  // map the project doesn't edit stands where the map has it.
  function unmirroredWhy(e, copy) {
    if (e.record.kind === 'evac') return `${copy ? 'Not copied' : 'Not mirrored'}: the evac follows the landing the mission uses`;
    if (levelArray(e)) return 'Not mirrored: an array stands on its tile, and a mission\'s object isn\'t turned';
    if (levelPoint(e)) return 'Not mirrored: a reinforcement point stands on its tile, and its drop comes from where it faces as its template has it';
    if (e.layer === 'stream' || e.layer === 'donor') {
      return copy ? 'Not copied: a mission\'s object isn\'t copied, it is the mission\'s own'
        : 'Not mirrored: a mission\'s object moves with its group by whole tiles and isn\'t turned, so it stays as the mission has it';
    }
    const what = copy ? 'Not copied' : 'Not mirrored';
    if (e.layer === 'patch') return `${what}: it is Long War's patch's (${e.stream}), shown, not edited`;
    if (spawnDeleted(e)) return `${what}: it is deleted (its panel's Restore brings it back)`;
    if (!spawnFamilyBuilds()) return `${what}: this editor version doesn't build edits of spawn points`;
    return `${what}: the project doesn't edit this point, which stands where the map has it`;
  }
  // the project's copies as the view's entries (SP7): `copy|${actor}`, layer 'copy', their template's record under their
  // own name (spawns_view.js copyMarkerRecord)
  // (and the arrays the project adds to a level the header's mission shows (F1): layer 'added', under their level's
  // name, their template's record under their own name, at their place, with their number)
  function copyEntries() {
    const out = [], levels = new Set([...streamSet, spawnDonor()?.stream].filter(Boolean));
    for (const m of missionMoves.values()) {
      const o = copyTemplateOf(m), t = addedTemplateOf(m);
      if (o) out.push({ key: spawnKey('copy', m.actor), layer: 'copy', stream: 'copy', record: copyMarkerRecord(o, m), readOnly: false });
      else if (t && levels.has(m.stream)) {
        out.push({ key: spawnKey(m.stream, m.actor), layer: 'added', stream: m.stream, readOnly: false,
                   record: { ...t, actor: m.actor, location: [...m.location], rotation: [...m.rotation], array: m.values?.array ?? t.array,
                             copyOf: t.actor, referencedBy: [], uses: [], links: [], group: null, role: null,
                             ...(m.added.stage ? { stage: { ...m.added.stage } } : {}) } });
      }
    }
    return out;
  }
  // (a base point the project deletes, or an array of a level)
  const spawnDeleted = e => ['base', 'stream', 'donor'].includes(e?.layer) && Boolean(missionMoves.get(e.key)?.deleted);
  // a Long War level the variant streams none of (the patch levels plan, rule 5): its spawn points not drawn
  const patchOff = name => levelOff(name, projectPatches, patchesDropped(clearedParts));
  // the markers drawn now (refreshSpawnMarkers): the view's entries, families and switch applied
  let shownNow = [];
  const shownSpawns = () => shownNow;
  // a hold area's place in the order now (0 first, 1 second): the project's value, else the level's
  const sequenceNow = e => missionMoves.get(e.key)?.values?.sequence ?? e.record.values?.sequence?.value ?? 0;
  function refreshSpawnMarkers() {
    // (a halo's geometry is three.js's one for every sprite: only its material is the marker's own)
    for (const child of [...spawnLayer.children]) { child.traverse(o => (o.isSprite ? o.material.dispose() : o.geometry?.dispose())); spawnLayer.remove(child); }
    setSpawnEntriesNow(spawnsAvailable() ? [...spawnRecords(data, streamSet, spawnDonor(), patchOff), ...copyEntries()] : []);
    // (the EXALT view shows an EXALT level's parts alone, deleted markers by its own switch; the Spawns view the rest,
    // and the normal view's switch both views' markers, a deleted base point only with the flyout's Deleted points
    // switch on)
    const exalt = exaltStreams(data);
    // (an added EXALT mission's parts are drawn once placed: exaltHidden, the EXALT stages plan D2)
    const shown = (spawnsOn && spawnsMode === 'exalt' ? shownEntries(spawnEntriesNow, { deleted: true }).filter(e => exaltPart(e, exalt))
      : shownEntries(spawnEntriesNow, spawnFilters, spawnDeleted).filter(e => !spawnsOn || !exaltPart(e, exalt))).filter(e => !hiddenHolds.has(e.key) && !exaltHidden(e));
    shownNow = shown;
    modelsNow = spawnEntriesNow.filter(e => modelled(e) && exaltPart(e, exalt) && !hiddenHolds.has(e.key) && !exaltHidden(e) && !spawnDeleted(e));
    // (another mission's, or a family hidden, or the other view's: let go; an EXALT part's model stays picked in the
    // normal view)
    const keep = spawnPicks.filter(k => shown.some(e => e.key === k) || (normalView() && modelsNow.some(e => e.key === k)));
    if (keep.length !== spawnPicks.length) { setSpawnPicks(keep); setPickedSpawnValue(keep.includes(pickedSpawn) ? pickedSpawn : keep.at(-1) ?? null); }
    spawnLayer.visible = spawnsShown();
    // (the EXALT parts' models first, in every view: their markers stand at the models' middles, hidden where a model
    // draws)
    exaltModels.placeModels(modelsNow.map(e => ({ e, at: spawnAt(e), rotation: rotationNow(e) })), spawnsAvailable());
    const picked = new Set(spawnPicks), ringed = ringedPoints();
    for (const e of shown) {
      const on = picked.has(e.key), pale = e.readOnly || spawnDeleted(e);
      // a hold area is its box, tinted by its place in the order (design B): a click inside picks it
      if (!sizedByBox(e.record)) {
        // (a reinforcement point of an EXALT level in its stage's colour, a second stage's as a ring: pointColours)
        const tints = pointColours(e);
        const marker = makeSpawnMarker(THREE, e.record.kind, pale, tints?.[0] ?? null);
        if (tints?.length > 1) ringSpawnMarker(THREE, marker, tints[1], 3.4);
        marker.position.copy(gameToView(markerAt(e)));
        marker.userData.spawn = e.key;
        if (!spawnDeleted(e) && exaltModels.hasModel(e)) marker.visible = false;
        // (the picked pod or drop-in point shows the way it faces)
        const yaw = e.key === pickedSpawn ? spawnFacing(e) : null;
        if (yaw !== null) addFacingPointer(THREE, marker, yaw);
        paintSpawnMarker(THREE, marker, on);
        // (the points of the wave set picked in the EXALT view's list, ringed in the accent colour)
        if (ringed.has(e.key)) ringSpawnMarker(THREE, marker);
        spawnLayer.add(marker);
      }
      // a no-spawn volume's box round its marker (not picked: the marker is), a hold area's box
      const b = e.record.kind === 'noSpawn' || sizedByBox(e.record) ? spawnBoxNow(e) : null;
      if (b) {
        const box = makeSpawnBox(THREE, e.record.kind, gameToView(boxMiddle(b)), [b[3] - b[0], b[5] - b[2], b[4] - b[1]],
                                 { pale, picked: on, tint: sizedByBox(e.record) ? HOLD_TINTS[sequenceNow(e)] ?? HOLD_TINTS[0] : null });
        box.userData.spawnBox = e.key;
        spawnLayer.add(box);
      }
    }
    spawnPanel(); markersDrawn();
  }
  // The keys of the markers ringed: the points of the wave set picked in the EXALT view's list (pickedWaveSet), in its
  // level, and the points added to it.
  function ringedPoints() {
    if (!pickedWaveSet) return new Set();
    const [stream, system, n] = pickedWaveSet.split('|');
    const set = (levelOf(data, stream)?.waveSets ?? []).find(x => x.system === system && String(x.set) === n);
    const added = [...missionMoves.values()].filter(m => m.stream === stream && m.added?.stage?.system === system && String(m.added.stage.set) === n);
    return new Set([...setDestinations(set), ...added.map(m => m.actor)].map(a => spawnKey(stream, a)));      // (its points, not its walk-ins' origins)
  }
  // The picked marker's panel (or the picked zone's, in the Spawns view)
  function spawnPanel() {
    const e = spawnEntry(pickedSpawn), shown = pickShown();
    const zones = spawnsOn && spawnZonePick && !e ? zoneState() : null, k = zones ? zones.zones.findIndex(z => z.id === spawnZonePick) : -1;
    $('spawnPanel').hidden = !shown || (!e && k < 0);
    $('spawnZoneEdit').hidden = k < 0;
    $('spawnEdit').hidden = true;
    const overview = $('spawnOverview');
    overview.replaceChildren();
    overview.hidden = true;
    // (several picked: the selection's panel, spawn_selection.js)
    if (shown && spawnPicks.length > 1 && !zones) { picksPanel(); return; }
    const info = $('spawnInfo');
    info.replaceChildren();
    const line = (head, value) => { const p = document.createElement('p'); if (head) text(p, 'strong', `${head}: `); p.append(value); info.append(p); return p; };
    // (the About fold's one line: the first thing said of it)
    queueMicrotask(() => { $('spawnAboutSum').textContent = $('spawnAboutSum').title = info.firstElementChild?.textContent ?? ''; });
    if (k >= 0) {
      const z = zones.zones[k], ewSlot = zones.slots.has(k);
      $('spawnTitle').textContent = `Landing zone ${k + 1} of ${zones.zones.length}`;
      line('', `${z.lwr === false ? 'Long War doesn\'t use it' : 'Long War lands the squad here (one of its landing lines)'}${ewSlot ? '; plain Enemy Within lands here in place of one of the map\'s own landings' : '; plain Enemy Within lands at the map\'s own landing instead'}.`);
      if (z.missionType || z.councilType) line('', `Kept for ${[z.missionType, z.councilType].filter(Boolean).join(', ')}.`);
      line('', 'Landing zones are moved, turned, copied and deleted in the Landing zones view.');
      return;
    }
    if (!e) return;
    const label = headerMissions().find(m => m.value === missionPickValue)?.label;
    // a base spawn point the project edits shows the project's values, marked as its own (SP6); a copy (SP7) its own
    const baseEdit = e.layer === 'base' || e.layer === 'copy' ? missionMoves.get(e.key) ?? null : null;
    const o = e.layer === 'base' && baseEdit && Object.keys(baseEdit.spawn).length ? { ...e.record, values: { ...e.record.values,
      ...Object.fromEntries(Object.entries(baseEdit.spawn).map(([k, v]) => [k, { value: v, from: 'project' }])) } } : e.record;
    const volume = o.kind === 'noSpawn', fresh = e.layer === 'copy' && !o.copyOf;
    $('spawnTitle').textContent = e.layer === 'copy' ? `${KINDS[o.kind]?.label ?? o.kind}: ${fresh ? 'a new one' : `a copy of ${short(o.copyOf)}`}` : titleOf(e, spawnEntriesNow, label);
    for (const l of identityLines({ ...e, record: o }, spawnEntriesNow, fromWords)) line(l.head, l.text);
    if (volume && spawnBoxNow(e)) { const b = spawnBoxNow(e); line('Box', `${boxWords(b)}, from ${Math.round(b[2])} to ${Math.round(b[5])} up.`); }
    const movable = e.layer === 'stream' || e.layer === 'donor';
    const moved = movable ? missionMoves.get(missionKey(e.stream, o.actor)) : null;
    const n = movable ? missionMembers(e.stream, o).length : 1;
    const { usedBy, uses } = useLines(o);
    // (an EXALT level's reinforcement point: the stages it serves say what uses it, exaltSection, with no wave or group
    // numbers: the EXALT stages plan, B5)
    const stagePoint = o.kind === 'dropIn' && exaltPart(e, exaltStreams(data));
    if (stagePoint) { /* (its stages: exaltSection) */ } else if (e.layer === 'copy') line('Used by', `nothing: the copy is the project's own${o.kind === 'pod' ? ', with a pod index no pod of the map or its streams has and no pod event names' : ''}.`);
    else if (volume && !usedBy.length) line('Used by', 'nothing names it: the game finds its no-spawn volumes itself.');
    else line('Used by', usedBy.length ? `${usedBy.slice(0, 8).join('; ')}${usedBy.length > 8 ? `; and ${usedBy.length - 8} more` : ''}.`
      : `nothing found in ${e.layer === 'base' ? 'the map' : e.stream}. ${familyOf(o) === 'objectives' ? "The mission's code finds its objectives itself." : `Another layer, ${o.kind === 'pod' ? 'its pod index' : 'a pod index'} or the game's code may still use it.`}`);
    if (uses.length) line('Uses', `${uses.join('; ')}.`);
    const words = consumerWords(o, { rules: spawnRulesData, mission: headerMission(), placed: validSpawnRules(projectSpawnRules), mapExcluded: Boolean(spawnRulesData?.excluded) });
    if (words.length && !stagePoint) line('In the game', words.join(' '));
    // The configured pod size is a placement rule. Only the battle decides what deploys.
    if (o.kind === 'pod') {
      const v = o.values ?? {}, lo = v.aliensMin?.value ?? v.numAliens?.value, hi = v.aliensMax?.value ?? lo;
      if (lo != null) text(overview, 'strong', (lo === hi ? lo : `${lo}–${hi}`) + ' configured');
      if (v.podGroup?.value != null) text(overview, 'span', 'Group ' + v.podGroup.value, 'chip');
      if (spawnMovable(e)) text(overview, 'span', 'Snap · 1 tile', 'chip');
      text(overview, 'div', 'The squad determines how many pods deploy. This spot may stay empty.', 'lightnote');
    } else if (volume && spawnBoxNow(e)) {
      const b = spawnBoxNow(e);
      text(overview, 'strong', boxWords(b));
      text(overview, 'span', `${Number(b[2].toFixed(2))}–${Number(b[5].toFixed(2))} units`, 'lightnote');
    } else if (['bomb','powerNode'].includes(o.kind) && words.length) {
      text(overview, 'div', words[0], 'lightnote');
    }
    const lost = !moved && missionReached(o) && missionFloorLost(o);
    const lostPoint = !moved && e.layer === 'base' && ['pod', 'meld'].includes(o.kind) &&
      missionFloorLost(baseEdit ? { ...o, location: baseEdit.location } : o);
    if (spawnDeleted(e)) text(overview, 'span', 'Deleted', 'chip warn');
    else if (lost || lostPoint) text(overview, 'span', 'Missing floor · Check placement', 'chip warn');
    overview.hidden = !overview.childElementCount;
    if (lost) line('', 'The edit leaves no floor of the map under it: the Build warns of it.');
    // (a base pod or Meld point: the Build counts the places left, mission_edits.py spawn_places, spawns plan SP5; one
    // the project moved, at its new place)
    else if (lostPoint) {
      line('', `The edit leaves no floor of the map under it: the Build counts its place as lost${o.kind === 'pod' ? ' and warns when fewer pod places are left than the map had' : ' and warns when its spawn group is left without a hard point'}.`);
    }
    if (e.layer === 'patch') line('', `From ${e.stream}, Long War's patch: shown, not edited.`);
    else if (e.layer === 'added' || o.kind === 'evac' || (spawnDeleted(e) && e.layer !== 'base')) { /* (the EXALT view's own words: exaltSection) */ }
    else if (e.layer === 'copy' && fresh) {
      line('', `A new no-spawn volume: the Build makes it from one of the map's plain volumes, made a no-spawn volume and stretched over this box, with ${Object.keys(baseEdit?.spawn ?? {}).length ? 'the values above' : 'the class\'s values (it keeps aliens and civilians out)'}.`);
      if (!spawnFamilyBuilds()) line('', 'This editor version doesn\'t build edits of spawn points: the Build refuses the project\'s.');
    } else if (e.layer === 'copy') {
      line('', `A copy of ${short(o.copyOf)}: the Build clones it with its components${o.kind === 'pod' ? ' and gives it a pod index of its own' : volume ? ', stretched over this box' : ''}, with ${Object.keys(baseEdit?.spawn ?? {}).length ? 'the values above' : 'its template\'s values'}.`);
      if (!spawnFamilyBuilds()) line('', 'This editor version doesn\'t build edits of spawn points: the Build refuses the project\'s.');
    } else if (e.layer === 'base' && baseEdit?.deleted) {
      line('', spawnNamed(e.record) ? 'Deleted, but something names it (Used by above): the Build keeps it, and warns, so what names it isn\'t left pointing at nothing.'
        : 'Deleted: the Build takes it out of the level\'s list, so the game never has it.');
    } else if (e.layer === 'base' && baseEdit) {
      const words = spawnMoveWords(e.record, baseEdit);
      line('', `${words ? `${words} ` : ''}The Build ${words ? (volume ? 'moves and stretches it and sets its values' : 'moves it and sets its values') : 'sets its values'} in place: it keeps its name, so what uses it still does${o.links?.length && words ? `; what it links to (${o.links.map(k => k.property).join(', ')}) stays where the map has it` : ''}.`);
      if (!spawnFamilyBuilds()) line('', 'This editor version doesn\'t build edits of spawn points: the Build refuses the project\'s.');
    } else if (e.layer === 'base') line('', spawnMovable(e) ? 'It stands where the map has it.' : baseEditWords);
    // (Long War's bomb mutator places the bomb's donor objects; nothing moves an EXALT donor's, a wave's points least of
    // all: F-85, F-340)
    else if (!moved) line('', e.layer !== 'donor' ? 'It stands where the original map has it.'
      : data?.donors?.['Special/Bomb']?.stream === e.stream ? `It stands where ${e.stream} has it on its own map: Long War moves it when it finds places, else it plays there.`
        : `It stands where ${e.stream} has it on its own map, and nothing in the game moves it: put it where it belongs here.`);
    else {
      const d = moved.location.map((v, i) => v - o.location[i]);
      const levels = Math.abs(Math.round(d[2] / LEVEL));
      const alone = capturePointIn(e.stream, o);      // (its group's other parts said where they are by their own panels)
      line('', `Moved ${Math.round(Math.hypot(d[0], d[1]) / TILE)} tiles across${levels ? ` and ${levels} ${levels === 1 ? 'level' : 'levels'} ${d[2] > 0 ? 'up' : 'down'}` : ''} from where ${e.layer === 'donor' ? 'its stream' : 'the original map'} has it${n > 1 && !alone ? ', with its group' : ''}: the Build moves ${n > 1 && !alone ? 'them' : 'it'} in the variant's copy of ${e.stream}.`);
    }
    if (movable) {
      // a stream's copy replaces it in every record that streams it (keyed by the source package): name them all
      const using = streamMissions(e.stream);
      if (using.length > 1) line('', `The Build moves it for every mission of the variant that streams ${e.stream}: ${using.join(', ')}.`);
    }
    // (a hold area moves and sizes by whole tiles only, its capture point within it: 8 December 2026)
    if (movable && projectsAvailable() && spawnMovable(e)) {
      line('', capturePointIn(e.stream, o) ? `Drag the arrows to move it within its hold area${withWords(e.stream, o)}, in the Snap setting's steps; the hold area's own arrows (click inside its box) move the whole area; Ctrl+Z undoes.`
        : levelArray(e) ? 'Drag the arrows to move it in the Snap setting\'s steps; Ctrl+Z undoes.'
        : `Drag the arrows to move it${n > 1 ? ` with its group (${n} parts)` : ''} by whole tiles and levels${sizedByBox(o) ? ', and its white handles to move a side to the tile lines (its top and bottom to the levels)' : ''}; Ctrl+Z undoes.`).className = 'how';
    }
    // (an EXALT level's part: its section, exalt_wiring.js: a hold area's values, an array's number and set, a point's
    // wave sets, the evac's landing)
    if (exaltPart(e, exaltStreams(data))) exaltSection(e, line);
    if (['base', 'copy'].includes(e.layer) && projectsAvailable() && spawnMovable(e)) {
      const below = [TURNED_KINDS.includes(o.kind) && 'turn it', SPAWN_VALUE_KEYS[o.kind].length && (volume ? 'set what it keeps out' : 'set its values')].filter(Boolean);
      line('', `${volume ? 'Drag the arrows to move it and its white handles to stretch a side, in the Snap setting\'s steps (Alt: a side in steps of 8)'
        : 'Drag the arrows to move it by whole tiles and levels'}${below.length ? `; ${below.join(' and ')} below` : ''}; Ctrl+Z undoes.`).className = 'how';
      spawnEditControls(e, baseEdit);
    } else if (e.layer === 'base' && spawnDeleted(e) && projectsAvailable()) spawnEditControls(e, baseEdit);     // (a deleted array's Restore: exaltSection)
  }
  // A base pod's, Meld point's, drop-in point's or no-spawn volume's controls (SP6), or a copy's (SP7): quarter turns
  // for a drop-in point, a pod's commander, secondary and use ticks, a Meld point's difficulty, turn it is
  // destroyed on and spawn group, a volume's aliens and civilians ticks; back to the map's; Copy (a plain pod, any Meld
  // point or volume: spawns_view.js copyTemplateWhy) and Delete. A deleted point has Restore alone. Each change is one
  // undo step.
  function spawnEditControls(e, entry) {
    const box = $('spawnEdit'), copy = e.layer === 'copy';
    const base = copy ? copyTemplateOf(entry) : e.record, actor = e.record.actor;
    if (!base) return;
    box.replaceChildren();
    box.hidden = false;
    // (a row with the turns and As the map has it, or Restore, where it has any; a row with Copy and Delete)
    const row = text(box, 'div', '', 'row turnrow');
    const button = (label, title, act) => { const b = text(row, 'button', label); b.type = 'button'; b.title = title; b.onclick = act; return b; };
    if (entry?.deleted) {
      button('Restore', 'Back as the map has it', () => resetBaseSpawn(actor));
      return;
    }
    const edit = (change, hint) => (copy ? editSpawnCopy(actor, change, hint) : editBaseSpawn(actor, change, hint));
    const now = key => (entry && key in entry.spawn ? entry.spawn[key] : base.values?.[key]?.value);
    const set = (key, value, hint) => edit({ spawn: { [key]: value } }, hint);
    if (TURNED_KINDS.includes(base.kind)) {
      for (const [label, turn, title] of [['Turn left', -QUARTER, 'A quarter turn to the left ([)'], ['Turn right', QUARTER, 'A quarter turn to the right (])']]) {
        button(label, `${title}: its units drop in from a tile behind it (high up, for a wave's) and land facing its way`, () => edit({ turn }, `Turned the drop-in point a quarter ${turn > 0 ? 'right' : 'left'}`));
      }
    }
    if (entry && !copy) button('As the map has it', base.kind === 'noSpawn' ? 'Back where the map has it, its size and its own values'
      : 'Back where the map has it, facing its way, with its own values', () => resetBaseSpawn(actor));
    if (!row.childElementCount) row.remove();
    const row2 = text(box, 'div', '', 'row copyrow');
    const why = copyTemplateWhy(base);
    const c = text(row2, 'button', 'Copy');
    c.type = 'button'; c.disabled = Boolean(why);
    c.title = why ? `Not copied: ${why}` : base.kind === 'noSpawn' ? 'A copy a tile east, its size and values (Ctrl+D)'
      : 'A copy a tile east, with its values and turn: the Build clones it with its components (Ctrl+D)';
    c.onclick = () => copySpawn(e.key);
    const d = text(row2, 'button', copy ? 'Delete copy' : 'Delete');
    d.type = 'button';
    d.title = `${copy ? 'The copy taken away' : spawnNamed(base) ? 'Something names it (Used by): a delete keeps it in the map, with a warning' : 'Out of the level\'s list: the game never has it'} (Delete)`;
    d.onclick = () => deleteSpawn(e.key);
    if (base.kind === 'pod') {
      for (const [key, label, title] of [
        ['commander', ' Commander\'s place', 'The mission\'s commander pod takes a commander\'s place first'],
        ['secondary', ' Secondary', 'The pod\'s Secondary flag (bSecondaryPod)'],
        ['use', ' Use', 'Off, the deployment leaves it out where the Overmind decides so (bUse)']]) {
        const wrap = text(box, 'label', '', `check${entry && key in entry.spawn ? ' edited' : ''}`);
        const tick = document.createElement('input');
        tick.type = 'checkbox'; tick.checked = now(key) === true;
        tick.onchange = () => set(key, tick.checked, `${label.trim()} ${tick.checked ? 'on' : 'off'}`);
        wrap.append(tick, key === 'use' ? ' Use this pod' : label);
        if (key === 'use') box.prepend(wrap);
        wrap.title = title;
      }
    } else if (base.kind === 'noSpawn') {
      // (the game's class keeps both out: an older export without its values reads as that)
      for (const [key, label, title] of [
        ['aliens', ' Keeps aliens out', 'The game places no alien inside it when it looks for a free spot: a pod deploying its aliens, a unit dropped in (AlienNoSpawnZone)'],
        ['civilians', ' Keeps civilians out', 'The game places no civilian inside it (CivilianNoSpawnZone)']]) {
        const wrap = text(box, 'label', '', `check${entry && key in entry.spawn ? ' edited' : ''}`);
        const tick = document.createElement('input');
        tick.type = 'checkbox'; tick.checked = now(key) !== false;
        tick.onchange = () => set(key, tick.checked, `${label.trim()}: ${tick.checked ? 'on' : 'off'}`);
        wrap.append(tick, label);
        wrap.title = title;
      }
    } else if (base.kind === 'meld') {
      const pick = text(box, 'label', 'Difficulty ', `valueline${entry && 'difficulty' in entry.spawn ? ' edited' : ''}`);
      pick.title = 'The game draws a hard point of a spawn group first';
      const select = document.createElement('select');
      for (const v of ['Easy', 'Hard']) select.append(new Option(v, v));
      select.value = now('difficulty') === 'Hard' ? 'Hard' : 'Easy';
      select.onchange = () => set('difficulty', select.value, `Meld point ${select.value.toLowerCase()}`);
      pick.append(select);
      const turnRow = text(box, 'div', '', `valuepair${entry && 'destroyedOnTurn' in entry.spawn ? ' edited' : ''}`);
      numberField(turnRow, 'Destroyed on turn', now('destroyedOnTurn') ?? -1, { lo: -1, hi: 99, step: 1,
        title: 'The turn its canister is destroyed on, 1 to 99; 0 or -1 for no countdown',
        onCommit: v => set('destroyedOnTurn', Math.round(v), Math.round(v) > 0 ? `Destroyed on turn ${Math.round(v)}` : 'No countdown') });
      const groupRow = text(box, 'div', '', `valuepair${entry && 'spawnGroup' in entry.spawn ? ' edited' : ''}`);
      numberField(groupRow, 'Spawn group', now('spawnGroup') ?? 0, { lo: 0, hi: 99, step: 1,
        title: 'The game draws canisters from the points of a spawn group, 0 to 99',
        onCommit: v => set('spawnGroup', Math.round(v), `Spawn group ${Math.round(v)}`) });
    }
  }
  // One undo step: a base spawn point back where and as the map has it.
  function resetBaseSpawn(actor) {
    const k = missionKey(null, actor);
    if (!missionMoves.has(k)) return false;
    const before = new Map(missionMoves), after = new Map(missionMoves);
    after.delete(k);
    gizmo.record({ label: 'Reset spawn point', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    flashHint('As the map has it');
    return true;
  }
  // the missions the header lists (the project's, or the map's) that stream a package: a record that streams it, or an
  // added kind whose donor it is
  function streamMissions(stream) {
    return headerMissions().filter(m => (m.mission?.streams ?? []).includes(stream)
      || (m.value.startsWith('kind:') && data?.donors?.[m.value.slice(5)]?.stream === stream)).map(m => m.label);
  }
  const missionReached = o => ['capturePoint', 'radar', 'bomb', 'powerNode', 'use', 'soldier', 'landing', 'operative', 'vip'].includes(o.kind)
    && !['effect', 'rebuild', 'visible', 'waypoint', 'volume', 'point'].includes(o.role);
  // Whether the map's saved floor tiles under an object (its level and the one below) had floor and the edit took all
  // of it away (mission_edits.py mission_objects' rule, on the saved tiles only).
  function missionFloorLost(o) {
    const grid = data?.tileGrid, tiles = data?.tactical?.floorTiles;
    if (!grid?.origin || !tiles?.length) return false;
    const [ox, oy, oz] = tileCorner(), [sx, sy, sz] = grid.size ?? [TILE, TILE, LEVEL];
    const tx = Math.floor((o.location[0] - ox) / sx), ty = Math.floor((o.location[1] - oy) / sy), tz = Math.floor((o.location[2] - oz) / sz);
    const under = tiles.filter(f => f.tile[0] === tx && f.tile[1] === ty && (f.tile[2] === tz || f.tile[2] === tz - 1));
    return under.length > 0 && under.every(f => f.actor && !floorStays(f.actor));
  }
  // Markers picked: `keys` (several, in the Spawns and EXALT views: D-1), the gizmo at `active`'s; one thing picked at a
  // time otherwise (a piece selected and a zone picked in the normal view go). keepSet: the wave set picked in the
  // EXALT view's list stays ringed (its row picked them).
  function pickSpawns(keys, active = keys.at(-1) ?? null, keepSet = false) {
    if (keys.length && selected) select(null);
    if (keys.length && pickedZone) pickZone(null);
    setPickedSpawnValue(keys.length ? active : null); setSpawnPicks([...keys]); setSpawnZonePick(null);
    if (!keepSet) setPickedWaveSet(null);
    refreshSpawnMarkers(); placeMissionGizmo();
  }
  function setPickedSpawn(key) { pickSpawns(key ? [key] : []); }
  // Shift or Ctrl+click in the Spawns or EXALT view: the marker added to the markers picked, or taken out.
  function togglePick(key) {
    const now = spawnPicks.includes(key) ? spawnPicks.filter(k => k !== key) : [...spawnPicks, key];
    pickSpawns(now, now.includes(key) ? key : now.includes(pickedSpawn) ? pickedSpawn : now.at(-1));
  }
  // A stream object's group moves by its arrows (a donor's too, an added bomb's: stage SP4), and so does a base pod, Meld
  // point or drop-in point where the spawn family builds (SP6)
  // (not the evac, which follows the landing, nor a deleted array; an array the project adds moves alone)
  const spawnMovable = e => Boolean(e) && (((e.layer === 'stream' || e.layer === 'donor') && e.record.kind !== 'evac' && !spawnDeleted(e))
    || e.layer === 'added'
    || (e.layer === 'base' && spawnEditable(e.record) && spawnFamilyBuilds() && !spawnDeleted(e))
    || (e.layer === 'copy' && spawnFamilyBuilds()));
  // What Delete takes of the picked one: a base point or copy the project edits, an array of a level (deleted) or one
  // it adds (taken away); a deleted one (Restore brings it back)
  const spawnDeletable = e => Boolean(e) && projectsAvailable() && (levelPart(e) || (['base', 'copy'].includes(e.layer) && (spawnMovable(e) || spawnDeleted(e))));
  // The picked spawn point's or mission object's gizmo, made by view_gizmo.js as every view's is: arrows on its marker
  // that move it (a stream object with its group) by whole tiles across and whole levels (64 units) up, whatever Snap
  // says: it stands on a tile, and the Snap button shows that step while it is picked. A no-spawn volume's arrows go in
  // the Snap setting's steps, as a box's: the game reads it as it stands (F-125), not by its tile. A drop-in
  // point turns by quarters on its ring (R) as by [ and ]. Escape during a drag puts it back; Shift on an arrow drags off
  // a copy of one of the map's pods, Meld points and no-spawn volumes, or of a copy.
  const missionGizmoWanted = () => Boolean(spawnMovable(spawnEntry(pickedSpawn)) && pickShown() && projectsAvailable() && !placing
    && !spawnPlacing && !volumesOn && !lightsOn && !zonesOn && !effectsOn);
  // (a drop-in point of the map, or a copy, turns: a pod's facing aims nothing, 18 November 2026)
  const pickedTurns = () => { const e = spawnEntry(pickedSpawn); return Boolean(e) && ['base', 'copy'].includes(e.layer) && TURNED_KINDS.includes(e.record.kind) && spawnMovable(e); };
  // (the no-spawn volumes alone go in the Snap setting's steps; anything else picked, a hold area with its group among
  // them, by whole tiles and levels)
  // (and a radar array, and a capture point picked alone, which the game keeps by their models, not their tiles: 8
  // December 2026)
  const pickedFree = () => {
    const keys = spawnPicks.length ? spawnPicks : [pickedSpawn], one = keys.length === 1 ? spawnEntry(keys[0]) : null;
    return keys.every(k => { const e = spawnEntry(k); return e?.record.kind === 'noSpawn' || levelArray(e); }) || capturePointIn(one?.stream, one?.record);
  };
  const several = () => spawnPicks.length > 1;
  const missionView = createViewGizmo({ camera, dom: renderer.domElement, world, orbit: controls, flashHint,
    leastSnap: () => (pickedFree() ? null : 'tile'),
    at: () => { const e = missionGizmoWanted() ? spawnEntry(pickedSpawn) : null; return e ? gameToView(markerAt(e)) : null; },
    modes: () => (pickedTurns() && !several() ? ['translate', 'rotate'] : ['translate']),
    what: () => (several() ? 'the markers picked move as one by whole tiles'
      : capturePointIn(spawnEntry(pickedSpawn)?.stream, spawnEntry(pickedSpawn)?.record) ? 'a capture point moves within its hold area in the Snap setting\'s steps'
        : levelArray(spawnEntry(pickedSpawn)) ? 'a radar array moves in the Snap setting\'s steps'
        : ['stream', 'donor'].includes(spawnEntry(pickedSpawn)?.layer) ? 'a mission object moves with its group by whole tiles' : 'a spawn point stands on a tile'),
    noTurn: 'A pod\'s or Meld point\'s facing aims nothing, and a mission\'s object isn\'t turned: only a drop-in point turns ([ and ] turn the picked drop-in points)',
    noCopy: () => {
      const e = spawnEntry(pickedSpawn);
      if (several() || levelPart(e)) return null;        // (copyPicks says which aren't; an array or a reinforcement point is copied)
      if (!e || !['base', 'copy'].includes(e.layer)) return 'A mission\'s object isn\'t copied: it is the mission\'s own; moved, it takes its group along';
      const o = e.layer === 'copy' ? copyTemplateOf(missionMoves.get(pickedSpawn)) : e.record;
      return !o ? 'It isn\'t copied' : copyTemplateWhy(o);
    },
    preview: change => {
      const e = spawnEntry(pickedSpawn);
      setMissionDragView(change?.move && e ? (several() ? movedPicks(change.move) : movedPicked(e, change.move)) : null);
      placeStreamRoots(); refreshSpawnMarkers();
    },
    commit: change => {
      const e = spawnEntry(pickedSpawn);
      setMissionDragView(null);
      if (e && change.move && several() && movePicks(change.move)) return;
      if (e && change.move && !several() && moveMissionGroup(e.stream, e.record.actor, change.move)) return;
      if (e && change.turns) {
        const turn = change.turns * QUARTER, hint = `Turned a quarter ${change.turns === 3 ? 'left' : change.turns === 1 ? 'right' : 'twice'}`;
        if (e.layer === 'copy') editSpawnCopy(e.record.actor, { turn }, hint); else editBaseSpawn(e.record.actor, { turn }, hint);
        return;
      }
      placeStreamRoots(); refreshSpawnMarkers();
    },
    revert: () => { setMissionDragView(null); placeStreamRoots(); refreshSpawnMarkers(); },
    copy: change => { setMissionDragView(null); placeStreamRoots(); if (several()) copyPicks(change.move); else copySpawn(pickedSpawn, change.move); } });
  const { controls: missionGizmo, proxy: missionProxy, place: placeMissionGizmo } = missionView;
  // The spawn markers within 18 pixels of a screen point (about the halo's size on screen): [{ key, d (pixels),
  // distance (from the camera) }], nearest the camera first (Ctrl and the wheel: pick_step.js). A click takes the one
  // nearest the pointer.
  function spawnMarkersAt(clientX, clientY) {
    if (!spawnLayer.visible || !spawnLayer.children.length) return [];
    const rect = renderer.domElement.getBoundingClientRect(), out = [];
    // (an EXALT part's model under the pointer: its entry, nearest of all)
    const onModel = exaltModels.modelHit(rayAt(clientX, clientY).ray, shownNow.filter(modelled));
    if (onModel) out.push({ key: onModel.key, d: 0, distance: 0 });
    for (const marker of spawnLayer.children) {
      if (!marker.userData.spawn) continue;       // (a volume's box: its marker is picked)
      marker.updateWorldMatrix(true, false);
      const at = new THREE.Vector3().setFromMatrixPosition(marker.matrixWorld), p = at.clone().project(camera);
      if (p.z > 1 || p.z < -1) continue;
      const d = Math.hypot(rect.left + (p.x + 1) / 2 * rect.width - clientX, rect.top + (1 - p.y) / 2 * rect.height - clientY);
      if (d < 18) out.push({ key: marker.userData.spawn, d, distance: at.distanceTo(camera.position) });
    }
    return out.sort((a, b) => a.distance - b.distance);
  }
  const pickSpawnMarker = (clientX, clientY) => spawnMarkersAt(clientX, clientY).reduce((best, c) => (!best || c.d < best.d ? c : best), null)?.key ?? null;
  // The normal view's click on an EXALT part's model (9 December 2026): its key, picked as a piece is, unless a piece
  // stands in front of it (a capture point of the map's own level is its stream's piece: that piece is its model);
  // null elsewhere.
  function exaltModelAt(clientX, clientY) {
    if (!normalView() || !modelsNow.length) return null;
    const on = exaltModels.modelHit(rayAt(clientX, clientY).ray, modelsNow);
    if (!on) return null;
    const front = pick(clientX, clientY), root = front ? roots.get(front.object.userData.objectId) : null;
    return !front || front.distance >= on.distance - 1 || root === exaltModels.rootOf(spawnEntry(on.key)) ? on.key : null;
  }
  // The objects that draw the picked EXALT parts' models, where the picked markers show: the tile grid goes round them
  // as round a piece selected (cutaway.js tileTargets)
  const exaltPickedRoots = () => (pickShown() ? (spawnPicks.length ? spawnPicks : [pickedSpawn]).map(spawnEntry)
    .filter(e => modelled(e) && !spawnDeleted(e)).map(e => exaltModels.rootOf(e)).filter(r => r?.visible) : []);
  // The no-spawn volumes' boxes under a screen point, a box picked where it is drawn as the other boxes are: in the
  // Spawns view a box the pointer's ray goes into, as the Buildings view picks its boxes (not one the camera is in); in
  // the normal view a box's edge within 6 pixels, as the Floor boxes switch's are, so the pieces inside stay pickable.
  // [{ key, distance (from the camera) }], nearest the camera first (Ctrl and the wheel: pick_step.js).
  function spawnBoxesAt(clientX, clientY) {
    if (!spawnLayer.visible) return [];
    const ray = spawnsOn ? rayAt(clientX, clientY).ray : null, out = [];
    for (const child of spawnLayer.children) {
      const key = child.userData.spawnBox, e = key ? spawnEntry(key) : null, b = e ? spawnBoxNow(e) : null;
      if (!b) continue;
      if (!ray) { const hit = boxEdgeAt(b, clientX, clientY); if (hit) out.push({ key, distance: hit.distance }); continue; }
      const box = new THREE.Box3(gameToView(b), gameToView(b.slice(3))), at = box.containsPoint(ray.origin) ? null : ray.intersectBox(box, new THREE.Vector3());
      if (at) out.push({ key, distance: at.distanceTo(ray.origin) });
    }
    return out.sort((a, b) => a.distance - b.distance);
  }
  const pickSpawnBox = (clientX, clientY) => spawnBoxesAt(clientX, clientY)[0]?.key ?? null;
  // A click in the Spawns view: a marker, else a landing zone to describe, else a no-spawn volume's box, else the
  // picked one let go
  // (Shift or Ctrl+click adds a marker to those picked or takes it out: togglePick; beside them it keeps them)
  function spawnClick(e) {
    const add = e.shiftKey || e.ctrlKey || e.metaKey;
    const key = pickSpawnMarker(e.clientX, e.clientY);
    if (key) { if (add) togglePick(key); else setPickedSpawn(key); return; }
    const z = zoneHit(e.clientX, e.clientY), box = z ? null : pickSpawnBox(e.clientX, e.clientY);
    if (box) { if (add) togglePick(box); else setPickedSpawn(box); return; }
    if (add) return;
    setPickedSpawn(null);
    setSpawnZonePick(z ? z.id : null);
    spawnPanel();
  }
  // A spawn point or mission object named in the build window (`stream`: its stream, null for the base map's): the
  // mission that streams it picked in the header, its marker shown (the Normal switch turned on where neither control
  // shows it, its family too) and picked, the camera on it.
  function showSpawn(actor, stream = null) {
    if (!data) return;
    if (stream === undefined || stream === null) {
      stream = (data.spawns ?? []).some(r => r.actor === actor) ? null
        : Object.entries(data.streams ?? {}).find(([, s]) => (s.missionObjects ?? []).some(o => o.actor === actor))?.[0]
          ?? Object.values(data.donors ?? {}).find(d => (d.missionObjects ?? []).some(o => o.actor === actor))?.stream ?? null;
    }
    if (stream && data.streams?.[stream] && !streamSet.has(stream)) {
      const index = (data.missions ?? []).findIndex(m => (m.streams ?? []).includes(stream));
      if (index >= 0 && headerMissions().some(m => m.index === index)) { $('mission').value = String(index); $('mission').onchange({ target: $('mission') }); }
    }
    if (stream && !data.streams?.[stream]) {
      const kind = Object.entries(data.donors ?? {}).find(([, d]) => d.stream === stream)?.[0];
      const pick = kind && headerMissions().find(m => m.value === `kind:${kind}`);
      if (pick && missionPickValue !== pick.value) { $('mission').value = pick.value; $('mission').onchange({ target: $('mission') }); }
    }
    const key = spawnKey(stream, actor), entry = spawnRecords(data, streamSet, spawnDonor()).find(x => x.key === key)
      ?? spawnRecords(data, streamSet, spawnDonor()).find(x => x.record.actor === actor);
    if (!entry) { flashHint(`${short(actor)} is no spawn point or mission object of the mission the header shows`); return; }
    // (an EXALT level's part shows in the EXALT view; anything else in the Spawns view, or the normal view's switch)
    if (exaltPart(entry, exaltStreams(data))) setSpawnsShown(true, 'exalt');
    else if (spawnsOn && spawnsMode === 'exalt') setSpawnsShown(true, 'spawns');
    else if (!spawnsShown()) setNormalSpawns(true);
    const family = familyOf(entry.record);
    if (spawnFilters[family] === false || (!(family in spawnFilters) && FAMILIES.find(f => f.id === family)?.on === false)) {
      setSpawnFilters({ ...spawnFilters, [family]: true }); remember(SPAWN_FILTERS, JSON.stringify(spawnFilters)); syncSpawnFilters();
    }
    refreshSpawnMarkers();
    setPickedSpawn(entry.key);
    const at = gameToView(markerAt(entry));
    camera.position.add(at.clone().sub(controls.target)); controls.target.copy(at); controls.update();
  }
  function scaleSpawnMarkers() {
    if (!spawnLayer.visible) return;
    for (const marker of spawnLayer.children) {
      if (!marker.userData.spawn) continue;       // (a volume's box keeps its size in the world)
      scaleMarker(marker, camera, marker.position); marker.scale.multiplyScalar(SPAWN_MARKER_SIZE);
    }
  }
  // The Spawns view on or off (Shift+U, the rail's button): the other views step aside, the selection goes, and the
  // landing zones show (a click on one describes it)
  // (`mode`: 'spawns', the Spawns view, or 'exalt', the EXALT view (exalt_wiring.js setExaltShown): one switches to the
  // other where either is on, what is picked let go)
  function setSpawnsShown(on, mode = 'spawns') {
    on = Boolean(on) && spawnsAvailable();
    if (on && spawnsOn && mode !== spawnsMode) {
      if (spawnPlacing) stopSpawnPlacing();
      setSpawnsModeValue(mode); setPickedSpawn(null); setSpawnZonePick(null);
      lightButton(); placeMissionGizmo();
      return;
    }
    if (on === spawnsOn) return;
    if (on) setSpawnsModeValue(mode);
    if (on) {
      if (volumesOn) setVolumesShown(false);
      if (lightsOn) setLightsShown(false);
      if (zonesOn) setZonesShown(false);
      if (effectsOn) setEffectsShown(false);
      stopPickBox(); select(null);
    } else {
      setSpawnZonePick(null);
      stopSpawnPlacing();     // a spawn point asked for from the Add panel and not placed yet goes with its view
    }
    setSpawnsOn(on); showLandingLayer();     // (the zones show with the view: a click on one describes it)
    refreshSpawnMarkers(); lightButton(); placeMissionGizmo();
    if (on && spawnsMode === 'spawns') {
      const shown = shownNow, n = kinds => shown.filter(e => kinds.includes(e.record.kind)).length;
      flashHint(`Spawns view: ${plural(n(['pod']), 'pod')}, ${plural(n(['meld']), 'Meld point')}, ${plural(n(['dropIn']), 'drop-in point')}`
        + `${n(['bomb', 'powerNode', 'capturePoint', 'radar', 'use']) ? `, ${plural(n(['bomb', 'powerNode', 'capturePoint', 'radar', 'use']), 'objective')}` : ''} · click one to see what it is · Shift+U leaves it`);
    }
  }
  // The Normal button's switch: the markers drawn and picked with pieces in the normal view (remembered)
  function setNormalSpawns(on) {
    setNormalSpawnsValue(Boolean(on));
    remember(NORMAL_SPAWNS, normalSpawns ? '1' : '0');
    if (!pickShown() && pickedSpawn) setPickedSpawn(null);
    refreshSpawnMarkers(); lightButton(); placeMissionGizmo();
  }
  function syncSpawnFilters() {
    for (const f of FAMILIES) { const box = $(`spawnShow-${f.id}`); if (box) box.checked = f.id in spawnFilters ? spawnFilters[f.id] !== false : f.on; }
  }
  $('normalSpawns').onchange = e => { setNormalSpawns(e.target.checked); e.target.blur(); };
  $('spawnZoneEdit').onclick = () => { const id = spawnZonePick; setZonesShown(true); if (id) pickZone(id); };
  for (const f of FAMILIES) {
    const box = $(`spawnShow-${f.id}`);
    if (!box) continue;
    box.onchange = e => { setSpawnFilters({ ...spawnFilters, [f.id]: e.target.checked }); remember(SPAWN_FILTERS, JSON.stringify(spawnFilters)); refreshSpawnMarkers(); placeMissionGizmo(); e.target.blur(); };
  }
  syncSpawnFilters();
  // What the install does with spawn points, read as a map opens (spawn-rules.json); the panel says it once it is here
  // The Spawns flyout's "Scripted drop-ins land where placed" (spawns plan, SP8): ticked when the project has the rule;
  // off and greyed, with the reason, where the install plays them where placed already (plain Enemy Within, or a Long War
  // whose loader lacks the drop-in mutator); on a map the install's ExcludeMaps names (the Chryssalid Hive) and no rule,
  // a line says the variant, under a name of its own, loses that. A ticked box stays clickable, to take the rule off.
  function syncSpawnRule() {
    const box = $('dropInsPlaced'), note = $('dropInsNote');
    if (!box || !note) return;
    const on = validSpawnRules(projectSpawnRules), r = spawnRulesData;
    const why = !r ? '' : r.kind === 'ew' ? 'Plain Enemy Within lands scripted drop-ins where they are placed already.'
      : r.dropIns === 'absent' ? 'This install\'s Long War has no drop-in mutator in its loader: scripted drop-ins land where placed already.' : '';
    box.checked = on;
    box.disabled = Boolean(why) && !on;
    box.indeterminate = projectSpawnRules != null && !on;     // a rule this page can't read: saved back as it is
    const lines = [];
    if (why) lines.push(why);
    if (projectSpawnRules != null && !on) lines.push('The project has a spawn rule this editor doesn\'t know; the Build refuses it. Click to take it off.');
    if (!on && !why && r?.excluded) lines.push(`Long War's ExcludeMaps names ${activeMapId}, so it lands its scripted drop-ins where placed; the variant has a name of its own and loses that unless this is ticked.`);
    note.textContent = lines.join(' ');
    note.hidden = !lines.length;
  }
  function setSpawnRule(next) {
    const before = projectSpawnRules;
    if (JSON.stringify(before) === JSON.stringify(next)) return;
    const put = v => { setProjectSpawnRules(v); syncSpawnRule(); spawnPanel(); };
    gizmo.record({ label: 'Change spawn rule', redo: () => put(next), undo: () => put(before) });
    flashHint(next ? 'Scripted drop-ins land where placed: the Build excludes the variant from Long War\'s drop-in mutator' : 'Scripted drop-ins as the install plays them');
  }
  $('dropInsPlaced').onchange = e => setSpawnRule(e.target.checked ? { dropIns: 'placed' } : null);
  function loadSpawnRules() {
    setSpawnRulesData(null);
    if (!spawnsAvailable()) return;
    const id = activeMapId;
    ask(`/maps/${encodeURIComponent(id)}/spawn-rules.json`).then(rules => {
      if (id === activeMapId) { setSpawnRulesData(rules); spawnPanel(); syncSpawnRule(); }
    }).catch(() => {});
  }
  // The piece list's Spawn points kind (18 November 2026: new spawns from the Add panel too): a Pod and a Meld
  // point, each placed with a click as a copy of the map's first plain pod or first Meld point (SP7's copies: the Build
  // clones the template, a pod with a pod index of its own), where the spawn family builds
  function spawnAddEntries() {
    if (!spawnsAvailable()) return [];
    const out = [], exalt = exaltStreams(data);
    // (an array of an EXALT level, F1: offered where the map has a level of one, its own or an added kind's donor;
    // placed as a copy of the level's first array, or the picked one, where the project serves that mission)
    const levels = [...exalt].map(s => data.streams?.[s] ?? Object.values(data.donors ?? {}).find(d => d.stream === s));
    const arrays = levels.flatMap(l => (l?.missionObjects ?? []).filter(o => o.kind === 'radar'));
    if (arrays.length) {
      out.push({ key: 'spawn:radar', id: 'spawn-new-radar', spawnAdd: 'radar', name: 'Radar array', kind: 'Spawn points', pkg: 'a copy of one of the mission level\'s arrays',
                 detail: 'Placed on a tile in the EXALT view; a covert extraction\'s calls its template\'s reinforcements', count: arrays.length, builds: true,
                 title: 'A new radar array of the data recovery or covert extraction the header shows: click the tile it is to stand on. The Build clones one '
                   + 'of the level\'s arrays with its components; a covert extraction\'s carries its template\'s number (its panel gives it another). '
                   + 'Move, copy, delete and number it in the EXALT view',
                 sources: [], pivotIndex: 0, materials: [], milestone: 1, role: null, size: [0, 0, 0], extent: 0, mesh: '',
                 text: 'radar array exalt objective hack covert extraction data recovery' });
    }
    if (!spawnFamilyBuilds()) return out;
    for (const kind of SPAWN_COPY_KINDS) {
      const template = addTemplate(data.spawns, kind);
      if (!template) continue;
      const name = KINDS[kind].label, of = template.fresh ? '' : short(template.actor), volume = kind === 'noSpawn';     // (a fresh volume has no actor: a map with no no-spawn volume of its own)
      out.push({ key: `spawn:${kind}`, id: `spawn-new-${kind}`, spawnAdd: kind, name, kind: 'Spawn points',
                 pkg: template.fresh ? 'made from one of the map\'s volumes' : `a copy of ${of}`,
                 detail: kind === 'pod' ? 'Placed on a tile, with a pod index of its own' : volume ? 'Placed round the click (over whole tiles with Snap on tiles); keeps aliens and civilians out'
                   : 'Placed on a tile, with its values',
                 count: (data.spawns ?? []).filter(o => o.kind === kind && !o.landing).length, builds: true,
                 title: volume ? `A new no-spawn volume: click where it is to stand. ${template.fresh ? 'It is 3 by 3 tiles and four levels high, made from one of the map\'s plain volumes'
                   : `It is a copy of ${of}, its size and values`}; the game places no alien or civilian inside it. Move, size, copy, delete and set what it keeps out in the Spawns view`
                   : `A new ${name.toLowerCase()}: click the tile it is to stand on. It is a copy of ${of}, with its values and the way it faces; `
                   + 'move, turn, copy, delete and give it values in the Spawns view',
                 sources: [], pivotIndex: 0, materials: [], milestone: 1, role: null, size: [0, 0, 0], extent: 0, mesh: '',
                 text: `${name} spawn point ${kind === 'pod' ? 'pod aliens enemies' : volume ? 'no spawn volume block keep out aliens civilians' : 'meld canister'}`.toLowerCase() });
    }
    return out;
  }

  // The mission picked changed (the edit hub's mission run, edit_hub.js): the markers and the picked one's gizmo; a
  // place mode of a level the header no longer shows (an array, an EXALT part or a stage's point) stops, so a click
  // never adds to a mission out of sight.
  onHub('mission', 'spawns', () => {
    refreshSpawnMarkers();
    if (spawnPlacing?.stream && !spawnEntriesNow.some(e => e.stream === spawnPlacing.stream)) stopSpawnPlacing();
    placeMissionGizmo();
  });
  // A no-spawn volume's box dragged by a face handle (the edit hub's spawn-box run): the markers.
  onHub('spawn-box', 'spawns', () => { refreshSpawnMarkers(); });
  // (the zones changed: the evac follows the landing its mission uses)
  onHub('zone-edit', 'spawns', () => { refreshSpawnMarkers(); });
  // (the cleared mark or a Long War level switched: a level off shows none of its spawn points)
  onHub('cleared', 'spawns', () => { if (data) refreshSpawnMarkers(); });

  // An added mission's part placed by the EXALT view's list (exalt_wiring.js exaltPlace): its group moved by `delta`, a
  // hold area's volume then given `box`; the moves, for one undo step.
  function placedLevel(stream, actor, { delta = [0, 0, 0], box = null }, from = missionMoves) {
    const moved = movedMissions(stream, actor, delta, from);
    return box ? editedLevel(stream, actor, { box }, moved) : moved;
  }
  return { addedTemplateOf, arrayTemplate, baseSpawnOf, bombHelperFix, boxEdit, boxEdited, capturePointAt, copySpawn, exaltModelAt,
           exaltPickedRoots, markerAt, modelled,
           modelShown: e => exaltModels.hasModel(e), spawnClip, deleteSpawn,
           deletedMoves, editBaseSpawn, editedCopies, editLevel, levelArray, levelPoint, mirrorSpawn, movedPicks, movePicks, pickSpawns,
           placedLevel, placeHit,
           placeClips, sequenceNow, shownSpawns, stateKeyOf,
           spawnDeletable, spawnDonor, spawnFacing, togglePick, unmirroredWhy,
           editedSpawns, editSpawnCopy, loadSpawnRules, missionFloorLost, missionGizmo, missionGizmoWanted, missionKey,
           missionOverrides, missionProxy, missionReached, moveMissionGroup, NORMAL_SPAWNS, pickSpawnBox, pickSpawnMarker,
           spawnBoxesAt, spawnMarkersAt,
           placeMissionGizmo, placeSpawn, refreshSpawnMarkers, resetBaseSpawn, scaleSpawnMarkers, setMissionMoves,
           setNormalSpawns, setPickedSpawn, setSpawnRule, setSpawnsShown, showSpawn, spawnAddEntries, spawnAt,
           spawnBoxNow, spawnClick, spawnCopyRecords, spawnDeleted, spawnEntry, spawnFamilyBuilds, spawnLayer,
           spawnMovable, spawnPanel, spawnsAvailable, spawnsShown, startSpawnPlacing, stopSpawnPlacing, streamObjects,
           syncSpawnFilters, syncSpawnRule, TURNED_KINDS };
}
