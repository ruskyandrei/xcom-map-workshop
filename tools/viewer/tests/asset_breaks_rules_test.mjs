// The asset view's Breaking fold and Wreck view, pure (web/asset_breaks_rules.js; stage B2): what the edit's breaks
// becomes for each choice, the hit points typed and a wreck's place against the model on the shared cases with the
// server (break_cases.json: test_asset_break_page.py holds asset_breaks.py and model_wrecks.py to the same), the presets
// as the fold lists them (only those offered, on shared cases too), a blast's warning, its rings and the tiles they reach, the fold's
// line, the weight the presets add, the cover words and a placed model's words; the edit's change and the Bake
// preview's request carrying the break.
// Run: node tools/viewer/tests/asset_breaks_rules_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { brokenControls, brokenNext, brokenWhy } from '../web/asset_breaks_rules.js';
import { validAdded } from '../web/project.js';
import { pieceState, recordFields, stateOf } from '../web/piece_records.js';
import { blastWarning, burnsOf, coverWords, foldValue, hitPointsTyped, leftOf, leftOutWords, movedOffset, offsetOf, offsetRecord, offsetWords,
         placedRings, placedWords, presetLists, presetRowShown, presetsWeight, ringsOf, shadowOf, sizedOffset, tilesReached, tilesWords, turnedOffset, usesOf, withBlast, withBurns,
         withEffect, withHitPoints, withLeft, withOffset, withShadow, withWreck, wreckPoint, wreckPose } from '../web/asset_breaks_rules.js';
import { changesOf, dirtyOf, editOf } from '../web/asset_view_rules.js';
import { bakeRequest, staleReasons } from '../web/asset_bake_rules.js';

const cases = JSON.parse(readFileSync(new URL('./break_cases.json', import.meta.url), 'utf8'));
const near = (a, b, what) => a.forEach((v, i) => assert.ok(Math.abs(v - b[i]) < 1e-9, `${what}: ${a} against ${b}`));

// ---- the shared cases: hit points typed, and a wreck's point under its offset (model_wrecks.placed)
for (const [text, want] of cases.hitPoints) assert.equal(hitPointsTyped(text), want, `hit points ${JSON.stringify(text)}`);
for (const c of cases.offsets) {
  const o = offsetOf({ wreckOffset: c.offset });
  near(wreckPoint(o, c.point), c.expected, JSON.stringify(c.offset));
  // (the page's drawing of it: three.js's turn about its up (y) the other way round, game x, y, z on its x, z, y)
  const p = wreckPose(o), [x, y, z] = [c.point[0] * p.scale, c.point[2] * p.scale, c.point[1] * p.scale];
  const cy = Math.cos(p.turnY), sy = Math.sin(p.turnY);
  const page = [cy * x + sy * z + p.position[0], y + p.position[1], -sy * x + cy * z + p.position[2]];
  near([page[0], page[2], page[1]], c.expected, `page ${JSON.stringify(c.offset)}`);
}
assert.equal(hitPointsTyped('5000', 4000), null);
// (the placements that use a model, its wreck's too: asset_exchange.users_among holds saved work to the same cases)
for (const [aid, want] of Object.entries(cases.uses.counts)) {
  assert.equal(usesOf(cases.uses.placed, aid, id => cases.uses.records[id] ?? null), want, `uses of ${aid}`);
}

