// The scene to and from a document (refactor stage P3). editStateNow reads the edits on screen as a project records
// them, sorted: the map's pieces, lights and effects changed or deleted (overrides), what was added (records written
// by piece_records.js's recordOf), the groups, the map's size, the buildings, the cleared map with its landing zones
// and missions, the spawn rules and the picture. applyState puts such a state on the map as exported; the records
// naming what this export lacks are given back, to be kept and saved back unchanged. A project's file, its drafts and
// the prefab builder's document all go through these two (editState keeps editStateNow's answer for one edit event,
// the edit hub's memo). Before a state is applied, the scene goes back to the map as exported (clearEdits); a note of
// what the state could not put back goes into the import notes (projectNote). The edits on screen are also counted by
// kind (changes: the edit status, and whether a trial has edits to keep).
//
// createDocumentState takes what it needs of app.js as one argument object, when app.js makes it: the roots' makers
// and readers, the lights', effects' and spawn points' records and their edits cleared, the groups', buildings' and
// map grid's own parts, and the panel's helpers.
// The shared state it reads and writes is editor_state.js's.
import * as THREE from 'three';
import { clearedPartsOf } from './clear_parts.js';
import { COVER_KIND } from './cover.js';
import { LADDER_KIND } from './ladder_path.js';
import { areaBindings, builder, builderMode, clearedParts, copySerial, data, effectRoots,
         diagonalCarried, diagonalCarriedOver, eventMemo, landingZones, library, lightIndex, lightRoots, loadErrorCount,
         missionMoves, patchAreas, projectAtmosphere, projectRain, projectBackgroundSound, projectPatches, projectCleanup, projectSun, projectSkyranger, projectDiagonal, projectMapInfo, projectMissions,
         projectPicture, projectSpawnRules, projectIdentity, setProjectIdentity, projectLoadoutArea, setProjectLoadoutArea, roots,
         setClearedParts, setCopySerial, setDiagonalCarriedOver, setGroups, setLandingZones,
         setLiveCache, setLoadErrorCount, setMergedBuildings, setPatchAreas, setProjectAtmosphere, setProjectBackgroundSound, setProjectPatches, setProjectCleanup, setProjectSun,
         setProjectSkyranger, setProjectDiagonal, setProjectMapInfo, setProjectRain,
         setProjectMissions, setProjectPicture, setProjectSpawnRules, stage, starterSurface, setStarterSurface, volumeRoots } from './editor_state.js';
import { handFromSaved, savedDiagonal } from './diagonal_marks.js';
import { cloneBlasts, isStream, optionsOf, recordOf, sourceKey } from './piece_records.js';
import { offered } from './prop_breaking.js';
import { deletedPart } from './project_open.js';
import { isOriginalPlane, memberKey, PATCH_ID, pruneGroups, sizeOrNull, sortState, targetKey, tidyArea, tidyLandingZone, tidyPatches, validArea, validBuilding, validLandingZone,
         validPicture, validPrefabMark, validStage, stateKey } from './project.js';
import { areaKey } from './patch_rules.js';
import { NEW_VOLUME, SPAWN_COPY_KINDS, copyEntryOf, exaltStreams, levelOf, spawnEntryOf, spawnKey } from './spawns_view.js';
import { addedArrayEntryOf, addedPointEntryOf, arrayNumbers, streamEntryOf } from './stream_records.js';
import { plural, short } from './dom_words.js';
import { addProjectNote } from './scene_start.js';

