// What moves as one with a piece (link_rule.js; the broken props and car parts plan, S22). Run: node tools/viewer/tests/link_rule_test.mjs
import assert from 'node:assert/strict';
import { linkKeys, assemblyPlace } from '../web/link_rule.js';

const PL = 'TheWorld.PersistentLevel.';
// a flat-bed truck: its body names its glass; two side covers and its rear are its other parts (one prefab placed all)
const truck = { family: 'car', pivot: PL + 'Body', members: [PL + 'Body', PL + 'CoverL', PL + 'CoverR', PL + 'Glass', PL + 'Rear'],
                core: [PL + 'Body', PL + 'Glass'] };
const door = { family: 'door', pivot: PL + 'Leaf', members: [PL + 'Frame', PL + 'Leaf'], core: [PL + 'Leaf'] };
const piece = (actor, extra = {}) => ({ sourcePackage: 'URB_Bar', layer: 'base', actor: PL + actor, prefab: 'PrefabInstance_6', ...extra });

// assemblyPlace: the core is the body and its glass; a record from before the core was served counts its pivot alone
assert.deepEqual(assemblyPlace(truck, PL + 'Glass'), { pivot: PL + 'Body', core: true });
assert.deepEqual(assemblyPlace(truck, PL + 'CoverL'), { pivot: PL + 'Body', core: false });
assert.deepEqual(assemblyPlace({ pivot: PL + 'Body', members: truck.members }, PL + 'Glass'), { pivot: PL + 'Body', core: false });
assert.equal(assemblyPlace(null, PL + 'Body'), null);

// What joins what: gathers the pieces into sets as gizmo.js linkFinder does (each piece by its keys and its own actor)
function sets(pieces, assemblyOf, links) {
  const parent = new Map();
  const find = k => { while (parent.get(k) !== k) k = parent.get(k); return k; };
  const join = (a, b) => { for (const k of [a, b]) if (!parent.has(k)) parent.set(k, k); parent.set(find(a), find(b)); };
  const key = o => `${o.sourcePackage}|${o.layer}|${o.actor}`;
  const here = new Set(pieces.map(key));
  for (const o of pieces) {
    join(key(o), key(o));
    const partner = Boolean(o.partner) && here.has(`${o.sourcePackage}|${o.layer}|${o.partner}`);
    for (const k of linkKeys(o, assemblyOf(o), links, partner)) join(key(o), k);
  }
  const out = new Map();
  for (const o of pieces) {
    const s = find(key(o));
    if (!out.has(s)) out.set(s, []);
    out.get(s).push(o.actor.slice(PL.length));
  }
  return [...out.values()].map(list => list.sort()).sort((a, b) => a[0].localeCompare(b[0]));
}
const originals = [piece('Body', { partner: PL + 'Glass' }), piece('Glass'), piece('CoverL'), piece('CoverR'), piece('Rear'),
                   piece('Leaf', { prefab: null }), piece('Frame', { prefab: null }), piece('Crate', { prefab: null })];
const ofMap = o => assemblyPlace({ Body: truck, Glass: truck, CoverL: truck, CoverR: truck, Rear: truck, Leaf: door, Frame: door }[o.actor.slice(PL.length)] ?? null, o.actor);

// Linked pieces on: the whole truck and the whole door move as one
assert.deepEqual(sets(originals, ofMap, true), [['Body', 'CoverL', 'CoverR', 'Glass', 'Rear'], ['Crate'], ['Frame', 'Leaf']]);
// off: the body and its glass still go together; a side cover, the rear, a door's leaf and its frame each alone
assert.deepEqual(sets(originals, ofMap, false), [['Body', 'Glass'], ['CoverL'], ['CoverR'], ['Crate'], ['Frame'], ['Leaf'], ['Rear']]);

// Copies: each paste's set of linked pieces shares a tag of its own (clipboard.js linkOf); the core joins by it always,
// the other parts with Linked pieces on; two pastes of one truck stay two trucks
const copy = (actor, tag, extra = {}) => ({ ...piece(`${actor}_${tag}`, extra), prefab: `copy${tag}:PrefabInstance_6`,
                                            added: { from: { package: 'URB_Bar', level: 'base', actor: PL + actor } } });
const copies = [copy('Body', 1, { partner: `${PL}Glass_1` }), copy('Glass', 1), copy('CoverL', 1),
                copy('Body', 2, { partner: `${PL}Glass_2` }), copy('Glass', 2), copy('CoverR', 2)];
const ofCopy = o => assemblyPlace(truck, o.added.from.actor);
assert.deepEqual(sets(copies, ofCopy, true), [['Body_1', 'CoverL_1', 'Glass_1'], ['Body_2', 'CoverR_2', 'Glass_2']]);
assert.deepEqual(sets(copies, ofCopy, false), [['Body_1', 'Glass_1'], ['Body_2', 'Glass_2'], ['CoverL_1'], ['CoverR_2']]);

// A piece of no assembly: its prefab's other pieces and its partner join with Linked pieces on only (a pool table)
const table = [piece('Top', { prefab: 'PrefabInstance_9' }), piece('Leg', { prefab: 'PrefabInstance_9' })];
assert.deepEqual(sets(table, () => null, true), [['Leg', 'Top']]);
assert.deepEqual(sets(table, () => null, false), [['Leg'], ['Top']]);
// a partner joins only when it is there: two pieces naming one missing partner stay apart
const orphans = [piece('A', { prefab: null, partner: PL + 'Gone' }), piece('B', { prefab: null, partner: PL + 'Gone' })];
assert.deepEqual(sets(orphans, () => null, true), [['A'], ['B']]);
assert.deepEqual(linkKeys(piece('A', { prefab: null, partner: PL + 'B' }), null, true, true), ['URB_Bar|base|' + PL + 'B']);

console.log('link rule: ok');
