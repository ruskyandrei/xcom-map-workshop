// Delete, Reset piece and Reset all (refactor stage P8). Here:
// - a step that touches many pieces put under the busy mark (heavy), and undo and redo of a large step (undoStep);
// - Delete: an added piece goes, an original is hidden and returns with undo or Reset all, one undo step
//   (deleteSelection, deleteNow);
// - Reset piece: the selection back where the map has it, a light's values too, one undo step (resetSelected);
// - Reset all: the map as exported, one undo step (resetAll).
//
// createDeleteReset takes what it needs of app.js as one argument object, when app.js makes it: the gizmo, the
// selection's pieces and boxes, the busy mark, the pieces', lights', effects' and boxes' roots added and taken away,
// the map's buildings changed and restored, the map's size, the cleared mark's follow-ups, the spawn moves and rule, a
// broken piece drawn and the hints. What the other areas draw after a step follows the edit hub's runs (clear,
// landing-zones, project-missions: edit_hub.js). It keeps no state of its own.
import { TILE } from './constants.js';
import { areaBindings, buildingMeta, clearedParts, data, effectRoots, groups, hintTimer, landingZones,
         lightRoots, missionMoves, ownSet, patchAreas, pickedEffect, projectAtmosphere, projectBackgroundSound, projectPatches, projectCleanup, projectSun, projectSkyranger,
         project, projectDiagonal, projectMapInfo, projectMissions, projectSpawnRules, projectIdentity, setProjectIdentity, projectLoadoutArea, setProjectLoadoutArea, roots,
         setAreaBindings, setPatchAreas, setProjectAtmosphere, setProjectBackgroundSound, setProjectPatches, setProjectCleanup, setProjectSun, setProjectSkyranger,
         setProjectDiagonal, setProjectMapInfo, projectRain, setProjectRain,
         setClearedParts, setGroups, setLandingZones, setLightsDirty, setMergedBuildings, setPickedZone,
         setProjectMissions, setProjectSpawnRules, stage, volumesOn } from './editor_state.js';
import { runHub } from './edit_hub.js';
import { independentIdentity, isOriginalPlane, PATCH_ID } from './project.js';
import { cloneGroups } from './groups.js';
import { cloneBlasts, isStream } from './piece_records.js';
import { selectionWords } from './selection.js';
import { plural } from './dom_words.js';

