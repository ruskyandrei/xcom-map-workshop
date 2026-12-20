// The preview uses the donor shader with new samplers, or the page shader with generated maps.
import assert from 'node:assert/strict';
import { createPaintMaterials, invalidatePaintMaterial, paintSources } from '../web/paint_materials.js';
import { paintedMesh } from '../web/made_shells.js';

const program = names => ({
  outputs: { diffuse: {} },
  textures: Object.fromEntries(names.map(name => [name, { parameter: name, texture: 'old:' + name }]))
});
const donor = { name: 'forest', program: program(['Grass', 'Dirt', 'Leaves', 'Dirt_Normal', 'Leaves_Normal']) };
const data = { materials: { forest: donor }, textures: {} }, source = { materials: ['forest'] }, shape = { x1: 240 };
const materialCache = new Map(), loaded = [];
let pics = 0, renders = 0, dropped = 0;
const { prepare, release } = createPaintMaterials({
  materialCache, scene: () => data, materialKey: (o, id) => [id + ':null', null],
  track: (cache, key, start) => { if (!cache.has(key)) cache.set(key, start()); },
  material: async id => {
    loaded.push(id);
    return { dispose() { ++dropped; } };
  },
  picture: async id => ({
    id, textures: { ['d' + ++pics]: { role: 'Diffuse' }, ['n' + pics]: { role: 'Normal' } }
  }),
  bake: async ground => {
    ++renders;
    assert.equal(ground.x1, 240);
    const url = 'data:image/png;base64,AA==';
    return {
      base: { record: { render: { opacitySource: 'packed-alpha' } },
              program: program(['Diffuse', 'Normal', 'Spc_Ems_Mpc_Opc']) },
      pages: [1, 2].map(slot => ({ slot, diffuse: url, normal: url, packed: url }))
    };
  }
});
const ref = { asset: 'sand', revision: 2 };
const layers = [{ slot: 'Dirt', source: ref }, { slot: 'Grass', source: ref }, { slot: 'Leaves' }];
const paint = mode => ({ surfaces: [{ palette: { mode, layers } }] });
assert.deepEqual(paintSources({ surfacePaint: paint('tiled') }), [ref, ref]);
assert.deepEqual(await prepare(source, shape, null), ['forest']);
assert.deepEqual(await prepare(source, shape, paint('native')), ['forest']);
const slots = await prepare(source, shape, paint('tiled'));
assert.equal(slots.length, 2);
assert.equal(slots[0], 'forest');
const samplers = data.materials[slots[1]].program.textures;
assert.equal(samplers.Dirt.texture, 'd1');
assert.equal(samplers.Dirt_Normal.texture, 'n1');
assert.equal(samplers.Dirt_Normal.srgb, false);
assert.equal(samplers.Grass.texture, 'd1');
assert.equal(samplers.Leaves.texture, 'old:Leaves');
assert.equal(donor.program.textures.Dirt.texture, 'old:Dirt');
assert.deepEqual(await prepare(source, shape, paint('tiled')), slots);
assert.equal(pics, 1);
assert.equal(loaded.length, 1);
invalidatePaintMaterial('sand');
assert.notDeepEqual(await prepare(source, shape, paint('tiled')), slots);
assert.equal(pics, 2);

const baked = paint('baked'), mesh = paintedMesh({ ...shape, surfacePaint: baked });
const pair = await Promise.all([prepare(source, shape, baked), prepare(source, shape, structuredClone(baked))]);
assert.equal(renders, 1);
assert.deepEqual(pair[0], pair[1]);
assert.equal(pair[0].length, 3);
for (const id of pair[0].slice(1)) {
  const info = data.materials[id];
  assert.equal(info.render.opacitySource, undefined);
  assert.equal(info.program.textures.Normal.srgb, false);
  assert.equal(info.program.textures.Spc_Ems_Mpc_Opc.srgb, true);
  assert.equal(data.textures[info.diffuse].role, 'Diffuse');
}
release(mesh.key);
await Promise.resolve();
assert.equal(dropped, 2);
assert.equal(materialCache.size, 2);
assert(!Object.keys(data.textures).some(k => k.startsWith('paint:baked:')));
assert(!Object.keys(data.materials).some(k => k.startsWith('paint:baked:')));
assert(data.materials.forest);
assert.equal(pics, 2);

// The next stroke on a multi-slot donor reuses decoded pages, even if the old mesh
// goes away while the server is rendering one replacement. Its side assignment survives.
const originals = ['empty', 'side', 'empty2'], multi = { materials: originals };
const shared = 'a'.repeat(64), old = 'b'.repeat(64), fresh = 'c'.repeat(64);
let calls = 0, resume;
const pages = createPaintMaterials({
  materialCache, scene: () => data, materialKey: (o, id) => [id, null],
  track: (cache, key, start) => { if (!cache.has(key)) cache.set(key, start()); },
  material: async () => ({ dispose() {} }),
  bake: async (ground, known) => {
    if (++calls === 2) {
      assert.deepEqual(known, [shared, old]);
      await new Promise(resolve => { resume = resolve; });
    } else assert.deepEqual(known, []);
    const png = 'data:image/png;base64,AA==';
    return {
      base: { record: {}, program: program(['Diffuse', 'Normal', 'Spc_Ems_Mpc_Opc']) },
      pages: [shared, calls === 1 ? old : fresh].map((key, i) => ({ key, slot: 3 + i,
        ...(!known.includes(key) && { diffuse: png, normal: png, packed: png }) })),
    };
  },
});
const other = { ...shape, y1: 342 }, changed = { ...other, y1: 343 };
const first = await pages.prepare(multi, other, baked);
const waiting = pages.prepare(multi, changed, baked);
pages.release(paintedMesh({ ...other, surfacePaint: baked }).key);
assert.ok(data.materials[first[3]]);
resume();
const later = await waiting;
assert.deepEqual(later.slice(0, 3), originals);
assert.equal(later[3], first[3]);
assert.notEqual(later[4], first[4]);
assert.ok(data.materials[first[3]]);
assert.equal(data.materials[first[4]], undefined);
assert.equal(materialCache.size, 4);
assert.deepEqual(await pages.prepare(multi, other, null), originals);
pages.release(paintedMesh({ ...changed, surfacePaint: baked }).key);
assert.equal(materialCache.size, 2);
assert(!Object.keys(data.materials).some(k => k.startsWith('paint:baked:')));
assert(!Object.keys(data.textures).some(k => k.startsWith('paint:baked:')));
