// The same independent base and brush choices must survive scheduling, history, remapping and resize.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { brushProblem, brushTop, newStroke, paintRequest } from '../web/ground_brush.js';
import { paintLook } from '../web/looks.js';
import { freeNumbers } from '../web/made_free.js';
import { paintSources } from '../web/paint_materials.js';
import { picturePalette, textureGrid } from '../web/paint_palette.js';
import { paintQueue } from '../web/paint_queue.js';
import { validAdded } from '../web/project.js';
import { paintTarget, textureTarget, transformedPaint, validPaintRecords } from '../web/surface_paint.js';
import { basePicture, sameBrush, textureStroke } from '../web/texture_paint.js';

const json = path => JSON.parse(readFileSync(new URL(path, import.meta.url)));
const { piece } = json('./surface_paint_cases.json');
const base = { game: 'Asphault.Materials.AsphaltA' };
const g = { free: 1, shape: 'patch', x0: 0, y0: 0, z0: 0, x1: 4350.67, y1: 5102.26, z1: 8, seed: 1,
            look: { mesh: 'Commercial_SnapOn.Meshes.CSO_RoofPlane_16x16', material: base.game, measure: 1 } };
const made = ground => ({ kind: 'ground', version: 5, ground });
const sand = { source: { asset: 'sand', revision: 2 }, mapping: { mode: 'size', u: 512.25, v: 512.25, turn: 17.5 } };
const wood = { source: { game: 'TexLibrary_Floor.Materials.FloorWoodDComRest' } };
const stroke = (shape, mode = 'paint') => ({ ...newStroke(g,
  { mode, shape, size: 192.5, strength: 78, hardness: 40, turn: 3 }), paths: [[[2, 10], [900, 200]]] });
const round = stroke('round'), square = stroke('square');
const fired = (paint, ground = g) => validPaintRecords([{ generated: made(ground), surfacePaint: paint }]);
assert.equal(textureGrid(g).count, 42);
assert.equal(textureGrid({ ...g, x1: 96 * 256, y1: 96 * 256 }).count, 256);
assert.equal(textureGrid({ ...g, x1: 1e6, y1: 1 }).count, 256);
assert.equal(textureGrid(brushTop({ ...g, shape: 'ramp', x1: 768, z1: 80 })).count, 14);
assert.ok(textureTarget(made(g)));
assert.ok(paintTarget(made(g)));
assert.ok(paintLook(g.look));
assert.equal(brushProblem(made(g), null), '');
assert.ok(!textureTarget(made({ ...g, shape: 'rock' })));
assert.ok(!textureTarget(made({ ...g, shape: 'ramp', z1: 12000 })));
const catalog = json('../../bake/looks/ground.json');
for (const { mesh, material } of catalog.looks) {
  const ground = { ...g, look: { mesh, material, measure: catalog.measure } };
  assert.ok(paintTarget(made(ground)), material);
  assert.ok(fired(textureStroke(ground, null, round, sand), ground), material);
}
for (const look of json('../../bake/ground_looks.json').looks) {
  const ground = { ...g, look: look.id };
  assert.deepEqual(basePicture(ground), { game: look.material });
  assert.ok(fired(textureStroke(ground, null, round, sand), ground));
}
const plain = paintRequest({ kind: 'ground', version: 3, ground: { shape: 'patch', x0: 0, x1: 96, y0: 0, y1: 96 } });
assert.ok(plain.ground.plain);
assert.equal(basePicture(plain.ground).game, 'GEN_MaterialParents.Master_Materials.Asphalt_VP');

