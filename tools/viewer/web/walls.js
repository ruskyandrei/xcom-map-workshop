// Made walls on the page (private/plans/done/custom-geometry-implementation-plan.md, stage M1): what is pure about the
// wall tool. A made wall is an added copy of its look's donor (a fracturing wall of the game's) that carries
// `generated: { kind: 'fracWall', version: 1, wall }`, the wall's numbers in the donor mesh's frame
// (tools/bake/frac_wall.py): `x0` and `x1` its tile edges along the wall (the tool always writes x0 0 and puts the
// piece at the wall's start), `openings` [{ x0, x1, z0, z1 }] (rectangles through it; z 0 is the floor the wall
// stands on, its bottom WALL.bottom), `seed` (the break pattern), `storeys` (1 to WALL.maxStoreys, left out for its
// look's own: stage M2; custom geometry editing plan B4). Its solid stops WALL.endInset short of each end. A wall
// longer than WALL.pieceTiles or taller than its look's storeys is drawn whole and made by the Build as pieces of
// those sizes, joined end to end and stacked (tools/bake/made_split.py; the editing plan's D-3).
// Locations are game units (x, y, z up), rotations rotator units (pitch, yaw, roll).
import { QUARTER, TILE } from './constants.js';
import { catalogued } from './looks.js';
import { stepped, stepsOf } from './snap_steps.js';
import { plural } from './dom_words.js';

// The looks a wall is drawn in: each a donor (one of the game's fracturing walls, placed in a map of the base game), the
// mesh its actor holds, and what it looks like in words. M1 has one, the Bar's inside wall (frac_wall.RECIPE).
export const WALL_LOOKS = [{ id: 'bar-inside', name: 'Bar inside wall', package: 'URB_Bar', actor: 'XComDecoFracLevelActor_17',
  mesh: 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED', lwrOnly: false,
  words: 'one or two storeys: diamond tiles under dark panelling on one side, brick over panelling on the other, with a skirting and a cornice' }];
// The one look of M1, the Bar's inside wall (frac_wall.RECIPE): its heights over the floor (a two-storey wall's top and
// face), and the tool's limits: any length and height up to these (the compiler's made_edits.py MADE_MAX_TILES,
// MADE_MAX_STOREYS), the Build cutting it into pieces of at most pieceTiles and its look's storeys.
export const WALL = { endInset: 8, bottom: -16, top: 384, faceTop: 372, storey: 192, half: 12, minTiles: 1, maxTiles: 128,
                      maxStoreys: 12, pieceTiles: 16 };
// The lengths of made wall the editor's server draws a mesh for (scene_pieces.js madeShapeOf; generated.py's
// MIN_LENGTH and MAX_LENGTH, pinned in tests/twin_constants.json, review finding 55); the mesh's other numbers are
// WALL's
export const FRAC_WALL = { minLength: 40, maxLength: WALL.maxTiles * TILE };
// A wall's tops by its storeys (frac_wall.shaped: one storey stands to 192, as the game's one-storey inside walls do;
// its cornice is the top 12 and an opening's top stays 24 under the top, as on a tall wall)
const STOREY_TOPS = { 1: 192, 2: 384 };
// A gap's limits: the highest its top goes under the cornice (past it, the gap is cut through to the wall's top), the
// smallest sizes, the Alt step, and the threshold a doorway starts with: the strip of wall kept under it, so no gap is
// left under its door (19 November 2026; under the game's cover line, so it gives no cover and units walk
// over it). One kind of gap since 19 November 2026 (the user: doorways and windows merged, every handle reaching the
// wall's edges).
export const OPENING = { topMost: 360, width: 16, height: 24, fine: 8, sill: 8 };
// The presets, as the game's are (the plan, M1: a doorway one tile wide and 176 tall with its sides on tile edges, 242
// openings in seven URB maps; the game's windows run 64 to 170 over the floor, one or two tiles wide
// (research/evidence/wall-openings.py). Ours starts at 72, so the walking sweep at 64 meets the wall under it as it
// meets the game's glass: units see through it, not climb through.
export const PRESETS = { doorway: { width: TILE, z0: OPENING.sill, z1: 160 }, window: { width: TILE, z0: 72, z1: 168 } };
// The game's sweeps over a tile's floor, along the line between two tiles' centres (research/native/cover-build.md,
// line-of-sight.md): cover 44 to 60, high or low cover 88 to 104, walking 64 (half a unit thick), sight from the eye
// tile, 96 over the floor's level.
export const SWEEP = { cover: [44, 60], high: [88, 104], walk: 64, sight: 96, half: 0.5 };
// Where a wall stands over a tile's middle it takes that tile (F-146): the game calls a tile wholly taken, with no floor
// to stand on, when a piece meets a box 40 by 40 round its centre from 60 to 92 over its floor (research/native/
// cover-build.md, section 2; made_edits.py WALL_ROOM, pinned in twin_constants.json).
export const WALL_ROOM = { half: 20, z: [60, 92] };

const round = (v, step) => step * Math.round(v / step);
const sign = v => (v < 0 ? -1 : 1);
const tidy = v => { const r = Math.round(v * 1e4) / 1e4; return r === 0 ? 0 : r; };

// ---- heights
// The Bar's inside wall's numbers as wallSpec gives them (its two storeys, the donor's height).
const BAR_SPEC = { bottom: WALL.bottom, top: WALL.top, faceTop: WALL.faceTop, storey: WALL.storey, endInset: WALL.endInset,
                   half: WALL.half, through: 8, sections: 6, storeys: 2, lower: true };
/** A wall's look's numbers (custom geometry plan, M4): its bottom, its top and its face's top at the donor's height,
 *  the storey a lower wall loses, its free ends' inset, its half thickness (`half`, the section's widest; `through`, its
 *  faces'), its sections, the donor's storeys (1 to 4) and whether a wall one storey tall can be made in it (`lower`:
 *  the catalogue's facts.storeys holds 1 as well, frac_wall.storeys_of). The Bar's inside wall's for a look id; a donor
 *  look's from the catalogue (looks.js); the Bar's for a donor look whose catalogue isn't read (drawn with the
 *  template's mesh). */
export function wallSpec(wall) {
  const cat = catalogued('wall', wall?.look);
  if (!cat) return BAR_SPEC;
  const r = cat.recipe, own = cat.facts?.storeys ?? [2], storeys = Math.max(...own);
  const thickness = cat.facts?.size?.thickness;
  return { bottom: r.bottom, top: r.top, faceTop: r.face?.[1] ?? r.top, storey: r.storey ?? WALL.storey, endInset: r.endInset,
           half: thickness ? thickness / 2 : r.half + 4, through: r.half, sections: r.sections ?? 6, storeys,
           lower: storeys > 1 && own.includes(1) };
}
/** A wall's storeys: its own (`storeys`), or its look's when left out (two for the Bar's, up to four for a donor's). */
export const storeysOf = wall => wall?.storeys ?? wallSpec(wall).storeys;
/** A wall's height and its storeys in words' count: an older wall's storeys (storeysOf) and its top over its look's
 *  bottom; a free-form wall's own height and the storeys of its look it comes nearest. { storeys, height }. */
export function wallHeightOf(wall) {
  const spec = wallSpec(wall);
  if (wall?.free === 1) return { storeys: Math.max(1, Math.round((wall.z1 - wall.z0) / spec.storey)), height: wall.z1 - wall.z0 };
  return { storeys: storeysOf(wall), height: wallTop(wall) - spec.bottom };
}
/** How many storeys, in words. */
export const storeyWords = n => `${['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven',
  'twelve'][n] ?? n} ${n === 1 ? 'storey' : 'storeys'}`;
/** The storeys of each piece the Build stacks for a wall `storeys` tall in a look made `own` storeys tall (and one
 *  storey where `lower`), from the bottom (made_split.levels). */
export function levelsOf(storeys, own, lower) {
  if (storeys === own || (storeys === 1 && lower)) return [storeys];
  const out = Array(Math.floor(storeys / own)).fill(own), rest = storeys - own * out.length;
  return rest ? [...out, ...(lower ? Array(rest).fill(1) : [own])] : out;
}
/** The storey counts a wall can be in its look: any up to WALL.maxStoreys where it can be made one storey, else its
 *  look's own and their multiples. */
export function storeyCounts(wall) {
  const spec = wallSpec(wall);
  return Array.from({ length: WALL.maxStoreys }, (_, k) => k + 1).filter(n => spec.lower || n % spec.storeys === 0);
}
/** The wall's top over the floor (its bottom wallSpec's), its face's top, and the highest an opening's top goes. A wall
 *  one storey tall in a taller donor's look loses the storeys over its first off its top (frac_wall.shaped); a taller
 *  one is its look's pieces stacked, each on the top of the one under it (levelsOf). */
export const wallTop = wall => {
  const spec = wallSpec(wall);
  const pieceTop = n => (n === spec.storeys ? spec.top : spec.top - spec.storey * (spec.storeys - 1));
  return levelsOf(storeysOf(wall), spec.storeys, spec.lower).reduce((top, n) => top + pieceTop(n) - spec.bottom, spec.bottom);
};
export const faceTopOf = wall => { const spec = wallSpec(wall); return wallTop(wall) - (spec.top - spec.faceTop); };
export const topMostOf = wall => { const spec = wallSpec(wall); return wallTop(wall) - Math.max(WALL.top - OPENING.topMost, spec.top - spec.faceTop); };
/** A wall's own extents for its gaps: [start, end, bottom, top] (a free-form wall's numbers, an older one's 0, its
 *  length, its look's bottom and its storeys' top). */
const wallSpan = wall => (wall.free === 1 ? [wall.x0, wall.x1, wall.z0, wall.z1] : [0, wall.x1, wallSpec(wall).bottom, wallTop(wall)]);
/** The highest a gap's top goes under the cornice before it is cut through (a free-form wall's: its top less its
 *  look's cornice). */
const gapTopMost = wall => (wall.free === 1 ? wall.z1 - Math.max(WALL.top - OPENING.topMost, wallSpec(wall).top - wallSpec(wall).faceTop) : topMostOf(wall));
/** The wall at `storeys` (its look's own leaves the number out). A gap cut through the wall's top stays cut through the
 *  new top; another the lower wall can't hold has its top brought down to the highest a top goes under the cornice;
 *  one left smaller than OPENING.height (a window in the upper storey) goes. Gives { wall, cut (gaps brought down),
 *  removed (gaps gone) }. */
export function withStoreys(wall, storeys) {
  const { storeys: _, ...rest } = wall;
  const out = storeys === wallSpec(rest).storeys ? rest : { ...rest, storeys };
  return withGapsUnder(wall, out, wallTop(out), topMostOf(out), wallTop(wall));
}
/** A free-form wall with its top at z1 (its bottom where it is), its gaps as withStoreys has them. */
function withFreeTop(wall, z1) {
  const out = { ...wall, z1: tidy(z1) };
  return withGapsUnder(wall, out, out.z1, gapTopMost(out), wall.z1);
}
// (withStoreys' gaps: `out` the wall with its new top `top`, a gap's top going `most` high at most under its cornice,
// the old top `through`)
function withGapsUnder(wall, out, top, most, through) {
  let cut = 0, removed = 0;
  const openings = [];
  for (const o of wall.openings ?? []) {
    const z1 = o.z1 >= through - 1e-6 ? top : o.z1 <= most + 1e-6 ? o.z1 : most;
    if (z1 - Math.max(0, o.z0) < OPENING.height - 1e-6) { removed++; continue; }
    if (z1 !== o.z1 && o.z1 < through - 1e-6) cut++;
    openings.push(z1 === o.z1 ? o : { ...o, z1 });
  }
  return { wall: { ...out, openings }, cut, removed };
}
/** The wall after its top handle moved `delta` units up: the storey count (storeyCounts) whose top is nearest the
 *  handle (custom geometry editing plan, B4: as many storeys as the user drags up). Gives withStoreys' { wall, cut,
 *  removed }. */
export function raisedWall(wall, delta) {
  const now = storeysOf(wall), want = wallTop(wall) + delta;
  const next = storeyCounts(wall).map(n => [Math.abs(wallTop({ ...wall, storeys: n }) - want), n]).sort((a, b) => a[0] - b[0])[0]?.[1] ?? now;
  return next === now ? { wall, cut: 0, removed: 0 } : withStoreys(wall, next);
}
/** The wall a storey taller (`step` 1) or lower (-1), in the counts its look takes (storeyCounts); null past the ends.
 *  A free-form wall (whose height is its numbers', which take no storeys) has its top a storey of its look higher or
 *  lower, no lower than a storey tall nor taller than WALL.maxStoreys of them. */
