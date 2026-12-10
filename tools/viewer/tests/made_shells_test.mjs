// made_shells.js: a made shape's key and address, its box until its mesh loads, its skins' materials and what the scene
// lacks of them, its words, and the loader that asks for its mesh by POST.
import assert from 'node:assert/strict';
import { boundsOf, inChunks, isShellDeck, madeShellShape, MATERIALS_MOST, postedMeshes, shellBox, shellKey, shellUrl,
         shellWords, skinMaterials, skinsWanted, stableJson, waitingWords } from '../web/made_shells.js';

const skin = material => ({ look: { mesh: 'Pkg.Donor', material }, map: { repeat: 256 } });
const shell = {
  skins: [skin('Pkg.Materials.Hull'), skin('Pkg.Materials.Trim')],
  parts: [{ kind: 'sweep', path: { closed: false, points: [[0, 0, 0], [480, 0, 0]] },
            profile: { closed: false, points: [[200, 0], [200, 150, { arc: 0.4142 }], [-200, 150], [-200, 0]] } },
          { kind: 'plate', outline: [[0, 0], [300, 0], [300, 200], [0, 200]], z0: 0, z1: 16, at: [0, 600, 0], turn: [0, 90, 0] }],
};

// the same numbers in another key order are the same key and address
const shuffled = { parts: shell.parts, skins: shell.skins };
assert.equal(shellKey(shell), shellKey(shuffled));
assert.equal(shellUrl(shell), shellUrl(shuffled));
assert.equal(stableJson({ b: 1, a: [2, { d: 3, c: 4 }] }), '{"a":[2,{"c":4,"d":3}],"b":1}');
assert.ok(shellUrl(shell).startsWith('/generated/shell.glb#'));

// the box holds every part: the vault's reach round its path, the plate turned a quarter about z at y 600
const box = shellBox(shell);
assert.ok(box[0] <= -200 && box[1] >= 680 && box[4] <= 0 && box[5] >= 150, box);
assert.ok(box[2] <= 600 - 200 && box[3] >= 600, box);
assert.deepEqual(boundsOf([0, 2, 0, 4, 0, 6]), [1, 2, 3, 1, 2, 3, Math.hypot(1, 2, 3)]);

// skins take the map's material of their path, else the template's first
assert.deepEqual(skinMaterials(shell, { 7: { name: 'pkg.materials.hull' } }, 'fallback'), ['7', 'fallback']);

// what the scene lacks to draw skins in their own materials (a prefab made only of made shapes places no piece of the
// skins' map): each material it has no material of, asked of its look's map, or of the open map for a look naming none,
// a map at a time and each material once
const ufo = (material, map = 'LSmallScout_River') => ({ look: { mesh: 'UFO_SmallScout.Meshes.SSRoof', material, map }, map: { repeat: 330 } });
const hullSkin = ufo('TexLibraryUFO.Materials.UFOIndustrialTileComboScout'), trimSkin = ufo('TexLibraryUFO.Materials.UFOTrim');
const ownSkin = { look: { mesh: 'Pkg.Donor', material: 'Pkg.Materials.Own' }, map: { repeat: 256 } };
const madeOnly = [{ skins: [hullSkin, trimSkin, ownSkin], parts: shell.parts }, { skins: [hullSkin, ufo('TexLibraryUFO.Materials.UFOTRIM')], parts: shell.parts }];
assert.deepEqual(skinsWanted(madeOnly, { m1: { name: 'Blank.Materials.Floor' } }, 'CB2_MP_Blank'), [
  { package: 'LSmallScout_River', names: ['TexLibraryUFO.Materials.UFOIndustrialTileComboScout', 'TexLibraryUFO.Materials.UFOTrim'] },
  { package: 'CB2_MP_Blank', names: ['Pkg.Materials.Own'] }]);
// (one the scene has, by its path in any case, is not asked for; a look with no material or no map anywhere asks nothing)
assert.deepEqual(skinsWanted(madeOnly, { m2: { name: 'texlibraryufo.materials.ufotrim' }, m3: { name: 'Pkg.Materials.Own' } }, 'CB2_MP_Blank'),
                 [{ package: 'LSmallScout_River', names: ['TexLibraryUFO.Materials.UFOIndustrialTileComboScout'] }]);
assert.deepEqual(skinsWanted([{ skins: [ownSkin, { look: { mesh: 'X' } }, null] }, null], {}, null), []);
// once read from the map (library.py materials: its records under its own keys, named by their paths), each skin is
// drawn in its own material and none in the donor's
const read = { 'lib-LSmallScout_River-812': { name: 'TexLibraryUFO.Materials.UFOIndustrialTileComboScout' },
               'lib-LSmallScout_River-907': { name: 'TexLibraryUFO.Materials.UFOTrim' }, m3: { name: 'Pkg.Materials.Own' } };
assert.deepEqual(skinsWanted(madeOnly, read, 'CB2_MP_Blank'), []);
assert.deepEqual(madeShellShape({ mesh: 'donor', materials: ['olive'] }, madeOnly[0], { donor: { name: 'Donor' } }, read).materials,
                 ['lib-LSmallScout_River-812', 'lib-LSmallScout_River-907', 'm3']);
