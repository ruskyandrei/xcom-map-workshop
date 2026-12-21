// The words of the user's assets (web/asset_words.js): a card's lines, the Assets side's cards and chips, an import's
// found rows and refusal, a picture's stored size and costs, and the weight box in words (forecast, measured, warning).
// Run: node tools/viewer/tests/asset_words_test.mjs
import assert from 'node:assert/strict';
import { diskSummary } from '../web/weight_box.js';
import { assetRows, boxWords, cardLines, change, collisionRow, chipCounts, deletedWhen, dxtBytes, emptyWords, foundNote, foundRows, mb, pictureSizes, placeWords,
         refusalWords, remedyWords, shownAssets, storedSide, textureLine, weightWords } from '../web/asset_words.js';

// ---- figures
assert.equal(mb(1.6 * (1 << 20)), '1.6 MB');
assert.equal(mb(0.04 * (1 << 20)), '0.04 MB');
assert.equal(mb(0), '0.0 MB');
assert.equal(change(-0.5 * (1 << 20)), '−0.5 MB');
assert.equal(change(1.8 * (1 << 20)), '+1.8 MB');
assert.deepEqual(weightWords({ disk: 1.6 * (1 << 20), memory: 2.2 * (1 << 20) }), { disk: '1.6 MB', memory: 'about 2.2 MB in game' });

// ---- a card
const facts = { box: [0, 0, 0, 240, 125, 173], triangles: 21020, slots: 1 };
assert.deepEqual(cardLines({ state: 'ok', facts }), ['Model · 2.5 × 1.3 tiles, 0.9 storeys', '21,020 triangles · 1 material']);
assert.match(cardLines({ state: 'newer' })[0], /newer editor/);
assert.equal(deletedWhen('20261216'), 'Deleted on 16 Dec');

// ---- the cards and chips
const models = [{ id: 'stall', name: 'Market stall', tags: ['Market'], savedAt: '2026-12-17', favourite: true },
                { id: 'crane', name: 'Harbour crane', tags: [], savedAt: '2026-12-18' }];
const deleted = [{ id: 'old', name: 'Old crate', entry: '20261216-101010 old', when: '20261216' }];
const root = (generated, surfacePaint, deleted = false) => ({ userData: { deleted, source: { added: { generated, surfacePaint } } } });
const stall = { kind: 'model', model: { asset: 'stall' } };
const lime = { material: { asset: 'lime', revision: 1 } };
const wall = { kind: 'fracWall', version: 5, wall: { free: 1, sides: { A: { surface: lime }, B: { surface: lime } }, cap: 42 } };
const paint = { surfaces: [{ palette: { layers: [{ source: lime.material }, { source: lime.material }] } }] };
const roots = [root(stall), root(stall), root(stall, null, true), root(wall, paint), root(wall, paint, true),
               root({ kind: 'ground' }, paint), { userData: { source: {} } }];
const placed = assetRows(models, [], [], null, roots);
assert.deepEqual(shownAssets(placed, deleted).map(a => a.id), ['crane', 'stall']);
assert.deepEqual(shownAssets(placed, deleted, { order: 'name' }).map(a => a.id), ['crane', 'stall']);
assert.deepEqual(shownAssets(placed, deleted, { words: 'market' }).map(a => a.id), ['stall']);
assert.deepEqual(shownAssets(placed, deleted, { chip: 'favourites' }).map(a => a.id), ['stall']);
assert.deepEqual(shownAssets(placed, deleted, { chip: 'here' }).map(a => a.id), ['stall']);
assert.deepEqual(shownAssets(placed, deleted, { chip: 'deleted' }).map(a => [a.id, a.deleted]), [['old', true]]);
assert.deepEqual(shownAssets(placed, deleted, { chip: 'materials' }), []);
assert.deepEqual(chipCounts(placed, deleted), { all: 2, models: 2, materials: 0, looks: 0, favourites: 1, here: 1, deleted: 1 });
assert.match(emptyWords('materials'), /drop the pictures/);
assert.doesNotMatch(emptyWords('materials'), /untried/i);
// (materials made from pictures: their own chip, in All, Favourites and In this map, marked as materials)
const materials = [{ id: 'lime', name: 'Limewash', tags: ['Desert'], savedAt: '2026-12-19', favourite: true, state: 'ok',
                     facts: { pictures: ['colour', 'normal'], repeat: [192, 192], mapping: 'tile', surface: 'plaster', sizes: { colour: [512, 512] } } }];