export function steppedStoreys(wall, step) {
  if (wall.free === 1) {
    const spec = wallSpec(wall), z1 = wall.z1 + step * spec.storey;
    if (step < 0 ? z1 - wall.z0 < spec.storey - 1e-6 : z1 - wall.z0 > WALL.maxStoreys * spec.storey + 1e-6) return null;
    return withFreeTop(wall, z1);
  }
  const counts = storeyCounts(wall), now = storeysOf(wall);
  const next = step > 0 ? counts.find(n => n > now) : [...counts].reverse().find(n => n < now);
  return next === undefined ? null : withStoreys(wall, next);
}
/** A wall changed from look `old` to the look in `numbers`, its gaps on the new look's bottom: one cut to the old
 *  bottom (a doorway to the floor) is cut to the new one, and none starts below it (a door added before a look whose
 *  bottom is higher had kept the old bottom, and the wall then had no handles: 19 November 2026). */
export function openingsInLook(old, numbers) {
  const was = wallSpec(old).bottom, bottom = wallSpec(numbers).bottom;
  if (!(numbers.openings ?? []).length) return numbers;
  return { ...numbers, openings: numbers.openings.map(o => (o.z0 !== bottom && (o.z0 <= was + 1e-6 || o.z0 < bottom) ? { ...o, z0: bottom } : o)) };
}
/** The storeys a wall changed to another look keeps: one storey when it was one and the new look can be made so; the
 *  new look's own when it stood at its old look's own; else as many as it had (the Build stacks them), in the counts
 *  the new look takes. */
export function storeysInLook(old, numbers) {
  const n = storeysOf(old), spec = wallSpec(numbers);
  if (n === 1 && spec.lower) return 1;
  if (n === wallSpec(old).storeys) return spec.storeys;
  if (spec.lower) return n;
  return Math.min(Math.floor(WALL.maxStoreys / spec.storeys) * spec.storeys, Math.max(spec.storeys, Math.round(n / spec.storeys) * spec.storeys));
}

/** Whether `wall` is numbers this tool makes: tile edges 0 and a whole number of tiles (1 to WALL.maxTiles), 1 to
 *  WALL.maxStoreys storeys, gaps inside it and apart, none taking the whole wall, a whole-number seed. A gap may start
 *  below the wall's bottom: it is cut to the floor, as one at the bottom is (openingEdges; the Build cuts it so too). */
export function toolWall(wall) {
  const finite = v => typeof v === 'number' && Number.isFinite(v);
  if (!wall || wall.x0 !== 0 || !finite(wall.x1) || !Number.isInteger(wall.seed ?? 1)
    || !(wall.storeys === undefined || (Number.isInteger(wall.storeys) && wall.storeys >= 1 && wall.storeys <= WALL.maxStoreys))) return false;
  const tiles = wall.x1 / TILE;
  if (!Number.isInteger(tiles) || tiles < WALL.minTiles || tiles > WALL.maxTiles) return false;
  const list = sortedOpenings(wall.openings ?? []);
  return list.every((o, i) => ['x0', 'x1', 'z0', 'z1'].every(k => finite(o[k])) && o.x0 >= 0 && o.x1 <= wall.x1 && o.x1 > o.x0
    && o.z1 > o.z0 && o.z1 > wallSpec(wall).bottom && o.z1 <= wallTop(wall) && !takesWhole(wall, o) && (i === 0 || list[i - 1].x1 <= o.x0));
}
export const sortedOpenings = list => [...list].sort((a, b) => a.x0 - b.x0 || a.z0 - b.z0);
/** Which of the wall's edges a gap reaches: { bottom (cut to the wall's bottom, through the floor), top (cut through
 *  the wall's top), start, end (cut away to that end) }. */
export function openingEdges(wall, o) {
  const [start, end, bottom, top] = wallSpan(wall);
  return { bottom: o.z0 <= bottom + 1e-6, top: o.z1 >= top - 1e-6, start: o.x0 <= start + 1e-6, end: o.x1 >= end - 1e-6 };
}
/** Whether a gap would take the whole wall away (every edge reached). */
const takesWhole = (wall, o) => Object.values(openingEdges(wall, o)).every(Boolean);
export const tilesOf = wall => Math.round(wall.x1 / TILE);

// ---- drawing: the pose and numbers of a wall dragged out on the ground
const YAWS = [[0, 1, 0], [1, 1, 1], [0, -1, 2], [1, -1, 3]];      // [axis, direction, quarter turns]
/** The wall a drag from `start` to `end` ([x, y] on the ground, game units) draws: from the tile edge nearest the start
 *  to the one nearest the end, along x or y by the drag's longer way, on the tile line nearest the start; at least one
 *  tile (in the drag's direction), at most WALL.maxTiles. `origin`: the tile grid's corner (tile edges at origin +
 *  96k); `template`: the donor's location and rotation (the copy keeps its pitch and roll and turns by quarter turns
 *  from its yaw); `floor`: the height of the floor under the start, where the wall stands (its bottom WALL.bottom
 *  under it). A made wall's height is free: its columns are made for where it stands, so the pose rule's whole
 *  storeys from the donor don't hold it (the donor's height on its own map seldom matches this map's floors).
 *  Gives { location, rotation, wall: { x0: 0, x1, openings: [], seed }, axis, direction, tiles }. */
export function drawnWall(start, end, { origin, template, floor, seed = 1 }) {
  const d = [end[0] - start[0], end[1] - start[1]], axis = Math.abs(d[0]) >= Math.abs(d[1]) ? 0 : 1, across = 1 - axis;
  const edge = (v, k) => origin[k] + round(v - origin[k], TILE);
  const a = edge(start[axis], axis);
  let b = edge(end[axis], axis);
  if (b === a) b = a + TILE * sign(d[axis]);
  const direction = sign(b - a), tiles = Math.min(WALL.maxTiles, Math.round(Math.abs(b - a) / TILE));
  const location = [0, 0, tidy(floor)];
  location[axis] = a; location[across] = edge(start[across], across);
  return { location: location.map(tidy), rotation: wallRotation(template.rotation, axis, direction),
           wall: { x0: 0, x1: tiles * TILE, openings: [], seed }, axis, direction, tiles };
}
/** The room a drag from `start` to `end` draws (custom geometry plan, M3 item 6, D6): the rectangle between the tile
 *  edges nearest them (a click with no drag: one tile; each side at most WALL.maxTiles), its four sides walls running
 *  round it anticlockwise from the corner nearest the start's lower x and y, so each has its first face (the look's
 *  side A) inside; their corners meet, so they join (wallJoins). One doorway, in the middle tile of the side nearest
 *  `camera` ([x, y] on the ground). Gives { walls: [{ location, rotation, wall }] (south, east, north, west),
 *  tiles: [along x, along y], door (the side with the doorway) }. */
export function drawnRoom(start, end, { origin, template, floor, seed = 1, camera = null }) {
  const edge = (v, k) => origin[k] + round(v - origin[k], TILE);
  const span = k => {
    const a = edge(start[k], k);
    let b = edge(end[k], k);
    if (b === a) b = a + TILE * sign(end[k] - start[k]);
    const tiles = Math.min(WALL.maxTiles, Math.round(Math.abs(b - a) / TILE));
    const lo = Math.min(a, a + sign(b - a) * tiles * TILE);
    return [lo, lo + tiles * TILE, tiles];
  };
  const [x0, x1, nx] = span(0), [y0, y1, ny] = span(1);
  const z = tidy(floor);
  // [axis, direction, from corner]: south along +x, east along +y, north along -x, west along -y
  const sides = [[0, 1, [x0, y0]], [1, 1, [x1, y0]], [0, -1, [x1, y1]], [1, -1, [x0, y1]]];
  const walls = sides.map(([axis, direction, at], k) => ({
    location: [tidy(at[0]), tidy(at[1]), z], rotation: wallRotation(template.rotation, axis, direction),
    wall: { x0: 0, x1: (axis === 0 ? nx : ny) * TILE, openings: [], seed: seed + k } }));
  const middles = [[(x0 + x1) / 2, y0], [x1, (y0 + y1) / 2], [(x0 + x1) / 2, y1], [x0, (y0 + y1) / 2]];
  const c = camera ?? [x0, y0 - 1];
  const door = middles.map((m, k) => [Math.hypot(m[0] - c[0], m[1] - c[1]), k]).sort((a, b) => a[0] - b[0])[0][1];
  walls[door].wall = withOpening(walls[door].wall, 'doorway').wall;
  return { walls, tiles: [nx, ny], door };
}
// ---- drawing as the snap setting says (the improvements plan, 3.1): under tile snap as above (tile edges, quarter
// turns, whole tiles); under fine snap the first point on the map grid's steps of 24 from its corner, the bearing in
// steps of 15 degrees and the length in steps of 24; with snap off the exact hit, bearing and length. The numbers are an
// older wall's or slab's (x0 and y0 0), at any size: the drawing makes them free-form pieces (made_free.js freeRequest).
/** A point drawn on the ground under the snap setting: on the grid's steps from its corner `origin`, or as it is. */
export function drawnPoint(p, origin, snap) {
  const step = stepsOf(snap).across;
  return step ? [0, 1].map(k => origin[k] + Math.round((p[k] - origin[k]) / step) * step) : [p[0], p[1]];
}
/** The wall a drag from `start` to `end` draws under the snap setting (drawnWall's form: { location, rotation, wall,
 *  axis, direction, tiles }); tile snap is drawnWall's own. The rotation keeps the donor's pitch and roll, its yaw the
 *  drag's bearing in the angular step; the length at least a step (or 24 with snap off). */
export function drawnWallAt(start, end, { origin, template, floor, seed = 1, snap = 'tile' }) {
  if (snap === 'tile') return drawnWall(start, end, { origin, template, floor, seed });
  const s = stepsOf(snap), a = drawnPoint(start, origin, snap), d = [end[0] - a[0], end[1] - a[1]];
  let bearing = Math.atan2(d[1], d[0]) * 180 / Math.PI;
  if (s.turn) bearing = Math.round(bearing / s.turn) * s.turn;
  const r = bearing * Math.PI / 180, along = d[0] * Math.cos(r) + d[1] * Math.sin(r);
  const least = s.across || 24, length = Math.max(least, Math.min(WALL.maxTiles * TILE, s.across ? stepped(along, s.across) : along));
  const yaw = Math.round(bearing * 65536 / 360);
  return { location: [tidy(a[0]), tidy(a[1]), tidy(floor)], rotation: [Math.trunc(template.rotation[0]), yaw, Math.trunc(template.rotation[2])],
           wall: { x0: 0, x1: tidy(length), openings: [], seed }, axis: null, direction: null, tiles: length / TILE };
}
/** The rectangle a drag draws under the snap setting: [x0, x1, y0, y1] on the ground, its corners drawnPoint's; a click
 *  with no drag a step (a tile with snap off) each way. */
export function drawnRect(start, end, origin, snap) {
  const a = drawnPoint(start, origin, snap), b = drawnPoint(end, origin, snap), least = stepsOf(snap).across || TILE;
  const span = k => (Math.abs(b[k] - a[k]) < 1e-6 ? [a[k], a[k] + least * sign(end[k] - start[k])] : [a[k], b[k]]).sort((p, q) => p - q);
  const [x0, x1] = span(0), [y0, y1] = span(1);
  return [x0, x1, y0, y1].map(tidy);
}
/** The slab a drag draws under the snap setting (drawnSlab's form); tile snap is drawnSlab's own. */
export function drawnSlabAt(start, end, { origin, template, z, seed = 1, look = SLAB_LOOKS[0], snap = 'tile' }) {
  if (snap === 'tile') return drawnSlab(start, end, { origin, template, z, seed, look });
  const [x0, x1, y0, y1] = drawnRect(start, end, origin, snap);
  return { location: [x0, y0, tidy(z)], rotation: wallRotation(template.rotation, 0, 1),
           slab: { x0: 0, x1: tidy(x1 - x0), y0: 0, y1: tidy(y1 - y0), holes: [], seed,
                   ...(look.donor ? { look: { ...look.donor } } : look.id !== SLAB_LOOKS[0].id ? { look: look.id } : {}) },
           tiles: [(x1 - x0) / TILE, (y1 - y0) / TILE] };
}
/** The room a drag draws under the snap setting (drawnRoom's form: four walls anticlockwise from the south, a doorway
 *  in the middle of the side nearest `camera`, where it is a tile long or more); tile snap is drawnRoom's own. */
