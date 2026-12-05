// A mission level's objects as a project edits them beyond a move (stream_records.js; the EXALT missions plan, Parts
// C, D, E and F): a hold area's box and values, an array's number and delete, an array added, the records the
// compiler reads (tools/editor/tests/test_stream_edits.py holds its side), the floor tiles a hold area takes in, the
// two hold areas' order and a donor's points put onto the map. Run: node tools/viewer/tests/stream_records_test.mjs
import assert from 'node:assert/strict';
import { addedArray, donorPlaced, addedArrayEntryOf, addedArrayRecord, arrayNumbers, arraySet, holdOrder, holdTiles, misplaced, standingTiles,
         movedAdded, ontoMap, ownValue, sizedByBox, streamEntry, streamEntryOf, streamOverride, valueKeys,
         valueOk } from '../web/stream_records.js';

const L = 'TheWorld.PersistentLevel.', S = 'URB_PoliceStation_CNH';
const volume = { actor: `${L}XComCapturePointVolume_1`, actorClass: 'XComCapturePointVolume', kind: 'capturePoint', role: 'volume',
                 group: 'capture:XComCapturePointVolume_1', location: [-128, -1984, 200], rotation: [0, 0, 0],
                 box: { min: [-480, -1824, 76], max: [192, -1248, 256] },
                 values: { turnsToCapture: { value: 3, from: 'saved' }, sequence: { value: 0, from: 'class' }, enteredEvent: { value: 'TransmitterViolated', from: 'saved' } } };
const relay = { ...volume, actor: `${L}XComCapturePointVolume_0`, group: 'capture:XComCapturePointVolume_0', location: [-1600, 1536, 168],
                box: { min: [-1728, 1440, 16], max: [-1344, 2016, 272] },
                values: { turnsToCapture: { value: 2, from: 'class' }, sequence: { value: 1, from: 'saved' }, enteredEvent: { value: 'DataRelayViolated', from: 'saved' } } };
const array = n => ({ actor: `${L}XComRadarArrayActor_${n}`, actorClass: 'XComRadarArrayActor', kind: 'radar', location: [n * 96, 0, -32],
                      rotation: [0, -16384, 0], array: n, values: { hackedEvent: { value: `Array${n}Hacked`, from: 'saved' } } });
const trigger = { actor: `${L}TriggerVolume_0`, actorClass: 'TriggerVolume', kind: 'trigger', group: 'evac', role: 'trigger', location: [0, 0, 0],
                  box: { min: [-10, -10, 0], max: [10, 10, 10] } };
const sets = [{ event: 'StartWaveSpawner' }, { event: 'SpawnArray1Reinforcements' }, { event: 'SpawnArray4Reinforcements' }, { event: 'SpawnArray2Reinforcements' }];

// ---- what takes a box and values
assert.ok(sizedByBox(volume) && !sizedByBox(trigger) && !sizedByBox(array(1)));
assert.deepEqual(valueKeys(volume), ['turnsToCapture', 'sequence']);
assert.deepEqual(valueKeys(array(2)), ['array']);
assert.deepEqual(valueKeys({ ...array(2), array: null }), []);       // (a data recovery's array has no number)
assert.equal(ownValue(volume, 'turnsToCapture'), 3);
assert.equal(ownValue(array(2), 'array'), 2);
assert.deepEqual(arrayNumbers(sets), [1, 2, 4]);
assert.equal(arraySet(4, sets), sets[2]);
assert.equal(arraySet(3, sets), null);
for (const [key, v, ok] of [['turnsToCapture', 1, true], ['turnsToCapture', 9, true], ['turnsToCapture', 0, false], ['turnsToCapture', 10, false],
                           ['turnsToCapture', 2.5, false], ['sequence', 1, true], ['sequence', 2, false], ['sequence', true, false],
                           ['array', 4, true], ['array', 3, false]]) assert.equal(valueOk(key, v, [1, 2, 4]), ok, `${key}=${v}`);

