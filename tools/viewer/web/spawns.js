// Landing zones in the page (private/plans/done/clear-map-plan.md, section 4): where a zone puts the landing's
// actors, by the offsets of LWR's landing-zone mutator (XComLZMutator), and the project's starting list made from the
// map's own landings and the install's lines. tools/viewer/spawns.py has the same rules for the compiler and the
// Build; game units, x and y across, z up.
import { LEVEL, QUARTER, TILE } from './constants.js';

export const DIRECTIONS = ['north', 'east', 'south', 'west'];
export const GROUND = 64, INSIDE_BACK = 288;
export const OFFSETS = { playerStart: [8, 189, 16], volume: [0, -47, 32], frame: [0, 0, -64], point: [-240, 432, -64] };
export const SOLDIERS = [[192, 384, -16], [0, 480, -16], [192, 192, -16], [0, 288, -16], [-192, 384, -16], [-192, 192, -16]];
export const EVAC_SIZE = [480, 288, 192];
// zones whose soldier points stand this close to a landing's are one place (F-99: 41 of the install's landings)
const SAME_PLACE = 4;

export const yawOf = direction => DIRECTIONS.indexOf(direction) * QUARTER;
/** A vector [x, y, z] turned by a yaw in rotation units (v >> Rotator(0, yaw, 0)); exact for quarter turns. */
export function turn(v, yaw) {
  let c, s;
  if (yaw % QUARTER === 0) [c, s] = [[1, 0], [0, 1], [-1, 0], [0, -1]][(((yaw / QUARTER) % 4) + 4) % 4];
  else { const a = yaw * Math.PI / 32768; c = Math.cos(a); s = Math.sin(a); }
  return [v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]];
}
/** Where the zone puts each landing actor: { frame, volume, playerStart, point: { location, yaw }, soldiers: [{
 *  location, yaw }] * 6 } (spawns.py place). */
export function place(zone) {
  const start = zone.location.map(Number), yaw = yawOf(zone.direction), out = {};
  for (const [name, d] of Object.entries(OFFSETS)) { const o = turn(d, yaw); out[name] = { location: start.map((v, k) => v + o[k]), yaw }; }
  const kind = zone.kind ?? 'normal';
  let base = start, baseYaw = yaw;
  if (kind === 'alternate' && zone.alternate) { base = zone.alternate.location.map(Number); baseYaw = yawOf(zone.alternate.direction); }
  const back = ['inside', 'alternate', 'noEvac'].includes(kind) ? INSIDE_BACK : 0, face = (baseYaw + QUARTER) % 65536;
  out.soldiers = SOLDIERS.map(d => { const o = turn([d[0], d[1] - back, d[2]], baseYaw); return { location: base.map((v, k) => v + o[k]), yaw: face }; });
  return out;
}
export const groundOf = zone => Number(zone.location[2]) - GROUND;
/** A zone's height after the gizmo moves it `dy` up on a grid whose box starts at `bottom` (null without a grid): its
 *  own height moved by dy, so a zone keeps the ground the map or LWR's line gives it (the police station's floors and
 *  lines stand 48 over its grid's first level); only a zone saved under the grid (the tutorial's, fitted before
 *  fitZone put a fitted ground on the grid: 16 under it) comes onto the grid's nearest level with its first move. A
 *  zone moved under the grid stays there (the compiler warns: landing-outside). */
export function draggedHeight(z, dy, bottom = null) {
  const moved = Number(z) + dy;
  if (bottom === null || bottom === undefined || Number(z) - GROUND >= bottom - 1) return moved;
  return Math.round(bottom + Math.round((moved - GROUND - bottom) / LEVEL) * LEVEL) + GROUND;
}
/** Where a zone placed at (x, y) stands across, by the snap setting: under tile snap a unit off a tile corner of the
 *  grid whose box starts at `origin`, as LWR's lines stand (the Bar's first: 719, -1681); under fine snap on steps of
 *  24; with snap off where it was put. */