export function drawnRoomAt(start, end, { origin, template, floor, seed = 1, camera = null, snap = 'tile' }) {
  if (snap === 'tile') return drawnRoom(start, end, { origin, template, floor, seed, camera });
  const [x0, x1, y0, y1] = drawnRect(start, end, origin, snap), z = tidy(floor);
  const sides = [[0, 1, [x0, y0], x1 - x0], [1, 1, [x1, y0], y1 - y0], [0, -1, [x1, y1], x1 - x0], [1, -1, [x0, y1], y1 - y0]];
  const walls = sides.map(([axis, direction, at, length], k) => ({
    location: [tidy(at[0]), tidy(at[1]), z], rotation: wallRotation(template.rotation, axis, direction),
    wall: { x0: 0, x1: tidy(length), openings: [], seed: seed + k } }));
  const middles = [[(x0 + x1) / 2, y0], [x1, (y0 + y1) / 2], [(x0 + x1) / 2, y1], [x0, (y0 + y1) / 2]];
  const c = camera ?? [x0, y0 - 1];
  const door = middles.map((m, k) => [Math.hypot(m[0] - c[0], m[1] - c[1]), k]).sort((p, q) => p[0] - q[0])[0][1];
  const w = walls[door].wall;
  if (w.x1 >= PRESETS.doorway.width) {
    const mid = w.x1 / 2;
    w.openings = [{ x0: tidy(mid - PRESETS.doorway.width / 2), x1: tidy(mid + PRESETS.doorway.width / 2), z0: PRESETS.doorway.z0, z1: PRESETS.doorway.z1 }];
  }
  return { walls, tiles: [(x1 - x0) / TILE, (y1 - y0) / TILE], door };
}
/** The rotation that runs the wall's +x along `axis` in `direction`, a whole number of quarter turns from the donor's. */
export function wallRotation(templateRotation, axis, direction) {
  const turns = YAWS.find(([x, s]) => x === axis && s === direction)[2];
  const base = Math.trunc(templateRotation[1]);
  const k = Math.round((turns * QUARTER - base) / QUARTER);
  return [Math.trunc(templateRotation[0]), base + k * QUARTER, Math.trunc(templateRotation[2])];
}
/** The wall's direction along the ground for a yaw (its +x): [dx, dy], each -1, 0 or 1. */
export function wallDirection(yaw) {
  const t = ((Math.round(yaw / QUARTER) % 4) + 4) % 4;
  return [[1, 0], [0, 1], [-1, 0], [0, -1]][t];
}

// ---- the ends
/** The wall with one end moved `delta` units along it ('x1' the far end, 'x0' the start), in whole tiles, kept to
 *  WALL.minTiles..maxTiles. The openings stay where they are in the world: moving the start shifts them in the wall's
 *  frame, and those the wall no longer holds whole are dropped. Gives { wall, shift (how far the start moved along the
 *  wall), removed (how many openings went) }. */
export function resizedWall(wall, end, delta) {
  const tiles = tilesOf(wall);
  let step = Math.round(delta / TILE);
  if (end === 'x1') step = Math.max(WALL.minTiles - tiles, Math.min(WALL.maxTiles - tiles, step));
  else step = Math.min(tiles - WALL.minTiles, Math.max(tiles - WALL.maxTiles, step));
  const shift = end === 'x0' ? step * TILE : 0, length = end === 'x1' ? (tiles + step) * TILE : (tiles - step) * TILE;
  const moved = (wall.openings ?? []).map(o => ({ ...o, x0: tidy(o.x0 - shift), x1: tidy(o.x1 - shift) }));
  const kept = moved.filter(o => o.x0 >= -1e-6 && o.x1 <= length + 1e-6);
  return { wall: { ...wall, x0: 0, x1: length, openings: kept }, shift, removed: moved.length - kept.length };
}
/** The pose of a wall whose start moved `shift` units along it. */
export function shiftedLocation(location, rotation, shift) {
  const [dx, dy] = wallDirection(rotation[1]);
  return [tidy(location[0] + dx * shift), tidy(location[1] + dy * shift), location[2]];
}

// ---- flip and reshuffle
/** The wall turned round (its two faces swapped) where it stands: its start at its old far end, a half turn of yaw, the
 *  openings mirrored so they stay where they were. Gives { wall, location, rotation }. */
export function flippedWall(wall, location, rotation) {
  if (wall.free === 1) {
    // (a free-form wall turned a half turn about its origin, which stays: its numbers mirrored, x and its faces)
    const openings = sortedOpenings((wall.openings ?? []).map(o => ({ ...o, x0: tidy(-o.x1), x1: tidy(-o.x0) })));
    return { wall: { ...wall, x0: tidy(-wall.x1), x1: tidy(-wall.x0), y0: tidy(-wall.y1), y1: tidy(-wall.y0), openings },
             location: [...location], rotation: [rotation[0], rotation[1] + 2 * QUARTER, rotation[2]] };
  }
  const length = wall.x1;
  const openings = sortedOpenings((wall.openings ?? []).map(o => ({ ...o, x0: tidy(length - o.x1), x1: tidy(length - o.x0) })));
  return { wall: { ...wall, openings }, location: shiftedLocation(location, rotation, length),
           rotation: [rotation[0], rotation[1] + 2 * QUARTER, rotation[2]] };
}
// ---- a wall's faces: what each shows is wall_faces.js's (the wall sides plan and the wall faces from any look plan)
/** The distance between a wall's faces: a free-form wall's numbers', an older wall's its look's (freeRequest's). */
export const wallThickness = wall => (wall?.free === 1 ? wall.y1 - wall.y0 : 2 * wallSpec(wall).through);
/** A material's path in a few words for a button: its name, a construction kit prefix and a blend suffix dropped, its
 *  words split ("TexLibrary_Interiors.Materials.RestInteriorBaseCWhite" → "Rest Interior Base C White"). */
export function materialWords(path) {
  const name = String(path ?? '').split('.').at(-1).replace(/_(BLEND|Blend|blend)$/, '').replace(/^(ComKit|CK)(?=[A-Z])/, '');
  return name.replace(/[_-]+/g, ' ').replace(/([a-z0-9])([A-Z])/g, '$1 $2').replace(/([A-Z]+)([A-Z][a-z])/g, '$1 $2')
    .replace(/\s+/g, ' ').trim() || 'its material';
}

/** Another break pattern: a new seed (from `pick`, a number from 0 to 1), never the old one. */
export function reshuffled(wall, pick = Math.random()) {
  let seed = 1 + Math.floor(pick * 999999);
  if (seed === (wall.seed ?? 1)) seed = seed % 999999 + 1;
  return { ...wall, seed };
}

// ---- openings
/** The wall with a new opening of `kind` ('doorway' or 'window', the preset's size) in the free tile nearest its
 *  middle; null when no tile is free. The tiles are whole tiles from the wall's origin that it holds whole: a
 *  free-form wall's span runs from x0, which a drag of its start or a flip leaves anywhere (-2013.5 to 0, say), an
 *  older wall's from 0. Gives { wall, index } (its index in the wall's sorted openings). */
export function withOpening(wall, kind) {
  const preset = PRESETS[kind], [start, end] = wallSpan(wall), list = wall.openings ?? [];
  const first = Math.ceil(start / TILE - 1e-6), last = Math.floor(end / TILE + 1e-6);
  const tiles = Array.from({ length: Math.max(0, last - first) }, (_, i) => first + i);
  const free = k => !list.some(o => o.x0 < (k + 1) * TILE - 1e-6 && o.x1 > k * TILE + 1e-6);
  const middle = (start + end) / 2;
  const order = tiles.filter(free).sort((a, b) => Math.abs((a + 0.5) * TILE - middle) - Math.abs((b + 0.5) * TILE - middle) || a - b);
  if (!order.length) return null;
  const k = order[0], o = { x0: k * TILE, x1: k * TILE + preset.width, z0: preset.z0, z1: preset.z1 };
  const openings = sortedOpenings([...list, o]);
  return { wall: { ...wall, openings }, index: openings.indexOf(o) };
}
/** The wall without opening `index` (of its sorted openings). */
export function withoutOpening(wall, index) {
  return { ...wall, openings: sortedOpenings(wall.openings ?? []).filter((_, i) => i !== index) };
}
/** A gap's handles: its middle (slides it along the wall), its two sides, its top and its bottom. */
export const openingParts = () => ['middle', 'x0', 'x1', 'z1', 'z0'];
/** The wall with one part of gap `index` moved `delta` units (along the wall for the middle and sides, up for the top
 *  and bottom), the distance moved in steps of `along` and `up` (the editor's snap, snap_steps.js: 0 when it is off, so
 *  the handles move smoothly). The gap stays off its neighbours, at least OPENING.width wide (a tile when it moves by
 *  whole tiles) and OPENING.height tall, and reaches the wall's edges: a side to the wall's end, the bottom at or under
 *  the floor to the wall's bottom (its handle stands on the floor), the top past topMostOf(wall) through the wall's
 *  top. One part moved to the last edge a gap hasn't reached stops short of it (topMostOf, OPENING.sill, a side a step
 *  in, the gap at least OPENING.width wide): a gap never takes the whole wall. Gives the wall. */
export function movedOpening(wall, index, part, delta, { along = TILE, up = OPENING.fine } = {}) {
  const list = sortedOpenings(wall.openings ?? []);
  if (!list[index]) return wall;
  const o = { ...list[index] };
  const [start, end, bottom, top] = wallSpan(wall), topMost = gapTopMost(wall);
  // (a free-form wall's floor is 0 over its origin, as an older wall's: its bottom z0 may be under or over it)
  const floor = wall.free === 1 ? Math.max(0, bottom) : 0;
  const before = index > 0 ? list[index - 1].x1 : start, after = index < list.length - 1 ? list[index + 1].x0 : end;
  const least = along >= TILE ? TILE : OPENING.width;
  if (part === 'middle') {
    // (`delta` [along, up]: the middle handle drags in the wall's plane, 19 November 2026; a number: along)
    const [dx, dz] = Array.isArray(delta) ? delta : [delta, 0];
    const width = o.x1 - o.x0;
    let x0 = o.x0 + stepped(dx, along);
    x0 = Math.max(before, Math.min(after - width, x0));
    o.x0 = tidy(x0); o.x1 = tidy(x0 + width);
    // up and down its height kept, from the floor (a doorway's bottom is the floor) to the highest a gap's top goes
    // under the wall's top; at the floor it is cut to the wall's bottom (a doorway), off it a window. One cut through
    // the wall's top stays where it is up and down.
    const lo = Math.max(floor, o.z0), height = o.z1 - lo, most = topMost;
    if (dz && o.z1 < top - 1e-6 && height <= most + 1e-6) {
      const z0 = Math.max(floor, Math.min(most - height, lo + stepped(dz, up)));
      o.z0 = z0 <= floor + 1e-6 ? bottom : tidy(z0);
      o.z1 = tidy(z0 + height);
    }
  } else if (part === 'x0') {
    o.x0 = tidy(Math.max(before, Math.min(o.x1 - least, o.x0 + stepped(delta, along))));
  } else if (part === 'x1') {
    o.x1 = tidy(Math.min(after, Math.max(o.x0 + least, o.x1 + stepped(delta, along))));
  } else if (part === 'z1') {
    const v = Math.max(Math.max(floor, o.z0) + OPENING.height, o.z1 + stepped(delta, up));
    o.z1 = v > topMost + 1e-6 ? top : tidy(v);
  } else if (part === 'z0') {
    const v = Math.min(o.z1 - OPENING.height, Math.max(floor, o.z0) + stepped(delta, up));
    o.z0 = v <= floor + 1e-6 ? bottom : tidy(v);
  }
  if (takesWhole(wall, o)) {
    // (a side stops a step in, and the gap keeps at least OPENING.width: on a one-tile wall moved by whole tiles, the
    // side stays where it was rather than the gap closing up; review finding 32)
    const was = list[index];
    if (part === 'z1') o.z1 = topMost;
    else if (part === 'z0') o.z0 = floor + OPENING.sill;
    else if (part === 'x0') {
      const most = Math.min(start + least, o.x1 - OPENING.width);
      o.x0 = tidy(was.x0 > start ? Math.min(most, was.x0) : most);
    } else if (part === 'x1') {
      const least1 = Math.max(end - least, o.x0 + OPENING.width);
      o.x1 = tidy(was.x1 < end ? Math.max(least1, was.x1) : least1);
    } else return wall;
  }
  const openings = list.map((p, i) => (i === index ? o : p));
  return { ...wall, openings };
}

