// Projects (first-editor plan E1; the format is in research/editor-contracts.md). A project is a delta over one base
// map as exported, bound to it by the source package's SHA-256: original pieces moved or deleted, keyed by package,
// level and actor; added pieces, each a copy of a source actor's components under its own output name and pose; and
// the user's groups of pieces, with their lock and options. The viewer's server stores it (tools/viewer/projects.py). Nothing here touches the game.
import { validFlags } from './piece_flags.js';
import { clearedPartsOf } from './clear_parts.js';
import { tidyCleanup } from './exalt_cleanup.js';
import { carriedMapInfo, tidyMapInfo, validMapInfo } from './missions.js';
import { validAtmosphere } from './atmosphere_rules.js';
import { call } from './api.js';
import { validLadder } from './ladder_path.js';
import { modelProblem } from './asset_refs.js';
import { zonesProblem } from './made_materials.js';
import { paintOwner, validPaintRecords } from './surface_paint.js';

// 2: pieces' flags (overrides[].flags, added[].flags; piece flags plan); 3: effects and sounds (the effects and sounds
// plan, Part C: an override of an effect or a sound, and an added record with a `kind`); 4: the spawns plan's
// (`spawnRules`, SP8; the base map's spawn points' overrides and added records, SP6 and SP7); 5: the map's background
// sound (`backgroundSound`) and a clear that keeps the map's triggers (`clearKeepsTriggers`); 6: what Long War
// Rebalance is told of the map (`lwrMapInfo`; missions.js's MAP_INFO); 7: the diagonal cover the project marks
// (`diagonalCover`; diagonal_marks.js); 8: a building's floors as the cursor's; 9: the parts of the map the project
// cleared (`cleared`: {part: {keepOutside?}}, the clear-by-parts plan; `cleared: true` of 1 to 8 is every part); 10:
// the map's fog and colour the project changes (`atmosphere`: {fog?, postProcess?}, the members that differ from the
// map's own; atmosphere_rules.js) and its time of day (`sun`: { time, heading, timeOfDay, light, sky?, custom?,
// atmosphere? }; sun_rules.js); 11: a piece listed with its building's floor though it collides with nothing
// (`hidesWithFloor: true` on an override or an added record; F-148); 12: a prop built already broken (`state`:
// 'damaged' or 'destroyed' on an override or an added record; the broken props plan, S21); 13: Long War's patch levels
// cleared on their own (`cleared.patches`: the variant's records stream none of them; KB-39); 14: a piece sized or
// mirrored (`sizeBy`: [x, y, z], a multiplier over the actor's own scale in its own axes, negative mirrors, on an
// override or an added piece's record; the size tool plan); 15: an invisible ladder (an added record of `template`
// { kind: 'ladder', version } with `ladder` { type, height }: ladder_path.js; the invisible ladder plan); 16: a mission
// level's objects edited further (a stream override's `box` and `values`, an added record of `kind` 'radar' copying a
// level's array, a landing zone's `mission` naming the mission level whose own landing it stands for; the EXALT
// missions plan); 17: a reinforcement point added to one of an EXALT level's wave sets (an added record of `kind`
// 'dropIn' with its `stage` { system, set }; the EXALT stages plan); 18: a landing zone's `mission` a list of the mission
// levels that land at it (the Skyranger place plan, E1); 19: Long War's patch levels switched and their parts edited
// (`patches`: { level: { off?, script?, skip? } }, validPatches; an override of a level's rework area, `area`: { centre,
// radius }; the patch levels plan, Part D). 20 adds EXALT cleanup. 21 adds mapIdentity and blankBase.
// 22 adds durability to base overrides and added pieces. Default is always omitted. 23 adds a placed model of the
// user's assets (an added piece's `generated` of kind 'model', asset_refs.js modelProblem; the asset library plan, 7.1).
// 24 adds game materials named on a made piece's zones (made_materials.js zonesProblem: a free-form wall's face
// entries in `sides` and `materials`; the asset library plan, 11.1).
// 25 adds editable ground strokes beside a made piece's generated numbers.
// 26 adds an optional shared paint field on the starter ground and optional rain on New maps.
export const SCHEMA = 'xcom-map-workshop/project', SCHEMA_VERSION = 26;

// Poses as saved: game units to 1/10000, rotators in native units (65536 a turn), whole where they are within 1/1000.
export const tidyLocation = v => Number(v.toFixed(4)) + 0;
export const tidyRotator = v => { const r = Math.round(v); return Math.abs(v - r) < 1e-3 ? r + 0 : Number(v.toFixed(3)); };
// A piece's size as saved (`sizeBy`, schema 14): each axis to 1/1,000,000; none (null) where it is 1 on each axis, or
// not a size (three finite numbers, none zero to 1/1,000,000: validSize).
export const tidySize = v => Number(v.toFixed(6)) + 0;
export function sizeOrNull(v) {
  if (!validSize(v)) return null;
  const tidy = v.map(tidySize);
  return tidy.some(x => Math.abs(x - 1) > 1e-6) ? tidy : null;
}
export const targetKey = t => `${t.package}|${t.level}|${t.actor}`;
const byTarget = (a, b) => targetKey(a.target).localeCompare(targetKey(b.target));
const byActor = (a, b) => a.actor.localeCompare(b.actor);
// A group member: an original by its target ({package, level, actor}), an added piece by its output name ({added}),
// or another group by its id ({group}: groups nest; prefab plan 5.4). The key is the viewer's own name for it.
export const groupKey = id => `group|${id}`;
// (one of the project's buildings as a member: {building: id}; prefab plan 5.4a)
export const buildingKey = id => `building|${id}`;
export const memberKey = m => (typeof m?.group === 'string' ? groupKey(m.group)
  : typeof m?.building === 'string' ? buildingKey(m.building)
  : typeof m?.added === 'string' ? `added|${m.added}` : `orig|${targetKey(m)}`);

/** Groups made sound after a change (a Map id -> { id, members: Map(key -> record), ... }, changed in place): a member
 *  naming a group that is gone is dropped, and a group left with fewer than two members ends, its last member taking
 *  its place in the group it was in (or standing free). */
export function pruneGroups(groups) {
  for (let changed = true; changed;) {
    changed = false;
    for (const g of [...groups.values()]) {
      for (const [k, m] of [...g.members]) if (m.group !== undefined && (!groups.has(m.group) || m.group === g.id)) { g.members.delete(k); changed = true; }
      if (g.members.size >= 2) continue;
      const parent = [...groups.values()].find(p => p !== g && p.members.has(groupKey(g.id)));
      groups.delete(g.id); changed = true;
      if (!parent) continue;
      parent.members.delete(groupKey(g.id));
      for (const [k, m] of g.members) parent.members.set(k, m);
    }
  }
  return groups;
}
const byKey = (a, b) => memberKey(a).localeCompare(memberKey(b));
// (`prefab`: the prefab a group was placed from, { id, name, revision }: a label, for "update to the newest" later)
export const validPrefabMark = p => p && typeof p === 'object' && typeof p.id === 'string' && typeof p.name === 'string'
  && Number.isInteger(p.revision) && Object.keys(p).length === 3;
