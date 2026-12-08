// The import step's "Found beside it" (web/map_import.js foundRows), from reads shaped as the server gives them
// (tools/viewer/map_import.py read): a map pack's converted map, a build, a map with nothing beside it, and the things
// found missing or kept beside.
// Run: node tools/viewer/tests/map_import_test.mjs
import assert from 'node:assert/strict';
import { foundRows } from '../web/map_import.js';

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
console.log('map_import_test: ok');
