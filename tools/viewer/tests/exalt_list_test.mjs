// The EXALT view's list (exalt_list.js; the EXALT stages plan, Part B): what a data recovery or covert extraction
// needs and what is placed of it, the stages of its reinforcements with their points against the usual count, as the
// compiler's minimum says (tools/editor/tests/test_stream_edits.py KeptStages and AddedExalt hold its side), and a hold
// area's default size. Run: node tools/viewer/tests/exalt_list_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { streamEntryOf, streamOverride } from '../web/stream_records.js';
import { ARRAYS_NEEDED, clearedExalt, unplacedHolds, exaltList, HOLD_HEIGHT, holdAreas, holdTemplate, pointStages, setDestinations, stageKey } from '../web/exalt_list.js';
import { spawnKey, volumePlace } from '../web/spawns_view.js';

const L = 'TheWorld.PersistentLevel.';
const obj = (actor, kind, more = {}) => ({ actor: L + actor, kind, location: [0, 0, 40], rotation: [0, 0, 0], ...more });
const area = (n, seq, size) => obj(`XComCapturePointVolume_${n}`, 'capturePoint', {
  actorClass: 'XComCapturePointVolume', role: 'volume', group: `capture:XComCapturePointVolume_${n}`,
  box: { min: [0, 0, 76], max: [size[0] * 96, size[1] * 96, 256] }, values: { sequence: { value: seq, from: 'saved' } } });
const group = (points, units) => ({ points: points.map(p => L + p), origins: [], units, method: 'dropIn', dropHeight: 768 });
// Police Station's data recovery as its donor: two hold areas (the second listed first), its operative, an array, three
// points: P1 in the first stage, P2 in both, P3 in the second
const police = {
  missionObjects: [area(0, 1, [4, 6]), area(1, 0, [7, 6]), obj('XComSpawnPoint_7', 'operative'), obj('XComRadarArrayActor_0', 'radar'),
                   obj('P1', 'dropIn'), obj('P2', 'dropIn'), obj('P3', 'dropIn'), area(9, 0, [3, 3]) && obj('TriggerVolume_0', 'trigger', { group: 'evac' })],
  landings: [{ actors: [] }],
  waveSets: [{ system: 'XComWaveSystem_0', set: 1, event: null, disable: 'TransmitterCaptured',
               waves: [{ turn: 2, groups: [group(['P1', 'P2'], 3)] }, { turn: 4, groups: [group(['P1'], 4)] }] },
             { system: 'XComWaveSystem_0', set: 2, event: 'TransmitterCaptured', disable: 'DataRelayCaptured',
               waves: [{ turn: 0, groups: [group(['P2'], 1), group(['P3'], 1)] }] }] };

// ---- the hold areas in their order, the points' stages
assert.deepEqual(holdAreas(police).map(o => o.actor), [L + 'XComCapturePointVolume_1', L + 'XComCapturePointVolume_0']);
assert.deepEqual(setDestinations(police.waveSets[0]), [L + 'P1', L + 'P2']);
assert.deepEqual(pointStages(L + 'P2', police.waveSets).map(stageKey), ['XComWaveSystem_0|1', 'XComWaveSystem_0|2']);
assert.deepEqual(pointStages(L + 'P9', police.waveSets), []);

// ---- an added data recovery with nothing placed: every part and both stages short
let list = exaltList({ level: police, kind: 'CaptureAndHold', added: true });
assert.deepEqual(list.parts.map(p => [p.id, p.ok, p.state]), [['landing', false, 'no zone ticked'], ['hold:1', false, 'not placed'], ['hold:2', false, 'not placed'],
                                                              ['operative', false, 'not placed'], ['arrays', true, 'optional']]);
assert.equal(list.parts.find(p => p.id === 'arrays').optional, true);        // (a data recovery's arrays: none needed)
assert.match(list.parts[1].tip, /starts at 7 by 6 tiles/);
assert.match(list.parts[2].tip, /starts at 4 by 6 tiles/);
assert.deepEqual(list.stages.map(s => [s.words, s.when, s.units, s.count, s.ok, s.usual]),
                 [['While EXALT hacks hold area 1', 'turns 2 and 4', '3 to 4 units each', 0, false, 18],
                  ['After EXALT takes hold area 1', 'at once', '2 units', 0, false, 12]]);
assert.equal(list.missing, 6);
// ...every part placed, a donor point placed (P2: both stages) and one added to the second
const placed = new Set(['XComCapturePointVolume_0', 'XComCapturePointVolume_1', 'XComSpawnPoint_7', 'P2'].map(a => L + a));
list = exaltList({ level: police, kind: 'CaptureAndHold', added: true, placed: a => placed.has(a), landing: 'Landing zone 2',
                   adds: [{ actor: `${L}P1_copy1`, kind: 'dropIn', stage: { system: 'XComWaveSystem_0', set: 2 } }] });
assert.equal(list.missing, 0);
assert.deepEqual(list.stages.map(s => [s.actors, s.added, s.count]), [[[L + 'P2'], [], 1], [[L + 'P2'], [`${L}P1_copy1`], 2]]);
// (a wave brings at most a unit a point: one point, one unit a wave; two points among two groups, one each)
assert.deepEqual(list.stages.map(s => s.units), ['1 unit each', '2 units']);
assert.deepEqual(list.parts.map(p => p.state), ['Landing zone 2', 'placed', 'placed', 'placed', 'optional']);
assert.ok(list.parts[0].tip.includes('landing zone 2'));