// ---- what an opening does in play
/** Where the game's lines between tiles' centres cross a made wall (the improvements plan, 4.6; made_edits.py
 *  grid_crossings is the twin): the places along it in its frame where it crosses a line x = origin x + 96 (i + 0.5)
 *  or y = origin y + 96 (j + 0.5) of the map's tile grid (its corner `origin`), between its ends, sorted; the rounded
 *  rotator's yaw. */
export function gridCrossings(location, rotation, wall, origin) {
  const yaw = Math.round(rotation[1]) * 2 * Math.PI / 65536, d = [Math.cos(yaw), Math.sin(yaw)], out = [];
  for (const k of [0, 1]) {
    if (Math.abs(d[k]) < 1e-9) continue;
    const [a, b] = [location[k] + d[k] * wall.x0, location[k] + d[k] * wall.x1].sort((p, q) => p - q);
    const first = Math.ceil((a - origin[k]) / TILE - 0.5 - 1e-9), last = Math.floor((b - origin[k]) / TILE - 0.5 + 1e-9);
    for (let i = first; i <= last; i++) out.push(Math.round((origin[k] + TILE * (i + 0.5) - location[k]) / d[k] * 1e6) / 1e6);
  }
  return out.filter(x => wall.x0 - 1e-6 <= x && x <= wall.x1 + 1e-6).sort((p, q) => p - q);
}
/** Where a free-form wall stands over a tile's middle, so takes that tile (F-146; made_edits.py row_tiles is the twin):
 *  of the places gridCrossings gives, those where its solid, measured along the crossing line, meets WALL_ROOM's box
 *  round the centre of a tile on that line, the wall as high as that box. A wall on a tile edge stands over none. */
export function rowTiles(location, rotation, wall, origin) {
  if (!(wall.z0 < WALL_ROOM.z[1] && wall.z1 > WALL_ROOM.z[0])) return [];
  const yaw = Math.round(rotation[1]) * 2 * Math.PI / 65536, d = [Math.cos(yaw), Math.sin(yaw)], h = WALL_ROOM.half, out = [];
  for (const k of [0, 1]) {
    if (Math.abs(d[k]) < 1e-9) continue;
    const j = 1 - k, [a, b] = [location[k] + d[k] * wall.x0, location[k] + d[k] * wall.x1].sort((p, q) => p - q);
    const first = Math.ceil((a - origin[k]) / TILE - 0.5 - 1e-9), last = Math.floor((b - origin[k]) / TILE - 0.5 + 1e-9);
    for (let i = first; i <= last; i++) {
      const t = Math.round((origin[k] + TILE * (i + 0.5) - location[k]) / d[k] * 1e6) / 1e6;
      if (!(wall.x0 - 1e-6 <= t && t <= wall.x1 + 1e-6)) continue;
      // (the crossing on the wall's centre line, and its faces, along the crossing line)
      const at = location[j] + d[j] * t, [lo, hi] = [wall.y0, wall.y1].map(f => at + (k === 0 ? 1 : -1) * f / d[k]).sort((p, q) => p - q);
      const m = Math.floor((at - origin[j]) / TILE);
      if ([m - 1, m, m + 1].some(q => { const c = origin[j] + TILE * (q + 0.5); return Math.min(hi, c + h) - Math.max(lo, c - h) > 0; })) out.push(t);
    }
  }
  return out.sort((p, q) => p - q);
}
/** Whether the opening `o` leaves room to stand in the tile whose centre is `c` along the wall (WALL_ROOM's box clear;
 *  made_edits.py room_left). */
const roomLeft = (o, c) => o.z0 <= WALL_ROOM.z[0] && o.z1 >= WALL_ROOM.z[1] && o.x0 <= c - WALL_ROOM.half && o.x1 >= c + WALL_ROOM.half;
/** The centres along the wall (in its frame) of the tiles whose centre line passes through the opening: `centres`
 *  where the lines cross it (gridCrossings, a free-form wall's), or a tile's middle every 96 from 0 (an older wall). */
const centresThrough = (wall, o, centres = null) => (centres ?? [...Array(tilesOf(wall)).keys()].map(k => (k + 0.5) * TILE))
  .filter(c => c > o.x0 + 1 && c < o.x1 - 1);
/** What the game does at an opening, by its sweeps at the tile centres it spans: { tiles, walk, climb, sight, cover
 *  ('none' | 'low' | 'high' | 'whole': the wall's own cover at those tiles) }. `climb`: units vault through it, as
 *  through the game's windows: the wall under it is low cover, and the game gives a low-cover tile its ClimbOver
 *  (EXP-73, F-126). `centres`: as centresThrough's. `taken`: the crossings where the wall stands over a tile's middle
 *  (rowTiles, F-146): there the opening's tile is the wall's own, free to stand in and walk through when it leaves room
 *  (roomLeft), else taken, and no unit vaults through it; `inside` true when every tile through it is such a tile. */
export function openingPlay(wall, o, centres = null, taken = null) {
  const through = centresThrough(wall, o, centres), tiles = through.length;
  const spans = (a, b) => o.z0 < a && o.z1 > b;
  if (!tiles) return { tiles, walk: false, climb: false, sight: false, cover: 'whole' };
  const coverHit = !spans(SWEEP.cover[0], SWEEP.cover[1]), highHit = !spans(SWEEP.high[0], SWEEP.high[1]);
  const walk = spans(SWEEP.walk - SWEEP.half, SWEEP.walk + SWEEP.half), cover = !coverHit ? 'none' : highHit ? 'high' : 'low';
  const sight = spans(SWEEP.sight - SWEEP.half, SWEEP.sight + SWEEP.half);
  const inside = through.filter(c => (taken ?? []).includes(c));
  if (!inside.length) return { tiles, walk, climb: !walk && cover === 'low', sight, cover };
  const edge = inside.length < tiles, walked = (edge && walk) || inside.some(c => roomLeft(o, c));
  return { tiles, walk: walked, climb: edge && !walked && cover === 'low', sight, cover, ...(edge ? {} : { inside: true }) };
}
const size = v => (v % TILE === 0 ? `${plural(v / TILE, 'tile')} wide` : `${Math.round(v)} wide`);
/** A gap in words, for the piece panel's list: "Gap, 1 tile wide, from 8 over the floor to 160", "Gap, 1 tile wide,
 *  from the wall's bottom to its top, at its end". */
export function openingWords(o, wall) {
  const e = openingEdges(wall, o), ends = [e.start && 'its start', e.end && 'its end'].filter(Boolean);
  const from = e.bottom ? 'from the wall\'s bottom' : `from ${Math.round(o.z0)} over the floor`;
  return `Gap, ${size(o.x1 - o.x0)}, ${from} to ${e.top ? 'its top' : Math.round(o.z1)}${ends.length ? `, at ${ends.join(' and ')}` : ''}`;
}
/** What the game does there, in a sentence or two (`door`: a door stands in it; `centres` and `taken` as openingPlay's). */
export function playWords(wall, o, { door = false, centres = null, taken = null } = {}) {
  const p = openingPlay(wall, o, centres, taken);
  if (!p.tiles) return 'No tile\'s centre line passes through it: units can\'t walk or see through it, and the wall gives cover there as if whole.';
  const out = [];
  const cover = { none: 'it gives no cover', low: 'the wall under it gives low cover', high: 'the wall under it gives high cover' }[p.cover];
  // (the wall stands over the tile's middle, F-146: the tile is no one's, and no unit vaults through it)
  if (p.inside && !p.walk) return `Its tile is taken, as the wall stands over the tile's middle: no one stands in it or goes through it; units ${p.sight ? 'see and shoot through it' : 'don\'t see through it'}; ${cover}.`;
  out.push(p.inside ? 'units stand in its tile and walk through it' : p.walk ? 'units walk through it' : p.climb ? 'units climb through it' : 'units can\'t walk through it');
  out.push(p.sight ? 'see and shoot through it' : 'don\'t see through it');
  let words = `${out.join(', ')}; ${cover}.`;
  if (p.walk && p.cover === 'none' && !door) words += ' A unit in a gap with no door has cover toward its sides: put a door in it (a door from the Add panel), as the game\'s doorways have.';
  return words[0].toUpperCase() + words.slice(1);
}
/** A free-form wall standing over tiles' middles (rowTiles' answer), in words for its section, as the compiler's
 *  wall-in-row note says it; null when it stands over none. */
export function rowWords(wall, taken) {
  if (!taken?.length) return null;
  const n = taken.length, held = taken.filter(c => !(wall.openings ?? []).some(o => roomLeft(o, c))).length;
  return `It stands over the middle of ${plural(n, 'tile')}, not on the tile edges: it takes ${held === n ? (n === 1 ? 'it' : 'them') : `${held} of them`} `
    + `(no one stands there${held === n ? '' : ', its gaps that leave room to stand excepted'}), and gives cover to the tiles either side, `
    + 'as a wall on a tile edge gives its two neighbours.';
}
// ---- joints (custom geometry plan, M3 item 2; made_edits.py wall_joins is the twin)
// An end's style for its solid (frac_wall.END_INSETS: how far in from its tile edge it stops) and how it meets: the
// game's inside walls stop square 8 short of a wall they meet (a T's stem, as a free end); at an L one runs through to
// the other's far face and the other butts on its face; end to end both reach the line (research/evidence/wall-joints.py).
export const END_INSETS = { free: WALL.endInset, line: 0, through: -8 };
/** A wall's end styles' insets by its look (frac_wall.end_insets): a free end its endInset, 'line' on the tile edge,
 *  'through' its faces' half thickness past it. */
export const endInsetsOf = wall => { const spec = wallSpec(wall); return { free: spec.endInset, line: 0, through: -spec.through }; };
const JOIN_REACH = 1, JOIN_FLOOR = 32;
/** Where made walls meet: `walls` [{ key, location, rotation, wall }] gives { key: { ends: [the x0 end's style, the x1
 *  end's] ('free' | 'through' | 'line'), joins: [{ end (0 | 1), how ('corner' (runs through) | 'butt' | 'line' |
 *  'stem'), other (key) }] } }. The rule is compiler.wall_joins's, word for word. */
