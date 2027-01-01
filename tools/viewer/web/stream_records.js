// A mission level's objects as a project edits them beyond a move (the EXALT missions plan, Parts C, D, E and F): a hold
// area's box and values, an array's number, an array or a reinforcement point deleted, an array or a point added (the
// EXALT stages plan), the floor tiles a hold area takes in. The compiler's side is tools/editor/stream_edits.py and
// compiler.stream_override;
// the records written here are the ones it reads. Pure: spawns_wiring.js and exalt_wiring.js draw and wire them
// (stream_records_test.mjs).
//
// A level object's edit (spawns_wiring.js keeps it in missionMoves under spawns_view.js's spawnKey(stream, actor)):
// { stream, actor, location, rotation, box?, values?, deleted? }:
// - location, rotation: where it stands now (moved with its group by whole tiles and levels);
// - box: a hold area's capture volume sized ([x0, y0, z0, x1, y1, z1]), its size not the level's: the Build stretches
//   the volume over it, unturned (stream_copy.box_volume); a box only moved with its group is a move, not a box;
// - values: what the project sets: a hold area's turnsToCapture (1 to 9) and sequence (0 first, 1 second), a covert
//   extraction array's `array` (the number of one of its level's reinforcement sets);
// - deleted: an array or a reinforcement point taken out of the level's copy (a point's wave sets then written anew
//   without it: the EXALT stages plan, D8).
// An array added (F1): { stream, actor, added: { id, from }, location, rotation, values? }, kept under its own key; a
// reinforcement point added (the EXALT stages plan, A2) the same with the wave set it serves: added: { id, from, stage:
// { system, set } }.
import { arraySetNumber } from './missions.js';

// a hold area's values and their ranges (stream_edits.TURNS_RANGE and SEQUENCES)
export const TURNS_RANGE = [1, 9];
export const SEQUENCES = [0, 1];
const tidy = v => Math.round(v * 1000) / 1000;
const rotationOf = o => (o.rotation ?? [0, 0, 0]).map(v => Math.round(v));
const boxOf = o => (o?.box ? [...o.box.min, ...o.box.max] : null);
const middle = b => [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2];
const sameSize = (a, b) => [0, 1, 2].every(k => Math.abs((a[k + 3] - a[k]) - (b[k + 3] - b[k])) < 1e-3);
const near3 = (a, b) => a.every((v, k) => Math.abs(v - b[k]) < 1e-3);
const finite3 = v => Array.isArray(v) && v.length === 3 && v.every(Number.isFinite);
const whole3 = v => finite3(v) && v.every(Number.isInteger);

/** Whether a level object takes a box (a hold area's capture volume with a box read; a trigger volume of the evac
 * follows the landing and is never sized by hand). */
export const sizedByBox = o => o?.actorClass === 'XComCapturePointVolume' && Boolean(o.box) && o.group !== 'evac';
/** The values a level object takes: a hold area's two, a covert extraction array's number; none for anything else. */
export const valueKeys = o => (o?.actorClass === 'XComCapturePointVolume' ? ['turnsToCapture', 'sequence']
  : o?.actorClass === 'XComRadarArrayActor' && Number.isInteger(o.array) ? ['array'] : []);
/** A level object's own value (the export's): a hold area's turns and order, an array's number. */
export const ownValue = (o, key) => (key === 'array' ? o?.array ?? null : o?.values?.[key]?.value ?? null);
/** A value the compiler takes: turns 1 to 9, a sequence 0 or 1, an array number among `numbers`. */
export function valueOk(key, v, numbers = []) {
  if (!Number.isInteger(v)) return false;
  if (key === 'turnsToCapture') return v >= TURNS_RANGE[0] && v <= TURNS_RANGE[1];
  if (key === 'sequence') return SEQUENCES.includes(v);
  return key === 'array' && numbers.includes(v);
}
/** The array numbers a level's wave sets answer (SpawnArray<N>Reinforcements; stream_edits.array_sets), sorted. */
export const arrayNumbers = sets => [...new Set((sets ?? []).map(arraySetNumber).filter(n => n !== null))].sort((a, b) => a - b);
/** The wave set array `n` calls, or null. */
export const arraySet = (n, sets) => (sets ?? []).find(s => arraySetNumber(s) === n) ?? null;

