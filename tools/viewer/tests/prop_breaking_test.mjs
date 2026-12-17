// Props built already broken (prop_breaking.js; the broken props plan, S21, D4): the states Break steps a prop through,
// its next state, a car's state on its members, how a member is drawn, and the section's words.
// Run: node tools/viewer/tests/prop_breaking_test.mjs
import assert from 'node:assert/strict';
import { PROP_STATES, assemblyState, goneStates, memberLook, nextState, offered, propControls, sharesState, stateHint,
         stateWords } from '../web/prop_breaking.js';

const look = (kind, extra = {}) => ({ look: kind, blast: false, burns: false, remoteEvents: [], ...extra });
const piece = (states, extra = {}) => ({ actorClass: 'XComDestructibleActor', destruction: { kind: 'prop', states }, ...extra });
const window = piece({ damaged: look('mesh', { mesh: '8939', materials: ['1'] }), destroyed: look('gone') });
const car = piece({ damaged: look(null, { burns: true }), destroyed: look('mesh', { mesh: '9172', materials: ['2'], blast: true }) });
const crate = piece({ damaged: look('material', { materials: ['3'] }), destroyed: look('mesh', { mesh: '9049', materials: ['4'] }) });
const door = piece({ destroyed: look('gone') });
const glass = { actorClass: 'XComFracLevelActor', destruction: { kind: 'fracture' } };

assert.deepEqual(PROP_STATES, ['damaged', 'destroyed']);
// offered: the looks the Build makes; never a gone one, a burning car's or a mesh the export couldn't draw
assert.deepEqual(offered(window), ['damaged']);
assert.deepEqual(offered(car), ['destroyed']);
assert.deepEqual(offered(crate), ['damaged', 'destroyed']);
assert.deepEqual(offered(door), []);
assert.deepEqual(offered(glass), []);
assert.deepEqual(offered(piece({ destroyed: look('mesh', { mesh: null }) })), []);
assert.deepEqual(offered({ actorClass: 'XComLevelActor', destruction: null }), []);
assert.deepEqual(offered(undefined), []);
// a made piece and a cover block have no states, whatever their donor's
assert.deepEqual(offered({ ...crate, added: { generated: { kind: 'fracWall' } } }), []);
assert.deepEqual(offered({ ...crate, cover: { type: 'high' } }), []);
assert.deepEqual(goneStates(window), ['destroyed']);
assert.deepEqual(goneStates(crate), []);

// Break steps: whole, damaged where it has that look, destroyed where it has that look; none past the last
assert.equal(nextState(null, offered(crate)), 'damaged');
assert.equal(nextState('damaged', offered(crate)), 'destroyed');
assert.equal(nextState('destroyed', offered(crate)), undefined);
assert.equal(nextState(null, offered(car)), 'destroyed');
assert.equal(nextState(null, offered(window)), 'damaged');
assert.equal(nextState('damaged', offered(window)), undefined);
assert.equal(nextState(null, []), undefined);

// a car or van: its members' highest state, each drawn by its own look
assert.equal(assemblyState([]), null);
assert.equal(assemblyState([null, 'damaged']), 'damaged');
assert.equal(assemblyState(['damaged', 'destroyed', null]), 'destroyed');
assert.ok(sharesState({ family: 'car' }) && sharesState({ family: 'van' }));
assert.ok(!sharesState({ family: 'door' }) && !sharesState(null));
assert.deepEqual(memberLook(car, null), { draw: 'whole' });
assert.deepEqual(memberLook(car, 'destroyed'), { draw: 'look', look: car.destruction.states.destroyed });
assert.deepEqual(memberLook(car, 'damaged'), { draw: 'whole' });
assert.deepEqual(memberLook(door, 'destroyed', true), { draw: 'gone' });
assert.deepEqual(memberLook(glass, 'destroyed', true), { draw: 'gone' });
assert.deepEqual(memberLook(glass, 'destroyed', false), { draw: 'whole' });
assert.deepEqual(memberLook({ actorClass: 'XComLevelActor' }, 'destroyed', true), { draw: 'whole' });     // a van's roof

// the section's words
assert.equal(stateWords(null), '');
assert.equal(stateWords('damaged'), 'Starts damaged');
assert.equal(stateWords('destroyed'), 'Starts destroyed');
assert.equal(stateHint(window), 'This piece disappears when destroyed.');
assert.equal(stateHint(piece({ damaged: look('gone'), destroyed: look('gone') })), 'This piece disappears when damaged or destroyed.');
assert.equal(stateHint(crate), '');
for (const hidden of [glass, { ...door, cover: {} }, { ...door, added: { generated: {} } },
                      piece({ damaged: look(null) }), piece({ destroyed: look('mesh', { mesh: null }) })]) {
  assert.equal(propControls(hidden, null), null);
}
const gone = propControls(door, null, null);
assert.equal(gone.canBreak, false);
assert.equal(gone.canRepair, false);
assert.match(gone.note, /disappears when destroyed.*Delete/);
assert.doesNotMatch(gone.note, /Linked/);
assert.match(gone.break, /no broken version/);
assert.match(gone.repair, /Ctrl\+Z/);
for (const [family, part] of [['van', 'cab'], ['car', 'body']]) {
  const copy = propControls({ ...door, added: {} }, null, { family });
  assert.match(copy.note, /turn off Linked pieces.*alone.*Delete/);
  assert.ok(copy.how.includes(part) && copy.how.includes('Break (B)'));
}
assert.match(propControls(window, null).break, /damaged \(B\)/);
assert.match(propControls(window, 'damaged').break, /disappears when destroyed.*Delete/);
assert.match(propControls(car, null).break, /destroyed \(B\)/);
assert.match(propControls(car, 'destroyed').break, /last available state/);
assert.match(propControls(crate, 'damaged').repair, /Restore/);
console.log('prop breaking: ok');
