// The Add panel's kinds (piece_categories.js): the pieces' by class and family, and since stage FX4 of the effects and
// sounds plan the effects' and sounds' (tools/viewer/effects_library.py names them), with Effects and Sounds for all
// of each, listed only where the list has some.
// Run: node tools/viewer/tests/piece_categories_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { destroyedLook, effectKind, inKind, matchesActor, outcomeLabel, pieceKind, setActorOptions, setKindOptions } from '../web/piece_categories.js';

globalThis.Option = class { constructor(text, value) { this.text = text; this.value = value; } };
const select = () => ({ value: 'all', options: [], replaceChildren(...options) { this.options = options; } });

// pieces
assert.equal(pieceKind('XComDestructibleActor', 'destructible'), 'Destructible');
assert.equal(pieceKind('XComDestructibleActor', 'car'), 'Car');
assert.equal(pieceKind('Emitter', 'effect'), 'Other');

// The two sources of outcomes: map exports (same cases as test_destruction.py) and All maps.
const actorClass = 'XComDestructibleActor';
for (const [states, expected] of JSON.parse(readFileSync(new URL('destroyed_look_cases.json', import.meta.url)))) {
  assert.equal(destroyedLook({ actorClass, destruction: { states } }), expected);
  assert.equal(destroyedLook({ actorClass, destroyedLook: expected }), expected);
}
assert.equal(destroyedLook({ actorClass }), 'unknown');
assert.equal(destroyedLook({ actorClass: 'XComFracLevelActor' }), null);
assert.equal(outcomeLabel('mesh'), 'Leaves wreckage');
assert.equal(outcomeLabel('gone'), 'Disappears');
const sidewalk = { actorClass: 'StaticMeshActor' }, other = { actorClass: 'XComLevelActor' };
const wreck = { actorClass, destroyedLook: 'mesh' }, vanishes = { actorClass, destroyedLook: 'gone' };
const props = [sidewalk, other, wreck, vanishes, { actorClass, destroyedLook: 'unknown' }, { light: true }, { missing: true }];
const matching = (a, d) => props.filter(e => matchesActor(e, a, d));
assert.deepEqual(matching('all', 'all'), props);
assert.deepEqual(matching('StaticMeshActor', 'all'), [sidewalk]);
assert.deepEqual(matching('XComLevelActor', 'all'), [other]);
assert.deepEqual(matching(actorClass, 'mesh'), [wreck]);
assert.deepEqual(matching('all', 'gone'), [vanishes]);
assert.deepEqual(matching('all', 'unknown'), [props[4]]);
assert.deepEqual(matching('StaticMeshActor', 'gone'), []);
const controls = { actor: select(), destroyed: select() };
setActorOptions(controls, props);
assert.equal(controls.actor.options.length, 4);
controls.actor.value = actorClass;
controls.destroyed.value = 'mesh';
setActorOptions(controls, [wreck]);
assert.deepEqual([controls.actor.value, controls.destroyed.value], [actorClass, 'mesh']);
setActorOptions(controls, [sidewalk]);
assert.deepEqual([controls.actor.value, controls.destroyed.value, controls.destroyed.hidden], ['all', 'all', true]);
setActorOptions(controls, []);
assert.ok(controls.actor.hidden);

// effects and sounds
const steam = { effect: 'effect', kind: effectKind('effect', 'Smoke and steam') };
const fire = { effect: 'effect', kind: effectKind('effect', 'Fire') };
const hum = { effect: 'sound', kind: effectKind('sound', 'Machines') };
const crate = { kind: 'Scenery' };
assert.equal(steam.kind, 'fx:Smoke and steam');
assert.equal(hum.kind, 'snd:Machines');
assert.equal(effectKind('effect', undefined), 'fx:Other');
assert.deepEqual([steam, fire, hum, crate].filter(e => inKind(e, 'effects')), [steam, fire]);
assert.deepEqual([steam, fire, hum, crate].filter(e => inKind(e, 'sounds')), [hum]);
assert.deepEqual([steam, fire, hum, crate].filter(e => inKind(e, 'fx:Fire')), [fire]);
assert.deepEqual([steam, fire, hum, crate].filter(e => inKind(e, 'Scenery')), [crate]);
assert.equal([steam, fire, hum, crate].filter(e => inKind(e, 'all')).length, 4);