// ---- what is left, and the edits of each choice
assert.equal(leftOf(null), 'whole');
assert.equal(leftOf({ hitPoints: 5 }), 'nothing');
assert.equal(leftOf({ hitPoints: 5, wreck: { asset: 'w', revision: 1 } }), 'wreck');
const full = { hitPoints: 40, wreck: { asset: 'w', revision: 2 }, wreckOffset: { turn: 10 }, effect: 'sparks', blast: 'car', burnsFirst: false };
assert.equal(withLeft(full, 'whole', 90), null);
assert.deepEqual(withLeft(full, 'nothing', 90), { hitPoints: 40, effect: 'sparks', blast: 'car', burnsFirst: false });
assert.deepEqual(withLeft(null, 'nothing', 90), { hitPoints: 90 });
assert.deepEqual(full.wreckOffset, { turn: 10 });                        // (never changed in place)
assert.deepEqual(withWreck(null, { asset: 'x', revision: 3 }, 90), { hitPoints: 90, wreck: { asset: 'x', revision: 3 } });
assert.equal(withWreck(full, { asset: 'x', revision: 1 }, 90).wreckOffset, undefined);       // (another wreck: pivot on pivot)
assert.deepEqual(withWreck(full, { asset: 'w', revision: 4 }, 90).wreckOffset, { turn: 10 });  // (the same one keeps it)
assert.equal(withHitPoints(full, 12).hitPoints, 12);
assert.equal(withEffect(full, null).effect, undefined);
assert.equal(withEffect({ hitPoints: 1 }, 'metal').effect, 'metal');
// (a blast's burns first: the preset's own unless set otherwise; another blast goes back to its own)
const car = { name: 'car', burns: true }, small = { name: 'small', burns: false };
assert.equal(burnsOf({ hitPoints: 1, blast: 'car' }, car), true);
assert.equal(burnsOf(full, car), false);
assert.equal(burnsOf({ hitPoints: 1 }, car), false);
assert.equal(withBurns({ hitPoints: 1, blast: 'car' }, true, car).burnsFirst, undefined);
assert.equal(withBurns({ hitPoints: 1, blast: 'car' }, false, car).burnsFirst, false);
assert.equal(withBurns({ hitPoints: 1, blast: 'small' }, true, small).burnsFirst, true);
assert.equal(withBlast(full, 'small').burnsFirst, undefined);
assert.deepEqual(withBlast(full, null), { hitPoints: 40, wreck: { asset: 'w', revision: 2 }, wreckOffset: { turn: 10 }, effect: 'sparks' });
// (the baked shadow: none kept, kept the default and no field)
assert.equal(shadowOf(null), 'kept');
assert.equal(withShadow({ hitPoints: 1 }, 'none').bakedShadow, 'none');
assert.equal('bakedShadow' in withShadow({ hitPoints: 1, bakedShadow: 'none' }, 'kept'), false);

// ---- the offset: moved, turned (kept from -180 up to 180), sized (in the store's range), written with its parts only
const o0 = offsetOf(null);
assert.deepEqual(o0, { move: [0, 0, 0], turn: 0, size: 1 });
assert.equal(offsetRecord(o0), undefined);
assert.equal(offsetWords(o0), 'pivot on pivot');
assert.deepEqual(offsetRecord(movedOffset(o0, [12.25, 0, -3.5])), { move: [12.25, 0, -3.5] });       // (never rounded)
for (const [from, by, to] of [[170, 20, -170], [-170, -20, 170], [0, 360, 0], [45, -45, 0], [179.5, 0.5, -180], [10, 7.3, 17.3]]) {
  assert.ok(Math.abs(turnedOffset({ ...o0, turn: from }, by).turn - to) < 1e-9, `${from} + ${by}`);
}
assert.equal(sizedOffset(o0, 1e-4).size, 0.01);
assert.equal(sizedOffset(o0, 500).size, 100);
assert.equal(sizedOffset(o0, 0.8125).size, 0.8125);
assert.deepEqual(withOffset({ hitPoints: 1, wreck: { asset: 'w', revision: 1 } }, { move: [0, 0, 0], turn: 15, size: 1 }).wreckOffset, { turn: 15 });
assert.equal('wreckOffset' in withOffset(full, o0), false);
assert.equal(offsetWords({ move: [1.25, 0, 0], turn: -30, size: 0.8 }), 'moved 1.3, 0, 0, turned -30°, sized × 0.8');

// ---- the presets as the fold lists them: only those offered, none other named but the one the record holds
const rows = [{ name: 'small', label: 'Small', offered: false, radius: 96, damage: 3 },
              { name: 'car', label: 'Car', offered: true, radius: 165, damage: 6, reach: 285, blasts: [{ radius: 165, damage: 6, offset: [-120, 0, 0] }, { radius: 165, damage: 6, offset: [120, 0, 0] }], burns: true },
              { name: 'large', label: 'Large', offered: false, radius: 195, damage: 15 }];
