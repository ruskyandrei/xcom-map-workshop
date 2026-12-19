// A made piece mirrored in its numbers (the size tool plan, stage M: private/plans/done/editor-size-tool-plan.md,
// section 5): the Mirror command's part for a wall, floor, roof or ground shape made from numbers. Such a piece is not
// drawn mirrored: its numbers are mirrored and its mesh made again from them, at scale 1 as before, so its texture
// reads the right way round and the Build makes it as any made piece.
//
// The command reflects a piece across a world plane F. With A the piece's pose (a proper rotation and a location), M
// its mesh in its own frame and D the flip of its own axis `axis` (the one nearest F's normal), the mirrored piece is
// F·A·M = (F·A·D)·(D·M): the command gives the piece the pose F·A·D and asks here for numbers whose mesh is D·M, the
// piece mirrored across its own plane `axis` = 0 through its pivot. Where the numbers hold D·M only about another
// point (an older request's ends stay at x0 0), `shift` says where: D·M = T(shift)·M', and the command places the
// piece at F·A·D·T(shift). The axes are the game's of the piece's actor: X along a wall, Y across it, Z up. A caller
// that can also turn the piece a half turn about its own Z (H: x and y negated) says so (`halfTurn`), and two mirrors
// the numbers can't hold alone are then held as another mirror and that turn (D·M = T(shift)·H·M', the piece placed
// at F·A·D·T(shift)·H): a wall across its thickness, as the wall mirrored along its length and turned (D_y = H·D_x),
// and a ramp along its slope, as the ramp mirrored across its width and turned (D_x = H·D_y).
//
// Each kind (mirroredMade):
// - a wall (fracWall): along it (X), its ends, gaps and blasts mirrored along it, as walls.js flippedWall mirrors them
//   for a half turn (a free-form wall's numbers negated about its origin; an older one's mirrored within its own
//   length, its x0 kept at 0 and the shift its length back); across it (Y), with `halfTurn` as it is along it and
//   turned, every part of it exactly the mirror image's; without, its faces change places: y0 and y1 negated and
//   what face A showed face B shows (wall_faces.js `sides`; an older wall is put in the free form for it, made_free.js
//   freeRequest, its numbers holding no `sides`), which is the mirror image in shape, but the generators draw a
//   wall's ends and its gaps' sides in the materials of the side face A shows (tools/bake/wall_profile.py), so those
//   take the other side's materials; up (Z) refused, its look having a bottom and a top;
// - a floor or roof (fracSlab): its footprint, holes and blasts mirrored on X or Y (an older one's within its own
//   footprint, with the shift); Z refused, its top and underside being drawn differently;
// - a ground shape: a patch or block mirrored on any axis, a box being its own mirror image (on Z the same box, its
//   plate or body mirrored about the origin, an older one's shifted down by its height; the generators draw no bottom,
//   so its top is drawn where the mirror image's bottom would be undrawn); a ramp across its width (Y), along its
//   slope (X) only with `halfTurn` (it always rises toward its far end), never upside down; a rock's
//   points mirrored and their order reversed within each of its rings (the first its ground ring, which ground.py keeps
//   first), on X or Y, never upside down. A rock made from its seed alone is mirrored by its seed's points (the
//   editor's server makes them: generated.py ground_corners), which the caller passes in, and mirrored back to them it
//   is its seed's rock again;
// - the break pattern its seed makes is the seed's, drawn the right way round as the texture is: it is not mirrored,
//   and a blast mirrored with the piece knocks out the fragments of the new pattern within its reach;
// - a texture mapping the user set (made_mapping.js; free-form numbers only) is carried to the mirrored surface: on
//   the surface's axis the mirror runs along, its turn negated and its offset set so the mirrored point takes the
//   opposite coordinate (-offset for a size, -offset - N for a count of N repeats or a fit, N 1, with a flip's sign),
//   so the pattern's corners land where their mirror images would, its image read the right way round; its flips
//   (its own mirror switch) as they were. A wall's faces whose sides change places keep their mapping (each still
//   reads its image from outside, uv_mapping.face_signs); a ground shape's top under Z keeps it (no mirror
//   image of a top that has no face under it), its sides take it up them. One mapping over a ground shape's four
//   sides is mirrored for the two sides the mirror runs along (the other two change places, which a turn or an offset
//   other than 0 can't keep at once). A surface aligned to the world is mirrored by the same rule: exact for a count
//   or a fit (counted over the piece's own extent), and for a size where the plane lies on the world's origin on the
//   surface's axis (unturned, or a whole number of half repeats from it: the plane is the command's, not known here).
//
// Mirrored twice on the same axis, numbers are what they were, in the spelling the editor keeps (gaps in order, sides
// and mapping tidied; an older wall whose faces changed places stays in the free form). Pure: no three.js, no page
// state; made_mirror_test.mjs holds it.
import { freeRequest, isFree, toolFree } from './made_free.js';
import { mirroredModel } from './made_models.js';
import { groundBox, versionedGround } from './ground.js';
import { tidySurface } from './made_mapping.js';
import { faceOf, FACES, faceZonesOf, other, ownMesh, tidySides } from './wall_faces.js';
import { sortedOpenings } from './walls.js';

