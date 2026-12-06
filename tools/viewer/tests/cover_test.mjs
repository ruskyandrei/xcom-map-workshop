// Cover blocks' and invisible floors' records on the page (cover.js; private/plans/done/cover-block-handles-plan.md):
// older records read as records in units, the handles' faces, a face moved by the snap setting's steps (across from the
// opposite side, up and down from the type's first top or bottom), a new cover type's heights, and the words the panel
// shows. Run: node tools/viewer/tests/cover_test.mjs
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';

// cover.js draws with three.js only inside its drawing functions: a stand-in is enough for what is tested here
registerHooks({ resolve: (s, c, next) => (s === 'three' ? { url: 'data:text/javascript,export {}', shortCircuit: true } : next(s, c)) });
const { coverAcross, coverFaces, coverMeshId, coverStart, floorStart, lengthWords, normalCover, patchBlocksNote, resizedCover, retyped, sizeWords,
        MIN_ACROSS, MIN_HIGH } = await import('../web/cover.js');

// the latest recipe as families.py hands it to the page (compiler.COVER_RECIPES[2])
const recipe = { heights: { high: [-12, 96], low: [-12, 84], floor: [-2, 0], block: [-12, 96] },
                 maxTiles: 128, flatMaxTiles: 16, heightReach: 1536, maxHeight: 8, heightStep: 96, flat: ['floor'] };

// ---- older records: whole tiles, and the first ones
assert.deepEqual(normalCover({ width: 2, length: 1, height: 'low' }, recipe), { type: 'low', size: [192, 96], heights: [-12, 84] });
assert.deepEqual(normalCover({ width: 1, length: 3, type: 'high', height: 2 }, recipe), { type: 'high', size: [96, 288], heights: [-12, 192] });
assert.deepEqual(normalCover({ width: 2, length: 2, type: 'floor', height: 1 }, recipe), { type: 'floor', size: [192, 192] });
const units = { type: 'block', size: [48, 8], heights: [20, 60] };
assert.deepEqual(normalCover(units, recipe), units);
assert.deepEqual(coverStart(recipe), { type: 'high', size: [96, 96], heights: [-12, 96] });
assert.deepEqual(floorStart(), { type: 'floor', size: [96, 96] });
assert.equal(coverMeshId(units), 'cover:48x8x20_60:block');
assert.equal(coverMeshId(floorStart()), 'cover:96x96:floor');

// ---- the handles: four sides and top and bottom for a block, four sides for a floor
assert.deepEqual(coverFaces(coverStart(recipe)).map(f => f[0]), ['-x', '+x', '-y', '+y', '-z', '+z']);
assert.deepEqual(coverFaces(floorStart()).map(f => f[0]), ['-x', '+x', '-y', '+y']);
const face = key => coverFaces(coverStart(recipe)).find(f => f[0] === key);

