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

// ---------------------------------------------------------------- a wave set as a stage (the EXALT stages plan, B3)
// The EXALT view's list shows an EXALT level's wave sets as the stages of its reinforcements: what each is called (its
// event and the one that stops it: missions.py stage_words is the twin, tests/wave_set_cases.json's `stages` hold the
// cases both pass), its colour (its points' markers and its row), how many points the game's own levels give a stage of
// its kind (STAGE_USUAL: the twenty EXALT levels read, research/evidence/exalt-missions-census.json), when its waves come
// and how many units they bring (export 56's groups).
const STAGE_EVENTS = { TransmitterCaptured: 'After EXALT takes hold area 1', DataRelayCaptured: 'After EXALT takes hold area 2' };
/** The data recovery levels whose own script starts the stage after hold area 1 only on an early capture, with the
 * turn of the first stage's wave that closes it (F-341: Police Station's turn-4 wave sends AllWavesSpawned). */
export const EARLY_CAPTURE = { URB_PoliceStation_CNH: 4 };
/** A wave set's kind of stage: 'first' (a data recovery's, from the start until EXALT takes hold area 1), 'after' (after
 * EXALT takes a hold area), 'turns' (a covert extraction's by turns), 'array' (an array's), 'other'. */
export function stageType(set) {
  const event = set?.event ?? null;
  if (event === null || event === 'StartWaveSpawner') return set?.disable === 'TransmitterCaptured' ? 'first' : 'turns';
  if (Object.hasOwn(STAGE_EVENTS, event)) return 'after';      // (not an Object's own name: 'constructor')
  return arraySetNumber(set) !== null ? 'array' : 'other';
}
/** A covert extraction's stage as a wave: its place in the order its system's by-turns and array sets first come under
 * Long War's clock (F-340: set i from turn 19 - 3i - difficulty, so the set the level lists last comes first): 1 for
 * the last of them, up to their count for the first (the by-turns set); null for a data recovery's stages and others.
 * sets: its level's waveSets (the set alone where they are not given). */
export function stageWave(set, sets) {
  const clocked = s => ['turns', 'array'].includes(stageType(s));
  if (!clocked(set)) return null;
  return 1 + (sets ?? []).filter(s => s !== set && (s.system ?? null) === (set.system ?? null) && clocked(s) && s.set > set.set).length;
}
/** A level's stages in the list's order: a covert extraction's by their wave, the first to come at the top; the others
 * as the level lists them. */
export function stageOrder(sets) {
  const list = sets ?? [], systems = [...new Set(list.map(s => s.system))];
  return list.map((s, k) => ({ s, k, wave: stageWave(s, list) ?? 0 }))
    .sort((a, b) => systems.indexOf(a.s.system) - systems.indexOf(b.s.system) || a.wave - b.wave || a.k - b.k).map(x => x.s);
}
/** A wave set's stage in words: "While EXALT hacks hold area 1", "After EXALT takes hold area 1", "Wave 1" (a covert
 * extraction's, by stageWave: sets is its level's waveSets), "When <event> fires". */
export function stageWords(set, sets) {
  const type = stageType(set), event = set?.event ?? null;
  if (type === 'first') return 'While EXALT hacks hold area 1';
  if (type === 'after') return STAGE_EVENTS[event];
  const wave = stageWave(set, sets);
  if (wave !== null) return `Wave ${wave}`;
  return `When ${event} fires`;
}
/** When a covert extraction's stage comes in plain Enemy Within, which keeps the level's own events: "when the
 * operative nears or hacks array 4", "on turns 1, 3 and 5" (the by-turns set, from the battle's start); '' for others. */
export function stagePlain(set) {
  const type = stageType(set);
  if (type === 'array') return `when the operative nears or hacks array ${arraySetNumber(set)}`;
  if (type === 'turns') return stageWhen(set) ? `on ${stageWhen(set)}` : "by its turns from the battle's start";
  return '';
}
/** The points a stage of each kind usually has on the game's own levels: [median, 'range'] (the census: a data
 * recovery's first 11 to 24, its second 8 to 18; a covert extraction's by turns 4 to 16, an array's 3 to 6). */