const KEY = { fracWall: 'wall', fracSlab: 'slab', ground: 'ground' };
// a rock's points by ring, in ground.py rock_points' order: its ground ring of 7, then 8, 6 and 3
const RINGS = [7, 8, 6, 3];
// what a hint says where a piece is not mirrored in its numbers
export const MIRROR_WORDS = Object.freeze({
  kind: 'Only a wall, floor, roof or ground shape made from numbers is mirrored in its numbers',
  numbers: 'Its numbers are not ones the editor makes, so it is not mirrored',
  shell: 'A made shape is not mirrored here: the script that makes it mirrors its numbers',
  wallUp: 'A made wall is not turned upside down: its look has a bottom and a top',
  slabUp: 'A made floor or roof is not turned upside down: its look draws its top and its underside differently',
  rampAlong: 'A ramp is not mirrored along its slope, which always rises toward its far end: turn it round instead',
  rampUp: 'A ramp is not turned upside down: its slope faces up',
  rockUp: 'A rock is not turned upside down: it stands on its flat bottom',
  rockPoints: "The rock's points are not read yet: mirror it again once its corners show",
});

const tidy = v => { const r = Math.round(v * 1e6) / 1e6; return r === 0 ? 0 : r; };
// (an offset is in repeats, a small number: kept finer, as made_mapping.js keeps it)
const fine = v => { const r = Math.round(v * 1e9) / 1e9; return r === 0 ? 0 : r; };
const finite = v => typeof v === 'number' && Number.isFinite(v);
// a turn in (-180, 180]
const wrapped = t => { const r = ((t % 360) + 360) % 360; return r > 180 ? r - 360 : r; };

/** A made piece's request `generated` ({ kind: 'fracWall' | 'fracSlab' | 'ground', version, its numbers, blasts })
 *  mirrored across its own plane `axis` = 0 (0, 1 or 2: its X, Y or Z) through its pivot: { generated, shift } (the
 *  numbers whose mesh moved by `shift`, [x, y, z] in its own axes, is the old mesh mirrored: D·M = T(shift)·M'), or
 *  { refused } (a sentence a hint can say) where its numbers can't hold that mirror. `seedPoints`: a rock's points as
 *  its seed makes them (the server's answer for its numbers without `points`), needed for a rock that has none.
 *  `halfTurn`: the caller can turn the piece a half turn about its own Z, so a wall across its thickness is mirrored
 *  exactly and a ramp along its slope at all, each as another mirror and that turn: then { generated, shift,
 *  halfTurn: true }, D·M = T(shift)·H·M' with H that half turn (x and y negated), the piece placed at
 *  F·A·D·T(shift)·H. */
export function mirroredMade(generated, axis, { seedPoints = null, halfTurn = false } = {}) {
  if (![0, 1, 2].includes(axis)) throw new RangeError(`a mirror's axis is 0, 1 or 2 (it has ${axis})`);
  // (a made shape, kind 'shell', is a script's: made_shells.js)
  if (generated?.kind === 'shell') return { refused: MIRROR_WORDS.shell };
  // (a placed model: one factor of its own scale turned, its pivot staying: made_models.js)
  if (generated?.kind === 'model') return mirroredModel(generated, axis);
  const key = KEY[generated?.kind], n = key ? generated[key] : null;
  if (!n || typeof n !== 'object') return { refused: MIRROR_WORDS.kind };
  const free = isFree(generated);
  if (free ? !toolFree(generated.kind, n) : !['x0', 'x1', ...(key === 'wall' ? [] : ['y0', 'y1'])].every(k => finite(n[k]))) {
    return { refused: MIRROR_WORDS.numbers };
  }
  if (key === 'wall') return mirroredWall(generated, axis, free, halfTurn);
  if (key === 'slab') return mirroredSlab(generated, axis, free);
  return mirroredGround(generated, axis, free, seedPoints, halfTurn);
}

