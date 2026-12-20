// The material view's rules (web/material_view_rules.js; stage L4b): a draft's edit from the server's reading of
// pictures, a picture put on a slot or cleared, the request the routes take, what Save sends, the repeat dragged by a
// sample's dot under the Snap setting (Snap off: nothing rounded) or typed, and the panel's words. The reading itself is
// the server's (material_reading.py, tested by test_material_reading.py): no rule here is also on the Python side.
// Run: node tools/viewer/tests/material_view_test.mjs
import assert from 'node:assert/strict';
import { PICTURES_AT_ONCE, batchRefusal, changesOf, dirtyOf, drawnKey, editFromReading, editFromRecord, greenWords, hexTint, isPicture, pictureLine, readingRows,
         framedView, repeatDragged, repeatTyped, repeatWords, requestOf, sizeChoices, tilesWords, tintHex, usesLine, usesShort,
         valueTyped, weightWords, withPicture, withoutPicture } from '../web/material_view_rules.js';

// ---- a draft from a reading: each role's picture, the green read, a name
const reading = {
  rows: [{ key: 'u1', fileName: 'Brick_BaseColor.png', kind: 'png', width: 2048, height: 2048, role: 'colour', by: 'name', why: 'its name ends BaseColor: a colour picture' },
         { key: 'u2', fileName: 'Brick_NormalGL.png', kind: 'png', width: 2048, height: 2048, role: 'normal', by: 'name', why: 'its name ends NormalGL: a normal map' },
         { key: 'u3', fileName: 'Brick_Roughness.jpg', kind: 'jpg', width: 1500, height: 1500, role: 'shine', roughness: true, by: 'name', why: 'its name ends Roughness' },
         { key: 'u4', fileName: 'Brick_AO.png', left: 'left out: an ambient-occlusion picture is baked by the game\'s light' },
         { key: 'u5', fileName: 'notes.gif', refused: { code: 'picture-kind', words: 'it is a GIF', remedy: 'save it as a PNG' } }],
  roles: { colour: 'u1', normal: 'u2', shine: 'u3' }, roughness: true,
  normal: { green: 'opengl', by: 'name', why: 'its file name, Brick_NormalGL, says OpenGL' }, name: 'Brick',
};
const draft = editFromReading(reading);
assert.equal(draft.name, 'Brick');
assert.deepEqual(Object.keys(draft.pictures), ['colour', 'normal', 'shine']);
assert.deepEqual(draft.pictures.colour, { upload: 'u1', fileName: 'Brick_BaseColor.png', kind: 'png', width: 2048, height: 2048, why: 'its name ends BaseColor: a colour picture', by: 'name' });
assert.deepEqual(draft.normal, { green: 'opengl', by: 'name' });
assert.equal(draft.roughness, true);
assert.deepEqual([draft.repeat, draft.mapping, draft.surface], [[192, 192], 'tile', 'stone']);
assert.deepEqual(readingRows(reading).map(r => r.mark), ['ok', 'ok', 'ok', 'none', 'bad']);
assert.match(readingRows(reading)[2].words, /^Shine \(roughness, turned over\): its name ends Roughness$/);
assert.equal(readingRows(reading)[4].words, 'Not read: it is a GIF. Save it as a PNG.');
assert.match(greenWords(draft.normal, reading.normal.why), /^Green: OpenGL \(turned once\); its name says so: /);
assert.equal(greenWords({ green: 'directx', by: 'given' }), 'Green: DirectX, the game\'s; chosen here');

// ---- the request: uploads by token, kept pictures by role; nothing drawn twice for a repeat change
const request = requestOf(draft);
assert.deepEqual(request.pictures, { colour: { upload: 'u1' }, normal: { upload: 'u2' }, shine: { upload: 'u3' } });
assert.deepEqual(request.fields, { repeat: [192, 192], mapping: 'tile', surface: 'stone', sizes: {}, values: {}, roughness: true, normal: { green: 'opengl', by: 'name' } });
assert.equal(drawnKey({ ...draft, repeat: [96, 96], mapping: 'along', surface: 'metal' }), drawnKey(draft));
assert.notEqual(drawnKey({ ...draft, normal: { green: 'directx', by: 'given' } }), drawnKey(draft));
assert.notEqual(drawnKey({ ...draft, sizes: { colour: [512, 512] } }), drawnKey(draft));
assert.equal(dirtyOf(null, draft), true);        // (a draft never saved)