const lists = presetLists(rows, 'small');
assert.deepEqual(lists.offered.map(r => r.name), ['car']);
assert.equal('apart' in lists, false);
assert.deepEqual([lists.chosen.name, lists.chosen.offered], ['small', false]);
assert.equal(presetLists(rows, 'mystery').chosen.unknown, true);
assert.equal(presetLists(rows, null).chosen, null);
// (a preset switched on in break_presets.OFFERED comes as offered: listed with the others, picked)
assert.deepEqual(presetLists(rows.map(r => ({ ...r, offered: true })), null).offered.map(r => r.name), ['small', 'car', 'large']);
// (the shared cases, break_cases.json presets: the rows as the server gives them with only `played` switched on)
for (const c of cases.presets) {
  const caseRows = c.names.map(name => ({ name, label: name[0].toUpperCase() + name.slice(1), offered: c.played.includes(name) }));
  const got = presetLists(caseRows, c.chosen);
  assert.deepEqual(got.offered.map(r => r.name), c.listed, JSON.stringify(c));
  assert.equal(presetRowShown(got), c.rowShown, JSON.stringify(c));
  assert.equal(got.chosen && !got.chosen.offered ? got.chosen.name : null, c.leftOut, JSON.stringify(c));
}
// (a name the record holds that this editor does not offer: what the Build does with it, and the way out)
assert.equal(leftOutWords('effect', { label: 'Sparks' }, false),
             'Sparks is not an effect this editor offers: the Build leaves it out, and the model breaks without it. Change it to None.');
assert.equal(leftOutWords('blast', { label: 'Large' }, true),
             'Large is not a blast this editor offers: the Build leaves it out, and the model breaks without it. Change it to one of the list or None.');
for (const w of [leftOutWords('effect', { label: 'Dust' }, true), leftOutWords('blast', { label: 'Small' }, false)]) {
  assert.doesNotMatch(w, /untried|not available|game run|yet/i);
}
assert.equal(tilesWords(96), '1 tile');
assert.equal(tilesWords(165), '1.7 tiles');
assert.equal(tilesWords(195), '2 tiles');
const replay = ' Loading a save after the blast can restart the fire and sound and replay damage. Turn off Burns first to avoid the fire.';
assert.equal(blastWarning(rows[1], true), 'It blasts when it breaks, burning a turn first: soldiers and pieces within 1.7 tiles of each of its 2 blasts take 6 damage, as far as 3 tiles from its middle. It hurts the squad as much as the aliens.' + replay);
assert.match(blastWarning({ radius: 96, damage: 3, reach: 96, blasts: [{ radius: 96, damage: 3, offset: [0, 0, 0] }] }, false), /^It blasts when it breaks: soldiers and pieces within 1 tile take 3 damage\./);
// (a row on a model, the server's: its reach in the compile warning's own words; a burning turn the preset lacks said)
const onModel = { name: 'small', onModel: true, burns: false, radius: 250, damage: 3, reach: 250, blasts: [{ radius: 250, damage: 3, offset: [0, 0, 0] }],
                  words: 'Small: a generator\'s blast of radius 250 (2.6 tiles), 3 damage, reaching 2.6 tiles from its middle, 48 to 92 units beyond its sides' };
assert.equal(blastWarning(onModel, false), `It blasts when it breaks: ${onModel.words}. It hurts the squad as much as the aliens.`);
assert.equal(blastWarning(onModel, true), `It blasts when it breaks, burning a turn first: ${onModel.words}. It hurts the squad as much as the aliens.${replay}`);
assert.equal(blastWarning({ ...onModel, burns: true }, true), `It blasts when it breaks: ${onModel.words}. It hurts the squad as much as the aliens.${replay}`);

// ---- the rings and the tiles whose middles they reach (the stage's tiles: the pivot on a tile corner)
const rings = ringsOf(rows[1]);
assert.deepEqual(rings, [{ at: [-120, 0], radius: 165 }, { at: [120, 0], radius: 165 }]);
const one = tilesReached([{ at: [0, 0], radius: 96 }]);
assert.deepEqual(one, [[-1, -1], [-1, 0], [0, -1], [0, 0]]);          // (the four tiles round the corner: middles 68 away)
assert.equal(tilesReached([{ at: [0, 0], radius: 60 }]).length, 0);
const two = tilesReached(rings);
assert.ok(two.length > 8 && two.every(([i, j]) => rings.some(r => Math.hypot((i + 0.5) * 96 - r.at[0], (j + 0.5) * 96 - r.at[1]) <= r.radius)));
assert.equal(new Set(two.map(String)).size, two.length);
// (round a placement in the map: the rings through its pose, the tiles of the map's grid from its origin)
const turned = placedRings([{ at: [100, 0], radius: 50 }], (x, y) => [1000 - y, 2000 + x]);
assert.deepEqual(turned, [{ at: [1000, 2100], radius: 50 }]);
const origin = [17, -31];
const onGrid = tilesReached([{ at: [17 + 96, -31 + 96], radius: 96 }], 96, origin);
assert.deepEqual(onGrid, one.map(([i, j]) => [i + 1, j + 1]));         // (the same four round the grid's corner (1, 1))
assert.deepEqual(tilesReached([{ at: [0, 0], radius: 96 }], 96, [0, 0]), one);