/** A level object's edit after a change, or null where it stands and is as the level has it: moved by `delta` (game
 * units; a sized box with it), sized to `box` (a capture volume: its location follows the box's middle, and a box of
 * the level's own size is a move), `values` merged (a key set to undefined, or to the object's own value, goes back to
 * it), `deleted` set or cleared (a deleted object keeps nothing else). before: its edit, or null. */
export function streamEntry(stream, o, before, { delta = [0, 0, 0], box = null, values = null, deleted } = {}) {
  const gone = deleted ?? Boolean(before?.deleted);
  if (gone) return { stream, actor: o.actor, location: [...o.location], rotation: rotationOf(o), deleted: true };
  const was = before && !before.deleted ? before : { location: [...o.location], rotation: rotationOf(o) };
  let location = was.location.map((v, k) => tidy(v + delta[k])), sized = null;
  const own = boxOf(o);
  if (sizedByBox(o) && (box || was.box)) {
    const b = (box ?? was.box.map((v, k) => v + delta[k % 3])).map(tidy);
    const [a, m] = [middle(own), middle(b)];
    location = o.location.map((v, k) => tidy(v + m[k] - a[k]));
    if (!sameSize(b, own)) sized = b;
  }
  const kept = { ...(was.values ?? {}) };
  for (const [key, v] of Object.entries(values ?? {})) {
    if (v === undefined || v === ownValue(o, key)) delete kept[key]; else kept[key] = v;
  }
  const next = { stream, actor: o.actor, location, rotation: [...was.rotation], ...(sized ? { box: sized } : {}),
                 ...(Object.keys(kept).length ? { values: kept } : {}) };
  return sized || next.values || !near3(location, o.location) || !next.rotation.every((v, k) => v === rotationOf(o)[k]) ? next : null;
}
/** Whether a level object can be deleted by itself: an array (F2), a reinforcement point (the EXALT stages plan, D8). */
export const deletable = o => o?.kind === 'radar' || o?.kind === 'dropIn';
/** A level object's override (the project's `overrides` record; compiler.stream_override): deleted alone; else its
 * box where it is sized (the Build places the volume by its box), else its place where it moved; its values where it
 * has any. */
export function streamOverride(o, entry) {
  const out = { target: { package: entry.stream, level: 'stream', actor: entry.actor } };
  if (entry.deleted) return { ...out, deleted: true };
  const values = entry.values && Object.keys(entry.values).length ? { values: { ...entry.values } } : {};
  if (entry.box) out.box = [...entry.box];
  // (its place where it moved, or where it says nothing else: a saved record that stands it where it stands)
  else if (!o || !values.values || !near3(entry.location, o.location) || !entry.rotation.every((v, k) => v === rotationOf(o)[k])) {
    Object.assign(out, { location: [...entry.location], rotation: [...entry.rotation] });
  }
  return { ...out, ...values };
}
/** Whether an edit places level object `o` as the compiler counts it (compiler.stream_override: a place or a box
 * saved): moved, turned or sized, not deleted; values alone (an array's number, a hold area's turns) place nothing, so an
 * added mission's donor part with only those still goes out of its copy (stream_edits.exalt_needs). */
export function entryPlaces(o, entry) {
  if (!entry || entry.deleted) return false;
  const r = streamOverride(o, entry);
  return 'box' in r || 'location' in r;
}
/** A saved override's edit of level object `o`, or null where the page doesn't take it (it is carried and saved back
 * unchanged): a delete of an array, point or cleared EXALT objective; else a whole place, a box (a capture volume's), values of the object's keys
 * that the compiler takes (an array's number among `numbers`, its level's sets), or a mix of them. */