export const STAGE_USUAL = { first: [18, '11 to 24'], after: [12, '8 to 18'], turns: [12, '4 to 16'], array: [6, '3 to 6'], other: [6, '3 to 6'] };
const ARRAY_COLOURS = ['#fd79a8', '#74b9ff', '#ffe066', '#ff9f43'];
/** A stage's colour, as a '#rrggbb' text: a data recovery's first amber and its next red; a covert extraction's by
 * turns pale, its arrays' rose, blue, yellow and orange by their number. */
export function stageColour(set) {
  const type = stageType(set);
  if (type === 'first') return '#ffb454';
  if (type === 'after') return set?.event === 'DataRelayCaptured' ? '#c56cf0' : '#ff5a5a';
  if (type === 'turns') return '#e8eef2';
  if (type === 'array') return ARRAY_COLOURS[(arraySetNumber(set) - 1) % ARRAY_COLOURS.length];
  return '#b8c4cc';
}
const listWords = items => (items.length > 1 ? `${items.slice(0, -1).join(', ')} and ${items.at(-1)}` : `${items[0] ?? ''}`);
/** When a stage's waves come, in words. A set that runs from the start: "turns 2, 4 and 6"; one an event starts: "at
 * once and 2 turns later". `clock` (a covert extraction under Long War, F-340): its index in its system's sets switches it
 * on at the end of turn 19 - 3 * index - difficulty: 18 - 3 * index on difficulty 1, which Long War Rebalance v3 calls
 * Classic (0 Easy, 1 Classic, 2 Brutal, 3 Impossible, 4 Pain), a turn sooner each step up; its waves come every third
 * turn from there to turn 24: "from turn 6 on Classic, every 3rd turn" (EXP-126 and EXP-128 saw array 4's, wave 1, at
 * the end of turn 6 on Classic: the log's "Set Activated: 4, CurrTurn: 6, Difficulty: 1"). '' where it has no waves. */
export function stageWhen(set, { clock = false } = {}) {
  const waves = set?.waves ?? [];
  if (clock && Number.isInteger(set?.set)) return `from turn ${18 - 3 * (set.set - 1)} on Classic, every 3rd turn`;
  if (!waves.length) return '';
  const turns = [...new Set(waves.map(w => w.turn ?? 0))].sort((a, b) => a - b);
  if (set?.event == null || set.event === 'StartWaveSpawner') return `${turns.length > 1 ? 'turns' : 'turn'} ${listWords(turns)}`;
  return listWords(turns.map(t => (t === 0 ? 'at once' : t === 1 ? 'a turn later' : `${t} turns later`)));
}
/** How many units a stage's waves bring (export 56's groups' units; '' with none read): "3 units", "3 units each",
 * "3 to 4 units each". A group brings one a point at most (F-340): where the project writes the stage's lists anew
 * with `points` points, each wave's groups share them in turn (the Build's wave_lists.share, which serves a group that
 * sends an event first: the same count but where a group brings none) and each brings at most its share. */
export function stageUnits(set, points = null) {
  const counts = (set?.waves ?? []).map(w => (w.groups ?? []).reduce((n, g, j, groups) => {
    const units = Number.isInteger(g.units) ? g.units : 0;
    return n + (points === null ? units : Math.min(units, Math.floor(points / groups.length) + (j < points % groups.length ? 1 : 0)));
  }, 0));
  if (!counts.length || !counts.some(Boolean)) return '';
  const lo = Math.min(...counts), hi = Math.max(...counts), u = n => `${n} ${n === 1 ? 'unit' : 'units'}`;
  if (counts.length === 1) return u(lo);
  return lo === hi ? `${u(lo)} each` : `${lo} to ${u(hi)} each`;
}

/** A map info in words: 'abductions up to Moderate, no Hold the Line'. */
export function mapInfoWords(info) {
  const words = [];
  if (info?.alienDensity) words.push(`abductions up to ${info.alienDensity}`);
  if (info?.holdTheLine) words.push(info.holdTheLine === 'No' ? 'no Hold the Line' : 'Hold the Line allowed');
  return words.join(', ');
}
