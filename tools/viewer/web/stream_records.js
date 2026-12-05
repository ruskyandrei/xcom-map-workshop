// A mission level's objects as a project edits them beyond a move (the EXALT missions plan, Parts C, D, E and F): a hold
// area's box and values, an array's number, an array deleted, an array added, the floor tiles a hold area takes in and
// a donor's points put onto the map. The compiler's side is tools/editor/stream_edits.py and compiler.stream_override;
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
// - deleted: an array taken out of the level's copy.
// An array added (F1): { stream, actor, added: { id, from }, location, rotation, values? }, kept under its own key.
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
/** A saved override's edit of level object `o`, or null where the page doesn't take it (it is carried and saved back
 * unchanged): a delete of an array alone; else a whole place, a box (a capture volume's), values of the object's keys
 * that the compiler takes (an array's number among `numbers`, its level's sets), or a mix of them. */
export function streamEntryOf(stream, o, record, numbers = []) {
  const keys = Object.keys(record);
  if (record.deleted === true) return o.kind === 'radar' && keys.every(k => ['target', 'deleted'].includes(k)) ? streamEntry(stream, o, null, { deleted: true }) : null;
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
/** An added array's edit moved by `delta`, or given a number (`array`: its template's, or undefined, takes it away). */
export function movedAdded(entry, template, { delta = [0, 0, 0], array } = {}) {
  const values = array === undefined ? entry.values ?? null : array === template.array || array === null ? null : { array };
  return { ...addedArray(entry.stream, template, { id: entry.added.id, actor: entry.actor, location: entry.location.map((v, k) => v + delta[k]),
                                                   rotation: entry.rotation, values }) };
}
/** An added array's record (the project's `added`; stream_edits.stream_add): {id, actor, kind, from, location, rotation,
 * values?}. */
export function addedArrayRecord(entry) {
  return { id: entry.added.id, actor: entry.actor, kind: 'radar', from: { package: entry.stream, level: 'stream', actor: entry.added.from },
           location: [...entry.location], rotation: [...entry.rotation], ...(entry.values ? { values: { ...entry.values } } : {}) };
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

// ---------------------------------------------------------------- hold areas (Part C, F3)
/** The floor tiles a hold area's box takes in, as the compiler counts them (mission_edits.mission_objects): each
 * floor tile whose middle is inside the box across, and whose level's bottom is from a level under the box's bottom
 * up to its top; the map's saved floor tiles (export: tactical.floorTiles, {tile, location, actor}) whose piece
 * stays (`gone(actor)`: deleted or moved), each tile once. grid: {origin, size} (the tile grid's box corner). */
export function holdTiles(box, floorTiles, grid, gone = () => false) {
  if (!box || !grid?.origin) return [];
  const [ox, oy, oz] = grid.origin, [sx, sy, sz] = grid.size ?? [96, 96, 64], seen = new Set(), out = [];
  for (const f of floorTiles ?? []) {
    const [tx, ty, tz] = f.tile, key = `${tx},${ty},${tz}`;
    if (seen.has(key) || (f.actor && gone(f.actor))) continue;
    const x = ox + (tx + 0.5) * sx, y = oy + (ty + 0.5) * sy, z = oz + tz * sz;
    if (box[0] <= x && x <= box[3] && box[1] <= y && y <= box[4] && box[2] - sz <= z && z <= box[5]) { seen.add(key); out.push(f); }
  }
  return out;
}
/** Of those floor tiles, the ones a unit can stand on: a tile with another of its column less than a level (`sz`) over it
 * is a slab under a raised floor (Police Station's first hold area has the room's floor at 80 over one at 64: KB-57), so
 * it is left out. The compiler's test of a hold area with no floor tile left is the same either way (a column's top
 * tile is never covered). */
export function standingTiles(tiles, sz = 64) {
  const tops = new Map();
  for (const f of tiles) {
    const k = `${f.tile[0]},${f.tile[1]}`;
    (tops.get(k) ?? tops.set(k, []).get(k)).push(f.location[2]);
  }
  return tiles.filter(f => !tops.get(`${f.tile[0]},${f.tile[1]}`).some(z => z > f.location[2] && z - f.location[2] < sz));
}
/** The two hold areas' values after one is given place `sequence` (0 first, 1 second): it takes that place and the
 * others take the other (the script names two). volumes: [{o, sequence (now)}]; returns [{o, sequence}] for those whose
 * place changes. */
export function holdOrder(volumes, picked, sequence) {
  return volumes.map(v => ({ o: v.o, sequence: v.o.actor === picked ? sequence : 1 - sequence }))
    .filter((v, k) => v.sequence !== volumes[k].sequence);
}

// ---------------------------------------------------------------- a donor's points onto the map (D-4)
/** Why a point stands where it can't be used ('' where it can): off the map's grid, over no floor (its tile and the one
 * under it have none), or inside a piece (`inside(point)`). tiles: a Set of 'x,y,z' floor tiles; grid: {corner (the
 * game's tile corner), size, dimensions}. */
export function misplaced(point, tiles, grid, inside = () => false) {
  const t = tileOf(point, grid), d = grid.dimensions;
  if (d && (t[0] < 0 || t[1] < 0 || t[0] >= d[0] || t[1] >= d[1])) return 'off the map\'s grid';
  if (!tiles.has(`${t[0]},${t[1]},${t[2]}`) && !tiles.has(`${t[0]},${t[1]},${t[2] - 1}`)) return 'over no floor';
  return inside(point) ? 'inside a piece' : '';
}
const tileOf = (p, grid) => { const [cx, cy, cz] = grid.corner, [sx, sy, sz] = grid.size ?? [96, 96, 64];
  return [Math.floor((p[0] - cx) / sx), Math.floor((p[1] - cy) / sy), Math.floor((p[2] - cz) / sz)]; };
/** The moves that put each of `points` ([{key, location}]) standing where it can't be used onto the nearest free
 * floor tile: [{key, delta}], each delta whole tiles across and whole levels up (a point keeps its place within its
 * tile, at its new tile's level), nearest across first, then by levels; a tile is free where no other point stands
 * (the points that stand well, and `taken`: more 'x,y,z' tiles held) and nothing is inside (`inside`). Points that stand
 * well are left. floorTiles: [{tile}] the floor tiles that stay. */
export function ontoMap(points, floorTiles, grid, { taken = new Set(), inside = () => false } = {}) {
  const tiles = new Set(floorTiles.map(f => f.tile.join(','))), used = new Set(taken), out = [];
  const [sx, sy, sz] = grid.size ?? [96, 96, 64];
  const bad = points.filter(p => misplaced(p.location, tiles, grid, inside));
  for (const p of points) if (!bad.includes(p)) used.add(tileOf(p.location, grid).join(','));
  const free = floorTiles.map(f => f.tile).filter(t => !inside(centre(t, grid)));
  for (const p of bad) {
    const t = tileOf(p.location, grid);
    let best = null, bestD = Infinity;
    for (const c of free) {
      if (used.has(c.join(','))) continue;
      const d = Math.hypot(c[0] - t[0], c[1] - t[1]) * 1000 + Math.abs(c[2] - t[2]);
      if (d < bestD) { bestD = d; best = c; }
    }
    if (!best) continue;
    used.add(best.join(','));
    out.push({ key: p.key, delta: [(best[0] - t[0]) * sx, (best[1] - t[1]) * sy, (best[2] - t[2]) * sz] });
  }
  return out;
}
const centre = (t, grid) => { const [cx, cy, cz] = grid.corner, [sx, sy, sz] = grid.size ?? [96, 96, 64];
  return [cx + (t[0] + 0.5) * sx, cy + (t[1] + 0.5) * sy, cz + t[2] * sz + 16]; };
/** How much of an added data recovery's or covert extraction's donor the project has placed (the Missions panel's
 * chip and the EXALT view's flyout, the EXALT missions plan E4/E5): its objectives (the hold areas and the radar
 * arrays), the operative's point and its own landing. `moved(o)`: whether the project moves (or deletes) an object of
 * the donor level; `landed`: whether a zone of the project's stands for the donor's landing (its `mission`). { n, m } */
export function donorPlaced(level, moved, landed) {
  const parts = (level?.missionObjects ?? []).filter(o => sizedByBox(o) || o.kind === 'radar' || o.kind === 'operative');
  const landing = (level?.landings ?? []).length > 0;
  return { n: parts.filter(o => moved(o)).length + (landing && landed ? 1 : 0), m: parts.length + (landing ? 1 : 0) };
}
