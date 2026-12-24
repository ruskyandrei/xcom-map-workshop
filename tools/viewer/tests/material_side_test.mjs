// The look picker's Materials side's rules (web/material_side.js) and the zone rows' (web/zone_rows.js): the filters,
// the groups, a card's words, the status line, a sample's texture coordinates; which rows a made piece shows, what they
// say the Build does, a choice and a mapping set on a zone, and what a choice never changes (the piece's shape).
// The list's rows are the server's (material_offer.py, tested by test_material_offer.py); no rule here is also on the
// Python side, so no case file is shared.
// Run: node tools/viewer/tests/material_side_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { cardWords, CHIPS, groupsOf, MINE_EMPTY, mineRows, OPEN_UNDER, pointerWords, samplePictureKey, sampleUvs, settingsOf, shownRows,
         statusWords } from '../web/material_side.js';
import { lowered, pieceZones, settable, later, warnOf, withPieceMaterial, withZoneMapping, withZoneMaterial, ZONE_ROWS, zoneHeights, zoneRows } from '../web/zone_rows.js';
import { assetZone, setTrims, setZone, strippedRequest, zoneOf } from '../web/made_materials.js';

const row = (path, kind, more = {}) => ({ path, name: path.split('.').at(-1), kind, tags: ['City'], tiling: 'tiles', repeat: [192, 192],
                                          source: 'URB_Bar', maps: 3, bytes: 2.5e6, twin: null, swatch: null, walls: 4,
                                          status: 'offered', evidence: 'used', notes: [], imported: false, ...more });
const rows = [row('P.Brick_A', 'brick'), row('P.Brick_B', 'brick', { tiling: 'once', tags: ['Farm'] }), row('P.Stone_A', 'stone'),
              row('P.Lamp_Glow', 'effects', { status: 'refused', why: 'it needs no static lighting', code: 'no-static-lighting' })];
const kinds = [{ key: 'brick', words: 'Brick' }, { key: 'stone', words: 'Stone and rock' }, { key: 'effects', words: 'Effects' }];

// -- the filters
assert.deepEqual(CHIPS.map(([k]) => k), ['all', 'game', 'mine']);
assert.ok(MINE_EMPTY.includes('None of your materials yet') && !/untried/i.test(MINE_EMPTY));
const all = { chip: 'all', setting: '', tiles: false, favourites: false, refused: false };
assert.deepEqual(shownRows(rows, [], all).map(r => r.path), ['P.Brick_A', 'P.Brick_B', 'P.Stone_A']);
assert.equal(shownRows(rows, [], { ...all, refused: true }).length, 4);
assert.deepEqual(shownRows(rows, [], { ...all, chip: 'mine' }), []);
assert.deepEqual(shownRows(rows, [], { ...all, tiles: true }).map(r => r.path), ['P.Brick_A', 'P.Stone_A']);
assert.deepEqual(shownRows(rows, [], { ...all, setting: 'Farm' }).map(r => r.path), ['P.Brick_B']);
assert.deepEqual(shownRows(rows, [], { ...all, favourites: true }, p => p === 'P.Stone_A').map(r => r.path), ['P.Stone_A']);
assert.deepEqual(shownRows(rows, ['rock'], all, undefined, { stone: 'Stone and rock' }).map(r => r.path), ['P.Stone_A']);
assert.deepEqual(shownRows(rows, ['brick', 'b'], all).map(r => r.path), ['P.Brick_A', 'P.Brick_B']);
assert.deepEqual(settingsOf(rows), ['City', 'Farm']);

