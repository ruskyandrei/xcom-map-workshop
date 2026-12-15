// The Patches view's rules (patch_rules.js; the patch levels plan, Part C): a record's levels, a level's parts, what
// a hidden cover block adds over the map (rule 8), the actors each kind of chooser takes (the contract's section 21),
// the targets no rework area holds (rule 9), and the words: a template for every words key of the action table, the
// Bar's three changes in a map made like it, the kinds the page can't count, a level's summary.
// Run: node tools/viewer/tests/patch_rules_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { actorsOf, addedActor, areaAs, areaKey, areaName, areaNeeded, PATCH_HINTS, changeSwitch, changeWords, changesNaming, chooserAreas, chooserTargets, commonWords, coverKind,
         footStorey, keptWords, kindsWords, levelOff, levelWords, lowBlock, needs, needWords, nounOf, OFF_WORDS, offWords, partAdds, partChip, partsAs, partsOf, patchEditable,
         runsFor, runsWords,
         patchLevels, piecesIn, preferredLevel, reworkCubes, reworkedBox, stepWords, switchedPatches, targetsOf, tilesUnder, tilesWords, unreworked, WORDS, whoOf, wordsOf } from '../web/patch_rules.js';

const read = path => JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'));
const PL = 'TheWorld.PersistentLevel.';

