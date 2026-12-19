// The asset view's Tiles view (web/asset_tiles_view.js forecastCells): a forecast's tiles as Tactical Preview's
// overlay draws them: ground tiles at the model's foot, a floor on the model at its height, another storey's tile with
// no floor left out, each side's cover a face toward the side it is taken from, a gap marked.
// Run: node tools/viewer/tests/asset_tiles_view_test.mjs
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';

// the module draws with three.js only in createTilesView: a stand-in is enough for its cells
registerHooks({ resolve: (s, c, next) => (s === 'three' || s.endsWith('tactical_overlay.js')
  ? { url: 'data:text/javascript,export const createTacticalOverlay = () => ({})', shortCircuit: true } : next(s, c)) });
const { TURN_WORDS, forecastCells } = await import('../web/asset_tiles_view.js');

const f = { corner: [-96, -192, 49], rows: [
  { tile: [2, 2, 0], at: [144, 48, 52], filled: true, partly: false, floor: false, onModel: false },
  { tile: [1, 2, 0], at: [48, 48, 50], filled: false, partly: false, floor: true, onModel: false, cover: { '+X': 'high' } },
  { tile: [3, 1, 0], at: [240, -48, 50], filled: false, partly: false, floor: true, onModel: false, gaps: ['+Y'] },
  { tile: [2, 2, 1], at: [144, 48, 146], filled: false, partly: true, floor: false, onModel: false },
  { tile: [2, 3, 2], at: [144, 144, 178], filled: false, partly: false, floor: true, onModel: true, cover: { '-Y': 'low' } }] };
const { grid, rows, cells } = forecastCells(f);
assert.deepEqual(grid, { corner: [-96, -192, 49], size: [96, 96, 64] });
assert.deepEqual([...rows.keys()], ['2,2,0', '1,2,0', '3,1,0', '2,3,2']);
assert.deepEqual(rows.get('2,2,0').location, [144, 48, 50]);
assert.deepEqual(rows.get('2,3,2').location, [144, 144, 178]);
assert.deepEqual(rows.get('1,2,0').faces, [{ direction: [1, 0], height: 'high', face: '+X' }]);
assert.deepEqual(cells.map(c => [c.filled, c.partly, c.floor, c.gap]), [[true, false, false, false], [false, false, false, false],
                                                                         [false, false, false, true], [false, false, true, false]]);
assert.deepEqual(cells[3].faces, [{ direction: [0, -1], height: 'low', face: '-Y' }]);
assert.equal(forecastCells({ none: true }), null);
assert.equal(forecastCells(null), null);
assert.deepEqual(TURN_WORDS, ['0°', '90°', '180°', '270°']);
console.log('asset tiles view: ok');
