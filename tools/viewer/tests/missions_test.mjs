// The kinds of mission on the page (missions.js; private/plans/done/mission-types-plan.md): an export's mission as a
// kind, the landing zones a mission uses, the play dialog's line, the kinds a project adds (the twin of missions.py's
// ADDED_KINDS), and the project's missions in its state (project.js). Run: node tools/viewer/tests/missions_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { ADDED_KINDS, addedMission, arraySetNumber, STAGE_USUAL, stageColour, stageOrder, stagePlain, stageType, stageUnits, stageWave, stageWhen, stageWords, carriedMapInfo, EXALT_KINDS, exaltKind, kindKey, mapInfoRecord, mapInfoWords,
         missionNote, missionTypes, pointSetsWords, servesExalt, tidyMapInfo, validMapInfo, waveSetPoints, waveSetWords,
         zoneServes } from '../web/missions.js';
import { sortState, stateKey } from '../web/project.js';

// ---- the kind of an export's mission
assert.equal(kindKey({ type: 'Abduction', label: 'Abduction' }), 'Abduction');
assert.equal(kindKey({ type: 'Special', label: 'Council bomb' }), 'Special/Bomb');
assert.equal(kindKey({ type: 'Special', label: 'Something else' }), 'Special');
assert.equal(kindKey(null), '');
// export 37 says the kind itself (the label is taken only from an older export)
assert.equal(kindKey({ type: 'Special', label: 'Council bomb, reworded', kind: 'Special/Bomb' }), 'Special/Bomb');
assert.equal(kindKey({ type: 'Abduction', label: 'Abduction', kind: 'Abduction' }), 'Abduction');
assert.deepEqual(missionTypes({ type: 'Special', label: 'Council rescue' }), { missionType: 'eMission_Special', councilType: 'eFCMType_Rescue' });
// a zone kept for no mission serves every one; one kept for the bomb serves the bomb alone
const bomb = { type: 'Special', label: 'Council bomb' }, abduction = { type: 'Abduction', label: 'Abduction' };
assert.ok(zoneServes({}, bomb));
assert.ok(zoneServes({ missionType: 'eMission_Special', councilType: 'eFCMType_Bomb' }, bomb));
assert.ok(!zoneServes({ missionType: 'eMission_Special', councilType: 'eFCMType_Bomb' }, abduction));
assert.ok(zoneServes({ missionType: 'eMission_Abduction', councilType: 'eFCMType_None' }, abduction));

// ---- the play dialog's note: the state where it is a problem, what is missing, the notes, one paragraph each
const kinds = { Abduction: { words: 'Hangs at the start under Long War', missing: ['No civilian looks.'], notes: ['Enemies: four pods of Sectoids.'] } };
assert.equal(missionNote(kinds, abduction), 'Hangs at the start under Long War.\nNo civilian looks.\nEnemies: four pods of Sectoids.');
assert.equal(missionNote({ Abduction: { words: '', missing: [], notes: ['Enemies: four pods of Sectoids.'] } }, abduction),
             'Enemies: four pods of Sectoids.');
assert.equal(missionNote(kinds, bomb), '');
assert.equal(missionNote(null, abduction), '');