export function placedZone(x, y, origin, snap) {
  if (snap === 'tile') return [0, 1].map(k => origin[k] + Math.round(([x, y][k] - origin[k]) / TILE) * TILE - 1);
  if (snap === 'fine') return [Math.round(x / 24) * 24, Math.round(y / 24) * 24];
  return [x, y];
}
/** The evac zone's box [x0, y0, z0, x1, y1, z1], about the volume's place, turned by the zone. */
export function evacBox(zone) {
  const { location: [x, y, z], yaw } = place(zone).volume;
  let [hx, hy] = [EVAC_SIZE[0] / 2, EVAC_SIZE[1] / 2];
  if ((yaw / QUARTER) % 2) [hx, hy] = [hy, hx];
  return [x - hx, y - hy, z - EVAC_SIZE[2] / 2, x + hx, y + hy, z + EVAC_SIZE[2] / 2];
}
/** The zone whose frame stands at `location`, turned by `yaw`. */
export const zoneOfFrame = (location, yaw) => ({ location: [location[0], location[1], location[2] + GROUND],
  direction: DIRECTIONS[(((Math.round(yaw / QUARTER)) % 4) + 4) % 4], kind: 'normal' });
/** The zone that best fits a landing with no drop zone frame (spawns.py fit_zone, the twin): the direction whose
 *  soldier offsets leave the least worst distance across from the points' mean place (ties to the first), the place
 *  whole units (halves up), its ground the lowest of each point's height less 48 and the PointInSpace's height.
 *  null without soldier points. */
export function fitZone(actors, bottom = null) {
  const by = Object.fromEntries((actors ?? []).map(a => [a.role, a]));
  const ns = [1, 2, 3, 4, 5, 6].filter(n => by[`soldier${n}`]);
  if (!ns.length) return null;
  const points = ns.map(n => by[`soldier${n}`].location), offsets = ns.map(n => SOLDIERS[n - 1]);
  let best = null;
  for (const direction of DIRECTIONS) {
    const yaw = yawOf(direction), offs = offsets.map(d => turn(d, yaw));
    const start = [0, 1].map(k => { let sum = 0; points.forEach((p, i) => { sum += p[k] - offs[i][k]; }); return sum / points.length; });
    let worst = 0;
    points.forEach((p, i) => { for (const k of [0, 1]) worst = Math.max(worst, Math.abs(p[k] - start[k] - offs[i][k])); });
    if (!best || worst < best.worst) best = { worst, direction, start };
  }
  const lows = [...points.map(p => p[2] - (GROUND - 16)), ...(by.point ? [by.point.location[2]] : [])];
  let ground = Math.min(...lows);
  // on the grid: down to the start of its level, where LWR's lines put a zone's ground (spawns.py fit_zone)
  if (bottom !== null && bottom !== undefined) ground = bottom + Math.floor((ground - bottom + 2) / 64) * 64;
  return { location: [Math.floor(best.start[0] + 0.5), Math.floor(best.start[1] + 0.5), Math.floor(ground + 0.5) + GROUND],
           direction: best.direction, kind: 'normal' };
}
/** Whether a zone stands where the map's own landing `own` has it (the same direction, the place within half a unit). */
const atOwnPlace = (zone, own) => Boolean(own) && zone.direction === own.zone.direction
  && [0, 1, 2].every(k => Math.abs(Number(zone.location[k]) - Number(own.zone.location[k])) < 0.5);
/** Whether a zone leaves the map's own landing `own` where the map has it, as the Build reckons it
 *  (tools/bake/native_spawns.py unmoved): the same direction as the landing's own zone, and the frame and the six
 *  soldier points laid out within SAME_PLACE units of where that zone lays them; a landing with no frame, its fitted
 *  zone within half a unit (atOwnPlace). The map's own soldier points are not compared: on many maps they stand off
 *  the mutator's layout (the police station's on raised ground; KB-13, T-51). (The install's line a landing is joined
 *  with can stand a unit off its frame: the Bar's, 719 against 719.9998.) */
