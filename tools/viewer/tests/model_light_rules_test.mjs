// A placed model's baked light on the page (model_light_rules.js; the asset library plan's stage L3a): the corners a
// part made at a scale draws, a layout's file read, whether it fits the parts drawn, whether a placement is lit by the
// last Build's light or live and why (every reason, in order), its words, and the numbers each vertex is lit by, a cut
// model's parts each by its own cut's lightmap. Run: node tools/viewer/tests/model_light_rules_test.mjs
import assert from 'node:assert/strict';
import { packedAffine, packedUvs } from '../web/baked_rules.js';
import { sameRecord } from '../web/build_light_rules.js';
import { scaledArrays } from '../web/made_models.js';
import { BUILT, LIVE, REASON_WORDS, builtPlacement, changeOf, keptCorners, layoutFits, layoutKey, lightWords, modelBakedArrays,
         modelLightState, readLayout } from '../web/model_light_rules.js';

const PL = 'TheWorld.PersistentLevel.';

// ---- the corners a part made at a scale draws: each kept triangle's, through its index at scale one
assert.deepEqual([...keptCorners(null, [0, 2])], [0, 1, 2, 6, 7, 8]);
assert.deepEqual([...keptCorners(new Uint32Array([9, 10, 11, 12, 13, 14]), [1])], [12, 13, 14]);
// (scaledArrays names the triangles it keeps: one of no area at the scale is left out)
const tri = (a, b, c) => [...a, ...b, ...c];
const base = { positions: [...tri([0, 0, 0], [0, 0, 10], [10, 0, 0]), ...tri([0, 0, 0], [0, 0, 0], [0, 0, 0]), ...tri([0, 0, 0], [0, 10, 0], [10, 0, 0])],
               normals: Array(27).fill(0).map((_, i) => (i % 3 === 1 ? 1 : 0)), uvs: Array(18).fill(0).map((_, i) => (i % 4) / 4) };
assert.deepEqual(scaledArrays(base, [-1, 2, 1]).kept, [0, 2]);

// ---- a layout's file: a triangle's cut (uint16), then a corner's coordinates (float32 pairs), little-endian
function layoutFile(cuts, uvs) {
  const buffer = new ArrayBuffer(cuts.length * 2 + uvs.length * 4), view = new DataView(buffer);
  cuts.forEach((c, t) => view.setUint16(2 * t, c, true));
  uvs.forEach((v, k) => view.setFloat32(cuts.length * 2 + 4 * k, v, true));
  return buffer;
}
const record = { triangles: 3, none: 65535, key: 'k', cuts: [{ cut: 0, layout: 'L0' }, { cut: 1, layout: 'L1' }] };
const uvs = [0, 0, 0.5, 0, 0, 0.5, 0.25, 0.25, 1, 0.25, 0.25, 1, 0.5, 0.5, 0.75, 0.5, 0.5, 0.75];
const file = readLayout(layoutFile([0, 1, 65535], uvs), record);
assert.deepEqual([...file.cuts], [0, 1, 65535]);
assert.deepEqual([...file.uvs], uvs);
assert.equal(file.none, 65535);
assert.equal(readLayout(new ArrayBuffer(10), record), null);
assert.equal(readLayout(layoutFile([0], [0, 0, 0, 0, 0, 0]), { triangles: 0 }), null);

// ---- whether a layout fits the parts drawn: at scale one a vertex a corner of the whole, at a scale corners within it
assert.ok(layoutFits([{ count: 9, corners: null }, { count: 9, corners: null }], record));
assert.ok(layoutFits([{ count: 3, corners: new Uint32Array([3, 4, 5]) }], record));
assert.ok(!layoutFits([{ count: 6, corners: null }], record));
assert.ok(!layoutFits([{ count: 3, corners: new Uint32Array([3, 4, 9]) }], record));
assert.ok(!layoutFits([{ count: 3, corners: new Uint32Array([3, 4]) }], record));
assert.ok(!layoutFits([], record));

// ---- the Build's record of a placement, and how a record differs from its record as built
const row = { placement: 'big', actor: `${PL}XComLevelActor_131_copy3`, asset: 'crate', digest: 'd'.repeat(64), key: 'k',
              parts: [{ cut: 0, actor: `${PL}XComLevelActor_471`, component: `${PL}XComLevelActor_471.StaticMeshComponent_4`, layout: 'L0' },
                      { cut: 1, actor: `${PL}XComLevelActor_472`, component: `${PL}XComLevelActor_472.StaticMeshComponent_4`, layout: 'L1' }] };
