// A direct prop and an active effect enable the same group control in the map and prefab editors.
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';
globalThis.location = { search: '' };
registerHooks({ resolve(name, context, next) {
  if (name !== 'three' && !name.startsWith('three/addons/')) return next(name, context);
  return { url: new URL('../web/vendor/' + (name === 'three' ? 'three/three.module.js' : name), import.meta.url).href, shortCircuit: true };
} });
const { createGroups, memberOf, memberRecord } = await import('../web/groups.js');
const { createClipboard } = await import('../web/clipboard.js');
const { setPieces } = await import('../web/editor_state.js');
setPieces({ open: false });
const { groupTree } = createClipboard({});
// A headlight follows a reselected copy in a map and in a saved prefab. Keep the source's
// existing group choice if one exists. Two free cars get separate groups.
const lamps = ['a', 'b'].map(key => ({ key, lampOwner: key }));
const pairs = lamps.flatMap(({ key }) => [[key, { added: key }], [key, { added: key + 'Light' }]]);
const free = [...groupTree(pairs, () => [], lamps).values()];
assert.deepEqual(free.map(g => [...g.members.values()].map(m => m.added)), [['a', 'aLight'], ['b', 'bLight']]);
assert.ok(free.every(g => g.locked && g.breakTogether));
const [car] = groupTree([...pairs.slice(0, 2), ['window', { added: 'glass' }]], () => [],
                        [{ ...lamps[0], lampPartner: 'window' }]).values();
assert.equal(car.members.size, 3);
assert.equal(groupTree(pairs, () => []).size, 0);
const prior = [...groupTree(pairs, () => [{ id: 'prior', breakTogether: false }], lamps).values()];
assert.equal(prior.length, 1);
assert.equal(prior[0].breakTogether, false);
const { editChangedNow } = await import('../web/edit_hub.js');
const { roots, lightRoots, effectRoots, setGroups, setLiveCache } = await import('../web/editor_state.js');
const controls = {}, $ = id => controls[id] ??= { classList: { toggle() {} } };
const prop = { userData: { source: { actor: 'Body', actorClass: 'XComCollectible', added: {} } } };
const item = { userData: {} };
const picked = [prop, item];
const blocked = o => o.viewOnly;
createGroups({ $, groupables: () => picked, groupChip: {}, highlight: { material: { color: { set() {} } } },
               lightViewOnly: blocked, effectViewOnly: blocked });
roots.set('body', prop);
for (const kind of ['point', 'spot', 'effect', 'sound']) {
  const light = ['point', 'spot'].includes(kind);
  const source = { actor: 'Target', kind, layer: 'base', sourcePackage: 'Bar' };
  const data = item.userData = { source, light, effect: !light, values: {} };
  lightRoots.clear(); effectRoots.clear();
  (light ? lightRoots : effectRoots).set('target', item);
  const active = light ? 'enabled' : 'startsOn';
  for (const added of [false, true]) {
    source.added = added ? {} : null;
    const group = { id: 'g', breakTogether: false, members: new Map(picked.map(({ userData: { source: s } }) =>
      [memberOf(s), memberRecord(s)])) };
    setLiveCache(null);
    setGroups(new Map([['g', group]]));
    const check = enabled => { editChangedNow(); assert.equal($('groupBreak').disabled, !enabled, kind); };
    check(true);
    group.breakTogether = true;
    check(true);
    assert.match($('groupNote').textContent, /switches off/);
    data.values[active] = false;
    check(true); // the user can still untick a saved group
    group.breakTogether = false;
    check(false);
    data.values[active] = true;
    source.viewOnly = true;
    check(false);
    source.viewOnly = false;
    prop.userData.propState = 'destroyed';
    check(false);
    prop.userData.propState = 'damaged';
    check(true);
    prop.userData.propState = null;
    if (!light) {
      source.referencedBy = ['SeqAct_Toggle'];
      check(added);
      source.referencedBy = [];
    }
  }
}