// 65 materials of one map are asked in two requests, the server taking MATERIALS_MOST at once (review finding 22)
const many = Array.from({ length: 65 }, (_, k) => `Pkg.Materials.M${k}`);
const wanted = skinsWanted([{ skins: many.map(m => ufo(m)) }], {}, null);
assert.deepEqual(wanted.map(w => w.names.length), [65]);
assert.deepEqual(inChunks(wanted[0].names, MATERIALS_MOST).map(c => c.length), [64, 1]);
assert.deepEqual(inChunks(wanted[0].names, MATERIALS_MOST).flat(), many);
assert.deepEqual(inChunks([], MATERIALS_MOST), []);

// the shape's record goes into the scene's meshes once, a section a skin, its numbers kept for the POST
const meshes = { donor: { name: 'Donor', sections: [{ slot: 0, count: 2 }] } };
const shape = madeShellShape({ mesh: 'donor', materials: ['m0'] }, shell, meshes, {});
assert.equal(shape.mesh, shellKey(shell));
assert.deepEqual(shape.materials, ['m0', 'm0']);
assert.equal(meshes[shape.mesh].sections.length, 2);
assert.deepEqual(meshes[shape.mesh].post, { shell });
assert.deepEqual(madeShellShape({ mesh: 'donor', materials: ['m0'] }, { skins: [], parts: [] }, meshes, {}), {});

// words: a structure's and a ground's
assert.match(shellWords(shell).state, /2 parts \(plate, sweep\), 2 skins; collision: thin pieces/);
assert.match(shellWords(shell).how, /no floor/);
assert.equal(shellWords({ ...shell, role: 'ground' }).title, 'Made ground shape');
// a see-through skin and openings are said (made shells plan, stage S5)
const field = { ...shell, skins: [shell.skins[0], { ...skin('FX.Shield'), seeThrough: 'field' }],
                parts: [{ ...shell.parts[0], openings: [{ s0: 10, s1: 90, t0: 0, t1: 60 }] }] };
assert.match(shellWords(field).state, /; 1 opening; see-through \(field\)$/);
assert.match(shellWords(field).how, /see and walk through it/);
assert.match(shellWords({ ...shell, skins: [{ ...skin('G'), seeThrough: 'glass' }] }).how, /see through it; it blocks walking/);

// a turn's box holds its reach all round; a loft's holds each section where it stands, scaled and turned
const dome = { skins: shell.skins, parts: [{ kind: 'turn', at: [1000, 0, 0], profile: { closed: false, points: [[300, 0, { arc: 0.414 }], [0, 300]] } }] };
const db = shellBox(dome);
assert.ok(db[0] <= 700 && db[1] >= 1300 && db[2] <= -300 && db[3] >= 300 && db[4] <= 0 && db[5] >= 300, db);
const loft = { skins: shell.skins, parts: [{ kind: 'loft', sections: [
  { at: [0, 0, 0], points: [[104, 0], [104, 80, { arc: 1 }], [-104, 80], [-104, 0]] },
  { at: [400, 0, 0], turn: [0, 90, 0], scale: [2, 1], points: [[104, 0], [104, 80], [-104, 80], [-104, 0]] }] }] };
const lb = shellBox(loft);
// (the second section turned a quarter about z: its across axis along -x, scaled 2: from x 400 - 208 to 400 + 208)
assert.ok(lb[0] <= 192 && lb[1] >= 608 && lb[2] <= -104 && lb[3] >= 104 && lb[5] >= 80 + 104, lb);
// a loft between free sections, whose points stand in the part's frame (review finding 21): the box holds
// made_shell.local_box's (worked out once in Python: x 300 to 400, y 0 to 64, z 0 to 96), and a part placed and turned
// a quarter about z (at y 1000: x -64 to 0, y 1300 to 1400), and is near it (within a tenth of the sections' span)
const free = { kind: 'loft', sections: [{ free: true, points: [[300, 0, 0], [300, 64, 96]] },
                                        { free: true, points: [[400, 0, 0], [400, 64, 96]] }] };
const near = (got, want) => {
  for (let k = 0; k < 6; k++) {
    assert.ok(k % 2 ? got[k] >= want[k] - 1e-6 : got[k] <= want[k] + 1e-6, `${got} holds ${want}`);
    assert.ok(Math.abs(got[k] - want[k]) <= 9.6 + 1e-6, `${got} near ${want}`);
  }
};
near(shellBox({ skins: shell.skins, parts: [free] }), [300, 400, 0, 64, 0, 96]);
near(shellBox({ skins: shell.skins, parts: [{ ...free, at: [0, 1000, 0], turn: [0, 90, 0] }] }), [-64, 0, 1300, 1400, 0, 96]);