// ---- a hold area sized: its box, its place its box's middle; back to its own size it is a move again
let e = streamEntry(S, volume, null, { box: [-480, -1824, 76, 288, -1248, 256] });
assert.deepEqual(e.box, [-480, -1824, 76, 288, -1248, 256]);
assert.deepEqual(e.location, [-80, -1984, 200]);
assert.deepEqual(streamOverride(volume, e), { target: { package: S, level: 'stream', actor: volume.actor }, box: [-480, -1824, 76, 288, -1248, 256] });
// moved with its group by two tiles: the box goes along
e = streamEntry(S, volume, e, { delta: [192, 0, 0] });
assert.deepEqual(e.box, [-288, -1824, 76, 480, -1248, 256]);
// sized back to its own size (here two tiles east): a move, written as a place
e = streamEntry(S, volume, e, { box: [-288, -1824, 76, 384, -1248, 256] });
assert.equal(e.box, undefined);
assert.deepEqual(e.location, [64, -1984, 200]);
assert.deepEqual(Object.keys(streamOverride(volume, e)), ['target', 'location', 'rotation']);
// and back where the level has it: no edit
assert.equal(streamEntry(S, volume, e, { delta: [-192, 0, 0] }), null);

// ---- a hold area's values: kept where they differ from its own; with its box, both written
e = streamEntry(S, volume, null, { values: { turnsToCapture: 4, sequence: 1 } });
assert.deepEqual(streamOverride(volume, e), { target: { package: S, level: 'stream', actor: volume.actor }, values: { turnsToCapture: 4, sequence: 1 } });
assert.equal(streamEntry(S, volume, e, { values: { turnsToCapture: 3, sequence: 0 } }), null);       // its own values again
e = streamEntry(S, volume, e, { box: [-500, -1824, 76, 192, -1248, 256] });
assert.deepEqual(Object.keys(streamOverride(volume, e)), ['target', 'box', 'values']);
// moved and valued: its place and values
e = streamEntry(S, array(2), null, { delta: [96, 0, 0], values: { array: 4 } });
assert.deepEqual(streamOverride(array(2), e), { target: { package: S, level: 'stream', actor: array(2).actor }, location: [288, 0, -32],
                                                rotation: [0, -16384, 0], values: { array: 4 } });

// ---- an array deleted: the override says so alone; brought back it is as the level has it
e = streamEntry(S, array(1), null, { delta: [96, 0, 0] });
e = streamEntry(S, array(1), e, { deleted: true });
assert.deepEqual(streamOverride(array(1), e), { target: { package: S, level: 'stream', actor: array(1).actor }, deleted: true });
assert.equal(streamEntry(S, array(1), e, { deleted: false }), null);

// ---- read back: what the page wrote, and what it carries
const read = (o, record, numbers = [1, 2, 4]) => streamEntryOf(S, o, record, numbers);
for (const [o, entry] of [[volume, streamEntry(S, volume, null, { box: [-480, -1824, 76, 288, -1248, 256], values: { turnsToCapture: 5 } })],
                          [array(2), streamEntry(S, array(2), null, { delta: [96, 96, 64], values: { array: 4 } })],
                          [array(1), streamEntry(S, array(1), null, { deleted: true })],
                          [relay, streamEntry(S, relay, null, { delta: [0, -96, 0] })]]) {
  assert.deepEqual(read(o, streamOverride(o, entry)), entry, o.actor);
}
const target = { package: S, level: 'stream', actor: volume.actor };
for (const bad of [{ target, box: [0, 0, 0, 0, 1, 1] }, { target, box: [1, 2, 3] }, { target, values: { turnsToCapture: 0 } },
                   { target, values: { other: 1 } }, { target, values: {} }, { target, deleted: true }, { target, location: [0, 0, 0] },
                   { target, location: [0, 0, 0], rotation: [0, 0.5, 0] }, { target, spawn: {} }, { target }]) {
  assert.equal(read(volume, bad), null, JSON.stringify(bad));
}
assert.equal(read(array(2), { target, values: { array: 3 } }), null);       // no set answers 3
assert.equal(read(trigger, { target, box: [-20, -20, 0, 20, 20, 10] }), null);     // the evac's trigger follows the landing
// a saved place that stands it where it stands is kept, and written back as a place
e = read(array(2), { target, location: [192, 0, -32], rotation: [0, -16384, 0] });
assert.deepEqual(streamOverride(array(2), e), { target: { package: S, level: 'stream', actor: array(2).actor }, location: [192, 0, -32], rotation: [0, -16384, 0] });

