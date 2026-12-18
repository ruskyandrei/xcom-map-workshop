// The page's side of the case files Python's tests read too (review finding 55): each module the cases name is run
// on them here, in node, so the suite checks both twins and not only the Python one.
// - tests/cone_cases.json: light_rules.js effectiveCone (lights.effective_cone in test_lights.py);
// - tools/editor/tests/pose_rule_cases.json: poserule.js gridMove and nearestGridPose (the compiler's pose rule in
//   test_compiler.py);
// - tools/bake/tests/floor_membership_cases.json: floors.js floorAt and copyFloors (native_copy.floor_at and
//   copy_floors in test_native_copy.py);
// - tools/editor/tests/stage_levels_cases.json: prefab_document.js prefabStageLevels (prefab_stage.stage_levels);
// - tools/editor/tests/wall_join_cases.json: walls.js wallJoins and madeWallPosts (compiler.wall_joins and
//   wall_posts.made_wall_posts in test_compiler_generated.py);
// - tools/editor/tests/free_join_cases.json: walls.js freeWallJoins and madeWallPosts (made_edits.free_wall_joins and
//   wall_posts.made_wall_posts in test_compiler_free.py);
// - tools/editor/tests/mapping_origin_cases.json: made_mapping.js mappingOrigin (made_edits.mapping_origin in
//   test_compiler_free.py);
// - tests/material_tiling_cases.json: made_mapping.js materialTiling (materials.profile's uv in
//   test_materials_and_floors.py);
// - tools/bake/tests/slope_mapping_cases.json: made_mapping.js surfacePlane, surfaceAt, surfaceExtent and uv on a ramp's
//   slope (uv_mapping.along_slope, slope_extent and uv, and the slope ground.py builds, in test_texture_mapping.py);
// - tools/bake/tests/slab_tiles_cases.json: floors.js slabOutline, slabFloorTiles and slabSteps (made_cursors.outline,
//   tiles and steps in test_made_cursors.py);
// - tools/bake/tests/building_cursor_cases.json: floors.js madeStoreys with building areas and buildingUnordered
//   (made_cursors.storeys and unordered in test_made_cursors.py);
// - tools/editor/tests/opening_play_cases.json: walls.js gridCrossings, rowTiles and openingPlay (made_edits.grid_crossings,
//   row_tiles and opening_play in test_compiler_free.py);
// - tests/asset_ref_cases.json: asset_refs.js referenceProblem, sizeProblem and scaleProblem (asset_refs.py's in
//   test_asset_refs.py);
// - tests/model_record_cases.json: asset_refs.js modelProblem (asset_refs.py model_problem's, which the compiler, the
//   prefabs' and the Build's checks read too);
// - tests/model_donor_cases.json: model_donor.js chooseDonor (model_donor.py choose's, in test_model_donor.py);
// - tests/model_scale_cases.json: made_models.js scaledArrays (asset_page.page_arrays, in test_asset_page.py).
// Run: node tools/viewer/tests/shared_cases_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { effectiveCone } from '../web/light_rules.js';
import { gridMove, nearestGridPose } from '../web/poserule.js';
import { buildingUnordered, copyFloors, floorAt, madeStoreys, slabFloorTiles, slabOutline, slabSteps } from '../web/floors.js';
import { prefabStageLevels } from '../web/prefab_document.js';
import { freeWallJoins, gridCrossings, heldStrips, madeWallPosts, openingPlay, rowTiles, wallJoins } from '../web/walls.js';
import { framePoint, mappingOrigin, materialTiling, surfaceAt, surfaceExtent, surfacePlane, uv } from '../web/made_mapping.js';
import { modelProblem, referenceProblem, scaleProblem, sizeProblem } from '../web/asset_refs.js';
import { chooseDonor } from '../web/model_donor.js';
import { scaledArrays } from '../web/made_models.js';

