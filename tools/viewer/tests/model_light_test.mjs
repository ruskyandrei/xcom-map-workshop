// A placed model's baked light on the page: the wiring's decisions (web/model_light.js createModelLight), on made-up
// placements, a made-up Build's light and a made-up server. What is pure (the match rule, its words, the arrays) is
// model_light_rules_test.mjs's. Held here: a layout is asked for once for each asset's content and signed scale and only
// where everything before it matches; an answer lights only a placement still of the content and scale it was asked
// for (a late one for an earlier scale lights nothing); an answer of other content says the asset changed; a failed one
// is not asked again; a baked placement's bind names the Build, the layout and its parts; the Model section is filled
// again where the picked placement's words change; a placement moved, sized or deleted since gives no bind.
import assert from 'node:assert/strict';

globalThis.location = { search: '' };
const { createModelLight } = await import('../web/model_light.js');
const { setSelected } = await import('../web/editor_state.js');
const { modelMeshKey } = await import('../web/made_models.js');

const PL = 'TheWorld.PersistentLevel.';
const DIGEST = 'd'.repeat(64), OTHER = 'e'.repeat(64);
const TRIS = 4;

// the server: a layout's record and its file (two cuts: triangles 0, 1 in cut 0; 2, 3 in cut 1)
function layoutRecord(digest, scale) {
  return { version: 1, digest, scale, key: `key-${scale.join(',')}`, triangles: TRIS, none: 65535,
           cuts: [{ cut: 0, layout: 'L0', rect: [8, 8], triangles: 2 }, { cut: 1, layout: 'L1', rect: [8, 8], triangles: 2 }],
           url: `/cache/assets/${digest}/light-${scale.join('_')}.bin` };
}
function layoutFile() {
  const buffer = new ArrayBuffer(TRIS * 2 + TRIS * 24), view = new DataView(buffer);
  [0, 0, 1, 1].forEach((c, t) => view.setUint16(2 * t, c, true));
  for (let k = 0; k < TRIS * 6; k++) view.setFloat32(TRIS * 2 + 4 * k, k / (TRIS * 6), true);
  return buffer;
}
const asked = [];
let answers = {};          // url -> () => Response-like (or a thrown error)
const held = [];           // answers held back until released (a late answer)
let holding = false;
globalThis.fetch = (url) => {
  asked.push(url);
  const make = answers[url] ?? (() => ({ ok: false, status: 404, json: async () => ({ error: 'no such' }), text: async () => '' }));
  if (holding) return new Promise(resolve => held.push(() => resolve(make())));
  return Promise.resolve(make());
};
const ok = body => () => ({ ok: true, status: 200, json: async () => body, arrayBuffer: async () => layoutFile(),
                            headers: { get: () => 'application/json' } });
function serve(aid, digest, scale, record = layoutRecord(digest, scale)) {
  answers[`/assets/models/${aid}/light.json?scale=${scale.join(',')}`] = ok(record);
  answers[record.url] = ok(null);
  return record;
}
const settle = () => new Promise(resolve => setTimeout(resolve, 0));

// the page: a placement's root, the models' entries
const entries = { crate: { record: { digest: DIGEST } } };
const models = { entryOf: aid => entries[aid] ?? null };
function root(id, actor, scale = [1, 1, 1], asset = 'crate') {
  const generated = { kind: 'model', version: 1, model: { asset, revision: 1 }, ...(scale.join() === '1,1,1' ? {} : { scale }) };
  const part = { geometry: { attributes: { position: { count: TRIS * 3 } }, userData: {} }, userData: {} };
  return { userData: { parts: [part], source: { id, actor, mesh: modelMeshKey(DIGEST, scale), added: { generated } } } };
}
// the Build's light of placements (`rows`: [actor, scale]) and the context a plan gives
function lightOf(rows) {
  const pieces = {};
  const placements = rows.map(([actor, scale], k) => {
    const built = `${PL}XComLevelActor_${900 + k}`;
    const parts = [0, 1].map(cut => ({ cut, actor: built, component: `${built}.StaticMeshComponent_${cut}`, layout: `L${cut}`,
                                       rect: [8, 8], triangles: 2 }));
    for (const p of parts) pieces[p.component] = { lightmap: { colour: 'c', directions: 'd' } };
    return { placement: `p${k}`, actor, asset: 'crate', digest: DIGEST, scale, key: `key-${scale.join(',')}`, parts };
  });
  return { buildId: 'Build-1', models: { version: 1, placements }, pieces };
}
const ctxOf = (light, key, extra = {}) => ({ look: true, build: 'ready', light, records: new Map([[key, { actor: key }]]),
                                             now: new Map([[key, { actor: key }]]), key, differ: new Set(), reached: false,
                                             placed: () => true, ...extra });