const tidyGroup = g => ({ id: g.id, locked: g.locked !== false, breakTogether: g.breakTogether === true,
                                 ...(validPrefabMark(g.prefab) ? { prefab: { id: g.prefab.id, name: g.prefab.name, revision: g.prefab.revision } } : {}),
                                 members: [...g.members].sort(byKey) });
// Two edit states are the same project content when these match (records come sorted).
export const stateKey = state => JSON.stringify([state.overrides, state.added, state.groups ?? [], state.areaLightBindings ?? [], state.stage ?? null,
                                                 state.buildings ?? [], clearedPartsOf(state), state.landingZones ?? null,
                                                 state.missions ?? null, state.spawnRules ?? null, state.picture?.sha256 ?? null,
                                                 state.backgroundSound ?? null,
                                                 state.lwrMapInfo ?? null, state.diagonalCover ?? null, state.atmosphere ?? null,
                                                 state.sun ?? null, state.skyranger ?? null, tidyPatches(state.patches), tidyCleanup(state.exaltCleanup),
                                                 identityKey(state.mapIdentity), state.loadoutArea ?? null, state.starterSurface ?? null,
                                                 ...(state.rain === true ? [true] : [])]);

// A project from a script may store the same keys in a different order.
export const identityKey = value => value ? [value.mode, value.title, value.borrowPicture, value.includeMiniMods] : null;

// Older projects can have a title embedded in mission names used by campaign saves.
export const independentIdentity = previous => previous?.title
  ? { mode: 'independent', title: previous.title } : { mode: 'independent' };
// Long War's patch levels as the project switches them (schema 19; the patch levels plan, Part D): { <level>: { off?:
// true (the level off: its records stream it no more), script?: false (its script off, Part E), skip?: [change ids]
// (changes off, Part E) } }, only the levels the project changes; projects.py valid_patches and patch_problem are the
// twins, tests/project_patches_cases.json the cases both pass. `off` stands alone in what it means (a level off takes
// everything of it: rule 5), and `script` and `skip` beside it are kept for when it is switched back on.
const LEVEL_NAME = /^[A-Za-z][A-Za-z0-9_]{0,63}$/, OP_NAME = /^[A-Za-z][A-Za-z0-9_]{0,127}$/;
export const PATCH_KEYS = ['off', 'script', 'skip'];
export const validPatchRecord = r => Boolean(r) && typeof r === 'object' && !Array.isArray(r) && Object.keys(r).length > 0
  && Object.keys(r).every(k => PATCH_KEYS.includes(k)) && (r.off === undefined || r.off === true) && (r.script === undefined || r.script === false)
  && (r.skip === undefined || (Array.isArray(r.skip) && r.skip.length > 0 && r.skip.every(s => typeof s === 'string' && OP_NAME.test(s))
                               && new Set(r.skip).size === r.skip.length));
/** Whether a project's `patches` has the shape the server takes: absent or null, or levels by name, each a record. */
export const validPatches = p => p == null || (typeof p === 'object' && !Array.isArray(p)
  && Object.entries(p).every(([name, r]) => LEVEL_NAME.test(name) && validPatchRecord(r)));
/** What a project saves of its `patches`: the levels sorted, each record's keys in PATCH_KEYS' order and its skips sorted,
 *  a malformed level's record left out (the server would refuse the save); null for nothing. */
export function tidyPatches(p) {
  if (!p || typeof p !== 'object' || Array.isArray(p)) return null;
  const out = {};
  for (const name of Object.keys(p).sort()) {
    const r = p[name];
    if (!LEVEL_NAME.test(name) || !validPatchRecord(r)) continue;
    out[name] = { ...(r.off ? { off: true } : {}), ...(r.script === false ? { script: false } : {}), ...(r.skip ? { skip: [...r.skip].sort() } : {}) };
  }
  return Object.keys(out).length ? out : null;
}
// A rework area of a Long War patch level as the project has it (schema 19): the cube the battle reworks, its centre and
// its reach (`radius`: centre ± radius on every axis; projects.py valid_area is the twin). The Build gives the level's
// volume a Location and a scale that make it so, its proportions kept (tools/bake/stream_copy.py --areas).
export const AREA_RADIUS_MAX = 65536;
export const validArea = a => Boolean(a) && typeof a === 'object' && !Array.isArray(a) && Object.keys(a).length === 2
  && finite3(a.centre) && typeof a.radius === 'number' && Number.isFinite(a.radius) && a.radius > 0 && a.radius <= AREA_RADIUS_MAX;
export const tidyArea = a => ({ centre: a.centre.map(tidyLocation), radius: Number(a.radius.toFixed(4)) + 0 });
// The project's map picture (LWR map packs plan, 4.3): null, or { sha256 }, the SHA-256 of the 512 x 256 picture the
// server keeps with the project (tools/viewer/pictures.py); the Build writes it into the map.
export const validPicture = p => Boolean(p) && typeof p === 'object' && !Array.isArray(p) && Object.keys(p).length === 1
  && typeof p.sha256 === 'string' && /^[0-9a-f]{64}$/.test(p.sha256);
// The project's spawn rules (spawns plan, SP8): null (the install's behaviour) or { dropIns: 'placed' } (Long War's
// scripted drop-ins land where placed: the Build excludes the variant from its drop-in mutator). Nothing else is read.
export const validSpawnRules = r => r && typeof r === 'object' && !Array.isArray(r) && Object.keys(r).length === 1 && r.dropIns === 'placed';
// The map's background sound (schema 5): null (the map's own), or { cue: a cue's path or null (none), volume?: a
// multiplier, 0 to 4 }, the sound bed its script starts when it loads; the compiler checks the cue against the beds the
// editor offers (tools/viewer/background_sounds.json). The server takes any { cue, volume? } (projects.py), so one of
// that shape the page can't read is carried as it is, for the compiler to leave out; any other is dropped.
export const BACKGROUND_VOLUME = [0, 4];
const soundShape = s => Boolean(s) && typeof s === 'object' && !Array.isArray(s) && 'cue' in s && Object.keys(s).every(k => k === 'cue' || k === 'volume');
export const validBackgroundSound = s => soundShape(s) && (s.cue === null || (typeof s.cue === 'string' && s.cue !== ''))
  && (s.volume === undefined || (Number.isFinite(s.volume) && s.volume >= BACKGROUND_VOLUME[0] && s.volume <= BACKGROUND_VOLUME[1]));