export function streamEntryOf(stream, o, record, numbers = [], exalt = false) {
  const keys = Object.keys(record);
  if (record.deleted === true) {
    // Clear EXALT can leave required parts unplaced. They still cannot be deleted individually.
    const allowed = deletable(o) || (exalt && (o.kind === 'operative' || sizedByBox(o)));
    return allowed && keys.every(k => ['target', 'deleted'].includes(k)) ? streamEntry(stream, o, null, { deleted: true }) : null;
  }
  if (keys.some(k => !['target', 'location', 'rotation', 'box', 'values'].includes(k))) return null;
  const placed = record.location !== undefined || record.rotation !== undefined;
  if (placed && !(finite3(record.location) && whole3(record.rotation))) return null;
  const box = record.box;
  if (box !== undefined && !(sizedByBox(o) && Array.isArray(box) && box.length === 6 && box.every(Number.isFinite)
                             && box[3] > box[0] && box[4] > box[1] && box[5] > box[2])) return null;
  const values = record.values;
  if (values !== undefined && !(values && typeof values === 'object' && !Array.isArray(values) && Object.keys(values).length
                                && Object.entries(values).every(([k, v]) => valueKeys(o).includes(k) && valueOk(k, v, numbers)))) return null;
  if (!placed && box === undefined && values === undefined) return null;
  const before = placed ? { location: [...record.location], rotation: [...record.rotation] } : null;
  return streamEntry(stream, o, before, { box: box ?? null, values: values ?? null })
    ?? { stream, actor: o.actor, location: [...o.location], rotation: rotationOf(o) };
}

// ---------------------------------------------------------------- arrays added (F1)
/** An added array's edit: a copy of level array `template` ({actor, array}) in `stream`, at its place, with its own
 * number where it is given another than its template's. */
export function addedArray(stream, template, { id, actor, location, rotation, values = null }) {
  const n = values?.array;
  return { stream, actor, added: { id, from: template.actor }, location: location.map(tidy), rotation: rotation.map(v => Math.round(v)),
           ...(Number.isInteger(n) && n !== template.array ? { values: { array: n } } : {}) };
}
/** An added array's or point's edit moved by `delta`; an array's given a number (`array`: its template's, or undefined,
 * takes it away), a point's a wave set (`stage`). */
export function movedAdded(entry, template, { delta = [0, 0, 0], array, stage } = {}) {
  const location = entry.location.map((v, k) => v + delta[k]);
  if (entry.added.stage) return addedPoint(entry.stream, template, { id: entry.added.id, actor: entry.actor, location, rotation: entry.rotation, stage: stage ?? entry.added.stage });
  const values = array === undefined ? entry.values ?? null : array === template.array || array === null ? null : { array };
  return { ...addedArray(entry.stream, template, { id: entry.added.id, actor: entry.actor, location, rotation: entry.rotation, values }) };
}
/** An added array's or point's record (the project's `added`; stream_edits.stream_add): {id, actor, kind, from,
 * location, rotation, values?} (an array's kind 'radar'), or with `stage` (a point's kind 'dropIn'). */
export function addedRecord(entry) {
  const point = Boolean(entry.added.stage);
  return { id: entry.added.id, actor: entry.actor, kind: point ? 'dropIn' : 'radar', from: { package: entry.stream, level: 'stream', actor: entry.added.from },
           location: [...entry.location], rotation: [...entry.rotation], ...(point ? { stage: { ...entry.added.stage } } : {}),
           ...(entry.values ? { values: { ...entry.values } } : {}) };
}
/** A saved added array's edit, or null where the page doesn't take it (carried back unchanged): its template one of
 * its level's arrays, an id, a name, a whole place and at most a number among `numbers`. */
export function addedArrayEntryOf(template, record, numbers = []) {
  const from = record.from;
  if (!template || template.kind !== 'radar' || record.kind !== 'radar' || typeof record.id !== 'string' || !record.id
      || typeof record.actor !== 'string' || !from || from.level !== 'stream' || typeof from.package !== 'string'
      || !finite3(record.location) || !whole3(record.rotation)
      || Object.keys(record).some(k => !['id', 'actor', 'kind', 'from', 'location', 'rotation', 'values'].includes(k))) return null;
  const values = record.values;
  if (values !== undefined && !(values && Object.keys(values).length === 1 && valueOk('array', values.array, numbers))) return null;
  return addedArray(from.package, template, { id: record.id, actor: record.actor, location: record.location, rotation: record.rotation,
                                              values: values ?? null });
}