// ---- across: the size counts from the opposite side; `delta` is out from the piece
const block = coverStart(recipe);
assert.deepEqual(resizedCover(block, recipe, face('+x'), 130, 'tile'), { cover: { ...block, size: [192, 96] }, shift: 0 });
assert.deepEqual(resizedCover(block, recipe, face('+x'), 40, 'tile').cover.size, [96, 96]);       // under half a tile: none
// out on a low side: the corner moves back by what was added, so the far side stays
assert.deepEqual(resizedCover(block, recipe, face('-y'), 110, 'tile'), { cover: { ...block, size: [96, 192] }, shift: -96 });
assert.deepEqual(resizedCover(block, recipe, face('-x'), -48.4, 'off'), { cover: { ...block, size: [47.6, 96] }, shift: 48.4 });   // snap off: no rounding
assert.deepEqual(resizedCover(block, recipe, face('+y'), 30, 'fine').cover.size, [96, 120]);
assert.deepEqual(resizedCover(block, recipe, face('+y'), -80, 'fine').cover.size, [96, 24]);      // a step of 24 at least
assert.deepEqual(resizedCover(block, recipe, face('+x'), -500, 'tile').cover.size, [96, 96]);     // a tile at least
assert.deepEqual(resizedCover(block, recipe, face('+x'), -500, 'off').cover.size, [MIN_ACROSS, 96]);
assert.deepEqual(resizedCover(block, recipe, face('+x'), 5000, 'tile').cover.size, [53 * 96, 96]); // (Discord S26: past 16 tiles)
assert.deepEqual(resizedCover(block, recipe, face('+x'), 50000, 'tile').cover.size, [128 * 96, 96]); // the recipe's most
assert.deepEqual(resizedCover({ ...block, size: [128 * 96, 96] }, recipe, face('+x'), 300, 'off').cover.size, [128 * 96, 96]);
assert.deepEqual(resizedCover({ ...block, size: [127.5 * 96, 96] }, recipe, face('+x'), 300, 'tile').cover.size, [127.5 * 96, 96]);  // (a step past the cap: none)
// an invisible floor stops at its own most, 16 tiles (the Build makes it one actor a tile)
assert.deepEqual(resizedCover(floorStart(), recipe, ['+x', 0, 1], 50000, 'tile').cover.size, [16 * 96, 96]);
assert.deepEqual(resizedCover(floorStart(), recipe, ['+y', 1, 1], 50000, 'off').cover.size, [96, 16 * 96]);
assert.deepEqual([coverAcross(recipe, 'block'), coverAcross(recipe, 'high'), coverAcross(recipe, 'floor')], [128 * 96, 128 * 96, 16 * 96]);
assert.equal(coverAcross({ ...recipe, maxTiles: undefined, flatMaxTiles: undefined }, 'low'), 16 * 96);  // (an older recipe's 16)
// the distance moved is stepped (the custom geometry improvements plan, 3.2): a size off the steps keeps its offset
assert.deepEqual(resizedCover({ ...block, size: [50, 96] }, recipe, face('+x'), 30, 'fine').cover.size, [74, 96]);
assert.deepEqual(resizedCover({ ...block, size: [50, 96] }, recipe, face('+x'), -40, 'fine').cover.size, [26, 96]);
assert.deepEqual(resizedCover({ ...block, size: [50, 96] }, recipe, face('+x'), -100, 'fine').cover.size, [26, 96]);   // (the last step that keeps 8)

// ---- up and down: the distance moved in the snap's up steps (tile: levels of 64)
assert.deepEqual(resizedCover(block, recipe, face('+z'), 100, 'tile').cover.heights, [-12, 224]);
assert.deepEqual(resizedCover(block, recipe, face('+z'), 30, 'fine').cover.heights, [-12, 120]);
assert.deepEqual(resizedCover(block, recipe, face('+z'), -55.6, 'off').cover.heights, [-12, 40.4]);
const low = { ...block, type: 'low', heights: [-12, 84] };
assert.deepEqual(resizedCover(low, recipe, face('+z'), 90, 'tile').cover.heights, [-12, 148]);
assert.deepEqual(resizedCover(low, recipe, face('+z'), 20, 'fine').cover.heights, [-12, 108]);
// the bottom: out is down, in is up
assert.deepEqual(resizedCover(block, recipe, face('-z'), -100, 'tile').cover.heights, [52, 96]);       // up a level: two would pass the top
assert.deepEqual(resizedCover(block, recipe, face('-z'), 30, 'fine').cover.heights, [-36, 96]);
assert.deepEqual(resizedCover(block, recipe, face('-z'), -200, 'off').cover.heights, [96 - MIN_HIGH, 96]);   // never past the top
assert.deepEqual(resizedCover(block, recipe, face('+z'), -200, 'off').cover.heights, [-12, -12 + MIN_HIGH]);
assert.equal(resizedCover(block, recipe, face('+z'), 100, 'tile').shift, 0);
// the record handed in is left as it was
assert.deepEqual(block, coverStart(recipe));

// ---- a new cover type: heights on the old type's tile steps move to the new type's, any other stays
assert.deepEqual(retyped({ ...block, heights: [-12, 192] }, recipe, 'low').heights, [-12, 180]);
assert.deepEqual(retyped({ ...block, heights: [-12, 40] }, recipe, 'low').heights, [-12, 40]);
assert.deepEqual(retyped({ ...block, heights: [84, 192] }, recipe, 'block').heights, [84, 192]);
assert.deepEqual(retyped(low, recipe, 'high').heights, [-12, 96]);