// ---- the fold's line, the weight the presets bring (each effect and sound once), the cover words
assert.equal(foldValue(null), 'stays whole');
assert.equal(foldValue({ hitPoints: 90 }), 'leaves nothing · 90 HP');
assert.equal(foldValue({ hitPoints: 1200, wreck: { asset: 'w', revision: 1 }, effect: 'sparks', blast: 'car' }), 'a wreck · 1,200 HP · sparks · car blast');
// (a preset this editor does not offer is not named on the head: only in its own row)
assert.equal(foldValue({ hitPoints: 40, effect: 'sparks', blast: 'car' }, (kind, name) => kind === 'blast' && name === 'car'), 'leaves nothing · 40 HP · car blast');
const bring = { fx: { disk: 100, bytes: 200 }, cue: { disk: 10, bytes: 20 }, fire: { disk: 1, bytes: 2 } };
const effects = [{ name: 'fire', offered: true, plays: ['fire', 'cue'] }];
const blastRows = [{ name: 'car', offered: true, burns: true, plays: ['fx', 'cue'], burnPlays: ['fire'] }];
assert.deepEqual(presetsWeight({ hitPoints: 1, effect: 'fire', blast: 'car' }, effects, blastRows, bring), { disk: 111, bytes: 222, paths: ['fire', 'cue', 'fx'] });
assert.deepEqual(presetsWeight({ hitPoints: 1, blast: 'car', burnsFirst: false }, effects, blastRows, bring), { disk: 110, bytes: 220, paths: ['fx', 'cue'] });
assert.equal(presetsWeight({ hitPoints: 1, effect: 'fire' }, [{ ...effects[0], offered: false }], blastRows, bring).paths.length, 0);
assert.equal(presetsWeight(null).paths.length, 0);
const cover = coverWords({ counts: { filled: 2, partly: 0, covered: 4, high: 3, low: 1, floors: 0 } }, { none: true, words: 'its wreck has no collision: soldiers walk and see through it' });
assert.deepEqual(cover, [{ head: 'Whole', text: 'Fills 2 tiles; cover to 4 tiles round it (3 high, 1 low).' },
                         { head: 'Wreck', text: 'Its wreck has no collision: soldiers walk and see through it.' }]);
assert.equal(coverWords(null, null)[1].text, 'Working it out…');

// ---- a placed model's words: its presets by name
assert.equal(placedWords({ hitPoints: 40, wreck: { asset: 'w', revision: 1 }, effect: 'sparks', blast: 'car' }, { wreckName: 'Burnt out', blast: rows[1], effect: { name: 'sparks', offered: true } }),
             'Breaks at 40 HP and leaves its wreck, Burnt out. Effect: sparks. Blast: car, 1.7 tiles and 6 damage from each of 2, burning a turn first: it hurts soldiers and breaks what stands in reach.');
// (what the Build makes: a preset it does not offer, left out by it, is not named; nor one whose row is not read yet)
assert.equal(placedWords({ hitPoints: 40, effect: 'sparks', blast: 'large' }, { blast: rows[2], effect: { name: 'sparks', offered: false } }),
             'Breaks at 40 HP and leaves nothing.');
assert.equal(placedWords({ hitPoints: 40, blast: 'car' }), 'Breaks at 40 HP and leaves nothing.');
assert.equal(placedWords({ hitPoints: 90 }), 'Breaks at 90 HP and leaves nothing.');
assert.equal(placedWords(null), '');

// ---- the asset's edit: its break is part of it, saved whole (null for a model that now stays whole), and a break whose
// fields came back in another order is the same break
const record = { name: 'Crate', tags: [], size: 1, pivot: [0, 0, 0], collision: { mode: 'hulls' }, light: { density: 0.2 }, slots: [],
                 breaks: { hitPoints: 40, effect: 'metal', blast: 'car' } };
