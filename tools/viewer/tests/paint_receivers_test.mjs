// Persistence across every supported top. A change of receiver must never reinterpret
// an existing operation in a different palette or on a different part.
import assert from 'node:assert/strict';
import { freeMesh } from '../web/made_free.js';
import { newStroke, withStroke } from '../web/ground_brush.js';
import { emptyPaint, floorLimit, floorPalette, nativePalette, validPaintRecords } from '../web/surface_paint.js';
import { FOREST, ROCK, allowedPictures, pagesFor, picturePalette } from '../web/paint_palette.js';

const box = { x0: 0, x1: 768, y0: 0, y1: 768, z0: -8, z1: 0, free: 1, seed: 1 };
const ground = { ...box, shape: 'patch', look: { mesh: 'grassPlanes.grassPlaneFlat', material: FOREST, measure: 1 } };
const generated = { kind: 'ground', version: 5, ground };
const fill = newStroke(ground, { layer: 'earth' }, true);
const source = { asset: 'sand', revision: 4 };
const check = (g, p) => validPaintRecords([{ generated: g, surfacePaint: p }]);

for (const [mesh, layer] of [
  ['URB_CommercialRestaurant_FRAC.Meshes.URBComRestBalconyLow_FRACTURED', 'char'],
  ['URB_Pier_A_Building.Meshes.URBPierAWH_FloorSub_FRACTURED', 'clean'],
]) {
  const slab = { ...box, holes: [], look: { mesh, measure: 1 } };
  const g = { kind: 'fracSlab', version: 4, slab };
  const paint = withStroke(null, { ...fill, layer }, undefined, floorPalette(g));
  assert.ok(check(g, paint));
  assert.ok(!check(generated, paint));
  assert.ok(!check(g, withStroke(null, fill)));
  const request = freeMesh(g.kind, slab, null, null, null, null, null, paint);
  assert.ok(request.url.startsWith('/generated/fracslab.glb#'));
  assert.deepEqual(request.post.slab.surfacePaint, paint);
  if (layer === 'clean') assert.match(floorLimit({ ...g, slab: { ...slab, x1: 1536.1 } }), /16 tiles/);
}
const shell = { kind: 'shell', version: 1, shell: { role: 'ground', skins: [{ look: ground.look }],
  parts: [{ kind: 'surface' }, { kind: 'plate' }] } };
const top = withStroke(null, fill).surfaces[0];
const stack = { version: 1, surfaces: [0, 1].map(i => ({ ...top, chart: 'part:' + i + ':skin:0:top' })) };
assert.ok(check(shell, stack));
assert.ok(!check(generated, stack));
stack.surfaces[1].chart = stack.surfaces[0].chart;
assert.ok(!check(shell, stack));
const rock = { ...generated, ground: { ...ground, look: { mesh: 'RockPlateaus.Meshes.RockPlateau_Piece01', material: ROCK, measure: 1 } } };
const tiled = nativePalette(ROCK);
tiled.layers[0].source = source;
const replace = palette => {
  const paint = emptyPaint(palette);
  paint.surfaces[0].strokes.push(fill);
  return paint;
};
assert.ok(check(rock, replace(tiled)));
const fine = replace(tiled);
fine.surfaces[0].detail = 'fine';
const more = withStroke(fine, { ...fill, layer: 'grass' }, ROCK);
assert.equal(more.surfaces[0].detail, 'fine');
assert.deepEqual(more.surfaces[0].palette, tiled);
assert.ok(check(rock, more));
assert.ok(!check(generated, replace(tiled)));
assert.ok(!allowedPictures(tiled, ground));
assert.ok(!check(rock, withStroke(null, fill)));
const baked = picturePalette('baked', [{ id: 'earth', source, mapping: { mode: 'size', u: 192, v: 256, turn: 17.5 } }]);
assert.ok(check(generated, replace(baked)));
assert.equal(pagesFor({ ...ground, x1: 1536, y1: 1536 }), 4);
assert.ok(!allowedPictures(baked, { ...ground, x1: 3840, y1: 3840 }));
assert.ok(!allowedPictures(baked, { ...ground, shape: 'ramp' }));
assert.ok(!check(rock, replace(baked)));
baked.layers[1].mapping.u = 0;
assert.ok(!check(generated, replace(baked)));
tiled.layers[0].source = { asset: 'sand', revision: 0 };
assert.ok(!check(rock, replace(tiled)));