const first = textureStroke(g, null, round, sand);
const second = textureStroke(g, first, square, wood);
assert.equal(first.surfaces[0].palette.layers.length, 2);
assert.ok(validAdded({ ...piece, id: 'ground', generated: made(g), surfacePaint: second }));
assert.ok(paintTarget(made(g), second.surfaces[0].palette));
assert.ok(fired(transformedPaint(second, { axis: 0 })));
assert.deepEqual(second.surfaces[0].palette.layers.map(l => l.source), [base, sand.source, wood.source]);
assert.deepEqual(second.surfaces[0].strokes.map(s => [s.layer, s.shape]), [['paint1', 'ellipse'], ['paint2', 'rectangle']]);
assert.deepEqual(paintSources({ surfacePaint: second }), [sand.source]);
assert.deepEqual(basePicture(g), base);
assert.ok(!fired(second, { ...g, materials: { top: { material: wood.source } } }));
assert.ok(!fired(second, { ...g, plain: true }));
assert.ok(fired(second, { ...g, x1: 9999.5, y1: 9999.5 }));
for (const shape of ['patch', 'block', 'ramp']) {
  const surface = { ...g, shape, materials: { top: { material: sand.source } } };
  assert.equal(brushProblem(made(surface), null), '');
  const paint = textureStroke(surface, null, square, wood);
  assert.ok(fired(paint, surface));
  assert.deepEqual(paint.surfaces[0].palette.material, sand.source);
  assert.deepEqual(paintSources({ surfacePaint: paint }), [sand.source]);
  const map = { top: { mode: 'size', u: 96, v: 128 } };
  const numbers = freeNumbers('ground', surface, null, null, null, { surfaces: map });
  assert.deepEqual(numbers.mapping.surfaces, map);
  assert.equal(numbers.materials, undefined);
}

const fresh = { ...sand, mapping: { ...sand.mapping, turn: 0 } };
assert.equal(sameBrush(fresh, sand), false);
let paint = textureStroke(g, second, round, fresh);
paint = textureStroke(g, paint, square, sand);
paint = textureStroke(g, paint, stroke('square', 'erase'));
paint = textureStroke(g, paint, stroke('round', 'smooth'));
assert.ok(fired(paint));
assert.equal(paint.surfaces[0].palette.layers.length, 4);
assert.deepEqual(paint.surfaces[0].strokes.slice(-4).map(s => s.layer), ['paint3', 'paint1', undefined, undefined]);
const fill = newStroke(g, {}, true);
const filled = textureStroke(g, paint, fill, wood);
assert.equal(textureStroke(g, filled, fill, wood), filled);
assert.equal(textureStroke(g, filled, { ...round, strength: 0 }, sand), filled);
assert.ok(fired(filled));
for (const change of [
  s => s.palette.layers[0].source = wood.source,
  s => s.palette.layers[1].id = 'paint2',
  s => s.palette.layers[2].source.game = 'broken',
  s => s.palette.layers[1].mapping.u = 0,
  s => s.palette.layers[0].mapping = sand.mapping,
  s => s.strokes[1].layer = 'base',
  s => s.strokes[1].layer = 'paint4',
  s => s.palette.recipe.version++,
]) {
  const bad = structuredClone(second);
  change(bad.surfaces[0]);
  assert.ok(!fired(bad), change.toString());
}

// A legacy blend can be extended without resetting strokes or changing the last undo state.
const forest = piece.generated.ground;
const next = textureStroke(forest, piece.surfacePaint, round, sand);
assert.equal(piece.surfacePaint.surfaces[0].palette.mode, 'native');
assert.ok(fired(next, forest));
assert.equal(next.surfaces[0].strokes[0].layer, 'paint2');
const custom = structuredClone(piece.surfacePaint);
custom.surfaces[0].palette = picturePalette('baked', [{ ...sand, id: 'grass' }]);
const mixed = textureStroke(forest, custom, round, wood);
assert.ok(fired(mixed, forest));
assert.equal(mixed.surfaces[0].strokes[0].op, 'fill');
assert.equal(mixed.surfaces[0].strokes[3].layer, 'paint1');
assert.deepEqual(mixed.surfaces[0].palette.layers[1].source, sand.source);

// A queued stroke resolves its id against whichever strokes the preceding preview accepted.
let current, errors = 0;
const q = paintQueue(async ({ stroke, picture }) => {
  current = textureStroke(g, current, stroke, picture);
}, () => {}, () => errors++);
for (const [stroke, picture] of [[round, sand], [round, null], [square, wood]]) q.push({ stroke, picture });
assert.equal(await q.wait(), false);
assert.equal(errors, 1);
assert.deepEqual(current, second);
