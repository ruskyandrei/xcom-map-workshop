// The EXALT view (the EXALT missions plan; a view of its own, 5 December 2026): a data recovery's or covert
// extraction's parts in its mission's level, drawn and picked as the Spawns view draws and picks its markers (the same
// layer, gizmo and panel: spawns_wiring.js, spawnsMode 'exalt'), its row in the Views list shown only while the project
// serves one of the two kinds (missions.js servesExalt). Here:
// - the view on or off (setExaltShown, Shift+T), the row shown or hidden as the project's missions change, the view
//   back to Normal when the project stops serving one (syncExaltRow);
// - its list under its row (the EXALT stages plan, design A, the Views list wider while it is open: renderFlyout,
//   exalt_list.js the model): what the mission needs (its landing, hold areas, operative's start, radar arrays), each
//   with a tick or a warning and a Place or Add button, and the stages of its reinforcements, each in its colour with
//   when its waves come, its points against the usual count and a + that places points of it; a click on a stage picks
//   its points (pickWaveSet). The Build refuses the mission short of what the list warns of (stream_edits.exalt_needs);
// - the list's place modes (startExaltPlacing, exaltPlace): a hold area at its default size where the next click falls,
//   the operative's start on the tile clicked, points of a stage a click each;
// - an added mission's parts drawn once placed, nothing of its donor standing where its own map has it (exaltHidden,
//   the plan's D2), and a reinforcement point in its stage's colour, a second stage's as a ring (pointColours);
// - the panel's sections of its parts (exaltSection): a hold area's box, floor tiles and Turns to capture (set 2's
//   design B, F3), an array's reinforcement set, number and Select its points (D-3, F1, F2), a reinforcement point's
//   stages and an added one's Stage, the evac following the landing (B1);
// - the floor tiles a picked hold area takes in, filled in its tint (drawHoldTiles), and what a face handle's drag of it
//   says (holdBoxWords).
//
// createExaltWiring takes the Spawns view's functions (spawns_wiring.js, made just before it, and the selection's) and
// what it needs of app.js as one argument object; the Spawns view calls exaltHidden, exaltPlace and pointColours through
// app.js. Its state is the hold tiles' layer; which view is on, the markers picked, the wave set picked and what the
// next click places are editor_state.js's (spawnsOn, spawnsMode, spawnPicks, pickedWaveSet, spawnPlacing).
import * as THREE from 'three';
import { LEVEL, TILE } from './constants.js';
import { onHub } from './edit_hub.js';
import { data, missionMoves, missionPickValue, nextCopySerial, pickedSpawn, pickedWaveSet, setPickedWaveSet,
         setPlaceBanner, setSpawnPlacing, spawnPicks, spawnsMode, spawnsOn, streamSet } from './editor_state.js';
import { EARLY_CAPTURE, EXALT_KINDS, exaltKind, kindKey, servesExalt, stageColour, stageOrder, stagePlain, stageUnits, stageWhen,
         stageWords } from './missions.js';
import { addPlace, boxMiddle, boxWords, donorTemplate, EXALT_PART_KINDS, exaltStreams, HOLD_TINTS, levelOf, recordBox, spawnKey,
         volumePlace } from './spawns_view.js';
import { addedPoint, arrayNumbers, arraySet, deletable, entryPlaces, holdTiles, pastBorder, sizedByBox, standingTiles, TURNS_RANGE } from './stream_records.js';
import { clearedExalt, exaltList, holdAreas, holdTemplate, pointStages, setDestinations } from './exalt_list.js';
import { uuid, zoneLevels } from './project.js';
import { plural, short, text } from './dom_words.js';
import { floorQuad, tileGridOf } from './view_layout.js';

const SVG = 'http://www.w3.org/2000/svg';