const tidyBackgroundSound = s => ({ cue: s.cue, ...(s.volume !== undefined ? { volume: Number(s.volume.toFixed(4)) + 0 } : {}) });
// A building the Build makes from nothing (prefab plan 5.1; building_edits.py BuildingEdits.buildings): { id, name,
// kind: 'building' | 'ufo', floors: [{ boxes: [[x0, y0, z0, x1, y1, z1]] }] }, floor 0 first, game units, unturned.
// Which pieces each floor lists is not saved: the Build works it out from where the pieces stand.
// One of the map's own buildings that the project changed (map buildings plan, section 2) has `replaces`, the map's
// building volume as a piece's target ({ package, level: 'base', actor: its path }), and its id is mapBuildingId's;
// each floor then has `volumes` beside `boxes`, as long: the floor volume (its short name) each box came from, null
// for a new box. One the project deleted is { id, replaces, deleted: true }, with no floors. A map building with no
// record is the map's, as exported.
export const BUILDING_KINDS = ['building', 'ufo'], BUILDING_FLOORS_MAX = 10;
// "Unchanged": every coordinate of a box within this of the export's box for its volume (the compiler's twin)
export const BUILDING_SAME = 0.01;
export const mapBuildingId = (level, actor) => `map:${level}.${actor.split('.').at(-1)}`;
const validBox = b => Array.isArray(b) && b.length === 6 && b.every(Number.isFinite) && [0, 1, 2].every(k => b[k + 3] - b[k] >= 1);
const validReplaces = r => r && typeof r === 'object' && typeof r.package === 'string' && typeof r.level === 'string'
  && typeof r.actor === 'string' && Object.keys(r).length === 3;
export const validBuilding = b => {
  if (!b || typeof b !== 'object' || typeof b.id !== 'string' || b.id === '' || typeof (b.name ?? '') !== 'string') return false;
  if (b.replaces !== undefined && !validReplaces(b.replaces)) return false;
  if (b.cursorFloors !== undefined && typeof b.cursorFloors !== 'boolean') return false;
  if (b.deleted !== undefined) return b.deleted === true && b.replaces !== undefined && b.floors === undefined;
  return BUILDING_KINDS.includes(b.kind ?? 'building') && Array.isArray(b.floors) && b.floors.length >= 1 && b.floors.length <= BUILDING_FLOORS_MAX
    && b.floors.every(f => f && Array.isArray(f.boxes) && f.boxes.length >= 1 && f.boxes.every(validBox)
      && (b.replaces === undefined ? f.volumes === undefined
        : Array.isArray(f.volumes) && f.volumes.length === f.boxes.length && f.volumes.every(v => v === null || (typeof v === 'string' && v !== ''))));
};
const tidyBox = x => x.map(v => Number(v.toFixed(3)) + 0);
// (a map building's boxes and volumes are sorted together, by box)
function tidyFloor(f, map) {
  if (!map) return { boxes: f.boxes.map(tidyBox) };
  const pairs = f.boxes.map((x, k) => [tidyBox(x), f.volumes[k]]).sort((a, b) => a[0].join().localeCompare(b[0].join()));
  return { boxes: pairs.map(p => p[0]), volumes: pairs.map(p => p[1]) };
}
// (`cursorFloors`, schema 8: the building's floors are the cursor's over it, the building cursor floors plan; kept on a
// building made from nothing only, and only when true)
export const tidyBuilding = b => (b.deleted ? { id: b.id, ...(b.name ? { name: b.name } : {}), replaces: { ...b.replaces }, deleted: true }
  : { id: b.id, name: b.name ?? '', kind: b.kind ?? 'building', ...(b.replaces ? { replaces: { ...b.replaces } } : {}),
      ...(b.cursorFloors === true && !b.replaces ? { cursorFloors: true } : {}),
      floors: b.floors.map(f => tidyFloor(f, Boolean(b.replaces))) });
// The map's size as the project sets it (prefab plan 5.11): { grid: [tiles along x, tiles along y] }, the map's tile
// grid made that large from its own corner, or with a third number its levels, from its own bottom (5.6b), and
// ground: false to lay no ground over the new area. Absent or null: the map's own size. New map projects and
// cleared projects can also shrink along all three axes. The corner and the bottom never move.
// (256 tiles a side since 16 November 2026; 128 before)
export const STAGE_GRID_MAX = 256, STAGE_LEVELS_MAX = 30;
// The stock blank used by prefab tests (compiler_tables.py STAGE_MAPS) still only grows until cleared.
export const STAGE_MAPS = ['CB2_MP_Blank'];
// A Look change keeps the original patch identifiable by the map maker (new_map_ground.py).
export const PATCH_ID = 'starter-ground';
export const isOriginalPlane = (data, o) => !o.added && o.layer === 'base'
  && data?.meshes?.[o.mesh]?.name === 'Level_Design_Construction_Kit.Meshes.CFloor_864';
// The landing zones the project sets (Clear map plan, section 4): the whole list, in order, written as LWR's LZArray
// lines and, for the first zones that name no mission, as the map's own landings moved in place. Each is { id,
// location: [x, y, z] (the line's StartLoc), direction: 'north' | 'east' | 'south' | 'west' (StartDir), kind:
// 'normal' | 'inside' | 'alternate' | 'noEvac' | 'default' (ESpawnLoc; no line of the install uses the last three),
// missionType?, councilType? (the mission a line is kept for, as written), alternate?: { location, direction }
// (AltSpawnLoc, AltSpawnDir), lwr?: false (no line is written for it), other?: string (a line's fields the editor does
// not know, as written) }. Absent: the base map's lines and its own landings, as they are. tools/viewer/spawns.py
// reads and writes the lines.
const LANDING_DIRECTIONS = ['north', 'east', 'south', 'west'], LANDING_KINDS = ['normal', 'inside', 'alternate', 'noEvac', 'default'];
const LANDING_KEYS = ['id', 'location', 'direction', 'kind', 'missionType', 'councilType', 'alternate', 'lwr', 'ew', 'other', 'mission', 'flight'];
// A zone's `mission` (the Skyranger place plan, E1; schema 18): the mission levels ticked as landing at it, beside its
// other marks, on a zone of kind normal or inside; a level is named by one zone at most. A zone saved before named one
// level as a string and stood for that landing alone (spawns.py MISSION_ZONE_KEYS: no line, none of the map's
// landings), which tidyLandingZone reads as the tick and neither other mark (spawns.py ticked).
const MISSION_ZONE_KEYS = ['id', 'location', 'direction', 'kind', 'lwr', 'mission'];
const TICK_KINDS = ['normal', 'inside'];
const typeName = v => v === undefined || (typeof v === 'string' && /^[A-Za-z0-9_]+$/.test(v));
const missionMark = z => z.mission === undefined
  || (typeof z.mission === 'string' && typeName(z.mission) && Object.keys(z).every(k => MISSION_ZONE_KEYS.includes(k)))
  || (Array.isArray(z.mission) && z.mission.length > 0 && new Set(z.mission).size === z.mission.length
      && z.mission.every(m => typeof m === 'string' && typeName(m)) && TICK_KINDS.includes(z.kind ?? 'normal') && z.alternate === undefined);
