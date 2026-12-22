// A mission level's objects as a project edits them beyond a move (stream_records.js; the EXALT missions plan, Parts
// C, D, E and F): a hold area's box and values, an array's number and delete, an array added, the records the
// compiler reads (tools/editor/tests/test_stream_edits.py holds its side), the floor tiles a hold area takes in; a
// reinforcement point added to a stage and one of a level's deleted (the EXALT stages plan).
// Run: node tools/viewer/tests/stream_records_test.mjs
import assert from 'node:assert/strict';
import { validAdded, validOverride } from '../web/project.js';
import { addedArray, addedArrayEntryOf, addedPoint, addedPointEntryOf, addedRecord, arrayNumbers, arraySet, deletable, entryPlaces, holdTiles,
         heldMove, holdFace, isCapturePoint, pastBorder, standingTiles, movedAdded, ownValue, sizedByBox, streamEntry, streamEntryOf, streamOverride, valueKeys,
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
// (a project opened again takes it: the page's check of a saved override lets a level object's values alone through)
assert.ok(validOverride(streamOverride(volume, e)));
assert.ok(!validOverride({ target: { package: S, level: 'stream', actor: volume.actor }, values: {} }));
assert.ok(!validOverride({ target: { package: S, level: 'base', actor: volume.actor }, values: { turnsToCapture: 4 } }));
assert.equal(streamEntry(S, volume, e, { values: { turnsToCapture: 3, sequence: 0 } }), null);       // its own values again
e = streamEntry(S, volume, e, { box: [-500, -1824, 76, 192, -1248, 256] });
assert.deepEqual(Object.keys(streamOverride(volume, e)), ['target', 'box', 'values']);
// ---- placed as the compiler counts it (Codex review 8): a place or a box saved; values alone, or a delete, place nothing
assert.ok(!entryPlaces(array(2), streamEntry(S, array(2), null, { values: { array: 4 } })));
assert.ok(!entryPlaces(volume, streamEntry(S, volume, null, { values: { turnsToCapture: 4 } })));
assert.ok(entryPlaces(volume, streamEntry(S, volume, null, { box: [-480, -1824, 76, 288, -1248, 256] })));
assert.ok(entryPlaces(array(2), streamEntry(S, array(2), null, { delta: [96, 0, 0], values: { array: 4 } })));
assert.ok(!entryPlaces(array(2), streamEntry(S, array(2), null, { deleted: true })));
assert.ok(!entryPlaces(array(2), null));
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
assert.deepEqual(addedRecord(added), { id: 'a1', actor: `${L}XComRadarArrayActor_1_copy3`, kind: 'radar',
                                            from: { package: S, level: 'stream', actor: array(1).actor }, location: [1152, 1152, -32], rotation: [0, 16384, 0] });
assert.deepEqual(Object.keys(addedRecord(added)), ['id', 'actor', 'kind', 'from', 'location', 'rotation']);
let numbered = movedAdded(added, array(1), { array: 4 });
assert.deepEqual(addedRecord(numbered).values, { array: 4 });
// (a project opened again takes them: the page's check of a saved added record lets an array through to its reader)
assert.ok(validAdded(addedRecord(added)) && validAdded(addedRecord(numbered)));
assert.ok(!validAdded({ ...addedRecord(added), stage: { system: 'XComWaveSystem_0', set: 1 } }));
assert.ok(!validAdded({ ...addedRecord(added), from: { package: S, level: 'base', actor: array(1).actor } }));
assert.equal(movedAdded(numbered, array(1), { array: 1 }).values, undefined);      // its template's number: none of its own
numbered = movedAdded(numbered, array(1), { delta: [96, 0, 0] });
assert.deepEqual(numbered.location, [1248, 1152, -32]);
assert.deepEqual(numbered.values, { array: 4 });
assert.deepEqual(addedArrayEntryOf(array(1), addedRecord(numbered), [1, 2, 4]), numbered);
for (const bad of [{ ...addedRecord(added), kind: 'pod' }, { ...addedRecord(added), id: '' }, { ...addedRecord(added), rotation: [0, 0.5, 0] },
                   { ...addedRecord(added), values: { array: 3 } }, { ...addedRecord(added), extra: 1 },
                   { ...addedRecord(added), from: { package: S, level: 'base', actor: array(1).actor } }]) {
  assert.equal(addedArrayEntryOf(array(1), bad, [1, 2, 4]), null, JSON.stringify(bad));
}
assert.equal(addedArrayEntryOf(volume, addedRecord(added)), null);

// ---- the floor tiles a hold area takes in (the game's count, F-362): middles inside across or within a unit's radius
// (14) outside, floors under its top and less than a unit's height (128) under its bottom, a tile once, none whose
// piece is gone; those past the border the game draws 16 inside the box
const grid = { origin: [0, 0, -48], size: [96, 96, 64] };
const tile = (x, y, z, actor = 'A') => ({ tile: [x, y, z], location: [(x + 0.5) * 96, (y + 0.5) * 96, -48 + z * 64 + 2], actor });
const floor = [tile(0, 0, 1), tile(1, 0, 1), tile(2, 0, 1), tile(1, 0, 1, 'B'), tile(1, 1, 3), tile(1, 0, 4), tile(5, 5, 1, 'C')];
const held = (box, gone) => holdTiles(box, floor, grid, gone).map(f => f.tile.join(','));
assert.deepEqual(held([0, 0, 16, 192, 192, 160]), ['0,0,1', '1,0,1', '1,1,3']);
assert.deepEqual(held([0, 0, 96, 192, 192, 160]), ['0,0,1', '1,0,1', '1,1,3']);     // a floor at 16 reaches 144, over 96
assert.deepEqual(held([0, 0, 150, 192, 192, 300]), ['1,1,3', '1,0,4']);     // but not 150; 210 is under 300
assert.deepEqual(held([0, 0, 16, 192, 192, 146]), ['0,0,1', '1,0,1']);      // a floor at the top is over the box
assert.deepEqual(held([0, 0, 16, 226, 192, 160]), ['0,0,1', '1,0,1', '2,0,1', '1,1,3']);   // 240 is 14 past 226
assert.deepEqual(held([0, 0, 16, 225, 192, 160]), ['0,0,1', '1,0,1', '1,1,3']);            // and 15 past 225
assert.deepEqual(held([62, 0, 16, 192, 192, 160]), ['0,0,1', '1,0,1', '1,1,3']);           // 48 is 14 short of 62
assert.deepEqual(held([63, 0, 16, 192, 192, 160]), ['1,0,1', '1,1,3']);
assert.deepEqual(held([400, 400, 0, 600, 600, 100], a => a === 'C'), []);
assert.deepEqual(holdTiles(null, floor, grid), []);
const raisedBox = [0, 0, 512, 96, 96, 704];
for (const [height, count] of [[384, 0], [385, 1], [512, 1], [703, 1], [704, 0]]) {
  const row = { tile: [0, 0, Math.floor(height / 64)], location: [48, 48, height] };
  assert.equal(holdTiles(raisedBox, [row], { origin: [0, 0, 0] }).length, count, height);
}
assert.equal(holdTiles(raisedBox, [{ tile: [0, 0, 6] }], { origin: [0, 0, 0] }).length, 1);
const past = box => pastBorder(box, holdTiles(box, floor, grid), grid).map(f => f.tile.join(','));
assert.deepEqual(past([0, 0, 16, 226, 192, 160]), ['2,0,1']);      // its middle 240 is past 226 - 16
assert.deepEqual(past([0, 0, 16, 192, 192, 160]), []);             // sides on tile lines: none
assert.deepEqual(past([40, 0, 16, 192, 192, 160]), ['0,0,1']);     // 48 inside 40 by less than 16
assert.deepEqual(pastBorder(null, [], grid), []);

// ---- a hold area by whole tiles only (8 December 2026): a side dragged goes to the tile lines (its top and bottom to
// the levels), a tile from the other side and never past its capture point's model; the capture point moves within its
// area in the Snap setting's steps, its model's footprint kept inside
const hb = [0, 0, 16, 288, 192, 272], pt = [144, 48, 16], spot = [144, 48, 16, 144, 48, 16];
assert.equal(holdFace(hb, 0, 1, 330, grid), 288);
assert.equal(holdFace(hb, 0, 1, 340, grid), 384);
assert.equal(holdFace(hb, 0, 1, 50, grid), 96);                 // a tile from x0
assert.equal(holdFace(hb, 0, -1, 250, grid), 192);              // a tile from x1
assert.equal(holdFace(hb, 0, -1, 250, grid, spot), 96);         // not past the point at 144
assert.equal(holdFace(hb, 0, 1, 50, grid, spot), 192);
assert.equal(holdFace(hb, 2, -1, 200, grid), 208);              // the levels: -48 + 64k
assert.equal(holdFace(hb, 2, -1, 200, grid, spot), 80);         // the point's floor at most a level under the bottom
assert.equal(holdFace(hb, 2, 1, 0, grid, spot), 80);            // a level over the bottom
assert.equal(holdFace([0, 0, 16, 250, 192, 272], 0, -1, 230, grid), 96);    // a tile line a tile from an off-line side
const model = [102, 6, 16, 186, 90, 16];                        // a model filling the tile from (96, 0): x 102 to 186
assert.equal(holdFace(hb, 0, -1, 250, grid, model), 96);        // the west side stops at its west edge's tile line
assert.equal(holdFace(hb, 0, 1, 50, grid, model), 192);         // the east side at its east edge's
assert.equal(holdFace(hb, 1, 1, 0, grid, model), 96);
assert.ok(isCapturePoint({ role: 'captured', group: 'capture:XComCapturePointVolume_1' }));
assert.ok(!isCapturePoint({ role: 'volume', group: 'capture:XComCapturePointVolume_1' }) && !isCapturePoint({ role: 'captured', group: 'bomb' }));
const tiles = { step: [96, 96, 64] };
assert.deepEqual(heldMove(pt, hb, [96, 0, 0], tiles), [96, 0, 0]);
assert.deepEqual(heldMove(pt, hb, [192, 96, 0], tiles), [96, 96, 0]);    // 144 + 192 is past 288; 48 + 96 inside
assert.deepEqual(heldMove(pt, hb, [-288, -96, -128], tiles), [-96, 0, -64]);   // to 0, y has no room down, z a level under
assert.deepEqual(heldMove(pt, null, [500, 0, 0], tiles), [500, 0, 0]);
assert.deepEqual(heldMove([400, 48, 16], hb, [96, 0, 0], tiles), [-192, 0, 0]);   // outside: back in
assert.deepEqual(heldMove(pt, [100, 0, 16, 180, 192, 272], [96, 0, 0], tiles), [0, 0, 0]);
// smoothly with snap off; a model's footprint about its place kept inside
assert.deepEqual(heldMove(pt, hb, [30.5, -10, 0]), [30.5, -10, 0]);
assert.deepEqual(heldMove(pt, hb, [500, -500, -500]), [144, -48, -64]);         // to the east side, the south side, a level under
const foot = [6, 2, 90, 92];                                                     // (a capture point's mesh from its corner)
assert.deepEqual(heldMove(pt, hb, [500, -500, 0], { foot }), [54, -50, 0]);      // its east edge 288, its south edge 0
assert.deepEqual(heldMove(pt, hb, [-500, 500, 0], { foot }), [-150, 52, 0]);     // its west edge 0, its north edge 192
assert.deepEqual(heldMove(pt, hb, [-500, 0, 0], { foot, step: [96, 96, 64] }), [-96, 0, 0]);   // whole tiles: 48 to 54, not 0
assert.deepEqual(heldMove(pt, [0, 0, 16, 80, 192, 272], [10, 0, 0], { foot }), [0, 0, 0]);    // narrower than the model: stays
// ...of which those a unit can stand on: none with another of its column less than a unit's height (128) over it
// (KB-57; a platform's top at 128 over the ground at 64, F-362)
const raised = [{ tile: [0, 0, 1], location: [48, 48, 64] }, { tile: [0, 0, 2], location: [48, 48, 80] },
                { tile: [1, 0, 1], location: [144, 48, 16] }, { tile: [1, 0, 3], location: [144, 48, 144] },
                { tile: [2, 0, 2], location: [240, 48, 64] }, { tile: [2, 0, 3], location: [240, 48, 128] }];
assert.deepEqual(standingTiles(raised).map(f => f.tile.join(',')), ['0,0,2', '1,0,1', '1,0,3', '2,0,3']);

// ---- a reinforcement point added to a stage (the EXALT stages plan, A2): its edit, record, move, stage and its saved
// record read back; a level's point deleted by itself as an array is (D8)
const drop = { actor: `${L}XComSpawnPoint_Alien_3`, actorClass: 'XComSpawnPoint_Alien', kind: 'dropIn', location: [96, 192, 40], rotation: [0, 16384, 0] };
const waveSets = [{ system: 'XComWaveSystem_0', set: 1 }, { system: 'XComWaveSystem_0', set: 2 }];
const point = addedPoint(S, drop, { id: 'p1', actor: `${drop.actor}_copy4`, location: [288.0004, 192, 40], rotation: [0, 16384.2, 0],
                                    stage: { system: 'XComWaveSystem_0', set: 2, extra: 1 } });
assert.deepEqual(point, { stream: S, actor: `${drop.actor}_copy4`, added: { id: 'p1', from: drop.actor, stage: { system: 'XComWaveSystem_0', set: 2 } },
                          location: [288, 192, 40], rotation: [0, 16384, 0] });
const pointRecord = addedRecord(point);
// (and a point: its stage whole, nothing else of its own)
assert.ok(validAdded(pointRecord));
assert.ok(!validAdded({ ...pointRecord, stage: undefined }) && !validAdded({ ...pointRecord, stage: { system: 'x', set: 1.5 } })
          && !validAdded({ ...pointRecord, components: ['x'] }));
assert.deepEqual(pointRecord, { id: 'p1', actor: `${drop.actor}_copy4`, kind: 'dropIn', from: { package: S, level: 'stream', actor: drop.actor },
                                location: [288, 192, 40], rotation: [0, 16384, 0], stage: { system: 'XComWaveSystem_0', set: 2 } });
assert.deepEqual(addedPointEntryOf(drop, pointRecord, waveSets), point);
const moved = movedAdded(point, drop, { delta: [96, 0, 64] }), restaged = movedAdded(point, drop, { stage: waveSets[0] });
assert.deepEqual([moved.location, moved.added.stage], [[384, 192, 104], point.added.stage]);
assert.deepEqual(restaged.added.stage, { system: 'XComWaveSystem_0', set: 1 });
assert.deepEqual(restaged.location, point.location);
for (const bad of [{ ...pointRecord, stage: { system: 'XComWaveSystem_0', set: 3 } }, { ...pointRecord, stage: undefined },
                   { ...pointRecord, kind: 'radar' }, { ...pointRecord, values: { array: 1 } }, { ...pointRecord, id: '' }]) {
  assert.equal(addedPointEntryOf(drop, JSON.parse(JSON.stringify(bad)), waveSets), null, JSON.stringify(bad));
}
assert.equal(addedPointEntryOf(array(1), pointRecord, waveSets), null);         // (its template no drop-in point)
assert.ok(deletable(drop) && deletable(array(1)) && !deletable(volume) && !deletable(null));
assert.deepEqual(streamEntryOf(S, drop, { target: { package: S, level: 'stream', actor: drop.actor }, deleted: true }).deleted, true);
assert.equal(streamEntryOf(S, volume, { target: { package: S, level: 'stream', actor: volume.actor }, deleted: true }), null);
console.log('stream_records_test: ok');