// a deck: a structure whose record's flags turn its floor on (made_cursors.is_deck's twin, review finding 8)
const structure = { kind: 'shell', version: 1, shell };
assert.equal(isShellDeck(structure, { floor: true }), true);
assert.equal(isShellDeck({ ...structure, shell: { ...shell, role: 'structure' } }, { floor: true, cover: false }), true);
for (const [generated, flags] of [[structure, null], [structure, { floor: false }], [structure, { cover: true }],
                                  [{ ...structure, shell: { ...shell, role: 'ground' } }, { floor: true }],
                                  [{ ...structure, shell: { ...shell, collision: { mode: 'none' } } }, { floor: true }],
                                  [{ kind: 'fracSlab', version: 1, slab: {} }, { floor: true }], [null, { floor: true }]])
  assert.equal(isShellDeck(generated, flags), false, JSON.stringify([generated?.kind, flags]));

// a made ground shape: a rough surface on a painted skin, filled up to its surface unless it says otherwise
const surface = { kind: 'surface', outline: [[24, 24], [168, 24], [168, 168]], cell: 32, rows: 7, columns: 7,
                  heights: Array.from({ length: 49 }, (_, k) => k % 5 === 0 ? 120 : 10), z0: -8, edge: [[6, 1]],
                  rough: { seed: 1, layers: [{ grain: 32, depth: 3 }] } };
const ground = { role: 'ground', skins: [{ ...skin('Pkg.Materials.Rock'), paint: { level: 'ff59ffff', steep: 'ff1a40ff' } }],
                 parts: [surface] };
assert.match(shellWords(ground).state, /1 part \(surface; 1 rough, 1 skin painted by slope\), 1 skin; collision: filled up to its surface/);
assert.match(shellWords({ ...ground, collision: { mode: 'none' } }).state, /collision: none/);
const groundBox = shellBox(ground);
// (its highest height, its bottom, its edge's reach and its pattern's depth)
assert.ok(groundBox[5] >= 120 + 3 && groundBox[4] <= -8 - 3 && groundBox[0] <= 24 - 24 - 3 && groundBox[1] >= 168 + 24, groundBox);

// the loader: a made shape's address is fetched by POST with its numbers, any other loaded as it was
const asked = [];
globalThis.fetch = async (url, init) => { asked.push([url, init.method, JSON.parse(init.body)]);
  return { ok: true, arrayBuffer: async () => new ArrayBuffer(4) }; };
const geometry = { attributes: { position: { count: 2, getX: i => [0, 10][i], getY: i => [0, 30][i], getZ: i => [0, 20][i] } } };
const loader = { loadAsync: async url => `loaded ${url}`,
                 parseAsync: async () => ({ scene: { traverse: f => f({ geometry }) } }) };
postedMeshes(loader, () => meshes);
assert.equal(await loader.loadAsync('/cache/mesh-1.glb'), 'loaded /cache/mesh-1.glb');
await loader.loadAsync(meshes[shape.mesh].url);
assert.deepEqual(asked, [['/generated/shell.glb', 'POST', { shell }]]);
// (its bounds become its mesh's own: the page's x, z and y are the game's x, y and z)
assert.deepEqual(meshes[shape.mesh].bounds, boundsOf([0, 10, 0, 20, 0, 30]));

// what is waited for is told: at each shape asked for and come, none left when the last has come (a failed one too),
// and a mesh that is no made shape's is not counted
const told = [], gates = [];
globalThis.fetch = async () => { const nth = gates.length; await new Promise(go => gates.push(go)); return { ok: nth !== 1, status: 400, json: async () => ({ error: 'no' }), arrayBuffer: async () => new ArrayBuffer(4) }; };
const watched = { loadAsync: async url => `loaded ${url}`, parseAsync: async () => ({ scene: { traverse: () => {} } }) };
postedMeshes(watched, () => meshes, (left, total) => told.push([left, total]));
await watched.loadAsync('/cache/mesh-1.glb');
assert.deepEqual(told, []);
const both = [watched.loadAsync(meshes[shape.mesh].url), watched.loadAsync(meshes[shape.mesh].url).catch(e => e.message)];
await new Promise(go => setTimeout(go, 0));
assert.deepEqual(told, [[1, 1], [2, 2]]);
gates[0]();
await both[0];
assert.deepEqual(told.at(-1), [1, 2]);
gates[1]();
assert.equal(await both[1], 'no');
assert.deepEqual(told.at(-1), [0, 2]);
// (the next one asked for starts a new count)
const again = watched.loadAsync(meshes[shape.mesh].url);
await new Promise(go => setTimeout(go, 0));
assert.deepEqual(told.at(-1), [1, 1]);
gates[2](); await again;
assert.deepEqual(told.at(-1), [0, 1]);
assert.equal(waitingWords(0, 12, 40), '');
assert.equal(waitingWords(1, 1, 2), 'Waiting for the editor to make a made shape from its numbers · 2 s');
assert.equal(waitingWords(12, 12, 0), 'Waiting for the editor to make 12 made shapes from their numbers · 0 s');
assert.equal(waitingWords(3, 12, 41), 'Waiting for the editor to make 3 of 12 made shapes from their numbers · 41 s · a shape is made once, then kept');

console.log('made shells: keys, boxes, materials, words and the POST loader agree');
