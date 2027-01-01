// The EXALT view's list (the EXALT stages plan, private/plans/todo/exalt-stages-plan.md, Part B; design A in the Views
// list): what a data recovery or covert extraction needs and what the project has placed of it, and the stages of its
// reinforcements with their points. The compiler's twin is tools/editor/stream_edits.py exalt_needs, whose errors
// (mission-exalt-needs) are the triangles here: the Build refuses below this minimum (the plan's D3).
// - Needed: its landing (an added mission's: a landing zone ticked for it, the Skyranger place plan's E4), each hold area of a data recovery, the
//   operative's start, the radar arrays (a covert extraction's three: Long War switches three on, plain Enemy Within
//   two; a data recovery's are its jammers, none needed). An added mission's part is placed once the project moves it
//   (or sizes it); a kept mission's stands as the map has it until deleted.
// - Reinforcements: each wave set of the level as a stage (missions.js stageWords), in its colour, with when its waves
//   come, how many units, its points (its own kept, an added mission's placed, and those added to it) against the
//   points the game's own levels usually give such a stage; a stage with none needs one.
// Pure: exalt_wiring.js draws it and wires its buttons (exalt_list_test.mjs).
import { STAGE_USUAL, stageColour, stageOrder, stagePlain, stageType, stageUnits, stageWhen, stageWords } from './missions.js';
import { spawnKey } from './spawns_view.js';
import { deletable, sizedByBox, streamEntry } from './stream_records.js';
import { short } from './dom_words.js';

// arrays a covert extraction needs (stream_edits.ARRAYS_NEEDED): one Build plays under both Long War (three switched on)
// and plain Enemy Within (two)
export const ARRAYS_NEEDED = { CovertOpsExtraction: 3 };
// the parts' colours, as their markers' (spawns_view.js KINDS and HOLD_TINTS; the landing's the soldiers' own)
export const PART_COLOURS = { landing: '#4dd0e1', 'hold:1': '#a55eea', 'hold:2': '#e07ce0', operative: '#26de81', arrays: '#a55eea' };

/** A level's hold areas (its capture volumes with a box, not the evac's), in their order (their sequence, then name). */
export function holdAreas(level) {
  const seq = o => o.values?.sequence?.value ?? 0;
  return (level?.missionObjects ?? []).filter(o => o.actorClass === 'XComCapturePointVolume' && o.box && o.group !== 'evac')
    .sort((a, b) => seq(a) - seq(b) || short(a.actor).localeCompare(short(b.actor)));
}
/** A stage's key: `${system}|${set}`. */
export const stageKey = s => `${s.system}|${s.set}`;
/** The destination points of a wave set (its groups' SpawnPoints: where its units land), each once. */
export const setDestinations = set => [...new Set((set?.waves ?? []).flatMap(w => (w.groups ?? []).flatMap(g => g.points ?? [])))];
/** The stages a level point serves: its level's wave sets whose groups land units on it. */
export const pointStages = (actor, sets) => (sets ?? []).filter(s => setDestinations(s).includes(actor));

/** The list of an EXALT level: { parts, stages, missing }.
 * - level: the level's export entry (missionObjects, waveSets, landings);
 * - kind: 'CaptureAndHold' or 'CovertOpsExtraction';
 * - added: an added mission (its level the donor's): its parts count once placed;
 * - placed(actor): whether the project moves or sizes the level's object (not deleted);
 * - deleted(actor): whether the project deletes it;
 * - adds: the project's arrays and points added to the level: [{ actor, kind: 'radar' | 'dropIn', stage?: {system, set} }];
 * - landing: the words of the landing zone ticked for an added mission ('Landing zone 2'), or null while none is;
 * - clock: a covert extraction's stages come on Long War's clock (missions.js stageWhen).
 * A part: { id, label, colour, ok, optional, state, tip, actors }; a stage: { key, set, words, colour, when, units, usual,
 * spread, actors (its points kept and placed), added (its points added), count, ok }. missing: the parts and stages
 * short of the minimum. */