assert.equal(builtPlacement({ placements: [row] }, row.actor), row);
assert.equal(builtPlacement({ placements: [row] }, `${PL}Other`), null);
assert.equal(builtPlacement(null, row.actor), null);
const asBuilt = { id: 'big', actor: row.actor, location: [0, 0, 0], rotation: [0, 0, 0],
                  generated: { kind: 'model', version: 1, model: { asset: 'crate', revision: 1 }, scale: [15, 15, 15] } };
assert.equal(changeOf(asBuilt, asBuilt, sameRecord), null);
assert.equal(changeOf({ ...asBuilt, flags: { cover: false } }, asBuilt, sameRecord), null);      // (flags light nothing)
assert.equal(changeOf({ ...asBuilt, prefab: 'p1' }, asBuilt, sameRecord), null);                 // (nor a prefab's id)
assert.equal(changeOf({ ...asBuilt, generated: { ...asBuilt.generated, scale: [-15, 15, 15] } }, asBuilt, sameRecord), 'sized');
assert.equal(changeOf({ ...asBuilt, generated: { ...asBuilt.generated, model: { asset: 'lamp', revision: 1 } } }, asBuilt, sameRecord), 'sized');
assert.equal(changeOf({ ...asBuilt, location: [96, 0, 0] }, asBuilt, sameRecord), 'moved');
assert.equal(changeOf({ ...asBuilt, rotation: [0, 16384, 0] }, asBuilt, sameRecord), 'moved');
assert.equal(changeOf({ ...asBuilt, from: { actor: 'x' } }, asBuilt, sameRecord), 'changed');
assert.equal(changeOf(asBuilt, null, sameRecord), 'changed');

// ---- the decision, each reason in its order: the first that holds
const pieces = { [row.parts[0].component]: { lightmap: {} }, [row.parts[1].component]: { lightmap: {} } };
const ready = { state: 'ready', record };
const good = { look: true, build: 'ready', row, asBuilt: true, change: null, reached: false, entry: { record: { digest: row.digest } },
               drawn: true, layout: ready, fits: true, pieces };
assert.deepEqual(modelLightState(good), { baked: true, reason: null, parts: row.parts.map(p => p.component) });
const reasons = [
  ['missing', { entry: { missing: true } }],
  ['look', { look: false }],
  ['unbuilt', { build: 'unbuilt' }], ['quick', { build: 'quick' }], ['unlit', { build: 'unlit' }], ['asking', { build: 'asking' }],
  ['failed', { build: 'failed' }], ['other-map', { build: 'other-map' }],
  ['placed-since', { asBuilt: false }],
  ['left-out', { row: null }],
  ['sized', { change: 'sized' }], ['moved', { change: 'moved' }], ['changed', { change: 'changed' }],
  ['reading', { entry: {} }],
  ['asset-changed', { entry: { record: { digest: 'e'.repeat(64) } } }],
  ['light-changed', { reached: true }],
  ['drawing', { drawn: false }],
  ['loading-layout', { layout: null }], ['loading-layout', { layout: { state: 'loading' } }],
  ['unreadable', { layout: { state: 'failed', error: 'no' } }],
  ['layout', { layout: { state: 'ready', record: { ...record, key: 'other' } } }],
  ['layout', { layout: { state: 'ready', record: { ...record, cuts: [record.cuts[0]] } } }],
  ['layout', { layout: { state: 'ready', record: { ...record, cuts: [record.cuts[0], { cut: 1, layout: 'L9' }] } } }],
  ['layout', { fits: false }],
  ['layout', { row: { ...row, parts: [row.parts[1], row.parts[0]] } }],
  ['part-missing', { pieces: { [row.parts[0].component]: { lightmap: {} } } }],
  // (a record with no lightmap, the sun's shadow alone: a model copied from a piece with no texture lightmap, F-572)
  ['no-lightmap', { pieces: { ...pieces, [row.parts[1].component]: { sunShadow: { texture: 'build-9' } } } }],
  ['part-missing', { row: { ...row, parts: [row.parts[0], { ...row.parts[1], component: null }] } }],
  ['part-missing', { placed: component => component === row.parts[0].component }],
];
for (const [reason, change] of reasons) assert.deepEqual(modelLightState({ ...good, ...change }), { baked: false, reason }, reason);
// (an earlier reason wins over a later: a quick build of a moved placement says the quick build)
assert.equal(modelLightState({ ...good, build: 'quick', change: 'moved' }).reason, 'quick');
assert.equal(modelLightState({ ...good, change: 'moved', entry: { record: { digest: 'e' } } }).reason, 'moved');
assert.equal(modelLightState({ look: true }).reason, 'unbuilt');