// ---------------------------------------------------------------- reinforcement points added (the EXALT stages plan, A2)
/** An added reinforcement point's edit: a copy of level drop-in point `template` in `stream`, at its place, serving wave
 * set `stage` ({system, set}: one of its level's). */
export function addedPoint(stream, template, { id, actor, location, rotation, stage }) {
  return { stream, actor, added: { id, from: template.actor, stage: { system: stage.system, set: stage.set } }, location: location.map(tidy),
           rotation: rotation.map(v => Math.round(v)) };
}
/** A saved added point's edit, or null where the page doesn't take it (carried back unchanged): its template one of its
 * level's drop-in points, an id, a name, a whole place and a stage among its level's wave sets (`sets`). */
export function addedPointEntryOf(template, record, sets = []) {
  const from = record.from, stage = record.stage;
  if (!template || template.kind !== 'dropIn' || record.kind !== 'dropIn' || typeof record.id !== 'string' || !record.id
      || typeof record.actor !== 'string' || !from || from.level !== 'stream' || typeof from.package !== 'string'
      || !finite3(record.location) || !whole3(record.rotation)
      || Object.keys(record).some(k => !['id', 'actor', 'kind', 'from', 'location', 'rotation', 'stage'].includes(k))) return null;
  if (!stage || typeof stage !== 'object' || Object.keys(stage).length !== 2
      || !sets.some(s => s.system === stage.system && s.set === stage.set)) return null;
  return addedPoint(from.package, template, { id: record.id, actor: record.actor, location: record.location, rotation: record.rotation, stage });
}

// ---------------------------------------------------------------- hold areas (Part C, F3)
// A unit's body as a hold area touches it: XComUnitPawn's collision cylinder, 14 round, its middle 64 over the unit's
// floor and 64 half high, so from its floor to 128 over it (F-362); the border the game draws 16 in from each side of
// the box (XComCapturePointVolume.InitVisualizationComponent, F-334).
export const PAWN_RADIUS = 14, PAWN_HEIGHT = 128, BORDER_INSET = 16;
/** The floor tiles a hold area's box takes in, as the game counts the units standing on them (the pawns touching the
 * volume: F-334, F-362): each floor tile whose middle is inside the box across or within a unit's radius (14) outside
 * it, and whose floor is under the box's top and less than a unit's height (128) under its bottom; the map's saved
 * floor tiles (export: tactical.floorTiles, {tile, location, actor}) whose piece stays (`gone(actor)`: deleted or
 * moved), each tile once. grid: {origin, size} (the tile grid's box corner). The compiler's test of a hold area with
 * no floor tile is the same rule (mission_edits.mission_objects). Old exports without an exact
 * height get the benefit of the whole level. */
export function holdTiles(box, floorTiles, grid, gone = () => false) {
  if (!box || !grid?.origin) return [];
  const [ox, oy, oz] = grid.origin, [sx, sy, sz] = grid.size ?? [96, 96, 64], seen = new Set(), out = [];
  const r = PAWN_RADIUS;
  for (const f of floorTiles ?? []) {
    const [tx, ty, tz] = f.tile, key = `${tx},${ty},${tz}`;
    if (seen.has(key) || (f.actor && gone(f.actor))) continue;
    const x = ox + (tx + 0.5) * sx, y = oy + (ty + 0.5) * sy, z = f.location?.[2] ?? oz + tz * sz;
    const low = box[2] - PAWN_HEIGHT - (f.levelOnly || !f.location ? sz : 0);
    if (box[0] - r <= x && x <= box[3] + r && box[1] - r <= y && y <= box[4] + r && low < z && z < box[5]) {
      seen.add(key); out.push(f);
    }
  }
  return out;
}
/** A hold area's side dragged to `value` (game units along `axis`; `side` -1 the low side, 1 the high): on the tile
 * lines, its top and bottom on the levels (a hold area moves and sizes by whole tiles only: the game draws no border
 * by halves, 8 December 2026), at least a tile (a level) from the other side, and not past its capture point
 * (`point`: the box its model takes up, [x0, y0, z, x1, y1, z] with z its place's height, or null), which stays inside
 * across and stands from a level under the bottom to the top (heldMove). grid: {origin, size}. */
