// A placed model's baked light on the page (the asset library plan, 9.3, stage L3a; research/editor-contracts.md 26.6):
// the wiring between the project's last baked Build's light (build_light.js), the placed models (model_wiring.js) and
// the drawing (baked_light.js). model_light_rules.js holds what is pure. Here:
// - each placement's light layout (the server's, model_light.py: its page mesh's triangles each in the Build's mesh it
//   is in, each corner's lightmap coordinates) asked for once for each asset's content and signed scale, only where a
//   placement could be lit by it, and kept for the page's life; an answer is kept by what it was asked for, so a late one
//   lights only a placement still of that content and scale, and the next plan asks for what is drawn now;
// - each placement decided after each edit and each Build's light (decide, from build_light.js's plan): lit by the
//   Build's light part by part (its `bind`, which baked_light.js's refresh draws), or live and why;
// - the Model section's line (words) and the test hook's state (stateOf).
//
// createModelLight takes what it needs as one argument object: the model wiring, the baked light's refresh (after a
// layout comes) and a call that fills the piece panel again for the piece picked.
import { call } from './api.js';
import { sameRecord } from './build_light_rules.js';
import { builderMode, data, selected } from './editor_state.js';
import { isModel, modelMeshKey, scaleOf, scaleText } from './made_models.js';
import { builtPlacement, changeOf, layoutFits, layoutKey, lightWords, modelLightState, readLayout } from './model_light_rules.js';

/** A light layout's file (its record's url: model_light.py's, or a Bake preview's) read and checked against its
 *  record: readLayout's { cuts, uvs, none, triangles }; throws where it can't be read or is not the length it says. */
export async function layoutFile(record) {
  const response = await fetch(record.url);
  if (!response.ok) throw new Error(`its file: ${response.status}`);
  const file = readLayout(await response.arrayBuffer(), record);
  if (!file) throw new Error('its file is not the length its record says');
  return file;
}

export function createModelLight({ models, refresh, reselect }) {
  const layouts = new Map();      // layoutKey -> { state: 'loading' | 'ready' | 'failed' | 'changed', record, file, error }
  let states = new Map();         // piece id -> its state (modelLightState's, with `bind` where it is baked)

  // a placement's light layout, asked for once
  function layoutOf(aid, digest, scale) {
    const key = layoutKey(digest, scaleText(scale));
    if (!layouts.has(key)) {
      const entry = { state: 'loading' };
      layouts.set(key, entry);
      call('GET', `/assets/models/${encodeURIComponent(aid)}/light.json?scale=${scaleText(scale)}`).then(async record => {
        // (the asset changed in the library since the page read it: the layout is of other geometry than is drawn)
        if (record.digest !== digest) { Object.assign(entry, { state: 'changed', record }); return; }
        Object.assign(entry, { state: 'ready', record, file: await layoutFile(record) });
      }).catch(error => {
        // (kept as failed for the page's life: asking again after each plan would ask without end)
        Object.assign(entry, { state: 'failed', error: error.message });
        console.warn(`The light layout of ${aid} was not read: ${error.message}`);
      }).then(() => { if (layouts.get(key) === entry) refresh(); });
    }
    return layouts.get(key);
  }

  // what a part of a placement is drawn with: its vertices and their corners of the mesh at scale one (its source
  // geometry: one baked_light.js gave a wrapper keeps its own as bakedFrom)
  const partsOf = root => (root.userData.parts ?? []).map(part => {
    const g = part.userData.bakedFrom ?? part.geometry;
    return { count: g.attributes.position?.count ?? 0, corners: g.userData.modelCorners ?? null };
  });

  /** A placement's state (model_light_rules.js modelLightState's) for build_light.js's plan, given `ctx`: { look (the
   *  Game look on), build (the Build's light: 'ready', or why not), light (its answer, build-light.json), records and
   *  now (the project's records as built and now, by key), key (the placement's), differ (the keys changed since),
   *  reached (a light changed since reaches it), placed (whether the baked light placed a component's record) }. A
   *  baked one carries `bind`: { model, key, parts, layout }. */
  function decide(root, ctx) {
    const o = root.userData.source, g = o.added.generated, aid = g.model.asset, scale = scaleOf(g);
    const entry = models.entryOf(aid), record = entry?.record ?? null;
    if (builderMode) return { baked: false, reason: 'builder' };
    const built = ctx.records?.get(ctx.key) ?? null;
    const inputs = {
      look: ctx.look, build: ctx.build, row: ctx.light ? builtPlacement(ctx.light.models, o.actor) : null, asBuilt: Boolean(built),
      change: built && ctx.differ?.has(ctx.key) ? changeOf(ctx.now?.get(ctx.key) ?? null, built, sameRecord) : null,
      reached: Boolean(ctx.reached), entry,
      drawn: Boolean(record) && o.mesh === modelMeshKey(record.digest, scale) && !data?.meshes[o.mesh]?.box,
      pieces: ctx.light?.pieces ?? {}, placed: ctx.placed ?? (() => true),
    };
    const before = modelLightState({ ...inputs, layout: null });
    if (before.reason !== 'loading-layout') return before;
    const layout = layoutOf(aid, record.digest, scale);
    if (layout.state === 'changed') return { baked: false, reason: 'asset-changed' };
    const fits = layout.state === 'ready' && layoutFits(partsOf(root), layout.file);
    const state = modelLightState({ ...inputs, layout, fits });
    if (state.baked) {
      state.bind = { model: true, key: `${ctx.light.buildId}|${layout.record.key}|${state.parts.join(',')}`, parts: state.parts,
                     layout: layout.file };
    }
    return state;
  }

  /** The states of the placements decided now (`next`: [[root, state]]), each baked one's bind put in `built` (the
   *  plan's map, null without a Build's light), and the piece panel filled again where the picked one's words change. */
  function publish(next, built) {
    const was = states;
    states = new Map(next.map(([root, state]) => [root.userData.source.id, state]));
    if (built) for (const [root, state] of next) if (state.baked) built.set(root.userData.source.id, state.bind);
    const words = s => lightWords(s).text;
    if (selected && states.has(selected) && (!was.has(selected) || words(was.get(selected)) !== words(states.get(selected)))) reselect(selected);
  }

  /** The state of a placed model now: the last decided, or (before any) live as the Game look is off. */
  const stateOf = id => states.get(id) ?? { baked: false, reason: builderMode ? 'builder' : 'look' };
  /** The Model section's line for a placed model (`o` its source): { text, title }. */
  const words = o => lightWords(stateOf(o.id));
  /** What the checks read of a placement: { baked, reason, words, parts, layout (its key, or null) }. */
  function hook(id) {
    const s = stateOf(id);
    return { baked: s.baked, reason: s.reason, words: lightWords(s).text, parts: s.parts ?? null, layout: s.bind?.key ?? null };
  }
  /** The models among roots (for build_light.js). */
  const placed = rootList => rootList.filter(r => isModel(r.userData.source) && !r.userData.deleted);
  return { decide, hook, placed, publish, stateOf, words };
}
