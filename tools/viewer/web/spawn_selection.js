// Several markers picked in the Spawns and EXALT views (the EXALT missions plan, D-1; set 1's design A): Shift or Ctrl+
// click adds a marker or takes it out (spawns_wiring.js togglePick), box select takes the markers whose middle is
// inside (a mission group inside comes whole), and the EXALT view's wave sets list picks a set's points. Never mixed
// with pieces, zones or marks: picking them lets those go (spawns_wiring.js pickSpawns). The gizmo moves them as one
// by whole tiles and levels (spawns_wiring.js movedPicks); every other control of UI-GUIDELINES section 2's table
// answers for them here, each one undo step, and where one of them can't take a control the hint says which and the
// rest go on:
// - Ctrl+C and Ctrl+X (picksClip: a clip of those that are copied, pasted by spawns_wiring.js placeSpawn), Ctrl+D and
//   Shift+drag (copyPicks), Delete (deletePicks);
// - Mirror (mirrorPicks: each stays on its tile, a drop-in point facing the mirrored way) and [ and ] (turnPicks: the
//   drop-in points a quarter turn);
// - their panel (picksPanel): what is picked, Copy and Delete.
//
// createSpawnSelection takes the Spawns view's functions (spawns_wiring.js, made just before it) as one argument
// object. It keeps no state: the markers picked are editor_state.js's (spawnPicks).
import { QUARTER, TILE } from './constants.js';
import { data, missionMoves, pickedSpawn, pickedWaveSet, spawnPicks } from './editor_state.js';
import { setDestinations } from './exalt_list.js';
import { mirroredYaw } from './mirror_rules.js';
import { stageWords } from './missions.js';
import { KINDS, levelOf } from './spawns_view.js';
import { text } from './dom_words.js';

/** A marker's kind in words, for a count: "a pod", "9 drop-in points", "the evac", "2 hold areas". */
export function kindWords(o, n) {
  const label = o.kind === 'capturePoint' && o.role === 'volume' ? 'hold area' : (KINDS[o.kind]?.label ?? 'point');
  const word = /^(Meld|VIP)/.test(label) ? label : label[0].toLowerCase() + label.slice(1);
  if (word.startsWith('the ')) return word;
  return n === 1 ? `a ${word}` : `${n} ${word.replace(/(point|node|array|area|volume|pod|start|landing)$/, '$1s')}`;
}
/** What several records are, by kind in the order first met: "9 drop-in points, a pod and a Meld point". */
export function picksWords(records) {
  const counts = new Map();
  for (const o of records) {
    const k = o.kind === 'capturePoint' ? `${o.kind}:${o.role}` : o.kind;
    if (!counts.has(k)) counts.set(k, { o, n: 0 });
    counts.get(k).n++;
  }
  const parts = [...counts.values()].map(({ o, n }) => kindWords(o, n));
  return parts.length > 1 ? `${parts.slice(0, -1).join(', ')} and ${parts.at(-1)}` : parts[0] ?? 'nothing';
}