/** The mission levels a zone ticks (spawns.py zone_levels): [] for none. */
export const zoneLevels = z => (typeof z?.mission === 'string' ? [z.mission] : Array.isArray(z?.mission) ? [...z.mission] : []);
// `other` goes into the game's ini as written: it must stay on its line (spawns.py plain_other is the twin)
const plainOther = v => v === undefined || (typeof v === 'string' && /^[^\x00-\x08\x0a-\x1f\x7f\x85\u2028\u2029]{0,4000}$/.test(v));
// (spawns.py valid_zone is the twin: tests/zone_cases.json holds the cases both pass; a field given is one of its kind,
// null is no value of any of them)
export const validLandingZone = z => Boolean(z) && typeof z === 'object' && !Array.isArray(z) && typeof z.id === 'string' && z.id !== ''
  && Array.isArray(z.location) && z.location.length === 3 && z.location.every(Number.isFinite)
  && LANDING_DIRECTIONS.includes(z.direction) && (z.kind === undefined || LANDING_KINDS.includes(z.kind))
  && typeName(z.missionType) && typeName(z.councilType) && missionMark(z)
  && (z.alternate === undefined || (Boolean(z.alternate) && typeof z.alternate === 'object' && Object.keys(z.alternate).length === 2
    && Array.isArray(z.alternate.location) && z.alternate.location.length === 3 && z.alternate.location.every(Number.isFinite)
    && LANDING_DIRECTIONS.includes(z.alternate.direction)))
  && [undefined, false].includes(z.lwr) && [undefined, true].includes(z.ew) && plainOther(z.other)
  && (z.flight === undefined || SKYRANGER_FLIGHTS.includes(z.flight))
  && Object.keys(z).every(k => LANDING_KEYS.includes(k));
// The map's one Skyranger (schema 18; the Skyranger place plan, S1): { location?: [x, y, z], yaw?, flight?, shown? },
// every key optional: `location` and `yaw` together (the place set by hand), `flight` one of the game's eight flights,
// `shown` true keeps it on the map after the landing (spawns.py valid_skyranger is the twin: tests/skyranger_cases.json
// holds the cases both pass)
// Rope replaces the dropship intro for the map. Keep its settings so switching back restores them.
export const SKYRANGER_KEYS = ['location', 'yaw', 'flight', 'shown', 'rope'];
export const SKYRANGER_FLIGHTS = ['01', '02', '03', '04', '05', '06', '07', '08'];
export const validSkyranger = s => Boolean(s) && typeof s === 'object' && !Array.isArray(s)
  && Object.keys(s).every(k => SKYRANGER_KEYS.includes(k)) && ('location' in s) === ('yaw' in s)
  && (!('location' in s) || (Array.isArray(s.location) && s.location.length === 3 && s.location.every(v => typeof v === 'number' && Number.isFinite(v))
                             && typeof s.yaw === 'number' && Number.isFinite(s.yaw)))
  && (!('flight' in s) || SKYRANGER_FLIGHTS.includes(s.flight)) && ['shown', 'rope'].every(k => !(k in s) || typeof s[k] === 'boolean');
// (a record that says nothing is none: hidden after the landing, beside zone 1, the map's own flight)
export const tidySkyranger = s => {
  const out = { ...(s.location ? { location: s.location.map(tidyLocation), yaw: tidyLocation(s.yaw) } : {}),
                ...(s.flight ? { flight: s.flight } : {}), ...(s.shown === true ? { shown: true } : {}),
                ...(s.rope === true ? { rope: true } : {}) };
  return Object.keys(out).length ? out : null;
};
// a zone saved before schema 18 (`mission` one level's name) of a kind a tick can't have: the tick kind that lays its
// landing out the same (spawns.py LEGACY_TICK_KIND and ticked are the twins; tests/zone_cases.json `legacy`)
const LEGACY_TICK_KIND = { inside: 'inside', alternate: 'inside', noEvac: 'inside' };
export const tidyLandingZone = z => ({ id: z.id, location: z.location.map(tidyLocation), direction: z.direction,
  kind: typeof z.mission === 'string' ? LEGACY_TICK_KIND[z.kind] ?? 'normal' : z.kind ?? 'normal',
  ...(z.missionType ? { missionType: z.missionType } : {}), ...(z.councilType ? { councilType: z.councilType } : {}),
  ...(z.alternate ? { alternate: { location: z.alternate.location.map(tidyLocation), direction: z.alternate.direction } } : {}),
  ...(z.lwr === false || typeof z.mission === 'string' ? { lwr: false } : {}),
  ...(z.ew === true ? { ew: true } : {}), ...(z.other ? { other: z.other } : {}), ...(z.mission ? { mission: zoneLevels(z) } : {}),
  ...(z.flight ? { flight: z.flight } : {}) });
// The most a project's grid may be on each axis, given the map's own grid [nx, ny, nz]: 256 tiles across and deep and
// 30 levels, or the map's own where that is more, so a map is never past the limit at its own size (compiler.py
// stage_max is the twin; while the limit was 128, TempleShip, 203 tiles deep, snapped back: T-41)
export const stageMax = (own = null) => [STAGE_GRID_MAX, STAGE_GRID_MAX, STAGE_LEVELS_MAX].map((v, k) => Math.max(v, own?.[k] ?? 0));
// A New map project keeps its source recipe even after a resize. The stock blank has no recipe.
export const stageMin = (own, cleared, blankBase) => cleared || blankBase ? [1, 1, 1] : [...own];
// Advisory only. The compiler and New map use mission_edits.startup_advice (startup_grid_cases.json).
export function startupAdvice([x, y, z]) {
  if (z >= 21 || x * y * z >= 144480) return `${x} × ${y} × ${z} may need too much memory. Large grids can crash before the first turn in LWR. Remove unused levels, leave room above the highest roof and play a Quick Build.`;
  return null;
}
// A stage's shape, whatever its size
const stageShape = s => typeof s === 'object' && s !== null && !Array.isArray(s) && Array.isArray(s.grid) && [2, 3].includes(s.grid.length)
  && s.grid.every(v => Number.isInteger(v) && v >= 1) && [undefined, true, false].includes(s.ground)
  && [undefined, true, false].includes(s.lines) && [undefined, true, false].includes(s.hideGround)
  && Object.keys(s).every(k => ['grid', 'ground', 'lines', 'hideGround'].includes(k));