// ---- a kept data recovery: as the map has it, nothing short; its deletes are (D8)
list = exaltList({ level: police, kind: 'CaptureAndHold' });
assert.equal(list.missing, 0);
assert.ok(!list.parts.some(p => p.id === 'landing'));      // (its own landing, as the map has it)
assert.deepEqual(list.stages.map(s => s.count), [2, 2]);
const gone = new Set([L + 'P3', L + 'P2', L + 'XComSpawnPoint_7']);
list = exaltList({ level: police, kind: 'CaptureAndHold', deleted: a => gone.has(a) });
assert.deepEqual(list.parts.filter(p => !p.ok).map(p => [p.id, p.state]), [['operative', 'deleted']]);
assert.deepEqual(list.stages.map(s => [s.count, s.ok]), [[1, true], [0, false]]);
assert.equal(list.missing, 2);

// ---- a covert extraction: three arrays needed (Long War switches three on); Long War's clock on its stages
const covert = { missionObjects: [obj('O', 'operative'), ...[1, 2, 3, 4].map(n => obj(`A${n}`, 'radar', { array: n })), obj('Q', 'dropIn')],
                 landings: [{ actors: [] }],
                 waveSets: [{ system: 'XComWaveSystem_0', set: 1, event: 'StartWaveSpawner', disable: null, waves: [{ turn: 0, groups: [group(['Q'], 3)] }] },
                            { system: 'XComWaveSystem_0', set: 5, event: 'SpawnArray4Reinforcements', disable: null, waves: [{ turn: 0, groups: [group([], 2)] }] }] };
assert.equal(ARRAYS_NEEDED.CovertOpsExtraction, 3);
list = exaltList({ level: covert, kind: 'CovertOpsExtraction', added: true, placed: a => [L + 'O', L + 'A1'].includes(a), landing: 'Landing zone 1', clock: true,
                   adds: [{ actor: `${L}A1_copy1`, kind: 'radar' }] });
const arrays = list.parts.find(p => p.id === 'arrays');
assert.deepEqual([arrays.ok, arrays.optional, arrays.state], [false, false, '2 of 3']);
// (its sets as its waves, the first to come under Long War's clock at the top: array 4's, then the by-turns set)
assert.deepEqual(list.stages.map(s => [s.words, s.when, s.colour]), [['Wave 1', 'from turn 6 on Classic, every 3rd turn', '#ff9f43'],
                                                                     ['Wave 2', 'from turn 18 on Classic, every 3rd turn', '#e8eef2']]);
assert.deepEqual(list.stages.map(s => s.plain), ['when the operative nears or hacks array 4', 'on turn 0']);
assert.equal(list.missing, 3);      // (an array, and a point for each stage: the donor's Q is not placed)
// ...a kept one with its four: one deleted leaves three; two leave two, below what it needs
assert.equal(exaltList({ level: covert, kind: 'CovertOpsExtraction', deleted: a => a === L + 'A1' }).parts.find(p => p.id === 'arrays').ok, true);
assert.equal(exaltList({ level: covert, kind: 'CovertOpsExtraction', deleted: a => [L + 'A1', L + 'A2'].includes(a) }).parts.find(p => p.id === 'arrays').ok, false);
// (a kept stage with no point of its own to begin with is not short: the level plays as it is)
assert.equal(exaltList({ level: covert, kind: 'CovertOpsExtraction' }).stages[0].ok, true);

// ---- a hold area placed at its default size (D4, D6): its own size across, HOLD_HEIGHT up from the floor
const t = holdTemplate(area(1, 0, [7, 6]));
assert.deepEqual([t.box.min, t.box.max], [[0, 0, 76], [672, 576, 76 + HOLD_HEIGHT]]);
const grid = { origin: [-48, -48, -16], size: [96, 96, 64] };
// snap at tiles: whole tiles from the grid's lines round the tile clicked, its bottom on the floor's level
assert.deepEqual(volumePlace(t, [500, 500, 0], 0, grid, 'tile'), [144, 240, -16, 816, 816, 240]);
// snap off: its middle on the click, its bottom on the floor
assert.deepEqual(volumePlace(t, [500, 500, 0], 3, grid, 'off'), [164, 212, 3, 836, 788, 259]);
// The same level and expectations as mapmaker's exalt-clear operation.
const fixture = JSON.parse(readFileSync(new URL('./exalt_clear_cases.json', import.meta.url)));
const { level, stream } = fixture;
const key = name => spawnKey(stream, L + name);
const moves = new Map(level.missionObjects.map(o =>
  [spawnKey(stream, o.actor), { stream, actor: o.actor, location: [48, 48, 64], rotation: [0, 0, 0] }]));
moves.set(key('Radar_copy1'), { stream, added: { from: L + 'Radar' } });
moves.set(key('Wave_copy2'), { stream, added: { from: L + 'Wave', stage: {} } });
moves.set('other', { stream: 'Other', added: { from: L + 'Wave' } });
moves.set('base', { stream: null, deleted: true });
const original = structuredClone(moves);
for (const added of [false, true]) {
  const now = { stream, level, added }, after = clearedExalt(now, moves);
  assert.deepEqual(moves, original);
  assert.equal(clearedExalt(now, after), after);
  for (const name of fixture.deleted) {
    const entry = after.get(key(name)), o = level.missionObjects.find(x => x.actor === L + name);
    if (added) assert.equal(entry, undefined);
    else {
      assert.equal(entry.deleted, true);
      assert.deepEqual(streamEntryOf(stream, o, streamOverride(o, entry), [], true), entry);
    }
  }
  for (const name of [...fixture.reset, 'Radar_copy1', 'Wave_copy2']) assert.ok(!after.has(key(name)));
  for (const k of [...fixture.kept.map(key), 'other', 'base']) assert.equal(after.get(k), moves.get(k));
  assert.deepEqual(unplacedHolds({ [stream]: level }, after), new Set(added ? [] : ['Hold', ...fixture.reset].map(key)));
}
console.log('exalt_list_test: ok');