// ---- the kinds a project adds (D2): the same kinds as missions.py's ADDED_KINDS, Long War's and the UFO's marked
const python = readFileSync(new URL('../missions.py', import.meta.url), 'utf8');
const table = python.slice(python.indexOf('ADDED_KINDS = {'), python.indexOf('\n}', python.indexOf('ADDED_KINDS = {')));
assert.deepEqual(Object.keys(ADDED_KINDS), [...table.matchAll(/^ {4}'([^']+)': dict\(/gm)].map(m => m[1]));
for (const [kind, k] of Object.entries(ADDED_KINDS)) {
  const row = table.slice(table.indexOf(`'${kind}'`)).split(/\n {4}'/)[0];
  assert.equal(Boolean(k.lwr), /lwr=True/.test(row), kind);
  assert.equal(Boolean(k.ufo), /ufo=True/.test(row), kind);
  assert.ok(k.needs.length > 10, kind);
}
assert.deepEqual(addedMission('Special/Bomb'), { type: 'Special', label: 'Council bomb', streams: [], added: true });
assert.equal(kindKey(addedMission('Special/Bomb')), 'Special/Bomb');
assert.equal(kindKey(addedMission('Crash')), 'Crash');

// ---- the project's missions in its state: absent is null (every mission of the base map), and part of the key
const plain = sortState({ overrides: [], added: [] });
assert.equal(plain.missions, null);
const some = sortState({ overrides: [], added: [], missions: [{ record: 0 }, { kind: 'Crash', ship: 'eShip_UFOAbductor' }] });
assert.deepEqual(some.missions, [{ record: 0 }, { kind: 'Crash', ship: 'eShip_UFOAbductor' }]);
assert.notEqual(stateKey(plain), stateKey(some));
assert.notEqual(stateKey(some), stateKey(sortState({ overrides: [], added: [], missions: [{ record: 0 }] })));
assert.equal(stateKey(plain), stateKey(sortState({ overrides: [], added: [], missions: null })));

// ---- what Long War Rebalance is told of the map (the project's lwrMapInfo, schema 6; Map settings)
for (const good of [{}, { alienDensity: 'Light' }, { holdTheLine: 'No' }, { alienDensity: 'Swarming', holdTheLine: 'Yes' }]) assert.ok(validMapInfo(good), JSON.stringify(good));
for (const bad of [null, undefined, 'Moderate', ['Moderate'], { alienDensity: 'Huge' }, { alienDensity: 'moderate' }, { holdTheLine: false },
                   { alienDensity: 'Light', weather: 'Rain' }]) assert.ok(!validMapInfo(bad), JSON.stringify(bad));
// (one of texts the page can't read is carried; any other shape is dropped)
assert.ok(carriedMapInfo({ alienDensity: 'Huge' }) && carriedMapInfo({ weather: 'Rain' }));
assert.ok(!carriedMapInfo({ holdTheLine: false }) && !carriedMapInfo('Moderate') && !carriedMapInfo(null));
assert.deepEqual(Object.keys(tidyMapInfo({ holdTheLine: 'No', alienDensity: 'Heavy' })), ['alienDensity', 'holdTheLine']);
assert.equal(tidyMapInfo({}), null);
// the window's controls: a size or none, Hold the Line kept off or not
assert.equal(mapInfoRecord('', false), null);
assert.deepEqual(mapInfoRecord('Moderate', false), { alienDensity: 'Moderate' });
assert.deepEqual(mapInfoRecord('', true), { holdTheLine: 'No' });
assert.deepEqual(mapInfoRecord('Heavy', true, { alienDensity: 'Light' }), { alienDensity: 'Heavy', holdTheLine: 'No' });
assert.equal(mapInfoRecord('Enormous', false), null);
// (a Yes written by hand stays while Hold the Line is not kept off, and goes when it is)
assert.deepEqual(mapInfoRecord('Light', false, { holdTheLine: 'Yes' }), { alienDensity: 'Light', holdTheLine: 'Yes' });
assert.deepEqual(mapInfoRecord('', true, { holdTheLine: 'Yes' }), { holdTheLine: 'No' });
assert.equal(mapInfoWords({ alienDensity: 'Moderate', holdTheLine: 'No' }), 'abductions up to Moderate, no Hold the Line');
assert.equal(mapInfoWords(null), '');
// in the project's state: absent is null, an empty one says nothing, and it is part of the key
assert.equal(plain.lwrMapInfo, null);
assert.equal(sortState({ overrides: [], added: [], lwrMapInfo: {} }).lwrMapInfo, null);
const told = sortState({ overrides: [], added: [], lwrMapInfo: { holdTheLine: 'No', alienDensity: 'Moderate' } });
assert.deepEqual(told.lwrMapInfo, { alienDensity: 'Moderate', holdTheLine: 'No' });
assert.notEqual(stateKey(plain), stateKey(told));
assert.equal(stateKey(told), stateKey(sortState({ overrides: [], added: [], lwrMapInfo: { alienDensity: 'Moderate', holdTheLine: 'No' } })));
assert.notEqual(stateKey(told), stateKey(sortState({ overrides: [], added: [], lwrMapInfo: { alienDensity: 'Moderate' } })));
// one a newer editor wrote is carried as saved; another shape is dropped
assert.deepEqual(sortState({ overrides: [], added: [], lwrMapInfo: { alienDensity: 'Huge' } }).lwrMapInfo, { alienDensity: 'Huge' });
assert.equal(sortState({ overrides: [], added: [], lwrMapInfo: 'Moderate' }).lwrMapInfo, null);
// ---- the EXALT kinds: a kept record of either, or an added kind of either, serves one
assert.deepEqual(EXALT_KINDS, ['CaptureAndHold', 'CovertOpsExtraction']);
assert.ok(exaltKind('CovertOpsExtraction') && !exaltKind('Special/Bomb'));
assert.ok(servesExalt([{ value: '0', mission: { type: 'Abduction', kind: 'Abduction' } }, { value: '2', mission: { type: 'CaptureAndHold', kind: 'CaptureAndHold' } }]));
assert.ok(servesExalt([{ value: 'kind:CovertOpsExtraction', mission: addedMission('CovertOpsExtraction') }]));
assert.ok(!servesExalt([{ value: '0', mission: abduction }, { value: 'kind:Special/Bomb', mission: addedMission('Special/Bomb') }]));
assert.ok(!servesExalt(null) && !servesExalt([]));

// ---- a wave set in words (tests/wave_set_cases.json, the cases missions.py wave_set_words passes too), its points, a
// point's sets
const waveCases = JSON.parse(readFileSync(new URL('./wave_set_cases.json', import.meta.url), 'utf8')).cases;
assert.ok(waveCases.length >= 6);
for (const c of waveCases) assert.equal(waveSetWords(c.event), c.words, String(c.event));
assert.equal(waveSetWords(undefined), 'By turns');
assert.equal(arraySetNumber({ event: 'SpawnArray3Reinforcements' }), 3);
assert.equal(arraySetNumber({ event: 'StartWaveSpawner' }), null);
assert.equal(arraySetNumber(null), null);
const P = n => `TheWorld.PersistentLevel.XComSpawnPoint_Alien_${n}`;
const turns = { set: 1, event: null, waves: [{ turn: 2, groups: [{ points: [P(1), P(2)], origins: [] }] }, { turn: 4, groups: [{ points: [P(2), P(3)], origins: [] }] }] };
const relay = { set: 2, event: 'TransmitterCaptured', waves: [{ turn: 0, groups: [{ points: [P(2)], origins: [P(9)] }, { points: [P(4)], origins: [P(9)] }] }] };
assert.deepEqual(waveSetPoints(turns), [P(1), P(2), P(3)]);
assert.deepEqual(waveSetPoints(relay), [P(2), P(9), P(4)]);      // (an origin is a point of the set too, once)
assert.deepEqual(waveSetPoints(null), []);
assert.equal(pointSetsWords(P(2), [turns, relay]), 'By turns (waves 1 and 2); After EXALT takes the first hold area (wave 1)');
assert.equal(pointSetsWords(P(9), [turns, relay]), 'After EXALT takes the first hold area (wave 1)');
assert.equal(pointSetsWords(P(7), [turns, relay]), '');

// ---- a wave set as a stage (the EXALT stages plan, B3): its words and kind (wave_set_cases.json's `stages`, the cases
// missions.py stage_words passes too), colour, usual count, when its waves come and how many units
const stageCases = JSON.parse(readFileSync(new URL('./wave_set_cases.json', import.meta.url), 'utf8')).stages;
assert.ok(stageCases.length >= 6);
for (const c of stageCases) {
  assert.equal(stageWords({ event: c.event, disable: c.disable }), c.words, String(c.event));
  assert.equal(stageType({ event: c.event, disable: c.disable }), c.type, String(c.event));
}
const group = (units, extra = {}) => ({ points: [], origins: [], units, method: 'dropIn', dropHeight: 768, ...extra });
const first = { system: 'XComWaveSystem_0', set: 1, event: null, disable: 'TransmitterCaptured',
                waves: [{ turn: 2, groups: [group(3)] }, { turn: 4, groups: [group(4)] }, { turn: 6, groups: [group(3)] }] };
const after = { system: 'XComWaveSystem_0', set: 2, event: 'TransmitterCaptured', disable: 'DataRelayCaptured',
                waves: [{ turn: 0, groups: [group(1), group(1), group(1)] }, { turn: 2, groups: [group(2), group(1), group(1)] }] };
assert.equal(stageWhen(first), 'turns 2, 4 and 6');
assert.equal(stageWhen(after), 'at once and 2 turns later');
assert.equal(stageUnits(first), '3 to 4 units each');
assert.equal(stageUnits(after), '3 to 4 units each');
assert.equal(stageUnits({ waves: [{ turn: 0, groups: [group(2)] }] }), '2 units');
assert.equal(stageUnits({ waves: [{ turn: 0, groups: [{ points: [] }] }] }), '');       // (an export before 56: no units read)
// its lists written anew with two points, one (Codex review 15): a group brings at most its share of them, as EXP-128's
// first stage brought two a wave on its two points
assert.equal(stageUnits(first, 2), '2 units each');
assert.equal(stageUnits(after, 1), '1 unit each');
assert.equal(stageUnits(after, 4), '3 to 4 units each');
assert.equal(stageUnits(after, 0), '');
assert.deepEqual([stageColour(first), stageColour(after)], ['#ffb454', '#ff5a5a']);
assert.deepEqual(STAGE_USUAL.first, [18, '11 to 24']);
// a covert extraction under Long War's clock (F-340): set i from turn 18 - 3i on Classic (LWR v3's difficulty 1), every third turn
const array4 = { system: 'XComWaveSystem_0', set: 5, event: 'SpawnArray4Reinforcements', disable: null, waves: [{ turn: 0, groups: [group(2)] }] };
assert.equal(stageWhen(array4, { clock: true }), 'from turn 6 on Classic, every 3rd turn');
assert.equal(stageWhen({ ...array4, set: 1, event: null }, { clock: true }), 'from turn 18 on Classic, every 3rd turn');
assert.equal(stageColour(array4), '#ff9f43');
// ...its sets as its waves (wave_set_cases.json's `waves`, which missions.py stage_words passes too): the set listed
// last comes first under the clock, and the list puts it at the top; plain Enemy Within's own events in words
const coverts = JSON.parse(readFileSync(new URL('./wave_set_cases.json', import.meta.url), 'utf8')).waves;
assert.deepEqual(coverts.sets.map(s => stageWords(s, coverts.sets)), coverts.words);
assert.deepEqual(stageOrder(coverts.sets).map(s => s.set), coverts.order);
assert.deepEqual([stageWave(first, [first, after]), stageWave(array4, [array4])], [null, 1]);
assert.deepEqual(stageOrder([first, after]), [first, after]);           // (a data recovery's as the level lists them)
assert.equal(stagePlain(array4), 'when the operative nears or hacks array 4');
assert.equal(stagePlain({ ...array4, set: 1, event: null, waves: [{ turn: 1 }, { turn: 3 }] }), 'on turns 1 and 3');
assert.equal(stagePlain(first), '');
console.log('missions_test: ok');