const read = path => JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'));
const near = (a, b, eps, what) => {
  assert.equal(a.length, b.length, what);
  a.forEach((v, k) => assert.ok(Math.abs(v - b[k]) <= eps, `${what}: ${JSON.stringify(a)} against ${JSON.stringify(b)}`));
};

// the cones: the effective half-angles, to ten places as test_lights.py has them
const cones = read('./cone_cases.json').cases;
assert.ok(cones.length >= 10);
for (const c of cones) near(effectiveCone(c.inner, c.outer), c.effective, 1e-10, c.why);

// the pose rule: valid or not and why, the quarter turns and the move; and the nearest pose on the grid
const poses = read('../../editor/tests/pose_rule_cases.json').cases;
assert.ok(poses.length >= 10);
for (const c of poses) {
  const m = gridMove(c.source.location, c.source.rotation, c.pose.location, c.pose.rotation, c.origin, c.size ?? null);
  assert.deepEqual([m.valid, m.why, m.turns], [c.valid, c.why, c.turns], c.case);
  near(m.translation, c.translation, 1e-3, c.case);
  const n = nearestGridPose(c.source.location, c.source.rotation, c.pose.location, c.pose.rotation, c.origin, c.size ?? null);
  if (c.nearest === null) { assert.equal(n, null, c.case); continue; }
  assert.deepEqual(n.rotation, c.nearest.rotation, c.case);
  near(n.location, c.nearest.location, 1e-3, c.case);
}

// the building floors: the floor a box stands in, and a copy's listings
const floors = read('../../bake/tests/floor_membership_cases.json');
assert.ok(floors.floorAt.length && floors.copyFloors.length);
for (const c of floors.floorAt) {
  const at = floorAt(c.buildings.map(list => ({ floors: list.map(boxes => ({ boxes })) })), c.box);
  assert.deepEqual(at ? [at.building, at.floor] : null, c.at, c.case);
}
for (const c of floors.copyFloors) {
  const got = copyFloors(c.listings.map(([building, floor, cutdownFloor]) => ({ building, floor, cutdownFloor })),
                         c.here && { building: c.here[0], floor: c.here[1] }, c.there && { building: c.there[0], floor: c.there[1] },
                         b => c.floors[b]);
  assert.deepEqual(got.map(l => [l.building, l.floor, l.cutdownFloor]), c.expect, c.case);
}

// a prefab test's stage height
const stages = read('../../editor/tests/stage_levels_cases.json').cases;
for (const [top, levels] of stages) assert.equal(prefabStageLevels([0, 0, 0, 96, 96, top]), levels, String(top));