let refreshed = 0, reselected = [];
const wiring = createModelLight({ models, refresh: () => { refreshed++; }, reselect: id => reselected.push(id) });

// ---- before the layout comes: asked for once, live, and the refresh after it lights it
const a = root('added:a', `${PL}A_copy1`), b = root('added:b', `${PL}B_copy1`);
const light = lightOf([[a.userData.source.actor, [1, 1, 1]], [b.userData.source.actor, [1, 1, 1]]]);
const record = serve('crate', DIGEST, [1, 1, 1]);
let s = wiring.decide(a, ctxOf(light, 'a'));
assert.deepEqual([s.baked, s.reason], [false, 'loading-layout']);
s = wiring.decide(b, ctxOf(light, 'b'));
assert.equal(s.reason, 'loading-layout');
await settle(); await settle(); await settle();
assert.equal(asked.filter(u => u.includes('light.json')).length, 1, 'two placements of one variant ask once');
assert.ok(refreshed >= 1, 'the answer refreshes the baked light');
s = wiring.decide(a, ctxOf(light, 'a'));
assert.ok(s.baked, JSON.stringify(s));
assert.deepEqual(s.parts, [`${PL}XComLevelActor_900.StaticMeshComponent_0`, `${PL}XComLevelActor_900.StaticMeshComponent_1`]);
assert.equal(s.bind.model, true);
assert.equal(s.bind.key, `Build-1|${record.key}|${s.parts.join(',')}`);
assert.equal(s.bind.layout.triangles, TRIS);
const sb = wiring.decide(b, ctxOf(light, 'b'));
assert.ok(sb.baked && sb.bind.layout === s.bind.layout, 'placements of one variant share one layout');
assert.notEqual(sb.bind.key, s.bind.key, 'each placement binds its own parts');

// ---- publish: each baked one's bind into the plan's map; the picked placement's panel filled again when its words change
setSelected('added:a');
const built = new Map();
wiring.publish([[a, s], [b, sb]], built);
assert.deepEqual([...built.keys()], ['added:a', 'added:b']);
assert.deepEqual(reselected, ['added:a']);
assert.equal(wiring.words(a.userData.source).text, "Baked light: the last Build's, in 2 parts");
assert.deepEqual(wiring.hook('added:a'), { baked: true, reason: null, words: "Baked light: the last Build's, in 2 parts",
                                            parts: s.parts, layout: s.bind.key });
wiring.publish([[a, s], [b, sb]], new Map());
assert.deepEqual(reselected, ['added:a'], 'the same words: not filled again');

// ---- moved since: live and why, no bind, no layout asked for
const moved = wiring.decide(a, ctxOf(light, 'a', { differ: new Set(['a']), now: new Map([['a', { actor: 'a', location: [48, 0, 0] }]]) }));
assert.deepEqual([moved.baked, moved.reason, moved.bind], [false, 'moved', undefined]);
wiring.publish([[a, moved], [b, sb]], built.clear() ?? built);
assert.deepEqual([...built.keys()], ['added:b']);
assert.deepEqual(reselected, ['added:a', 'added:a']);
assert.equal(wiring.words(a.userData.source).text, 'Live light: moved or turned since the last Build');

// ---- deleted since (not in the plan's list): its last state is gone with the next publish
wiring.publish([[b, sb]], new Map());
assert.equal(wiring.hook('added:a').reason, 'look', 'a placement the plan no longer lists has no state of its own');

