// A made piece mirrored in its numbers (made_mirror.js; the size tool plan, stage M): for each kind and axis, the new
// numbers' shape moved by the shift is the old shape mirrored (D·M = T(shift)·M': a wall's solid, gaps, faces and what
// each shows, a slab's footprint and holes, a ground shape's faces and their normals, a rock's points and rings, the
// blasts, and the page's own bounds of each: walls.js madeBounds, slabBounds, made_free.js freeBounds, ground.js
// groundBounds); a mapping's pattern lands mirrored and reads the right way round (made_mapping.js uv, the twin of
// the Build's uv_mapping.uv); mirrored twice, numbers and pose are what they were; and what is refused. The meshes
// themselves are drawn by the editor's server (generated.py) from these numbers: made_mirror_cases.json holds cases
// whose mirrored numbers and mesh requests this test checks the page gives, and test_made_mirror.py builds both meshes
// of each with the generators. Run: node tools/viewer/tests/made_mirror_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { MIRROR_WORDS, mirroredMade, mirroredSurface } from '../web/made_mirror.js';
import { freeBounds, freeNumbers, freeRequest, isFree } from '../web/made_free.js';
import { groundBounds, groundBox, madeGroundNumbers, POINTS_VERSION } from '../web/ground.js';
import { surfaceExtent, uv } from '../web/made_mapping.js';
import { faceOf } from '../web/wall_faces.js';
import { madeBounds, madeSlabNumbers, madeWallNumbers, slabBounds, wallSpec, wallTop } from '../web/walls.js';

const EPS = 1e-6;
const r6 = v => { const r = Math.round(v * 1e6) / 1e6; return r === 0 ? 0 : r; };
const near = (got, want, what, eps = 1e-6) => {
  assert.equal(got.length, want.length, what);
  got.forEach((v, k) => assert.ok(Math.abs(v - want[k]) <= eps, `${what}: ${JSON.stringify(got)} against ${JSON.stringify(want)}`));
};

// ---- the transforms: D flips the piece's own axis, T moves by the shift, H turns a half turn about Z
const D = axis => p => p.map((v, k) => (k === axis ? -v : v));
const T = shift => p => p.map((v, k) => v + shift[k]);
const H = p => [-p[0], -p[1], p[2]];
// a box [x0, x1, y0, y1, z0, z1] through a map of points (its corners' extent)
const boxThrough = (box, f) => {
  const pts = [0, 1].flatMap(i => [2, 3].flatMap(j => [4, 5].map(k => f([box[i], box[j], box[k]]))));
  return [0, 1, 2].flatMap(k => [Math.min(...pts.map(p => p[k])), Math.max(...pts.map(p => p[k]))]).map(r6);
};
// a page bounds record [centre, half sizes, radius] as a box
const boundsBox = b => [b[0] - b[3], b[0] + b[3], b[1] - b[4], b[1] + b[4], b[2] - b[5], b[2] + b[5]];