// ---- a picture on a slot: its size chosen before let go, a mask in place of the greys, Clear
let e = withPicture({ ...draft, sizes: { colour: [512, 512] } }, 'colour', { upload: 'u9', fileName: 'b.png', width: 512, height: 512 });
assert.deepEqual([e.pictures.colour.upload, e.sizes.colour], ['u9', undefined]);
e = withPicture(draft, 'mask', { upload: 'm', fileName: 'mask.png' });
assert.deepEqual(Object.keys(e.pictures).sort(), ['colour', 'mask', 'normal']);
assert.equal(e.roughness, false);
e = withPicture(e, 'glow', { upload: 'g', fileName: 'glow.png' });
assert.deepEqual(Object.keys(e.pictures).sort(), ['colour', 'glow', 'normal']);
assert.equal(withoutPicture(draft, 'colour'), draft);       // (the colour stays: a material needs it)
e = withoutPicture(draft, 'normal');
assert.deepEqual([e.pictures.normal, e.normal], [undefined, null]);
assert.equal(withoutPicture(draft, 'shine').roughness, false);
e = withPicture(draft, 'normal', { upload: 'n2', fileName: 'n_dx.png' }, { normal: { green: 'directx', by: 'name' } });
assert.deepEqual(e.normal, { green: 'directx', by: 'name' });

// ---- a saved one: its edit, what Save sends
const page = { name: 'Limewash', tags: ['Desert'], licence: 'CC0', credits: null,
               fields: { pictures: { colour: 'colour.png' }, repeat: [192, 192], mapping: 'tile', surface: 'plaster', sizes: {}, values: {} },
               pictures: { colour: { file: 'colour.png', kind: 'png', width: 1024, height: 1024, sha256: 'ab' } } };
const base = editFromRecord(page);
assert.deepEqual(base.pictures.colour, { kept: true, fileName: 'colour.png', kind: 'png', width: 1024, height: 1024, sha256: 'ab' });
assert.deepEqual(changesOf(base, base), {});
assert.equal(dirtyOf(base, base), false);
assert.deepEqual(changesOf(base, { ...base, name: 'Lime' }), { changes: { name: 'Lime' } });
const moved = changesOf(base, { ...base, repeat: [288, 288] });
assert.deepEqual([moved.changes, moved.pictures, moved.fields.repeat], [undefined, { colour: { kept: true } }, [288, 288]]);
// (KB-168) a picture put on a saved one's slot from the reading of it (its row's token is its `key`, as the reading
// says it and as a drop on the view or on a slot passes it): the picture sent, never the saved one kept; a role the
// saved one has no picture for taken the same way
{
  const row = { key: 'u7', fileName: 'Limewash_64.png', kind: 'png', width: 64, height: 64, role: 'colour', by: 'name', why: 'its name' };
  const replaced = withPicture(base, 'colour', row);
  assert.deepEqual([replaced.pictures.colour.upload, replaced.pictures.colour.kept, replaced.pictures.colour.width], ['u7', undefined, 64]);
  assert.deepEqual(changesOf(base, replaced).pictures, { colour: { upload: 'u7' } });
  assert.equal(dirtyOf(base, replaced), true);
  const added = withPicture(base, 'normal', { key: 'u8', fileName: 'Limewash_nrm.png', role: 'normal' }, { normal: { green: 'directx', by: 'name' } });
  assert.deepEqual(changesOf(base, added).pictures, { colour: { kept: true }, normal: { upload: 'u8' } });
  // (a picture put is always one sent: a row with no token is a fault, never taken as the saved one kept)
  assert.throws(() => withPicture(base, 'normal', { fileName: 'n.png' }), /sent/);
}

// ---- the repeat: the dot dragged, Snap off continuous and never rounded, Snap on by its step from where it was
assert.deepEqual(repeatDragged([192, 192], [24.5, 3], 0), [216.5, 216.5]);
assert.deepEqual(repeatDragged([192, 192], [24.5, 3], 0, false), [216.5, 195]);
assert.deepEqual(repeatDragged([192, 192], [30, 5], 24), [216, 216]);
assert.deepEqual(repeatDragged([200, 100], [30, 5], 24), [224, 112]);          // (an offset kept: steps from where it was)
assert.deepEqual(repeatDragged([192, 192], [10, 70], [96, 64], false), [192, 256]);
assert.deepEqual(repeatDragged([192, 192], [-500, 0], 24), [24, 24]);           // (never under a step)
assert.deepEqual(repeatDragged([192, 192], [-500, 0], 0), [1, 1]);
assert.deepEqual(repeatTyped([192, 96], 0, '288'), [288, 144]);
assert.deepEqual(repeatTyped([192, 96], 1, '100.5', false), [192, 100.5]);
assert.equal(repeatTyped([192, 96], 0, 'x'), null);
assert.equal(repeatTyped([192, 96], 0, '-3'), null);
assert.equal(repeatWords([216, 216]), '216 × 216 units, 2.25 tiles');
assert.equal(repeatWords([192, 96]), '192 × 96 units, 2 × 1 tile');
assert.equal(tilesWords(96), '1 tile');
assert.equal(valueTyped('shine', '1.4'), 1);
assert.equal(valueTyped('glow', '3.25'), 3.25);
assert.equal(valueTyped('glow', ''), null);
assert.equal(tintHex([1, 0.5, 0]), '#ff8000');
assert.deepEqual(hexTint('#ff8000'), [1, 0.502, 0]);