export function createDocumentState({ $, actorPose, addedEffectOf, addedLightOf, addedObject, addEffectRoots,
                                      addLightRoots, addRoots, applyEffectRecord, applyLightRecord, baseMatrix,
                                      baseSpawnOf, buildRoots, clearedChanged, clearEffectEdits, clearLightEdits,
                                      cloneGroups, coverOf, coverVersion, drawBroken, editChanged, effectEdited,
                                      effectState, gizmo, ladderOf, lightEdited, lightState, liveMembers, loadForeignTemplates,
                                      mapBreakable, memberOf, missionKey, missionOverrides, modelSource, movedMatrix, ownSize,
                                      prepareShapes, redrawStates, removeRoots, savedBuildings, sceneChanged, setBuildings, setMissionMoves,
                                      setStage, spawnCopyRecords, streamObjects, syncSpawnRule, templateFor }) {
  function editStateNow() {
    const overrides = new Map(), added = new Map();     // (`added`: units while the roots are read, then their records)
    for (const root of roots.values()) {
      const o = root.userData.source;
      if (o.added && o.cover) {      // a cover block: its recipe (a version that makes its type), size and cover, at its corner
        added.set(o.actor, { form: 'cover', id: o.added.entity, actor: o.actor,
                             template: { ...o.added.template, version: coverVersion(o.added.template.version, o.cover.type) }, cover: o.cover,
                             ...actorPose(o, root.matrix) });
      } else if (o.added && o.ladder) {      // an invisible ladder: its recipe, type and height, at its foot
        added.set(o.actor, { form: 'ladder', id: o.added.entity, actor: o.actor, template: { ...o.added.template }, ladder: o.ladder,
                             ...actorPose(o, root.matrix) });
      } else if (o.added) {
        let unit = added.get(o.actor);
        if (!unit) {
          // (its tint, made numbers, flags and a broken copy's blasts: its state)
          // (its pose with its size divided out, the size in its state: the size tool plan)
          unit = { id: o.added.entity, actor: o.actor, from: o.added.from, components: [], ...actorPose(o, root.matrix, root.userData.sizeBy ?? null),
                   prefab: o.prefab, partner: o.partner, rootData: root.userData };
          if (builderMode && builder.metadata.get(o.actor)?.recipe) unit.recipe = builder.metadata.get(o.actor).recipe;
          else if (builderMode && !builder.metadata.has(o.actor) && o.foreign?.key)
            unit.recipe = { key: o.foreign.key, name: library?.entry(o.foreign.key)?.name ?? short(data.meshes[o.mesh].name) };
          added.set(o.actor, unit);
        }
        unit.components.push(o.component);
      } else if ((root.userData.deleted || root.userData.edit || root.userData.flags || root.userData.blasts?.length
                  || root.userData.hidesWithFloor || root.userData.propState || root.userData.durability != null) && !overrides.has(sourceKey(o))) {
        // (flags, blasts, a prop's state or a size alone: an override with no pose, the piece where the map has it; a
        // deleted piece has none of them; a piece sized where it stands writes its size and no pose, the size tool plan)
        const target = { package: o.sourcePackage, level: o.layer, actor: o.actor };
        const size = sizeOrNull(root.userData.sizeBy), pose = root.userData.edit ? actorPose(o, root.matrix, root.userData.sizeBy ?? null) : null;
        const moved = pose && (!size || pose.rotation.some((v, k) => v !== o.rotation[k]) || pose.location.some((v, k) => Math.abs(v - o.location[k]) > 1e-3));
        overrides.set(sourceKey(o), root.userData.deleted ? { target, deleted: true }
          : { target, ...(moved ? pose : {}), ...(size ? { sizeBy: size } : {}), ...(root.userData.flags ? { flags: { ...root.userData.flags } } : {}),
              ...(root.userData.blasts?.length ? { blasts: cloneBlasts(root.userData.blasts) } : {}),
              ...(root.userData.blasts?.length && root.userData.breaksFurther ? { breaksFurther: true } : {}),
              ...(root.userData.hidesWithFloor ? { hidesWithFloor: true } : {}),
              ...(root.userData.durability != null ? { durability: root.userData.durability } : {}),
              ...(root.userData.propState ? { state: root.userData.propState } : {}) });
      }
    }
    for (const [actor, unit] of added) added.set(actor, recordOf(unit));
    const areaLightBindings = lightState(overrides, added);
    effectState(overrides, added);
    // A group keeps the pieces still on the map and the groups inside it; one left with fewer than two members isn't
    // saved (its last member takes its place in the group it was in).
    const saved = cloneGroups();
    for (const g of saved.values()) for (const [k, m] of [...g.members]) if (m.group === undefined && !liveMembers().has(k)
      && !(builderMode && builder.kept.some(p => memberKey({ added: p.actor }) === k))) g.members.delete(k);
    const kept = [...pruneGroups(saved).values()].map(g => ({ id: g.id, locked: g.locked, breakTogether: g.breakTogether, members: [...g.members.values()],
                                                               ...(g.prefab ? { prefab: g.prefab } : {}) }));
    return sortState({ overrides: [...overrides.values(), ...missionOverrides(), ...patchAreaOverrides()], added: [...added.values(), ...spawnCopyRecords()], groups: kept, areaLightBindings, stage,
                      buildings: savedBuildings(), cleared: clearedParts, landingZones, missions: projectMissions,
                      spawnRules: projectSpawnRules, picture: projectPicture, backgroundSound: projectBackgroundSound,
                      lwrMapInfo: projectMapInfo, atmosphere: projectAtmosphere, rain: projectRain, sun: projectSun, skyranger: projectSkyranger,
                      diagonalCover: savedDiagonal(projectDiagonal, diagonalCarried, diagonalCarriedOver), patches: projectPatches,
                      exaltCleanup: projectCleanup, mapIdentity: projectIdentity, loadoutArea: projectLoadoutArea, starterSurface });
  }
  // A Long War patch level's rework areas the project places, sizes or deletes (the patch levels plan, Part D:
  // editor_state patchAreas), as its overrides: { target, area } or { target, deleted }.
  function patchAreaOverrides() {
    const out = [];
    for (const [key, edit] of patchAreas) {
      const at = key.indexOf('|'), target = { package: key.slice(0, at), level: 'stream', actor: key.slice(at + 1) };
      out.push(edit.deleted ? { target, deleted: true } : { target, area: tidyArea(edit) });
    }
    return out;
  }
  // Put a project state on the map: originals moved or deleted, copies added. Records naming pieces this export does
  // not have are returned, to be kept and saved back unchanged; nothing is matched by short name.
  const foreignNoted = new Set();
  async function applyState(state, progress = null, templates = null) {
    // pieces of other maps: their templates read first (a map the install lacks leaves its records carried)
    for (const message of await loadForeignTemplates(state.added, progress, templates))
      if (!foreignNoted.has(message)) { foreignNoted.add(message); projectNote(`${message}: its copies are kept and saved back unchanged.`); }
    clearEdits();
    const unknownBuildings = restoreSettings(state);
    const { actors, carried, streamMoves, areas } = restoreOverrides(state, unknownBuildings);
    const added = prepareAdded(state, carried, streamMoves);
    const { objs } = added;
    if (!builderMode && progress) prepareShapes(objs);
    // A piece that can't be drawn (its mesh, a material or a texture not had: review finding 29) is a display error, as
    // in the map's own load: its record is kept and saved back unchanged, and none of its parts is drawn.
    const failed = [], built = await buildRoots(objs, progress && ((done, total) => progress('making', done, total)), failed);
    const lost = publishRoots(built, failed, added, carried, streamMoves, areas);
    restoreMembership(state, carried, actors, added, lost);
    setCopySerial(Math.max(copySerial, Number.isInteger(state.nextSerial) ? state.nextSerial : 0));
    gizmo.setSelection([]); gizmo.clearHistory(); sceneChanged(); editChanged();
    return carried;
  }

  function restoreSettings(state) {
    setClearedParts(clearedPartsOf(state)); setMergedBuildings(null);
    setProjectBackgroundSound(state.backgroundSound ?? null);
    setProjectMapInfo(state.lwrMapInfo ?? null);
    setStarterSurface(state.starterSurface ?? null);
    setProjectIdentity(state.mapIdentity ?? null);
    setProjectLoadoutArea(state.loadoutArea ?? null);
    setProjectAtmosphere(state.atmosphere ?? null);
    setProjectRain(state.rain);
    setProjectSun(state.sun ?? null);
    setProjectSkyranger(state.skyranger ?? null);
    // Long War's patch levels switched (schema 19): a level's record the server would refuse is left out
    setProjectPatches(tidyPatches(state.patches)); setProjectCleanup(state.exaltCleanup ?? null);
    // the diagonal cover marks (schema 7): the project's own; the carried ones are worked out again from the pieces
    { const read = handFromSaved(state.diagonalCover); setProjectDiagonal(read.hand); setDiagonalCarriedOver(read.carriedOver); }
    // (a zone saved before schema 18 read as schema 18 has it, so an edit of it stays valid: the Codex review)
    setLandingZones(Array.isArray(state.landingZones)
      ? state.landingZones.map(z => (validLandingZone(z) && typeof z.mission === 'string' ? tidyLandingZone(z) : { ...z })) : null);
    setProjectMissions(Array.isArray(state.missions) ? state.missions.map(e => ({ ...e })) : null);
    setProjectPicture(validPicture(state.picture) ? { sha256: state.picture.sha256 } : null);
    setProjectSpawnRules(state.spawnRules ?? null); syncSpawnRule();
    setStage(validStage(state.stage, ownSize()?.dims) ? state.stage : null);
    clearedChanged();
    // (a record for a map building this export can't edit is kept and saved back unchanged)
    const unknownBuildings = setBuildings((state.buildings ?? []).filter(validBuilding));
    return unknownBuildings;
  }

  function restoreOverrides(state, unknownBuildings) {
    const actors = new Map(), carried = { overrides: [], added: [], groups: [], areaLightBindings: [], buildings: unknownBuildings };
    for (const r of roots.values()) {
      const key = sourceKey(r.userData.source);
      if (!actors.has(key)) actors.set(key, []);
      actors.get(key).push(r);
    }
    const streamMoves = new Map(), stated = [], areas = new Map(), exalt = exaltStreams(data);
    for (const record of state.overrides) {
      // A base script cue can share a name with an exported helper. Only the Build applies its move.
      if (record.cue !== undefined) { carried.overrides.push(record); continue; }
      if (record.target?.level === 'stream') {
        // a mission object moved in its stream (Part E), a hold area sized or valued, an array numbered or deleted (the
        // EXALT missions plan, Parts C and F: stream_records.js): one of this export's, else carried unchanged
        const stream = record.target.package, o = streamObjects(stream).find(x => x.actor === record.target.actor);
        const entry = o ? streamEntryOf(stream, o, record, arrayNumbers(levelOf(data, stream)?.waveSets), exalt.has(stream)) : null;
        if (entry) { streamMoves.set(missionKey(stream, o.actor), entry); continue; }
        // a part of a Long War patch level (the patch levels plan, Part D): a rework area placed, sized or deleted, into
        // patchAreas; a piece or ladder moved or deleted, its roots' own edit below; anything else carried unchanged
        if (data.streams?.[stream]?.kind !== 'lwr') { carried.overrides.push(record); continue; }
        const sphere = (data.streams[stream].rebuildSpheres ?? []).find(v => v.actor === record.target.actor);
        if (sphere) {
          if (record.deleted === true && record.area === undefined) areas.set(areaKey(stream, sphere.actor), { deleted: true });
          else if (validArea(record.area) && Object.keys(record).every(k => k === 'target' || k === 'area'))
            areas.set(areaKey(stream, sphere.actor), { centre: [...record.area.centre], radius: record.area.radius });
          else carried.overrides.push(record);
          continue;
        }
        if (!actors.has(targetKey(record.target)) || Object.keys(record).some(k => !['target', 'location', 'rotation', 'deleted'].includes(k))) {
          carried.overrides.push(record); continue;
        }
      }
      // a base pod, Meld point or drop-in point moved, turned or given values (SP6); one the page doesn't take is
      // carried unchanged (below: no piece has its actor)
      if (record.target?.level === 'base' && String(record.target.package).toLowerCase() === String(data.name).toLowerCase()) {
        const o = baseSpawnOf(record.target.actor), entry = o ? spawnEntryOf(o, record) : null;
        if (entry) { streamMoves.set(missionKey(null, o.actor), entry); continue; }
      }
      if (applyLightRecord(record)) continue;
      if (applyEffectRecord(record)) continue;
      const list = actors.get(targetKey(record.target));
      if (!list) { carried.overrides.push(record); continue; }
      // (a patch level's hidden block or ladder is deleted as any of its parts: the patch levels plan, Part D)
      if (record.deleted) {
        const visible = list.filter(r => deletedPart(r.userData.source));
        if (!visible.length) carried.overrides.push(record);
        for (const r of visible) r.userData.deleted = true;
      }
      else {
        // (its pose, its size or both: a size alone keeps the piece where the map has it; the size tool plan)
        if (record.location !== undefined || record.sizeBy !== undefined) {
          const size = sizeOrNull(record.sizeBy);
          gizmo.applyMatrices(list, list.map(r => movedMatrix(r.userData.source, record.location ?? r.userData.source.location,
                                                             record.rotation ?? r.userData.source.rotation, size)), list.map(() => size));
        }
        if (record.flags) for (const r of list) r.userData.flags = { ...record.flags };
        if (record.durability != null) for (const r of list) r.userData.durability = record.durability;
        if (record.hidesWithFloor === true) for (const r of list) r.userData.hidesWithFloor = true;
        if (record.blasts) for (const r of list) if (mapBreakable(r.userData.source)) {
          r.userData.blasts = cloneBlasts(record.blasts); r.userData.breaksFurther = record.breaksFurther === true; drawBroken(r);
        }
        // a prop built broken (the broken props plan): drawn in its look, with its car's or van's other parts, once
        // every record is read
        if (record.state) for (const r of list) if (offered(r.userData.source).includes(record.state)) {
          r.userData.propState = record.state; stated.push(r);
        }
      }
    }
    if (stated.length) redrawStates(stated);
    return { actors, carried, streamMoves, areas };
  }

  function prepareAdded(state, carried, streamMoves) {
    const objs = [], lights = [], effects = [], entityOf = new Map();     // (each made piece's record: entityOf)
    for (const entity of state.added) {
      if (entity.kind === 'radar' || (entity.kind === 'dropIn' && entity.from?.level === 'stream')) {
        // an array or a reinforcement point added to a mission's level (the EXALT missions plan, F1; the EXALT stages
        // plan, A2); one the page doesn't take is carried
        const stream = entity.from?.package, t = typeof stream === 'string' ? streamObjects(stream).find(x => x.actor === entity.from.actor) : null;
        const sets = levelOf(data, stream)?.waveSets;
        const entry = !t ? null : entity.kind === 'radar' ? addedArrayEntryOf(t, entity, arrayNumbers(sets)) : addedPointEntryOf(t, entity, sets ?? []);
        if (entry) {
          streamMoves.set(spawnKey(stream, entry.actor), entry);
          const serial = Number(/_copy(\d+)$/.exec(entity.actor)?.[1]);
          if (serial > copySerial) setCopySerial(serial);
        } else carried.added.push(entity);
        continue;
      }
      if (SPAWN_COPY_KINDS.includes(entity.kind)) {
        // a copy of one of the map's pods, Meld points or no-spawn volumes (SP7), or a new volume (no `from`); one the page
        // doesn't take is carried unchanged
        const from = entity.from, o = from?.level === 'base' && String(from.package).toLowerCase() === String(data.name).toLowerCase() ? baseSpawnOf(from.actor)
          : from === undefined && entity.kind === 'noSpawn' ? NEW_VOLUME : null;
        const entry = o ? copyEntryOf(o, entity) : null;
        if (entry) {
          streamMoves.set(spawnKey('copy', entry.actor), entry);
          const serial = Number(/_copy(\d+)$/.exec(entity.actor)?.[1]);
          if (serial > copySerial) setCopySerial(serial);
        } else carried.added.push(entity);
        continue;
      }
      if (entity.kind) {      // an effect, a sound or a flare copied (effects and sounds plan, Part C)
        const root = addedEffectOf(entity);
        if (root) effects.push(root); else carried.added.push(entity);
        continue;
      }
      if (entity.template?.kind === COVER_KIND) {
        const source = coverOf(entity);
        if (!source) { carried.added.push(entity); continue; }
        const serial = Number(/_copy(\d+)$/.exec(entity.actor)?.[1]);
        if (serial > copySerial) setCopySerial(serial);
        objs.push(addedObject(source, new THREE.Matrix4().fromArray(source.matrix), optionsOf(entity, 'cover')));
        entityOf.set(objs.at(-1), entity);
        continue;
      }
      if (entity.template?.kind === LADDER_KIND) {      // an invisible ladder (the invisible ladder plan)
        const source = ladderOf(entity);
        if (!source) { carried.added.push(entity); continue; }
        const serial = Number(/_copy(\d+)$/.exec(entity.actor)?.[1]);
        if (serial > copySerial) setCopySerial(serial);
        objs.push(addedObject(source, new THREE.Matrix4().fromArray(source.matrix), optionsOf(entity, 'ladder')));
        entityOf.set(objs.at(-1), entity);
        continue;
      }
      if (entity.template || lightIndex.has(targetKey(entity.from))) {
        const light = addedLightOf(entity);
        if (light) lights.push(light); else carried.added.push(entity);
        continue;
      }
      // Output names already used, applied or not, are never handed out again.
      const serial = Number(/_copy(\d+)$/.exec(entity.actor)?.[1]);
      if (serial > copySerial) setCopySerial(serial);
      if (entity.generated?.kind === 'model') {
        // a placed model: made as its own template (its `from` a donor's hint: model_wiring.js modelSource), drawn in its
        // asset's mesh, or its box where that is missing; one piece whatever its components
        const source = modelSource(entity), options = optionsOf(entity);
        objs.push(addedObject(source, movedMatrix(source, options.location, options.rotation, null), options));
        entityOf.set(objs.at(-1), entity);
        continue;
      }
      const sources = entity.components.map(c => templateFor(entity.from, c));
      if (sources.some(t => !t)) { carried.added.push(entity); continue; }
      for (const source of sources) {
        const options = optionsOf(entity);
        objs.push(addedObject(source, movedMatrix(source, options.location, options.rotation, options.sizeBy ?? null), options));
        entityOf.set(objs.at(-1), entity);
      }
    }
    return { objs, lights, effects, entityOf };
  }

  function publishRoots(built, failed, { entityOf, lights, effects }, carried, streamMoves, areas) {
    const lost = new Set(failed.map(f => entityOf.get(f.obj)));
    addRoots(built.filter(r => !lost.has(entityOf.get(r.userData.source))));
    if (lost.size) {
      for (const f of failed) console.error(f.obj.actor, f.error);
      carried.added.push(...lost);
      setLoadErrorCount(loadErrorCount + lost.size);
      projectNote(`${plural(lost.size, 'piece')} of the ${builderMode ? 'prefab' : 'project'} could not be drawn (${failed[0].error?.message ?? failed[0].error}): `
        + `${lost.size === 1 ? 'its record is' : 'their records are'} kept and saved back unchanged. The browser console has the errors.`);
    }
    addLightRoots(lights);
    addEffectRoots(effects);
    setMissionMoves(streamMoves);
    setPatchAreas(areas);
    return lost;
  }

  function restoreMembership(state, carried, actors, { objs, entityOf }, lost) {
    // Area lights' glowing pieces as the project sets them; one naming a light this export lacks is carried.
    for (const b of state.areaLightBindings ?? []) {
      const root = lightIndex.get(targetKey(b.target));
      if (root?.userData.source.role === 'area') areaBindings.set(root.userData.source.actor, b.owner); else carried.areaLightBindings.push(b);
    }
    // Groups whose pieces are all here; one naming a piece this export (or this state) lacks is carried unchanged.
    const applied = new Set([...actors.keys()].map(k => `orig|${k}`));
    if (builderMode) for (const p of builder.kept) applied.add(memberKey({ added: p.actor }));
    for (const o of objs) if (!lost.has(entityOf.get(o))) applied.add(memberKey({ added: o.actor }));
    // (lights and the project's buildings are members too)
    for (const r of [...lightRoots.values(), ...volumeRoots.values(), ...effectRoots.values()]) applied.add(memberOf(r.userData.source));
    // (a group that names a group not applied goes with it; so does one in two groups, or in itself)
    const next = new Map(), wanted = state.groups ?? [];
    let fit = wanted.filter(g => g.members.every(m => m.group !== undefined || applied.has(memberKey(m))));
    for (let before = -1; before !== fit.length;) {
      before = fit.length;
      const ids = new Set(fit.map(g => g.id)), holders = new Map();
      for (const g of fit) for (const m of g.members) if (m.group !== undefined) holders.set(m.group, (holders.get(m.group) ?? 0) + 1);
      const loops = g => { for (let x = g, n = 0; x; n++) { if (n > 64) return true; x = fit.find(p => p.members.some(m => m.group === x.id)); } return false; };
      fit = fit.filter(g => g.members.every(m => m.group === undefined || (ids.has(m.group) && m.group !== g.id)) && (holders.get(g.id) ?? 0) <= 1 && !loops(g));
    }
    for (const g of wanted) {
      if (!fit.includes(g)) { carried.groups.push(g); continue; }
      // (a group saved unlocked, before 11 November 2026, is a group as any other now)
      next.set(g.id, { id: g.id, locked: true, breakTogether: g.breakTogether === true,
                       ...(validPrefabMark(g.prefab) ? { prefab: { ...g.prefab } } : {}),
                       members: new Map(g.members.map(m => [memberKey(m), m])) });
    }
    setGroups(next);
  }

  // The edits on screen, as a project records them: overrides of original actors and added actors, sorted.
  function editState() {
    if (!eventMemo) return editStateNow();
    return eventMemo.state ??= editStateNow();
  }
  // Back to the map as exported, with no history: before a project's state is applied.
  function clearEdits() {
    const all = [...roots.values()];
    removeRoots(all.filter(r => r.userData.source.added));
    const moved = all.filter(r => r.userData.edit && !r.userData.source.added);
    gizmo.applyMatrices(moved, moved.map(r => baseMatrix(r)), moved.map(() => null));
    const stated = [];
    for (const r of all) {
      r.userData.deleted = false; r.userData.flags = null; r.userData.breaksFurther = false; r.userData.hidesWithFloor = false;
      r.userData.durability = null;
      if (r.userData.blasts) { r.userData.blasts = null; drawBroken(r); }
      if (r.userData.propState) { r.userData.propState = null; stated.push(r); }
    }
    if (stated.length) redrawStates(stated);
    setGroups(new Map()); setLiveCache(null);
    clearLightEdits();
    clearEffectEdits();
    setClearedParts(null); setLandingZones(null); setMergedBuildings(null); setProjectMissions(null);
    setProjectBackgroundSound(null); setProjectMapInfo(null); setProjectAtmosphere(null); setProjectSun(null); setProjectSkyranger(null);
    setProjectDiagonal(null); setDiagonalCarriedOver([]);
    setProjectPicture(null);
    setProjectSpawnRules(null); syncSpawnRule();
    setMissionMoves(new Map());
    setProjectPatches(null); setProjectCleanup(null); setPatchAreas(new Map());
    setStarterSurface(null);
    setProjectRain(false);
    setProjectIdentity(null);
    setProjectLoadoutArea(null);
    setStage(null);
    setBuildings([]);
    clearedChanged();
  }
  function projectNote(message) { addProjectNote($, message); }

  // Unsaved changes by kind. A deleted original counts as deleted only; an added piece as added only. A grid of the
  // project's size (stage) and the project's own landing zones count once each.
  function changes() {
    let moved = 0, added = 0, deleted = 0, lights = 0, patch = false, plates = 0;
    const flagged = new Set(), broken = new Set(), durability = new Set();
    for (const root of roots.values()) {
      const o = root.userData.source;
      if (o.added) {
        added++;
        if (o.added.entity === PATCH_ID) patch = true;
      } else if (root.userData.deleted) {
        deleted++;
        if (isOriginalPlane(data, o)) plates++;
      } else if (root.userData.edit) moved++;
      if (!root.userData.source.added && !root.userData.deleted && root.userData.flags) flagged.add(sourceKey(root.userData.source));
      if (!root.userData.source.added && !root.userData.deleted && root.userData.durability != null) durability.add(sourceKey(root.userData.source));
      // (and the map's props built broken where they stand: the broken props plan)
      if (!root.userData.source.added && !root.userData.deleted && !root.userData.edit
          && (root.userData.blasts?.length || root.userData.propState)) broken.add(sourceKey(root.userData.source));
    }
    for (const root of lightRoots.values()) if (!isStream(root.userData.source) && root.userData.source.role !== 'area' && lightEdited(root)) lights++;
    let effects = 0;
    for (const root of effectRoots.values()) if (effectEdited(root)) effects++;
    const grid = Number(Boolean(stage)), starter = Number(Boolean(starterSurface)), zones = landingZones ? 1 : 0;
    // the buildings the project saves: its own, and the map's it changed or deleted
    const built = data ? savedBuildings().length : 0;
    // a mission's objects moved in their streams (mission types plan, Part E), and the base spawn points edited (SP6)
    const spawns = [...missionMoves.values()].filter(m => m.stream === null || m.stream === 'copy').length, missions = missionMoves.size - spawns;
    // the map's background sound changed (Map settings: schema 5)
    const sound = projectBackgroundSound ? 1 : 0;
    // what Long War Rebalance is told of the map (Map settings: schema 6)
    const info = projectMapInfo ? 1 : 0;
    // the map's fog and colour changed (Map settings: schema 10)
    const atmosphere = projectAtmosphere ? 1 : 0;
    const rain = Number(projectRain);
    // the map's time of day set (Map settings: schema 10)
    const sun = projectSun ? 1 : 0;
    // the map's one Skyranger set (schema 18: placed by hand, a flight, kept on the map)
    const skyranger = projectSkyranger ? 1 : 0;
    // the diagonal cover marks the project adds, changes or deletes (schema 7): each of its own records once
    const diagonal = (projectDiagonal?.marks?.length ?? 0) + (projectDiagonal?.removed?.length ?? 0);
    // Long War's patch levels: each rework area placed, sized or deleted, each level switched off, each script switched
    // off and each change of one switched off (schema 19; its pieces moved or deleted count with the pieces)
    const cleanup = projectCleanup ? 1 : 0;
    const identity = projectIdentity || projectLoadoutArea != null ? 1 : 0;
    const patches = patchAreas.size + Object.values(projectPatches ?? {})
      .reduce((n, r) => n + (r.off ? 1 : 0) + (r.script === false ? 1 : 0) + (r.skip?.length ?? 0), 0);
    // The replaced planes are the initial floor, not dozens of deletions by the map maker.
    return { moved, added: added - Number(patch), deleted: patch ? deleted - plates : deleted, patch, lights, effects, grid, starter, zones, buildings: built, missions, spawns, sound, info, atmosphere, sun, skyranger, diagonal, patches, cleanup,
             identity, rain, flags: flagged.size, broken: broken.size, durability: durability.size,
             total: moved + added + deleted + lights + effects + areaBindings.size + grid + starter + zones + built + missions + spawns + sound + info + atmosphere + sun + skyranger + diagonal
               + patches + cleanup + identity + rain + flagged.size + broken.size + durability.size };
  }

  // Only the current document, for this synchronous event. Explicit save and recovery snapshots
  // have their own keys, and the saved baseline can change independently.
  function currentStateKey() {
    if (!eventMemo) return stateKey(editState());
    return eventMemo.projectKey ??= stateKey(editState());
  }
  return { applyState, changes, currentStateKey, editState, editStateNow, projectNote };
}