export function landingUnmoved(zone, own) {
  if (!own) return false;
  if (own.fitted) return atOwnPlace(zone, own);
  if (zone.direction !== own.zone.direction) return false;
  const at = place(zone), mine = place(own.zone);
  const near = (a, b) => a.every((v, j) => Math.abs(Number(v) - b[j]) <= SAME_PLACE);
  return near(mine.frame.location, at.frame.location)
    && at.soldiers.every((p, k) => near(mine.soldiers[k].location, p.location));
}
/** Where the squad stands for a zone: [{ location, yaw }], place()'s six, or for a landing with no frame whose zone
 *  has not moved, the landing's own points (spawns.py soldier_spots). */
export function soldierSpots(zone, own = null) {
  if (own?.fitted && atOwnPlace(zone, own)) {
    const by = Object.fromEntries((own.landing?.actors ?? []).map(a => [a.role, a]));
    return [1, 2, 3, 4, 5, 6].filter(n => by[`soldier${n}`]).map(n => ({ location: [...by[`soldier${n}`].location], yaw: by[`soldier${n}`].rotation[1] }));
  }
  return place(zone).soldiers;
}
// (a zone for a mission level's own landing, `mission`, holds none of the map's: the EXALT missions plan, B2)
const keptForMission = z => Boolean(z.missionType || z.councilType || z.mission);
/** Whether the list says which zones plain EW plays (`ew: true`, the panel's Plain EW) rather than by order. */
export const explicitEw = zones => zones.some(z => 'ew' in z);
/** The indices of the zones that are also the map's own landings (spawns.py own_slots): those marked `ew: true`, the
 *  first ownCount of them; a list with none marked goes by order (the first zones that name no mission). */
export function ownSlots(zones, ownCount) {
  if (explicitEw(zones)) return zones.flatMap((z, k) => (z.ew === true ? [k] : [])).slice(0, ownCount);
  const out = [];
  zones.forEach((z, k) => { if (out.length < ownCount && !keptForMission(z)) out.push(k); });
  return out;
}
/** The zones (a list with its marks written out) with zone `k` marked Plain EW: { zones, from }. A mark past the map's
 *  own landings (`ownCount`) comes off one other zone, `from` (else null): the marked zone next after `k` in the list,
 *  else the last marked one before it. ownSlots hands the map's landings out in list order, so `k` takes exactly that
 *  neighbour's landing and every other marked zone keeps its own. */
export function markedEw(zones, k, ownCount) {
  const out = zones.map((z, j) => (j === k ? { ...z, ew: true } : { ...z }));
  const marked = out.flatMap((z, j) => (z.ew === true && j !== k ? [j] : []));
  if (!(ownCount > 0) || marked.length < ownCount) return { zones: out, from: null };
  const from = marked.find(j => j > k) ?? marked[marked.length - 1];
  const { ew, ...rest } = out[from];
  out[from] = rest;
  return { zones: out, from };
}
/** Whether two zones put their soldiers at the same places, within `slack` units. */
export function samePlace(a, b, slack = SAME_PLACE) {
  const pa = place(a).soldiers, pb = place(b).soldiers;
  return pa.every((p, k) => p.location.every((v, j) => Math.abs(v - pb[k].location[j]) <= slack));
}
/** A landing (a landing_metadata record) as a zone: { zone, group, frame, landing }, its frame's zone, or for a
 *  landing with no frame its fitted zone (fitZone, on a grid whose bottom is `bottom`) with frame null and fitted true;
 *  null with neither. */
export function landingOwn(l, bottom = null) {
  const frame = l?.actors?.find(a => a.role === 'frame');
  if (frame) return { zone: zoneOfFrame(frame.location, frame.rotation[1]), group: l.group, frame: frame.path, landing: l };
  const zone = fitZone(l?.actors, bottom);
  return zone ? { zone, group: l.group, frame: null, landing: l, fitted: true } : null;
}
/** The map's own landings as zones (export 22's `landings`, else its drop zone frames by actor name; spawns.py
 *  own_landings): [{ zone, group, frame, landing }]; a landing with no frame (fitZone) has frame null and fitted true. */