export function wallJoins(walls) {
  const info = [], out = {};
  for (const w of walls) {
    out[w.key] = { ends: ['free', 'free'], joins: [] };
    const [p, yawRaw, r] = w.rotation;
    if (Math.round(p) % 65536 || Math.round(r) % 65536) continue;
    const yaw = yawRaw * 2 * Math.PI / 65536, d = [Math.cos(yaw), Math.sin(yaw)];
    const x0 = w.wall.x0, x1 = w.wall.x1, top = wallTop(w.wall);
    info.push({ key: w.key, d, x0, x1, p: [x0, x1].map(x => [w.location[0] + d[0] * x, w.location[1] + d[1] * x]),
                z: [w.location[2] + wallSpec(w.wall).bottom, w.location[2] + top], height: top, length: x1 - x0, loc: [w.location[0], w.location[1]] });
  }
  const floor = (a, b) => Math.min(a.z[1], b.z[1]) - Math.max(a.z[0], b.z[0]) > JOIN_FLOOR;
  const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
  const through = (pt, b) => {
    const vx = pt[0] - b.loc[0], vy = pt[1] - b.loc[1], t = vx * b.d[0] + vy * b.d[1];
    return Math.abs(b.d[0] * vy - b.d[1] * vx) <= JOIN_REACH && b.x0 + JOIN_REACH < t && t < b.x1 - JOIN_REACH;
  };
  const leaving = (w, m) => {
    const [dx, dy] = m === 0 ? w.d : [-w.d[0], -w.d[1]];
    return Math.abs(dx) > Math.abs(dy) ? (dx > 0.5 ? 0 : 2) : (dy > 0.5 ? 1 : 3);
  };
  const done = new Set();
  info.forEach((a, i) => {
    for (const k of [0, 1]) {
      if (done.has(`${i}:${k}`)) continue;
      const pt = a.p[k], ends = [];
      info.forEach((b, j) => { for (const m of [0, 1]) if ((j === i || floor(a, b)) && dist(b.p[m], pt) <= JOIN_REACH) ends.push([j, m]); });
      ends.forEach(([j, m]) => done.add(`${j}:${m}`));
      const passes = info.map((b, j) => j).filter(j => j !== i && floor(a, info[j]) && through(pt, info[j]));
      if (ends.length < 2 && !passes.length) continue;
      const style = [];
      if (passes.length) {
        for (const [j, m] of ends) style.push([j, m, 'free', 'stem', info[passes[0]].key]);
      } else {
        const by = new Map();
        for (const [j, m] of ends) { const q = leaving(info[j], m); by.set(q, [...(by.get(q) ?? []), [j, m]]); }
        if ([...by.values()].some(v => v.length > 1)) continue;
        const pairs = [0, 1].filter(q => by.has(q) && by.has(q + 2));
        if (pairs.length) {
          const line = pairs[0], [ja, ma] = by.get(line)[0], [jb, mb] = by.get(line + 2)[0];
          style.push([ja, ma, 'line', 'line', info[jb].key], [jb, mb, 'line', 'line', info[ja].key]);
          for (const q of line === 0 ? [1, 3] : [0, 2]) if (by.has(q)) { const [j, m] = by.get(q)[0]; style.push([j, m, 'free', 'stem', info[ja].key]); }
        } else if (ends.length === 2) {
          let [[ja, ma], [jb, mb]] = ends;
          const rank = w => [w.height, w.length, Math.abs(w.d[0]) > Math.abs(w.d[1]) ? 1 : 0];
          const less = (x, y) => { for (let n = 0; n < 3; n++) if (x[n] !== y[n]) return x[n] < y[n]; return false; };
          if (less(rank(info[ja]), rank(info[jb]))) [[ja, ma], [jb, mb]] = [[jb, mb], [ja, ma]];
          style.push([ja, ma, 'through', 'corner', info[jb].key], [jb, mb, 'free', 'butt', info[ja].key]);
        }
      }
      for (const [j, m, shape, how, other] of style) {
        const rec = out[info[j].key];
        rec.ends[m] = shape;
        rec.joins.push({ end: m, how, other });
      }
    }
  });
  return out;
}
// ---- free-form walls meeting at any angle (the custom geometry improvements plan, 4.7, D7 and D10; made_edits.py
// free_wall_joins is the twin, tools/editor/tests/free_join_cases.json the cases both pass): two ends within the join's
// reach are each cut on the one upright plane through the corner (the line from where their inner faces cross to
// where their outer faces cross), right angles too; two ends in line meet end to end; an end on another wall's line
// between its ends stops against that wall's near face, leaning along it, as ends do against a pair in line. Under
// MITRE_LEAST degrees, or three or more ends at a point with no two in line, ends meet square (left free). An end is a
// style ('free', 'line') or { inset, lean } (the frac_wall free form's). The angle is the rounded rotator's.
export const MITRE_LEAST = 30;
const IN_LINE = Math.cos(179 * Math.PI / 180);
const tidy6 = v => { const r = Math.round(v * 1e6) / 1e6; return r === 0 ? 0 : r; };
const freeFrame = w => {
  const yaw = Math.round(w.rotation[1]) * 2 * Math.PI / 65536, d = [Math.cos(yaw), Math.sin(yaw)];
  return { o: [Number(w.location[0]), Number(w.location[1])], d, n: [-d[1], d[0]] };
};
function meet(p, u, q, v) {
  const det = u[0] * -v[1] - u[1] * -v[0];
  if (Math.abs(det) < 1e-9) return null;
  const rx = q[0] - p[0], ry = q[1] - p[1], s = (rx * -v[1] - ry * -v[0]) / det;
  return [p[0] + s * u[0], p[1] + s * u[1]];
}
function endOn(a, k, [q, v], least = MITRE_LEAST) {
  const { o, d, n } = a.frame, cx = meet(o, d, q, v);
  if (!cx) return 'free';
  const across = v[0] * n[0] + v[1] * n[1];
  if (Math.abs(across) < Math.sin(least * Math.PI / 180) - 1e-9) return 'free';
  const xc = (cx[0] - o[0]) * d[0] + (cx[1] - o[1]) * d[1], lean = (v[0] * d[0] + v[1] * d[1]) / across;
  return { inset: tidy6(k === 1 ? a.x1 - xc : xc - a.x0), lean: tidy6(lean) };
}
const faceLine = (w, y) => [[w.frame.o[0] + y * w.frame.n[0], w.frame.o[1] + y * w.frame.n[1]], w.frame.d];
const away = (w, k) => (k === 0 ? w.frame.d : [-w.frame.d[0], -w.frame.d[1]]);
/** Where free-form walls meet: `walls` [{ key, location, rotation, wall }] gives { key: { ends: [x0's, x1's] ('free',
 *  'line' or { inset, lean }), joins: [{ end, how ('mitre' | 'line' | 'stem'), other }] } }; level walls only. */
export function freeWallJoins(walls) {
  const info = [], out = {};
  for (const w of walls) {
    out[w.key] = { ends: ['free', 'free'], joins: [] };
    const [p, , r] = w.rotation;
    if (Math.round(p) % 65536 || Math.round(r) % 65536) continue;
    const frame = freeFrame(w), n = w.wall, x0 = Number(n.x0), x1 = Number(n.x1);
    info.push({ key: w.key, frame, x0, x1, y0: Number(n.y0), y1: Number(n.y1),
                p: [x0, x1].map(x => [frame.o[0] + frame.d[0] * x, frame.o[1] + frame.d[1] * x]),
                z: [Number(w.location[2]) + Number(n.z0), Number(w.location[2]) + Number(n.z1)] });
  }
  const floor = (a, b) => Math.min(a.z[1], b.z[1]) - Math.max(a.z[0], b.z[0]) > JOIN_FLOOR;
  const passes = (pt, b) => {
    const { o, d } = b.frame, vx = pt[0] - o[0], vy = pt[1] - o[1], t = vx * d[0] + vy * d[1];
    return Math.abs(d[0] * vy - d[1] * vx) <= JOIN_REACH && b.x0 + JOIN_REACH < t && t < b.x1 - JOIN_REACH;
  };
  const nearFace = (c, a, k) => { const v = away(a, k), n = c.frame.n; return faceLine(c, v[0] * n[0] + v[1] * n[1] > 0 ? c.y1 : c.y0); };
  const put = (j, m, end, how, other) => { const rec = out[info[j].key]; rec.ends[m] = end; rec.joins.push({ end: m, how, other: info[other].key }); };
  const dot = (u, v) => u[0] * v[0] + u[1] * v[1];
  const done = new Set();
  info.forEach((a, i) => {
    for (const k of [0, 1]) {
      if (done.has(`${i}:${k}`)) continue;
      const pt = a.p[k], ends = [];
      info.forEach((b, j) => { for (const m of [0, 1]) if ((j === i || floor(a, b)) && Math.hypot(b.p[m][0] - pt[0], b.p[m][1] - pt[1]) <= JOIN_REACH) ends.push([j, m]); });
      ends.forEach(([j, m]) => done.add(`${j}:${m}`));
      const through = info.map((b, j) => j).filter(j => j !== i && floor(a, info[j]) && passes(pt, info[j]));
      if (through.length) {
        for (const [j, m] of ends) { const end = endOn(info[j], m, nearFace(info[through[0]], info[j], m)); if (end !== 'free') put(j, m, end, 'stem', through[0]); }
        continue;
      }
      if (ends.length < 2) continue;
      let pair = null;
      for (let x = 0; x < ends.length && !pair; x++) for (let y = x + 1; y < ends.length && !pair; y++)
        if (dot(away(info[ends[x][0]], ends[x][1]), away(info[ends[y][0]], ends[y][1])) <= IN_LINE) pair = [ends[x], ends[y]];
      if (pair) {
        const [[ja, ma], [jb, mb]] = pair;
        put(ja, ma, 'line', 'line', jb); put(jb, mb, 'line', 'line', ja);
        for (const [j, m] of ends) {
          if ((j === ja && m === ma) || (j === jb && m === mb)) continue;
          const end = endOn(info[j], m, nearFace(info[ja], info[j], m));
          if (end !== 'free') put(j, m, end, 'stem', ja);
        }
        continue;
      }
      if (ends.length !== 2) continue;
      const [[ja, ma], [jb, mb]] = ends, A = info[ja], B = info[jb], u = away(A, ma), v = away(B, mb);
      const angle = Math.acos(Math.max(-1, Math.min(1, dot(u, v)))) * 180 / Math.PI;
      if (angle < MITRE_LEAST || ja === jb) continue;
      const [inA, outA] = dot(v, A.frame.n) > 0 ? [A.y1, A.y0] : [A.y0, A.y1];
      const [inB, outB] = dot(u, B.frame.n) > 0 ? [B.y1, B.y0] : [B.y0, B.y1];
      const inner = meet(...faceLine(A, inA), ...faceLine(B, inB)), outer = meet(...faceLine(A, outA), ...faceLine(B, outB));
      if (!inner || !outer) continue;
      const len = Math.hypot(outer[0] - inner[0], outer[1] - inner[1]);
      if (len < 1e-9) continue;
      const plane = [inner, [(outer[0] - inner[0]) / len, (outer[1] - inner[1]) / len]];
      put(ja, ma, endOn(A, ma, plane, MITRE_LEAST / 2), 'mitre', jb);
      put(jb, mb, endOn(B, mb, plane, MITRE_LEAST / 2), 'mitre', ja);
    }
  });
  return out;
}
/** Join ends (the improvements plan, 4.2): two free-form walls ({ location, rotation, wall }) with each the end nearer
 *  where their lines cross brought there, so they meet in a corner (freeWallJoins then mitres it). Each wall's origin
 *  stays where it is (D1): only that end's number changes. Walls in line have their two nearest ends brought to the
 *  middle between them. null when they run alongside apart, or a wall would be left shorter than a unit. Gives
 *  [wall a's numbers, wall b's]. */
