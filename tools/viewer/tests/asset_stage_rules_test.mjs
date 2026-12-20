// The asset view's stage light (web/asset_stage_rules.js; stage L3b): its sun's way and the game's rotation of it, a
// map's sun read back into a heading and height, the session's state kept or started, and what a Bake preview is given
// (the shared cases, tests/bake_stage_cases.json, which test_bake_preview.py holds the server's check to).
// Run: node tools/viewer/tests/asset_stage_rules_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { SUN_HEIGHT, START, bytesOf, hexOf, stageInputs, stageState, stageWords, sunDirection, sunOfDirection, sunRotation } from '../web/asset_stage_rules.js';

const cases = JSON.parse(readFileSync(new URL('./bake_stage_cases.json', import.meta.url), 'utf8'));
for (const c of cases.cases) assert.deepEqual(stageInputs(stageState(c.state, null), c.mapSun ?? null), c.inputs, c.name);

// a sun's way: down at its height, across at its heading; read back from its way
const d = sunDirection({ heading: 90, height: 30 });
assert.ok(Math.abs(d[0]) < 1e-12 && Math.abs(d[1] - Math.cos(Math.PI / 6)) < 1e-12 && Math.abs(d[2] + 0.5) < 1e-12);
const back = sunOfDirection(sunDirection({ heading: 312.5, height: 41.25 }));
assert.ok(Math.abs(back.heading - 312.5) < 1e-9 && Math.abs(back.height - 41.25) < 1e-9, JSON.stringify(back));
// (the height kept above the floor: a sun below SUN_HEIGHT[0] lights nothing)
assert.equal(sunOfDirection([1, 0, 0.2]).height, SUN_HEIGHT[0]);
// the game's rotation: whole units, the yaw in (-32768, 32768]
assert.deepEqual(sunRotation({ heading: 0, height: 90 }), [-16384, 0, 0]);
assert.deepEqual(sunRotation({ heading: 180, height: 45 }), [-8192, 32768, 0]);
assert.ok(sunRotation({ heading: 33.3333, height: 20.1 }).every(Number.isInteger));

// a session's state: kept where it reads, started where it does not; the test light a tile out from the model's box
const fresh = stageState(null, [-48, -48, 0, 48, 48, 120]);
assert.deepEqual(fresh.sun, { ...START });
assert.deepEqual(fresh.test.at, [144, -144, 216]);
assert.equal(fresh.test.on, false);
assert.equal(fresh.mode, 'stage');
const kept = stageState({ mode: 'map', sun: { heading: 400, height: 95 }, test: { on: true, brightness: 99, color: [1, 2] } }, null);
assert.deepEqual([kept.mode, kept.sun.heading, kept.sun.height, kept.test.on, kept.test.brightness], ['map', 40, 90, true, 16]);
assert.deepEqual(kept.test.color, [255, 214, 170], 'a colour that does not read: the start');
assert.equal(stageState({ mode: 'other' }).mode, 'stage');

// the words say what is reproduced and what is not
assert.match(stageWords('map', 'Bar'), /As in Bar: .*scenery.*lamps/);
assert.match(stageWords('map', 'Bar'), /Bake preview.*indirect sky light/);
assert.equal(stageInputs(fresh, cases.cases.at(-1).mapSun).map, undefined, 'Stage keeps its own black sky');
assert.equal(stageInputs(kept, { ...cases.cases.at(-1).mapSun, map: null }).map, undefined, 'no base map in a prefab');
assert.match(stageWords('stage', 'Bar'), /no sky light/);
assert.equal(hexOf([255, 16, 0]), '#ff1000');
assert.deepEqual(bytesOf('#FF1000'), [255, 16, 0]);
assert.equal(bytesOf('red'), null);
console.log('asset_stage_rules_test: ok');