export function ownLandings(scene) {
  if (Array.isArray(scene.landings)) {
    const bottom = scene.tileGrid?.origin?.[2] ?? null;
    return scene.landings.map(l => landingOwn(l, bottom)).filter(Boolean);
  }
  const seen = new Set();
  return (scene.objects ?? []).filter(o => o.layer === 'base' && String(o.archetype ?? '').split('.').at(-1) === 'SoldierSpawns_DrpshipVol_12Arc0')
    .sort((a, b) => a.actor.localeCompare(b.actor)).filter(o => !seen.has(o.actor) && seen.add(o.actor))
    .map(o => ({ zone: zoneOfFrame(o.location, o.rotation[1]), group: null, frame: o.actor, landing: null }));
}
/** The map's own landings (their indices among ownLandings) that no zone holds: those past the zones ownSlots gives
 *  them, which the Build takes out of the map (KNOWN-BUGS.md KB-38, F-264); none while no zone holds any (spawns.py
 *  unheld). They are the last groups, so the groups kept keep their numbers. */
export function unheldLandings(zones, ownCount) {
  const held = ownSlots(zones, ownCount).length;
  return held ? Array.from({ length: ownCount - held }, (_, k) => held + k) : [];
}
/** What of the map's landings no zone holds goes (spawns.py unheld_actors): { prefabs, actors (a Set of paths) }, each
 *  landing with its grounded Skyranger unless a landing a zone holds has the same one. `own`: ownLandings' list. */
export function unheldActors(own, zones) {
  const gone = unheldLandings(zones, own.length), prefabs = [], actors = new Set();
  const kept = new Set(own.filter((_, k) => !gone.includes(k)).map(o => o.landing?.skyranger?.prefab).filter(Boolean));
  for (const k of gone) {
    const landing = own[k].landing;
    if (!landing) continue;
    prefabs.push(landing.prefab);
    for (const a of landing.actors ?? []) actors.add(a.path);
    const sky = landing.skyranger;
    if (sky && !kept.has(sky.prefab) && !prefabs.includes(sky.prefab)) {
      prefabs.push(sky.prefab);
      for (const a of sky.actors ?? []) actors.add(a.path);
    }
  }
  return { prefabs, actors };
}
/** The project's starting list (the plan's rule 3): the map's own landings first, each joined with the install's
 *  line at the same place and marked `ew: true` (plain EW plays it), then the install's other lines in their order. A
 *  landing no line matches is a zone with `lwr: false`, so that the list unchanged gives LWR the lines it had. Each
 *  zone gets an id from `makeId`. */
export function startingZones(own, lines, makeId) {
  const used = new Set(), out = [];
  for (const o of own) {
    const k = lines.findIndex((l, i) => !used.has(i) && !keptForMission(l) && samePlace(l, o.zone));
    if (k >= 0) { used.add(k); out.push({ id: makeId(), ...lines[k], ew: true }); }
    else out.push({ id: makeId(), ...o.zone, lwr: false, ew: true });
  }
  lines.forEach((l, i) => { if (!used.has(i)) out.push({ id: makeId(), ...l }); });
  return out;
}

// ---------------------------------------------------------------- a landing's move and what follows it (the EXALT
// missions plan, B1 and B2; spawns.py frame_of, landing_move's frame, follow and stream_edits.py landing_used)
/** A yaw in (-32768, 32768] (spawns.py norm). */
export const norm = yaw => { const t = ((Math.round(yaw) % 65536) + 65536) % 65536; return t > 32768 ? t - 65536 : t; };
/** A landing's frame as [location, yaw]: its drop zone frame's, or for a landing with none where its fitted zone puts
 *  one (on a grid whose bottom is `bottom`); null with neither (spawns.py frame_of). */
export function frameOf(landing, bottom = null) {
  const frame = (landing?.actors ?? []).find(a => a.role === 'frame');
  if (frame) return [[...frame.location], frame.rotation[1]];
  const zone = fitZone(landing?.actors, bottom);
  if (!zone) return null;
  const f = place(zone).frame;
  return [f.location, f.yaw];
}
/** The rigid move of a landing's frame to `zone` (spawns.py landing_move's `frame`): { old: [location, yaw], new:
 *  [location, yaw] }, or null where the zone leaves the landing where it stands (landingUnmoved) or it has no frame to
 *  move from. */