export function joinedEnds(a, b) {
  const fa = freeFrame(a), fb = freeFrame(b);
  const along = (f, p) => (p[0] - f.o[0]) * f.d[0] + (p[1] - f.o[1]) * f.d[1];
  const at = (f, x) => [f.o[0] + f.d[0] * x, f.o[1] + f.d[1] * x];
  let xa, xb;
  const cross = meet(fa.o, fa.d, fb.o, fb.d);
  if (cross) { xa = along(fa, cross); xb = along(fb, cross); }
  else {
    // in line (or alongside): the nearest two ends to the middle between them, if on one line
    const off = Math.abs((fb.o[0] - fa.o[0]) * fa.n[0] + (fb.o[1] - fa.o[1]) * fa.n[1]);
    if (off > JOIN_REACH) return null;
    let best = null;
    for (const ka of [0, 1]) for (const kb of [0, 1]) {
      const pa = at(fa, a.wall[`x${ka}`]), pb = at(fb, b.wall[`x${kb}`]), d = Math.hypot(pa[0] - pb[0], pa[1] - pb[1]);
      if (!best || d < best.d) best = { d, mid: [(pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2] };
    }
    xa = along(fa, best.mid); xb = along(fb, best.mid);
  }
  const moved = (w, x) => {
    const n = w.wall, k = Math.abs(n.x0 - x) <= Math.abs(n.x1 - x) ? 'x0' : 'x1';
    const out = { ...n, [k]: tidy6(x) };
    return out.x1 - out.x0 >= 1 - 1e-9 ? out : null;
  };
  const na = moved(a, xa), nb = moved(b, xb);
  return na && nb ? [na, nb] : null;
}
/** Where made walls meet, older and free-form alike (made_edits.py made_wall_joins): the free-form walls' ends among
 *  themselves by freeWallJoins, every other end by wallJoins (a corner with a wall of an older version keeps it). */
export function madeWallJoins(walls) {
  const old = wallJoins(walls), free = freeWallJoins(walls.filter(w => w.wall?.free === 1)), out = {};
  for (const w of walls) {
    const o = old[w.key], f = free[w.key];
    if (!f) { out[w.key] = o; continue; }
    const ends = [...f.ends], joins = [...f.joins];
    for (const j of o.joins) {
      if (f.joins.some(x => x.end === j.end)) continue;
      const other = walls.find(x => x.key === j.other);
      if (other && other.wall?.free !== 1) { ends[j.end] = o.ends[j.end]; joins.push(j); }
    }
    out[w.key] = { ends, joins };
  }
  return out;
}
// ---- posts at the joints of made walls (the holding floors plan, Part D; tools/editor/wall_posts.py is the twin, the
// join case files the cases both pass): where separate made walls meet, each keeps a strip of itself by the joint that
// no blast breaks in battle. A strip is [a, b] along the wall's own x, through its thickness and height: at an L each
// wall's runs POST.length from where the walls' outer faces cross; at a T the stem's from the far face of the wall it
// meets, and that wall (and one in line with it there) gets one round the stem's footprint on its middle line,
// POST.length wide or the footprint's width; two walls crossing between their ends (their middle lines crossing
// strictly between both walls' ends, at POST.crossLeast degrees or more, neither joined to the other nor with an end
// of each within POST.reach) each get one round the other's footprint; three or more ends at a point on one storey
// with no join among them each one from its end, each end asking of the ends on its own storey. None end to end, at a
// free end or between a split wall's pieces; a wall whose request has posts false has none of its own.
export const POST = { length: 32, reach: 1, floor: 32, crossLeast: 30, least: 1, solidLeast: 1e-3 };
const POST_IN_LINE = Math.cos(Math.PI / 180);
const tidyPost = v => { const r = Math.round(v * 1e6) / 1e6; return r === 0 ? 0 : r; };
function postInfo(w) {
  const [p, yawRaw, r] = w.rotation;
  if (Math.round(p) % 65536 || Math.round(r) % 65536) return null;
  const n = w.wall, yaw = Math.round(yawRaw) * 2 * Math.PI / 65536, d = [Math.cos(yaw), Math.sin(yaw)];
  const o = [Number(w.location[0]), Number(w.location[1])], free = n.free === 1, spec = wallSpec(n);
  const [y0, y1] = free ? [Number(n.y0), Number(n.y1)] : [-spec.through, spec.through];
  const z = Number(w.location[2]), [bottom, top] = free ? [Number(n.z0), Number(n.z1)] : [spec.bottom, wallTop(n)];
  const x0 = Number(n.x0), x1 = Number(n.x1);
  return { key: w.key, o, d, n: [-d[1], d[0]], x0, x1, y0, y1, z: [z + bottom, z + top],
           p: [x0, x1].map(x => [o[0] + d[0] * x, o[1] + d[1] * x]), own: w.posts !== false };
}
const pdot = (u, v) => u[0] * v[0] + u[1] * v[1];
const palong = (w, p) => (p[0] - w.o[0]) * w.d[0] + (p[1] - w.o[1]) * w.d[1];
const pacross = (w, p) => (p[0] - w.o[0]) * w.n[0] + (p[1] - w.o[1]) * w.n[1];
const pface = (w, y) => [[w.o[0] + y * w.n[0], w.o[1] + y * w.n[1]], w.d];
const pmiddle = w => pface(w, (w.y0 + w.y1) / 2);
const paway = (w, k) => (k === 0 ? w.d : [-w.d[0], -w.d[1]]);
const pfloor = (a, b) => Math.min(a.z[1], b.z[1]) - Math.max(a.z[0], b.z[0]) > POST.floor;
const onLine = (w, p) => Math.abs(pacross(w, p)) <= POST.reach && w.x0 - POST.reach <= palong(w, p) && palong(w, p) <= w.x1 + POST.reach;
const endStrip = (k, c) => (k === 1 ? [c - POST.length, c] : [c, c + POST.length]);
function cornerStrip(a, k, b) {
  const m = Math.hypot(b.p[0][0] - a.p[k][0], b.p[0][1] - a.p[k][1]) <= Math.hypot(b.p[1][0] - a.p[k][0], b.p[1][1] - a.p[k][1]) ? 0 : 1;
  const u = paway(a, k), v = paway(b, m);
  const corner = meet(...pface(a, pdot(v, a.n) > 0 ? a.y0 : a.y1), ...pface(b, pdot(u, b.n) > 0 ? b.y0 : b.y1));
  return corner ? endStrip(k, palong(a, corner)) : null;
}
function stemStrip(s, k, t) {
  const x = meet(s.o, s.d, ...pface(t, pdot(paway(s, k), t.n) > 0 ? t.y0 : t.y1));
  return x ? endStrip(k, palong(s, x)) : null;
}
function footprintStrip(w, s) {
  const a = meet(...pface(s, s.y0), ...pmiddle(w)), b = meet(...pface(s, s.y1), ...pmiddle(w));
  if (!a || !b) return null;
  const [lo, hi] = [palong(w, a), palong(w, b)].sort((x, y) => x - y), mid = (lo + hi) / 2, half = Math.max(POST.length / 2, (hi - lo) / 2);
  return [mid - half, mid + half];
}
/** Strips sorted, those that overlap or touch made one, each number to a millionth (wall_posts.merged). */
export function mergedStrips(strips) {
  const out = [];
  for (const [a, b] of [...strips].sort((x, y) => x[0] - y[0] || x[1] - y[1])) {
    if (out.length && a <= out[out.length - 1][1] + 1e-6) out[out.length - 1][1] = Math.max(out[out.length - 1][1], b);
    else out.push([a, b]);
  }
  return out.map(([a, b]) => [tidyPost(a), tidyPost(b)]);
}
/** The strips of made walls ([{ key, location, rotation, wall, posts (false: none of its own) }]) where they meet
 *  (`joins`: madeWallJoins of the same walls): { key: [[a, b]] as found (wall_posts.made_wall_posts) }. */
export function madeWallPosts(walls, joins) {
  const info = walls.map(postInfo).filter(Boolean), byKey = new Map(info.map(i => [i.key, i])), found = {};
  for (const w of walls) found[w.key] = [];
  const put = (w, strip) => { if (strip && w.own) found[w.key].push(strip); };
  for (const a of info) {
    for (const j of joins[a.key]?.joins ?? []) {
      const b = byKey.get(j.other);
      if (!b) continue;
      if (['corner', 'butt', 'mitre'].includes(j.how)) put(a, cornerStrip(a, j.end, b));
      else if (j.how === 'stem') {
        put(a, stemStrip(a, j.end, b));
        const pt = a.p[j.end];
        for (const w of info) if (w !== a && pfloor(a, w) && onLine(w, pt) && Math.abs(pdot(w.d, b.d)) >= POST_IN_LINE) put(w, footprintStrip(w, a));
      }
    }
  }
  const leastSin = Math.sin(POST.crossLeast * Math.PI / 180);
  const paired = new Set(Object.entries(joins).flatMap(([key, rec]) => (rec.joins ?? []).flatMap(j => [`${key}|${j.other}`, `${j.other}|${key}`])));
  const near = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]) <= POST.reach;
  info.forEach((a, x) => {
    for (const b of info.slice(x + 1)) {
      if (!pfloor(a, b) || Math.abs(a.d[0] * b.d[1] - a.d[1] * b.d[0]) < leastSin) continue;
      // (a joint the joins have, or ends at one point: the joins' or the point's below)
      if (paired.has(`${a.key}|${b.key}`) || a.p.some(p => b.p.some(q => near(p, q)))) continue;
      const cross = meet(...pmiddle(a), ...pmiddle(b));
      if (!cross || !(a.x0 < palong(a, cross) && palong(a, cross) < a.x1 && b.x0 < palong(b, cross) && palong(b, cross) < b.x1)) continue;
      put(a, footprintStrip(a, b)); put(b, footprintStrip(b, a));
    }
  });
  const joined = new Map();
  for (const [key, rec] of Object.entries(joins)) for (const j of rec.joins ?? []) {
    const at = `${key}|${j.end}`;
    joined.set(at, [...(joined.get(at) ?? []), j.other]);
  }
  const posted = new Map();
  info.forEach((a, x) => {
    for (const k of [0, 1]) {
      // (the ends at its point on its own storey, its own among them)
      const pt = a.p[k], ends = [];
      info.forEach((b, y) => { for (const m of [0, 1]) if ((y === x || pfloor(a, b)) && near(b.p[m], pt)) ends.push([y, m]); });
      const keys = new Set(ends.map(([y]) => info[y].key));
      if (ends.length < 3 || ends.some(([y, m]) => (joined.get(`${info[y].key}|${m}`) ?? []).some(o => keys.has(o)))) continue;
      const mine = new Set(ends.map(([y]) => y));
      if (info.some((b, y) => !mine.has(y) && pfloor(a, b) && onLine(b, pt))) continue;
      for (const [y, m] of ends) posted.set(`${y}:${m}`, [y, m]);
    }
  });
  for (const [y, m] of posted.values()) put(info[y], endStrip(m, m === 0 ? info[y].x0 : info[y].x1));
  return Object.fromEntries(Object.entries(found).map(([key, strips]) => [key, mergedStrips(strips)]));
}
/** Where a made wall's solid starts and stops on its frame's line, its ends as joined (wall_posts.solid_span): a free
 *  end its look's inset in, 'line' on its end, 'through' its faces' half thickness past it, { inset, lean } its inset. */
export function solidSpan(wall, ends = null) {
  const spec = wallSpec(wall), half = wall.free === 1 ? (wall.y1 - wall.y0) / 2 : spec.through;
  const inset = e => (typeof e === 'object' && e ? e.inset : e === 'line' ? 0 : e === 'through' ? -half : spec.endInset);
  const [e0, e1] = ends ?? ['free', 'free'];
  return [Number(wall.x0) + inset(e0), Number(wall.x1) - inset(e1)];
}
/** How far past its solid on its frame's line (solidSpan) a made wall's ends reach along it, the x0 end's and the x1
 *  end's (wall_posts.end_reach): a leaning end its lean times its faces' furthest across, any other 0. */
export function endReach(wall, ends = null) {
  const across = wall.free === 1 ? Math.max(Math.abs(wall.y0), Math.abs(wall.y1)) : wallSpec(wall).through;
  return (ends ?? ['free', 'free']).map(e => (typeof e === 'object' && e ? Math.abs(e.lean ?? 0) * across : 0));
}
/** Whether a post's strip [a, b] holds any of the wall's solid between `zb` and `zt`: a part no opening covers, wider
 *  and taller than POST.solidLeast (frac_wall.strip_solid). */
export function stripSolid([a, b], openings, zb, zt) {
  const xs = [...new Set([a, b, ...openings.flatMap(o => [o.x0, o.x1]).filter(x => a < x && x < b)])].sort((p, q) => p - q);
  for (let i = 0; i + 1 < xs.length; i++) {
    if (xs[i + 1] - xs[i] <= POST.solidLeast) continue;
    const m = (xs[i] + xs[i + 1]) / 2;
    let z = zb;
    for (const [z0, z1] of openings.filter(o => o.x0 < m && m < o.x1).map(o => [o.z0, o.z1]).sort((p, q) => p[0] - q[0] || p[1] - q[1])) {
      if (z0 - z > POST.solidLeast) return true;
      z = Math.max(z, z1);
    }
    if (zt - z > POST.solidLeast) return true;
  }
  return false;
}
/** A made wall's bottom and top for its strips' solid (wall_posts.held_strips): a free-form wall's own (a band's of a
 *  stretched one), an older one's look's bottom and its storeys' top (wallTop). */
const solidHeights = wall => (wall.free === 1 ? wall.band ?? [wall.z0, wall.z1] : [wallSpec(wall).bottom, wallTop(wall)]);
/** The strips cut to the wall's solid on its frame's line, or as far as a leaning end reaches past it (endReach), those
 *  left shorter than POST.least gone, and those with none of the solid in them (stripSolid: inside a gap), merged
 *  (wall_posts.held_strips): what the Build and the drawing make posts of. */