// the menu: Effects and Sounds with their kinds only where there are some, each with its count
const s = select();
setKindOptions(s, [steam, fire, hum, crate]);
const label = value => s.options.find(o => o.value === value)?.text;
assert.equal(label('effects'), 'Effects (2)');
assert.equal(label('fx:Fire'), 'Effects: Fire (1)');
assert.equal(label('fx:Water'), 'Effects: Water (0)');
assert.equal(label('sounds'), 'Sounds (1)');
assert.equal(label('snd:Machines'), 'Sounds: Machines (1)');
assert.equal(label('Scenery'), 'Scenery (1)');
const pieces = select();
setKindOptions(pieces, [crate]);
assert.equal(pieces.options.some(o => o.value === 'effects' || o.value.startsWith('fx:') || o.value === 'sounds'), false);
// a chosen kind stays chosen
const kept = select();
kept.value = 'fx:Fire';
setKindOptions(kept, [fire]);
assert.equal(kept.value, 'fx:Fire');
// an effect whose particles play a sound (a fire's crackle) is listed under Sounds and its sound kind too, and counted
// there, while staying an effect of its own kind; Fire is the first sound kind
const crackle = { effect: 'effect', kind: effectKind('effect', 'Fire'), soundKind: effectKind('sound', 'Fire') };
assert.deepEqual([steam, fire, crackle, hum].filter(e => inKind(e, 'sounds')), [crackle, hum]);
assert.deepEqual([steam, fire, crackle, hum].filter(e => inKind(e, 'snd:Fire')), [crackle]);
assert.deepEqual([steam, fire, crackle, hum].filter(e => inKind(e, 'fx:Fire')), [fire, crackle]);
assert.deepEqual([steam, fire, crackle, hum].filter(e => inKind(e, 'effects')), [steam, fire, crackle]);
const heard = select();
setKindOptions(heard, [steam, fire, crackle, hum]);
const heardLabel = value => heard.options.find(o => o.value === value)?.text;
assert.equal(heardLabel('sounds'), 'Sounds (2)');
assert.equal(heardLabel('snd:Fire'), 'Sounds: Fire (1)');
assert.equal(heardLabel('effects'), 'Effects (3)');
assert.equal(heardLabel('fx:Fire'), 'Effects: Fire (2)');
const soundKinds = heard.options.map(o => o.value).filter(v => v.startsWith('snd:'));
assert.equal(soundKinds[0], 'snd:Fire');
// with no sound and no effect that plays one, no Sounds lines
const quiet = select();
setKindOptions(quiet, [steam, fire]);
assert.equal(quiet.options.some(o => o.value === 'sounds' || o.value.startsWith('snd:')), false);
// lens flares (stage FX6b): one kind, a menu line of their own only where there are some
const glare = { effect: 'flare', kind: effectKind('flare', 'Lens flare') };
assert.equal(glare.kind, 'flare:Lens flare');
assert.deepEqual([steam, hum, glare, crate].filter(e => inKind(e, 'flares')), [glare]);
assert.deepEqual([steam, hum, glare, crate].filter(e => inKind(e, 'effects')), [steam]);
const withFlares = select();
setKindOptions(withFlares, [steam, glare, glare, crate]);
assert.equal(withFlares.options.find(o => o.value === 'flares')?.text, 'Lens flares (2)');
assert.equal(withFlares.options.find(o => o.value === 'effects')?.text, 'Effects (1)');
assert.equal(s.options.some(o => o.value === 'flares'), false);
// the Spawn points kind (new pods and Meld points from the Add panel): a menu line of its own only where there are some
const newPod = { spawnAdd: 'pod', kind: 'Spawn points' }, newMeld = { spawnAdd: 'meld', kind: 'Spawn points' };
assert.deepEqual([steam, newPod, crate, newMeld].filter(e => inKind(e, 'spawns')), [newPod, newMeld]);
const withSpawns = select();
setKindOptions(withSpawns, [newPod, newMeld, crate]);
assert.equal(withSpawns.options.find(o => o.value === 'spawns')?.text, 'Spawn points (2)');
assert.equal(s.options.some(o => o.value === 'spawns'), false);
console.log('piece_categories: ok');