// ---- its words: one for every reason, a baked one with its parts
for (const [reason] of reasons) {
  const words = lightWords({ baked: false, reason });
  assert.ok(words.text.startsWith('Live light: ') && words.text.length > 14, reason);
  assert.equal(words.text, `Live light: ${REASON_WORDS[reason]}`);
}
// (every reason the decision gives has its words, and the wiring's own, the prefab builder's)
assert.equal(Object.keys(REASON_WORDS).length, new Set(reasons.map(r => r[0])).size + 1);
assert.ok(lightWords({ baked: false, reason: 'builder' }).text.includes('prefab builder'));
assert.equal(lightWords({ baked: true, parts: ['a'] }).text, "Baked light: the last Build's");
assert.equal(lightWords({ baked: true, parts: ['a', 'b'] }).text, "Baked light: the last Build's, in 2 parts");
assert.equal(lightWords({ baked: false, reason: 'quick' }).text, 'Live light: a quick build (it lights a model evenly)');
assert.ok(!/untried/i.test(Object.values(REASON_WORDS).join(' ')));

// ---- the numbers each vertex is lit by: its cut's lightmap moved into the packed atlas, a vertex in no cut live
const packed = { width: 2048, height: 1024 };
const lm0 = { uvScale: [0.25, 0.5], uvBias: [0.5, 0.25], scale0: [1, 2, 3], scale1: [4, 5, 6] };
const lm1 = { uvScale: [0.5, 0.5], uvBias: [0, 0], scale0: [0.5, 0.5, 0.5], scale1: [1, 1, 1] };
const atlas = { width: 1024, height: 1024 }, place0 = { x: 0, y: 0 }, place1 = { x: 1024, y: 0 };
const lit = [{ affine: packedAffine(lm0, atlas, place0, packed), shadow: [1, 1, 0, 0], scale0: lm0.scale0, scale1: lm0.scale1, mark: 2 },
             { affine: packedAffine(lm1, atlas, place1, packed), shadow: null, scale0: lm1.scale0, scale1: lm1.scale1, mark: 1 }];
// (the affine is packedUvs' sums)
const one = packedUvs([0.5, 0.5], lm0, atlas, place0, packed);
const a = lit[0].affine;
assert.deepEqual([0.5 * a[0] + a[2], 0.5 * a[1] + a[3]], [one[0], one[1]]);
const arrays = modelBakedArrays(9, null, file, lit);
assert.equal(arrays.live, 3);
const at = i => ({ uv: [...arrays.uvs.subarray(i * 4, i * 4 + 4)], both: [...arrays.both.subarray(i * 7, i * 7 + 7)] });
// (corner 1 of triangle 0: cut 0's lightmap at (0.5, 0), its shadow map, scale0 and its mark 2 + 4, scale1)
assert.deepEqual(at(1).uv, [0.5 * a[0] + a[2], a[3], 0.5, 0]);
assert.deepEqual(at(1).both, [1, 2, 3, 2 + BUILT, 4, 5, 6]);
// (triangle 1 by cut 1, no shadow map; triangle 2 in no cut: live)
const b = lit[1].affine;
assert.deepEqual(at(4).uv, [1 * b[0] + b[2], 0.25 * b[1] + b[3], 0, 0]);
assert.equal(at(4).both[3], 1 + BUILT);
for (const i of [6, 7, 8]) assert.deepEqual(at(i).both, [0, 0, 0, LIVE, 0, 0, 0]);
// (a part made at a scale: its vertices' corners, here triangle 1 alone)
const scaled = modelBakedArrays(3, new Uint32Array([3, 4, 5]), file, lit);
assert.deepEqual([...scaled.uvs.subarray(4, 8)], at(4).uv);
assert.equal(scaled.live, 0);
// (a cut with no light: its vertices live)
assert.equal(modelBakedArrays(9, null, file, [lit[0], null]).live, 6);

// ---- the key a layout is kept by
assert.equal(layoutKey('d', '1,1,1'), 'd|1,1,1');

console.log('model_light_rules: ok');
