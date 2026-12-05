// The EXALT view (the EXALT missions plan; a view of its own, 5 December 2026): a data recovery's or covert
// extraction's parts in its mission's level, drawn and picked as the Spawns view draws and picks its markers (the same
// layer, gizmo and panel: spawns_wiring.js, spawnsMode 'exalt'), its row in the Views list shown only while the project
// serves one of the two kinds (missions.js servesExalt). Here:
// - the view on or off (setExaltShown, Shift+T), the row shown or hidden as the project's missions change, the view
//   back to Normal when the project stops serving one (syncExaltRow);
// - its flyout: an added mission's objects still where their donor map has them, counted by kind with rows that pick
//   what is left, and Points onto the map (set 3's design C, D-4: pointsOntoMap); the level's wave sets by what starts
//   each, a click picking a set's points (set 1's design A, D-2: pickWaveSet);
// - the panel's sections of its parts (exaltSection): a hold area's box, floor tiles, Turns to capture and order (set
//   2's design B, F3), an array's reinforcement set, number and Select its points (D-3, F1, F2), a reinforcement point's
//   wave sets, the evac following the landing (B1);
// - the floor tiles a picked hold area takes in, filled in its tint (drawHoldTiles), and what a face handle's drag of it
//   says (holdBoxWords).
//
// createExaltWiring takes the Spawns view's functions (spawns_wiring.js, made just before it, and the selection's) and
// what it needs of app.js as one argument object. Its state is the hold tiles' layer; which view is on, the markers
// picked and the wave set picked are editor_state.js's (spawnsOn, spawnsMode, spawnPicks, pickedWaveSet).
import * as THREE from 'three';
import { LEVEL, TILE } from './constants.js';
import { onHub } from './edit_hub.js';
import { data, missionMoves, missionPickValue, pickedSpawn, pickedWaveSet, roots, setPickedWaveSet, spawnPicks, spawnsMode,
         spawnsOn, streamSet } from './editor_state.js';
import { exaltKind, kindKey, pointSetsWords, servesExalt, waveSetPoints, waveSetWords } from './missions.js';
import { boxWords, exaltStreams, HOLD_TINTS, levelOf, spawnKey } from './spawns_view.js';
import { arrayNumbers, arraySet, donorPlaced, holdOrder, holdTiles, ontoMap, sizedByBox, standingTiles, TURNS_RANGE } from './stream_records.js';
import { plural, short, text } from './dom_words.js';
import { floorQuad, tileGridOf } from './view_layout.js';

