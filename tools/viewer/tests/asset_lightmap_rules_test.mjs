// The asset view's Lightmap view (web/asset_lightmap_rules.js; stage L3b): the edges where a chart ends, each vertex's
// texels for the checker, the words and the Notes' lines from the Build's counts.
// Run: node tools/viewer/tests/asset_lightmap_rules_test.mjs
import assert from 'node:assert/strict';
import { buildNotes, chartEdges, lightmapWords, texelArrays } from '../web/asset_lightmap_rules.js';

// a square of two triangles (corners in the page's order), sharing the diagonal
const positions = new Float32Array([0, 0, 0, 1, 0, 0, 1, 0, 1, /**/ 0, 0, 0, 1, 0, 1, 0, 0, 1]);
const one = { cuts: new Uint16Array([0, 0]), none: 65535, uvs: new Float32Array([0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1]) };
const joined = chartEdges(positions, one, [[8, 8]]);
assert.equal(joined.inner, 1, 'the diagonal is inside one chart');
assert.equal(joined.boundary, 4, 'the square\'s four sides end it');
assert.equal(joined.segments.length, 4 * 6);
// the second triangle laid apart in the lightmap: the diagonal ends two charts
const apart = { ...one, uvs: new Float32Array([0, 0, 0.4, 0, 0.4, 0.4, 0.6, 0.6, 1, 1, 0.6, 1]) };
assert.deepEqual([chartEdges(positions, apart, [[8, 8]]).inner, chartEdges(positions, apart, [[8, 8]]).boundary], [0, 5], 'the diagonal drawn once');
// two meshes of the Build's: their shared edge ends both
const two = { ...one, cuts: new Uint16Array([0, 1]) };
assert.equal(chartEdges(positions, two, [[8, 8], [8, 8]]).inner, 0);
// a triangle in no mesh (no area at this scale) draws nothing
assert.equal(chartEdges(positions, { ...one, cuts: new Uint16Array([0, 65535]) }, [[8, 8]]).boundary, 3);

// each vertex its coordinates and its mesh's texels (0 in no mesh: the checker's own colour)
const t = texelArrays({ ...one, cuts: new Uint16Array([0, 65535]) }, [[16, 32]]);
assert.deepEqual([...t.size.slice(0, 2)], [16, 32]);
assert.deepEqual([...t.size.slice(6, 8)], [0, 0]);
assert.deepEqual([...t.uv.slice(2, 4)], [1, 0]);

// the words: its density, charts, meshes and texels
const record = { density: 0.4, cuts: [{ rect: [40, 80] }, { rect: [16, 16] }], counts: { charts: 7 } };
assert.equal(lightmapWords(record, { boundary: 12 }), 'Lightmap at 0.4 texels a unit: 7 charts, 2 meshes, 40 × 80, 16 × 16 texels (3,456 in all); 12 chart edges drawn');
assert.match(lightmapWords(null), /working out/);
// the Notes: corners joined into vertices, meshes cut
assert.deepEqual(buildNotes(null), []);
assert.deepEqual(buildNotes({ corners: 36, vertices: 36, meshes: 1 }), []);
const notes = buildNotes({ corners: 36000, vertices: 9100, meshes: 3 });
assert.match(notes[0], /joins its 36,000 corners into 9,100 vertices/);
assert.match(notes[1], /cuts it into 3 meshes/);
console.log('asset_lightmap_rules_test: ok');