export function createSpawnSelection({ $, deletedMoves, editedCopies, editedSpawns, flashHint, gizmo, markerAt, pickSpawns, placeClips,
                                       projectsAvailable, setMissionMoves, shownSpawns, spawnClip, spawnDeleted,
                                       spawnEntry, spawnFacing, spawnMovable, stateKeyOf, TURNED_KINDS,
                                       unmirroredWhy }) {
  const picked = () => spawnPicks.map(spawnEntry).filter(Boolean);
  // the reasons some of the picked are left, grouped: "9 drop-in points not copied: a mission's object isn't copied"
  function leftWords(left, verb) {
    const by = new Map();
    for (const { e, why } of left) { if (!by.has(why)) by.set(why, []); by.get(why).push(e.record); }
    return [...by].map(([why, records]) => `${picksWords(records)} not ${verb}: ${why}`).join('; ');
  }
  // ---- the clip and the copies
  /** The picked markers that are copied, as clips (spawns_wiring.js spawnClip's), and those left with why. */
  function clips() {
    const out = [], left = [];
    for (const e of picked()) {
      const c = spawnClip(e.key, true);
      if (c && !c.why) out.push(c); else left.push({ e, why: (c?.why ?? 'it isn\'t copied').replace(/^Not copied: /, '') });
    }
    return { out, left };
  }
  /** A clip of every picked marker that is copied (Ctrl+C, Ctrl+X): pasted where the click falls, each where it stood
   *  from the first; { why } where none is. */
  function picksClip() {
    const { out, left } = clips();
    if (!out.length) return { why: leftWords(left, 'copied') };
    // (the name says which are left: Ctrl+C's hint reads "Copied <name>")
    return { thing: 'spawn', name: `${picksWords(out.map(c => c.o))}${left.length ? ` (${leftWords(left, 'copied')})` : ''}`, many: out, mode: out[0].mode };
  }
  /** One undo step: a copy of every picked marker that is copied, `delta` from where it stands (Ctrl+D: a tile east;
   *  Shift+drag: where the drag ends), the copies picked. */
  function copyPicks(delta = [TILE, 0, 0]) {
    const { out, left } = clips();
    if (!out.length) { flashHint(leftWords(left, 'copied')); return []; }
    const keys = placeClips(out, delta);
    flashHint(`Copied ${picksWords(out.map(c => c.o))}${left.length ? ` · ${leftWords(left, 'copied')}` : ''}`);
    return keys;
  }
  // ---- Delete
  /** One undo step: every picked marker that is deleted (a base point or copy, an array of a level or one added). */
  function deletePicks() {
    let after = missionMoves;
    const done = [], left = [];
    for (const e of picked()) {
      const next = deletedMoves(e, after);
      if (next) { after = next; done.push(e.record); }
      else left.push({ e, why: e.record.kind === 'evac' ? 'the evac follows the landing the mission uses'
        : spawnDeleted(e) ? 'deleted already' : ['stream', 'donor'].includes(e.layer) ? 'a mission\'s object is the mission\'s own: its script counts on it'
        : e.layer === 'patch' ? 'Long War\'s patch\'s points are shown, not edited' : 'the project doesn\'t edit it' });
    }
    if (!done.length) { flashHint(leftWords(left, 'deleted')); return false; }
    const before = new Map(missionMoves);
    gizmo.record({ label: 'Delete spawn points', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    flashHint(`Deleted ${picksWords(done)}${left.length ? ` · ${leftWords(left, 'deleted')}` : ''}; Ctrl+Z brings them back`);
    return true;
  }
  // ---- turns and Mirror: each stays on its tile; a drop-in point of the map's, or a copy, turns
  function turned(changeOf) {
    let after = missionMoves;
    const done = [], left = [];
    for (const e of picked()) {
      const yaw = ['base', 'copy'].includes(e.layer) && TURNED_KINDS.includes(e.record.kind) && spawnMovable(e) ? spawnFacing(e) : null;
      const turn = yaw === null ? null : changeOf(yaw);
      if (turn === null) { left.push({ e, why: ['base', 'copy'].includes(e.layer) && spawnMovable(e) ? 'only a drop-in point has a facing' : unmirroredWhy(e, false).replace(/^Not mirrored: /, '') }); continue; }
      if (!turn) continue;
      after = e.layer === 'copy' ? editedCopies(e.record.actor, { turn }, after) : editedSpawns(e.record.actor, { turn }, after);
      done.push(e.record);
    }
    return { after, done, left };
  }
  /** One undo step: the picked drop-in points a quarter turn (`way` 1 right, -1 left: [ and ]). */
  function turnPicks(way) {
    const { after, done, left } = turned(() => way * QUARTER);
    return record(after, done, left, `Turned ${picksWords(done)} a quarter ${way > 0 ? 'right' : 'left'}`, 'turned');
  }
  /** Mirror (mirror.js's per-tile part) of several: each stays on its tile, a drop-in point facing the mirrored way
   *  across the plane square to `axis` (0 X, 1 Y; Z mirrors nothing on a tile); with `copy` (Shift) none is made, as for
   *  one: a mirrored copy would stand on its tile. True: answered. */
  function mirrorPicks(axis, copy = false) {
    if (copy) { flashHint('Not copied: mirrored on their own tiles they stand as they stood, so their copies would stand on them · Shift+drag an arrow drags off copies'); return true; }
    if (axis > 1) { flashHint('Spawn points stand on their tiles: Mirror X or Y mirrors their facings'); return true; }
    const { after, done, left } = turned(yaw => ((mirroredYaw(yaw, axis) - yaw) % 65536 + 98304) % 65536 - 32768);
    record(after, done, left, `Mirrored: ${picksWords(done)} ${done.length === 1 ? 'faces' : 'face'} the mirrored way (${axis === 0 ? 'X' : 'Y'})`, 'mirrored');
    return true;
  }
  function record(after, done, left, words, verb) {
    if (!done.length || stateKeyOf(after) === stateKeyOf(missionMoves)) {
      flashHint(left.length ? `Nothing ${verb}: ${leftWords(left, verb).replace(/^.*? not \w+: /, '')}` : `They face as they faced`);
      return false;
    }
    const before = new Map(missionMoves);
    if (verb === 'mirrored') gizmo.record({ label: 'Mirror spawn points', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    else gizmo.record({ label: 'Turn spawn points', redo: () => setMissionMoves(after), undo: () => setMissionMoves(before) });
    flashHint(`${words}${left.length ? ` · ${leftWords(left, verb)}` : ''}`);
    return true;
  }
  // ---- box select (buildings_wiring.js): the markers of the view that is on, by their middles; a mission group whole
  /** What box select can take in the Spawns or EXALT view: [{key, at, box}] (box: [x0, x1, y0, y1, z0, z1] round the
   *  marker, or a volume's own). */
  function boxCandidates() {
    return shownSpawns().map(e => {
      const at = markerAt(e);      // (an EXALT part's model's middle: spawns_wiring.js)
      return { kind: 'spawn', id: e.key, key: e.key, record: e.record, at, box: [at[0] - 14, at[0] + 14, at[1] - 14, at[1] + 14, at[2] - 14, at[2] + 14] };
    });
  }
  /** Box select's Select (Enter; `add`, Shift+Enter: joins those picked): the markers inside picked, a mission group
   *  with any of it inside coming whole. */
  function takeBox(keys, add = false) {
    const shown = shownSpawns(), out = new Set(add ? spawnPicks : []);
    for (const key of keys) {
      const e = shown.find(x => x.key === key);
      if (!e) continue;
      out.add(key);
      if (e.record.group && ['stream', 'donor'].includes(e.layer)) for (const m of shown) if (m.stream === e.stream && m.record.group === e.record.group) out.add(m.key);
    }
    const list = [...out];
    pickSpawns(list, list.includes(pickedSpawn) ? pickedSpawn : list[0]);
    flashHint(list.length ? `${picksWords(list.map(k => spawnEntry(k)?.record).filter(Boolean))} picked · their arrows move them as one` : 'Nothing picked');
  }
  // ---- the panel of several (set 1's design: what they are, the set they make up whole, Copy and Delete)
  function picksPanel() {
    const list = picked(), info = $('spawnInfo'), box = $('spawnEdit');
    $('spawnTitle').textContent = `${list.length} picked: ${picksWords(list.map(e => e.record))}`;
    info.replaceChildren(); box.replaceChildren(); box.hidden = !projectsAvailable();
    const line = value => text(info, 'p', value);
    // (a stage picked whole in the EXALT view's list: its words; else what they are in each layer)
    const set = setOf(list);
    if (set) line(`${stageWords(set, levelOf(data, pickedWaveSet.split('|')[0])?.waveSets)}: all ${list.length} of its points.`);
    const layers = new Map();
    for (const e of list) { const k = e.layer === 'base' || e.layer === 'copy' ? 'the map\'s' : e.layer === 'patch' ? 'Long War\'s patch\'s' : 'the mission\'s'; layers.set(k, [...(layers.get(k) ?? []), e.record]); }
    if (layers.size > 1) line(`${[...layers].map(([k, records]) => `${picksWords(records)} of ${k}`).join('; ')}.`);
    const { out, left } = clips();
    const moving = list.filter(e => spawnMovable(e)).length;
    line(`${moving === list.length ? 'Their arrows move them as one' : `Their arrows move the ${moving} that move`}, by whole tiles and levels (a mission's group whole); Ctrl+Z undoes.`).className = 'how';
    queueMicrotask(() => { $('spawnAboutSum').textContent = $('spawnAboutSum').title = info.firstElementChild?.textContent ?? ''; });
    const row = text(box, 'div', '', 'row copyrow');
    const c = text(row, 'button', 'Copy');
    c.type = 'button'; c.disabled = !out.length;
    c.title = `${out.length ? `A copy of ${picksWords(out.map(x => x.o))} a tile east (Ctrl+D)` : 'None of them is copied'}${left.length ? `; ${leftWords(left, 'copied')}` : ''}`;
    c.onclick = () => copyPicks();
    const deletable = list.filter(e => deletedMoves(e, missionMoves));
    const d = text(row, 'button', 'Delete');
    d.type = 'button'; d.disabled = !deletable.length;
    d.title = deletable.length ? `${picksWords(deletable.map(e => e.record))} deleted (Delete); the rest stay` : 'None of them is deleted: a mission\'s object is the mission\'s own';
    d.onclick = () => deletePicks();
  }
  // the wave set the picked markers make up whole (the one whose row picked them), or null
  function setOf(list) {
    if (!pickedWaveSet) return null;
    const [stream, system, n] = pickedWaveSet.split('|');
    const set = (levelOf(data, stream)?.waveSets ?? []).find(x => x.system === system && String(x.set) === n);
    const added = [...missionMoves.values()].filter(m => m.stream === stream && m.added?.stage?.system === system && String(m.added.stage.set) === n);
    return set && setDestinations(set).length + added.length === list.length ? set : null;
  }

  return { boxCandidates, copyPicks, deletePicks, mirrorPicks, picksClip, picksPanel, takeBox, turnPicks };
}