// ---- an array added: its record as the compiler reads it, read back, moved and numbered
const added = addedArray(S, array(1), { id: 'a1', actor: `${L}XComRadarArrayActor_1_copy3`, location: [1152, 1152, -32], rotation: [0, 16384, 0] });
assert.deepEqual(addedArrayRecord(added), { id: 'a1', actor: `${L}XComRadarArrayActor_1_copy3`, kind: 'radar',
                                            from: { package: S, level: 'stream', actor: array(1).actor }, location: [1152, 1152, -32], rotation: [0, 16384, 0] });
assert.deepEqual(Object.keys(addedArrayRecord(added)), ['id', 'actor', 'kind', 'from', 'location', 'rotation']);
let numbered = movedAdded(added, array(1), { array: 4 });
assert.deepEqual(addedArrayRecord(numbered).values, { array: 4 });
assert.equal(movedAdded(numbered, array(1), { array: 1 }).values, undefined);      // its template's number: none of its own
numbered = movedAdded(numbered, array(1), { delta: [96, 0, 0] });
assert.deepEqual(numbered.location, [1248, 1152, -32]);
assert.deepEqual(numbered.values, { array: 4 });
assert.deepEqual(addedArrayEntryOf(array(1), addedArrayRecord(numbered), [1, 2, 4]), numbered);
for (const bad of [{ ...addedArrayRecord(added), kind: 'pod' }, { ...addedArrayRecord(added), id: '' }, { ...addedArrayRecord(added), rotation: [0, 0.5, 0] },
                   { ...addedArrayRecord(added), values: { array: 3 } }, { ...addedArrayRecord(added), extra: 1 },
                   { ...addedArrayRecord(added), from: { package: S, level: 'base', actor: array(1).actor } }]) {
  assert.equal(addedArrayEntryOf(array(1), bad, [1, 2, 4]), null, JSON.stringify(bad));
}
assert.equal(addedArrayEntryOf(volume, addedArrayRecord(added)), null);

// ---- the floor tiles a hold area takes in (the compiler's rule): middles inside across, levels from one under its
// bottom up to its top, a tile once, none whose piece is gone
const grid = { origin: [0, 0, -48], size: [96, 96, 64] };
const tile = (x, y, z, actor = 'A') => ({ tile: [x, y, z], location: [(x + 0.5) * 96, (y + 0.5) * 96, -48 + z * 64 + 2], actor });
const floor = [tile(0, 0, 1), tile(1, 0, 1), tile(2, 0, 1), tile(1, 0, 1, 'B'), tile(1, 1, 3), tile(1, 0, 4), tile(5, 5, 1, 'C')];
assert.deepEqual(holdTiles([0, 0, 16, 192, 192, 160], floor, grid).map(f => f.tile.join(',')), ['0,0,1', '1,0,1', '1,1,3']);
assert.deepEqual(holdTiles([0, 0, 80, 192, 192, 160], floor, grid).map(f => f.tile.join(',')), ['0,0,1', '1,0,1', '1,1,3']);     // level 1's bottom 16 is 80 - 64
assert.deepEqual(holdTiles([0, 0, 96, 192, 192, 160], floor, grid).map(f => f.tile.join(',')), ['1,1,3']);     // and under 96 - 64
assert.deepEqual(holdTiles([400, 400, 0, 600, 600, 100], floor, grid, a => a === 'C'), []);
assert.deepEqual(holdTiles(null, floor, grid), []);
// ...of which those a unit can stand on: none with another of its column less than a level over it (KB-57)
const raised = [{ tile: [0, 0, 1], location: [48, 48, 64] }, { tile: [0, 0, 2], location: [48, 48, 80] },
                { tile: [1, 0, 1], location: [144, 48, 16] }, { tile: [1, 0, 3], location: [144, 48, 144] }];
assert.deepEqual(standingTiles(raised).map(f => f.tile.join(',')), ['0,0,2', '1,0,1', '1,0,3']);

