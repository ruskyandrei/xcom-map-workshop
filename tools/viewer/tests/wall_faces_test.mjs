// A made wall's faces (wall_faces.js; the wall sides plan and the wall faces from any look plan): what each face shows,
// the tidy spelling, a face set, face A's look set with face B kept, the matching face, the other looks' slots, the
// thickness a face asks for and its words; the free form's spelling, sections and materials with them (made_free.js);
// the look picker's cards in face mode (look_picker.js).
import assert from 'node:assert/strict';
import { forgetLooks, loadLooks } from '../web/looks.js';
import { freeMesh, freeNumbers, freeShape } from '../web/made_free.js';
import { cardKey, faceItems, pictureKey } from '../web/look_picker.js';
import { faceLooks, faceNeeds, faceOf, faceSections, faceWords, matchedFace, ownMesh, shownSide, tidySides, tidyTrims, trimsLookOf,
         withBody, withFace } from '../web/wall_faces.js';
import { WALL_LOOKS } from '../web/walls.js';

const SHOP = 'Shop.Meshes.Wall_FRACTURED', UFO = 'Ufo.Meshes.Wall_FRACTURED', ICE = 'Ice.Meshes.Wall_FRACTURED';
const entry = (mesh, sections, extra = {}) => ({
  mesh, name: mesh.split('.')[0], map: `MAP_${mesh.split('.')[0]}`, actor: 'XComDecoFracLevelActor_1',
  recipe: { bottom: -16, top: 384, half: 8, endInset: 8, sections },
  facts: { slots: [{ slot: 0, material: 'P.Materials.Wainscot_BLEND' }, { slot: 1, material: 'P.Materials.BrickRed' }, { slot: 2, material: 'P.Materials.StoneTile' }] },
  surfaces: { faces: { A: { slots: [2] }, B: { slots: [0, 1] } } },
  sides: { alike: false, least: { A: 10, B: 30.5 } }, ...extra });
const looks = [entry(SHOP, 3), entry(UFO, 4, { surfaces: { faces: { A: null, B: { slots: [0] } } }, sides: { alike: false, least: { A: 4, B: 6 } } }),
               entry(ICE, 5, { sides: { alike: true, least: { A: 2, B: 2 } } })];
const was = globalThis.fetch;
globalThis.fetch = async url => ({ ok: url === '/looks/walls.json', status: 200, json: async () => ({ kind: 'wall', measure: 1, looks }) });
forgetLooks();
await loadLooks('wall');

const look = mesh => ({ mesh, measure: 1 });
const free = { free: 1, x0: 0, x1: 384, y0: -8, y1: 8, z0: -16, z1: 384, seed: 3, tall: 'repeat', openings: [], look: look(SHOP) };