// A stage the map whose own grid is `own` can take in size (without `own`, the plain limits)
export const validStage = (s, own = null) => s == null || (stageShape(s) && s.grid.every((v, k) => v <= stageMax(own)[k]));
export const tidyStage = s => (s ? { grid: [...s.grid], ...(s.ground === false ? { ground: false } : {}),
                                     ...(s.lines === true ? { lines: true } : {}),
                                     ...(s.hideGround === true ? { hideGround: true } : {}) } : null);
// Area lights bound to their glowing pieces (editor lights plan 3.5), sorted by the area light; malformed ones last.
const byBinding = (a, b) => String(validBinding(a) ? targetKey(a.target) : '~').localeCompare(String(validBinding(b) ? targetKey(b.target) : '~'));
export function sortState(state) {
  return { overrides: [...state.overrides].sort(byTarget), added: [...state.added].sort(byActor),
           // Malformed groups are carried as they are.
           groups: (state.groups ?? []).map(g => (validGroup(g) ? tidyGroup(g) : g)).sort((a, b) => String(a?.id).localeCompare(String(b?.id))),
           areaLightBindings: [...(state.areaLightBindings ?? [])].sort(byBinding),
           // the size was checked against the map when the stage was set (map_grid.js setStage): only its shape here, so a
           // map past the plain limits at its own size keeps its larger grid
           stage: state.stage != null && stageShape(state.stage) ? tidyStage(state.stage) : null,
           // Malformed buildings are carried as they are.
           buildings: (state.buildings ?? []).map(b => (validBuilding(b) ? tidyBuilding(b) : b)).sort((a, b) => String(a?.id).localeCompare(String(b?.id))),
           // the parts the project cleared (schema 9; clear_parts.js): { part: { keepOutside? } } or null, the Build
           // taking out of each what the editor never showed; schema 1 to 8's `cleared: true` with its ticks reads as
           // every part
           cleared: clearedPartsOf(state),
           // the landing zones keep their order (it says which are the map's own); a malformed one is carried in place
           landingZones: Array.isArray(state.landingZones) ? state.landingZones.map(z => (validLandingZone(z) ? tidyLandingZone(z) : z)) : null,
           // the missions the variant serves (mission types plan, D1): null, every mission of the base map
           missions: Array.isArray(state.missions) ? state.missions.map(e => ({ ...e })) : null,
           // the spawn rules (SP8): a malformed one is carried as it is, for the compiler to refuse
           spawnRules: validSpawnRules(state.spawnRules) ? { dropIns: 'placed' } : (state.spawnRules ?? null),
           // the background sound (schema 5): one the page can't read is carried as it is when the server takes it
           backgroundSound: validBackgroundSound(state.backgroundSound) ? tidyBackgroundSound(state.backgroundSound)
             : soundShape(state.backgroundSound) ? { ...state.backgroundSound } : null,
           // what Long War Rebalance is told of the map (schema 6): one the page can't read is carried as it is when
           // the server takes it, for the compiler to leave out; an empty one says nothing
           lwrMapInfo: validMapInfo(state.lwrMapInfo) ? tidyMapInfo(state.lwrMapInfo)
             : carriedMapInfo(state.lwrMapInfo) && Object.keys(state.lwrMapInfo).length ? { ...state.lwrMapInfo } : null,
           // the map's fog and colour (schema 10): the window keeps it tidied (atmosphere_rules.js tidyAtmosphere); one the
           // page can't read is carried as it is, for the compiler to leave out; an empty one says nothing
           atmosphere: state.atmosphere && typeof state.atmosphere === 'object' && Object.keys(state.atmosphere).length
             ? (validAtmosphere(state.atmosphere) ? JSON.parse(JSON.stringify(state.atmosphere)) : { ...state.atmosphere }) : null,
           // the map's time of day (schema 10): the window keeps it tidied (sun_rules.js tidySun); one of another shape is
           // carried as it is, for the compiler to leave out; an empty one says nothing
           sun: state.sun && typeof state.sun === 'object' && Object.keys(state.sun).length ? JSON.parse(JSON.stringify(state.sun)) : null,
           // the map's one Skyranger (schema 18): one the page can't read is carried as it is, for the compiler to leave out
           skyranger: validSkyranger(state.skyranger) ? tidySkyranger(state.skyranger)
             : state.skyranger && typeof state.skyranger === 'object' && !Array.isArray(state.skyranger) ? { ...state.skyranger } : null,
           // the diagonal cover the project marks (schema 7): diagonal_marks.js savedDiagonal made it, its marks and places
           // in order; a record the page can't read is carried in it as saved, for the compiler to leave out
           diagonalCover: diagonalShape(state.diagonalCover) ? { marks: state.diagonalCover.marks ?? [], removed: state.diagonalCover.removed ?? [] } : null,
           // Long War's patch levels switched (schema 19): a level's record the server would refuse is left out
           patches: tidyPatches(state.patches), exaltCleanup: tidyCleanup(state.exaltCleanup),
           mapIdentity: state.mapIdentity ? { ...state.mapIdentity } : null,
           loadoutArea: state.loadoutArea ?? null,
           ...(state.starterSurface ? { starterSurface: state.starterSurface } : {}),
           ...(state.rain === true ? { rain: true } : {}),
           // the map picture: a malformed one is dropped (the server would refuse the save)
           picture: validPicture(state.picture) ? { sha256: state.picture.sha256 } : null };
}

// The diagonal cover a project marks (schema 7): { marks: [records], removed: [places] }, the frame the server takes
// (projects.py); diagonal_marks.js reads the records. Anything else is dropped (the server would refuse the save).
const diagonalShape = d => Boolean(d) && typeof d === 'object' && !Array.isArray(d) && Object.keys(d).every(k => ['marks', 'removed'].includes(k))
  && (d.marks === undefined || (Array.isArray(d.marks) && d.marks.every(m => m && typeof m === 'object' && !Array.isArray(m))))
  && (d.removed === undefined || Array.isArray(d.removed)) && Boolean(d.marks?.length || d.removed?.length);