const painted = assetRows(models, materials, [], null, roots);
assert.deepEqual(shownAssets(painted, deleted, { chip: 'materials' }).map(a => [a.id, a.kind]), [['lime', 'material']]);
assert.deepEqual(shownAssets(painted, deleted).map(a => a.id), ['lime', 'crane', 'stall']);
assert.deepEqual(shownAssets(painted, deleted, { chip: 'models' }).map(a => a.id), ['crane', 'stall']);
assert.deepEqual(shownAssets(painted, deleted, { chip: 'here' }).map(a => a.id), ['lime', 'stall']);
assert.deepEqual(chipCounts(painted, deleted), { all: 3, models: 2, materials: 1, looks: 0, favourites: 2, here: 2, deleted: 1 });
assert.deepEqual(cardLines({ ...materials[0], kind: 'material' }), ['Material · repeat 2 tiles', '2 pictures · 512 colour · plaster']);
// (saved looks, stage M6: their chip, their cards' lines and the chips of one kind keeping to it)
const looks = [{ id: 'brick', name: 'Brick wall', state: 'ok', savedAt: '2026-12-19T12:00:00Z', favourite: true, base: { name: 'Bar Int Wall B' },
                 materials: [{ zone: 'A.surface', asset: 'lime', state: 'held' }] }];
const listed = assetRows(models, materials, looks, null, roots);
assert.deepEqual(shownAssets(listed, deleted, { chip: 'looks' }).map(a => [a.id, a.kind]), [['brick', 'look']]);
assert.deepEqual(shownAssets(listed, deleted, { chip: 'materials' }).map(a => a.id), ['lime']);
assert.deepEqual(shownAssets(listed, deleted, { chip: 'favourites' }).map(a => a.id), ['brick', 'lime', 'stall']);
assert.deepEqual(chipCounts(listed, deleted), { all: 4, models: 2, materials: 1, looks: 1, favourites: 3, here: 2, deleted: 1 });
// Model, material and look ids are independent. Two faces and repeated layers count the wall once.
const choices = { sides: wall.wall.sides, cap: 17, free: 1 };
const saved = [{ id: 'stall', state: 'ok', choices }, { id: 'other', state: 'ok', choices: { ...choices, plain: true } },
               { id: 'newer', state: 'newer', choices }];
const mixed = assetRows(models, [...materials, { id: 'stall' }], saved, ['cap'], [...roots, root({ ...wall, version: 3 })]);
assert.deepEqual(mixed.rows.map(mixed.here), [2, 0, 3, 0, 1, 0, 0]);
assert.equal(chipCounts(mixed, deleted).here, 3);
assert.deepEqual(shownAssets(mixed, deleted, { chip: 'here' }).map(a => a.kind), ['material', 'model', 'look']);
assert.ok(mixed.rows.every(row => !Object.hasOwn(row, 'here')));
assert.equal(models[0].kind, undefined);
assert.equal(materials[0].kind, undefined);
assert.deepEqual(cardLines({ ...looks[0], kind: 'look' }), ['Look · on Bar Int Wall B', '1 material']);
assert.match(emptyWords('looks'), /Save as look/);
assert.deepEqual(cardLines({ ...materials[0], kind: 'material', facts: { ...materials[0].facts, repeat: [96, 288], mapping: 'along' } })[0],
                 'Material · repeat 1 × 3 tiles, along');