export function createExaltWiring({ $, cleanupFlyout, refreshSpawnMarkers, arrayTemplate, currentFloors, spawnPanel, copySpawn, deleteSpawn, editLevel, flashHint, gizmo, groundAt, headerMissions,
                                    lightButton, numberField, pickSpawns, pickZone, placedLevel, placeHit, placeLevelLanding,
                                    placeMissionGizmo, projectsAvailable, renderer, restingHint, sequenceNow, setMissionMoves,
                                    setPickedSpawn, setSpawnsShown, setZonesShown, shownSpawns, spawnBoxNow, spawnAt,
                                    spawnDeleted, spawnDonor, spawnEntry, startSpawnPlacing, stopSpawnPlacing, streamObjects,
                                    world, zoneState }) {
  // ---------------------------------------------------------------- the view and its row
  const exaltServed = () => Boolean(data) && servesExalt(headerMissions());
  const exaltOn = () => spawnsOn && spawnsMode === 'exalt';
  const isExalt = m => Boolean(m) && (exaltKind(kindKey(m.mission)) || exaltKind(String(m.value).replace(/^kind:/, '')));
  /** The EXALT view on (with the header's mission an EXALT one: the first the project serves where it shows another)
   *  or off. */
  function setExaltShown(on) {
    if (!on) { if (exaltOn()) setSpawnsShown(false); return; }
    if (!exaltServed()) { flashHint('The EXALT view shows a data recovery\'s or covert extraction\'s parts, and the project serves neither (the Map menu\'s Missions)'); return; }
    const list = headerMissions();
    if (!isExalt(list.find(m => m.value === missionPickValue))) {
      const m = list.find(isExalt);
      $('mission').value = m.value; $('mission').onchange({ target: $('mission') });
    }
    setSpawnsShown(true, 'exalt');
    const now = listNow();
    flashHint(now?.missing ? `EXALT view: ${plural(now.missing, 'part')} still to place, its list (in the Views list) shows which · Shift+T leaves it`
      : 'EXALT view: its list (in the Views list) shows what the mission needs and its reinforcements · click a part to see what it is · Shift+T leaves it');
  }
  /** The row and its key shown only while the project serves an EXALT mission; the view back to Normal when it stops. */
  function syncExaltRow() {
    const served = exaltServed();
    $('editExalt').hidden = !served;
    if (!served && exaltOn()) setSpawnsShown(false);
    lightButton();
  }
  // the EXALT level the header's mission shows: its own level of the two kinds, else its added kind's donor
  function levelNow() {
    const exalt = exaltStreams(data), stream = [...streamSet].find(s => exalt.has(s)) ?? (exalt.has(spawnDonor()?.stream) ? spawnDonor().stream : null);
    return stream ? { stream, level: levelOf(data, stream) } : null;
  }
  // the EXALT kind of a level: an added kind's donor's, else that of the export's missions that streams it
  function kindOf(stream) {
    const donor = Object.entries(data?.donors ?? {}).find(([, d]) => d?.stream === stream);
    if (donor && EXALT_KINDS.includes(donor[0])) return donor[0];
    return (data?.missions ?? []).find(m => EXALT_KINDS.includes(m.kind) && (m.streams ?? []).includes(stream))?.kind ?? null;
  }
  // (a covert extraction's stages come on Long War's clock: missions.js stageWhen)
  const clockOf = stream => kindOf(stream) === 'CovertOpsExtraction';
  const moveOf = (stream, actor) => missionMoves.get(spawnKey(stream, actor));
  /** The list of the level the header's mission shows (exalt_list.js exaltList): { stream, level, kind, added, zone,
   * parts, stages, missing }, or null. */
  function listNow() {
    const now = levelNow();
    if (!now?.level) return null;
    const donor = spawnDonor(), added = Boolean(donor && donor.stream === now.stream), kind = added ? donor.kind : kindOf(now.stream);
    const adds = [...missionMoves.values()].filter(m => m.added && m.stream === now.stream)
      .map(m => ({ actor: m.actor, kind: m.added.stage ? 'dropIn' : 'radar', stage: m.added.stage }));
    // (the landing zone ticked for the level: the Skyranger place plan, E4)
    const zones = zoneState().zones, k = zones.findIndex(z => zoneLevels(z).includes(now.stream)), zone = k >= 0 ? { id: zones[k].id, number: k + 1 } : null;
    const objects = new Map((now.level.missionObjects ?? []).map(o => [o.actor, o]));
    // (placed as the compiler counts it: moved or sized; a number or turns alone place nothing: entryPlaces)
    const list = exaltList({ level: now.level, kind, added, adds, landing: zone ? `Landing zone ${zone.number}` : null, clock: kind === 'CovertOpsExtraction',
                             placed: a => entryPlaces(objects.get(a), moveOf(now.stream, a)),
                             deleted: a => Boolean(moveOf(now.stream, a)?.deleted) });
    return { ...now, kind, added, zone, ...list };
  }

  // ---------------------------------------------------------------- the list (design A)
  const icon = (id, title = '') => {
    const s = document.createElementNS(SVG, 'svg'), u = document.createElementNS(SVG, 'use');
    s.setAttribute('class', 'i'); s.setAttribute('aria-hidden', 'true'); u.setAttribute('href', `#${id}`); s.append(u);
    if (title) { const t = document.createElementNS(SVG, 'title'); t.textContent = title; s.append(t); }
    return s;
  };
  const swatch = (row, colour) => { const s = text(row, 'span', '', 'exaltswatch'); s.style.background = colour; return s; };
  const missionLabel = now => headerMissions().find(m => m.value === missionPickValue)?.label ?? (now.added ? 'The added mission' : now.stream);
  // Deleted originals can be picked for Restore. The switch is local to this view and never
  // changes the Spawns filters or the project. A clear always starts with an unobstructed layout.
  let showDeleted = false;
  function layoutControls(box, now) {
    const row = text(box, 'div', '', 'row');
    const clear = button(row, 'Clear EXALT', 'Clear this mission’s hold areas, operative start, radar arrays and reinforcement points. Keep the landing and evac. Ctrl+Z undoes the whole clear.', event => {
      const before = missionMoves, after = clearedExalt(now, before);
      if (after === before) return;
      const redo = () => {
        stopSpawnPlacing();
        showDeleted = false;
        setPickedWaveSet(null);
        setMissionMoves(after);
      };
      gizmo.record({ label: 'Clear EXALT', redo, undo: () => setMissionMoves(before) });
      flashHint('EXALT layout cleared · Landing and evac kept · Place the missing parts before building · Ctrl+Z to undo');
      if (!event.detail) box.querySelector('[data-part] button:last-child')?.focus({ preventScroll: true });
    });
    clear.id = 'clearExalt'; clear.className = 'danger'; clear.prepend(icon('i-trash'));
    clear.disabled = clearedExalt(now, missionMoves) === missionMoves;
    if (clear.disabled) clear.title = 'This mission has no EXALT parts left to clear';
    if (now.added) return;
    const count = (now.level.missionObjects ?? []).filter(o => deletable(o) && moveOf(now.stream, o.actor)?.deleted).length;
    const label = text(row, 'label', '', 'check');
    label.title = 'Show deleted radar arrays and reinforcement points in this view. Pick one to restore it.';
    const tick = text(label, 'input', '');
    tick.id = 'exaltShowDeleted'; tick.type = 'checkbox'; tick.checked = showDeleted;
    label.append('Show deleted (' + count + ')');
    tick.onchange = () => {
      const keyboard = tick.matches(':focus-visible');
      showDeleted = tick.checked;
      refreshSpawnMarkers(); placeMissionGizmo();
      if (keyboard) $('exaltShowDeleted')?.focus({ preventScroll: true });
    };
  }

  function renderFlyout() {
    const box = $('exaltFlyout');
    if (!box) return;
    box.closest('.viewrows')?.classList.toggle('wide', exaltOn());
    box.replaceChildren();
    const now = listNow();
    if (!now) { text(box, 'div', 'The header\'s mission is neither a data recovery nor a covert extraction.', 'flytext'); return; }
    const edit = projectsAvailable();
    const head = text(box, 'div', '', 'exalthead');
    text(head, 'span', missionLabel(now));
    const count = text(head, 'span', now.missing ? ` ${now.missing} to place` : 'Ready', `exaltcount${now.missing ? ' warn' : ''}`);
    if (now.missing) count.prepend(icon('i-warn'));
    count.title = now.missing ? 'The Build needs every part placed and a point in each stage: it refuses the project until they are'
      : 'Every part it needs is placed, and each stage has a point';
    if (edit) { layoutControls(box, now); cleanupFlyout(box); }
    text(box, 'div', 'Needed', 'exaltsect');
    const parts = text(box, 'div', '', 'exaltlist');
    parts.setAttribute('role', 'list');
    for (const p of now.parts) partRow(parts, now, p, edit);
    if (!now.stages.length) { text(box, 'div', 'The level has no reinforcement stages', 'exaltsect'); return; }
    const sect = text(box, 'div', 'Reinforcements', 'exaltsect');
    text(sect, 'span', ' · a click picks a stage\'s points', 'exaltdim');
    const stages = text(box, 'div', '', 'exaltlist');
    stages.setAttribute('role', 'list');
    for (const s of now.stages) stageRow(stages, now, s, edit);
  }
  // A part's row: its mark (a tick, a dash for one not needed, the warning while short), its colour, its name, its
  // state and its button (Place, Add, Restore); a placed one's click picks it
  function partRow(list, now, p, edit) {
    const row = text(list, 'div', '', `exaltrow${p.ok || p.optional ? '' : ' short'}`);
    row.setAttribute('role', 'listitem'); row.dataset.part = p.id; row.title = p.tip;
    if (p.optional && !p.actors.length) text(row, 'span', '–', 'exaltmark');
    else if (p.ok) text(row, 'span', '✓', 'exaltmark ok');
    else text(row, 'span', '', 'exaltmark warn').append(icon('i-warn', p.tip));
    swatch(row, p.colour);
    text(row, 'span', p.label, 'exaltname');
    text(row, 'span', p.state, `tickval${p.ok || p.optional ? '' : ' warn'}`);
    if (edit && p.state === 'deleted') {
      button(row, 'Restore', 'Back as the map has it', () =>
        editLevel(p.actors.map(a => [now.stream, a, { deleted: false }]), p.label + ' restored'));
    }
    const act = edit ? partAction(now, p) : null;
    if (act) {
      const b = text(row, 'button', act.label);
      b.type = 'button'; b.title = act.title;
      b.onclick = e => { e.stopPropagation(); act.run(); };
    }
    const keys = p.actors.map(a => spawnKey(now.stream, a)).filter(k => shownSpawns().some(e => e.key === k));
    if (p.id === 'landing' && p.ok && now.zone) { row.classList.add('pick'); row.onclick = () => pickZone(now.zone.id); }
    else if (keys.length && p.ok) { row.classList.add('pick'); row.onclick = () => pickSpawns(keys, keys[0]); }
  }
  // Place a missing part or add an array. A deleted original also has Restore in its row.
  function partAction(now, p) {
    if (p.id === 'arrays') return { label: 'Add', title: 'A new radar array: click the tile it is to stand on (the Add panel\'s Radar array)', run: () => startSpawnPlacing('radar') };
    if (p.ok) return null;
    if (p.id === 'landing') {
      return { label: 'Place', title: 'Ticks the mission on the landing zone of the map\'s landing 1 (else the first normal or inside zone) and opens the Landing zones view, where the zone is moved or another ticked', run: () => placeLevelLanding(now.stream) };
    }
    const exalt = p.id.startsWith('hold:') ? 'hold' : p.id === 'operative' ? 'operative' : null;
    return exalt ? { label: 'Place', title: exalt === 'hold' ? 'Click the floor where it is to be: it starts at its default size, and its white handles size it after'
      : 'Click the tile where the covert operative starts', run: () => startExaltPlacing({ exalt, stream: now.stream, actor: p.actors[0], label: p.label }) } : null;
  }
  // A stage's row: its colour, its name, when its waves come and how many units, a bar filling toward the usual count,
  // its points (or the warning: it needs one) and its +; a click picks its points
  function stageRow(list, now, s, edit) {
    const key = `${now.stream}|${s.key}`;
    const row = text(list, 'div', '', `exaltrow stage pick${pickedWaveSet === key ? ' on' : ''}${s.ok ? '' : ' short'}`);
    row.setAttribute('role', 'listitem'); row.dataset.stage = s.key;
    row.title = stageTip(now, s);
    swatch(row, s.colour);
    const name = text(row, 'span', '', 'exaltname');
    text(name, 'span', s.words);
    const when = [s.when, s.units].filter(Boolean).join(' · ');
    if (when) text(name, 'span', when, 'exaltwhen');
    const fill = text(text(name, 'span', '', 'exaltbar'), 'span');
    fill.style.width = `${Math.min(100, Math.round((s.count / s.usual) * 100))}%`; fill.style.background = s.colour;
    if (!s.ok) text(row, 'span', '', 'exaltmark warn').append(icon('i-warn', 'No point yet: the Build needs at least one for this stage'));
    // (a kept stage with no point in its level to begin with needs none: the level plays it as it is)
    text(row, 'span', s.count ? `${s.count} · usually ${s.usual}` : s.ok ? 'none' : 'needs 1', `tickval${s.ok ? '' : ' warn'}`);
    if (edit) {
      const b = text(row, 'button', '+');
      b.type = 'button'; b.title = 'Place points of this stage: each click on a tile places one (Esc stops)';
      b.onclick = e => { e.stopPropagation(); startExaltPlacing({ exalt: 'point', stream: now.stream, stage: { system: s.set.system, set: s.set.set }, label: s.words }); };
    }
    row.onclick = e => pickWaveSet(key, e.shiftKey || e.ctrlKey || e.metaKey);
  }
  function stageTip(now, s) {
    const clock = now.kind === 'CovertOpsExtraction';
    return `${s.words}: ${clock ? 'under Long War ' : ''}its waves come ${s.when || 'by its turns'}${s.units ? ` and bring ${s.units}` : ''}`
      + `${clock ? ` (a turn later on Easy, a turn sooner for each difficulty above Classic: Brutal, Impossible, Pain); in plain Enemy Within they come ${s.plain || "by the level's own events"}` : ''}.`
      + `${s.set.event === 'TransmitterCaptured' && EARLY_CAPTURE[now.stream] ? ` The level's own script starts it only if EXALT takes hold area 1 before the first stage's turn-${EARLY_CAPTURE[now.stream]} wave lands, under Long War and in plain Enemy Within alike.` : ''}`
      + " Each unit lands on one of the stage's points at random, one a point: more points, more places a wave can come from, and fewer points send fewer units. "
      + `The game's own maps give such a stage ${s.usual} (${s.spread}); ${s.count || !s.ok ? 'the Build needs 1' : 'this one has none in its level, which plays it as it is, so the Build needs none'}. A click picks its points, Shift+click adds them to those picked`;
  }
  /** A stage's points picked (`add`: joined to those picked), their markers ringed; key: `${stream}|${system}|${set}`. */
  function pickWaveSet(key, add = false) {
    const now = listNow(), s = now?.stages.find(x => `${now.stream}|${x.key}` === key);
    if (!s) return;
    const keys = [...s.actors, ...s.added].map(a => spawnKey(now.stream, a)).filter(k => shownSpawns().some(e => e.key === k));
    setPickedWaveSet(key);
    if (!keys.length) { renderFlyout(); flashHint(`${s.words}: no point yet · its + places one`); return; }
    pickSpawns(add ? [...new Set([...spawnPicks, ...keys])] : keys, keys[0], true);
    flashHint(`${s.words}: ${plural(keys.length, 'point')} picked · their arrows move them as one`);
  }

  // ---------------------------------------------------------------- the list's place modes
  /** What the next click places (editor_state.js spawnPlacing, as the Add panel's spawn points; spawns_wiring.js
   * placeSpawn hands the click to exaltPlace): {exalt: 'hold' | 'operative', stream, actor, label} a part of the level
   * where the click falls, or {exalt: 'point', stream, stage, label} a point of a stage at each click till Esc. */
  function startExaltPlacing(placing) {
    if (!projectsAvailable()) return;
    if (!exaltOn()) setSpawnsShown(true, 'exalt');
    if (pickedSpawn) setPickedSpawn(null);
    setSpawnPlacing(placing); renderer.domElement.style.cursor = 'crosshair';
    placeMissionGizmo();
    setPlaceBanner({ icon: 'i-exalt', words: placing.exalt === 'hold' ? `Click the floor where ${placing.label.toLowerCase()} is to be: it starts at its default size, and its white handles size it after`
      : placing.exalt === 'operative' ? 'Click the tile where the covert operative starts'
        : `Placing reinforcement points of ${placing.label}: each click on a tile places one` });
    restingHint();
  }
  /** One undo step: the list's place mode's click (placing: startExaltPlacing's) taken: a hold area's group moved so its
   * volume stands at its default size over the click (spawns_view.js volumePlace, under the Snap setting), the
   * operative's start on the tile clicked (by whole tiles from where it stands, at its height above its floor), or a
   * point of the stage added there; a part placed is picked. Its key, or null. */
  function exaltPlace(placing, clientX, clientY) {
    if (placing.exalt !== 'point') stopSpawnPlacing();
    const hit = placeHit(clientX, clientY);
    if (!hit) return null;
    const at = [hit.x, hit.z, hit.y], stream = placing.stream, before = new Map(missionMoves);
    if (placing.exalt === 'point') return placePoint(placing, at, before);
    const k = spawnKey(stream, placing.actor), e = spawnEntry(k), o = e?.record;
    if (!o) return null;
    let after;
    if (placing.exalt === 'hold') {
      // on the tile lines whatever Snap says (a hold area moves and sizes by whole tiles only: 8 December 2026), its
      // group first put back as its level has it, so its capture point lands where the level has it in its box (Police
      // Station's on a tile corner) and not where an earlier edit left it
      const grid = { origin: data?.tileGrid?.origin ?? [0, 0, 0], size: data?.tileGrid?.size ?? [TILE, TILE, LEVEL] };
      // (the level's box to half units: its export carries float noise, -1823.9998 for -1824)
      const template = holdTemplate(o), own = recordBox(template).map(v => Math.round(v * 2) / 2);
      const box = volumePlace(template, at, groundAt(at[0], at[1], at[2] + 64), grid, 'tile');
      const [a, b] = [boxMiddle(own), boxMiddle(box)], reset = new Map(missionMoves);
      for (const m of o.group ? streamObjects(stream).filter(x => x.group === o.group) : [o]) reset.delete(spawnKey(stream, m.actor));
      after = placedLevel(stream, o.actor, { delta: [b[0] - a[0], b[1] - a[1], box[2] - own[2]], box }, reset);
    } else {
      // (an added mission's start not yet placed stands on its donor's map: its floor there is not this map's)
      const from = spawnAt(e), away = e.layer === 'donor' && !entryPlaces(o, moveOf(stream, o.actor));
      const { template, floor } = away ? donorTemplate(o, from, data?.tileGrid) : { template: { ...o, location: from }, floor: groundAt(from[0], from[1], from[2] + 64) };
      const place0 = addPlace(template, at, null, null), to = addPlace(template, at, groundAt(place0[0], place0[1], at[2] + 64), floor);
      const reset = new Map(before);
      reset.delete(k);
      after = placedLevel(stream, o.actor, { delta: [0, 1, 2].map(i => to[i] - from[i]) }, reset);
    }
    if (placing.exalt === 'hold') gizmo.record({ label: 'Place hold area', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    else gizmo.record({ label: 'Place operative start', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    setPickedSpawn(k);
    flashHint(placing.exalt === 'hold' ? `Placed ${placing.label.toLowerCase()} at its default size · its white handles size it, its arrows move it`
      : 'Placed the operative\'s start · its arrows move it');
    return k;
  }
  // A point of a stage added where the click falls: a copy of one of the stage's own points (else of any drop-in point
  // of the level), on the tile under the click at its template's height above its floor, as the Add panel places a
  // spawn point; the place mode stays on for the next.
  function placePoint(placing, at, before) {
    const level = levelOf(data, placing.stream), drops = (level?.missionObjects ?? []).filter(o => o.kind === 'dropIn');
    const set = (level?.waveSets ?? []).find(s => s.system === placing.stage.system && s.set === placing.stage.set);
    const t = drops.find(o => setDestinations(set).includes(o.actor)) ?? drops[0];
    if (!t || !set) { stopSpawnPlacing(); flashHint('The level has no drop-in point to copy'); return null; }
    // (an added mission's points stand on its donor's map: their floor there is not this map's)
    const [tx, ty, tz] = t.location, away = spawnDonor()?.stream === placing.stream;
    const { template, floor } = away ? donorTemplate(t, t.location, data?.tileGrid) : { template: t, floor: groundAt(tx, ty, tz + 64) };
    const place0 = addPlace(template, at, null, null), location = addPlace(template, at, groundAt(place0[0], place0[1], at[2] + 64), floor);
    const actor = `${t.actor}_copy${nextCopySerial()}`, k = spawnKey(placing.stream, actor);
    const after = new Map(before).set(k, addedPoint(placing.stream, t, { id: uuid(), actor, location, rotation: (t.rotation ?? [0, 0, 0]).map(v => Math.round(v)),
                                                                        stage: placing.stage }));
    gizmo.record({ label: 'Place reinforcement point', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    const n = listNow()?.stages.find(s => s.set === set)?.count;
    flashHint(`Placed a point of ${stageWords(set, level.waveSets)}${n ? ` (${n} now)` : ''}`);
    return k;
  }

  // ---------------------------------------------------------------- what is drawn
  /** Whether a marker's entry is left undrawn: an added mission's part not placed (the plan's D2: nothing of its donor
   * stands where its own map has it): a donor's hold area, array, operative's point or reinforcement point whose group
   * the project does not move, and the evac while no zone stands for its landing. */
  function exaltHidden(e) {
    if (e?.layer === 'stream' && spawnDeleted(e) && exaltStreams(data).has(e.stream))
      return !exaltOn() || !showDeleted || !deletable(e.record);
    if (e?.layer !== 'donor' || !EXALT_KINDS.includes(e.donor) || !EXALT_PART_KINDS.includes(e.record.kind)) return false;
    if (e.record.kind === 'evac') return !zoneState().zones.some(z => zoneLevels(z).includes(e.stream));
    const members = e.record.group ? streamObjects(e.stream).filter(o => o.group === e.record.group) : [e.record];
    return !members.some(o => entryPlaces(o, moveOf(e.stream, o.actor)));
  }
  /** A reinforcement point's colours (B4): its stage's, an added one's own; a point of the level that two stages share,
   * both; null for any other marker. */
  function pointColours(e) {
    if (e?.record.kind !== 'dropIn' || !['stream', 'donor', 'added'].includes(e.layer) || !exaltStreams(data).has(e.stream)) return null;
    const mine = stagesOf(e);
    return mine.length ? mine.slice(0, 2).map(stageColour) : null;
  }
  // the wave sets a point serves: an added one's stage, else those of its level that land units on it
  function stagesOf(e) {
    const sets = levelOf(data, e.stream)?.waveSets ?? [], stage = e.record.stage;
    return stage ? sets.filter(s => s.system === stage.system && s.set === stage.set) : pointStages(e.record.actor, sets);
  }

  // ---------------------------------------------------------------- the panel's sections
  const button = (row, label, title, act) => { const b = text(row, 'button', label); b.type = 'button'; b.title = title; b.onclick = act; return b; };
  /** The section of an EXALT part's panel (spawns_wiring.js spawnPanel calls it with its line maker): lines and
   *  controls in the panel's edit box. */
  function exaltSection(e, line) {
    const box = $('spawnEdit'), o = e.record, sets = levelOf(data, e.stream)?.waveSets ?? [];
    const edit = projectsAvailable();
    box.replaceChildren();
    if (o.kind === 'evac') {
      $('spawnTitle').textContent = 'The evac';
      line('', 'It follows the landing the mission uses (the level\'s own landing where it brings one, else the map\'s landing the first zone marked Plain EW holds): the Build moves its floor marker, the point over it, its icon and its trigger volumes with that landing, so it is placed with the landing zone, in the Landing zones view.');
      box.hidden = false;
      const row = text(box, 'div', '', 'row');
      button(row, 'Landing zones view', 'The Landing zones view (Shift+Z), where the landing the evac follows is moved and turned', () => setZonesShown(true));
      return;
    }
    if (sizedByBox(o)) { holdSection(e, line, box, edit); return; }
    if (o.kind === 'radar') { arraySection(e, line, box, edit, sets); return; }
    if (o.kind === 'dropIn') pointSection(e, line, box, edit, sets);
  }
  // A reinforcement point (the EXALT stages plan, B5): the stages it serves in words, with no wave or group numbers; an
  // added one's Stage, Copy and Delete.
  function pointSection(e, line, box, edit, sets) {
    const added = e.layer === 'added', mine = stagesOf(e), clock = clockOf(e.stream);
    $('spawnTitle').textContent = `Reinforcement point${mine.length ? ` · ${mine.map(s => stageWords(s, sets)).join(' and ')}` : ''}`;
    for (const s of mine) {
      const plain = clock ? stagePlain(s) : '';
      line(stageWords(s, sets), `${clock ? 'under Long War ' : ''}its waves come ${stageWhen(s, { clock }) || 'by its turns'}${stageUnits(s) ? ` and bring ${stageUnits(s)}` : ''}`
        + `${plain ? ` (plain Enemy Within: ${plain})` : ''}; each unit lands on one of the stage's points at random.`);
    }
    if (!mine.length) line('', 'No wave set of its level lands units on it.');
    if (added) line('', `A copy of ${short(arrayTemplate(e)?.actor)}: the Build clones it in the variant's copy of ${e.stream} and gives it to its stage's waves.`);
    if (spawnDeleted(e)) line('', `Deleted: the Build takes it out of the variant's copy of ${e.stream}, and its stages' waves no longer land on it.`);
    if (!edit) return;
    box.hidden = false;
    if (spawnDeleted(e)) {
      const row = text(box, 'div', '', 'row');
      button(row, 'Restore', 'Back as the level has it', () => editLevel([[e.stream, e.record.actor, { deleted: false }]], 'Restored as the level has it'));
      return;
    }
    if (added && sets.length) {
      const stage = e.record.stage, pick = text(box, 'label', 'Stage ', 'valueline');
      pick.title = 'Which stage\'s waves land units on it';
      const select = document.createElement('select');
      for (const s of stageOrder(sets)) select.append(new Option(stageWords(s, sets), `${s.system}|${s.set}`));
      select.value = `${stage.system}|${stage.set}`;
      select.onchange = () => {
        const [system, n] = select.value.split('|'), s = sets.find(x => x.system === system && String(x.set) === n);
        editLevel([[e.stream, e.record.actor, { stage: { system, set: Number(n) } }]], `Now a point of ${stageWords(s, sets)}`);
      };
      pick.append(select);
    }
    const row = text(box, 'div', '', 'row copyrow');
    button(row, 'Copy', 'A copy a tile east, a point of the same stage (Ctrl+D)', () => copySpawn(e.key));
    button(row, added ? 'Delete copy' : e.layer === 'donor' ? 'Off the map' : 'Delete',
           added ? 'The copy taken away (Delete)' : e.layer === 'donor' ? 'Back where its donor has it: not used until placed again (Delete)'
             : 'Out of the variant\'s copy of the level, and out of its stages\' waves (Delete); Ctrl+Z brings it back', () => deleteSpawn(e.key));
  }
  // A hold area (set 2's design B, F3): its box and the floor tiles it takes in, Turns to capture, its place in the
  // order as words only (the script ties its events to each area, so a swapped order loses the mission when the first
  // falls: F-339, EXP-125), and back as the map has it (an added mission's: off the map, where its donor has it). EXALT
  // takes an area by standing in it with no XCOM unit there, and a soldier standing in it blocks the hack (EXP-55): the
  // words say so, and name the areas by their order (the script's names are not the game's objectives').
  function holdSection(e, line, box, edit) {
    const o = e.record, seq = sequenceNow(e), b = spawnBoxNow(e), tiles = holdTilesOf(e);
    const all = holdAreas(levelOf(data, e.stream));
    $('spawnTitle').textContent = `Hold area ${seq + 1} of ${all.length}`;
    const z = tiles.length ? [...new Set(tiles.map(f => Math.round(f.location[2])))] : [];
    line('Box', `${boxWords(b)}, from ${Math.round(b[2])} to ${Math.round(b[5])} up; it takes in ${plural(tiles.length, 'floor tile')}${tiles.length ? ` (filled), ${z.length === 1 ? `all at ${z[0]}` : `at ${z.join(', ')}`} up` : ': no unit can stand in it, so EXALT can\'t take it and the squad can\'t block it'}.`);
    // (a unit counts once its body touches the box, and the game draws the border 16 in from its sides: F-362)
    const past = pastBorder(b, tiles, tileGridOf(data)).length;
    // (sides off the tile lines are a level's own halves or an edit from before whole tiles only, 8 December 2026)
    if (past) {
      line('', `Its sides are part way across tiles, so ${past === tiles.length ? 'all' : past} of them lie outside the border the game draws, 16 units inside the box, yet count: a unit counts once its body, 14 units round its tile's middle, touches the box. `
        + `A side dragged goes to a tile line${e.layer === 'donor' ? '; Off the map, then the EXALT list\'s Place, puts the whole area and its capture point back on the tiles' : ''}.`);
    }
    const order = all.length === 2 ? (seq === 0 ? 'first, the other hold area second' : 'second, after the other hold area') : seq === 0 ? 'first' : 'second';
    // (what EXALT does in it is the In the game line's: spawn_rules.js)
    line('', `The mission opens it ${order}.`);
    if (!edit) return;
    box.hidden = false;
    const entry = missionMoves.get(e.key), values = entry?.values ?? {};
    const pair = text(box, 'div', '', `valuepair${'turnsToCapture' in values ? ' edited' : ''}`);
    numberField(pair, 'Turns to capture', values.turnsToCapture ?? o.values?.turnsToCapture?.value ?? 2, { lo: TURNS_RANGE[0], hi: TURNS_RANGE[1], step: 1,
      title: 'How many turns EXALT must stand in the area, with no XCOM unit there, to take it (1 to 9)',
      onCommit: v => editLevel([[e.stream, o.actor, { values: { turnsToCapture: Math.round(v) } }]], `EXALT takes it after ${plural(Math.round(v), 'turn')} in it unblocked`) });
    const row = text(box, 'div', '', 'row');
    const donor = e.layer === 'donor';
    const reset = button(row, donor ? 'Off the map' : 'As the map has it', donor ? 'Back where its donor has it, with its group: not used until placed again'
      : 'Back where the map has it, with its group, its size and its own values', () => resetGroup(e));
    reset.disabled = !missionMoves.has(e.key);
  }
  /** One undo step: a level object's group back where and as the level has it. */
  function resetGroup(e) {
    const members = e.record.group ? streamObjects(e.stream).filter(o => o.group === e.record.group) : [e.record];
    const before = new Map(missionMoves), after = new Map(missionMoves);
    for (const m of members) after.delete(spawnKey(e.stream, m.actor));
    if (JSON.stringify([...after.entries()]) === JSON.stringify([...before.entries()])) return false;
    gizmo.record({ label: 'Reset mission group', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    flashHint(e.layer === 'donor' ? 'Off the map: not used until placed again' : 'As the map has it');
    return true;
  }
  // An array (D-3, F1, F2): the reinforcement set it calls on a covert extraction, its number, Select its points, Copy
  // and Delete (or Restore).
  function arraySection(e, line, box, edit, sets) {
    const o = e.record, numbers = arrayNumbers(sets), t = arrayTemplate(e), entry = missionMoves.get(e.key);
    const n = entry?.values?.array ?? o.array ?? null, set = n !== null ? arraySet(n, sets) : null;
    if (e.layer === 'added') line('', `A copy of ${short(t?.actor)}: the Build clones it in the variant's copy of ${e.stream}, with its components.`);
    if (spawnDeleted(e)) line('', `Deleted: the Build takes it out of the variant's copy of ${e.stream}${numbers.length ? '; a covert extraction switches some arrays on as its objectives, and the Build needs three' : ''}.`);
    if (set) {
      line('Its reinforcements', `${stageWords(set, sets)}, ${plural(setDestinations(set).length, 'point')} of the level's own: in plain Enemy Within they come when the operative nears or hacks it (it sends Array${n}Hacked and Array${n}Proximity); `
        + `under Long War they come ${stageWhen(set, { clock: true })} whatever it does.`);
    }
    else if (!numbers.length) line('', `It sends ${o.values?.hackedEvent?.value ?? 'its event'} as every array of its level does: no wave set answers it.`);
    if (!edit) return;
    box.hidden = false;
    if (spawnDeleted(e)) {
      const row = text(box, 'div', '', 'row');
      button(row, 'Restore', 'Back as the level has it', () => editLevel([[e.stream, o.actor, { deleted: false }]], 'Restored as the level has it'));
      return;
    }
    if (numbers.length) {
      const pick = text(box, 'label', 'Array ', `valueline${entry?.values?.array !== undefined ? ' edited' : ''}`);
      pick.title = 'Which array it is to the mission: the events it sends (Array<N>Hacked, Array<N>Proximity) and so the reinforcements it calls';
      const select = document.createElement('select');
      const calls = v => { const s = arraySet(v, sets); return s ? `calls ${stageWords(s, sets).toLowerCase()}` : 'calls no wave'; };
      for (const v of numbers) select.append(new Option(`${v}: ${calls(v)}`, String(v)));
      select.value = String(n);
      select.onchange = () => editLevel([[e.stream, o.actor, { values: { array: Number(select.value) } }]], `Array ${select.value}: it ${calls(Number(select.value))}`);
      pick.append(select);
      const row = text(box, 'div', '', 'row');
      const sel = button(row, 'Select its points', 'Picks the points of the reinforcement stage it calls, to move them as one', () => {
        if (set) pickWaveSet(`${e.stream}|${set.system}|${set.set}`);
      });
      sel.disabled = !set;
    }
    const row2 = text(box, 'div', '', 'row copyrow');
    button(row2, 'Copy', 'A copy a tile east: the Build clones it with its components, and it calls the same reinforcements (Ctrl+D)', () => copySpawn(e.key));
    button(row2, e.layer === 'added' ? 'Delete copy' : e.layer === 'donor' ? 'Off the map' : 'Delete',
           e.layer === 'added' ? 'The copy taken away (Delete)' : e.layer === 'donor' ? 'Back where its donor has it: not used until placed again (Delete)'
             : 'Out of the variant\'s copy of the level (Delete); Ctrl+Z brings it back', () => deleteSpawn(e.key));
  }

  // ---------------------------------------------------------------- a hold area's floor tiles
  const holdLayer = new THREE.Group(); world.add(holdLayer);
  /** The floor tiles a hold area's box takes in now that a unit can stand on (stream_records.js holdTiles: the
   * compiler's count; standingTiles: none under a raised floor). */
  function holdTilesOf(e, box = spawnBoxNow(e)) {
    const grid = data?.tileGrid;
    if (!grid?.origin) return [];
    return standingTiles(holdTiles(box, currentFloors().rows, grid));
  }
  /** What a face handle's drag of a hold area says: its size and the floor tiles it takes in. */
  function holdBoxWords(e, box) {
    return `${boxWords(box)}, ${plural(holdTilesOf(e, box).length, 'floor tile')}`;
  }
  // The picked hold area's floor tiles filled in its tint (design B), while it is picked alone in the EXALT view.
  function drawHoldTiles() {
    for (const c of [...holdLayer.children]) { c.geometry.dispose(); c.material.dispose(); holdLayer.remove(c); }      // (the two share one geometry: a second dispose is a no-op)
    const e = exaltOn() && spawnPicks.length === 1 ? spawnEntry(pickedSpawn) : null;
    if (!e || !sizedByBox(e.record)) return;
    const tiles = holdTilesOf(e);
    if (!tiles.length) return;
    // drawn as View options' floor tiles are (floorQuad's lift, a polygon offset), and again faintly over everything,
    // as the box's lines are, so tiles under a roof or a floor show through it (Police Station's first hold area, in
    // the station under its roof: KB-57)
    const { origin, size } = tileGridOf(data), points = new Float32Array(tiles.length * 18);
    let n = 0;
    for (const f of tiles) {
      const q = floorQuad(f, origin, size, 2.5), c = [0, 1, 2].map(k => (q[0][k] + q[2][k]) / 2);
      const p = q.map(v => [c[0] + (v[0] - c[0]) * 0.9, v[1], c[2] + (v[2] - c[2]) * 0.9]);
      for (const v of [p[0], p[1], p[2], p[0], p[2], p[3]]) { points[n++] = v[0]; points[n++] = v[1]; points[n++] = v[2]; }
    }
    const geometry = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(points, 3));
    const color = HOLD_TINTS[sequenceNow(e)] ?? HOLD_TINTS[0];
    for (const [opacity, depthTest, order] of [[0.38, true, 4], [0.12, false, 3]]) {
      const mesh = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthTest, side: THREE.DoubleSide,
                                                                         depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }));
      mesh.renderOrder = order; mesh.raycast = () => {};
      holdLayer.add(mesh);
    }
  }
  /** After the markers are drawn (spawns_wiring.js refreshSpawnMarkers): the list and the hold area's tiles. */
  function markersDrawn() {
    holdLayer.visible = exaltOn();
    drawHoldTiles(); renderFlyout();
  }

  // The project's missions or the header's changed (an edit, an undo, a project opened): the row and its view.
  onHub('edit', 'exalt', () => {
    if (!data) return;
    syncExaltRow();
    // Flag, damage and floor edits can be undone while a hold is picked. Its marker hasn't moved.
    if (exaltOn() && spawnPicks.length === 1 && sizedByBox(spawnEntry(pickedSpawn)?.record)) {
      spawnPanel();
      drawHoldTiles();
    }
  });
  onHub('mission', 'exalt', () => { if (data) syncExaltRow(); });

  return { exaltHidden, exaltOn, exaltPlace, exaltSection, exaltServed, holdBoxWords, holdTilesOf, listNow, markersDrawn, pickWaveSet,
           pointColours, setExaltShown, startExaltPlacing, syncExaltRow };
}