// A record the browser can apply: a known shape with finite numbers (the server checks only the document's frame).
const finite3 = v => Array.isArray(v) && v.length === 3 && v.every(Number.isFinite);
const isTarget = t => t && typeof t.package === 'string' && typeof t.level === 'string' && typeof t.actor === 'string';
// A light's values (editor lights plan 9.1), as an override or added light carries them: an object of known keys.
const LIGHT_KEYS = ['color', 'brightness', 'radius', 'falloffExponent', 'innerConeAngle', 'outerConeAngle', 'enabled'];
const validLight = v => v === undefined || (v && typeof v === 'object' && !Array.isArray(v) && Object.keys(v).every(k => LIGHT_KEYS.includes(k))
  && Object.entries(v).every(([k, x]) => (k === 'color' ? Array.isArray(x) && x.length === 3 && x.every(Number.isInteger)
                                          : k === 'enabled' ? typeof x === 'boolean' : Number.isFinite(x))));
// An effect's or a sound's values (effects and sounds plan, Part C): `effect` {scale?, startsOn?, parameters?, follow?}
// or `sound` {radiusMin?, radiusMax?, volume?, pitch?, startsOn?}, known keys only. `follow` ('none': it stays where
// it is when the piece that carries it moves; 'auto': it follows) is stage FX3's; the others are carried as saved.
const EFFECT_VALUE_KEYS = { effect: ['scale', 'startsOn', 'parameters', 'follow'], sound: ['radiusMin', 'radiusMax', 'volume', 'pitch', 'startsOn'] };
const validEffectValues = (v, kind) => v === undefined || (v && typeof v === 'object' && !Array.isArray(v)
  && Object.keys(v).every(k => EFFECT_VALUE_KEYS[kind].includes(k)) && (v.follow === undefined || ['none', 'auto'].includes(v.follow)));
// A base spawn point's values (the editor spawns plan, SP6): `spawn` {commander?, secondary?, use?} of a pod or
// {difficulty?, destroyedOnTurn?, spawnGroup?} of a Meld point, each a boolean, a string or a whole number; which kind's
// keys a point takes is the compiler's to check.
const validSpawnValues = v => v === undefined || (v && typeof v === 'object' && !Array.isArray(v)
  && Object.values(v).every(x => typeof x === 'boolean' || typeof x === 'string' || Number.isInteger(x)));
// (a no-spawn volume's box, [x0, y0, z0, x1, y1, z1]: each far side past the near one, as spawns_view.js validBox and
// spawn_edits.py SpawnEdits.spawn_box have it, not a building box's at least 1 unit; review finding 34)
const validSpawnBox = b => Array.isArray(b) && b.length === 6 && b.every(Number.isFinite) && b[3] > b[0] && b[4] > b[1] && b[5] > b[2];
// (flags: a piece's flags, piece_flags.js validFlags; an override may be flags alone, with no pose: the piece where the
// map has it; an effect's may be its values alone, and a spawn point's too; a no-spawn volume's is its box, its values
// or both, never a pose)
// (blasts: one of the map's fracturing pieces broken, custom geometry editing plan E6: [{ at, radius }] in its mesh's
// frame; an override may be blasts alone, or with flags, the piece where the map has it; the compiler checks the
// numbers, tools/bake/made_blasts.py; `breaksFurther: true` with them lets a roof or floor the game keeps whole break
// further in battle, F-139)
const validBlasts = b => Array.isArray(b) && b.length > 0
  && b.every(x => x && typeof x === 'object' && finite3(x.at) && Number.isFinite(x.radius) && Object.keys(x).length === 2);
// (state: one of the map's props built already broken, the broken props plan: 'damaged' or 'destroyed', alone or with
// flags or a pose; the compiler checks the piece has that look)
export const PROP_STATES = ['damaged', 'destroyed'];
export const validDurability = value => value === 'indestructible' || (Number.isInteger(value) && value > 0 && value <= 2147483647);
// (a placed model takes one by its shape: whether its asset breaks is the compiler's to say, with a warning on one that
// stays whole; tests/model_durability_cases.json holds the page, the prefabs' and the projects' checks to one rule)
const validDurabilityOf = r => r.durability === undefined || (validDurability(r.durability)
  && ['light', 'effect', 'sound', 'spawn', 'box', 'deleted', 'kind', 'template', 'cover', 'ladder'].every(k => r[k] === undefined)
  && (r.generated === undefined || ['fracWall', 'fracSlab', 'model'].includes(r.generated?.kind)));
const validState = (r, others) => r.state === undefined || (PROP_STATES.includes(r.state) && others.every(k => r[k] === undefined));
// (sizeBy: a piece sized or mirrored, the size tool plan: [x, y, z] over the actor's own scale in its own axes, none
// zero, a negative one mirroring; on one of the map's pieces, alone or with a pose, flags, blasts or a state, and on a
// copy of a piece, never with a light, effect, sound, spawn point, box, cover block or made numbers)
// (none zero at the precision it is saved to, tidySize: compiler_tables.py valid_size agrees)
export const validSize = v => finite3(v) && v.every(x => tidySize(x) !== 0);
const validSizeOf = (r, others) => r.sizeBy === undefined || (validSize(r.sizeBy) && others.every(k => r[k] === undefined));
// (a mission level's object may be given its values alone, its place as the level has it: a hold area's turns, an
// array's number; stream_records.js streamEntryOf reads each key, and carries what it can't take)
const validLevelValues = v => Boolean(v) && typeof v === 'object' && !Array.isArray(v) && Object.keys(v).length > 0;
// (area: a Long War patch level's rework area as the project has it, schema 19: alone with its target in a stream, never
// with a pose, a delete or values; validArea)
const AREA_ALONE = ['target', 'area'];
export const validOverride = r => r?.surfacePaint === undefined && (r?.area !== undefined
  ? isTarget(r.target) && r.target.level === 'stream' && validArea(r.area) && Object.keys(r).every(k => AREA_ALONE.includes(k))
  : validPieceOverride(r));