export function frameMove(landing, zone, bottom = null) {
  const here = frameOf(landing, bottom), own = landingOwn(landing, bottom);
  if (!here || !zone || !own || landingUnmoved(zone, own)) return null;
  const at = place(zone).frame;
  return { old: here, new: [at.location, yawOf(zone.direction)] };
}
/** Where a thing at (location, rotation) goes when the landing it stands by moves by `frame` (frameMove's): turned
 *  about the frame by the frame's turn, as the grounded Skyranger is (spawns.py follow). { location, rotation } */
export function follow(frame, location, rotation = [0, 0, 0]) {
  const [[f0, y0], [f1, y1]] = [frame.old, frame.new];
  const d = turn([0, 1, 2].map(j => location[j] - f0[j]), y1 - y0);
  return { location: [0, 1, 2].map(j => Math.round((f1[j] + d[j]) * 1e4) / 1e4), rotation: [rotation[0], norm(rotation[1] + y1 - y0), rotation[2]] };
}
/** The frame move of the landing a mission level's evac follows (stream_edits.py landing_used): the level's own
 *  first landing moved to the zone that ticks the level (`mission`), where it brings one; else the map's first own
 *  landing moved to the zone that holds it (ownSlots' first: the zone marked Plain EW); null where it doesn't move.
 *  `level`: the level's export entry (streams[name] or a donor), `zones`: the project's zones, `own`: ownLandings'. */
export function landingUsed(name, level, zones, own, bottom = null) {
  if (level?.landings?.length) {
    // (the zone that ticks the level: a list since schema 18, one level's name before)
    const zone = (zones ?? []).find(z => (Array.isArray(z.mission) ? z.mission.includes(name) : z.mission === name));
    return zone ? frameMove(level.landings[0], zone, bottom) : null;
  }
  if (!zones?.length) return null;
  const slots = ownSlots(zones, own.length), landing = own[0]?.landing;
  return slots.length && landing ? frameMove(landing, zones[slots[0]], bottom) : null;
}

// ---------------------------------------------------------------- the map's one Skyranger (the Skyranger place plan,
// S2; spawns.py skyranger_place and its neighbours are the twins, tests/skyranger_cases.json the cases both pass)
export const FLIGHTS = ['01', '02', '03', '04', '05', '06', '07', '08'];
// the grounded Skyranger's mesh (VEH_Skyranger_Grounded_REV) across and along, about its pivot (F-287)
export const SKYRANGER_SIZE = [1036, 1669];
// its box's middle and half sizes in its own axes (its bounds: 317 ahead of the pivot along its own y)
export const SKYRANGER_BOX = [[0, 317.3, 311.6], [518, 834.5, 321.2]];
/** The ship's box at `place` (skyrangerPlace's): { corners: [[x, y] * 4] on the ground, in order, z: [z0, z1] }. */
export function skyrangerFootprint(place, box = SKYRANGER_BOX) {
  const [[cx, cy, cz], [hx, hy, hz]] = box, [x, y, z] = place.location;
  const r = v => Math.round(v * 1000) / 1000;
  const corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([sx, sy]) => { const v = turn([cx + sx * hx, cy + sy * hy, 0], place.yaw); return [r(x + v[0]), r(y + v[1])]; });
  return { corners, z: [r(z + cz - hz), r(z + cz + hz)] };
}
/** A landing's grounded Skyranger's mesh actor, or null. */
export const groundedMesh = landing => (landing?.skyranger?.actors ?? []).find(a => a.role === 'mesh') ?? null;
/** Where the map's one Skyranger stands: { location, yaw, how } or null. `how`: 'hand' (the project's place), 'landing'
 *  (landing 1's grounded Skyranger, carried with the zone that holds that landing, or where the map has it while no
 *  zone holds one), 'flight' (no grounded Skyranger: the intro's group 0 flight place, the export's `intro.places`,
 *  not one at the world's origin, moved with landing 1's zone). `zones`: the project's zones (null: the map's own
 *  landings as they are); `sky`: its `skyranger`. */
