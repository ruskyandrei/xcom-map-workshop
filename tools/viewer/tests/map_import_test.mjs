// The import step's "Found beside it" (web/map_import.js foundRows), from reads shaped as the server gives them
// (tools/viewer/map_import.py read): a map pack's converted map, a build, a map with nothing beside it, and the things
// found missing or kept beside. Then the words of an import's answer and of Remove… (importedWords, removeQuestion,
// removedWords; the import map lending plan, 3.4): the projects on the map, and the projects and prefabs that use
// pieces of it.
// Run: node tools/viewer/tests/map_import_test.mjs
import assert from 'node:assert/strict';
import { asks, foundRows, importedWords, removeQuestion, removedWords, severalWords } from '../web/map_import.js';

const read = more => ({
  format: 'ew', gameCaches: true, caches: [], streams: [], landing: null,
  records: { source: null, count: 0, missions: [], landingZones: 0, zonesSource: null, miniMods: 0 }, ...more });

// a map pack's converted map: its records, zones and own landing, nothing else needed
const pack = read({
  format: 'eu', records: { source: 'XComLWRMapPacks.ini', count: 1, landingZones: 5, miniMods: 0, missions: [] },
  landing: { stream: 'CIN_DropshipIntros_EU_GasStation', state: 'beside', own: true, names: true },
  streams: [{ name: 'CIN_DropshipIntros_EU_GasStation', state: 'beside', patch: false, landing: true }] });
assert.deepEqual(foundRows(pack), [
  ['ok', 'Records', 'XComLWRMapPacks.ini: 1 record, 5 landing zones'],
  ['ok', 'Landing', 'CIN_DropshipIntros_EU_GasStation.upk'],
  ['ok', 'Textures', "inside the package, and the game's own caches"],
  ['ok', 'Streamed levels', "none named but the game's own"]]);

// a build: its manifest's records with MiniMods lines, its lightmaps' cache put inside, a stream copy and a game level
const build = read({
  records: { source: 'My_Build/manifest.json', count: 3, landingZones: 2, miniMods: 1, missions: [] },
  landing: { stream: 'CIN_DropshipIntros_My_Build', state: 'beside', own: true, names: true },
  caches: [{ name: 'My_Build_Lighting', textures: 12, state: 'beside' }],
  streams: [{ name: 'CIN_DropshipIntros_My_Build', state: 'beside', landing: true },
            { name: 'patch_shop', state: 'game', patch: true },
            { name: 'URB_Shop_Stream_My_Build', state: 'beside' }] });
assert.deepEqual(foundRows(build), [
  ['ok', 'Records', 'My_Build/manifest.json: 3 records, 2 landing zones, 1 MiniMods line'],
  ['ok', 'Landing', 'CIN_DropshipIntros_My_Build.upk'],
  ['ok', 'Textures', 'My_Build_Lighting.tfc beside it: put inside the map'],
  ['ok', 'Streamed levels', 'URB_Shop_Stream_My_Build: copied with it']]);

// nothing beside it: records made for the missions ticked, the game's intro without a case for it
assert.deepEqual(foundRows(read({ gameCaches: false })).slice(0, 3), [
  ['none', 'Records', "none: made from the game's own for the missions ticked"],
  ['none', 'Landing', "the game's own (no fly-in on this map)"],
  ['ok', 'Textures', 'inside the package']]);

// what is missing or kept beside: a warning each
const short = read({
  format: 'eu', records: { source: 'DefaultMaps.ini', count: 1, landingZones: 0, miniMods: 0, missions: [] },
  landing: { stream: 'CIN_DropshipIntros', state: 'game', own: false, names: false },
  caches: [{ name: 'Lost', textures: 3, state: 'missing' }, { name: 'Kept', textures: 1, state: 'beside', inside: false },
           { name: 'Moved', textures: 2, state: 'beside', inside: true }],
  streams: [{ name: 'CIN_DropshipIntros', state: 'game', landing: true }, { name: 'patch_gone', state: 'missing', patch: true }] });
assert.deepEqual(foundRows(short), [
  ['ok', 'Records', 'DefaultMaps.ini: 1 record'],
  ['warn', 'Landing', 'CIN_DropshipIntros: no case for this map (no fly-in)'],
  ['warn', 'Textures', 'Lost.tfc not found (3 textures)'],
  ['warn', 'Textures', 'Kept.tfc beside it: kept beside the map'],
  ['ok', 'Textures', 'Moved.tfc beside it: put inside the map'],
  ['warn', 'Streamed levels', 'patch_gone not found: taken out of its records']]);
