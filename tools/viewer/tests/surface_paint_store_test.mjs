// A painted copy travels through the project, prefab and clipboard state without sharing edits.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { changedSince } from '../web/build_light_rules.js';
import { CARRIED_KEY, CARRIED_MAX, CARRIED_WORDS, keepPaintedCut, packCarried, unpackCarried } from '../web/carried_clip.js';
import { pivotedToCorner } from '../web/made_free.js';
import { mirroredMade } from '../web/made_mirror.js';
import { PIECE_FIELDS, optionsOf, recordOf, stateOfRoot } from '../web/piece_records.js';
import { newPrefab } from '../web/prefabs.js';
import { sortState, stateKey, validAdded, validOverride } from '../web/project.js';
import { readableEdits } from '../web/project_open.js';
import { emptyPaint, paintFits, paintTarget, transformedPaint, validPaintRecords } from '../web/surface_paint.js';

const { piece, refused } = JSON.parse(readFileSync(new URL('./surface_paint_cases.json', import.meta.url)));
const record = { ...piece, id: 'ground' }, state = added => stateKey(sortState({ added: [added], overrides: [] }));
const source = { map: 'Example', sha256: 'a'.repeat(64) };
const { surfacePaint: paint, generated } = piece;
const { surfacePaint: _, ...reset } = record;
assert.ok(validAdded(record));
assert.ok(validAdded(reset));
assert.equal(validOverride({ target: piece.from, surfacePaint: paint, deleted: true }), false);
assert.ok(readableEdits({ source, schemaVersion: 25, added: [record] }));
assert.equal(readableEdits({ source, schemaVersion: 24, added: [record] }), false);
assert.ok(readableEdits({ source, schemaVersion: 24, added: [reset] }));
assert.notEqual(state(record), state(reset));
const movedTip = structuredClone(record);
movedTip.surfacePaint.surfaces[0].strokes[1].paths[0][0][0] += 0.0005;
assert.deepEqual([...changedSince({ added: [movedTip] }, { added: [record] })], ['added|' + piece.actor]);
assert.ok(PIECE_FIELDS.has('surfacePaint'), 'Reset cannot restore an unknown field from prefab metadata');
assert.ok(paintTarget(generated));
const draft = emptyPaint();
assert.equal(validPaintRecords([{ generated, surfacePaint: draft }]), false);
draft.surfaces[0].strokes = structuredClone(paint.surfaces[0].strokes);
assert.deepEqual(draft, paint);
draft.surfaces[0].palette.layers[0].slot = 'other';
assert.deepEqual(emptyPaint().surfaces[0].palette, paint.surfaces[0].palette);

// Read an added piece, build both forms of its record again, mutate the copy, then reset it.
const options = optionsOf(record);
const placed = stateOfRoot({ source: { added: options } });
const unit = { ...piece, state: placed };
assert.deepEqual(recordOf({ ...unit, id: record.id }), record);
const prefabPiece = recordOf(unit, 'prefab');
const prefab = newPrefab('test', 'Painted patch', { pieces: [prefabPiece], tiles: [8, 8] });
assert.equal(prefab.schemaVersion, 13);
assert.deepEqual(prefab.pieces[0], piece);
placed.surfacePaint.surfaces[0].strokes[1].paths[0][0][0] = 0;
assert.equal(paint.surfaces[0].strokes[1].paths[0][0][0], -16.25);
assert.deepEqual(options.surfacePaint, paint);
assert.deepEqual(prefabPiece.surfacePaint, paint);
delete placed.surfacePaint;
assert.deepEqual(recordOf({ ...unit, id: record.id }), reset);

const clip = { pieces: [piece], pivot: [0, 0, 0], id: 'road' };
const { text } = packCarried(clip);
assert.equal(JSON.parse(text).format, 2);
assert.equal(unpackCarried(text).doc.pieces.length, 1);
assert.deepEqual(unpackCarried(text).doc.pieces[0], piece);
assert.equal(unpackCarried(JSON.stringify({ ...JSON.parse(text), format: 1 })).error, CARRIED_WORDS.otherFormat);
assert.ok(unpackCarried(' '.repeat(CARRIED_MAX + 1)).error);
for (const [keys, value] of refused) {
  const bad = structuredClone(record);
  keys.slice(0, -1).reduce((o, k) => o[k], bad)[keys.at(-1)] = value;
  assert.equal(validAdded(bad), false, keys.join('.'));
  const carried = packCarried({ ...clip, pieces: [bad] });
  assert.ok(unpackCarried(carried.text).error, keys.join('.'));
}
assert.equal(keepPaintedCut(clip, () => false), null, 'session quota refusal leaves the source intact');
assert.equal(keepPaintedCut({ ...clip, words: 'x'.repeat(CARRIED_MAX) }, assert.fail), null);
assert.equal(keepPaintedCut({ ...clip, left: ['missing'] }, assert.fail), null);
assert.equal(keepPaintedCut(clip, (k, v) => k === CARRIED_KEY && v === text), text);

const pivot = pivotedToCorner('ground', generated.ground);
const moved = transformedPaint(paint, pivot);
assert.deepEqual(moved.surfaces[0].strokes[0].clip.bounds, [0, 0, 768, 768]);
assert.deepEqual(moved.surfaces[0].strokes[1].paths[0][0], [8.25, 24]);
assert.deepEqual(moved.surfaces[0].strokes[2].clip.bounds, [24.5, 6, 216.5, 204]);
for (const axis of [0, 1, 2]) {
  const mirrored = transformedPaint(paint, { axis });
  const result = mirroredMade(generated, axis);
  assert.ok(validPaintRecords([{ surfacePaint: mirrored, generated: result.generated }]));
  assert.deepEqual(transformedPaint(mirrored, { axis }), paint);
  assert.equal(mirrored.surfaces[0].strokes[1].turn, axis < 2 ? -17.5 : 17.5);
  if (axis === 0) assert.deepEqual(mirrored.surfaces[0].strokes[0].clip.bounds, [-743.5, 36, 24.5, 804]);
  if (axis === 1) assert.deepEqual(mirrored.surfaces[0].strokes[1].paths[0][0], [-16.25, -60]);
  if (axis === 2) assert.deepEqual(mirrored, paint);
}
const heavy = structuredClone(piece);
heavy.surfacePaint.surfaces[0].strokes = Array(10_001).fill(paint.surfaces[0].strokes[0]);
assert.ok(validPaintRecords([heavy]));
assert.equal(validPaintRecords([heavy, heavy]), false);
const root = { userData: { source: { added: heavy } } };
const roots = new Map([[1, root]]);
assert.equal(paintFits(roots, [heavy]), false, 'duplicating a large piece can exceed the document limit');
assert.equal(paintFits(roots, [heavy], { replace: [root] }), true);
root.userData.deleted = true;
assert.equal(paintFits(roots, [heavy]), true);
assert.equal(paintFits(roots, [heavy], { kept: [heavy] }), false);
console.log('surface_paint_store: ok');
