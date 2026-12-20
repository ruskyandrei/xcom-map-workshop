// The asset view's Bake preview (the asset library plan, 9.3; stage L3b; contracts 27f): the dock's Bake preview
// button and the light chip beside it. A press asks the server (bake_preview.py) for the Build's own relight of the
// model alone on the blank stage, with the view's unsaved edits, its stage's light and its turn; the job's progress
// shows on the chip with Cancel, and once it is ready the model is lit by it, part by part as a placed model is
// (baked_light.js with `stage`: its own atlases, lent to the shared uniforms only while the view draws: hold). Nothing
// is baked unless asked (decision D18): opening a model, or changing what it is baked from, only looks for a kept
// preview of exactly those inputs; a save of the model waits for the looks in flight and holds the next back until it
// has ended (saving, saved: F-971). A preview whose inputs differ from the view's now is stale: the model is lit live
// and the chip says why. The rules are asset_bake_rules.js.
//
// createAssetBake takes what it needs as one argument object, made by asset_view.js: `now()` the model open
// ({ aid, record, base, edit, readOnly, charts: the light charts' line }) or null, `parts()` its drawn meshes, `stage()` the stage light's inputs,
// `turn()` the turn it is drawn at, `look()` the Look; `shown(tiles)` tells the view a preview's built tiles
// (or null).
import { bakeOverview, bakeStatus, cancelBake, startBake } from './asset_api.js';
import { bakeRequest, chipLine, chipState, costWords, staleReasons, startProblem } from './asset_bake_rules.js';
import { createBakedLight } from './baked_light.js';
import { layoutFile } from './model_light.js';

const POLL = 400;