export function holdFace(box, axis, side, value, grid, point = null) {
  const o = grid.origin[axis], s = (grid.size ?? [96, 96, 64])[axis];
  const line = v => o + Math.round((v - o) / s) * s;
  const down = v => o + Math.floor((v - o) / s + 1e-6) * s, up = v => o + Math.ceil((v - o) / s - 1e-6) * s;
  let v = line(value);
  if (side < 0) {
    v = Math.min(v, down(box[axis + 3] - s));
    if (point) v = Math.min(v, down(axis === 2 ? point[2] + s : point[axis]));
  } else {
    v = Math.max(v, up(box[axis] + s));
    if (point) v = Math.max(v, up(point[axis + 3]));
  }
  return v;
}
/** Whether a level object is a hold area's capture point: the actor its volume captures (the encoder, the transmitter).
 * It moves by itself within its area, with every other part of its group but the volume (its camera point: F-335). */
export const isCapturePoint = o => o?.role === 'captured' && String(o?.group ?? '').startsWith('capture:');
/** A capture point's move `delta` held to its hold area's box: each axis it moves along kept so its model's footprint
 * (`foot`: [x0, y0, x1, y1] about its place, exalt_models.js footprint; none: its place itself) stays inside the box
 * across and its place from a level (`level`) under the box's bottom up to its top; in whole `step`s ([across, across,
 * up]: the Snap setting's, 8 December 2026) from where it is, or smoothly with none; an axis with no room, or not
 * moved, stays. at: its place now; box: [x0, y0, z0, x1, y1, z1], or null (not held). */
export function heldMove(at, box, delta, { step = null, foot = null, level = 64 } = {}) {
  if (!box) return delta;
  const f = foot ?? [0, 0, 0, 0];
  const lo = [box[0] - f[0], box[1] - f[1], box[2] - level], hi = [box[3] - f[2], box[4] - f[3], box[5]];
  return delta.map((d, k) => {
    if (!d || lo[k] > hi[k] + 1e-6) return 0;
    const s = step?.[k] ?? 0;
    if (!s) return Math.min(Math.max(at[k] + d, lo[k]), hi[k]) - at[k] || 0;
    const n = Math.round(d / s);
    if (!n) return 0;
    const least = Math.ceil((lo[k] - at[k]) / s - 1e-6), most = Math.floor((hi[k] - at[k]) / s + 1e-6);
    return least > most ? 0 : Math.min(Math.max(n, least), most) * s || 0;      // (no -0)
  });
}
/** Of those floor tiles, the ones whose middle is outside the border the game draws (16 in from the box's sides):
 * a unit there counts though it stands outside the border. None when the box's sides are on tile lines. */
export function pastBorder(box, tiles, grid) {
  if (!box || !grid?.origin) return [];
  const [ox, oy] = grid.origin, [sx, sy] = grid.size ?? [96, 96, 64], d = BORDER_INSET;
  return tiles.filter(f => {
    const x = ox + (f.tile[0] + 0.5) * sx, y = oy + (f.tile[1] + 0.5) * sy;
    return x < box[0] + d || x > box[3] - d || y < box[1] + d || y > box[4] - d;
  });
}
/** Of those floor tiles, the ones a unit can stand on: a tile with another of its column less than a unit's height
 * (128) over it is a surface under a raised floor, with no room for a unit (Police Station's first hold area has the
 * room's floor at 80 over one at 64: KB-57; URB_SmallCemetery's tomb platform its top at 128 over the ground's at 64:
 * F-362), so it is left out. The compiler's test of a hold area with no floor tile left is the same either way (a
 * column's top tile is never covered). */
export function standingTiles(tiles, room = PAWN_HEIGHT) {
  const tops = new Map();
  for (const f of tiles) {
    const k = `${f.tile[0]},${f.tile[1]}`;
    (tops.get(k) ?? tops.set(k, []).get(k)).push(f.location[2]);
  }
  return tiles.filter(f => !tops.get(`${f.tile[0]},${f.tile[1]}`).some(z => z > f.location[2] && z - f.location[2] < room));
}