// ---- the panel's words
assert.equal(pictureLine({ fileName: 'brick.png', width: 2048, height: 2048 }, [1024, 1024]), 'brick.png · 2048 × 2048 → 1024 × 1024');
assert.equal(pictureLine({ fileName: 'r.jpg', width: 1500, height: 1500 }, [512, 512], true), 'r.jpg · 1500 × 1500 → 512 × 512, resampled · turned over into shine');
const choices = [{ size: [1024, 1024], memory: 699064, disk: 300000 }, { size: [512, 512], memory: 174776, disk: 80000 },
                 { size: [256, 256], memory: 43704, disk: 20000 }, { size: [128, 128], memory: 10936, disk: 5000 }];
assert.deepEqual(sizeChoices(choices, [512, 512]).map(c => [c.label, c.cost, c.on]), [['256', '0.04 MB', false], ['512', '0.17 MB', true], ['1024', '0.67 MB', false]]);
const uses = [{ use: 'wall', works: true }, { use: 'floor', works: true }, { use: 'ground', works: true }, { use: 'slot', works: true }];
assert.equal(usesLine(uses), "It goes on walls, floors and roofs, ground and models' slots.");
assert.equal(usesLine([{ use: 'wall', works: false, words: 'walls break' }, { use: 'ground', works: true }]), 'It goes on ground; not yet on walls (walls break).');
assert.equal(usesShort(uses), 'walls, floors, ground, models');
const w = weightWords({ disk: 1.5 * 2 ** 20, memory: 1.7 * 2 ** 20, instances: 1,
                         textures: [{ role: 'colour', size: [1024, 1024], bytes: 699064, disk: 300000 }] });
assert.equal(w.short, '1.5 MB · about 1.7 MB in game');
assert.equal(w.rows[0].what, 'Colour 1024 × 1024');
assert.equal(w.rows.at(-1).what, '1 material instance');
// (KB-191) more pictures dropped together than the server reads at once: refused before any is sent, the limit said
assert.equal(batchRefusal(PICTURES_AT_ONCE), null);
assert.match(batchRefusal(PICTURES_AT_ONCE + 12), new RegExp(`^${PICTURES_AT_ONCE + 12} pictures dropped together: the editor reads at most ${PICTURES_AT_ONCE} at once, and none was sent`));
assert.equal(isPicture({ name: 'a.PNG' }), true);
assert.equal(isPicture({ name: 'crate.glb' }), false);
assert.equal(isPicture({ name: 'bundle.zip' }), false);
for (const words of [usesLine(uses), readingRows(reading).map(r => r.words).join(' ')]) assert.ok(!/untried/i.test(words));
// ---- Frame: the samples in the part of the view the panel leaves
{
  const corners = [];
  for (const a of [-380, 380]) for (const b of [-260, 260]) for (const c of [-220, 240]) corners.push([a, b, c]);
  const onScreen = (f, width, aspect) => {
    const tanX = Math.tan(25 * Math.PI / 180) * aspect;
    return corners.map(([a, b]) => width / 2 * (1 + (a - f.shift) / ((f.distance - b) * tanX)));
  };
  const wide = framedView({ width: 1600, covered: 0, fov: 50, aspect: 1.6, corners, least: 1150 });
  assert.deepEqual(wide, { distance: 1150, shift: 0 });            // (a wide view with no panel: as it was)
  const narrow = framedView({ width: 800, covered: 312, fov: 50, aspect: 800 / 700, corners, least: 1150 });
  const xs = onScreen(narrow, 800, 800 / 700);
  // (every corner in the part the panel leaves, with a twentieth of it to spare on each side)
  assert.ok(Math.min(...xs) >= 0.05 * 488 - 1e-6 && Math.max(...xs) <= 488 - 0.05 * 488 + 1e-6, xs);
  assert.ok(narrow.distance > 1150 && narrow.shift > 0, narrow);
  // (a panel wider than two thirds of the view: a third of it kept for the samples)
  const most = framedView({ width: 600, covered: 590, fov: 50, aspect: 1, corners, least: 1150 });
  assert.ok(Math.max(...onScreen(most, 600, 1)) <= 200 + 1e-6, most);
}
console.log('material_view_test: ok');