export function exaltList({ level, kind, added = false, placed = () => false, deleted = () => false, adds = [], landing = null, clock = false }) {
  const objects = level?.missionObjects ?? [];
  const kept = o => (added ? placed(o.actor) : !deleted(o.actor));
  const parts = [];
  if ((level?.landings ?? []).length && added) {
    parts.push({ id: 'landing', label: 'Landing', colour: PART_COLOURS.landing, ok: Boolean(landing), optional: false, actors: [],
                 state: landing || 'no zone ticked',
                 tip: landing ? `The squad lands at ${landing.toLowerCase()} and leaves from the evac beside it: a click picks the zone in the Landing zones view`
                   : 'Needed: a landing zone ticked for this mission, where the squad lands and leaves from the evac beside it; the Build needs it. Place ticks the zone of the map\'s landing 1 and opens the Landing zones view' });
  }
  if (kind === 'CaptureAndHold') {
    holdAreas(level).forEach((o, k) => {
      const ok = kept(o), gone = deleted(o.actor);
      parts.push({ id: `hold:${k + 1}`, label: `Hold area ${k + 1}`, colour: PART_COLOURS[`hold:${k + 1}`] ?? PART_COLOURS['hold:2'], ok,
                   optional: false, actors: [o.actor], state: ok ? 'placed' : gone ? 'deleted' : 'not placed',
                   tip: ok ? `The ${k ? 'second' : 'first'} area EXALT hacks: a click picks it`
                     : `Needed: a data recovery has two hold areas, and EXALT hacks the ${k ? 'second after the first' : 'first from the start'}. Place, then click the floor: it starts at ${tilesWords(o)}; the Build needs it` });
    });
  }
  const operatives = objects.filter(o => o.kind === 'operative');
  if (operatives.length) {
    const ok = operatives.some(kept);
    parts.push({ id: 'operative', label: 'Operative\'s start', colour: PART_COLOURS.operative, ok, optional: false,
                 actors: operatives.map(o => o.actor), state: ok ? 'placed' : !added && operatives.every(o => deleted(o.actor)) ? 'deleted' : 'not placed',
                 tip: ok ? 'Where the covert operative starts: a click picks it' : 'Needed: where the covert operative starts; without it the game brings no operative. Place, then click a tile; the Build needs it' });
  }
  const arrays = objects.filter(o => o.kind === 'radar'), mine = arrays.filter(kept), extra = adds.filter(a => a.kind === 'radar');
  const count = mine.length + extra.length, need = ARRAYS_NEEDED[kind] ?? 0;
  const arraysOk = !need || count >= need || (!added && count >= arrays.length);
  parts.push({ id: 'arrays', label: 'Radar arrays', colour: PART_COLOURS.arrays, ok: arraysOk, optional: !need, actors: [...mine.map(o => o.actor), ...extra.map(a => a.actor)],
               state: need ? `${count} of ${need}` : count ? String(count) : 'optional',
               tip: need ? `Needed: ${need} at least. The covert operative hacks the ones the mission switches on: Long War switches three on, plain Enemy Within two. Add places one; the Build needs ${need}`
                 : 'Optional: a data recovery switches every array on, as jammers. Add places one' });
  const points = objects.filter(o => o.kind === 'dropIn');
  const sets = level?.waveSets ?? [];
  const stages = stageOrder(sets).map(set => {
    const own = setDestinations(set).filter(a => points.some(o => o.actor === a));
    const actors = own.filter(a => (added ? placed(a) : !deleted(a)));
    const addedHere = adds.filter(a => a.kind === 'dropIn' && a.stage?.system === set.system && a.stage?.set === set.set).map(a => a.actor);
    const n = actors.length + addedHere.length, [usual, spread] = STAGE_USUAL[stageType(set)] ?? STAGE_USUAL.other;
    // (its lists written anew, as stream_edits.exalt_needs does: every stage of an added mission, a kept one's with a
    // point added or one of its own deleted; its waves then bring at most a unit a point: stageUnits; with none yet,
    // what its waves bring given enough)
    const anew = added || addedHere.length > 0 || actors.length < own.length;
    return { key: stageKey(set), set, words: stageWords(set, sets), colour: stageColour(set), when: stageWhen(set, { clock }), plain: clock ? stagePlain(set) : '',
             units: stageUnits(set, anew && n ? n : null),
             usual, spread, actors, added: addedHere, count: n, ok: n > 0 || (!added && !own.length) };
  });
  const missing = parts.filter(p => !p.ok && !p.optional).length + stages.filter(s => !s.ok).length;
  return { parts, stages, missing };
}
// Clear one mission layout. A kept level needs explicit deletes, a donor simply loses placements.
// A hold's volume owns its group. Only the volume gets a delete, so Place can bring the group back
// together and the Build's existing required-part check guards the unfinished layout.
export function clearedExalt({ stream, level, added }, moves) {
  const after = new Map(moves), objects = level.missionObjects ?? [];
  const landing = new Set((level.landings ?? []).flatMap(l => (l.actors ?? []).map(a => a.path)));
  const groups = new Set(holdAreas(level).map(o => o.group).filter(Boolean));
  for (const [key, m] of moves) if (m.stream === stream && m.added) after.delete(key);
  for (const o of objects) {
    if (o.group === 'evac' || landing.has(o.actor)) continue;
    const key = spawnKey(stream, o.actor);
    if (deletable(o) || sizedByBox(o) || o.kind === 'operative') {
      if (added) after.delete(key);
      else if (!after.get(key)?.deleted) after.set(key, streamEntry(stream, o, null, { deleted: true }));
    } else if (groups.has(o.group)) after.delete(key);
  }
  return after.size === moves.size && [...after].every(([k, v]) => moves.get(k) === v) ? moves : after;
}

// A kept hold's capture point is also a streamed mesh. Hide it along with the volume and camera.
export function unplacedHolds(streams, moves) {
  const hidden = new Set();
  for (const [stream, level] of Object.entries(streams ?? {})) {
    for (const o of holdAreas(level)) {
      if (!moves.get(spawnKey(stream, o.actor))?.deleted) continue;
      hidden.add(spawnKey(stream, o.actor));
      if (o.group) for (const m of level.missionObjects) if (m.group === o.group) hidden.add(spawnKey(stream, m.actor));
    }
  }
  return hidden;
}

// a hold area's own size in tiles across: "7 by 6 tiles"
function tilesWords(o) {
  const b = o.box, t = k => Math.round((b.max[k] - b.min[k]) / 96 * 10) / 10;
  return `${t(0)} by ${t(1)} tiles`;
}

// a hold area's height when placed (the plan's D6: most of the game's are 240 to 256 up from their floor)
export const HOLD_HEIGHT = 256;
/** A hold area as a template to place at its default size (the plan's D4, D6; spawns_view.js volumePlace places it
 * under the Snap setting): its own size across (Police Station's 7 by 6 and 4 by 6 tiles) and HOLD_HEIGHT up. */
export const holdTemplate = (o, height = HOLD_HEIGHT) => ({ ...o, box: { min: [...o.box.min], max: [o.box.max[0], o.box.max[1], o.box.min[2] + height] } });
