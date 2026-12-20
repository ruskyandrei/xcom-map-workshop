// A project whose only edit is one field, including a hole left by a removed plane.
import assert from 'node:assert/strict';
import { sortState, stateKey } from '../web/project.js';
import { readableEdits } from '../web/project_open.js';
import { starterAssignment, emptyPaint, validPaintRecords } from '../web/surface_paint.js';
import { withStroke } from '../web/ground_brush.js';

const source = { sha256: '0'.repeat(64) }, base = { schemaVersion: 26, source, blankBase: { game: 'lwr' }, overrides: [], added: [] };
const field = starterAssignment(source), doc = { ...base, starterSurface: field };
assert.ok(readableEdits(doc));
assert.ok(!readableEdits({ ...doc, schemaVersion: 25 }));
assert.ok(!readableEdits({ ...doc, source: { sha256: '1'.repeat(64) } }));
assert.ok(!readableEdits({ ...doc, blankBase: null }));
const key = state => stateKey(sortState(state));
const assigned = key(doc);
assert.notEqual(assigned, key(base));
const op = { op: 'fill', layer: 'earth', clip: { bounds: [-2112, -1344, 480, 384], excluded: [[-2112, -1344, -1248, -480]] } };
field.surfacePaint = withStroke(null, op);
assert.ok(readableEdits(doc));
assert.notEqual(key(doc), assigned);
assert.deepEqual(sortState(doc).starterSurface, field);
assert.ok(!('starterSurface' in sortState({ ...base, starterSurface: null })));
const refill = withStroke(field.surfacePaint, { ...op, clip: { bounds: op.clip.bounds } });
assert.equal(refill.surfaces[0].strokes.length, 2);
assert.ok(!validPaintRecords([], { surfacePaint: emptyPaint() }));
op.clip.excluded = [[0, 0, 0, 0]];
assert.ok(!readableEdits(doc));