// the wall joints: compiler.wall_joins' cases (test_compiler_generated.py), through walls.js wallJoins
const joints = read('../../editor/tests/wall_join_cases.json').cases;
assert.ok(joints.length >= 13);
for (const c of joints) {
  const walls = c.walls.map(w => ({ key: w.key, location: w.at, rotation: [0, w.yaw ?? 0, 0], ...(w.posts === false ? { posts: false } : {}),
                                    wall: { x0: 0, x1: w.length ?? 384, openings: [], seed: 1, ...(w.storeys !== undefined ? { storeys: w.storeys } : {}) } }));
  const found = wallJoins(walls);
  assert.deepEqual(Object.fromEntries(Object.entries(found).map(([k, v]) => [k, v.ends])), c.ends, c.case);
  for (const [key, joins] of Object.entries(c.joins ?? {})) assert.deepEqual(found[key].joins, joins, c.case);
  // the posts at their joints (wall_posts.made_wall_posts in test_compiler_generated.py)
  assert.deepEqual(madeWallPosts(walls, found), c.posts, `${c.case}: posts`);
}
// free-form walls at any angle: made_edits.free_wall_joins' cases (test_compiler_free.py), through walls.js freeWallJoins
const freeJoints = read('../../editor/tests/free_join_cases.json').cases;
assert.ok(freeJoints.length >= 19);
for (const c of freeJoints) {
  const walls = c.walls.map(w => ({ key: w.key, location: w.at, rotation: [0, w.yaw, 0], ...(w.posts === false ? { posts: false } : {}),
                                    wall: { free: 1, x0: w.x0, x1: w.x1, y0: w.y[0], y1: w.y[1], z0: w.z[0], z1: w.z[1],
                                            ...(w.openings ? { openings: w.openings } : {}) } }));
  const found = freeWallJoins(walls);
  assert.deepEqual(Object.fromEntries(Object.entries(found).map(([k, v]) => [k, v.ends])), c.ends, c.case);
  assert.deepEqual(Object.fromEntries(Object.entries(found).map(([k, v]) => [k, v.joins.map(j => j.how)])), c.joins, c.case);
  const posts = madeWallPosts(walls, found);
  assert.deepEqual(posts, c.posts, `${c.case}: posts`);
  // each wall's posts cut to its solid (wall_posts.held_strips in test_compiler_free.py)
  for (const [key, held] of Object.entries(c.held ?? {}))
    assert.deepEqual(heldStrips(posts[key], walls.find(w => w.key === key).wall, found[key].ends), held, `${c.case}: ${key} held`);
}
// where a world-aligned surface's texture is counted from: made_edits.mapping_origin's cases (test_compiler_free.py)
const origins = read('../../editor/tests/mapping_origin_cases.json').cases;
assert.ok(origins.length >= 10);
for (const c of origins) assert.deepEqual(mappingOrigin(c.kind, c.mapping ?? null, c.location, c.rotation), c.origin, c.case);
// a material's tiling as the export records it, known or not: materials.profile's uvs (test_materials_and_floors.py)
const tilings = read('./material_tiling_cases.json').cases;
assert.ok(tilings.length >= 8);
for (const c of tilings) {
  assert.deepEqual(materialTiling({ parents: c.parents, scalars: c.scalars, render: { uv: c.uv } }),
                   { scale: c.uv.scale, known: c.known }, c.case);
}
// a ramp's slope in its own plane: uv_mapping.along_slope's places, slope_extent and uv (test_texture_mapping.py)
const slopes = read('../../bake/tests/slope_mapping_cases.json').cases;
assert.ok(slopes.length >= 4);
for (const c of slopes) {
  const plane = surfacePlane('ground', c.ramp, { role: 'top' }), extent = surfaceExtent('ground', c.ramp, 'top');
  near(extent, c.extent, 1e-6, c.case);
  c.points.forEach((p, k) => {
    near(surfaceAt(plane, p), c.places[k], 1e-6, `${c.case}: the place of ${p}`);
    near(framePoint(plane, c.places[k]), p, 1e-6, `${c.case}: the point at ${c.places[k]}`);
    near(uv(c.surface, ...c.places[k], extent, c.origin ?? [0, 0]), c.uv[k], 1e-6, `${c.case}: the coordinates at ${p}`);
  });
}
// a made slab against the game's tiles: made_cursors.tiles' and steps' cases (test_made_cursors.py)
const slabCases = read('../../bake/tests/slab_tiles_cases.json').cases;
assert.ok(slabCases.length >= 7);
for (const c of slabCases) {
  const solids = holes => c.solids.map(s => ({ outline: slabOutline(s.location, s.rotation, s.slab),
                                               holes: holes ? s.slab.holes.map(h => slabOutline(s.location, s.rotation, h)) : [] }));
  assert.deepEqual(slabFloorTiles(solids(true), c.corner), { floor: c.floor, part: c.part }, c.case);
  assert.deepEqual(slabSteps(solids(false), c.z[0], c.z[1], c.corner), c.steps, c.case);
}
// a building whose floors are the cursor's: made_cursors.storeys' and unordered's cases (test_made_cursors.py)
const areaCases = read('../../bake/tests/building_cursor_cases.json').cases;
assert.ok(areaCases.length >= 9);
const r3 = v => Math.round(v * 1000) / 1000;
for (const c of areaCases) {
  const got = madeStoreys(c.volumes.map(v => ({ floor: v.floor, box: v.box, made: false })), c.slabs, c.grid, c.areas)
    .map(s => JSON.stringify([s.floor, s.box.map(r3)])).sort();
  assert.deepEqual(got, c.storeys.map(s => JSON.stringify(s)).sort(), c.case);
  const own = madeStoreys(c.volumes.map(v => ({ floor: v.floor, box: v.box, made: false })), c.slabs, c.grid, c.areas)
    .filter(s => s.building !== undefined).map(s => JSON.stringify([s.building, s.floor, s.box.map(r3)])).sort();
  assert.deepEqual(own, c.buildingVolumes.map(s => JSON.stringify(s)).sort(), `${c.case}: the building's own`);
  assert.deepEqual(c.areas.map(buildingUnordered), c.unordered, `${c.case}: unordered`);
}
// a free-form wall against the game's tiles: made_edits' crossings, the tiles it stands over and its openings' play
const openingCases = read('../../editor/tests/opening_play_cases.json').cases;
assert.ok(openingCases.length >= 9);
for (const c of openingCases) {
  const crossings = gridCrossings(c.location, c.rotation, c.wall, c.origin), taken = rowTiles(c.location, c.rotation, c.wall, c.origin);
  assert.deepEqual([crossings, taken], [c.crossings, c.taken], c.case);
  assert.deepEqual(c.wall.openings.map(o => openingPlay(c.wall, o, crossings, taken)), c.plays, c.case);
}
// a reference to an asset or a game material, an asset's size and a placement's scale: asset_refs.py's cases
const refs = read('./asset_ref_cases.json');
assert.ok(refs.references.length >= 30 && refs.sizes.length >= 8 && refs.scales.length >= 8);
const code = problem => problem && problem.code;
for (const c of refs.references) assert.equal(code(referenceProblem(c.value, c.field)), c.problem, c.case);
for (const c of refs.sizes) assert.equal(code(sizeProblem(c.value)), c.problem, `size: ${c.case}`);
for (const c of refs.scales) assert.equal(code(scaleProblem(c.value)), c.problem, `scale: ${c.case}`);
// a placed model's request: asset_refs.py model_problem's cases, which the compiler, the prefabs' and the Build's checks read too
const modelCases = read('./model_record_cases.json').cases;
assert.ok(modelCases.length >= 20);
for (const c of modelCases) assert.equal(code(modelProblem(c.generated)), c.problem, `model: ${c.name}`);
// a placed model's donor in the map being built: model_donor.py's cases
const donorCases = read('./model_donor_cases.json').cases;
assert.ok(donorCases.length >= 15);
for (const c of donorCases) {
  const got = chooseDonor(c.objects, c.package, c.hint);
  assert.deepEqual([got && got.actor.split('.').at(-1), Boolean(got && got.hint)], [c.chosen, c.taken], `donor: ${c.name}`);
}
// a model's triangles at a placement's signed scale: asset_page.page_arrays's cases
const scaleCases = read('./model_scale_cases.json');
assert.ok(scaleCases.cases.length >= 6);
for (const c of scaleCases.cases) {
  const got = scaledArrays(scaleCases.base, c.scale);
  for (const key of ['positions', 'normals', 'tangents', 'uvs']) near(got[key], c.expect[key], 1e-4, `model scale: ${c.name}: ${key}`);
}
console.log(`shared_cases_test: ok (${cones.length} cones, ${poses.length} poses, ${floors.floorAt.length + floors.copyFloors.length} floor `
  + `cases, ${stages.length} stage heights, ${joints.length} wall joints, ${freeJoints.length} free-form joints, `
  + `${origins.length} texture origins, ${tilings.length} material tilings, ${slopes.length} ramp slopes, `
  + `${slabCases.length} made slabs' tiles, ${areaCases.length} buildings' cursor floors, ${openingCases.length} walls' openings, `
  + `${refs.references.length + refs.sizes.length + refs.scales.length} asset references and scales, ${scaleCases.cases.length} model scales)`);