// ---- the parts
// One axis's mirror: about the frame's origin for free-form numbers (c 0), within an older request's own extent [lo,
// hi] (c lo + hi, which the shift takes back): a place p goes to c - p.
const flip = c => v => tidy(c - v);
// The request with its numbers `numbers` and its blasts (in its own frame) mirrored by `place`, and the shift.
function done(generated, key, numbers, place, shift) {
  const out = { ...generated, [key]: numbers };
  if (Array.isArray(generated.blasts)) out.blasts = generated.blasts.map(b => ({ ...b, at: place(b.at) }));
  return { generated: out, shift: shift.map(tidy) };
}
// The result of another mirror (D'·M = T(s)·M') as one of this one and a half turn: D·M = H·D'·M = T(H·s)·H·M'.
const turned = r => (r.refused ? r : { ...r, shift: [tidy(-r.shift[0]), tidy(-r.shift[1]), r.shift[2]], halfTurn: true });
// A place's mirror on `axis` (c as flip's).
const placer = (axis, c) => p => p.map((v, k) => (k === axis ? tidy(c - v) : v));
const shiftOf = (axis, c) => [0, 1, 2].map(k => (k === axis ? -c : 0));

/** A surface's mapping (made_mapping.js) mirrored along its own axis `k` (0: a, 1: b), so the mirrored point takes the
 *  opposite coordinate on that axis and the same on the other: its turn negated (the pattern's axes mirrored), the
 *  offset on that axis -offset for a size and -offset - N (times a flip's -1) for a count of N repeats or a fit (N 1,
 *  their run read from the mirrored extent); its sizes, modes, flips and world as they were. */
export function mirroredSurface(s, k) {
  const [mode, value, off, flipped] = k === 0 ? [s.mode, s.u, 'offsetU', s.flipU] : [s.modeV ?? s.mode, s.v, 'offsetV', s.flipV];
  const runs = mode === 'size' ? 0 : mode === 'fit' ? 1 : Number(value);
  return tidySurface({ ...s, turn: tidy(wrapped(-Number(s.turn ?? 0))), [off]: fine(-Number(s[off] ?? 0) - (flipped ? -1 : 1) * runs) });
}
// A mapping with each role's surface mirrored along the axis `roles` names for it (0, 1; null or left out: kept).
function mirroredMapping(mapping, roles) {
  if (!mapping?.surfaces) return mapping;
  const surfaces = {};
  for (const [role, s] of Object.entries(mapping.surfaces)) surfaces[role] = roles[role] === 0 || roles[role] === 1 ? mirroredSurface(s, roles[role]) : s;
  return { ...mapping, surfaces };
}

// ---- a wall
function mirroredWall(generated, axis, free, halfTurn) {
  if (axis === 2) return { refused: MIRROR_WORDS.wallUp };
  if (axis === 1) return halfTurn ? turned(mirroredWall(generated, 0, free, false)) : wallAcross(generated);
  const n = generated.wall, c = free ? 0 : n.x0 + n.x1, f = flip(c);
  const out = { ...n, x0: f(n.x1), x1: f(n.x0) };
  if (n.openings) out.openings = sortedOpenings(n.openings.map(o => ({ ...o, x0: f(o.x1), x1: f(o.x0) })));
  if (n.mapping) out.mapping = mirroredMapping(n.mapping, { faces: 0 });
  // (a face's named zones mapped as the faces are: along the wall)
  if (n.sides) out.sides = Object.fromEntries(Object.entries(n.sides).map(([X, v]) => [X, mirroredZones(v, { surface: 0, band: 0 })]));
  return done(generated, 'wall', out, placer(0, c), shiftOf(0, c));
}
// Across its thickness: its faces negated about its line, what each shows the other's (an older wall in the free
// form first, the only one that says what a face shows); its gaps, ends and mapping as they were.
function wallAcross(generated) {
  const g = freeRequest(generated), n = g.wall;
  // (a face's named zones go with what it shows: wall_faces.js faceZonesOf)
  const sides = Object.fromEntries(FACES.map(X => {
    const f = faceOf(n, other(X)), shown = f.look ? { look: f.look, side: f.side } : f.side, zones = faceZonesOf(n, other(X));
    return [X, zones ? { base: shown, ...zones } : shown];
  }));
  const tidied = tidySides(sides, ownMesh(n));
  const out = { ...n, y0: tidy(-n.y1), y1: tidy(-n.y0) };
  if (tidied) out.sides = tidied; else delete out.sides;
  return done(g, 'wall', out, placer(1, 0), [0, 0, 0]);
}