// ---- what a piece is, from its numbers, as the generators read them (features in its own frame: boxes with a tag,
// faces with what they show), so the old one mirrored and the new one moved compare as sets
function wallFeatures(n) {
  const spec = wallSpec(n), free = n.free === 1;
  const [x0, x1, y0, y1, z0, z1] = free ? [n.x0, n.x1, n.y0, n.y1, n.z0, n.z1] : [n.x0, n.x1, -spec.through, spec.through, spec.bottom, wallTop(n)];
  const out = [{ tag: 'solid', box: [x0 + spec.endInset, x1 - spec.endInset, y0, y1, z0, z1] },
               { tag: 'bounds', box: boundsBox(free ? freeBounds('fracWall', n) : madeBounds(n)) }];
  for (const o of n.openings ?? []) out.push({ tag: 'gap', box: [o.x0, o.x1, y0, y1, Math.max(o.z0, z0), Math.min(o.z1, z1)] });
  // each face a thin box on its plane, tagged with what it shows (wall_faces.js faceOf)
  for (const [X, y] of [['A', y1], ['B', y0]]) out.push({ tag: `face ${JSON.stringify(faceOf(n, X))}`, box: [x0, x1, y, y, z0, z1] });
  return out;
}
function slabFeatures(n) {
  const free = n.free === 1, out = [{ tag: 'bounds', box: boundsBox(free ? freeBounds('fracSlab', n) : slabBounds(n)) }];
  for (const h of n.holes ?? []) out.push({ tag: 'hole', box: [h.x0, h.x1, h.y0, h.y1, 0, 0] });
  return out;
}
// ground.py corners_and_faces for a patch, block or ramp: each face's corners and its outward normal (ground.py
// _normal, Newell's)
function groundFaces(n) {
  const [x0, x1, y0, y1] = [n.x0, n.x1, n.y0, n.y1], [z0, z1] = n.free === 1 ? [n.z0, n.z1] : groundBox(n).slice(4);
  const ramp = n.shape === 'ramp';
  const c = ramp ? [[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x1, y0, z1], [x1, y1, z1]]
    : [[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]];
  const loops = ramp ? [[0, 4, 5, 3], [1, 2, 5, 4], [0, 1, 4], [3, 5, 2], [0, 3, 2, 1]]
    : [[4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [0, 3, 2, 1]];
  return loops.map(l => ({ pts: l.map(i => c[i]), normal: newell(l.map(i => c[i])) }));
}
function newell(pts) {
  const n = [0, 0, 0];
  pts.forEach((a, i) => {
    const b = pts[(i + 1) % pts.length];
    n[0] += (a[1] - b[1]) * (a[2] + b[2]); n[1] += (a[2] - b[2]) * (a[0] + b[0]); n[2] += (a[0] - b[0]) * (a[1] + b[1]);
  });
  const l = Math.hypot(...n);
  return n.map(v => v / l);
}
const faceKey = (pts, normal) => `${pts.map(p => p.map(r6).join(',')).sort().join(' ')} | ${normal.map(v => r6(v)).join(',')}`;
const featureKey = f => `${f.tag} ${f.box.map(r6).join(',')}`;

// Whether the new numbers' shape turned by `turn` (none, or H) and moved by `shift` is the old one mirrored by `mirror`.
function sameShape(kind, before, after, mirror, shift, turn, what) {
  const place = p => T(shift)(turn(p));
  if (kind === 'ground' && before.shape !== 'rock') {
    const old = groundFaces(before).map(f => faceKey(f.pts.map(mirror), mirror(f.normal))).sort();
    // (a normal turns with the piece, and is not moved)
    const now = groundFaces(after).map(f => faceKey(f.pts.map(place), turn(f.normal))).sort();
    assert.deepEqual(now, old, `${what}: the faces`);
    const bounds = n => boundsBox(n.free === 1 ? freeBounds('ground', n) : groundBounds(n));
    near(boxThrough(bounds(after), place), boxThrough(bounds(before), mirror), `${what}: the bounds`);
    return;
  }
  if (kind === 'ground') {
    const old = before.points.map(mirror).map(p => p.map(r6).join(',')).sort(), now = after.points.map(place).map(p => p.map(r6).join(',')).sort();
    assert.deepEqual(now, old, `${what}: the points`);
    near(boxThrough([after.x0, after.x1, after.y0, after.y1, 0, 0], place), boxThrough([before.x0, before.x1, before.y0, before.y1, 0, 0], mirror), `${what}: the footprint`);
    return;
  }
  const features = kind === 'fracWall' ? wallFeatures : slabFeatures;
  const old = features(before).map(f => featureKey({ ...f, box: boxThrough(f.box, mirror) })).sort();
  const now = features(after).map(f => featureKey({ ...f, box: boxThrough(f.box, place) })).sort();
  assert.deepEqual(now, old, what);
}
const KEY = { fracWall: 'wall', fracSlab: 'slab', ground: 'ground' };
// Mirror `g` on `axis`, check the shape and the blasts, mirror it back and check it is what it was (`again`: the
// spelling it comes back in, when not its own) with its pose back (D·shift1 + shift2 = 0). Gives the first result.
function check(g, axis, what, { again = g, options = {}, before = g[KEY[g.kind]] } = {}) {
  const r = mirroredMade(g, axis, options);
  assert.ok(!r.refused, `${what}: refused (${r.refused})`);
  const turn = r.halfTurn ? H : p => p, place = p => T(r.shift)(turn(p)), mirror = D(axis);
  sameShape(g.kind, before, r.generated[KEY[g.kind]], mirror, r.shift, turn, what);
  // a blast stays where its mirror image is
  (g.blasts ?? []).forEach((b, i) => {
    near(place(r.generated.blasts[i].at), mirror(b.at), `${what}: blast ${i}`);
    assert.equal(r.generated.blasts[i].radius, b.radius);
  });
  const back = mirroredMade(r.generated, axis, options);
  assert.deepEqual(back.generated, again, `${what}: mirrored twice`);
  // (the pose after two mirrors across the same plane F: F·(F·A·D·T(s1)·turn)·D·T(s2)·turn = A)
  const pose = p => D(axis)(T(r.shift)(turn(D(axis)(T(back.shift)(turn(p))))));
  near(pose([10, 20, 30]), [10, 20, 30], `${what}: the pose mirrored twice`);
  return r;
}

// ---- walls
// an older wall: a doorway off its middle and a window, a blast
const oldWall = { kind: 'fracWall', version: 1, blasts: [{ at: [60, 0, 100], radius: 96 }],
                  wall: { x0: 0, x1: 384, openings: [{ x0: 96, x1: 192, z0: -16, z1: 160 }, { x0: 240, x1: 336, z0: 72, z1: 168 }], seed: 3 } };
{
  const r = check(oldWall, 0, 'an older wall along it');
  // its x0 stays 0 (the tool's own numbers), its gaps mirrored within its length, the shift its length back
  assert.deepEqual(r.generated.wall, { x0: 0, x1: 384, openings: [{ x0: 48, x1: 144, z0: 72, z1: 168 }, { x0: 192, x1: 288, z0: -16, z1: 160 }], seed: 3 });
  assert.deepEqual(r.shift, [-384, 0, 0]);
  assert.deepEqual(r.generated.blasts, [{ at: [324, 0, 100], radius: 96 }]);
  assert.equal(r.generated.version, 1);
  // across it, by a caller that turns it: as it is along it, turned a half turn about its own Z
  const t = check(oldWall, 1, 'an older wall across it, turned', { options: { halfTurn: true } });
  assert.deepEqual([t.generated, t.shift, t.halfTurn], [r.generated, [384, 0, 0], true]);
  // across it otherwise: in the free form, its faces showing each other's side
  const a = check(oldWall, 1, 'an older wall across it', { again: freeRequest(oldWall) });
  assert.equal(a.generated.version, 5);
  assert.deepEqual([a.generated.wall.y0, a.generated.wall.y1, a.generated.wall.sides], [-8, 8, { A: 'B', B: 'A' }]);
  assert.deepEqual(a.shift, [0, 0, 0]);
  assert.deepEqual(mirroredMade(oldWall, 2), { refused: MIRROR_WORDS.wallUp });
  // (a made shape is a script's: refused on every axis, in its own words)
  for (const axis of [0, 1, 2])
    assert.deepEqual(mirroredMade({ kind: 'shell', version: 1, shell: { skins: [], parts: [] } }, axis), { refused: MIRROR_WORDS.shell });
}
{
  // an older plain wall one storey tall, one tile long
  const g = { kind: 'fracWall', version: 4, wall: { x0: 0, x1: 96, openings: [{ x0: 0, x1: 96, z0: 72, z1: 168 }], seed: 9, storeys: 1 } };
  check(g, 0, 'a one-storey wall along it');
  const a = check(g, 1, 'a one-storey wall across it', { again: freeRequest(g) });
  assert.equal(a.generated.wall.plain, true);
}
// a free-form wall off the tiles: face B of another look, its faces off its line, a turned, flipped, slid mapping
const UFO = { mesh: 'CLrgScout_FRAC.Meshes.UFO_WallA_FRACTURED', measure: 1 };
const freeWall = { kind: 'fracWall', version: 5, blasts: [{ at: [10.5, -6, 40], radius: 96 }, { at: [300, 10, 250], radius: 192 }],
  wall: { x0: -50.25, x1: 333.5, openings: [{ x0: 0, x1: 96, z0: -16, z1: 160 }, { x0: 200.5, x1: 280, z0: 72, z1: 168 }], seed: 2, free: 1,
          y0: -6, y1: 10, z0: -16, z1: 300, tall: 'repeat', sides: { B: { look: UFO, side: 'A' } },
          mapping: { surfaces: { faces: { mode: 'size', u: 96, v: 64, turn: 30, flipU: true, offsetU: 0.25, offsetV: -0.5 } } } } };
{
  const r = check(freeWall, 0, 'a free-form wall along it');
  const w = r.generated.wall;
  assert.deepEqual([w.x0, w.x1, r.shift], [-333.5, 50.25, [0, 0, 0]]);
  assert.deepEqual(w.openings, [{ x0: -280, x1: -200.5, z0: 72, z1: 168 }, { x0: -96, x1: 0, z0: -16, z1: 160 }]);
  assert.deepEqual(w.sides, freeWall.wall.sides);                                   // (each face on its own side)
  assert.deepEqual(w.mapping.surfaces.faces, { mode: 'size', u: 96, v: 64, turn: -30, flipU: true, offsetU: -0.25, offsetV: -0.5 });
  const a = check(freeWall, 1, 'a free-form wall across it');
  const n = a.generated.wall;
  assert.deepEqual([n.y0, n.y1, n.openings, n.x0, n.x1], [-10, 6, freeWall.wall.openings, -50.25, 333.5]);
  // what face B showed (side A of the other look) face A shows, and face B shows the wall's own side A
  assert.deepEqual(n.sides, { A: { look: UFO, side: 'A' }, B: 'A' });
  assert.deepEqual(n.mapping, freeWall.wall.mapping);                              // (the faces change places, the mapping stays)
  assert.deepEqual(a.generated.blasts.map(b => b.at), [[10.5, 6, 40], [300, -10, 250]]);
  assert.deepEqual(mirroredMade(freeWall, 2), { refused: MIRROR_WORDS.wallUp });
}

// ---- floors and roofs
const oldSlab = { kind: 'fracSlab', version: 1, blasts: [{ at: [150, 40, 0], radius: 96 }],
                  slab: { x0: 0, x1: 384, y0: 0, y1: 288, holes: [{ x0: 96, x1: 192, y0: 0, y1: 96 }, { x0: 288, x1: 384, y0: 192, y1: 288 }], seed: 4 } };
{
  const r = check(oldSlab, 0, 'an older roof on X');
  assert.deepEqual([r.generated.slab.holes, r.shift], [[{ x0: 192, x1: 288, y0: 0, y1: 96 }, { x0: 0, x1: 96, y0: 192, y1: 288 }], [-384, 0, 0]]);
  const y = check(oldSlab, 1, 'an older roof on Y');
  assert.deepEqual([y.generated.slab.holes, y.shift], [[{ x0: 96, x1: 192, y0: 192, y1: 288 }, { x0: 288, x1: 384, y0: 0, y1: 96 }], [0, -288, 0]]);
  assert.deepEqual(mirroredMade(oldSlab, 2), { refused: MIRROR_WORDS.slabUp });
}
const freeSlab = { kind: 'fracSlab', version: 4, blasts: [{ at: [150, 100, 0], radius: 192 }],
  slab: { x0: -20, x1: 400.5, y0: 10, y1: 250, holes: [{ x0: 100, x1: 196, y0: 40, y1: 136 }], seed: 1, look: 'floor', free: 1, z0: 192, z1: 194,
          mapping: { surfaces: { top: { mode: 'size', u: 192, v: 96, turn: -45, offsetU: 0.3, offsetV: 0.7 },
                                 underside: { mode: 'fit', modeV: 'count', u: 1, v: 2.5, flipV: true, offsetV: 0.2 } } } } };
{
  const r = check(freeSlab, 0, 'a free-form floor on X');
  assert.deepEqual([r.generated.slab.x0, r.generated.slab.x1, r.generated.slab.holes, r.shift], [-400.5, 20, [{ x0: -196, x1: -100, y0: 40, y1: 136 }], [0, 0, 0]]);
  assert.deepEqual(r.generated.slab.mapping.surfaces, { top: { mode: 'size', u: 192, v: 96, turn: 45, offsetU: -0.3, offsetV: 0.7 },
                                                        underside: { mode: 'fit', modeV: 'count', u: 1, v: 2.5, flipV: true, offsetU: -1, offsetV: 0.2 } });
  const y = check(freeSlab, 1, 'a free-form floor on Y');
  assert.deepEqual(y.generated.slab.mapping.surfaces.underside, { mode: 'fit', modeV: 'count', u: 1, v: 2.5, flipV: true, offsetV: 2.3 });
  assert.deepEqual(mirroredMade(freeSlab, 2), { refused: MIRROR_WORDS.slabUp });
}

// ---- ground shapes
const block = { kind: 'ground', version: 1, ground: { shape: 'block', x0: 0, x1: 192, y0: 0, y1: 96, height: 64, look: 'grass' } };
const patch = { kind: 'ground', version: 3, ground: { shape: 'patch', x0: 0, x1: 288, y0: 0, y1: 192 } };
const ramp = { kind: 'ground', version: 1, ground: { shape: 'ramp', x0: 0, x1: 288, y0: 0, y1: 96, height: 96 } };
for (const [g, what] of [[block, 'an older block'], [patch, 'an older patch']]) {
  const x = check(g, 0, `${what} on X`), y = check(g, 1, `${what} on Y`), z = check(g, 2, `${what} on Z`);
  assert.deepEqual([x.generated, y.generated, z.generated], [g, g, g]);              // (a box is its own mirror image)
  const box = groundBox(g.ground);
  assert.deepEqual([x.shift, y.shift, z.shift], [[-g.ground.x1, 0, 0], [0, -g.ground.y1, 0], [0, 0, -(box[4] + box[5])]]);
}
{
  const y = check(ramp, 1, 'an older ramp across it');
  assert.deepEqual([y.generated, y.shift], [ramp, [0, -96, 0]]);
  assert.deepEqual(mirroredMade(ramp, 0), { refused: MIRROR_WORDS.rampAlong });
  assert.deepEqual(mirroredMade(ramp, 2), { refused: MIRROR_WORDS.rampUp });
  // along its slope, by a caller that turns it: the same ramp turned a half turn about its own Z
  const x = check(ramp, 0, 'an older ramp along it, turned', { options: { halfTurn: true } });
  assert.deepEqual([x.generated, x.shift, x.halfTurn], [ramp, [0, 96, 0], true]);
}
// a free-form ramp and block with mappings on their top and sides
const freeRamp = { kind: 'ground', version: 5, ground: { shape: 'ramp', x0: 0, x1: 300, y0: -48, y1: 100, seed: 1, free: 1, z0: 0, z1: 96,
  mapping: { surfaces: { top: { mode: 'size', u: 64, v: 64, turn: 15, offsetV: 0.4 }, sides: { mode: 'count', u: 3, v: 1, offsetU: 0.2 } } } } };
const freeBlock = { kind: 'ground', version: 5, ground: { shape: 'block', x0: -10, x1: 170.5, y0: 5, y1: 101, seed: 1, look: 'concrete', free: 1, z0: 0, z1: 64,
  mapping: { surfaces: { top: { mode: 'count', modeV: 'size', u: 2.5, v: 128, offsetU: 0.1, world: true }, sides: { mode: 'size', u: 96, v: 32, turn: 90, offsetV: 0.5 } } } } };
{
  const y = check(freeRamp, 1, 'a free-form ramp across it');
  assert.deepEqual([y.generated.ground.y0, y.generated.ground.y1], [-100, 48]);
  assert.deepEqual(y.generated.ground.mapping.surfaces, { top: { mode: 'size', u: 64, v: 64, turn: -15, offsetV: -0.4 },
                                                          sides: { mode: 'count', u: 3, v: 1, offsetU: -3.2 } });
  const x = check(freeRamp, 0, 'a free-form ramp along it, turned', { options: { halfTurn: true } });
  assert.deepEqual([x.generated, x.shift], [y.generated, [0, 0, 0]]);
  for (const axis of [0, 1, 2]) check(freeBlock, axis, `a free-form block on ${'XYZ'[axis]}`);
  const z = mirroredMade(freeBlock, 2).generated.ground;
  assert.deepEqual([z.z0, z.z1, z.mapping.surfaces.top], [-64, 0, freeBlock.ground.mapping.surfaces.top]);      // (its top keeps its mapping)
  assert.deepEqual(z.mapping.surfaces.sides, { mode: 'size', u: 96, v: 32, turn: -90, offsetV: -0.5 });
}
// rocks: 24 points in rings of 7 (on the ground), 8, 6 and 3
const ring = (n, z, reach, start) => Array.from({ length: n }, (_, k) => {
  const t = start + 2 * Math.PI * k / n;
  return [r6(96 + 80 * reach * Math.cos(t)), r6(96 + 70 * reach * Math.sin(t)), z(k)];
});
const POINTS = [...ring(7, () => 0, 0.85, 0.3), ...ring(8, k => 30 + 2 * k, 0.95, 0.1), ...ring(6, k => 60 + 3 * k, 0.6, 0.7), ...ring(3, k => 88 + 4 * k, 0.2, 1.1)];
const rock = { kind: 'ground', version: POINTS_VERSION, ground: { shape: 'rock', x0: 0, x1: 192, y0: 0, y1: 192, height: 96, seed: 5, look: 'rock', points: POINTS } };
{
  const x = check(rock, 0, 'a rock with moved points on X'), y = check(rock, 1, 'a rock with moved points on Y');
  assert.deepEqual([x.shift, y.shift], [[-192, 0, 0], [0, -192, 0]]);
  // each ring turned round, the ground ring still first
  const p = x.generated.ground.points;
  assert.deepEqual(p.slice(0, 7), POINTS.slice(0, 7).reverse().map(([a, b, c]) => [r6(192 - a), b, c]));
  assert.deepEqual(p.slice(21), POINTS.slice(21).reverse().map(([a, b, c]) => [r6(192 - a), b, c]));
  assert.ok(p.slice(0, 7).every(q => q[2] === 0));
  assert.deepEqual(mirroredMade(rock, 2), { refused: MIRROR_WORDS.rockUp });
  // a rock of its seed alone: mirrored by its seed's points (the server's), and mirrored back, its seed's rock again
  const seedRock = { kind: 'ground', version: 1, ground: { shape: 'rock', x0: 0, x1: 192, y0: 0, y1: 192, height: 96, seed: 5, look: 'rock' } };
  assert.deepEqual(mirroredMade(seedRock, 0), { refused: MIRROR_WORDS.rockPoints });
  const s = check(seedRock, 0, 'a rock of its seed on X', { options: { seedPoints: POINTS }, before: { ...seedRock.ground, points: POINTS } });
  assert.equal(s.generated.version, POINTS_VERSION);
  const free = { kind: 'ground', version: 5, ground: { shape: 'rock', x0: -96, x1: 96, y0: 0, y1: 192, seed: 5, free: 1, z0: 0, z1: 96,
                                                        points: POINTS.map(([a, b, c]) => [a - 96, b, c]) } };
  const f = check(free, 1, 'a free-form rock on Y');
  assert.deepEqual([f.generated.ground.y0, f.generated.ground.y1, f.generated.version], [-192, 0, 5]);
}

// ---- a mapping's pattern lands mirrored and reads the right way round: on the surface's axis k the mirrored point
// takes the opposite coordinate, on the other the same; the image's handedness (the sign of d(U, V) / d(a, b)) kept
{
  const surfaces = [{ mode: 'size', u: 96, v: 64 }, { mode: 'size', u: 96, v: 64, turn: 30, flipU: true, offsetU: 0.25, offsetV: -0.5 },
    { mode: 'count', u: 2.5, v: 3, turn: -70, flipV: true, offsetU: 0.1 }, { mode: 'fit', modeV: 'size', u: 1, v: 48, turn: 180, offsetV: 0.3 },
    { mode: 'count', modeV: 'fit', u: 4, v: 1, turn: 90, flipU: true, flipV: true, offsetU: -0.4, offsetV: 0.6, world: true }];
  const extent = [-50.25, 333.5, -16, 300], origin = [1234.5, -16];
  for (const s of surfaces) for (const k of [0, 1]) {
    const m = mirroredSurface(s, k), mirrored = [0, 1].map(j => (j === k ? [-extent[2 * j + 1], -extent[2 * j]] : [extent[2 * j], extent[2 * j + 1]])).flat();
    // (a world-aligned size is placed exactly about the world's origin on its axis; a count or fit anywhere)
    const o2 = origin.map((v, j) => (j === k ? -v : v));
    for (const [a, b] of [[0, 0], [10, 20], [-50.25, 300], [200, -16], [77.7, 123.4]]) {
      const was = uv(s, a, b, extent, origin), now = uv(m, k === 0 ? -a : a, k === 1 ? -b : b, mirrored, o2);
      near(now, was.map((v, j) => (j === k ? -v : v)), `${JSON.stringify(s)} on ${k}: (${a}, ${b})`, 1e-6);
    }
    const det = (f, a, b) => { const p = f(a, b), pa = f(a + 1, b), pb = f(a, b + 1); return (pa[0] - p[0]) * (pb[1] - p[1]) - (pa[1] - p[1]) * (pb[0] - p[0]); };
    const d0 = det((a, b) => uv(s, a, b, extent, origin), 3, 4), d1 = det((a, b) => uv(m, a, b, mirrored, o2), -3, 4);
    assert.ok(d0 * d1 > 0, `${JSON.stringify(s)} on ${k}: the image reads the right way round`);
    assert.deepEqual(mirroredSurface(m, k), s, `${JSON.stringify(s)} on ${k}: mirrored twice`);
  }
  // on a whole piece: a free wall's faces along it, a free slab's top and underside on Y, as the numbers' extents read
  const w = mirroredMade(freeWall, 0).generated.wall, s0 = freeWall.wall.mapping.surfaces.faces;
  near(uv(w.mapping.surfaces.faces, -100, 50, surfaceExtent('fracWall', w, 'faces')),
       uv(s0, 100, 50, surfaceExtent('fracWall', freeWall.wall, 'faces')).map((v, j) => (j ? v : -v)), 'a wall face along it');
  const sl = mirroredMade(freeSlab, 1).generated.slab;
  for (const role of ['top', 'underside']) {
    near(uv(sl.mapping.surfaces[role], 30, -60, surfaceExtent('fracSlab', sl, role)),
         uv(freeSlab.slab.mapping.surfaces[role], 30, 60, surfaceExtent('fracSlab', freeSlab.slab, role)).map((v, j) => (j ? -v : v)), `a floor's ${role} on Y`);
  }
  const rp = mirroredMade(freeRamp, 1).generated.ground;
  near(uv(rp.mapping.surfaces.top, 120, -30, surfaceExtent('ground', rp, 'top')),
       uv(freeRamp.ground.mapping.surfaces.top, 120, 30, surfaceExtent('ground', freeRamp.ground, 'top')).map((v, j) => (j ? -v : v)), "a ramp's slope across it");
}

// ---- the cases test_made_mirror.py builds with the generators: the page gives their mirrored numbers, and the mesh
// requests it sends the editor's server for the old and the new numbers (scene_pieces.js draws a free-form piece by
// made_free.js freeNumbers, an older one by walls.js madeWallNumbers, madeSlabNumbers or ground.js madeGroundNumbers)
{
  const request = g => {
    const n = g[KEY[g.kind]];
    if (isFree(g)) return freeNumbers(g.kind, n);
    return g.kind === 'fracWall' ? madeWallNumbers(n) : g.kind === 'fracSlab' ? madeSlabNumbers(n) : madeGroundNumbers(n);
  };
  const { cases } = JSON.parse(readFileSync(new URL('./made_mirror_cases.json', import.meta.url), 'utf8'));
  assert.ok(cases.length >= 20);
  for (const c of cases) {
    const r = check(c.generated, c.axis, c.name, { options: { halfTurn: c.halfTurn, seedPoints: c.seedPoints ?? null },
                                                   ...(c.seedPoints ? { before: { ...c.generated.ground, points: c.seedPoints } } : {}),
                                                   ...(c.shapeOnly && c.generated.version !== 5 ? { again: freeRequest(c.generated) } : {}) });
    assert.deepEqual(r, c.mirrored, c.name);
    assert.deepEqual([request(c.generated), request(r.generated)], [c.requests.before, c.requests.after], `${c.name}: the mesh requests`);
  }
}

// ---- a placed model: one factor of its signed scale turned, its pivot kept (the cases' `models`)
{
  const { models } = JSON.parse(readFileSync(new URL('./made_mirror_cases.json', import.meta.url), 'utf8'));
  assert.ok(models.length >= 4);
  for (const c of models) assert.deepEqual(mirroredMade(c.generated, c.axis), c.mirrored, c.name);
}

// ---- what is refused, and numbers that are not a made piece's
assert.deepEqual(mirroredMade({ kind: 'relit', version: 1 }, 0), { refused: MIRROR_WORDS.kind });
assert.deepEqual(mirroredMade({ kind: 'shell', version: 1, shell: {} }, 0), { refused: MIRROR_WORDS.shell });
assert.deepEqual(mirroredMade({ kind: 'fracWall', version: 5, wall: { ...freeWall.wall, x1: 'long' } }, 0), { refused: MIRROR_WORDS.numbers });
assert.deepEqual(mirroredMade({ kind: 'fracSlab', version: 1, slab: { x0: 0, x1: 96, y0: 0 } }, 1), { refused: MIRROR_WORDS.numbers });
assert.throws(() => mirroredMade(oldWall, 3), RangeError);
// (the request given is left as it was)
const copy = structuredClone(freeWall);
mirroredMade(freeWall, 0); mirroredMade(freeWall, 1);
assert.deepEqual(freeWall, copy);
console.log('made_mirror_test: ok');