// ---- words
assert.equal(lengthWords(96), '1 tile'); assert.equal(lengthWords(288), '3 tiles'); assert.equal(lengthWords(40), '40 units');
assert.equal(sizeWords([192, 96]), '2 × 1 tiles'); assert.equal(sizeWords([48, 96]), '48 × 96 units');

// a map piece Long War backs with hidden cover blocks (families.json's coverHelpers, KB-39): the piece panel's chip
assert.equal(patchBlocksNote(undefined, 'XComDestructibleActor_61'), null);
assert.equal(patchBlocksNote([], 'XComDestructibleActor_61'), null);
assert.deepEqual(patchBlocksNote([{ stream: 'patch_bar', actor: 'XComLevelActor_1', cover: 'high', tiles: [2, 2], pieces: ['XComDestructibleActor_61'] }],
                                 'XComDestructibleActor_61'),
                 { label: 'Long War cover block',
                   title: 'Long War backs this piece with a hidden cover block (high cover, 2 × 2 tiles) in patch_bar; it goes when the piece is deleted or moved' });
{
  const van = ['XComDestructibleActor_101', 'XComLevelActor_1'];
  const blocks = ['_25', '_26', '_40'].map(n => ({ stream: 'patch_bar', actor: `XComLevelActor${n}`, cover: 'high', tiles: [1, 1], pieces: van }));
  assert.deepEqual(patchBlocksNote(blocks, 'XComDestructibleActor_101'),
                   { label: 'Long War cover blocks · 3',
                     title: 'Long War backs this piece with 3 hidden cover blocks (high cover, 1 tile each) in patch_bar; each goes when every '
                       + 'piece it stands in is deleted or moved, and they stand in XComLevelActor_1 too' });
  // kinds of their own, and a wall a tile wide whose cover the mesh's name does not say
  const mixed = patchBlocksNote([{ stream: 'patch_a', actor: 'A', cover: null, tiles: [0, 1], pieces: ['P'] },
                                 { stream: 'patch_b', actor: 'B', cover: 'low', tiles: [1, 3], pieces: ['P', 'Q', 'R'] }], 'P');
  assert.equal(mixed.title, 'Long War backs this piece with 2 hidden cover blocks (cover, 1 tile wide; low cover, 1 × 3 tiles) in patch_a and '
                            + 'patch_b; each goes when every piece it stands in is deleted or moved, and they stand in Q and R too');
}
// ---- KB-4: the tiles a floor covers where it would land (cover_wiring.js placedFloorTop: coverTiles at the place it is
// asked for, through cover.js frameOf), whose centres' ground it is fitted over: at a place, turned, off the tile lines
{
  const { coverTiles } = await import('../web/cover.js');
  // a frame as frameOf gives one for a piece whose corner's floor is at (x0, y0, z), turned `quarters` about it
  const frame = (x0, y0, z, quarters = 0) => {
    const [c, s] = [[1, 0], [0, 1], [-1, 0], [0, -1]][quarters % 4];
    return { at: (u, v, w = 0) => [x0 + c * u - s * v, y0 + s * u + c * v, z + w],
             local: (x, y, h) => [c * (x - x0) + s * (y - y0), -s * (x - x0) + c * (y - y0), h - z] };
  };
  const carried = (c, f) => coverTiles(c, f, [0, 0, 0], recipe).tiles.filter(t => t.carried).map(t => t.centre);
  const two = { type: 'floor', size: [192, 96] };
  assert.deepEqual(carried(two, frame(960, 480, 64)), [[1008, 528], [1104, 528]]);
  assert.deepEqual(carried(two, frame(960, 480, 64, 1)), [[912, 528], [912, 624]]);          // turned a quarter: along y, back along x
  assert.deepEqual(carried(two, frame(990, 500, 64)), [[1008, 528], [1104, 528]]);           // 30 off the lines: the same centres
  assert.deepEqual(carried({ type: 'floor', size: [150, 96] }, frame(1020, 480, 64)), [[1104, 528]]);  // off them: one centre
  assert.deepEqual(carried({ type: 'floor', size: [60, 60] }, frame(1010, 490, 64)), []);    // none: the tile under its middle
}
console.log('cover_test: ok');