// -- the groups: the project's first, then each kind, then (Show them) those that can't go there
let groups = groupsOf(shownRows(rows, [], { ...all, refused: true }), { kinds, project: new Set(['P.Stone_A']), noun: "a wall's face" });
assert.deepEqual(groups.map(g => [g.key, g.count]), [['project', 1], ['brick', 2], ['refused', 1]]);
assert.equal(groups.at(-1).words, "Can't go on a wall's face");
assert.ok(groups.every(g => g.open && !g.more));
// a long list: each group one row until opened
const many = Array.from({ length: OPEN_UNDER + 2 }, (_, i) => row(`P.Brick_${i}`, 'brick'));
groups = groupsOf(many, { kinds, perRow: 5 });
assert.deepEqual([groups[0].rows.length, groups[0].more, groups[0].open], [5, OPEN_UNDER - 3, false]);
groups = groupsOf(many, { kinds, perRow: 5, open: new Set(['brick']) });
assert.deepEqual([groups[0].rows.length, groups[0].more], [OPEN_UNDER + 2, 0]);
// a kind the server names that the list doesn't know goes under Other
assert.equal(groupsOf([row('P.X', 'newkind')], { kinds }).at(-1).key, 'other-kinds');

// -- the user's materials from pictures (stage L4b): the offer's `mine` rows, given their paths; Mine lists them
// alone, Game the game's alone; the groups put the project's first, then the user's, then the game's kinds, then the
// game's parent materials, then those that can't go there
const mineList = mineRows({ mine: [
  { asset: 'limewash', revision: 3, name: 'Limewash', mine: true, kind: 'plaster', tags: ['Desert'], tiling: 'tiles', repeat: [192, 192], status: 'offered',
    weight: { disk: 9e5, memory: 1.4e6 }, uses: ['wall', 'floor', 'ground', 'slot'] },
  { asset: 'blue-dado', revision: 1, name: 'Blue dado', mine: true, kind: 'paint', tags: [], tiling: 'bands', repeat: [192, 96], status: 'offered', uses: ['wall'] },
  { asset: 'broken', name: 'broken', mine: true, kind: 'other', status: 'refused', why: 'its files are damaged on disk', code: 'material-damaged' }] });
assert.deepEqual(mineList.map(r => r.path), ['asset:limewash', 'asset:blue-dado', 'asset:broken']);
const both = [...rows, row('P.BLDG_Enterable', 'brick', { parent: true }), ...mineList];
assert.deepEqual(shownRows(both, [], { ...all, chip: 'mine' }).map(r => r.path), ['asset:limewash', 'asset:blue-dado']);
assert.ok(shownRows(both, [], { ...all, chip: 'game' }).every(r => !r.mine));
assert.deepEqual(shownRows(both, [], { ...all, tiles: true, chip: 'mine' }).map(r => r.path), ['asset:limewash']);
groups = groupsOf(shownRows(both, [], { ...all, refused: true }), { kinds, project: new Set(['asset:blue-dado']), noun: "a wall's face" });
assert.deepEqual(groups.map(g => [g.key, g.count]), [['project', 1], ['mine', 1], ['brick', 2], ['stone', 1], ['parents', 1], ['refused', 2]]);
assert.equal(groups.find(g => g.key === 'parents').words, "The game's parent materials");
let mw = cardWords(mineList[0], { zoneWords: "face 1's surface" });
assert.equal(mw.line, 'Yours, from pictures · repeat 192');
assert.equal(mw.title, ['Limewash (limewash, revision 3)', 'From: your pictures (limewash, revision 3)', 'Repeat: 192 × 192',
                        'In a map: about 1.4 MB, once however many pieces name it', "Goes on: walls, floors and roofs, ground, models' slots",
                        "Click to put it on face 1's surface"].join('\n'));
assert.match(cardWords(mineList[1]).title, /Repeat: 192 × 96, along and fitted once up/);
assert.match(pointerWords(mineList[0]), /^Limewash · from your pictures/);
assert.equal(cardWords(mineList[2]).disabled, true);
assert.deepEqual(cardWords(row('P.BLDG_Enterable', 'brick', { parent: true })).tags[0][0], 'Parent');