// ---- what a face shows: its own side, the other side of its own look, or a side of another look
{
  assert.deepEqual([faceOf(free, 'A'), faceOf(free, 'B')], [{ look: null, side: 'A' }, { look: null, side: 'B' }]);
  assert.deepEqual(faceOf({ ...free, sides: { B: 'A' } }, 'B'), { look: null, side: 'A' });
  const other = { ...free, sides: { B: { look: look(UFO), side: 'B' } } };
  assert.deepEqual(faceOf(other, 'B'), { look: look(UFO), side: 'B' });
  assert.deepEqual([shownSide(other, 'B'), shownSide({ ...free, sides: { A: 'B' } }, 'A')], ['B', 'B']);
  // (a face naming the wall's own look is its own; malformed values are its own side)
  assert.deepEqual(faceOf({ ...free, sides: { B: { look: look(SHOP), side: 'A' } } }, 'B'), { look: null, side: 'A' });
  assert.deepEqual(faceOf({ ...free, sides: { B: 'C' } }, 'B'), { look: null, side: 'B' });
  assert.equal(ownMesh({ ...free, look: undefined }), WALL_LOOKS[0].mesh);
}
// ---- the tidy spelling (wall_profile.tidy_sides): only what differs, another look as { look, side }, one of the
// wall's own look as its letter
{
  assert.deepEqual([tidySides(null), tidySides({ A: 'A', B: 'B' }), tidySides({ A: 'A', B: 'A' }), tidySides({ B: 'C' })], [null, null, { B: 'A' }, null]);
  assert.deepEqual(tidySides({ B: { look: { mesh: UFO, measure: 1, recipe: {} }, side: 'A' } }), { B: { look: look(UFO), side: 'A' } });
  assert.deepEqual(tidySides({ A: { look: look(SHOP), side: 'B' }, B: { look: look(SHOP), side: 'B' } }, SHOP), { A: 'B' });
}
// ---- a face set; face A's look set (the wall's own from then on) with face B kept; the matching face
{
  let w = withFace(free, 'B', look(UFO), 'A');
  assert.deepEqual(w.sides, { B: { look: look(UFO), side: 'A' } });
  assert.ok(!('sides' in withFace(w, 'B', null, 'B')));
  assert.deepEqual(withFace(free, 'A', look(SHOP), 'B').sides, { A: 'B' });
  // face A to the ice cream shop's side B: the wall is in that look, face B showing the shop's side B as before
  w = withBody(free, look(ICE), 'B');
  assert.deepEqual([w.look, w.sides], [look(ICE), { A: 'B', B: { look: look(SHOP), side: 'B' } }]);
  // (face B of another look kept as it was; plain: face B the new look's other side)
  w = withBody({ ...free, sides: { B: { look: look(UFO), side: 'A' } } }, look(ICE), 'A');
  assert.deepEqual(w.sides, { B: { look: look(UFO), side: 'A' } });
  assert.ok(!('sides' in withBody({ ...free, plain: true }, look(ICE), 'A', { plain: true })));
  // (a wall in the Bar's look id: face B written as the Bar's donor look)
  w = withBody({ ...free, look: undefined }, look(ICE), 'A', { measure: 2 });
  assert.deepEqual(w.sides, { B: { look: { mesh: WALL_LOOKS[0].mesh, measure: 2 }, side: 'B' } });
  // the matching face: the other side of the look the other face shows; nothing where it does already
  assert.equal(matchedFace(free, 'B'), null);
  assert.ok(!('sides' in matchedFace({ ...free, sides: { B: 'A' } }, 'B').wall));
  const m = matchedFace({ ...free, sides: { B: { look: look(UFO), side: 'A' } } }, 'A');
  assert.deepEqual([m.look, m.wall.look, m.wall.sides], [look(UFO), look(UFO), { A: 'B', B: 'A' }]);
  assert.deepEqual(matchedFace({ ...free, sides: { B: { look: look(UFO), side: 'A' } } }, 'B').wall.sides, undefined);
}
// ---- the other looks' slots after the wall's own (one look once), the sections, the thickness, the words
{
  const w = { ...free, sides: { A: { look: look(UFO), side: 'B' }, B: { look: look(ICE), side: 'A' } } };
  assert.deepEqual(faceLooks(w).map(f => [f.look.mesh, f.faces, f.offset, f.sections]), [[UFO, ['A'], 3, 4], [ICE, ['B'], 7, 5]]);
  assert.equal(faceSections(w), 12);
  const both = { ...free, sides: { A: { look: look(UFO), side: 'B' }, B: { look: look(UFO), side: 'A' } } };
  assert.deepEqual(faceLooks(both).map(f => [f.faces, f.offset]), [[['A', 'B'], 3]]);
  assert.equal(faceSections(free), 3);
  // each side's reach in from its face added: the shop's side A (10) and the ufo's side B (6), halved
  const shop = looks[0], ufo = looks[1];
  assert.equal(faceNeeds(free, 'B', ufo, 'B', shop), (10 + 6) / 2);
  assert.equal(faceNeeds({ ...free, sides: { A: { look: look(UFO), side: 'A' } } }, 'B', shop, 'B', shop), (4 + 30.5) / 2);
  assert.equal(faceNeeds(free, 'B', { mesh: 'X' }, 'A', shop), 0);
  assert.deepEqual([faceWords(shop, 'B'), faceWords(shop, 'A'), faceWords(ufo, 'A'), faceWords(null, 'A')],
                   ['Wainscot / Brick Red', 'Stone Tile', 'trims only', '']);
}
// ---- the free form: its spelling, its sections and its materials with a face of another look (made_free.js)
{
  const w = { ...free, sides: { B: { look: { mesh: UFO, measure: 1, recipe: {} }, side: 'A' }, A: 'A' } };
  assert.deepEqual(freeNumbers('fracWall', w).sides, { B: { look: look(UFO), side: 'A' } });
  assert.equal(freeMesh('fracWall', w).sections, 7);
  const meshes = { body: { sections: [{ slot: 0, count: 1 }, { slot: 1, count: 0 }, { slot: 2, count: 1 }] },
                   ufo: { sections: [0, 1, 2, 3].map(slot => ({ slot, count: 1 })) } };
  const template = { mesh: 'body', materials: ['b0', 'b2'] }, faces = new Map([[UFO, { mesh: 'ufo', materials: ['u0', 'u1', 'u2', 'u3'] }]]);
  const g = { kind: 'fracWall', version: 5, wall: w };
  assert.deepEqual(freeShape(template, g, meshes, null, faces).materials, ['b0', 'b0', 'b2', 'u0', 'u1', 'u2', 'u3']);
  // (a face look not read yet: the wall's own first material until it is)
  assert.deepEqual(freeShape(template, g, meshes, null, new Map()).materials.slice(3), ['b0', 'b0', 'b0', 'b0']);
}
// ---- the look picker in face mode: each look's two sides a card (one for a look whose sides draw alike), each its key
// and picture (side A's the look's own)
{
  const items = faceItems(looks);
  assert.deepEqual(items.map(e => cardKey('wall', e)), [`${SHOP}|A`, `${SHOP}|B`, `${UFO}|A`, `${UFO}|B`, `${ICE}|A`]);
  assert.equal(pictureKey('wall', items[0], 'wall'), pictureKey('wall', looks[0], 'wall'));
  assert.notEqual(pictureKey('wall', items[1], 'wall'), pictureKey('wall', looks[0], 'wall'));
  assert.equal(cardKey('wall', looks[0]), SHOP);
}
// ---- a face's trims (stage M3b): their look's slots after the faces' looks, one look once; the Build's spelling; kept
// through a change of what the face shows; the mesh's numbers carry them
{
  const w = { ...free, sides: { A: { trims: { look: look(ICE), side: 'B' } }, B: { look: look(UFO), side: 'A' } } };
  assert.deepEqual(faceLooks(w).map(f => [f.look.mesh, f.faces, f.trims, f.offset]), [[UFO, ['B'], [], 3], [ICE, [], ['A'], 7]]);
  assert.equal(faceSections(w), 12);
  assert.deepEqual(trimsLookOf(w, 'A'), { look: look(ICE), side: 'B' });
  assert.equal(trimsLookOf({ ...free, sides: { A: { trims: 'none' } } }, 'A'), null);
  assert.equal(trimsLookOf({ ...free, sides: { A: { trims: { look: look(SHOP), side: 'B' } } } }, 'A'), null);
  const shared = { ...free, sides: { A: { trims: { look: look(UFO), side: 'B' } }, B: { look: look(UFO), side: 'A' } } };
  assert.deepEqual(faceLooks(shared).map(f => [f.faces, f.trims, f.offset]), [[['B'], ['A'], 3]]);
  assert.deepEqual(tidyTrims({ B: { look: { ...look(SHOP), recipe: {} }, side: 'A' }, A: 'none' }, SHOP), { A: 'none', B: 'A' });
  assert.deepEqual(tidyTrims({ A: { look: look(ICE), side: 'B' } }, SHOP), { A: { look: look(ICE), side: 'B' } });
  assert.equal(tidyTrims(null), null);
  // (a face shown anew keeps its trims, as its zones)
  const kept = withFace({ ...free, sides: { B: { trims: 'none' } } }, 'B', look(UFO), 'A');
  assert.deepEqual(kept.sides, { B: { base: { look: look(UFO), side: 'A' }, trims: 'none' } });
  assert.deepEqual(tidySides({ A: { trims: 'none', trim: { material: { game: 'B.M.X' } } } }, SHOP), { A: { trims: 'none', trim: { material: { game: 'B.M.X' } } } });
  const n = freeNumbers('fracWall', { ...free, sides: { A: { trims: 'none' }, B: { base: 'A', trims: { look: look(ICE), side: 'A' } } } });
  assert.deepEqual([n.sides, n.trims], [{ B: 'A' }, { A: 'none', B: { look: look(ICE), side: 'A' } }]);
  assert.equal(freeNumbers('fracWall', free).trims, undefined);
  // (a wall's fragments go to its mesh as the Build takes them: stage M3b, wall_fragments.py)
  assert.equal(freeNumbers('fracWall', { ...free, fragments: 'smaller' }).fragments, 'smaller');
  assert.equal('fragments' in freeNumbers('fracWall', { ...free, fragments: null }), false);
  // (its inside in a named material: the server's lowering's mapping, KB-153's fix)
  const inside = { mode: 'size', u: 384, v: 384 };
  assert.deepEqual(freeNumbers('fracWall', free, null, null, null, { insideMapping: inside }).insideMapping, inside);
  assert.equal('insideMapping' in freeNumbers('fracWall', free, null, null, null, {}), false);
}
globalThis.fetch = was;
forgetLooks();