export function createAssetBake({ $, flashHint, hasExtension, now, parts, stage, turn, look, shown = () => {} }) {
  let job = null, jobFor = null, poll = null, error = null, estimate = null;
  // the preview the model is lit by now: { request, preview, light (the stage's baked light), kept }
  let bound = null, newest = null, token = 0;
  // (the Lightmap view draws the model's parts its own way while it is on: no preview is put on them meanwhile)
  let suspended = false;

  const requestNow = () => {
    const v = now();
    return v ? bakeRequest({ record: v.record, base: v.base, edit: v.edit, stage: stage(), turn: turn() }) : null;
  };
  function release() {
    if (!bound) return;
    bound.light.reset();
    bound = null;
    shown(null);
  }
  // the newest preview's light put on the model's parts (a stage instance of baked_light.js); false where it can't be
  async function bind(preview, request, kept) {
    const mine = ++token;
    release();
    const meshes = parts();
    if (!meshes.length) return false;
    const root = { userData: { source: { id: 'model', added: {} }, parts: meshes } };
    const light = createBakedLight({ data: { textures: {}, lights: [] }, roots: new Map([['model', root]]), assetUrl: u => u, hasExtension, stage: true });
    try {
      const file = await layoutFile(preview.layout);
      if (mine !== token) return false;
      await light.setBuild(preview.light);
      const lit = await light.load();
      if (mine !== token || suspended) { light.reset(); return false; }
      if (!lit) throw new Error(light.state().why ?? 'its lightmaps could not be read');
      const placement = preview.light.models.placements[0];
      light.refresh({ built: new Map([['model', { model: true, key: preview.key, parts: placement.parts.map(p => p.component), layout: file }]]) });
      bound = { request, preview, light, kept };
      shown(preview.tiles ?? null);
      return true;
    } catch (e) {
      light.reset();
      error = e.message;
      return false;
    }
  }
  // (the newest preview made or found, its request, and whether it lights the model: stale ones never do)
  async function settle() {
    if (suspended) { release(); draw(); return; }
    const req = requestNow();
    const stale = newest ? staleReasons(newest.request, req) : [];
    if (newest && !stale.length && bound?.preview !== newest.preview) await bind(newest.preview, newest.request, newest.kept);
    else if (stale.length && bound) release();
    draw();
  }
  function draw() {
    const req = requestNow(), stale = newest ? staleReasons(newest.request, req) : [];
    const s = chipState({ job, shown: Boolean(bound), stale, error, look: look(), kept: bound?.kept });
    const chip = $('assetLightChip');
    // (which light charts the Build lays its lightmap on, and why: the asset view's, stage C1)
    const charts = now()?.charts;
    chip.textContent = s.words; chip.title = charts ? `${s.tip}\n${charts}` : s.tip; chip.dataset.tone = s.tone;
    const line = chipLine({ stale, error: bound ? null : error });
    $('assetBakeLine').textContent = line; $('assetBakeLine').hidden = !line; $('assetBakeLine').title = s.tip;
    const running = job?.state === 'running';
    $('assetBake').hidden = running; $('assetBakeCancel').hidden = !running;
    const v = now(), why = startProblem({ open: Boolean(v), readOnly: v?.readOnly });
    $('assetBake').disabled = Boolean(why);
    $('assetBake').title = why ?? costWords(estimate);
  }
  /** A model opened, or read again: the old preview let go, a kept one of the view's inputs looked for. */
  function loaded() {
    // (a job for another model is cancelled and forgotten: its answer lights nothing; one for this model, read again
    // after a save, is followed on, and its answer is stale where the model changed)
    if (job?.state === 'running' && jobFor !== now()?.aid) { void cancel(true); job = null; stopPoll(); }
    release(); newest = null; error = null; estimate = null;
    const v = now();
    if (!v) { draw(); return; }
    void bakeOverview(v.aid).then(o => { if (now()?.aid === v.aid) { estimate = o.estimate; if (o.running && !job) follow(o.running, null); draw(); } }).catch(() => null);
    look_();
  }
  // a kept preview of exactly the view's inputs, where the server has one (a look: nothing is built)
  // (the looks asked and not answered yet; a save of the model under way, from saving to saved, and whether a look waits
  // for it: the server answers a bake of the revision a save replaces 409, asset-changed, which the browser logs, so no
  // look is in flight while a save is sent nor asked while one is: F-971)
  let lookToken = 0, saveDone = null, endSave = null, lookAfterSave = false;
  const inFlight = new Set();
  function look_() {
    if (saveDone) { lookAfterSave = true; return; }
    const v = now(), req = requestNow();
    if (!v || !req) { draw(); return; }
    if (newest && !staleReasons(newest.request, req).length) { void settle(); return; }
    const mine = ++lookToken, aid = v.aid;
    const asking = startBake(aid, { ...req, look: true });
    inFlight.add(asking);
    void asking.finally(() => inFlight.delete(asking)).then(answer => {
      if (mine !== lookToken || now()?.aid !== aid) return;
      if (answer.state === 'ready') { newest = { request: req, preview: answer.preview, kept: true }; error = null; }
      return settle();
    }).catch(() => { if (mine === lookToken) draw(); });
    draw();
  }
  /** What the bake is made from changed (an edit, the stage's light, the turn): stale or current again, said. */
  let changeTimer = null;
  function changed() {
    clearTimeout(changeTimer);
    // (a drag changes it many times a second: the kept preview looked for once it rests)
    changeTimer = setTimeout(look_, 250);
    void settle();
  }
  /** A save begins (asset_view.js save): no kept preview is looked for until it ends (saved), and the answer comes once
   *  every look asked before it is answered, so the save is sent with none in flight: none is asked of the revision the
   *  save replaces (the server answers such a look 409, asset-changed; F-971). */
  function saving() {
    clearTimeout(changeTimer); lookToken++;
    if (!saveDone) saveDone = new Promise(resolve => { endSave = resolve; });
    return Promise.allSettled([...inFlight]);
  }
  /** The save ended, saved or not (the model read again after it, loaded): the look it held back asked now, of the
   *  model as the view has it, and a Bake preview pressed meanwhile started. */
  function saved() {
    if (!saveDone) return;
    endSave(); saveDone = endSave = null;
    if (lookAfterSave) { lookAfterSave = false; look_(); }
  }
  /** The dock's Bake preview: the job started (or the kept preview of the same inputs found); pressed while the model is
   *  saved, once the save has ended, of the revision it gave. */
  async function bake() {
    if (saveDone) await saveDone;
    const v = now(), why = startProblem({ open: Boolean(v), readOnly: v?.readOnly });
    if (why) { flashHint(why); return; }
    if (job?.state === 'running') { flashHint('A Bake preview is running: Cancel it first'); return; }
    const req = requestNow(), aid = v.aid;
    error = null;
    try {
      const answer = await startBake(aid, req);
      if (now()?.aid !== aid) return;
      if (answer.state === 'ready') {
        newest = { request: req, preview: answer.preview, kept: true };
        flashHint('Bake preview: these inputs were baked before; the kept preview is shown');
        await settle();
        return;
      }
      follow(answer, req);
      flashHint(`Bake preview started: ${costWords(estimate).replace(/^Bake preview: /, '')}`);
    } catch (e) {
      error = e.body?.code === 'build-slot' || e.body?.code === 'bake-busy' ? e.message : e.message;
      flashHint(`Bake preview not started: ${e.message}`);
      draw();
    }
  }
  function follow(view, req) {
    job = view; jobFor = view.asset;
    const request = req, mine = view.id;
    stopPoll();
    const step = async () => {
      if (job?.id !== mine) return;
      let next;
      try { next = await bakeStatus(mine); } catch (e) { error = e.message; job = null; draw(); return; }
      if (job?.id !== mine) return;
      job = next;
      if (next.state === 'running') { draw(); poll = setTimeout(step, POLL); return; }
      job = null;
      // (a late answer for another model, or for inputs this view no longer has, lights nothing: settle says stale)
      if (next.state === 'ready' && now()?.aid === next.asset && request) {
        newest = { request, preview: next.preview, kept: false };
        estimate = { seconds: next.preview.seconds, from: 'last' };
        error = null;
        flashHint(`Bake preview ready in ${Math.round(next.seconds)} s`);
      } else if (next.state === 'failed') { error = next.error ?? 'it failed'; flashHint(`Bake preview failed: ${error}`); }
      else if (next.state === 'cancelled') flashHint('Bake preview cancelled');
      await settle();
    };
    poll = setTimeout(step, POLL);
    draw();
  }
  function stopPoll() { clearTimeout(poll); poll = null; }
  /** Cancel: the job asked to stop (it says cancelled when its build has). */
  async function cancel(quiet = false) {
    if (job?.state !== 'running') return;
    try { await cancelBake(job.id); if (!quiet) flashHint('Bake preview: cancelling…'); } catch (e) { if (!quiet) flashHint(`Not cancelled: ${e.message}`); }
  }
  /** The model closed: its job cancelled, its light let go. */
  function closed() {
    if (job?.state === 'running') void cancel(true);
    stopPoll(); job = null; release(); newest = null; error = null; clearTimeout(changeTimer);
    draw();
  }
  $('assetBake').onclick = () => void bake();
  $('assetBakeCancel').onclick = () => void cancel();

  return {
    loaded, changed, closed, bake, cancel, draw, saving, saved,
    /** The Lightmap view on (true: the preview's light taken off the parts, none put on) or off (put back). */
    suspend: on => { suspended = Boolean(on); void settle(); },
    /** The view drawn with the preview's light lent to the shared uniforms (only while it lights the model). */
    hold: drawIt => (bound ? bound.light.hold(drawIt) : drawIt()),
    get lit() { return Boolean(bound); },
    /** The test hooks' look at it. */
    info: () => {
      const req = requestNow(), stale = newest ? staleReasons(newest.request, req) : [];
      return { job: job ? { id: job.id, state: job.state, phase: job.phase, progress: job.progress ?? null } : null, shown: Boolean(bound),
               kept: bound?.kept ?? null, stale, error, key: (bound ?? newest)?.preview?.key ?? null, chip: $('assetLightChip').textContent,
               chipTip: $('assetLightChip').title,
               light: bound ? bound.light.state() : null, tiles: bound?.preview?.tiles?.counts ?? null, estimate };
    },
  };
}