export function heldStrips(strips, wall, ends = null) {
  const [x0, x1] = solidSpan(wall, ends), [r0, r1] = endReach(wall, ends), lo = x0 - r0, hi = x1 + r1;
  const [zb, zt] = solidHeights(wall), openings = wall.openings ?? [];
  return mergedStrips(strips.filter(([a, b]) => Math.min(b, hi) - Math.max(a, lo) >= POST.least).map(([a, b]) => [Math.max(a, lo), Math.min(b, hi)])
    .filter(s => stripSolid(s, openings, zb, zt)));
}
// A leaning end's lean at most (frac_wall.MAX_LEAN: a mitre at a 30-degree corner) and what its reach keeps clear
// (frac_wall.LEAN_MARGIN).
const MAX_LEAN = 1 / Math.tan(15 * Math.PI / 180), LEAN_MARGIN = 2;
/** How far across its line a free-form wall's outline reaches, trims and all (frac_wall.reach_of of its shape): its
 *  look's two sides' corners moved with its faces (wall_profile.thickened), from the catalogue's recipe; for the Bar's
 *  look, its faces' furthest across and its trims (wallSpec's half less through). Faces showing another side or look
 *  are reckoned as the wall's own. An older wall's its look's half. */
function outlineReach(wall) {
  const spec = wallSpec(wall);
  if (wall.free !== 1) return spec.half;
  const r = catalogued('wall', wall.look)?.recipe;
  if (!r?.profile) return Math.max(Math.abs(wall.y0), Math.abs(wall.y1)) + spec.half - spec.through;
  const da = wall.y1 - r.half, db = -wall.y0 - r.half;
  return Math.max(...r.profile.A.map(([y]) => Math.abs(y + da)), ...r.profile.B.map(([y]) => Math.abs(y + db)));
}
/** The boxes a made wall's posts' fragments fill, as the Build makes them from its held strips (heldStrips; frac_wall
 *  solid_wall, post_strips and post_cells): each strip cut to its solid on its line, one within a leaning end's reach
 *  (its lean times outlineReach, and LEAN_MARGIN) grown to the end and that far in, those nearer than POST.least made
 *  one; then each cut at its gaps, beside, over and under them, as a post stands only where the wall is solid.
 *  [{ x0, x1, z0, z1, lean: [at x0, at x1] }] in the wall's frame, a lean where the box's side is a leaning end (its
 *  corners stand lean times their place across along it: frac_wall.lean_ends). Its storeys are not parted. */
export function postBoxes(wall, strips, ends = null) {
  const [x0, x1] = solidSpan(wall, ends), reach = outlineReach(wall);
  const leans = (ends ?? ['free', 'free']).map(e => (typeof e === 'object' && e ? Math.max(-MAX_LEAN, Math.min(MAX_LEAN, e.lean ?? 0)) : 0));
  const past = leans.map(l => (Math.abs(l) > 1e-9 ? Math.abs(l) * reach : 0)), out = [];
  for (let [a, b] of strips) {
    [a, b] = [Math.max(a, x0 - past[0]), Math.min(b, x1 + past[1])];
    if (b - a < POST.least) continue;
    [a, b] = [Math.max(a, x0), Math.min(b, x1)];
    [a, b] = [a - x0 < POST.least ? x0 : a, x1 - b < POST.least ? x1 : b];
    leans.forEach((l, end) => {
      if (Math.abs(l) <= 1e-9) return;
      const s = Math.abs(l) * reach + LEAN_MARGIN;
      if (end === 0 && a < x0 + s) [a, b] = [x0, Math.max(b, Math.min(x1, x0 + s))];
      else if (end === 1 && b > x1 - s) [a, b] = [Math.min(a, Math.max(x0, x1 - s)), x1];
    });
    out.push([a, b]);
  }
  const merged = [];
  for (const [a, b] of out.sort((p, q) => p[0] - q[0] || p[1] - q[1])) {
    if (merged.length && a < merged[merged.length - 1][1] + POST.least) merged[merged.length - 1][1] = Math.max(merged[merged.length - 1][1], b);
    else merged.push([a, b]);
  }
  const [zb, zt] = solidHeights(wall), gaps = (wall.openings ?? []).map(o => ({ ...o, x0: Math.max(o.x0, x0), x1: Math.min(o.x1, x1) }))
    .filter(o => o.x1 - o.x0 > 1e-6);
  const boxes = [];
  for (const [a, b] of merged) {
    let parts = [[a, b, zb, zt]];
    for (const o of gaps) {
      parts = parts.flatMap(([p0, p1, q0, q1]) => {
        if (o.x1 <= p0 || o.x0 >= p1 || o.z1 <= q0 || o.z0 >= q1) return [[p0, p1, q0, q1]];
        const m0 = Math.max(p0, o.x0), m1 = Math.min(p1, o.x1);
        return [[p0, m0, q0, q1], [m1, p1, q0, q1], [m0, m1, Math.max(q0, o.z1), q1], [m0, m1, q0, Math.min(q1, o.z0)]]
          .filter(([c0, c1, d0, d1]) => (c1 - c0) * (d1 - d0) > 1e-3 && c1 > c0 && d1 > d0);
      });
    }
    for (const [p0, p1, q0, q1] of parts)
      boxes.push({ x0: p0, x1: p1, z0: q0, z1: q1, lean: [Math.abs(p0 - x0) < 1e-6 ? leans[0] : 0, Math.abs(p1 - x1) < 1e-6 ? leans[1] : 0] });
  }
  return boxes;
}
/** A wall's joins in words, for its panel: '' when it meets nothing. */
export function joinWords(joins) {
  const say = { corner: 'runs through at a corner', butt: 'butts on another wall at a corner', line: 'meets another wall end to end', stem: 'stops against another wall',
                mitre: 'meets another wall in a mitred corner' };
  if (!joins?.length) return '';
  const byEnd = [0, 1].map(e => joins.filter(j => j.end === e).map(j => say[j.how]));
  const parts = byEnd.map((w, e) => (w.length ? `${e === 0 ? 'its start' : 'its far end'} ${w.join(', ')}` : '')).filter(Boolean);
  return `Joined: ${parts.join('; ')}. A break passes between joined walls, as between the game's.`;
}
/** The wall's size in words: "4 tiles long, two storeys (400 tall)" or "..., one storey (208 tall)". */
export const wallWords = wall => `${plural(tilesOf(wall), 'tile')} long, ${storeyWords(storeysOf(wall))} (${wallTop(wall) - wallSpec(wall).bottom} tall)`;

// ---- floors and roofs (custom geometry plan, M5): a slab is an added copy of its look's donor (one of the game's
// fracturing floors or roofs) carrying `generated: { kind: 'fracSlab', version: 1, slab }`, its numbers in the donor
// mesh's frame (tools/bake/frac_slab.py): `x0`, `x1`, `y0`, `y1` its footprint on tile lines (the tool always writes
// x0 and y0 0 and puts the piece at the footprint's corner, its mesh's axes the world's), `holes` [{ x0, x1, y0, y1 }]
// (whole tiles inside it), `seed`, `look` (left out, the first). Its plate lies between its look's heights.
export const SLAB_LOOKS = [
  { id: 'roof', name: 'Roof', role: 'roof', package: 'URB_Bar', actor: 'XComFracLevelActor_3',
    mesh: 'ComKit_Meshes.Roofing.Roof_BarrierSmallFloor_FRACTURED', lwrOnly: false, bottom: -2, top: 2,
    words: 'a flat roof: gravel and asphalt on top, ceiling tiles under it' },
  { id: 'floor', name: 'Upper floor', role: 'floor', package: 'URB_Bar', actor: 'XComFracLevelActor_17',
    mesh: 'ComKit_Meshes.Cores.Core_384FloorB_FRACTURED', lwrOnly: false, bottom: 192, top: 194,
    words: "a storey floor: dark brown floor tiles on top, butcher's tiles under it" }];
// (any size up to maxTiles each way: the Build cuts it into slabs of at most pieceTiles, made_split)
export const SLAB = { maxTiles: 128, maxHoles: 256, pieceTiles: 16 };
/** A slab's look: one of SLAB_LOOKS by its id, or a donor look (M4: { mesh, measure }) as the catalogue has it, with
 *  its heights and role (null when no catalogue read holds it). */
export function slabLookOf(slab) {
  const look = slab?.look ?? SLAB_LOOKS[0].id;
  if (typeof look !== 'object') return SLAB_LOOKS.find(l => l.id === look) ?? null;
  const cat = catalogued('slab', look);
  return cat ? { id: null, name: cat.name, role: cat.facts?.role === 'floor' ? 'floor' : 'roof', package: cat.map, actor: cat.actor,
                 mesh: cat.mesh, lwrOnly: Boolean(cat.lwrOnly), bottom: cat.recipe.bottom, top: cat.recipe.top,
                 words: cat.setting ?? '', donor: { mesh: look.mesh, measure: look.measure }, sections: cat.recipe.sections ?? 2 } : null;
}
export const slabTiles = slab => [Math.round((slab.x1 - slab.x0) / TILE), Math.round((slab.y1 - slab.y0) / TILE)];
/** Whether the slab's numbers are ones the tool edits (its own: x0 and y0 0, whole tiles, holes of whole tiles). */
export function toolSlab(slab) {
  const whole = v => Math.abs(v / TILE - Math.round(v / TILE)) < 1e-6;
  if (!slab || slab.x0 !== 0 || slab.y0 !== 0 || !whole(slab.x1) || !whole(slab.y1) || !slabLookOf(slab)) return false;
  const [nx, ny] = slabTiles(slab);
  return nx >= 1 && ny >= 1 && nx <= SLAB.maxTiles && ny <= SLAB.maxTiles
    && (slab.holes ?? []).every(h => ['x0', 'x1', 'y0', 'y1'].every(k => whole(h[k])) && 0 <= h.x0 && h.x0 < h.x1 && h.x1 <= slab.x1
                                     && 0 <= h.y0 && h.y0 < h.y1 && h.y1 <= slab.y1);
}
/** The slab a drag from `start` to `end` ([x, y] on the ground) draws: the rectangle between the tile edges nearest them
 *  (a click: one tile; at most SLAB.maxTiles each way), the piece at `z` (its plate lies its look's heights over it:
 *  an upper floor's donor carries its plate a storey up, so for one it is the floor under the start; for a roof, the
 *  roof's height). Gives { location, rotation (the donor's pitch and roll, its mesh's x along the world's),
 *  slab: { x0: 0, x1, y0: 0, y1, holes: [], seed, look? }, tiles: [along x, along y] }. */
export function drawnSlab(start, end, { origin, template, z, seed = 1, look = SLAB_LOOKS[0] }) {
  const edge = (v, k) => origin[k] + round(v - origin[k], TILE);
  const span = k => {
    const a = edge(start[k], k);
    let b = edge(end[k], k);
    if (b === a) b = a + TILE * sign(end[k] - start[k]);
    const tiles = Math.min(SLAB.maxTiles, Math.round(Math.abs(b - a) / TILE));
    return [Math.min(a, a + sign(b - a) * tiles * TILE), tiles];
  };
  const [x0, nx] = span(0), [y0, ny] = span(1);
  return { location: [tidy(x0), tidy(y0), tidy(z)], rotation: wallRotation(template.rotation, 0, 1),
           slab: { x0: 0, x1: nx * TILE, y0: 0, y1: ny * TILE, holes: [], seed,
                   ...(look.donor ? { look: { ...look.donor } } : look.id !== SLAB_LOOKS[0].id ? { look: look.id } : {}) },
           tiles: [nx, ny] };
}
const holeInside = (h, slab) => h.x0 >= 0 && h.x1 <= slab.x1 && h.y0 >= 0 && h.y1 <= slab.y1;
/** The slab with one side ('x0', 'x1', 'y0', 'y1') moved `delta` units outwards, in whole tiles, kept to
 *  1..SLAB.maxTiles. The holes stay where they are in the world (moving x0 or y0 shifts them in the slab's frame);
 *  those no longer inside go. Gives { slab, shift: [dx, dy] (how far the piece's corner moves), removed }. */
export function resizedSlab(slab, side, delta) {
  const [nx, ny] = slabTiles(slab), axis = side[0] === 'x' ? 0 : 1, n = axis ? ny : nx, key = side[0];
  const step = Math.max(1 - n, Math.min(SLAB.maxTiles - n, Math.round(delta / TILE)));
  const shift = [0, 0];
  if (side[1] === '0') shift[axis] = -step * TILE;
  const moved = (slab.holes ?? []).map(h => ({ ...h, [`${key}0`]: h[`${key}0`] - shift[axis], [`${key}1`]: h[`${key}1`] - shift[axis] }));
  const out = { ...slab, [`${key}1`]: (n + step) * TILE };
  out.holes = moved.filter(h => holeInside(h, out));
  return { slab: out, shift, removed: moved.length - out.holes.length };
}
/** The slab with a hole one tile square in the free tile nearest its middle: { slab, index } or null when every tile
 *  is a hole (or it has SLAB.maxHoles). */