// -- a card's words: its source and repeat, its tags, the tooltip's facts, why one can't be chosen
let w = cardWords(rows[0], { here: 'URB_Bar', zoneWords: "face 1's surface" });
assert.equal(w.line, 'URB_Bar and 2 · repeat 192');
assert.deepEqual(w.tags.map(([t]) => t), ['On game walls', 'Tiles']);
assert.match(w.title, /^Brick_A \(P\.Brick_A\)\nFrom: URB_Bar, and 2 maps more\nRepeat: 192 × 192\nIn a map: nothing more: this map holds it\nClick to put it on face 1's surface$/);
assert.equal(w.disabled, false);
w = cardWords(rows[3]);
assert.equal(w.disabled, true);
assert.equal(w.reason, 'it needs no static lighting');
assert.match(w.title, /Can't be chosen: it needs no static lighting$/);
assert.match(cardWords(rows[0], { here: 'Other' }).title, /In a map: about 2\.5 MB brought into a map that has none of it/);
assert.match(cardWords(row('P.Q', 'brick', { repeat: null, tiling: 'once' })).title, /Repeat: not known/);
assert.match(cardWords(row('P.Q', 'brick', { notes: ['break'], twin: 'P.Q_Dmg' })).title, /Broken: its own damaged look \(Q_Dmg\)/);
assert.match(pointerWords(rows[0], 'URB_Bar'), /^Brick_A · from URB_Bar, and 2 maps more · repeat 192 × 192/);
assert.equal(pointerWords(rows[3]), "Lamp_Glow: can't go here (it needs no static lighting)");
for (const r of rows) assert.ok(!/untried/i.test(JSON.stringify(cardWords(r))));

// -- the status line
assert.equal(statusWords({ offered: 2958, refused: 37, on: 'wall', shown: 2958, drawn: { done: 140, of: 2958 }, does: 'A material sets the face' }),
             "2,958 materials can go on a wall's face (37 can't) · by kind, the project's first · Drawing pictures: 140 of 2,958 · A material sets the face");
assert.equal(statusWords({ offered: 10, refused: 0, on: 'ground', shown: 3, words: true }), '10 materials can go on ground · 3 shown · by kind, the project\'s first');
assert.match(statusWords({ offered: 1, refused: 2, on: 'floor', shown: 1, refusedShown: true }), /\(2 can't: listed last\)/);

// -- the samples: a key a use, a path and a size; tiles at their repeat, anything else once a face
const key = samplePictureKey('wall', 'P.Brick_A', [512, 384]);
assert.match(key, /^[0-9a-f]{16}$/);
assert.notEqual(key, samplePictureKey('floor', 'P.Brick_A', [512, 384]));
assert.notEqual(key, samplePictureKey('wall', 'P.Brick_B', [512, 384]));
assert.equal(samplePictureKey('floor', 'P.X', [1, 1]), samplePictureKey('ground', 'P.X', [1, 1]));     // (both a patch)
const box = [-192, 192, -128, 128, -8, 8];
// a front face's corners (normal +z), and a top's (normal +y)
const front = sampleUvs(new Float32Array([-192, 128, 8, 192, -128, 8]), new Float32Array([0, 0, 1, 0, 0, 1]), [192, 128], box);
assert.deepEqual([...front], [-1, -1, 1, 1]);
const once = sampleUvs(new Float32Array([-192, 128, 8, 192, -128, 8]), new Float32Array([0, 0, 1, 0, 0, 1]), null, box);
assert.deepEqual([...once], [0, 0, 1, 1]);
const top = sampleUvs(new Float32Array([-192, 128, -8, 192, 128, 8]), new Float32Array([0, 1, 0, 0, 1, 0]), null, box);
assert.deepEqual([...top], [0, 0, 1, 1]);

// -- the zone rows: a wall's in 6A's order, a band and the top and trims only where its look draws them, each face's
// Trims line always (stage M3b), the wall's one trim zone under Body
assert.deepEqual(ZONE_ROWS.fracWall.map(r => r.zone), ['A.surface', 'A.band', 'A.trim', 'B.surface', 'B.band', 'B.trim', 'trim', 'inside']);
assert.deepEqual(ZONE_ROWS.fracWall.filter(r => r.fold).map(r => r.zone), ['trim', 'inside']);
assert.deepEqual(ZONE_ROWS.fracSlab.map(r => r.label), ['Top and edges', 'Underside', 'Inside: what a break shows']);
assert.deepEqual(ZONE_ROWS.ground.map(r => r.label), ['Top and sides']);
assert.equal(settable('fracWall', 'A.band'), true);
assert.equal(settable('fracWall', 'trim'), true);
assert.equal(settable('fracWall', 'inside'), true);
assert.equal(later('fracWall', 'inside'), false);
assert.equal(settable('fracSlab', 'inside'), false);
assert.equal(later('fracSlab', 'inside'), true);
assert.equal(settable('fracSlab', 'underside'), true);
const wallLook = { mesh: 'Kit.Meshes.Wall_FRACTURED', measure: 1 };
const wall = () => ({ kind: 'fracWall', version: 5, wall: { free: 1, x0: 0, x1: 384, y0: -8, y1: 8, z0: -16, z1: 384, tall: 'repeat', openings: [], seed: 2, look: wallLook } });
const zones = { 'A.surface': [0, 1], 'A.band': [0], 'A.trim': [3], 'B.surface': [2], 'B.band': [], 'B.trim': [3], trim: [3], inside: [4] };
let shown = zoneRows('fracWall', wall(), zones);
assert.deepEqual(shown.map(r => [r.zone, r.state]), [['A.surface', 'look'], ['A.band', 'look'], ['A.trim', 'look'], ['B.surface', 'look'],
                                                     ['B.trim', 'look'], ['trim', 'look'], ['inside', 'look']]);
// (a Trims line says what the face's trims are: its look's, none, another look's side)
assert.deepEqual(shown.filter(r => r.zone.endsWith('.trim')).map(r => [r.trims, r.shape]), [['look', null], ['look', null]]);
const noneTrims = setTrims(wall(), 'A', 'none').generated, otherTrims = setTrims(wall(), 'B', { look: { mesh: 'Other.Meshes.Wall_FRACTURED', measure: 1 }, side: 'A' }).generated;
assert.deepEqual(zoneRows('fracWall', noneTrims, { ...zones, 'A.trim': [] }).filter(r => r.zone === 'A.trim').map(r => [r.trims, r.shape]), [['none', null]]);
assert.deepEqual(zoneRows('fracWall', otherTrims, zones).filter(r => r.zone === 'B.trim').map(r => [r.trims, r.shape.side]), [['other', 'A']]);
assert.equal(shown.find(r => r.zone === 'inside').later, false);
assert.equal(shown.find(r => r.zone === 'inside').settable, true);
assert.equal(shown.find(r => r.zone === 'inside').laterTitle, undefined);
// the zones not known yet: a band shows only when named
shown = zoneRows('fracWall', wall(), null);
assert.deepEqual(shown.map(r => r.zone), ['A.surface', 'A.trim', 'B.surface', 'B.trim', 'trim']);
// a face naming its surface: its band takes it too, and says so
const named = withZoneMaterial(wall(), 'A.surface', 'P.Brick_A').generated;
assert.deepEqual(zoneOf(named, 'A.surface'), { material: { game: 'P.Brick_A' } });
const answer = { rows: [{ zone: 'A.surface', status: 'named', slots: [0, 1], mapping: 'material' }], slotMapping: [{ face: 'A', slots: [0, 1], surface: { mode: 'size', u: 192, v: 192, world: true } }] };
shown = zoneRows('fracWall', named, zones, answer);
const band = shown.find(r => r.zone === 'A.band');
assert.deepEqual([band.state, band.via, band.path], ['via', 'A.surface', 'P.Brick_A']);
assert.equal(shown[0].warn, null);
// a refused one: the row repeats the compiler's words
const refusedAnswer = { rows: [{ zone: 'A.surface', status: 'refused', code: 'material-refused', words: 'it needs no static lighting', slots: [0, 1] }] };
assert.match(zoneRows('fracWall', named, zones, refusedAnswer)[0].warn, /^Not built: not offered on this kind of piece \(it needs no static lighting\)/);
// a material made from pictures (stage L4a): the row names it by its asset, the server's row giving its name
const mine = setZone(wall(), 'A.band', assetZone('blue-dado', 2)).generated;
const mineRow = zoneRows('fracWall', mine, zones, { rows: [{ zone: 'A.band', status: 'named', slots: [0], label: 'Blue dado' }] })
  .find(r => r.zone === 'A.band');
assert.deepEqual([mineRow.state, mineRow.path, mineRow.asset, mineRow.row.label], ['named', null, { asset: 'blue-dado', revision: 2 }, 'Blue dado']);
assert.equal(shown.find(r => r.zone === 'A.band').asset, null);
assert.equal(mineRow.newer, null);
// a newer revision the library holds (the lowering's slots say it): the row offers it, the record unchanged
const newerRow = zoneRows('fracWall', mine, zones, { rows: [{ zone: 'A.band', status: 'named', slots: [0] }],
                                                    slots: [{ slot: 0, asset: 'blue-dado', revision: 4, digest: 'x' }] }).find(r => r.zone === 'A.band');
assert.deepEqual([newerRow.newer, newerRow.asset.revision], [4, 2]);
// choosing one of the user's materials names {asset, revision}, without the mapping a game material had
const mapped = withZoneMapping(withZoneMaterial(wall(), 'A.surface', 'P.Brick_A').generated, 'A.surface', { mode: 'size', modeV: 'fit', u: 192, v: 1 }).generated;
assert.ok(zoneOf(mapped, 'A.surface').mapping);
assert.deepEqual(zoneOf(withZoneMaterial(mapped, 'A.surface', { asset: 'limewash', revision: 3 }).generated, 'A.surface'),
                 { material: { asset: 'limewash', revision: 3 } });
assert.match(warnOf({ zone: 'trim', status: 'named', shared: ['A.surface'] }), /^Also drawn on face 1's surface/);
assert.equal(warnOf(null), null);
// the default mapping the Build gives a named zone
assert.deepEqual(lowered('fracWall', 'A.surface', answer), { mode: 'size', u: 192, v: 192, world: true });
assert.equal(lowered('fracWall', 'B.surface', answer), null);
// a face zone's heights, the Build's (the answer's zoneHeights): where its texture handles stand (KB-142)
const heighted = { ...answer, zoneHeights: [{ face: 'A', slots: [0, 1], heights: [12, 192] }] };
assert.deepEqual(zoneHeights('fracWall', 'A.surface', heighted), [12, 192]);
assert.equal(zoneHeights('fracWall', 'B.surface', heighted), null);
assert.equal(zoneHeights('fracWall', 'trim', heighted), null);
assert.equal(zoneHeights('fracSlab', 'top', heighted), null);
assert.deepEqual(lowered('fracSlab', 'top', { rows: [{ zone: 'top', status: 'named', mapping: 'material' }], surfaces: { top: { mode: 'size', u: 1, v: 1 } } }), { mode: 'size', u: 1, v: 1 });
// a mapping goes with a named zone only, a trim's none; Reset (null) gives the look's own back
assert.equal(withZoneMapping(wall(), 'A.surface', { mode: 'fit' }).problem.code, 'zone-unnamed');
const along = { mode: 'size', modeV: 'fit', u: 192, v: 1 };
const fitted = withZoneMapping(named, 'A.surface', along).generated;
assert.deepEqual(zoneOf(fitted, 'A.surface').mapping, along);
assert.deepEqual(zoneOf(withZoneMaterial(fitted, 'A.surface', 'P.Stone_A').generated, 'A.surface').mapping, along);
assert.equal(zoneOf(withZoneMapping(fitted, 'A.surface', null).generated, 'A.surface').mapping, undefined);
const trimmed = withZoneMaterial(wall(), 'trim', 'P.Brick_A').generated;
assert.equal(withZoneMapping(trimmed, 'trim', along).problem.code, 'zone-mapping');
const insideNamed = withZoneMaterial(wall(), 'inside', 'P.Brick_A').generated;
assert.equal(zoneOf(insideNamed, 'inside').material.game, 'P.Brick_A');
assert.match(withZoneMapping(insideNamed, 'inside', along).problem.words, /break shows/);
assert.equal(withZoneMaterial(named, 'A.surface', null).generated.wall.sides, undefined);
// a material never changes a piece's shape: with every zone named and mapped, the request without its materials is the
// one it was
let every = wall();
for (const z of ['A.surface', 'A.band', 'B.surface', 'B.band', 'trim']) every = withZoneMaterial(every, z, 'P.Brick_A').generated;
every = withZoneMapping(every, 'A.band', along).generated;
assert.deepEqual(zoneOf(every, 'A.band').mapping, along);
assert.deepEqual(strippedRequest(every), wall());
const slab = { kind: 'fracSlab', version: 4, slab: { free: 1, x0: 0, x1: 192, y0: 0, y1: 192, z0: -2, z1: 2, holes: [], seed: 1, look: 'floor' } };
let slabNamed = withZoneMaterial(slab, 'top', 'P.Stone_A').generated;
slabNamed = withZoneMaterial(slabNamed, 'underside', 'P.Brick_A').generated;
assert.deepEqual(strippedRequest(slabNamed), slab);
// Direct application is safe to preview without editing the caller's numbers. Older tile-sized
// pieces gain explicit dimensions, while free pieces keep their exact shape and base look.
const sand = { asset: 'sand', revision: 2 };
for (const { request, key, zone, z } of JSON.parse(readFileSync(new URL('./material_apply_cases.json', import.meta.url)))) {
  const { generated } = withPieceMaterial(request, zone, sand);
  const n = generated[key];
  assert.deepEqual([n.z0, n.z1], z);
  assert.equal(n.plain, undefined);
  assert.deepEqual(n.look, request[key].look);
  if (key === 'wall') assert.deepEqual([n.y0, n.y1], [-8, 8]);
  for (const part of zone === 'both' ? ['A.surface', 'B.surface'] : [zone])
    assert.deepEqual(zoneOf(generated, part).material, sand);
}
const bare = { kind: 'fracWall', version: 4, wall: { x0: 0, x1: 192, seed: 4, openings: [] }, posts: false };
const twoFaces = withPieceMaterial(bare, 'both', sand).generated;
assert.equal(twoFaces.version, 5);
assert.equal(twoFaces.wall.plain, undefined);
assert.equal(twoFaces.posts, false);
assert.equal(bare.wall.sides, undefined);
for (const face of ['A.surface', 'B.surface']) assert.deepEqual(zoneOf(twoFaces, face).material, sand);
const single = withPieceMaterial(twoFaces, 'B.surface', 'P.Brick_A').generated;
assert.deepEqual(zoneOf(single, 'A.surface').material, sand);
assert.equal(zoneOf(single, 'B.surface').material.game, 'P.Brick_A');
assert.deepEqual(strippedRequest(withPieceMaterial(mine, 'both', sand).generated), wall());
assert.deepEqual(zoneOf(withPieceMaterial(mine, 'both', sand).generated, 'A.band'), zoneOf(mine, 'A.band'));
for (const look of ['floor', 'roof']) {
  const original = { ...slab, slab: { ...slab.slab, look, x1: 111.11, z1: 1.234 } };
  const plain = { ...original, slab: { ...original.slab, plain: true } };
  assert.deepEqual(strippedRequest(withPieceMaterial(plain, 'top', sand).generated), original);
  assert.equal(plain.slab.plain, true);
}
const ground = { kind: 'ground', version: 3, ground: { shape: 'block', x0: 0, y0: 0, x1: 96, y1: 96, height: 64 } };
const block = withPieceMaterial(ground, 'top', 'P.Sand').generated;
assert.equal(block.ground.plain, undefined);
assert.equal(block.version, 5);
assert.equal(block.ground.z1 - block.ground.z0, 64);
assert.equal(zoneOf(block, 'top').material.game, 'P.Sand');
assert.equal(withPieceMaterial(ground, 'both', sand).problem.code, 'zone-unknown');
// a look id's zones: its kind's table (every slab and ground look id shares one)
assert.ok(pieceZones('fracSlab', slab.slab, null)?.top?.length);
assert.equal(pieceZones('fracWall', wall().wall, null), null);      // (a donor look not read yet)
console.log('material_side_test: ok');
