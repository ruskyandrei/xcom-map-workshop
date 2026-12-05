// The kinds of mission (tools/viewer/missions.py, private/plans/done/mission-types-plan.md): which kind an export's
// mission is (its `kind`, which the export writes by missions.kind_key since export 37; an older export's from its
// type and council label, by the same rule), and what the play dialog says of it from the server's table
// (/play.json's missionKinds: its state on this path and what a play of it goes without).

const COUNCIL = { 'Council bomb': 'Bomb', 'Council assault': 'Assault', 'Council rescue': 'Rescue', 'Council extraction': 'Extraction' };

/** An export's mission ({type, label, kind}: scene.json's `missions`) as a kind: 'Abduction', 'Special/Bomb'...: its
 * `kind` (export 37), else, for an older export, from its type and its council label. */
export const kindKey = m => typeof m?.kind === 'string' ? m.kind
  : m?.type === 'Special' ? (COUNCIL[m.label] ? `Special/${COUNCIL[m.label]}` : 'Special') : (m?.type ?? '');

/** The mission types a landing zone line can be kept for (eMission_..., eFCMType_...), for an export's mission. */
export function missionTypes(m) {
  const key = kindKey(m), [type, council] = key.split('/');
  return { missionType: `eMission_${type}`, councilType: council ? `eFCMType_${council}` : null };
}

/** Whether a landing zone ({missionType, councilType}) is used on this mission: one kept for none is used on all. */
export function zoneServes(zone, m) {
  if (!zone?.missionType && !zone?.councilType) return true;
  if (!m) return true;
  const t = missionTypes(m);
  return (!zone.missionType || zone.missionType === t.missionType) && (!zone.councilType || zone.councilType === (t.councilType ?? 'eFCMType_None'));
}

/** What the play dialog says under the mission: its state where it has a problem, what the play goes without and the
 * notes, one short paragraph each, joined by line breaks; '' when not known. */
export function missionNote(kinds, m) {
  const k = kinds?.[kindKey(m)];
  if (!k) return '';
  return [k.words ? `${k.words}.` : '', ...(k.missing ?? []), ...(k.notes ?? [])].filter(Boolean).join('\n');
}

/** Text with line breaks as paragraphs: one <p> for each line, in `el` (its children replaced). */
export function setParagraphs(el, value) {
  el.replaceChildren(...String(value ?? '').split('\n').filter(Boolean).map(line => {
    const p = document.createElement('p'); p.textContent = line; return p;
  }));
}

// The kinds a record alone gives a map (missions.py ADDED_KINDS; mission types plan, D3): what each is called and
// needs, whether it is Long War's alone, whether it wants a UFO building and a ship type.
export const ADDED_KINDS = {
  Abduction: { label: 'Abduction', needs: 'Nothing under Long War (pods and Meld are placed at load); plain Enemy Within plays the base map\'s pods where they stood.' },
  TerrorSite: { label: 'Terror', needs: 'Nothing under Long War: civilians stand at cover the game finds.' },
  'Special/Bomb': { label: 'Council bomb', lwr: true, needs: 'Long War only: its bomb mutator places Slaughterhouse\'s bomb and power nodes on the map.' },
  // (the EXALT missions plan, Part E: a level that brings its own landing, the donor, placed on the map)
  CaptureAndHold: { label: 'Data recovery', landing: true, needs: 'Police Station\'s data recovery, placed on the map: its landing (a landing zone), the two hold areas, the arrays, the operative\'s point and the reinforcement points stand where Police Station has them until placed.' },
  CovertOpsExtraction: { label: 'Covert extraction', landing: true, needs: 'Research Outpost\'s covert extraction, placed on the map: its landing (a landing zone, the evac following it), the arrays, the operative\'s point and the reinforcement points stand where Research Outpost has them until placed.' },
  Crash: { label: 'Crashed UFO', ufo: true, needs: 'A UFO building on the map (a UFO prefab): Long War puts the commander\'s pod in it.' },
  LandedUFO: { label: 'Landed UFO', ufo: true, needs: 'A UFO building on the map (a UFO prefab): Long War puts the commander\'s pod in it.' },
};
/** An added kind's mission as the export writes one ({type, label, streams}), for kindKey and the play dialog. */
export const addedMission = kind => ({ type: kind.split('/')[0], label: ADDED_KINDS[kind]?.label ?? kind, streams: [], added: true });

// What Long War Rebalance is told of a map (the project's `lwrMapInfo`, schema 6; missions.py's MAP_INFO, pinned by
// tests/twin_constants.json): LWR 3.00.00 beta 17's map info, which a map pack's ini carries. Each of the project's
// keys with LWR's key and the values LWR takes. alienDensity: the largest abduction the map suits (a larger one is
// moved to another map). holdTheLine: No keeps Hold the Line off the map. A key left out is Unknown to LWR: any
// abduction size, Hold the Line can happen, and for a map that takes a vanilla map's place in a pack, that map's own.
export const MAP_INFO = { alienDensity: ['AlienDensity', ['Light', 'Moderate', 'Heavy', 'Swarming']], holdTheLine: ['HoldTheLine', ['No', 'Yes']] };
export const MAP_INFO_SINCE = 'Long War Rebalance 3.00.00 beta 17';
const infoShape = i => Boolean(i) && typeof i === 'object' && !Array.isArray(i);
/** Whether a project's map info is one the page reads: a record of MAP_INFO's keys, each with one of its values. */
export const validMapInfo = i => infoShape(i) && Object.entries(i).every(([k, v]) => MAP_INFO[k]?.[1].includes(v));
/** A map info one the server takes (a record of texts) but the page can't read: carried as saved, for the compiler
 * to leave out. */
