// A made ground shape's slots on the page (KB-148, F-804; stage L4b): its look's recipe's sections, as the server makes
// its mesh (generated.py with_recipe), so a donor whose top is its third slot is drawn there in its own material or the
// one its top names. The cases are shared with tests/test_generated.py (ground_slot_cases.json).
// Run: node tools/viewer/tests/made_ground_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { forgetLooks, loadLooks } from '../web/looks.js';
import { groundLookOf, madeGroundShape } from '../web/ground.js';
import { freeMesh, freeShape } from '../web/made_free.js';

const { cases } = JSON.parse(readFileSync(new URL('./ground_slot_cases.json', import.meta.url), 'utf8'));
const looks = cases.filter(c => c.recipe).map(c => ({ mesh: c.look.mesh, material: c.look.material, name: c.name, map: 'URB_Bar', actor: 'A',
                                                   recipe: c.recipe, zones: { top: [c.sections - 1] } }));
const was = globalThis.fetch;
globalThis.fetch = async url => ({ ok: url === '/looks/ground.json', status: 200, json: async () => ({ kind: 'ground', measure: 1, looks }) });
forgetLooks?.();
await loadLooks('ground');
for (const c of cases) {
  const g = { free: 1, shape: 'patch', x0: 0, x1: 192, y0: 0, y1: 192, z0: -5, z1: 3, seed: 1, look: c.look };
  assert.equal(groundLookOf(g)?.sections ?? 1, c.sections, c.name);
  assert.equal(freeMesh('ground', g).sections, c.sections, c.name);
}
// the donor's materials bound by slot: its top (slot 2) in the donor's third material, never left without one
const donor = cases[1];
const template = { mesh: 'Pkg.Meshes.FloorPlane', materials: ['m0', 'm1', 'm2'] };
const meshes = { 'Pkg.Meshes.FloorPlane': { name: 'FloorPlane', sections: [0, 1, 2].map(slot => ({ slot, count: 10 })) } };
const g = { free: 1, shape: 'patch', x0: 0, x1: 192, y0: 0, y1: 192, z0: -5, z1: 3, seed: 1, look: donor.look };
const free = freeShape(template, { kind: 'ground', version: 5, ground: g }, meshes);
assert.deepEqual(free.materials, ['m0', 'm1', 'm2']);
assert.equal(meshes[free.mesh].sections.length, 3);
// the tool's own form (a look id or a donor, the older spelling): the same slots
const tool = madeGroundShape(template, { shape: 'patch', x0: 0, x1: 192, y0: 0, y1: 192, look: donor.look }, meshes);
assert.deepEqual(tool.materials, ['m0', 'm1', 'm2']);
assert.equal(madeGroundShape({ mesh: 'x', materials: ['only'] }, { shape: 'patch', x0: 0, x1: 192, y0: 0, y1: 192 }, {}).materials.length, 1);
globalThis.fetch = was;
console.log('made_ground_test: ok');