// ---- a floor or roof
function mirroredSlab(generated, axis, free) {
  if (axis === 2) return { refused: MIRROR_WORDS.slabUp };
  const n = generated.slab;
  return done(generated, 'slab', footprint(n, axis, free, { top: axis, underside: axis }), placer(axis, centre(n, axis, free)), shiftOf(axis, centre(n, axis, free)));
}
const centre = (n, axis, free) => (free ? 0 : n[`${'xy'[axis]}0`] + n[`${'xy'[axis]}1`]);
// A slab's or ground shape's numbers mirrored on X or Y: the footprint, the holes (a slab's), a rock's points (`points`
// to mirror), the mapping's surfaces along the axes `roles` names.
function footprint(n, axis, free, roles, points = null) {
  const k = 'xy'[axis], f = flip(centre(n, axis, free));
  const out = { ...n, [`${k}0`]: f(n[`${k}1`]), [`${k}1`]: f(n[`${k}0`]) };
  if (n.holes) out.holes = n.holes.map(h => ({ ...h, [`${k}0`]: f(h[`${k}1`]), [`${k}1`]: f(h[`${k}0`]) }));
  if (points) out.points = reversedRings(points.map(placer(axis, centre(n, axis, free))));
  if (n.mapping) out.mapping = mirroredMapping(n.mapping, roles);
  // (a top's or underside's named zone mapped as that surface is)
  if (n.materials) out.materials = mirroredZones(n.materials, roles);
  return out;
}
// Zones naming game materials (made_materials.js: a face's entry, a piece's `materials`) with each one's own mapping
// mirrored along the axis `roles` names for it (as mirroredMapping a surface); anything else as it is.
function mirroredZones(zones, roles) {
  if (!zones || typeof zones !== 'object' || Array.isArray(zones) || Object.hasOwn(zones, 'look')) return zones;
  const out = { ...zones };
  for (const [zone, e] of Object.entries(zones))
    if (e?.mapping && (roles[zone] === 0 || roles[zone] === 1)) out[zone] = { ...e, mapping: mirroredSurface(e.mapping, roles[zone]) };
  return out;
}
// A rock's points with each ring's order reversed (a mirror turns a ring round), the rings where rock_points has them.
function reversedRings(points) {
  const out = [];
  let at = 0;
  for (const size of [...RINGS, Infinity]) {
    if (at >= points.length) break;
    out.push(...points.slice(at, at + size).reverse());
    at += size;
  }
  return out;
}

// ---- a ground shape
function mirroredGround(generated, axis, free, seedPoints, halfTurn) {
  const n = generated.ground, shape = n.shape;
  if (axis === 2) {
    if (shape === 'ramp') return { refused: MIRROR_WORDS.rampUp };
    if (shape === 'rock') return { refused: MIRROR_WORDS.rockUp };
    // (a box: its plate or body mirrored about the origin, an older one's in place and shifted by its height; its top
    // keeps its mapping, its sides take it up them)
    const out = free ? { ...n, z0: tidy(-n.z1), z1: tidy(-n.z0) } : { ...n };
    if (n.mapping) out.mapping = mirroredMapping(n.mapping, { sides: 1 });
    const [, , , , z0, z1] = groundBox(n), c = free ? 0 : z0 + z1;
    return done(generated, 'ground', out, placer(2, c), shiftOf(2, c));
  }
  if (shape === 'ramp' && axis === 0) {
    // (along its slope: mirrored across its width, then a half turn about its own Z)
    return halfTurn ? turned(mirroredGround(generated, 1, free, seedPoints, false)) : { refused: MIRROR_WORDS.rampAlong };
  }
  let points = null;
  if (shape === 'rock') {
    points = n.points ?? seedPoints;
    if (!Array.isArray(points) || !points.every(p => Array.isArray(p) && p.length === 3 && p.every(finite))) return { refused: MIRROR_WORDS.rockPoints };
  }
  // (the top along the axis mirrored; a side's a runs along x or y, so the two sides the mirror runs along take it on a)
  const out = footprint(n, axis, free, { top: axis, sides: 0 }, points);
  if (points && seedPoints && sameShape(out.points, seedPoints)) delete out.points;
  const c = centre(n, axis, free);
  return done(free ? generated : versionedGround({ ...generated, ground: out }), 'ground', out, placer(axis, c), shiftOf(axis, c));
}
// Whether mirrored points are a rock's seed's (its own again: the request drops them).
const sameShape = (a, b) => a.length === b.length && a.every((p, i) => p.every((v, k) => Math.abs(v - b[i][k]) <= 1e-6));