// ---- the words key of every class of the action table has a template, and each template gives words
const table = read('../patch_actions.json').classes;
const keys = new Set(Object.values(table).flatMap(c => [c.words, ...Object.entries(c.wordsBy ?? {}).filter(([k]) => k !== 'member').map(([, v]) => v)]));
const missing = [...keys].filter(k => typeof WORDS[k] !== 'function');
assert.deepEqual(missing, [], `words keys with no template: ${missing.join(', ')}`);
const anyone = { object: 'every barrel', one: true, pron: 'it', any: 'a barrel', counted: '3 barrels', countedOne: false, countedPron: 'them', noun: 'barrel', where: '', how: 'by kind' };
for (const k of Object.keys(WORDS)) {
  const out = WORDS[k]({ change: { names: [] }, values: {}, who: anyone, parts: { pieces: [] }, op: 'Op_0', select: null });
  assert.ok(typeof out === 'string' && out.length > 2 && !/undefined|null|NaN|\[object/.test(out), `${k}: ${out}`);
}

// ---- Long War's cover meshes as cover_helpers.py reads them (the cases test_cover_helpers.py reads too)
for (const c of read('./patch_part_cases.json').cases) assert.deepEqual(coverKind(c.mesh), { block: c.block, cover: c.cover }, c.mesh);

// ---- names in words
assert.deepEqual(wordsOf('ARC_MetalFence192Cap_Destro'), ['metal', 'fence', 'cap']);
assert.deepEqual(wordsOf('Dumpster_A.Archetypes.ARC_Dumpster_A'), ['dumpster']);
assert.deepEqual(commonWords(['ARC_MetalFence192Cap_Destro', 'ARC_MetalFence', 'ARC_MetalFence192_DESTRO']), ['metal', 'fence']);
assert.deepEqual(commonWords(['ARC_LadderMetalA_448', 'ARC_LadderVehicleA_256']), ['ladder']);
assert.equal(nounOf('XComLadder'), 'ladder');
assert.equal(nounOf('PointLight'), 'light');
assert.equal(nounOf('XComDestructibleActor'), 'piece');
assert.equal(nounOf('XComSquadVisiblePoint'), 'sight point');
assert.equal(areaName(`${PL}XComRebuildWorldDataVolume_11`), 'area 11');
assert.equal(areaName('XComNoSpawnVolume_0'), 'XComNoSpawnVolume_0');

// ---- a map made like the Bar: corner at the origin, tiles 96 across and 64 up
const meshes = {
  fence: { name: 'Fences.Meshes.MetalFence', bounds: [0, 0, 64, 96, 8, 64, 120] },
  dumpster: { name: 'Dumpster_A.Meshes.Dumpster_A', bounds: [0, 0, 66, 98, 66, 66, 140] },
  ladder: { name: 'Ladders.Meshes.LadderMetalA', bounds: [0, 0, 128, 16, 16, 128, 130] },
  van: { name: 'VEH_MovingVan.Meshes.MovingVanCab', bounds: [0, 0, 100, 140, 90, 100, 200] },
  high: { name: 'CoverPatch.High2x2', bounds: [0, 0, 0, 96, 96, 96, 166] },
  tile: { name: 'CoverPatch.highcover', bounds: [0, 0, 96, 48, 48, 96, 117] },
  floor: { name: 'CoverPatch.Floor', bounds: [0, 0, 0, 48, 48, 1, 68] },
};
let ids = 0;
const piece = (name, mesh, at, extra = {}) => ({ id: `o${ids++}`, actor: PL + name, actorClass: 'XComDestructibleActor', sourcePackage: 'URB_Test', layer: 'base',
                                                editorLayers: [], archetype: 'None', mesh, location: at, rotation: [0, 0, 0], scale: [1, 1, 1], ...extra });
const arc = name => `Pkg.Archetypes.${name}`;
const sphere = (n, min, max, centre, radius) => ({ actor: `${PL}XComRebuildWorldDataVolume_${n}`, centre, radius, box: { min, max } });
const destroyWith = {
  id: 'SeqAct_AddDestructibleActorEvent_2', action: 'AddDestructibleActorEvent', values: { EventType: 'DestroyActor', EventTrigger: 'Destroyed' },
  selects: [{ op: 'SeqAct_GetActorsTouchingVolume_1', by: 'archetype', value: 'ARC_Dumpster_A', area: 'XComRebuildWorldDataVolume_0', touch: 'overlaps', pick: 'first' },
            { op: 'SeqAct_GetActorsTouchingVolume_0', by: 'archetype', value: 'ARC_Dumpster_A', area: 'XComRebuildWorldDataVolume_11', touch: 'overlaps', pick: 'first' }],
  names: ['XComLevelActor_1', 'XComLevelActor_5'], areas: ['XComRebuildWorldDataVolume_0', 'XComRebuildWorldDataVolume_11'],
  ops: ['SeqAct_GetActorsTouchingVolume_1', 'SeqAct_AccessObjectList_3', 'SeqAct_AddDestructibleActorEvent_2', 'SeqAct_GetActorsTouchingVolume_0',
        'SeqAct_AccessObjectList_0', 'SeqAct_AddDestructibleActorEvent_1'], comment: null, knownEnd: true, words: 'destroy-with', merged: 2 };
const stretch = {
  id: 'SeqAct_SetScale3D_1', action: 'SetScale3D', values: { DrawScale3D: [1, 1, 1.001] },
  selects: [{ op: 'SeqAct_GetAllActors_2', by: 'archetype', value: 'ARC_LadderMetalA_448', pick: 'all' },
            { op: 'SeqAct_GetAllActors_3', by: 'archetype', value: 'ARC_LadderVehicleA_256', pick: 'all' }],
  names: [], areas: [], ops: ['SeqAct_GetAllActors_3', 'SeqAct_AddInt_1', 'SeqAct_ForLoop_0', 'SeqAct_AccessObjectList_1', 'SeqAct_SetScale3D_1'],
  comment: 'the ladders lose their link', knownEnd: true, words: 'scale', merged: 1 };
const fences = {
  id: 'SeqAct_SetLOSBlocking_0', action: 'SetLOSBlocking', values: { bBlockUnitVisibility: false },
  selects: [{ op: 'SeqAct_GetAllActors_0', by: 'archetype', value: 'ARC_MetalFence192Cap_Destro', pick: 'all' },
            { op: 'SeqAct_GetAllActors_1', by: 'archetype', value: 'ARC_MetalFence', pick: 'all' },
            { op: 'SeqAct_GetAllActors_4', by: 'archetype', value: 'ARC_MetalFence192_DESTRO', pick: 'all' }],
  names: [], areas: [], ops: ['SeqAct_GetAllActors_1', 'SeqAct_SetLOSBlocking_0'], comment: null, knownEnd: true, words: 'sight-off', merged: 1 };
const data = {
  name: 'URB_Test', meshes,
  tileGrid: { origin: [0, 0, 0], tiles: [0, 0, 0], dimensions: [24, 24, 4], size: [96, 96, 64] },
  objects: [
    piece('XComDestructibleActor_61', 'dumpster', [480, 480, 0], { archetype: arc('ARC_Dumpster_A') }),
    piece('XComDestructibleActor_62', 'dumpster', [1440, 480, 0], { archetype: arc('ARC_Dumpster_A') }),
    piece('XComDestructibleActor_63', 'dumpster', [480, 1440, 0], { archetype: arc('ARC_Dumpster_A') }),
    piece('XComDestructibleActor_18', 'fence', [200, 1900, 0], { archetype: arc('ARC_MetalFence192Cap_Destro') }),
    piece('XComDestructibleActor_39', 'fence', [400, 1900, 0], { archetype: arc('ARC_MetalFence') }),
    piece('XComDestructibleActor_89', 'fence', [600, 1900, 0], { archetype: arc('ARC_MetalFence192_DESTRO') }),
    piece('XComDestructibleActor_168', 'fence', [1700, 200, 0], { archetype: arc('ARC_MetalFence') }),
    piece('XComDestructibleActor_177', 'fence', [1800, 200, 0], { archetype: arc('ARC_MetalFence192Cap_Destro') }),
    piece('XComDestructibleActor_200', 'fence', [300, 300, 0], { archetype: arc('ARC_MetalFence') }),
    piece('XComLadder_3', 'ladder', [960, 960, 0], { actorClass: 'XComLadder', archetype: arc('ARC_LadderMetalA_448') }),
    piece('XComLadder_4', 'ladder', [1200, 960, 0], { actorClass: 'XComLadder', archetype: arc('ARC_LadderVehicleA_256') }),
    piece('XComDestructibleActor_101', 'van', [960, 1440, 0], { archetype: 'VEH_MovingVan.Prefab.PRE_MovingVanA.PRE_MovingVanA_10Arc0' }),
    piece('XComLevelActor_50', 'fence', [1900, 1900, 0], { actorClass: 'XComLevelActor', editorLayers: ['Overseer Narrative Moments'] }),
    piece('XComLevelActor_51', 'fence', [1900, 1700, 0], { actorClass: 'XComLevelActor', tag: 'Overseer', editorLayers: ['A', 'B'] }),
  ],
  lights: [{ id: 'light:1', actor: `${PL}PointLight_9`, actorClass: 'PointLight', layer: 'base', location: [480, 480, 30] }],
  effects: [{ id: 'effect:1', actor: `${PL}Emitter_0`, actorClass: 'Emitter', layer: 'base', location: [1440, 480, 20] }],
  missions: [{ name: 'Abduction', streams: ['patch_test', 'patch_hide_randomized_objects'] },
             { name: 'Council bomb', streams: ['URB_Test_Stream', 'patch_test'] }],
  intro: { stream: 'CIN_DropshipIntros' },
  streams: {
    patch_test: {
      kind: 'lwr', package: 'patch_test',
      objects: [
        { ...piece('XComLevelActor_1', 'high', [480, 480, 0], { actorClass: 'XComLevelActor', hidden: true }), sourcePackage: 'patch_test', layer: 'stream' },
        { ...piece('XComLevelActor_3', 'tile', [1680, 1680, 0], { actorClass: 'XComLevelActor', hidden: true }), sourcePackage: 'patch_test', layer: 'stream' },
        { ...piece('XComLevelActor_5', 'high', [1440, 480, 0], { actorClass: 'XComLevelActor', hidden: true }), sourcePackage: 'patch_test', layer: 'stream' },
        { ...piece('XComLevelActor_7', 'floor', [960, 480, 60], { actorClass: 'XComLevelActor', hidden: true }), sourcePackage: 'patch_test', layer: 'stream' },
        { ...piece('XComLadder_11', 'ladder', [1440, 1440, 0], { actorClass: 'XComLadder', hidden: true }), sourcePackage: 'patch_test', layer: 'stream' },
      ],
      lights: [{ id: 'l1', actor: `${PL}PointLight_1`, actorClass: 'PointLight', location: [0, 0, 80] }, { id: 'l2', actor: `${PL}PointLight_2`, actorClass: 'PointLight', location: [96, 0, 80] },
               { id: 'l3', actor: `${PL}PointLight_2`, location: [96, 0, 80] }],
      rebuildSpheres: [sphere(0, [400, 400, -20], [560, 560, 40], [480, 480, 10], 100),
                       sphere(11, [1400, 400, -20], [1480, 560, 40], [1440, 480, 10], 100),
                       sphere(1, [0, 1700, 0], [800, 2000, 300], [400, 1850, 100], 450)],
      classParents: { Actor: ['XComDestructibleActor', 'XComLevelActor', 'XComLadder', 'PointLight', 'Emitter'], Light: ['PointLight'] },
      script: { whole: false, why: null, changes: [destroyWith, stretch, fences] },
    },
    patch_hide_randomized_objects: { kind: 'lwr', objects: [], rebuildSpheres: [], script: { whole: true, why: 'latent', changes: [{ id: 'SeqAct_HidePodAbductees_0' }] } },
    URB_Test_Stream: { kind: 'mission', objects: [] },
  },
};

// ---- the levels a record streams
const abduction = patchLevels(data, data.missions[0]);
assert.deepEqual(abduction.lwr.map(l => [l.name, l.missions]), [['patch_test', 2], ['patch_hide_randomized_objects', 1]]);
assert.deepEqual(abduction.firaxis.map(l => [l.name, l.kind]), [['CIN_DropshipIntros', 'intro']]);
const bomb = patchLevels(data, data.missions[1]);
assert.deepEqual(bomb.lwr.map(l => l.name), ['patch_test']);
assert.deepEqual(bomb.firaxis.map(l => [l.name, l.kind]), [['URB_Test_Stream', 'mission'], ['CIN_DropshipIntros', 'intro']]);
assert.deepEqual(patchLevels(data, null), { lwr: [], firaxis: [{ name: 'CIN_DropshipIntros', kind: 'intro', entry: null }] });
assert.deepEqual(patchLevels({ ...data, preview: true }, data.missions[0]).lwr.map(l => l.missions), [0, 0]);

// A shared first level must not replace a mission's own pick on return. An explicit pick wins.
const shared = 'patch_test', extra = 'patch_hide_randomized_objects';
assert.equal(preferredLevel(bomb.lwr, null, null, extra), shared);
assert.equal(preferredLevel(abduction.lwr, null, extra, shared), extra);
assert.equal(preferredLevel(abduction.lwr, shared, extra, extra), shared);
assert.equal(preferredLevel(abduction.lwr, null, 'removed', extra), extra);
assert.equal(preferredLevel([], shared, extra, shared), null);

// ---- a level's parts: its pieces by kind, its rework areas, its lights apart (each actor once)
const parts = partsOf(data.streams.patch_test, meshes);
assert.deepEqual(parts.pieces.map(p => [p.name, p.kind, p.cover]),
                 [['XComLevelActor_1', 'block', 'high'], ['XComLevelActor_3', 'block', 'high'], ['XComLevelActor_5', 'block', 'high'],
                  ['XComLevelActor_7', 'floor', null], ['XComLadder_11', 'ladder', null]]);
assert.deepEqual(parts.pieces[0].box, [384, 384, -96, 576, 576, 96]);
assert.deepEqual(parts.areas.map(a => [a.label, a.radius]), [['area 0', 100], ['area 11', 100], ['area 1', 450]]);
assert.deepEqual(parts.lights.map(l => l.name), ['PointLight_1', 'PointLight_2']);
assert.equal(partChip(parts.pieces[0]), 'High cover · 2 × 2 tiles');
assert.equal(partChip(parts.pieces[1]), 'High cover · 1 tile');
assert.equal(partChip(parts.pieces[4]), 'Hidden ladder');
assert.equal(tilesWords([0, 0, 0, 96, 2, 64]), '1 tile wide');
assert.deepEqual(changesNaming(data.streams.patch_test.script, 'XComLevelActor_5').map(c => c.id), ['SeqAct_AddDestructibleActorEvent_2']);
assert.deepEqual(changesNaming(data.streams.patch_test.script, 'XComRebuildWorldDataVolume_11').map(c => c.id), ['SeqAct_AddDestructibleActorEvent_2']);
assert.deepEqual(piecesIn(parts.areas[0], parts).map(p => p.name), ['XComLevelActor_1']);

// ---- a level in words; its lights in one folded line
const summary = levelWords(data.streams.patch_test, parts);
assert.deepEqual(summary.counts, [['Hidden cover blocks', 3], ['Hidden floor', 1], ['Hidden ladder', 1], ['Rework areas', 3]]);
assert.equal(summary.line, '8 parts · 3 changes');
assert.equal(summary.script, 'Its script makes 3 changes as the map loads.');
assert.equal(summary.lights, '2 working lights: they light nothing in the game');
const whole = levelWords(data.streams.patch_hide_randomized_objects, partsOf(data.streams.patch_hide_randomized_objects, meshes));
assert.deepEqual([whole.line, whole.script, whole.lights], ['0 parts · its script', 'Its script is read as one change: it waits for the battle to start.', null]);
assert.equal(levelWords({ kind: 'lwr' }, { pieces: [], areas: [], lights: [] }).script, 'It has no script: its parts are all it brings.');

// ---- rule 8: what a block adds over the map's baked tiles
const grid = { corner: data.tileGrid.tiles, dims: data.tileGrid.dimensions, size: data.tileGrid.size };
assert.deepEqual(tilesUnder(parts.pieces[0].box, grid).sort(), ['4,4,0', '4,4,1', '4,5,0', '4,5,1', '5,4,0', '5,4,1', '5,5,0', '5,5,1']);
assert.deepEqual(tilesUnder([-500, -500, -500, -400, -400, -400], grid), []);
const full = new Set(['4,4,0', '4,4,1', '4,5,0', '4,5,1', '5,4,0', '5,4,1', '5,5,0', '5,5,1', '14,4,0', '14,4,1', '14,5,0', '14,5,1']);
const tiles = { full, grid };
let adds = partAdds(parts.pieces[0], tiles, ['dumpster']);
assert.deepEqual([adds.kind, adds.words], ['inside', 'Inside the dumpster: it adds nothing the dumpster does not give.']);
adds = partAdds(parts.pieces[1], tiles, []);
assert.deepEqual([adds.kind, adds.open, adds.words], ['adds', 1, 'Adds high cover on 1 tile the map leaves open.']);
adds = partAdds(parts.pieces[2], tiles, ['dumpster']);
assert.deepEqual([adds.kind, adds.open, adds.total, adds.words], ['partly', 2, 4, 'Adds high cover on 2 of its 4 tiles; the dumpster fills the rest.']);
adds = partAdds(parts.pieces[0], tiles, []);
assert.equal(adds.words, 'Inside tiles the map already fills: it adds nothing to them.');
// no tile data (an older export): neutral words, no claim
adds = partAdds(parts.pieces[0], { full: null, grid }, ['dumpster']);
assert.deepEqual([adds.kind, adds.words], ['unknown', 'A hidden cover block, 2 × 2 tiles: it gives high cover where it stands.']);
// no rework area holds it: the game keeps the map's tiles there
assert.match(partAdds(parts.pieces[1], tiles, [], false).words, /No rework area holds it/);
// a low block (EXP-137: Police Station's Cover2x4 over a flipped sedan, 96 tall from 12 under the floor) reaches into the
// storey over its foot; a column counts only where the map leaves the tile at its foot open. The sedan fills its front
// columns at both storeys and its rear ones at the foot's alone: inside it, as played
const low = { kind: 'block', cover: null, box: [960, 0, 37, 1344, 96, 133] };      // (four tiles in a row; its foot in storey 0, its middle in 1)
assert.equal(lowBlock(low), true);
assert.equal(lowBlock(parts.pieces[0]), false);
assert.equal(lowBlock({ ...low, cover: 'high' }), false);
assert.equal(footStorey(low.box, grid), 0);
assert.deepEqual(tilesUnder(low.box, grid).map(t => t.split(',')[2]), ['1', '1', '1', '1']);
const sedan = new Set(['10,0,0', '10,0,1', '11,0,0', '11,0,1', '12,0,0', '13,0,0']);
adds = partAdds(low, { full: sedan, grid }, ['sedan']);
assert.deepEqual([adds.kind, adds.open, adds.total, adds.words], ['inside', 0, 4, 'Inside the sedan: it adds nothing the sedan does not give.']);
sedan.delete('13,0,0');
adds = partAdds(low, { full: sedan, grid }, ['sedan']);
assert.deepEqual([adds.kind, adds.open, adds.total, adds.words], ['partly', 1, 4, 'Adds cover on 1 of its 4 tiles; the sedan fills the rest.']);
adds = partAdds({ ...low, cover: 'low' }, { full: new Set(), grid }, []);
assert.deepEqual([adds.kind, adds.open, adds.words], ['adds', 4, 'Adds low cover on 4 tiles the map leaves open.']);
// a high block of the same reach is read by every tile under it, as before: one open over the sedan's rear counts
const over = [10, 11, 12, 13].flatMap(x => [`${x},0,2`, `${x},0,3`]);
adds = partAdds({ ...low, cover: 'high', box: [960, 0, 37, 1344, 96, 229] }, { full: new Set([...sedan, ...over]), grid }, ['sedan']);
assert.deepEqual([adds.kind, adds.open, adds.total], ['partly', 2, 4]);
const cubes = reworkCubes(data, data.missions[0].streams);
assert.deepEqual(cubes.map(c => c.label), ['area 0', 'area 11', 'area 1']);
assert.equal(reworkedBox(parts.pieces[0].box, cubes), true);
assert.equal(reworkedBox(parts.pieces[1].box, cubes), false);

// ---- the actors a chooser can take: the map's (a deleted one left out, a moved one where it is now), the project's
// copies, and the streamed levels' (their rework areas among them)
const gone = new Set([`map|${PL}XComDestructibleActor_200`]);
const moved = new Map([[`map|${PL}XComDestructibleActor_63`, { location: [3000, 3000, 0], box: [2900, 2900, 0, 3100, 3100, 130] }]]);
const copy = addedActor(piece('XComDestructibleActor_39', 'fence', [0, 0, 0], { archetype: arc('ARC_MetalFence') }), [1000, 2000, 0], [904, 1992, 0, 1096, 2008, 128]);
const actors = actorsOf(data, data.missions[0].streams, { gone, moved, added: [copy] });
const keyOf = name => actors.find(a => a.name === name);
assert.equal(keyOf('XComDestructibleActor_200'), undefined);
assert.deepEqual(keyOf('XComDestructibleActor_63').location, [3000, 3000, 0]);
assert.equal(keyOf('XComDestructibleActor_61').archetype, 'ARC_Dumpster_A');
assert.equal(keyOf('XComDestructibleActor_101').archetype, 'PRE_MovingVanA_10Arc0');
assert.equal(keyOf('XComLevelActor_1').archetype, null);
assert.equal(keyOf('XComLevelActor_51').layers, 'A,B');
assert.deepEqual(keyOf('PointLight_9').box, [480, 480, 30, 480, 480, 30]);
assert.deepEqual(keyOf('XComRebuildWorldDataVolume_11').box, [1400, 400, -20, 1480, 560, 40]);
assert.equal(actors.filter(a => a.name === 'PointLight_2').length, 1);
assert.equal(actors[0].level, 'map');
assert.ok(actors.findIndex(a => a.added) < actors.findIndex(a => a.level === 'patch_test'));

// ---- choosers by each field
const level = data.streams.patch_test, options = { classParents: level.classParents, level: 'patch_test',
  areas: Object.fromEntries(level.rebuildSpheres.map(s => [s.actor.split('.').pop(), s.box])) };
const names = (s, list = actors) => chooserTargets(s, list, options).matches.map(a => a.name);
assert.deepEqual(names({ by: 'name', value: 'xcomladder_4', pick: 'one' }), ['XComLadder_4']);
assert.deepEqual(names({ by: 'archetype', value: 'Pkg.Archetypes.ARC_Dumpster_A', pick: 'all' }), ['XComDestructibleActor_61', 'XComDestructibleActor_62', 'XComDestructibleActor_63']);
assert.deepEqual(names({ by: 'archetype', value: 'None', pick: 'all' }), []);
assert.deepEqual(names({ by: 'class', value: 'XComLadder', pick: 'all' }), ['XComLadder_3', 'XComLadder_4', 'XComLadder_11']);
assert.deepEqual(names({ by: 'class', value: 'Light', pick: 'all' }), ['PointLight_9', 'PointLight_1', 'PointLight_2']);
assert.deepEqual(names({ by: 'layer', value: 'Overseer Narrative Moments', pick: 'all' }), ['XComLevelActor_50']);
assert.deepEqual(names({ by: 'layer', value: 'A', pick: 'all' }), []);
assert.deepEqual(names({ by: 'tag', value: 'Overseer', pick: 'all' }), ['XComLevelActor_51']);
assert.equal(names({ by: 'tag', value: 'XComLadder', pick: 'all' }).length, 3);                // (no tag: its class)
assert.equal(names({ by: 'all', pick: 'all' }).length, actors.length);
assert.deepEqual(names({ by: 'filter', fields: { class: 'XComLevelActor', layer: 'Overseer Narrative Moments', tag: '' }, pick: 'all' }), ['XComLevelActor_50']);
// by volume: a piece's box against the area's brush box (overlaps), its place (encompasses); none named: nothing
assert.deepEqual(names({ by: 'archetype', value: 'ARC_Dumpster_A', area: 'XComRebuildWorldDataVolume_0', touch: 'overlaps', pick: 'first' }), ['XComDestructibleActor_61']);
assert.deepEqual(names({ by: 'class', value: ['Emitter', 'Light'], area: 'XComRebuildWorldDataVolume_0', touch: 'encompasses', pick: 'all', self: true }), ['PointLight_9']);
assert.deepEqual(names({ by: 'class', value: 'Actor', area: 'XComRebuildWorldDataVolume_11', touch: 'encompasses', pick: 'all' }), ['XComDestructibleActor_62', 'Emitter_0', 'XComLevelActor_5']);
assert.deepEqual(names({ by: 'class', value: 'Actor', area: null, touch: 'overlaps', pick: 'all' }), []);
// what the page can't follow: no count
for (const [s, why] of [[{ by: 'collectible', value: 'eItem_PsiLink', pick: 'all', self: true }, 'collectible'],
                        [{ by: 'narrative', value: 'PsiLinkSighting', pick: 'all', self: true }, 'narrative'],
                        [{ by: 'class', value: 'Emitter', area: 'chosen', touch: 'encompasses', pick: 'all' }, 'chosen'],
                        [{ by: 'tag', value: 'XComLevelActor', area: 'XComNoSpawnVolume_0', touch: 'overlaps', pick: 'all' }, 'area']]) {
  const found = chooserTargets(s, actors, options);
  assert.deepEqual([found.unknown, found.matches], [why, []], why);
  const result = targetsOf({ action: 'RemoveActor', selects: [s], knownEnd: true, words: 'remove' }, actors, options);
  assert.deepEqual([result.counted, result.count], [false, null], why);
  assert.equal(changeWords({ action: 'RemoveActor', selects: [s], knownEnd: true, words: 'remove' }, result).countWords, '', why);
}

// ---- the Bar's three changes, in words
const said = (change, list = actors) => { const r = targetsOf(change, list, options); return [r, changeWords(change, r, { parts, cubes })]; };
let [result, words] = said(destroyWith);
assert.deepEqual(result.targets.map(a => a.name), ['XComDestructibleActor_61', 'XComDestructibleActor_62']);
assert.deepEqual([result.count, words.countWords], [2, '2']);
assert.equal(words.sentence, 'When one dumpster piece in each of 2 rework areas is destroyed, its hidden cover block goes with it');
assert.equal(words.how, 'The game takes the first it finds, which the editor can\'t tell: each it could be is outlined.');
assert.equal(words.outside, null);
[result, words] = said(stretch);
assert.deepEqual(result.targets.map(a => a.name), ['XComLadder_3', 'XComLadder_4']);
assert.equal(words.sentence, 'Stretches 2 ladders a little so the game links them again');
assert.equal(words.comment, 'the ladders lose their link');
[result, words] = said(fences);
assert.deepEqual(result.targets.map(a => a.name).sort(), ['XComDestructibleActor_168', 'XComDestructibleActor_177', 'XComDestructibleActor_18',
                                                           'XComDestructibleActor_39', 'XComDestructibleActor_39', 'XComDestructibleActor_89']);
assert.equal(result.count, 6);                                  // (the project's copy of a fence among them)
assert.equal(words.sentence, 'Every metal fence piece stops blocking sight');
assert.deepEqual(words.touches.map(t => t.count), [2, 3, 1]);
assert.equal(words.outside, '3 of 6 lie in no rework area: unchanged in the game, which keeps the map\'s baked tiles there.');
assert.deepEqual(unreworked(result.targets, cubes).map(a => a.name).sort(), ['XComDestructibleActor_168', 'XComDestructibleActor_177', 'XComDestructibleActor_39']);
assert.equal(words.how, 'Chosen by kind: a copy the project makes of one is changed too.');
// steps, with the action table's titles
assert.deepEqual(stepWords(stretch, table).map(s => s.title), ['All Actors', 'Add Int', 'For Loop', 'Access ObjectList', 'Set Scale3D']);
assert.equal(stepWords(stretch, table)[0].words, 'finds every ARC_LadderVehicleA_256');
assert.equal(stepWords(stretch, null)[0].title, 'Get All Actors');
// with an area it chooses by deleted, or a block it names deleted, the change (off with it, rules 1 and 2) still says
// what it did: the area's box as Long War made it, the block named by its kind
const areaGone = partsAs(parts, 'patch_test', new Map([[areaKey('patch_test', `${PL}XComRebuildWorldDataVolume_0`), { deleted: true }]]));
assert.deepEqual(Object.keys(chooserAreas(areaGone)).sort(), Object.keys(options.areas).sort());
assert.deepEqual(chooserAreas(areaGone).XComRebuildWorldDataVolume_0, level.rebuildSpheres[0].box);
let gone0 = targetsOf(destroyWith, actors, { ...options, areas: chooserAreas(areaGone) });
assert.equal(changeWords(destroyWith, gone0, { parts: areaGone, cubes }).sentence,
             'When one dumpster piece in each of 2 rework areas is destroyed, its hidden cover block goes with it');
const blockGone = { ...parts, pieces: parts.pieces.filter(p => p.name !== 'XComLevelActor_5'), piecesGone: parts.pieces.filter(p => p.name === 'XComLevelActor_5') };
gone0 = targetsOf(destroyWith, actors, options);
assert.equal(changeWords(destroyWith, gone0, { parts: blockGone, cubes }).sentence,
             'When one dumpster piece in each of 2 rework areas is destroyed, its hidden cover block goes with it');

// ---- more sentences: by name, removing, a known end not known, the level's own actor named
const byName = { action: 'RemoveActor', words: 'remove', knownEnd: true, values: {},
                 selects: [{ by: 'name', value: 'XComLadder_3', pick: 'one' }, { by: 'name', value: 'XComLadder_4', pick: 'one' }] };
[result, words] = said(byName);
assert.deepEqual([words.sentence, words.countWords], ['Removes 2 ladders by name', '2']);
assert.equal(words.how, 'Chosen by name: a copy the project makes is not.');
const explode = { action: 'Explosion', words: 'explode', knownEnd: false, values: { Location: [-2640, 480, 48], Radius: 48 }, selects: [] };
[result, words] = said(explode);
assert.deepEqual([result.counted, words.count, words.countWords], [false, null, '']);
assert.equal(words.sentence, 'Sets off an explosion at -2640, 480, 48, 48 across: what it breaks is seen only in the battle');
const show = { action: 'ToggleHidden', words: 'show', knownEnd: true, values: { Hidden: false }, selects: [], names: ['XComLadder_11'] };
[result, words] = said(show);
assert.deepEqual(result.targets.map(a => a.key), [`patch_test|${PL}XComLadder_11`]);
assert.equal(words.sentence, 'Shows the level\'s own ladder XComLadder_11');
const climb = { action: 'SetCover', words: 'cover-flags', knownEnd: true, values: { bCanClimbOnto: 'SET_FALSE', bCanClimbOver: 'UNCHANGED', CoverForceFlag: 'SET_LOW' },
                selects: [{ by: 'class', value: 'XComLevelActor', area: 'XComRebuildWorldDataVolume_1', touch: 'overlaps', pick: 'all' }] };
[result, words] = said(climb);
assert.equal(words.sentence, 'Every piece in area 1 gives low cover, can\'t be climbed onto and can\'t be climbed over');
const narrative = { action: 'DisableNarrative', words: 'remove-narrative', knownEnd: true, values: {}, selects: [{ by: 'narrative', value: 'PsiLinkSighting', pick: 'all', self: true }] };
assert.equal(said(narrative)[1].sentence, 'Removes the narrative sight points named PsiLinkSighting: nothing is said when they are seen');
const clean = { action: 'CleanFiresTouchingVolume', words: 'clean-fires', knownEnd: true, values: {},
                selects: [{ by: 'class', value: ['Emitter', 'Light'], area: 'XComRebuildWorldDataVolume_0', touch: 'encompasses', pick: 'all', self: true }] };
assert.deepEqual([said(clean)[1].sentence, said(clean)[1].countWords], ['Puts out the fires and their lights in area 0', '1']);
const cleared = { action: 'ClearDestructibleActorEvents', words: 'clear-destruction-events', knownEnd: true,
                  values: { EventTrigger: 'Destroyed', RadialDamage: true, SwapStaticMesh: true },
                  selects: [{ by: 'archetype', value: 'ARC_Dumpster_A', pick: 'all' }] };
assert.equal(said(cleared)[1].sentence, 'Stops every dumpster piece exploding or taking another mesh when destroyed');
const move = { action: 'SetLocation', words: 'move', knownEnd: true, values: { 'link Location': [0, 0, -1000] },
               selects: [{ by: 'class', value: 'XComLadder', pick: 'all' }] };
// (out of play its turn says nothing of use; in play a turn the op saves none of is 0, 0, 0: square to the map)
assert.equal(said(move)[1].sentence, 'Moves every ladder to 0, 0, -1000, under the map, out of play');
const moveTo = values => said({ ...move, values })[1].sentence;
assert.equal(moveTo({ 'link Location': 'computed' }), 'Moves every ladder to a place the script works out, and turns it square to the map (rotation 0, 0, 0)');
assert.equal(moveTo({ 'link Location': 'computed', bSetRotation: false }), 'Moves every ladder to a place the script works out');
assert.equal(moveTo({ LocationValue: [96, 0, 0], RotationValue: [0, 16384, 0] }), 'Moves every ladder to 96, 0, 0, and sets its turn');
assert.ok(!Object.values(WORDS).some(f => /turn to none/.test(f({ change: { names: [] }, values: { 'link Location': 'computed' }, who: anyone, parts: { pieces: [] }, op: 'Op_0', select: null }))));
// an action that chooses its own actors looks at its class's only (the action table's `over`: Kill All Lights' Light)
const killAll = { action: 'KillAllLights', words: 'lights-off', knownEnd: true, values: {}, selects: [{ by: 'all', pick: 'all', self: true }] };
assert.deepEqual(targetsOf(killAll, actors, { ...options, actions: table }).targets.map(a => a.name), ['PointLight_9', 'PointLight_1', 'PointLight_2']);
assert.equal(targetsOf(killAll, actors, options).targets.length, actors.length);        // (without the table: every actor)
// one that acts on others than those its chooser gives: no count, nothing outlined
const abductees = { action: 'HidePodAbductees', words: 'hide-pod-abductees', knownEnd: true, values: {}, selects: [{ by: 'all', pick: 'all', self: true }] };
result = targetsOf(abductees, actors, { ...options, actions: table });
assert.deepEqual([result.counted, result.count, result.targets], [false, null, []]);
words = changeWords(abductees, result);
assert.deepEqual([words.sentence, words.countWords, words.how], ['Hides the abductees the alien pods stand with', '',
                                                                 'What it acts on is found as the battle runs: the editor counts nothing.']);
// kinds that share no words: up to three named, more counted
const mixed = { action: 'SetLOSBlocking', words: 'sight-off', knownEnd: true, values: {},
                selects: [{ by: 'archetype', value: 'ARC_Dumpster_A', pick: 'all' }, { by: 'class', value: 'XComLadder', pick: 'all' }] };
assert.equal(said(mixed)[1].sentence, 'Every dumpster piece and every ladder stop blocking sight');
// whoOf with no chooser at all
assert.equal(whoOf({}, { groups: [], targets: [] }).object, 'it');

// ---- the project's edits (the patch levels plan, Part D)
// a level off: every level with the map's pieces or patch levels cleared (rule 6), else the project's own (rule 5)
assert.equal(levelOff('patch_bar', { patch_bar: { off: true } }), true);
assert.equal(levelOff('patch_bar', { patch_bar: { skip: ['X'] } }), false);
assert.equal(levelOff('patch_bar', null, true), true);
assert.equal(levelOff('patch_bar', null), false);
// what the gizmo lets go of: a piece or ladder of the level picked, in the view, while that level is on
const block = { layer: 'stream', stream: 'patch_bar', actor: PL + 'XComLevelActor_3', hidden: true };
assert.equal(patchEditable(block, { on: true, level: 'patch_bar' }), true);
assert.equal(patchEditable(block, { on: false, level: 'patch_bar' }), false);
assert.equal(patchEditable(block, { on: true, level: 'patch_hide_randomized_objects' }), false);
assert.equal(patchEditable(block, { on: true, level: 'patch_bar', off: true }), false);
assert.equal(patchEditable({ ...block, isLight: true }, { on: true, level: 'patch_bar' }), false);
assert.equal(patchEditable({ ...block, layer: 'base', stream: undefined }, { on: true, level: 'patch_bar' }), false);
// an area placed and sized: its cube and its brush's box about the new centre, by the ratio of the reaches; deleted: gone
const area = { actor: PL + 'XComRebuildWorldDataVolume_0', name: 'XComRebuildWorldDataVolume_0', label: 'area 0', centre: [0, 0, 0], radius: 40,
               box: { min: [-20, -10, -5], max: [20, 10, 5] } };
const sized = areaAs(area, { centre: [100, 0, 0], radius: 80 });
assert.deepEqual([sized.centre, sized.radius, sized.box, sized.edited], [[100, 0, 0], 80, { min: [60, -20, -10], max: [140, 20, 10] }, true]);
assert.equal(areaAs(area, { deleted: true }), null);
assert.equal(areaAs(area, null), area);
const edits = new Map([[areaKey('patch_bar', area.actor), { deleted: true }]]);
const now = partsAs({ pieces: [], areas: [area], lights: [] }, 'patch_bar', edits);
assert.deepEqual([now.areas.length, now.areasGone.map(a => a.name)], [0, ['XComRebuildWorldDataVolume_0']]);
// the cubes the battle reworks follow the areas as the project has them and leave a level that is off out
const scene = { streams: { patch_bar: { kind: 'lwr', rebuildSpheres: [{ actor: area.actor, centre: [0, 0, 0], radius: 40 }] },
                           URB_Bar_CNH: { kind: 'mission', rebuildSpheres: [{ actor: PL + 'XComRebuildWorldDataVolume_9', centre: [5, 5, 5], radius: 9 }] } } };
assert.deepEqual(reworkCubes(scene, ['patch_bar', 'URB_Bar_CNH']).map(c => c.radius), [40, 9]);
assert.deepEqual(reworkCubes(scene, ['patch_bar'], { areas: new Map([[areaKey('patch_bar', area.actor), { centre: [1, 2, 3], radius: 7 }]]) })
  .map(c => [c.centre, c.radius]), [[[1, 2, 3], 7]]);
assert.deepEqual(reworkCubes(scene, ['patch_bar', 'URB_Bar_CNH'], { areas: edits }).map(c => c.stream), ['URB_Bar_CNH']);
assert.deepEqual(reworkCubes(scene, ['patch_bar', 'URB_Bar_CNH'], { off: n => n === 'patch_bar' || n === 'URB_Bar_CNH' }).map(c => c.stream),
                 ['URB_Bar_CNH']);      // (a mission level is never off)
// rules 1 and 2: the change that names a deleted block, or chooses by a deleted area, goes with it; one that names a
// block the project keeps as well keeps running for it (rule 1 as played, EXP-141)
const script = { whole: false, changes: [
  { id: 'SeqAct_AddDestructibleActorEvent_2', names: ['XComLevelActor_1', 'XComLevelActor_3'], areas: ['XComRebuildWorldDataVolume_0', 'XComRebuildWorldDataVolume_11'] },
  { id: 'SeqAct_SetLOSBlocking_0', names: [], areas: [] }] };
assert.deepEqual(needs(script, new Set(['XComLevelActor_3'])), []);
assert.deepEqual(runsFor(script, new Set(['XComLevelActor_3'])).map(n => [n.change.id, n.parts, n.areas, n.kept]),
                 [['SeqAct_AddDestructibleActorEvent_2', ['XComLevelActor_3'], [], ['XComLevelActor_1']]]);
assert.equal(runsWords(runsFor(script, new Set(['XComLevelActor_3']))[0]),
             'It runs for XComLevelActor_1, which the project keeps; for XComLevelActor_3, which the project deletes, it does nothing.');
assert.equal(runsWords(runsFor(script, new Set(['XComLevelActor_3']))[0], { level: true }),
             'A change of its script acts on XComLevelActor_3, which the project deletes: it still runs for XComLevelActor_1, which the '
             + 'project keeps, and does nothing for it.');
assert.deepEqual(needs(script, new Set(['XComLevelActor_3', 'XComLevelActor_1'])).map(n => [n.change.id, n.parts, n.areas]),
                 [['SeqAct_AddDestructibleActorEvent_2', ['XComLevelActor_1', 'XComLevelActor_3'], []]]);
assert.deepEqual(runsFor(script, new Set(['XComLevelActor_3', 'XComLevelActor_1'])), []);
assert.deepEqual(runsFor(script, new Set(['XComLevelActor_3']), new Set(['XComRebuildWorldDataVolume_0'])), []);   // (an area: cut)
assert.deepEqual(runsFor(script, new Set(['XComLevelActor_3']), new Set(), { skip: ['SeqAct_AddDestructibleActorEvent_2'] }), []);
assert.deepEqual(runsFor(script, new Set(['XComLevelActor_3']), new Set(), null, new Set(['XComLevelActor_7'])), []);   // (none kept)
assert.deepEqual(needs(script, new Set(['XComLevelActor_3']), new Set(), null, new Set(['XComLevelActor_7'])).map(n => n.kept), [[]]);
assert.deepEqual(needs(script, new Set(), new Set(['XComRebuildWorldDataVolume_11'])).map(n => n.areas), [['XComRebuildWorldDataVolume_11']]);
assert.deepEqual(needs(script, new Set(['XComLevelActor_3']), new Set(['XComRebuildWorldDataVolume_0']), { skip: ['SeqAct_AddDestructibleActorEvent_2'] }), []);
assert.deepEqual(needs(script, new Set(['XComLevelActor_3']), new Set(['XComRebuildWorldDataVolume_0']), { script: false }), []);
assert.deepEqual(needs({ ...script, whole: true }, new Set(['XComLevelActor_3']), new Set(['XComRebuildWorldDataVolume_0'])), []);
assert.deepEqual(needs(script, new Set(['XComLevelActor_9'])), []);
assert.equal(needWords(needs(script, new Set(['XComLevelActor_3']), new Set(['XComRebuildWorldDataVolume_0']))[0]),
             'Off with what it needs: it acts on XComLevelActor_3, which the project deletes; it chooses by area 0, which the project '
             + 'deletes. Reset on them in the project\'s edits brings the change back too');
assert.ok(!/script warning/.test(needWords(needs(script, new Set(['XComLevelActor_3']), new Set(), null, new Set(['XComLevelActor_7']))[0])));
// rule 1's cost (a change cut by an area it chooses by): the other parts it names, which the project keeps, are named;
// with every part it names deleted, none
let need = needs(script, new Set(['XComLevelActor_3']), new Set(['XComRebuildWorldDataVolume_0']))[0];
assert.deepEqual(need.kept, ['XComLevelActor_1']);
assert.equal(needWords(need, { kept: true }), 'Off with what it needs: it acts on XComLevelActor_3, which the project deletes; it chooses '
             + 'by area 0, which the project deletes, so it no longer runs for the kept XComLevelActor_1 either. Reset on them in the '
             + 'project\'s edits brings the change back too');
assert.deepEqual(needs(script, new Set(['XComLevelActor_3', 'XComLevelActor_1']))[0].kept, []);
assert.deepEqual(needs(script, new Set(), new Set(['XComRebuildWorldDataVolume_0']))[0].kept, ['XComLevelActor_1', 'XComLevelActor_3']);
const bars = { whole: false, changes: [destroyWith] };
need = needs(bars, new Set(['XComLevelActor_5']), new Set(['XComRebuildWorldDataVolume_0']), null,
             new Set(parts.pieces.map(p => p.name).filter(n => n !== 'XComLevelActor_5')))[0];
assert.equal(keptWords(need, targetsOf(destroyWith, actors, options), { parts: blockGone }),
             'It also names XComLevelActor_1, which the project keeps: it stays when one dumpster piece in each of 2 rework areas is destroyed.');
need = needs(bars, new Set(), new Set(['XComRebuildWorldDataVolume_0']))[0];
assert.equal(keptWords(need, targetsOf(destroyWith, actors, options), { parts }),
             'It also names XComLevelActor_1 and XComLevelActor_5, which the project keeps: they stay when one dumpster piece in each of 2 '
             + 'rework areas is destroyed.');
assert.equal(keptWords({ change: { ...destroyWith, words: 'rebuild-tiles' }, parts: [], areas: ['X'], kept: ['XComLevelActor_1'] }),
             'It also names XComLevelActor_1, which the project keeps: the change no longer runs for it either.');
assert.equal(keptWords(needs(bars, new Set(['XComLevelActor_5', 'XComLevelActor_1']))[0]), null);
// what a rework area holds, counted by kind
assert.equal(kindsWords(parts.pieces.filter(p => p.kind === 'block')), '3 hidden cover blocks');
assert.equal(kindsWords(parts.pieces), '3 hidden cover blocks, 1 hidden floor and 1 hidden ladder');
assert.equal(kindsWords([parts.pieces[0]]), '1 hidden cover block');

// ---- a change off (the patch levels plan, Part E): what the game then does, one sentence from its words key
[result] = said(fences);
assert.equal(offWords(fences, result, { parts }), 'Off: the metal fence pieces block sight as Firaxis built them.');
[result] = said(destroyWith);
assert.equal(offWords(destroyWith, result, { parts }), 'Off: its hidden cover block stays when one dumpster piece in each of 2 rework areas is destroyed.');
[result] = said(stretch);
assert.equal(offWords(stretch, result, { parts }), 'Off: the ladders keep the size the map gives them.');
assert.equal(offWords(byName, said(byName)[0]), 'Off: the ladders it names stay in the battle.');
assert.equal(offWords(explode, said(explode)[0]), 'Off: no explosion is set off there.');
assert.equal(offWords(abductees, targetsOf(abductees, actors, { ...options, actions: table })), 'Off: the abductees stand with the alien pods.');
assert.equal(offWords({ words: 'rebuild-tiles', values: {}, selects: [] }, { groups: [], targets: [] }), 'Off: the map is left as it was here.');
assert.equal(offWords(null), 'Off: none of its script runs as the map loads, and the level brings its parts alone.');
for (const key of keys) {
  if (!OFF_WORDS[key]) continue;
  const said = offWords({ words: key, values: {}, selects: [{ by: 'archetype', value: 'ARC_Barrel', pick: 'all' }], names: ['XComLevelActor_3'] },
                        { groups: [], targets: [] }, { parts });
  assert.ok(/^Off: [a-z].*\.$/.test(said) && !/undefined|untried|not played/.test(said), `${key}: ${said}`);
}
// a change's tick and its panel's On and Off: switched by its own skip, held off by its script, its level, a clear or
// what it needs; a change of a script read as one switched with the script only
const bar = { whole: false, events: ['Main_Sequence.SeqEvent_LevelLoaded_0'], changes: script.changes };
const fence = 'SeqAct_SetLOSBlocking_0', dumpster = 'SeqAct_AddDestructibleActorEvent_2';
assert.deepEqual(changeSwitch(bar, fence, null), { off: false, can: true, why: null, by: null });
assert.deepEqual(changeSwitch(bar, fence, { skip: [fence] }), { off: true, can: true, why: null, by: 'skip' });
assert.deepEqual(changeSwitch(bar, 'script', { script: false }).off, true);
assert.deepEqual(changeSwitch(bar, 'script', { skip: [fence] }), { off: false, can: true, why: null, by: null });
for (const [own, options_, by] of [[{ script: false, skip: [fence] }, {}, 'script'], [{ off: true }, {}, 'level'],
                                   [null, { cleared: 'Every level is off' }, 'cleared'],
                                   [null, { need: needs(script, new Set(['XComLevelActor_3', 'XComLevelActor_1']))[0] }, 'needs']]) {
  const s = changeSwitch(bar, dumpster, own, options_);
  assert.deepEqual([s.off, s.can, s.by], [true, false, by], by);
  assert.ok(s.why && !/untried/.test(s.why), by);
}
assert.equal(changeSwitch(bar, dumpster, null, { cleared: 'The map\'s pieces are cleared' }).why, 'The map\'s pieces are cleared');
assert.deepEqual(changeSwitch(bar, 'script', null, { cleared: 'x' }).can, false);
assert.deepEqual(changeSwitch({ ...bar, whole: true, why: 'latent' }, fence, null).can, false);
assert.match(changeSwitch({ ...bar, whole: true, why: 'latent' }, fence, null).why, /read as one \(it waits for the battle to start\)/);
assert.equal(changeSwitch({ ...bar, whole: true, why: 'latent' }, 'script', null).can, true);
// the project's patches with one switch set, its others kept; an empty record goes
let p = switchedPatches(null, 'patch_bar', fence, true);
assert.deepEqual(p, { patch_bar: { skip: [fence] } });
p = switchedPatches(p, 'patch_bar', dumpster, true);
assert.deepEqual(p.patch_bar.skip, [dumpster, fence]);
p = switchedPatches(p, 'patch_bar', 'script', true);
p = switchedPatches(p, 'patch_bar', 'level', true);
assert.deepEqual(p, { patch_bar: { skip: [dumpster, fence], script: false, off: true } });
for (const what of ['level', 'script', fence, dumpster]) p = switchedPatches(p, 'patch_bar', what, false);
assert.deepEqual(p, {});
// rule 3: a kept block an area covered as exported and none covers now; a moved one, a ladder, a gone one never
const cube = { centre: [0, 0, 0], radius: 100 }, far = { centre: [1000, 0, 0], radius: 100 };
const pieceAt = (extra = {}) => ({ actor: 'B', kind: 'block', box: [-48, -48, 0, 48, 48, 64], ...extra });
assert.equal(areaNeeded([pieceAt()], [cube], [far]).length, 1);
assert.equal(areaNeeded([pieceAt()], [cube], [cube]).length, 0);
assert.equal(areaNeeded([pieceAt()], [far], []).length, 0);
for (const extra of [{ kind: 'ladder' }, { moved: true }, { gone: true }]) assert.equal(areaNeeded([pieceAt(extra)], [cube], []).length, 0);
assert.equal(areaNeeded([pieceAt({ box: [-48, -48, 0, 148, 48, 64] })], [cube], []).length, 0);      // (never whole in it across)
for (const [k, v] of Object.entries(PATCH_HINTS)) assert.ok(typeof v === 'string' && !/untried|not played/i.test(v), k);
console.log('patch rules: ok');