// ---- the two hold areas' order: one put first, the other second (or the other way)
const volumes = [{ o: volume, sequence: 0 }, { o: relay, sequence: 1 }];
assert.deepEqual(holdOrder(volumes, relay.actor, 0).map(v => [v.o.actor, v.sequence]), [[volume.actor, 1], [relay.actor, 0]]);
assert.deepEqual(holdOrder(volumes, volume.actor, 0), []);       // (as it is: nothing changes)

// ---- a donor's points onto the map: off the grid, over no floor or inside a piece, to the nearest free floor tile
const corner = { corner: [-1, -1, -49], size: [96, 96, 64], dimensions: [10, 10, 4] };
const floors = [[2, 2, 1], [3, 2, 1], [4, 2, 1], [2, 3, 1], [8, 8, 2]].map(t => ({ tile: t }));
const tiles = new Set(floors.map(f => f.tile.join(',')));
const at = (x, y, z) => [-1 + x * 96 + 30, -1 + y * 96 + 50, -49 + z * 64 + 20];
assert.equal(misplaced(at(2, 2, 1), tiles, corner), '');
assert.equal(misplaced(at(2, 2, 2), tiles, corner), '');        // (its floor is the level under it)
assert.equal(misplaced(at(5, 5, 1), tiles, corner), 'over no floor');
assert.equal(misplaced(at(12, 2, 1), tiles, corner), 'off the map\'s grid');
assert.equal(misplaced(at(2, 2, 1), tiles, corner, () => true), 'inside a piece');
const points = [{ key: 'a', location: at(2, 2, 1) }, { key: 'b', location: at(5, 5, 1) }, { key: 'c', location: at(12, 2, 1) }, { key: 'd', location: at(3, 3, 3) }];
const moves = ontoMap(points, floors, corner);
// a stays; b goes to the nearest free tile (2,3 or 4,2 are as near as 3,2... the nearest across, 4,2 at 3.2 tiles
// against 3,2 at 3.6 and 2,3 at 3.6), c to the nearest left, d one tile across and two levels down
const where = Object.fromEntries(moves.map(m => [m.key, m.delta]));
assert.deepEqual(Object.keys(where).sort(), ['b', 'c', 'd']);
assert.deepEqual(where.b, [(4 - 5) * 96, (2 - 5) * 96, 0]);
assert.ok(where.d.every((v, k) => v % [96, 96, 64][k] === 0));
assert.ok(moves.every(m => m.delta.every((v, k) => Number.isInteger(v / [96, 96, 64][k]))));
// no two put on one tile, nor on a tile a point that stays holds
const landed = moves.map(m => { const p = points.find(x => x.key === m.key).location.map((v, k) => v + m.delta[k]);
  return [Math.floor((p[0] + 1) / 96), Math.floor((p[1] + 1) / 96)].join(','); });
assert.equal(new Set(landed).size, landed.length);
assert.ok(!landed.includes('2,2'));
// nowhere free: left where it is
assert.deepEqual(ontoMap([{ key: 'x', location: at(5, 5, 1) }], [{ tile: [2, 2, 1] }], corner, { taken: new Set(['2,2,1']) }), []);
// an added mission's donor placed (E4/E5): its hold areas, arrays and operative's point moved, and its landing
const donor = { missionObjects: [volume, relay, { actor: 'A1', kind: 'radar' }, { actor: 'A2', kind: 'radar' }, { actor: 'O', kind: 'operative' },
                                 { actor: 'D', kind: 'dropIn' }, { ...volume, actor: 'E', group: 'evac' }, { actor: 'C', kind: 'capturePoint', role: 'camera' }],
                landings: [{ actors: [] }] };
assert.deepEqual(donorPlaced(donor, () => false, false), { n: 0, m: 6 });
assert.deepEqual(donorPlaced(donor, o => ['A1', volume.actor].includes(o.actor), true), { n: 3, m: 6 });
assert.deepEqual(donorPlaced({ ...donor, landings: [] }, () => true, true), { n: 5, m: 5 });
assert.deepEqual(donorPlaced(null, () => true, true), { n: 0, m: 0 });
console.log('stream_records_test: ok');