const base = editOf(record), edit = structuredClone(base);
assert.deepEqual(base.breaks, record.breaks);
assert.notEqual(base.breaks, record.breaks);
assert.deepEqual(changesOf(base, edit), {});
edit.breaks = withEffect(withEffect(edit.breaks, null), 'metal');       // (the same break, its fields in another order)
assert.equal(dirtyOf(base, edit), false);
edit.breaks = withHitPoints(edit.breaks, 41);
assert.deepEqual(changesOf(base, edit), { breaks: { hitPoints: 41, blast: 'car', effect: 'metal' } });
edit.breaks = null;
assert.deepEqual(changesOf(base, edit), { breaks: null });
assert.equal(editOf({ ...record, breaks: undefined }).breaks, null);
// (a Bake preview's request carries the break where its baked shadow changed, and is stale when that changes)
const r0 = { revision: 3, digest: 'd' }, stage = { sun: { at: 1 }, light: null };
const plain = bakeRequest({ record: r0, base, edit: { ...base, breaks: withHitPoints(base.breaks, 70) }, stage });
assert.equal('breaks' in plain.changes, false);
const none = bakeRequest({ record: r0, base, edit: { ...base, breaks: withShadow(base.breaks, 'none') }, stage });
assert.deepEqual(none.changes.breaks, { hitPoints: 40, effect: 'metal', blast: 'car', bakedShadow: 'none' });
assert.deepEqual(staleReasons(none, plain), ['its baked shadow']);
assert.deepEqual(staleReasons(plain, bakeRequest({ record: r0, base, edit: base, stage })), []);
assert.equal('breaks' in bakeRequest({ record: r0, base, edit: { ...base, breaks: null }, stage }).changes, false);      // (whole and kept: the same bake)
console.log('asset_breaks_rules_test: ok');

// ---- a placement built broken (stage B3, D30): Break puts a breaking model in 'destroyed', Repair takes it out; one
// whose asset stays whole has no state to start in, said; the record keeps 'destroyed' on a model and nothing else
{
  const leaves = { hitPoints: 60, wreck: { asset: 'crate-wreck', revision: 1 } }, nothing = { hitPoints: 60 };
  assert.equal(brokenNext(leaves, null), 'destroyed');
  assert.equal(brokenNext(leaves, 'destroyed'), null);
  assert.equal(brokenNext(null, null), null);
  assert.match(brokenWhy(null, null, 'Its model, Crate,'), /^Its model, Crate, stays whole in battle, so it has no broken state to start in/);
  assert.match(brokenWhy(leaves, 'destroyed'), /Repair builds it whole again/);
  assert.equal(brokenWhy(leaves, null), null);
  let c = brokenControls(leaves, null, { wreckName: 'Crate wreck' });
  assert.deepEqual([c.canBreak, c.canRepair, c.note], [true, false, '']);
  assert.match(c.break, /start the battle broken \(B\): built as its wreck, Crate wreck, alone, where it is left once it breaks/);
  c = brokenControls(leaves, 'destroyed', { wreckName: 'Crate wreck' });
  assert.deepEqual([c.canBreak, c.canRepair, c.note], [false, true, 'Starts broken: built as its wreck, Crate wreck, alone']);
  c = brokenControls(nothing, 'destroyed');
  assert.equal(c.note, 'Starts broken: its model leaves nothing, so nothing is built here');
  c = brokenControls(null, null, { name: 'Its model, Crate,' });
  assert.deepEqual([c.canBreak, c.canRepair], [false, false]);
  assert.match(c.break, /stays whole in battle/);
  assert.match(brokenControls(null, 'destroyed').note, /the Build leaves it out/);
  const model = { id: 'a', actor: 'TheWorld.PersistentLevel.XComLevelActor_2_copy1', location: [0, 0, 0], rotation: [0, 0, 0],
                  from: { package: 'URB_Bar', level: 'base', actor: 'TheWorld.PersistentLevel.XComLevelActor_2' },
                  components: ['TheWorld.PersistentLevel.XComLevelActor_2.StaticMeshComponent_0'],
                  generated: { kind: 'model', version: 1, model: { asset: 'crate', revision: 1 } } };
  assert.ok(validAdded(model));
  assert.ok(validAdded({ ...model, state: 'destroyed' }));
  assert.ok(!validAdded({ ...model, state: 'damaged' }));
  assert.ok(!validAdded({ ...model, generated: { kind: 'ground', ground: {} }, state: 'destroyed' }));
  assert.equal(stateOf({ ...model, state: 'destroyed' }).state, 'destroyed');
  assert.equal(recordFields(pieceState({ generated: model.generated, state: 'destroyed' })).state, 'destroyed');
  assert.equal(pieceState({ generated: model.generated, state: 'damaged' }).state, undefined);
  assert.equal(pieceState({ generated: { kind: 'fracWall', wall: {} }, state: 'destroyed' }).state, undefined);
}