export function withHole(slab) {
  const [nx, ny] = slabTiles(slab), holes = slab.holes ?? [];
  if (holes.length >= SLAB.maxHoles) return null;
  const free = [];
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
    const cx = (i + 0.5) * TILE, cy = (j + 0.5) * TILE;
    if (!holes.some(h => h.x0 < cx && cx < h.x1 && h.y0 < cy && cy < h.y1))
      free.push([Math.hypot(cx - slab.x1 / 2, cy - slab.y1 / 2), i, j]);
  }
  if (!free.length) return null;
  free.sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2]);
  const [, i, j] = free[0];
  return { slab: { ...slab, holes: [...holes, { x0: i * TILE, x1: (i + 1) * TILE, y0: j * TILE, y1: (j + 1) * TILE }] }, index: holes.length };
}
export const withoutHole = (slab, index) => ({ ...slab, holes: (slab.holes ?? []).filter((_, k) => k !== index) });
/** The slab with its hole `index` changed by a drag of `delta` units: 'x' or 'y' slides it along that axis, a side
 *  ('x0', 'x1', 'y0', 'y1') moves that side; whole tiles, kept inside the slab and a tile wide at least. */
export function movedHole(slab, index, part, delta) {
  const holes = [...(slab.holes ?? [])], h = { ...holes[index] }, step = Math.round(delta / TILE) * TILE;
  const k = part[0], size = k === 'x' ? slab.x1 : slab.y1;
  if (part === 'x' || part === 'y') {
    const s = Math.max(-h[`${k}0`], Math.min(size - h[`${k}1`], step));
    h[`${k}0`] += s; h[`${k}1`] += s;
  } else if (part[1] === '0') h[part] = Math.max(0, Math.min(h[`${k}1`] - TILE, h[part] + step));
  else h[part] = Math.min(size, Math.max(h[`${k}0`] + TILE, h[part] + step));
  holes[index] = h;
  return { ...slab, holes };
}
/** Another break pattern: a new seed (`pick` in [0, 1)), never the old one (as a wall's: review finding 34). */
export const reshuffledSlab = (slab, pick = Math.random()) => ({ ...slab, seed: reshuffled(slab, pick).seed });
const tileWords = (a, b) => `${a} by ${b} tile${a * b === 1 ? '' : 's'}`;
export const holeWords = h => `Hole, ${tileWords(Math.round((h.x1 - h.x0) / TILE), Math.round((h.y1 - h.y0) / TILE))}`;
export const slabWords = slab => {
  const [nx, ny] = slabTiles(slab), n = (slab.holes ?? []).length;
  return `${tileWords(nx, ny)}${n ? `, ${plural(n, 'hole')}` : ''}`;
};
/** The roof a room drawn as `room` (drawnRoom) takes: its footprint the room's rectangle, on its walls' tops. */
export function roomRoof(room, { template, floor, storeys = 2, seed = 1, top = null }) {
  const [south] = room.walls, [nx, ny] = room.tiles;
  // (on the walls' top: `top` over the floor, the Bar's by its storeys when not given)
  return { location: [south.location[0], south.location[1], tidy(floor + (top ?? STOREY_TOPS[storeys]))], rotation: wallRotation(template.rotation, 0, 1),
           slab: { x0: 0, x1: nx * TILE, y0: 0, y1: ny * TILE, holes: [], seed }, tiles: [nx, ny] };
}

// ---- made pieces' meshes (custom geometry plan, section 0, M4, M5): the numbers a made wall or slab is drawn from by
// the editor's server (generated.py), its mesh's key, request and bounds, and the mesh record put into the scene's
// meshes (`meshes`: data.meshes, keyed by the request), on its template's materials by slot. Numbers the server can't
// draw (generated.py's limits) give {}: the template's own mesh is drawn.
/** A look in one spelling (generated.py donor_look): a look id as it is; a donor look (M4) its mesh, a ground look's
 *  material, and the measurer's version. */
export const spelledLook = look => (typeof look === 'object' && look
  ? { mesh: look.mesh, ...(look.material ? { material: look.material } : {}), measure: look.measure } : look);
/** A made piece's blasts (B5) in its mesh's key and request (generated.py: ?blasts=), none when it has none. */
export const blastQuery = blasts => (blasts?.length ? { key: `|${JSON.stringify(blasts)}`, query: { blasts: JSON.stringify(blasts) } } : { key: '', query: {} });
// the mesh record of a made piece over its template's (the mesh form: name, sections by slot, bounds), and its
// materials: the template's by slot (made_free.js draws a free-form piece with it too); a wall's faces of other looks
// (`faces`, [{ offset, sections, template }]: wall_faces.js faceLooks with each look's donor's template, or null where
// it isn't read yet) their own donors' from their first slot on
export function madeRecord(template, meshes, key, { noun, url, post, sections, bounds, faces = [] }) {
  if (!meshes[key]) {
    // (`look`: the template's mesh, which Select all of a kind counts it as)
    meshes[key] = { name: `${meshes[template.mesh]?.name ?? noun}, made from numbers`, kind: 'static', made: true,
      look: meshes[template.mesh]?.name ?? null, fallback: { mesh: template.mesh, materials: [...template.materials] },
      url, ...(post ? { post } : {}), sections: Array.from({ length: sections }, (_, slot) => ({ slot, count: 1 })), bounds };
  }
  const bySlot = bySlotOf(template, meshes);
  const own = Array.from({ length: sections }, (_, slot) => bySlot.get(slot) ?? template.materials[0]);
  return { mesh: key, materials: facedMaterials(own, faces, meshes) };
}
// a template's materials by slot: its mesh's sections with triangles, in order, each its next material
function bySlotOf(t, meshes) {
  const slots = (meshes[t.mesh]?.sections ?? []).filter(s => s.count).map(s => s.slot);
  return new Map(slots.map((slot, i) => [slot, t.materials[i]]));
}
/** A made wall's materials by slot (`own`: its own donor's, one for each section) with its faces of other looks
 *  (`faces`, madeRecord's) bound to their donors' templates' materials from their first slot on (a template not read
 *  yet: the wall's own first material). */
export function facedMaterials(own, faces, meshes) {
  const theirs = faces.map(f => ({ ...f, bySlot: f.template ? bySlotOf(f.template, meshes) : null }));
  return own.map((m, slot) => {
    const f = theirs.find(t => slot >= t.offset && slot < t.offset + t.sections);
    return f ? f.bySlot?.get(slot - f.offset) ?? f.template?.materials[0] ?? own[0] : m;
  });
}
/** A made wall's numbers in the one spelling its mesh's key and request use (generated.py wall_numbers: its look's own
 *  storeys left out), with its end styles where they are joined (`ends`, worked out from where it stands:
 *  made_handles.js refreshJoins; two free ends left out) and its posts' strips where it has some (`posts`, heldStrips
 *  of madeWallPosts: the holding floors plan, Part D). */
export const madeWallNumbers = (w, ends = null, posts = null) => {
  // (an older wall's ends are styles; a free-form wall's leaning end, left from before an undo took the wall back to
  // the older form, is a free end until its joins are worked out again: made_handles.js refreshJoins)
  const styles = ends?.map(e => (typeof e === 'string' ? e : 'free'));
  return { x0: w.x0, x1: w.x1, openings: (w.openings ?? []).map(o => ({ x0: o.x0, x1: o.x1, z0: o.z0, z1: o.z1 })),
           seed: w.seed ?? 1, ...(w.storeys !== undefined && w.storeys !== wallSpec(w).storeys ? { storeys: w.storeys } : {}),
           ...(w.look && w.look !== WALL_LOOKS[0].id ? { look: spelledLook(w.look) } : {}),
           ...(styles && (styles[0] !== 'free' || styles[1] !== 'free') ? { ends: styles } : {}),
           ...(posts?.length ? { posts: posts.map(([a, b]) => [a, b]) } : {}) };
};
/** A made wall's mesh bounds (the mesh form's [centre, half sizes, radius]): its solid between its ends' insets
 *  (tools/bake/frac_wall.py RECIPE), its look's height and thickness. */
export function madeBounds(wall) {
  // (its look's heights, insets and thickness: the Bar's for a look id, wallSpec's for a donor look)
  const spec = wallSpec(wall), insets = endInsetsOf(wall), top = wallTop(wall), [e0, e1] = wall.ends ?? ['free', 'free'];
  const a = wall.x0 + insets[e0], b = wall.x1 - insets[e1], hx = (b - a) / 2, hz = (top - spec.bottom) / 2;
  return [(a + b) / 2, 0, spec.bottom + hz, hx, spec.half, hz, Math.hypot(hx, spec.half, hz)];
}
/** A fracturing wall made from numbers: drawn from /generated/fracwall.glb, its look's sections bound to its template's
 *  materials by slot (the made mesh's sections are slots 0 to 5 in order). { mesh, materials }, or {}. */
export function madeWallShape(template, w, blasts, meshes) {
  const finite = v => typeof v === 'number' && Number.isFinite(v);
  if (!w || !finite(w.x0) || !finite(w.x1) || w.x1 - w.x0 < FRAC_WALL.minLength || w.x1 - w.x0 > FRAC_WALL.maxLength
    || !Number.isInteger(w.seed ?? 1) || !(w.openings ?? []).every(o => ['x0', 'x1', 'z0', 'z1'].every(k => finite(o?.[k]))
      && w.x0 <= o.x0 && o.x0 < o.x1 && o.x1 <= w.x1 && o.z0 < o.z1)
    || !(w.storeys === undefined || (Number.isInteger(w.storeys) && w.storeys >= 1 && w.storeys <= WALL.maxStoreys))
    || (w.look !== undefined && !WALL_LOOKS.some(l => l.id === w.look) && !catalogued('wall', w.look))) return {};
  const wall = madeWallNumbers(w), broken = blastQuery(blasts);
  return madeRecord(template, meshes, `made:fracwall:${JSON.stringify(wall)}${broken.key}`, { noun: 'a wall',
    url: `/generated/fracwall.glb?${new URLSearchParams({ wall: JSON.stringify(wall), ...broken.query })}`,
    sections: wallSpec(wall).sections, bounds: madeBounds(wall) });
}
// A made slab: drawn from /generated/fracslab.glb, its two sections (the top with the edges, the underside) bound to
// its template's materials by slot; its bounds its footprint between its look's heights.
const FRAC_SLAB = { slots: 2 };
export const madeSlabNumbers = s => ({ x0: s.x0, x1: s.x1, y0: s.y0, y1: s.y1, holes: (s.holes ?? []).map(h => ({ x0: h.x0, x1: h.x1, y0: h.y0, y1: h.y1 })),
                                       seed: s.seed ?? 1, ...(s.look && s.look !== SLAB_LOOKS[0].id ? { look: spelledLook(s.look) } : {}) });
export function slabBounds(s) {
  const look = slabLookOf(s), hx = (s.x1 - s.x0) / 2, hy = (s.y1 - s.y0) / 2, hz = (look.top - look.bottom) / 2;
  return [(s.x0 + s.x1) / 2, (s.y0 + s.y1) / 2, (look.top + look.bottom) / 2, hx, hy, hz, Math.hypot(hx, hy, hz)];
}
/** A made slab's { mesh, materials }, or {}. */
export function madeSlabShape(template, s, blasts, meshes) {
  const finite = v => typeof v === 'number' && Number.isFinite(v);
  if (!s || !['x0', 'x1', 'y0', 'y1'].every(k => finite(s[k])) || !slabLookOf(s) || !Number.isInteger(s.seed ?? 1)
    || (s.holes ?? []).length > SLAB.maxHoles) return {};
  const numbers = madeSlabNumbers(s), broken = blastQuery(blasts);
  return madeRecord(template, meshes, `made:fracslab:${JSON.stringify(numbers)}${broken.key}`, { noun: 'a slab',
    url: `/generated/fracslab.glb?${new URLSearchParams({ slab: JSON.stringify(numbers), ...broken.query })}`,
    sections: slabLookOf(numbers).sections ?? FRAC_SLAB.slots, bounds: slabBounds(numbers) });
}