// records found but no intro streamed at all
assert.deepEqual(foundRows(read({ records: { source: 'x.ini', count: 1, landingZones: 0, miniMods: 0, missions: [] } }))[1],
                 ['none', 'Landing', 'none its records stream']);

// -- an import's answer, and Remove… ---------------------------------------------------------------------------------
const gas = { label: 'Gas Station', name: 'EU_GasStation' };
assert.equal(importedWords(gas, { library: { merging: true } }),
  "Gas Station is in your imported maps. Open prepares it on its first open (about half a minute). Its pieces are being "
  + "listed in the Add panel's All maps, for placing in other maps.");
assert.equal(importedWords(gas, { library: { merging: false } }),
  'Gas Station is in your imported maps. Open prepares it on its first open (about half a minute).');
// several files picked together: the step is shown only for a file it must ask something of
assert.equal(asks({ name: { free: true }, records: { count: 2 } }), false);
assert.equal(asks({ name: { free: false }, records: { count: 2 } }), true);
assert.equal(asks({ name: { free: true }, records: { count: 0 } }), true);
assert.equal(severalWords([{ fileName: 'EU_GasStation.upk', label: 'EU Gas Station', notes: [] },
                           { fileName: 'EU_Museum.upk', label: 'EU Museum', notes: [] }]),
  'Imported 2 maps: EU Gas Station and EU Museum. Open prepares each on its first open (about half a minute).');
assert.equal(severalWords([{ fileName: 'A.upk', label: 'A', notes: ['It has no landing.'] }, { fileName: 'B.upk', error: 'B.upk is not a map.' },
                           { fileName: 'C.upk', skipped: true }, { fileName: 'D.upk', label: 'D' }, { fileName: 'E.upk', label: 'E' }]),
  'Imported 3 maps: A, D and E. Open prepares each on its first open (about half a minute). A: It has no landing. '
  + 'B.upk was not imported: B.upk is not a map. Left out: C.upk.');
assert.equal(severalWords([{ fileName: 'C.upk', skipped: true }]), 'Left out: C.upk.');
// nothing uses it
assert.equal(removeQuestion(gas, { projects: [], placing: [], prefabs: [] }),
  'Take Gas Station (EU_GasStation) out of your imported maps? Its folder is kept aside in the library, and its export stays.');
// a project on it, a project placing pieces of it, two prefabs holding pieces of it
const uses = { projects: [{ id: 'a', name: 'Diner night' }], placing: [{ id: 'b', name: 'Bar with a diner', pieces: 3 }],
               prefabs: [{ id: 'c', name: 'Pumps', pieces: 2 }, { id: 'd', name: 'Counter', pieces: 1 }] };
assert.equal(removeQuestion(gas, uses),
  'Take Gas Station (EU_GasStation) out of your imported maps? Its folder is kept aside in the library, and its export stays. '
  + '1 project on it (Diner night) open only once it is imported again. '
  + '1 project (Bar with a diner) places pieces of it: it still opens and shows them, and its next Build leaves each one out '
  + 'with a message until the map is imported again. '
  + '2 prefabs (Pumps, Counter) hold pieces of it: placed in a map they show them, and the Build leaves them out likewise.');
// many projects placing pieces: three named, then how many more
const many = { placing: ['A', 'B', 'C', 'D', 'E'].map(n => ({ id: n, name: n, pieces: 1 })) };
assert.match(removeQuestion(gas, many), /5 projects \(A, B, C and 2 more\) place pieces of it: they still open and show them, and their next Build/);
// once removed
assert.equal(removedWords(gas, { kept: '<library>/.workshop/deleted/EU_GasStation 2026-12-08 120000', ...uses }),
  'Gas Station is out of your imported maps: its folder is kept in <library>/.workshop/deleted/EU_GasStation 2026-12-08 120000. '
  + '1 project on it open again once it is imported again. '
  + 'The pieces of it that 1 project places (Bar with a diner) are left out of its Builds until it is imported again: it opens '
  + 'and shows them as before. '
  + '2 prefabs (Pumps, Counter) hold pieces of it: placed in a map they show them, and the Build leaves them out until it is imported again.');
assert.equal(removedWords(gas, { kept: 'x' }), 'Gas Station is out of your imported maps: its folder is kept in x.');
console.log('map_import_test: ok');