assert.match(emptyWords('all', false), /Import…/);
// (the line under the chips: each chip its own, a model's words only where models are shown)
assert.match(placeWords('models'), /Add panel's Models/);
assert.match(placeWords('materials'), /^A material/);
assert.match(placeWords('looks'), /^A look/);
assert.doesNotMatch(placeWords('materials') + placeWords('looks'), /\.glb|Add panel/);
assert.equal(new Set(['all', 'models', 'materials', 'looks', 'deleted'].map(placeWords)).size, 5);

// ---- pictures
assert.equal(storedSide(2048, 1024), 1024);
assert.equal(storedSide(1000, 512), 512);
assert.equal(storedSide(300, 1024), 256);
assert.equal(storedSide(10, 1024), 64);
assert.equal(dxtBytes(4), 8 * 3);       // 4, 2 and 1 each a block
assert.equal(dxtBytes(1024), 699064);   // (0.67 MB: the mock's 0.70 rounds a megabyte of a million)
assert.deepEqual(pictureSizes({ side: 1024 }).map(s => [s.side, s.on]), [[256, false], [512, false], [1024, true]]);
assert.deepEqual(pictureSizes({ side: 64 }).map(s => s.side), [64]);
assert.equal(textureLine({ pictures: [{ name: 'base', role: 'baseColor', width: 2048, height: 2048 }] }), 'base 2048 × 2048');
assert.match(textureLine({ pictures: [] }), /plain/);

// ---- an import's check
const check = { ok: true, fileName: 'market_stall.glb', bytes: 4.2 * (1 << 20), found: {
  facts: { box: [0, 0, 0, 240, 125, 173], tiles: [2.5, 1.3], storeys: 0.9, triangles: 21020, parts: 3 }, metres: [3.75, 2.7, 1.95],
  slots: [{ name: 'Stall', pictures: [{ role: 'baseColor', name: 'colour', width: 2048, height: 2048 }, { role: 'normal', name: 'n', width: 1024, height: 1024 }] }],
  collision: { mode: 'hulls', parts: 3 }, light: { density: 0.2 }, notes: [{ code: 'zero-area', message: '2 triangles of no area left out' }],
  limits: { triangles: { limit: 250000 } } }, weight: { assets: [{ disk: 1.6 * (1 << 20), memory: 2.2 * (1 << 20) }] } };
const rows = foundRows(check);
assert.deepEqual(rows.map(r => r.what), ['Size', 'Triangles', 'Materials', 'Collision', 'Light', 'Left out']);
// the collision as the Build makes it: filled boxes with their cell, a leak said, a mode that made none
assert.match(collisionRow({ mode: 'boxes', cell: 24, pieces: 13, boxes: 13, notes: [] }).words, /^13 boxes filled in cells of 24 units: check it/);
const leaky = collisionRow({ mode: 'boxes', cell: 48, pieces: 2, boxes: 2, notes: [{ code: 'collision-leak', words: 'a box reaches 20 units past its drawing' }] });
assert.equal(leaky.mark, 'warn'); assert.match(leaky.words, /reaches 20 units past/);
assert.match(collisionRow({ mode: 'given', pieces: 3 }).words, /3 shapes from the file's collision helpers/);
assert.equal(collisionRow({ mode: 'hulls', error: { code: 'collision-limit', message: 'more than 8000 boxes' } }).mark, 'warn');
assert.equal(collisionRow({ mode: 'none', pieces: 0 }).words, 'None: units walk through it');
assert.equal(rows[0].words, '2.5 × 1.3 tiles, 0.9 storeys (3.8 × 2 × 2.7 m, read as metres)');
assert.equal(rows[2].mark, 'warn');      // (its colour picture is stored at 1024)
assert.match(rows[2].words, /1 slot, “Stall”: colour, normal pictures/);
assert.equal(rows.at(-1).mark, 'none');
assert.match(foundNote(check), /colour picture is 2048 × 2048; it is kept, and stored for the game at 1024 × 1024/);
assert.match(foundNote(check), /1\.6 MB on disk and about 2\.2 MB of memory/);
const refused = { ok: false, fileName: 'vendor.glb', bytes: 1000, refused: { code: 'skin', message: 'node 1 "Vendor_Body": its mesh is skinned',
  where: 'node 1 "Vendor_Body"', remedy: 'Apply the Armature modifier.' } };
assert.deepEqual(foundRows(refused).map(r => [r.mark, r.what]), [['bad', 'Skin'], ['ok', 'File']]);
assert.deepEqual(refusalWords(refused.refused), { reason: 'Not imported: node 1 "Vendor_Body": its mesh is skinned.', remedy: 'Apply the Armature modifier.' });

// Actual folder size and the last measured combination of all three choices.
const quick = { quick: true, compact: false, paint256: false };
const full = { quick: false, compact: true, paint256: true };
const pkg = { quick: false, revision: 9, packageOptions: { compact: true, paint256: true },
  mainBytes: 23000000, packageCount: 3, packageBytes: 30000000, metadataBytes: 2000000, folderBytes: 32000000,
  previousSizes: [{ ...quick, folderBytes: 23000000, packageBytes: 22000000, revision: 8 }] };
assert.equal(diskSummary(null, quick), null);
assert.equal(diskSummary(pkg).total, '32.00 MB');
assert.equal(diskSummary(pkg).installed, '30.00 MB');
assert.match(diskSummary(pkg).detail, /Map 23.00 MB.*Other packages 7.00 MB.*Build records 2.00 MB/);
assert.equal(diskSummary(pkg, quick).total, '23.00 MB');
assert.match(diskSummary(pkg, quick).detail, /Revision 8.*Quick.*Standard.*512 px paint/);
assert.match(diskSummary(pkg, full).label, /with these settings/);
for (const field of Object.keys(full)) assert.match(diskSummary(pkg, { ...full, [field]: !full[field] }).label, /different settings/);

// ---- the weight box
const M = 1 << 20;
const forecast = { state: 'forecast', disk: 6.4 * M, memory: 9.1 * M, limit: 64 * M, parts: { texture: 5 * M, mesh: 4.1 * M, light: 0, material: 0 },
  light: { known: 0, left: 4 }, missing: [], warn: null,
  assets: [{ id: 'stall', name: 'Market stall', placements: 3, sizes: 2, meshes: 2, disk: 2.8 * M, memory: 3.8 * M, bytes: {} },
           { id: 'dish', name: 'Radar dish', placements: 1, sizes: 1, meshes: 1, disk: 1.3 * M, memory: 1.8 * M, bytes: {} },
           { id: 'barrier', placements: 12, sizes: 1, meshes: 1, disk: 0.2 * M, memory: 0.3 * M, bytes: {} },
           { id: 'crate', placements: 1, sizes: 1, meshes: 1, disk: 0.1 * M, memory: 0.2 * M, bytes: {} }] };
const words = boxWords(forecast, { names: { barrier: 'Jersey barrier' }, top: 3 });
assert.equal(words.sub, '4 assets');
assert.equal(words.tag, 'a forecast');
assert.deepEqual(words.figures.map(f => f.big), ['6.4 MB', 'about 9.1 MB']);
assert.deepEqual(words.rows.map(r => [r.name, r.placed]), [['Market stall', '×3, 2 sizes'], ['Radar dish', '×1'], ['Jersey barrier', '×12']]);
assert.equal(words.more, 1);
assert.match(words.note, /light of 4 placements/);
assert.equal(words.warn, null);
const measured = { state: 'measured', disk: 6.4 * M, memory: 9.1 * M, limit: 64 * M, quick: false, map: { disk: 55.8 * M },
  since: { disk: 1.8 * M, memory: 2 * M }, parts: { texture: 5 * M, mesh: 4.1 * M, light: 0, material: 0 }, assets: forecast.assets, warn: null };
const said = boxWords(measured);
assert.equal(said.tag, '+1.8 MB since the last build');
assert.equal(said.sub, 'measured in the built map');
assert.deepEqual(said.bar.map(b => [b.kind, b.size]), [['texture', '5.0 MB'], ['mesh', '4.1 MB']]);
assert.equal(boxWords({ ...measured, since: null }).tag, '');
assert.equal(said.figures[0].small, 'of the map\'s 55.8 MB on disk');
assert.equal(said.rows[0].meshes, '2 · two sizes');
assert.match(said.note, /standard settings/);
const kinds = boxWords({ ...measured, assets: [{ ...forecast.assets[0], kind: 'model' },
  { ...forecast.assets[0], kind: 'material', zones: 2 }, { ...forecast.assets[0], kind: 'material', paint: true }] });
assert.deepEqual(kinds.rows.map(r => [r.kind, r.placed]), [['model', '3'], ['material', '2 zones'], [null, '–']]);
assert.equal(said.more, 0);
const heavy = { ...measured, memory: 70 * M, warn: { id: 'crane', memory: 24 * M, remedy: { what: 'light', saves: 7 * M, density: 0.1 } },
  assets: [{ id: 'crane', name: 'Harbour crane', placements: 4, sizes: 1, meshes: 1, disk: 9 * M, memory: 24 * M, bytes: { light: 15 * M, texture: 6 * M, mesh: 3 * M } }] };
const warned = boxWords(heavy);
assert.equal(warned.figures[1].hot, true);
assert.equal(warned.warn.name, 'Harbour crane');
assert.match(warned.warn.words, /Heaviest: Harbour crane, about 24\.0 MB, most of it light\. Its light at density 0\.1 saves about 7\.0 MB\./);
assert.match(warned.warn.words, /64 MB/);
assert.equal(remedyWords({ what: 'sizes', sizes: 3, saves: M }), 'Placed at one size, not 3, it saves about 1.0 MB.');
assert.equal(boxWords(null), null);
console.log('asset_words: ok');