/** Whether a convex footprint (corners [x, y] in order) meets a ground rectangle [x0, x1, y0, y1], by the separating
 *  axes of both (tools/editor/skyranger_edits.py overlaps is the twin; the Skyranger panel's notes). */
export function footprintOverlaps(corners, box) {
  const rect = [[box[0], box[2]], [box[1], box[2]], [box[1], box[3]], [box[0], box[3]]];
  for (const shape of [corners, rect]) {
    for (let k = 0; k < shape.length; k++) {
      const [x0, y0] = shape[k], [x1, y1] = shape[(k + 1) % shape.length], nx = y1 - y0, ny = x0 - x1;
      const a = corners.map(([x, y]) => nx * x + ny * y), b = rect.map(([x, y]) => nx * x + ny * y);
      if (Math.max(...a) < Math.min(...b) || Math.max(...b) < Math.min(...a)) return false;
    }
  }
  return true;
}
/** Whether (x, y) lies inside a convex footprint (corners in order, either way round; skyranger_edits.py inside). */
export function footprintInside(corners, x, y) {
  const signs = new Set();
  for (let k = 0; k < corners.length; k++) {
    const [x0, y0] = corners[k], [x1, y1] = corners[(k + 1) % corners.length], c = (x1 - x0) * (y - y0) - (y1 - y0) * (x - x0);
    if (Math.abs(c) > 1e-9) signs.add(c > 0);
  }
  return signs.size <= 1;
}
export function skyrangerPlace(scene, zones = null, sky = null) {
  if (sky && Array.isArray(sky.location) && Number.isFinite(sky.yaw)) return { location: sky.location.map(Number), yaw: Number(sky.yaw), how: 'hand' };
  const own = ownLandings(scene), bottom = scene.tileGrid?.origin?.[2] ?? null, landing = own[0]?.landing ?? null;
  const slots = zones?.length && own.length ? ownSlots(zones, own.length) : [];
  const move = landing && slots.length ? frameMove(landing, zones[slots[0]], bottom) : null;
  const mesh = groundedMesh(landing);
  if (mesh) {
    const at = move ? follow(move, mesh.location, mesh.rotation) : { location: mesh.location.map(Number), rotation: [...mesh.rotation] };
    return { location: at.location, yaw: at.rotation[1], how: 'landing' };
  }
  const first = firstFlightPlace(scene);
  if (!first) return null;
  const at = move ? follow(move, first.location, first.rotation) : { location: first.location.map(Number), rotation: [...first.rotation] };
  return { location: at.location, yaw: at.rotation[1], how: 'flight' };
}
// the intro's flight place for the map's group 0, not one saved at the world's origin (F-106); spawns.py first_flight_place
const firstFlightPlace = scene => (scene.intro?.places ?? []).find(x => [null, undefined, 0].includes(x.group) && (x.location ?? []).some(v => Math.abs(v) > 1e-3)) ?? null;
// Whether Long War lands a squad at a zone by a landing line that lays it out with an evac volume, which the intro reads
// to tell the zone (stage 2, F-356): a zone of Long War's list of a normal, inside or alternate kind. spawns.py
// lands_by_line is the twin.
export const landsByLine = zone => zone?.lwr !== false && ['normal', 'inside', 'alternate'].includes(zone?.kind ?? 'normal')
  && !NO_MUTATOR_MISSIONS.includes(zone?.missionType);