// ---- sized since: the Build's row is of another scale; its own layout asked for, but never bound to the Build's parts
const sized = root('added:a', `${PL}A_copy1`, [2, -1, 1]);
const sizedCtx = ctxOf(light, 'a', { differ: new Set(['a']), now: new Map([['a', { actor: 'a', generated: { scale: [2, -1, 1] } }]]),
                                     records: new Map([['a', { actor: 'a', generated: {} }]]) });
s = wiring.decide(sized, sizedCtx);
assert.deepEqual([s.baked, s.reason], [false, 'sized']);
const before = asked.length;
// built at that scale (a later Build): its layout asked for now, a late answer held back
const light2 = lightOf([[sized.userData.source.actor, [2, -1, 1]]]);
serve('crate', DIGEST, [2, -1, 1]);
holding = true;
s = wiring.decide(sized, ctxOf(light2, 'a'));
assert.equal(s.reason, 'loading-layout');
assert.equal(asked.length, before + 1);
// sized back to its own size before the answer: decided on the layout of scale one, which is kept
s = wiring.decide(a, ctxOf(light, 'a'));
assert.ok(s.baked && s.bind.key.includes('key-1,1,1'));
// the late answer of the earlier scale: it lights nothing but a placement of that scale
holding = false;
while (held.length) held.shift()();
await settle(); await settle(); await settle();
s = wiring.decide(a, ctxOf(light, 'a'));
assert.ok(s.baked && s.bind.key.includes('key-1,1,1') && !s.bind.key.includes('key-2'), s.bind.key);
s = wiring.decide(sized, ctxOf(light2, 'a'));
assert.ok(s.baked && s.bind.key.includes('key-2,-1,1'));

// ---- the asset changed in the library since the page read it: the answer is of other content
entries.chair = { record: { digest: OTHER } };
const chair = root('added:c', `${PL}C_copy1`, [1, 1, 1], 'chair');
chair.userData.source.mesh = modelMeshKey(OTHER, [1, 1, 1]);
const light3 = lightOf([[chair.userData.source.actor, [1, 1, 1]]]);
light3.models.placements[0].asset = 'chair'; light3.models.placements[0].digest = OTHER;
serve('chair', DIGEST, [1, 1, 1], layoutRecord(DIGEST, [1, 1, 1]));      // (the server's: of other content)
assert.equal(wiring.decide(chair, ctxOf(light3, 'c')).reason, 'loading-layout');
await settle(); await settle(); await settle();
assert.equal(wiring.decide(chair, ctxOf(light3, 'c')).reason, 'asset-changed');

// ---- a layout that can't be read: unreadable, and not asked again
entries.lamp = { record: { digest: 'f'.repeat(64) } };
const lamp = root('added:l', `${PL}L_copy1`, [1, 1, 1], 'lamp');
lamp.userData.source.mesh = modelMeshKey('f'.repeat(64), [1, 1, 1]);
const light4 = lightOf([[lamp.userData.source.actor, [1, 1, 1]]]);
light4.models.placements[0].asset = 'lamp'; light4.models.placements[0].digest = 'f'.repeat(64);
const n0 = asked.length, warn = console.warn, warned = [];
console.warn = text => warned.push(text);
assert.equal(wiring.decide(lamp, ctxOf(light4, 'l')).reason, 'loading-layout');
await settle(); await settle(); await settle();
console.warn = warn;
assert.equal(warned.length, 1);
assert.equal(wiring.decide(lamp, ctxOf(light4, 'l')).reason, 'unreadable');
wiring.decide(lamp, ctxOf(light4, 'l'));
assert.equal(asked.length, n0 + 1, 'a failed layout is not asked again');

// ---- a part whose record the page could not place: live, and why
assert.equal(wiring.decide(a, ctxOf(light, 'a', { placed: c => !c.endsWith('_1') })).reason, 'part-missing');
// ---- no Build's light, or a quick build: live, nothing asked
const n1 = asked.length;
assert.equal(wiring.decide(a, ctxOf(null, 'a', { build: 'unbuilt' })).reason, 'unbuilt');
assert.equal(wiring.decide(a, ctxOf(null, 'a', { build: 'quick' })).reason, 'quick');
assert.equal(asked.length, n1);

console.log('model_light: ok');