export function createDeleteReset({ addEffectRoots, addLightRoots, addRoots, addedObject, baseMatrix, buildRoot, busy, BUSY_PIECES, movedMatrix,
                                    clearedChanged, copyable, deleteVolumes, drawBroken, effectViewOnly, flashHint, redrawStates,
                                    gizmo, liveVolumes, mapEdits, mapRestoreChange, nextFrame, patchDelete, removeEffectRoots,
                                    removeLightRoots, removeRoots, restingHint, sceneChanged, selectedBoxes,
                                    setLightValues, setMissionMoves, setStage, syncSpawnRule, valuesEdited }) {
  // Delete: an added piece goes; an original is hidden (and returns with undo or Reset all).
  // A step that touches many pieces (BUSY_PIECES or more) puts the busy mark up first, so the page says what it is
  // doing instead of standing still (plan "faster editor", L3); a small one runs at once.
  function heavy(message, count, work) {
    if (count < BUSY_PIECES) return work();
    return busy(message, async () => { work(); await nextFrame(); }, { now: true });
  }
  // Undo and redo: a large step (a paste or a delete of many pieces says its size) under the busy mark. Once it is done,
  // the resting hint takes the place of a notice about what was undone ("Deleted 402 pieces · Ctrl+Z brings them back").
  function undoStep(redo = false) {
    const size = (redo ? gizmo.peekRedo() : gizmo.peekUndo())?.size ?? 0;
    heavy(`${redo ? 'Redoing' : 'Undoing'} a step of ${plural(size, 'piece')}…`, size, () => {
      if (redo) gizmo.redo(); else gizmo.undo();
      clearTimeout(hintTimer); restingHint();
    });
  }
  function deleteSelection(quiet = false) {
    if (volumesOn) { deleteVolumes(); return; }
    // (a Long War patch level's part picked in the Patches view: deleted from the variant's copy of its level there,
    // patches_wiring.js)
    if (patchDelete()) return;
    const count = copyable().length;
    heavy(`Deleting ${plural(count, 'piece')}…`, count, () => deleteNow(quiet));
  }
  // (`only`: those pieces, not the selection, whose locked groups bring their whole groups: a look change's)
  function deleteNow(quiet = false, only = null) {
    const targets = only ?? copyable(), boxes = only ? [] : selectedBoxes();
    if (!targets.length && !boxes.length) {
      const fx = effectRoots.get(pickedEffect);
      if (ownSet.size) flashHint('The map\'s own building is not deleted: its boxes are the map\'s');
      else if (fx) flashHint(`It isn't deleted: ${effectViewOnly(fx.userData.source, 'delete') ?? 'it is deleted'}`);
      return;
    }
    const pieces = targets.filter(r => !r.userData.light && !r.userData.effect), lights = targets.filter(r => r.userData.light);
    const added = pieces.filter(r => r.userData.source.added), originals = pieces.filter(r => !r.userData.source.added);
    const addedLights = lights.filter(r => r.userData.source.added), originalLights = lights.filter(r => !r.userData.source.added);
    // effects and sounds (effects and sounds plan, FX3): those the export lets an edit delete
    const effects = targets.filter(r => r.userData.effect && !effectViewOnly(r.userData.source, 'delete'));
    const addedEffects = effects.filter(r => r.userData.source.added), originalEffects = effects.filter(r => !r.userData.source.added);
    const kept = targets.filter(r => r.userData.effect && effectViewOnly(r.userData.source, 'delete'));
    if (kept.length && kept.length === targets.length && !boxes.length) { flashHint(`It isn't deleted: ${effectViewOnly(kept[0].userData.source, 'delete')}`); return; }
    const before = gizmo.picks();
    gizmo.record({ label: 'Delete',
      size: targets.length,
      redo: () => {
        removeRoots(added); removeLightRoots(addedLights); removeEffectRoots(addedEffects);
        for (const r of [...originals, ...originalLights, ...originalEffects, ...boxes]) r.userData.deleted = true;
        runHub('clear'); setLightsDirty(true); gizmo.setSelection([]); sceneChanged();
      },
      undo: () => {
        addRoots(added); addLightRoots(addedLights); addEffectRoots(addedEffects);
        for (const r of [...originals, ...originalLights, ...originalEffects, ...boxes]) r.userData.deleted = false;
        runHub('clear'); setLightsDirty(true); gizmo.setSelection(before.ids, before.active, before.loose); sceneChanged();
      },
    });
    const what = selectionWords([...targets, ...boxes]);
    if (!quiet) flashHint(`Deleted ${what} · Ctrl+Z brings ${targets.length + boxes.length === 1 ? 'it' : 'them'} back${ownSet.size ? ' · the map\'s own building stays' : ''}`);
  }
  // Reset piece: the selection back where the map has it, each piece at the size it has (Reset size is the size's own:
  // the size tool plan); a light's values too. One undo step.
  function resetSelected() {
    const selection = gizmo.selection(), lights = selection.filter(r => r.userData.light && valuesEdited(r));
    // an effect kept where it stands (follow none): back to following its piece (effects and sounds plan, Part C)
    const stays = selection.filter(r => r.userData.effect && r.userData.stays);
    // an effect's or sound's values (stage FX5): back to the map's
    const valued = selection.filter(r => r.userData.effect && r.userData.values), fxValues = valued.map(r => r.userData.values);
    if (!lights.length && !stays.length && !valued.length) { gizmo.resetSelection(); return; }
    const moved = selection.filter(r => r.userData.edit), before = moved.map(r => r.matrix.clone()), home = moved.map(r => gizmo.homeMatrix(r));
    const values = lights.map(r => ({ ...r.userData.values }));
    gizmo.record({ label: 'Reset',
      redo: () => { gizmo.applyMatrices(moved, home); for (const r of lights) setLightValues(r, r.userData.baseValues); for (const r of stays) r.userData.stays = false; for (const r of valued) r.userData.values = null; sceneChanged(); },
      undo: () => { gizmo.applyMatrices(moved, before); lights.forEach((r, k) => setLightValues(r, values[k])); for (const r of stays) r.userData.stays = true; valued.forEach((r, k) => { r.userData.values = fxValues[k]; }); sceneChanged(); },
    });
  }
  // New maps keep their blank patch on Reset all. Recreate it on the local corner
  // plane, even if a Look replaced its donor. Older projects keep the exported floor.
  async function resetAll() {
    const current = project, doc = current?.doc;
    if (!doc?.blankBase || !doc.added?.some(a => a.id === PATCH_ID)) return resetPieces();
    const planes = [...roots.values()].filter(r => isOriginalPlane(data, r.userData.source));
    const held = document.body.inert;
    document.body.inert = true;
    try {
      // Match starter_surface.ORIGIN. Exported component centres have single-precision drift.
      const [nx, ny] = doc.blankBase.grid, [x, y] = [-2112, -1344];
      const source = planes.find(({ userData: { source: o } }) =>
        Math.abs(o.location[0] - x - 4.5 * TILE) < 0.01 && Math.abs(o.location[1] - y - 4.5 * TILE) < 0.01)?.userData.source;
      if (!source) throw Error('The original ground template is missing.');
      const location = [x, y, 0], rotation = [0, 0, 0];
      const generated = { kind: 'ground', version: 5, ground: { shape: 'patch', free: 1, plain: true,
        x0: 0, y0: 0, x1: nx * TILE, y1: ny * TILE, z0: -6, z1: 0 } };
      const patch = await buildRoot(addedObject(source, movedMatrix(source, location, rotation, null),
        { actor: source.actor + '_copy1', entity: PATCH_ID, location, rotation, generated }));
      if (current === project) resetPieces(patch, planes);
    } catch (error) { flashHint(`Could not reset the ground. ${error.message}`); }
    finally { document.body.inert = held; }
  }
  // Reset the whole scene in one undo step, including the initial ground if any.
  function resetPieces(patch = null, planes = []) {
    const all = [...roots.values()], lights = [...lightRoots.values()];
    const added = all.filter(r => r.userData.source.added), deleted = [...all, ...lights].filter(r => r.userData.deleted);
    const flagged = all.filter(r => !r.userData.source.added && r.userData.flags), flagsBefore = flagged.map(r => r.userData.flags);
    const listed = all.filter(r => !r.userData.source.added && r.userData.hidesWithFloor);
    const durability = all.filter(r => !r.userData.source.added && r.userData.durability != null)
      .map(r => [r, r.userData.durability]);
    // the map's own pieces broken (Break, E6) are mended: their blasts and Breaks further in battle go (review finding 28)
    const broken = all.filter(r => !r.userData.source.added && r.userData.blasts?.length);
    const brokenBefore = broken.map(r => ({ blasts: cloneBlasts(r.userData.blasts), further: Boolean(r.userData.breaksFurther) }));
    // (and its props built broken are whole again: the broken props plan)
    const stated = all.filter(r => !r.userData.source.added && r.userData.propState), statesBefore = stated.map(r => r.userData.propState);
    const moved = [...all, ...lights].filter(r => r.userData.edit && !r.userData.source.added);
    const addedLights = lights.filter(r => r.userData.source.added), changed = lights.filter(r => !r.userData.source.added && valuesEdited(r));
    // effects and sounds: copies go, deleted ones return, moved ones go home, kept ones follow their piece again
    const fx = [...effectRoots.values()].filter(r => !isStream(r.userData.source));
    const addedEffects = fx.filter(r => r.userData.source.added), stays = fx.filter(r => r.userData.stays);
    const valued = fx.filter(r => !r.userData.source.added && r.userData.values), fxValues = valued.map(r => r.userData.values);
    deleted.push(...fx.filter(r => r.userData.deleted && !r.userData.source.added));
    moved.push(...fx.filter(r => r.userData.edit && !r.userData.source.added));
    // the map's own buildings changed or deleted come back as the map has them too
    const edits = mapEdits(), restore = mapRestoreChange([...edits.changed, ...edits.gone]);
    // the project's own buildings go: their boxes, which the buildings are made from
    const ownBoxes = liveVolumes().filter(r => !buildingMeta.get(r.userData.volume.building)?.map);
    if (!added.length && !deleted.length && !moved.length && !flagged.length && !listed.length && !broken.length && !groups.size && !addedLights.length && !changed.length && !areaBindings.size && !restore.count
        && !addedEffects.length && !stays.length && !valued.length && !durability.length
        && !ownBoxes.length && !stage && !landingZones && !clearedParts && !projectMissions && !missionMoves.size && !projectSpawnRules
        && !projectBackgroundSound && !projectMapInfo && !projectAtmosphere && !projectRain && !projectSun && !projectSkyranger && !projectDiagonal
        && !projectPatches && !projectCleanup && !projectIdentity && projectLoadoutArea == null && !patchAreas.size) return;
    // (the map's pieces sized go back to their own size too: the size tool plan)
    const before = moved.map(r => r.matrix.clone()), home = moved.map(r => baseMatrix(r)), picks = gizmo.picks();
    const sizesBefore = moved.map(r => r.userData.sizeBy ?? null), unsized = moved.map(() => null);
    // the map's own grid, landing zones and no part cleared
    const map = { stage, zones: landingZones ? landingZones.map(z => ({ ...z })) : null, parts: clearedParts,
                  missions: projectMissions ? projectMissions.map(e => ({ ...e })) : null, moves: new Map(missionMoves),
                  rules: projectSpawnRules, sound: projectBackgroundSound, info: projectMapInfo, atmosphere: projectAtmosphere, sun: projectSun,
                  skyranger: projectSkyranger, diagonal: projectDiagonal, rain: projectRain,
                  // (Long War's patch levels as the map streams them, their areas as the levels have them)
                  patches: projectPatches, cleanup: projectCleanup, identity: projectIdentity, loadoutArea: projectLoadoutArea, areas: new Map(patchAreas) };
    const mapState = m => {
      setClearedParts(m.parts ?? null); setLandingZones(m.zones ? m.zones.map(z => ({ ...z })) : null);
      setProjectBackgroundSound(m.sound ?? null);
      setProjectMapInfo(m.info ?? null);
      setProjectIdentity(m.identity ?? null);
      setProjectLoadoutArea(m.loadoutArea ?? null);
      setProjectAtmosphere(m.atmosphere ?? null);
      setProjectRain(m.rain);
      setProjectSun(m.sun ?? null);
      setProjectSkyranger(m.skyranger ?? null);
      setProjectDiagonal(m.diagonal ?? null);
      setProjectCleanup(m.cleanup ?? null); setProjectPatches(m.patches ?? null); setPatchAreas(new Map(m.areas ?? []));
      setProjectMissions(m.missions ? m.missions.map(e => ({ ...e })) : null);
      setMissionMoves(new Map(m.moves ?? []));
      setProjectSpawnRules(m.rules ?? null); syncSpawnRule();
      setMergedBuildings(null); setPickedZone(null); setStage(m.stage); clearedChanged();
      // the zones drawn, the header's Mission picker (edit_hub.js)
      runHub('landing-zones'); runHub('project-missions');
    };
    const groupsBefore = cloneGroups(), valuesBefore = changed.map(r => ({ ...r.userData.values })), bindingsBefore = new Map(areaBindings);
    gizmo.record({ label: 'Reset all',
      redo: () => {
        for (const r of flagged) r.userData.flags = null;
        for (const r of listed) r.userData.hidesWithFloor = false;
        for (const [r] of durability) r.userData.durability = null;
        for (const r of broken) { r.userData.blasts = null; r.userData.breaksFurther = false; drawBroken(r); }
        for (const r of stated) r.userData.propState = null;
        if (stated.length) redrawStates(stated);
        removeRoots(added); removeLightRoots(addedLights); removeEffectRoots(addedEffects); for (const r of stays) r.userData.stays = false;
        for (const r of valued) r.userData.values = null;
        for (const r of deleted) r.userData.deleted = false;
        for (const r of planes) r.userData.deleted = true;
        if (patch) addRoots([patch]);
        gizmo.applyMatrices(moved, home, unsized);
        for (const r of changed) setLightValues(r, r.userData.baseValues);
        restore.redo();
        for (const r of ownBoxes) r.userData.deleted = true;
        const blank = Boolean(project?.doc.blankBase);
        mapState({ stage: null, zones: null, parts: null, missions: blank ? [{ record: 0 }] : null,
                   identity: blank ? independentIdentity(map.identity) : null, rules: null });
        setAreaBindings(new Map()); setGroups(new Map()); runHub('clear'); setLightsDirty(true); sceneChanged();
      },
      undo: () => {
        if (patch) removeRoots([patch]);
        for (const r of planes) r.userData.deleted = false;
        flagged.forEach((r, k) => { r.userData.flags = flagsBefore[k]; });
        for (const r of listed) r.userData.hidesWithFloor = true;
        for (const [r, value] of durability) r.userData.durability = value;
        broken.forEach((r, k) => { r.userData.blasts = cloneBlasts(brokenBefore[k].blasts); r.userData.breaksFurther = brokenBefore[k].further; drawBroken(r); });
        stated.forEach((r, k) => { r.userData.propState = statesBefore[k]; });
        if (stated.length) redrawStates(stated);
        addRoots(added); addLightRoots(addedLights); addEffectRoots(addedEffects); for (const r of stays) r.userData.stays = true;
        valued.forEach((r, k) => { r.userData.values = fxValues[k]; });
        for (const r of deleted) r.userData.deleted = true; gizmo.applyMatrices(moved, before, sizesBefore);
        changed.forEach((r, k) => setLightValues(r, valuesBefore[k]));
        restore.undo();
        for (const r of ownBoxes) r.userData.deleted = false;
        mapState(map);
        setAreaBindings(new Map(bindingsBefore)); setGroups(cloneGroups(groupsBefore)); runHub('clear'); setLightsDirty(true);
        gizmo.setSelection(picks.ids, picks.active); sceneChanged();
      },
    });
  }

  return { deleteNow, deleteSelection, resetAll, resetSelected, undoStep };
}