// (spawns.py NO_MUTATOR_MISSIONS: the missions Long War's landing mutator does not run on, F-336; LINE_LIFT, the
// height a zone's line goes up; VOLUME_HALF, VOLUME_HEIGHT_HALF, BOX_SLACK: the box the chain tells a zone by)
export const NO_MUTATOR_MISSIONS = ['eMission_CovertOpsExtraction', 'eMission_CaptureAndHold'];
export const LINE_LIFT = 0.5, VOLUME_HALF = 2, VOLUME_HEIGHT_HALF = 0.25, BOX_SLACK = 1e-3;
const round3 = v => Math.round(v * 1e3) / 1e3;
/** Where Long War's mutator spawns the dropship volume for the zone's line as the Build writes it, LINE_LIFT higher
 *  where it lands by its line (spawns.py line_volume): [x, y, z]. */
export function lineVolume(zone) {
  const [x, y, z] = zone.location.map(Number);
  return place({ ...zone, location: [x, y, landsByLine(zone) ? z + LINE_LIFT : z] }).volume.location;
}
/** The box the intro's chain tells a zone by, [x0, x1, y0, y1, z0, z1] round lineVolume (spawns.py volume_box). */
export function volumeBox(zone) {
  const [x, y, z] = lineVolume(zone);
  return [x - VOLUME_HALF, x + VOLUME_HALF, y - VOLUME_HALF, y + VOLUME_HALF, z - VOLUME_HEIGHT_HALF, z + VOLUME_HEIGHT_HALF].map(round3);
}
export const inBox = (box, v) => [0, 1, 2].every(j => box[2 * j] - BOX_SLACK <= Number(v[j]) && Number(v[j]) <= box[2 * j + 1] + BOX_SLACK);
/** Where each of the map's own landings has its dropship volume in the built map, which plain EW plays: [[landing
 *  number, [x, y, z]]] (spawns.py plain_volumes): moved with the zone that holds it, else where the map has it; every
 *  landing where the map has it when no zone holds any; one past those the zones hold is taken out. */
export function plainVolumes(scene, zones) {
  const own = ownLandings(scene), bottom = scene.tileGrid?.origin?.[2] ?? null, slots = own.length ? ownSlots(zones, own.length) : [];
  const out = [];
  own.forEach((o, j) => {
    const vol = (o.landing?.actors ?? []).find(a => a.role === 'volume');
    if (!vol || (slots.length && j >= slots.length)) return;
    const moved = slots.length ? frameMove(o.landing, zones[slots[j]], bottom) : null;
    out.push([j + 1, moved ? place(zones[slots[j]]).volume.location.map(v => Math.round(v * 1e4) / 1e4) : vol.location.map(Number)]);
  });
  return out;
}
/** What the chain could take for zone k's volume (spawns.py flight_clashes): { plain: the map's own landings' numbers
 *  whose volume stands in its box, zones: the indices of the other zones that land by their line whose volume does }. */
export function flightClashes(scene, zones, k) {
  const box = volumeBox(zones[k]);
  return { plain: plainVolumes(scene, zones).filter(([, v]) => inBox(box, v)).map(([n]) => n),
           zones: zones.map((z, j) => j).filter(j => j !== k && landsByLine(zones[j]) && inBox(box, lineVolume(zones[j]))) };
}
// where the intro's flight lands for a zone (stage 2, F1): landing 1's grounded Skyranger (else the intro's group 0
// place) carried by the rigid move from landing 1's frame to the zone's (an alternate zone's with a place of its own:
// the frame there, where Long War puts the squad); {location, yaw} or null. spawns.py zone_flight_place is the twin.
export function zoneFlightPlace(scene, zone) {
  if ((zone.kind ?? 'normal') === 'alternate' && zone.alternate)
    zone = { ...zone, location: zone.alternate.location, direction: zone.alternate.direction, kind: 'normal' };
  const own = ownLandings(scene), landing = own[0]?.landing ?? null, bottom = scene.tileGrid?.origin?.[2] ?? null;
  const here = landing ? frameOf(landing, bottom) : null;
  if (!here) return null;
  const mesh = groundedMesh(landing) ?? firstFlightPlace(scene);
  if (!mesh) return null;
  const at = follow({ old: here, new: [place(zone).frame.location, yawOf(zone.direction)] }, mesh.location.map(Number), [...mesh.rotation]);
  return { location: at.location, yaw: at.rotation[1] };
}