const validPieceOverride = r => isTarget(r?.target) && validLight(r.light) && (r.flags === undefined || validFlags(r.flags))
  && validDurabilityOf(r) && (r.durability === undefined || r.target.level === 'base')
  && validState(r, ['light', 'effect', 'sound', 'spawn', 'box', 'blasts'])
  && validSizeOf(r, ['light', 'effect', 'sound', 'spawn', 'box', 'deleted'])
  && (r.hidesWithFloor === undefined || (r.hidesWithFloor === true && r.light === undefined && r.effect === undefined
      && r.sound === undefined && r.spawn === undefined && r.box === undefined))
  && (r.breaksFurther === undefined || (r.breaksFurther === true && r.blasts !== undefined))
  && (r.blasts === undefined || (validBlasts(r.blasts) && r.light === undefined && r.effect === undefined && r.sound === undefined
      && r.spawn === undefined && r.box === undefined))
  && validEffectValues(r.effect, 'effect') && validEffectValues(r.sound, 'sound') && !(r.effect && r.sound) && r.flare === undefined
  && validSpawnValues(r.spawn) && !(r.spawn !== undefined && (r.effect !== undefined || r.sound !== undefined || r.light !== undefined || r.flags !== undefined))
  && (r.box === undefined || (validSpawnBox(r.box) && r.location === undefined && r.rotation === undefined && r.light === undefined
      && r.flags === undefined && r.effect === undefined && r.sound === undefined))
  && (r.deleted === true || (finite3(r.location) && finite3(r.rotation))
      || ((r.flags !== undefined || r.blasts !== undefined || r.hidesWithFloor !== undefined || r.state !== undefined || r.sizeBy !== undefined || r.durability !== undefined)
          && r.location === undefined && r.rotation === undefined && r.light === undefined)
      || ((r.effect !== undefined || r.sound !== undefined) && r.location === undefined && r.rotation === undefined
          && r.light === undefined && r.flags === undefined)
      || (r.spawn !== undefined && r.location === undefined && r.rotation === undefined)
      || r.box !== undefined
      || (r.target.level === 'stream' && validLevelValues(r.values) && r.location === undefined && r.rotation === undefined
          && r.light === undefined && r.flags === undefined && r.effect === undefined && r.sound === undefined && r.spawn === undefined));
// An added actor: a copy of a source actor's components (`from`, `components`), a light made from a built-in recipe
// (`template`: { kind, version }, editor lights plan 3.5), or a cover block or invisible floor (`template` { kind: 'cover',
// version } and `cover` { type, size, heights } in units, an invisible floor's { type, size }, an older record's
// { width, length, type, height } in whole tiles, or a first record's { width, length, height: 'high' | 'low' }:
// tools/viewer/web/cover.js), or an invisible ladder (`template` { kind: 'ladder', version } and `ladder` { type,
// height }: ladder_path.js), never two of them.
const validRecipe = t => t && typeof t.kind === 'string' && Number.isInteger(t.version) && Object.keys(t).length === 2;
const finiteList = (v, n) => Array.isArray(v) && v.length === n && v.every(Number.isFinite);
const validCover = c => c && typeof c === 'object' && (Object.hasOwn(c, 'size')
  ? typeof c.type === 'string' && finiteList(c.size, 2)
    && (Object.keys(c).length === 2 || (Object.keys(c).length === 3 && finiteList(c.heights, 2)))
  : Number.isInteger(c.width) && Number.isInteger(c.length)
    && (Object.keys(c).length === 4 ? typeof c.type === 'string' && Number.isInteger(c.height)
      : Object.keys(c).length === 3 && typeof c.height === 'string'));
// An added effect, sound or lens flare (effects and sounds plan, Part C): `kind` and the original it copies (`from`),
// with its own values object at most, and nothing a piece's copy has. A lens flare has no values object (stage FX6b:
// its template and colour stay as the map has them).
export const EFFECT_KINDS = ['effect', 'sound', 'flare'];
const validAddedEffect = e => EFFECT_KINDS.includes(e.kind) && isTarget(e.from) && ['components', 'template', 'light', 'cover', 'flags',
  'prefab', 'partner', 'tinted'].every(k => e[k] === undefined) && validEffectValues(e.effect, 'effect') && validEffectValues(e.sound, 'sound')
  && (e.kind === 'effect' || e.effect === undefined) && (e.kind === 'sound' || e.sound === undefined) && e.flare === undefined;
// A copy of one of the map's pods or Meld points (the editor spawns plan, SP7): `kind` pod or meld, `from` its template,
// its own `spawn` values, nothing of a piece's.
const validAddedSpawn = e => ['pod', 'meld'].includes(e.kind) && isTarget(e.from) && validSpawnValues(e.spawn)
  && Object.keys(e).every(k => ['id', 'kind', 'actor', 'from', 'location', 'rotation', 'spawn'].includes(k));
// A no-spawn volume the project adds: a copy of the map's (`from`) or a new one (no `from`), placed by its box alone.
const validAddedVolume = e => e.kind === 'noSpawn' && (e.from === undefined || isTarget(e.from)) && validSpawnBox(e.box) && validSpawnValues(e.spawn)
  && Object.keys(e).every(k => ['id', 'kind', 'actor', 'from', 'box', 'spawn'].includes(k));
// An array or a reinforcement point added to a mission level (the EXALT missions plan, F1; the EXALT stages plan, A2):
// kind radar, or dropIn with the wave set it serves (`stage` {system, set}), a copy of one of the level's own (`from`,
// level "stream"), with an array's number (`values`) at most; stream_records.js addedArrayEntryOf and addedPointEntryOf
// read it further, and what they can't take is carried.
const validWaveStage = s => Boolean(s) && typeof s.system === 'string' && Number.isInteger(s.set) && Object.keys(s).length === 2;
const validAddedStream = e => isTarget(e.from) && e.from.level === 'stream'
  && (e.kind === 'radar' ? e.stage === undefined : validWaveStage(e.stage))
  && (e.values === undefined || validLevelValues(e.values))
  && Object.keys(e).every(k => ['id', 'actor', 'kind', 'from', 'location', 'rotation', 'values', 'stage'].includes(k));