export function createExaltWiring({ $, arrayTemplate, boxOf, copySpawn, deleteSpawn, editLevel, flashHint, gizmo, headerMissions,
                                    lightButton, movedPicks, numberField, pickSpawns, placeLevelZone, projectsAvailable,
                                    sequenceNow, setMissionMoves, setSpawnsShown, setZonesShown, shownSpawns, spawnAt,
                                    spawnBoxNow, spawnDeleted, spawnDonor, spawnEntry, stateKeyOf, streamObjects, tileCorner,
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
    const shown = shownSpawns(), n = kinds => shown.filter(e => kinds.includes(e.record.kind) && !(e.record.kind === 'capturePoint' && e.record.role !== 'volume')).length;
    flashHint(`EXALT view: ${[n(['capturePoint']) && plural(n(['capturePoint']), 'hold area'), n(['radar']) && plural(n(['radar']), 'radar array'),
                             plural(n(['dropIn']), 'reinforcement point')].filter(Boolean).join(', ')} · click one to see what it is · Shift+T leaves it`);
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

  // ---------------------------------------------------------------- the flyout
  function renderFlyout() {
    const box = $('exaltFlyout');
    if (!box) return;
    box.replaceChildren();
    const now = levelNow();
    if (!now) { text(box, 'div', 'The header\'s mission is neither a data recovery nor a covert extraction.', 'flytext'); return; }
    placingRows(box, now);
    const sets = now.level?.waveSets ?? [];
    text(box, 'div', sets.length ? 'Wave sets · a click picks its points' : 'The level has no wave sets', 'flytext');
    if (!sets.length) return;
    const list = text(box, 'div', '', 'ticklist setlist');
    for (const set of sets) {
      const key = `${now.stream}|${set.system}|${set.set}`, points = waveSetPoints(set);
      const b = text(list, 'button', waveSetWords(set.event), pickedWaveSet === key ? 'on' : '');
      b.type = 'button'; b.dataset.set = key;
      b.title = `${set.system} set ${set.set}${set.event ? ` (${set.event})` : ''}: ${plural(points.length, 'point')}, where its units drop in and where they come from. A click picks them; Shift+click adds them to those picked`;
      text(b, 'span', String(points.length), 'tickval');
      b.onclick = e => pickWaveSet(key, e.shiftKey || e.ctrlKey || e.metaKey);
    }
  }
  /** A wave set's points picked (`add`: joined to those picked), its markers ringed. */
  function pickWaveSet(key, add = false) {
    const [stream, system, n] = key.split('|'), set = (levelOf(data, stream)?.waveSets ?? []).find(x => x.system === system && String(x.set) === n);
    const points = new Set(waveSetPoints(set).map(a => spawnKey(stream, a)));
    const keys = shownSpawns().filter(e => points.has(e.key)).map(e => e.key);
    if (!keys.length) { flashHint('None of the set\'s points is drawn'); return; }
    const list = add ? [...new Set([...spawnPicks, ...keys])] : keys;
    setPickedWaveSet(key);
    pickSpawns(list, keys[0], true);
    flashHint(`${waveSetWords(set.event)}: ${plural(keys.length, 'point')} picked · their arrows move them as one`);
  }
  // An added mission's objects still where their donor map has them (set 3's design C): counted by kind, a row's
  // click picking what is left of it; Points onto the map (D-4). Pods are left out of the count: Long War places its own.
  function placingRows(box, now) {
    const donor = spawnDonor();
    if (!donor || donor.stream !== now.stream) return;
    const parts = shownSpawns().filter(e => e.layer === 'donor' && e.record.kind !== 'evac' && !(e.record.kind === 'capturePoint' && e.record.role !== 'volume'));
    if (!parts.length) return;
    const placed = e => missionMoves.has(e.key) && !missionMoves.get(e.key).deleted;
    const rows = [['capturePoint', 'Hold areas'], ['radar', 'Radar arrays'], ['operative', 'Operative\'s point'], ['dropIn', 'Reinforcement points']]
      .map(([kind, label]) => ({ label, all: parts.filter(e => e.record.kind === kind) })).filter(r => r.all.length);
    // (the Missions panel's count: its objectives, the operative's point and its landing, stream_records.js donorPlaced)
    const level = levelOf(data, donor.stream), landing = zoneState().levels.find(l => l.level === donor.stream);
    const { n, m } = donorPlaced(level, o => missionMoves.has(spawnKey(donor.stream, o.actor)), Boolean(landing?.saved));
    text(box, 'div', `${headerMissions().find(x => x.value === missionPickValue)?.label ?? 'The added mission'} · ${n} of ${m} placed`, 'flytext');
    const list = text(box, 'div', '', 'ticklist setlist');
    if (landing) {
      const b = text(list, 'button', 'Its landing');
      b.type = 'button';
      b.title = landing.saved ? 'Placed: a click picks it in the Landing zones view'
        : 'Not placed: a click places it at the map\'s landing 1, where the intro\'s dropship lands, and picks it in the Landing zones view to move it';
      text(b, 'span', landing.saved ? '1 of 1' : '0 of 1', 'tickval');
      b.disabled = !projectsAvailable();
      b.onclick = () => placeLevelZone(landing.id);
    }
    for (const r of rows) {
      const left = r.all.filter(e => !placed(e));
      const b = text(list, 'button', r.label);
      b.type = 'button'; b.disabled = !left.length;
      b.title = left.length ? `${plural(left.length, 'part')} still where ${donor.stream}'s map has them: a click picks them` : 'Every one is placed';
      text(b, 'span', `${r.all.length - left.length} of ${r.all.length}`, 'tickval');
      b.onclick = () => pickSpawns(left.map(e => e.key));
    }
    const row = text(box, 'div', '', 'row');
    const go = text(row, 'button', 'Points onto the map');
    go.type = 'button'; go.disabled = !projectsAvailable();
    go.title = 'The donor\'s reinforcement points picked (else every one) that stand off the map\'s grid, over no floor or inside a piece, each put on the nearest free floor tile by whole tiles and levels: one undo step. Then move them where they should be';
    go.onclick = () => pointsOntoMap();
  }
  // The map's saved floor tiles that stay (their piece not deleted or moved), and the project's pieces a point stands
  // inside (the compiler's mission-donor-place rule: a piece taller than a floor, a storey over the point at most)
  function goneActors() {
    const out = new Set();
    for (const r of roots.values()) { const o = r.userData.source; if (!o.added && o.layer === 'base' && (r.userData.deleted || r.userData.edit)) out.add(o.actor); }
    return out;
  }
  function insideTest() {
    const solid = [...roots.values()].filter(r => (r.userData.source.added || r.userData.edit) && !r.userData.deleted && r.userData.source.actorClass !== 'XComLadder')
      .map(r => boxOf(r)).filter(b => b && b[5] - b[4] > 40);
    return p => solid.some(b => b[0] <= p[0] && p[0] <= b[1] && b[2] <= p[1] && p[1] <= b[3] && b[4] < p[2] + 2 * LEVEL && b[5] > p[2] - 24);
  }
  /** One undo step (D-4): the donor's reinforcement points picked (else every one of them) that stand off the map's
   *  grid, over no floor or inside a piece, each on the nearest free floor tile, by whole tiles and levels. */
  function pointsOntoMap() {
    const donor = spawnDonor(), grid = data?.tileGrid;
    if (!donor || !grid?.origin) return false;
    const points = shownSpawns().filter(e => e.layer === 'donor' && e.record.kind === 'dropIn');
    const picked = points.filter(e => spawnPicks.includes(e.key)), targets = picked.length ? picked : points;
    const gone = goneActors(), floor = (data.tactical?.floorTiles ?? []).filter(f => !f.actor || !gone.has(f.actor));
    const corner = { corner: tileCorner(), size: grid.size ?? [TILE, TILE, LEVEL], dimensions: grid.dimensions };
    const tile = p => [0, 1, 2].map(k => Math.floor((p[k] - corner.corner[k]) / corner.size[k])).join(',');
    const taken = new Set(shownSpawns().filter(e => !targets.includes(e) && !sizedByBox(e.record)).map(e => tile(spawnAt(e))));
    const moves = ontoMap(targets.map(e => ({ key: e.key, location: spawnAt(e) })), floor, corner, { taken, inside: insideTest() });
    if (!moves.length) { flashHint(`The ${plural(targets.length, 'point')} stand where they can be used: none moved`); return false; }
    let after = missionMoves;
    for (const m of moves) after = movedPicks(m.delta, after, [m.key]);
    const before = new Map(missionMoves);
    if (stateKeyOf(after) === stateKeyOf(before)) return false;
    gizmo.record({ label: 'Points onto the map', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    pickSpawns(moves.map(m => m.key));
    flashHint(`Put ${plural(moves.length, 'reinforcement point')} on the nearest free floor tile · move them where they should be; Ctrl+Z undoes`);
    return true;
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
    if (o.kind === 'dropIn') {
      const words = pointSetsWords(o.actor, sets);
      line('Wave sets', words ? `${words}.` : 'none: no wave set of its level names it.');
    }
  }
  // A hold area (set 2's design B, F3): its box and the floor tiles it takes in, Turns to capture, its place in the
  // order (choosing First for one makes the other second: one undo step), and back as the map has it. EXALT takes an
  // area by standing in it with no XCOM unit there, and a soldier standing in it blocks the hack (EXP-55): the words
  // say so, and name the areas by their order (the script's names are not the game's objectives').
  function holdSection(e, line, box, edit) {
    const o = e.record, seq = sequenceNow(e), b = spawnBoxNow(e), tiles = holdTilesOf(e);
    const others = shownSpawns().filter(x => sizedByBox(x.record) && x.stream === e.stream && x.key !== e.key);
    $('spawnTitle').textContent = `Hold area ${seq + 1} of ${others.length + 1}`;
    const z = tiles.length ? [...new Set(tiles.map(f => Math.round(f.location[2])))] : [];
    line('Box', `${boxWords(b)}, from ${Math.round(b[2])} to ${Math.round(b[5])} up; it takes in ${plural(tiles.length, 'floor tile')}${tiles.length ? ` (filled), ${z.length === 1 ? `all at ${z[0]}` : `at ${z.join(', ')}`} up` : ': no unit can stand in it, so EXALT can\'t take it and the squad can\'t block it'}.`);
    const order = others.length === 1 ? (seq === 0 ? 'first, the other hold area second' : 'second, after the other hold area') : seq === 0 ? 'first' : 'second';
    // (what EXALT does in it is the In the game line's: spawn_rules.js)
    line('', `The mission opens it ${order}.`);
    if (!edit) return;
    box.hidden = false;
    const entry = missionMoves.get(e.key), values = entry?.values ?? {};
    const pair = text(box, 'div', '', `valuepair${'turnsToCapture' in values ? ' edited' : ''}`);
    numberField(pair, 'Turns to capture', values.turnsToCapture ?? o.values?.turnsToCapture?.value ?? 2, { lo: TURNS_RANGE[0], hi: TURNS_RANGE[1], step: 1,
      title: 'How many turns EXALT must stand in the area, with no XCOM unit there, to take it (1 to 9)',
      onCommit: v => editLevel([[e.stream, o.actor, { values: { turnsToCapture: Math.round(v) } }]], `EXALT takes it after ${plural(Math.round(v), 'turn')} in it unblocked`) });
    const orderRow = text(box, 'div', '', `valueline${'sequence' in values ? ' edited' : ''}`);
    text(orderRow, 'span', 'Order');
    const seg = text(orderRow, 'div', '', 'seg');
    for (const [label, s] of [['First', 0], ['Second', 1]]) {
      const b2 = text(seg, 'button', label, seq === s ? 'on' : '');
      b2.type = 'button';
      b2.title = s === 0 ? 'The mission opens this area first; the other comes second' : 'The mission opens this area second, after the other';
      b2.onclick = () => setHoldOrder(e, s);
    }
    const row = text(box, 'div', '', 'row');
    const reset = button(row, 'As the map has it', 'Back where the map has it, with its group, its size and its own values', () => resetGroup(e));
    reset.disabled = !missionMoves.has(e.key);
  }
  /** One undo step: the hold area given place `sequence` in the order, the other the other place (holdOrder). */
  function setHoldOrder(e, sequence) {
    const volumes = shownSpawns().filter(x => sizedByBox(x.record) && x.stream === e.stream).map(x => ({ o: x.record, sequence: sequenceNow(x) }));
    const changes = holdOrder(volumes, e.record.actor, sequence).map(v => [e.stream, v.o.actor, { values: { sequence: v.sequence } }]);
    if (!changes.length) return false;
    return editLevel(changes, `${sequence === 0 ? 'First' : 'Second'}: the other hold area comes ${sequence === 0 ? 'after' : 'before'} it`);
  }
  /** One undo step: a level object's group back where and as the level has it. */
  function resetGroup(e) {
    const members = e.record.group ? streamObjects(e.stream).filter(o => o.group === e.record.group) : [e.record];
    const before = new Map(missionMoves), after = new Map(missionMoves);
    for (const m of members) after.delete(spawnKey(e.stream, m.actor));
    if (stateKeyOf(after) === stateKeyOf(before)) return false;
    gizmo.record({ label: 'Reset mission group', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    flashHint('As the map has it');
    return true;
  }
  // An array (D-3, F1, F2): the reinforcement set it calls on a covert extraction, its number, Select its points, Copy
  // and Delete (or Restore).
  function arraySection(e, line, box, edit, sets) {
    const o = e.record, numbers = arrayNumbers(sets), t = arrayTemplate(e), entry = missionMoves.get(e.key);
    const n = entry?.values?.array ?? o.array ?? null, set = n !== null ? arraySet(n, sets) : null;
    if (e.layer === 'added') line('', `A copy of ${short(t?.actor)}: the Build clones it in the variant's copy of ${e.stream}, with its components.`);
    if (spawnDeleted(e)) line('', `Deleted: the Build takes it out of the variant's copy of ${e.stream}${numbers.length ? '; a covert extraction switches some arrays on as its objectives, and warns below two' : ''}.`);
    if (set) line('Its reinforcements', `${waveSetWords(set.event)}, ${plural(waveSetPoints(set).length, 'point')} (it sends Array${n}Hacked and Array${n}Proximity).`);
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
      for (const v of numbers) select.append(new Option(`${v}: ${waveSetWords(`SpawnArray${v}Reinforcements`)}`, String(v)));
      select.value = String(n);
      select.onchange = () => editLevel([[e.stream, o.actor, { values: { array: Number(select.value) } }]], `Array ${select.value}: it calls ${waveSetWords(`SpawnArray${select.value}Reinforcements`).toLowerCase()}`);
      pick.append(select);
      const row = text(box, 'div', '', 'row');
      const sel = button(row, 'Select its points', 'Picks the points of the reinforcement set it calls, to move them as one', () => {
        if (set) pickWaveSet(`${e.stream}|${set.system}|${set.set}`);
      });
      sel.disabled = !set;
    }
    const row2 = text(box, 'div', '', 'row copyrow');
    button(row2, 'Copy', 'A copy a tile east: the Build clones it with its components, and it calls the same reinforcements (Ctrl+D)', () => copySpawn(e.key));
    button(row2, e.layer === 'added' ? 'Delete copy' : 'Delete', e.layer === 'added' ? 'The copy taken away (Delete)' : 'Out of the variant\'s copy of the level (Delete); Ctrl+Z brings it back', () => deleteSpawn(e.key));
  }

  // ---------------------------------------------------------------- a hold area's floor tiles
  const holdLayer = new THREE.Group(); world.add(holdLayer);
  /** The floor tiles a hold area's box takes in now that a unit can stand on (stream_records.js holdTiles: the
   * compiler's count; standingTiles: none under a raised floor). */
  function holdTilesOf(e, box = spawnBoxNow(e)) {
    const grid = data?.tileGrid;
    if (!grid?.origin) return [];
    const gone = goneActors(), size = grid.size ?? [TILE, TILE, LEVEL];
    return standingTiles(holdTiles(box, data.tactical?.floorTiles ?? [], { origin: grid.origin, size }, a => gone.has(a)), size[2]);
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
  /** After the markers are drawn (spawns_wiring.js refreshSpawnMarkers): the flyout and the hold area's tiles. */
  function markersDrawn() {
    holdLayer.visible = exaltOn();
    drawHoldTiles(); renderFlyout();
  }

  // The project's missions or the header's changed (an edit, an undo, a project opened): the row and its view.
  onHub('edit', 'exalt', () => { if (data) syncExaltRow(); });
  onHub('mission', 'exalt', () => { if (data) syncExaltRow(); });

  return { exaltOn, exaltSection, exaltServed, holdBoxWords, holdTilesOf, markersDrawn, pickWaveSet, pointsOntoMap,
           setExaltShown, setHoldOrder, syncExaltRow };
}