export const carriedMapInfo = i => infoShape(i) && Object.values(i).every(v => typeof v === 'string');
/** A valid map info with its keys in MAP_INFO's order; null for an empty one (which says nothing). */
export function tidyMapInfo(info) {
  const out = {};
  for (const key of Object.keys(MAP_INFO)) if (info[key] !== undefined) out[key] = info[key];
  return Object.keys(out).length ? out : null;
}
/** The project's map info for the Map settings controls: the largest abduction chosen ('' for none) and whether
 * Hold the Line is kept off the map. A Yes the project has (written by hand) stays while Hold the Line is not kept
 * off. null when nothing is told. */
export function mapInfoRecord(density, noHold, before = null) {
  const kept = validMapInfo(before) && before.holdTheLine === 'Yes' ? 'Yes' : undefined;
  return tidyMapInfo({ alienDensity: MAP_INFO.alienDensity[1].includes(density) ? density : undefined,
                       holdTheLine: noHold ? 'No' : kept });
}
// The two EXALT kinds (the EXALT missions plan): a map's own record of either, or an added kind of either, gives the
// project the EXALT view (exalt_wiring.js), by the kinds' names (missions.py's KINDS and ADDED_KINDS).
export const EXALT_KINDS = ['CaptureAndHold', 'CovertOpsExtraction'];
/** Whether a kind ('CaptureAndHold', 'Special/Bomb', ...) is one of the two EXALT kinds. */
export const exaltKind = kind => EXALT_KINDS.includes(kind);
/** Whether the header's missions (clear_map.js headerMissions: [{value, mission}]) hold an EXALT one: a record of the
 * map's kept by the project, or a kind the project adds. */
export const servesExalt = list => (list ?? []).some(m => exaltKind(kindKey(m.mission)) || exaltKind(String(m.value ?? '').replace(/^kind:/, '')));

// A wave set in words (the EXALT missions plan, D-2): what starts it, by its event (export 54's waveSets' `event`;
// none: the set runs by its turns from the start; mission_metadata.wave_sets). missions.py wave_set_words is the twin,
// and tests/wave_set_cases.json holds the cases both pass. A covert extraction's array calls the set its number names
// (SpawnArray<N>Reinforcements, the reads' A-R3). A data recovery's sets after a hold area is taken are said by the
// area's place in the order: the script's names (transmitter, data relay) are not the game's objectives' (Police
// Station's first is its Encoder, its second its Transmitter: EXP-55).
const ARRAY_SET = /^SpawnArray(\d+)Reinforcements$/;
export const WAVE_EVENTS = { StartWaveSpawner: 'By turns', TransmitterCaptured: 'After EXALT takes the first hold area',
                             DataRelayCaptured: 'After EXALT takes the second hold area' };
/** The array number a wave set answers (its event SpawnArray<N>Reinforcements), or null. */
export const arraySetNumber = set => { const m = ARRAY_SET.exec(String(set?.event ?? '')); return m ? Number(m[1]) : null; };
/** What starts a wave set, by its event: "By turns", "After EXALT takes the first hold area", "Array 2's
 * reinforcements", "When <event> fires". */
export function waveSetWords(event) {
  if (event == null) return 'By turns';
  if (WAVE_EVENTS[event]) return WAVE_EVENTS[event];
  const n = arraySetNumber({ event });
  return n !== null ? `Array ${n}'s reinforcements` : `When ${event} fires`;
}
/** A wave set's points: its destinations (where its units drop in) and its origins (where they come from), each once,
 * in the set's order. */
export function waveSetPoints(set) {
  const out = [];
  for (const w of set?.waves ?? []) for (const g of w.groups ?? []) for (const p of [...(g.points ?? []), ...(g.origins ?? [])]) if (!out.includes(p)) out.push(p);
  return out;
}
/** The sets a point is in, in words with its waves: "By turns (wave 2); After EXALT takes the first hold area (waves
 * 1 and 2)"; '' for none. sets: its level's waveSets. */
export function pointSetsWords(actor, sets) {
  const parts = [];
  for (const s of sets ?? []) {
    const waves = (s.waves ?? []).map((w, k) => ((w.groups ?? []).some(g => [...(g.points ?? []), ...(g.origins ?? [])].includes(actor)) ? k + 1 : null)).filter(Boolean);
    if (!waves.length) continue;
    const list = waves.length > 1 ? `${waves.slice(0, -1).join(', ')} and ${waves.at(-1)}` : `${waves[0]}`;
    parts.push(`${waveSetWords(s.event)} (${waves.length > 1 ? 'waves' : 'wave'} ${list})`);
  }
  return parts.join('; ');
}

/** A map info in words: 'abductions up to Moderate, no Hold the Line'. */
export function mapInfoWords(info) {
  const words = [];
  if (info?.alienDensity) words.push(`abductions up to ${info.alienDensity}`);
  if (info?.holdTheLine) words.push(info.holdTheLine === 'No' ? 'no Hold the Line' : 'Hold the Line allowed');
  return words.join(', ');
}