export const validAdded = e => typeof e?.id === 'string' && typeof e.actor === 'string'
  && paintOwner(e) && validPaintRecords([e])
  && validDurabilityOf(e)
  && (e.kind === 'noSpawn' ? validAddedVolume(e) : finite3(e.location) && finite3(e.rotation)
  && (['pod', 'meld'].includes(e.kind) ? validAddedSpawn(e) : ['radar', 'dropIn'].includes(e.kind) ? validAddedStream(e)
    : e.kind !== undefined ? validAddedEffect(e) : e.effect === undefined && e.sound === undefined
  && validLight(e.light) && (e.flags === undefined || (e.template === undefined && validFlags(e.flags)))
  && (e.hidesWithFloor === undefined || (e.hidesWithFloor === true && e.template === undefined && e.cover === undefined))
  && (e.ladder === undefined || e.template?.kind === 'ladder')
  && (e.blasts === undefined || (e.template === undefined && e.generated === undefined && validBlasts(e.blasts)))
  && (e.breaksFurther === undefined || (e.breaksFurther === true && e.blasts !== undefined))
  // (a placed model built broken, stage B3: 'destroyed' alone, its asset's wreck or nothing; whether its asset breaks is
  // the compiler's to say)
  && (e.generated?.kind === 'model' ? (e.state === undefined || e.state === 'destroyed')
    : validState(e, ['template', 'cover', 'ladder', 'generated', 'blasts', 'light']))
  && validSizeOf(e, ['template', 'cover', 'ladder', 'generated', 'light'])
  // (a placed model of the user's assets, schema 23: the one check every side asks, asset_refs.js modelProblem; a
  // record it refuses is carried as any malformed one)
  && (e.generated?.kind !== 'model' || modelProblem(e.generated) === null)
  // (game materials named on a made piece's zones, schema 24: made_materials.js zonesProblem, the compiler's rule)
  && (e.generated === undefined || zonesProblem(e.generated) === null)
  && (e.template === undefined
    ? isTarget(e.from) && Array.isArray(e.components) && e.components.length > 0 && e.components.every(c => typeof c === 'string')
      && e.cover === undefined
    : e.template?.kind === 'cover'
      ? validRecipe(e.template) && validCover(e.cover) && e.from === undefined && e.components === undefined && e.light === undefined
    : e.template?.kind === 'ladder'
      ? validRecipe(e.template) && validLadder(e.ladder) && e.from === undefined && e.components === undefined && e.light === undefined
        && e.cover === undefined && e.prefab === undefined && e.partner === undefined && e.tinted === undefined
      : validRecipe(e.template) && e.from === undefined && e.components === undefined && e.light !== undefined && e.cover === undefined)));
// An area light's glowing piece as the project sets it: { target, owner: { target, component } } or owner null (kept
// fixed).
export const validBinding = b => isTarget(b?.target) && (b.owner === null
  || (b.owner && isTarget(b.owner.target) && typeof b.owner.component === 'string'));
const validMember = m => (typeof m?.added === 'string' && Object.keys(m).length === 1)
  || (typeof m?.group === 'string' && Object.keys(m).length === 1)
  || (typeof m?.building === 'string' && Object.keys(m).length === 1) || isTarget(m);
export const validGroup = g => typeof g?.id === 'string' && Array.isArray(g.members) && g.members.length >= 2
  && g.members.every(validMember) && new Set(g.members.map(memberKey)).size === g.members.length
  && [undefined, true, false].includes(g.locked) && [undefined, true, false].includes(g.breakTogether);

export const uuid = () => globalThis.crypto?.randomUUID?.()
  ?? '10000000-1000-4000-8000-100000000000'.replace(/[018]/g, c => (c ^ Math.random() * 16 >> c / 4).toString(16));
// Output names (output names plan): the map's package name and its edit patch's, { shipAs, patch }. The server gives a
// new project's (api.names: its project name as one word, at most 24 characters, numbered when taken; the Save dialog
// shows it) and keeps them fixed once the project is saved (tools/viewer/outputnames.py, projects.py). Projects saved
// before 16 November 2026 keep the names they have (the base map's, the project's and a piece of the id).
/** The base map a project binds to: the scene's map as exported. */
export const sourceOf = (mapId, data) => ({ map: mapId, package: data.source.file.split(/[\\/]/).at(-1),
                                            sha256: data.source.sha256, exporterVersion: data.exporterVersion });
/** A new project's document, bound to the scene's base map, with the output names the Save dialog showed. */
export function newDocument(name, mapId, data, output) {
  const id = uuid();
  return {
    schema: SCHEMA, schemaVersion: SCHEMA_VERSION, id, name, mode: 'edit',
    source: sourceOf(mapId, data),
    output: { shipAs: output.shipAs, patch: output.patch },
    overrides: [], added: [], groups: [], areaLightBindings: [],
  };
}

const at = id => `/projects/${encodeURIComponent(id)}`;
/** A draft's DELETE query: its owner (blank: the draft kept before drafts had owners) and, for one shown, its time. */
export const draftQuery = (owner, savedAt = null) => new URLSearchParams({ owner: owner ?? '', ...(savedAt ? { savedAt } : {}) }).toString();
export const api = {
  list: () => call('GET', '/projects.json'),
  // the map name saving under `name` gives: a new project's ({ fresh: true, output, reason }), or with `target` (a
  // project's id: the open one, or one replaced) that project's fixed one ({ fresh: false, output, conflicts })
  names: (name, map, target = null, folder) => call('POST', '/projects/output-names', { name, map, target, folder }),
  load: id => call('GET', `${at(id)}/project.json`),
  identity: (document, provisional = false, includeLoadoutAreas = false) =>
    call('POST', '/projects/map-identity', { document, provisional, includeLoadoutAreas }),
  newMap: request => call('POST', '/projects/new-map', request),
  // extra: { owner } (the page session saving: its draft for recovery goes), { pictureFrom } (Save as: the project
  // whose kept map picture the document names, copied with the save)
  save: (id, document, expectedRevision, extra = {}) => call('PUT', `${at(id)}/project.json`, { expectedRevision, document, ...extra }),
  // Drafts for recovery (review finding 3), one per page session (`owner`, the id a page makes when it loads):
  // recovery() is the newest ({ owner, savedAt, baseRevision, others, ... }) or null; keepRecovery(id, { owner, ... })
  // answers { revision, stale }; dropRecovery deletes that owner's draft alone (null: one kept before drafts had
  // owners), and with savedAt only while it is still that one.
  recovery: id => call('GET', `${at(id)}/recovery.json`),
  keepRecovery: (id, state) => call('PUT', `${at(id)}/recovery.json`, state),
  dropRecovery: (id, owner, savedAt = null) => call('DELETE', `${at(id)}/recovery.json?${draftQuery(owner, savedAt)}`),
  // Build (tools/viewer/builds.py): the saved project into a variant package; build.json follows it. quick: the
  // edit made in the map without baking its lighting.
  build: (id, quick = false, packageOptions) => call('POST', `${at(id)}/build`, { ...(quick ? { quick: true } : {}), ...(packageOptions ? { packageOptions } : {}) }),
  buildStatus: id => call('GET', `${at(id)}/build.json`),
  // the last package's own light, a baked Build's (tools/viewer/build_light.py: exported into the cache when first
  // asked for): { buildId, builtAt, map, actors, project, pieces, textures, base }
  buildLight: id => call('GET', `${at(id)}/build-light.json`),
  // attempt: only that launch (a page that saw an older build stops no newer one)
  cancelBuild: (id, attempt = null) => call('POST', `${at(id)}/build-cancel`, attempt ? { attempt } : {}),
  // a folder or file of the builds folder shown in Windows Explorer (a folder opened, a file selected)
  reveal: path => call('POST', '/builds/reveal', { path }),
};
