// The asset view's Bake preview (the asset library plan, 9.3; stage L3b; contracts 27f), pure: what a request gives
// the server (bake_preview.py), what makes a preview stale and how that is said, the light chip's words and the cost
// said before a bake runs. The wiring is asset_bake.js.

// the edit's fields that change what a Bake preview makes (asset_writes.EDITABLE but the name and the tags); and its
// break, by its baked shadow alone (asset_breaks.py bakedShadow: a model of none casts nothing into the bake)
export const BAKE_FIELDS = Object.freeze(['size', 'pivot', 'slots', 'collision', 'light', 'flags']);
const shadowOf = breaks => (breaks?.bakedShadow === 'none' ? 'none' : 'kept');
// (the request's baked shadow: the break it sends, or as saved where it sends none)
const shadowAsked = request => ('breaks' in (request?.changes ?? {}) ? shadowOf(request.changes.breaks) : null);
const FIELD_WORDS = Object.freeze({ size: 'its size', pivot: 'its pivot', slots: 'a glow strength', collision: 'its collision',
                                    light: 'its light density', flags: 'its flags' });

const same = (a, b) => JSON.stringify(a ?? null) === JSON.stringify(b ?? null);

/** The request for a preview of the model as the view has it now: { revision, digest, changes, stage, turn }, the
 *  changes the edit's fields that shape the bake where they differ from the saved record's (`base`: its edit). */
export function bakeRequest({ record, base, edit, stage, turn = 0 }) {
  const changes = {};
  for (const k of BAKE_FIELDS) if (!same(base[k], edit[k])) changes[k] = structuredClone(edit[k]);
  // (the whole break, so the server's draft is one a save would take, sent only where its baked shadow changed)
  if (shadowOf(base.breaks) !== shadowOf(edit.breaks)) changes.breaks = structuredClone(edit.breaks ?? null);
  return { revision: record.revision, digest: record.digest, changes, stage: structuredClone(stage), turn };
}

/** What differs between the request a preview was made for and the one the view would make now: [] while it is current,
 *  else the reasons in words, each once ('its size', 'the sun', 'the test light', ...). */
export function staleReasons(baked, now) {
  if (!baked || !now) return [];
  if (baked.revision !== now.revision || baked.digest !== now.digest) return ['the model was saved or reimported since'];
  const out = [];
  for (const k of BAKE_FIELDS) if (!same(baked.changes[k], now.changes[k])) out.push(FIELD_WORDS[k]);
  if (shadowAsked(baked) !== shadowAsked(now)) out.push('its baked shadow');
  if (!same(baked.stage?.sun, now.stage?.sun)) out.push('the sun');
  if (baked.stage?.map !== now.stage?.map) out.push('the map\'s sky light');
  if (!same(baked.stage?.light, now.stage?.light)) out.push(now.stage?.light && baked.stage?.light ? 'the test light' : now.stage?.light ? 'the test light switched on' : 'the test light switched off');
  if (baked.turn !== now.turn) out.push('its turn');
  return out;
}

const list = words => (words.length < 2 ? words.join('') : `${words.slice(0, -1).join(', ')} and ${words[words.length - 1]}`);
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);

/** The light chip's words and tone: { words, tone ('live' | 'busy' | 'baked' | 'stale' | 'warn'), tip }. `job` the
 *  running job's view (bake_preview.py's), `shown` whether a preview lights the model now, `stale` staleReasons' list for
 *  the newest preview, `error` the last failure's words, `look` 'game' or another (a preview is drawn in the Game look). */
export function chipState({ job = null, shown = false, stale = [], error = null, look = 'game', kept = false }) {
  if (job && job.state === 'running') {
    const p = job.progress, pct = p?.total ? ` ${Math.round(100 * Math.min(1, (p.done ?? 0) / p.total))}%` : '';
    return { words: `Baking${pct}`, tone: 'busy', tip: `Bake preview ${job.stage ?? job.phase ?? 'running'}: Cancel stops it` };
  }
  if (stale.length) {
    return { words: 'Live light', tone: 'stale',
             tip: `The Bake preview is stale (${list(stale)} changed since): the model is lit live. Bake preview again for its light.` };
  }
  if (shown) {
    return look === 'game' ? { words: kept ? 'Baked (kept)' : 'Baked', tone: 'baked', tip: 'Lit by its Bake preview: the Build\'s own relight of it alone on the blank stage' }
      : { words: 'Baked', tone: 'baked', tip: 'Its Bake preview shows in the Game look (the Neutral and Source looks draw live light)' };
  }
  if (error) return { words: 'Live light', tone: 'warn', tip: `The Bake preview did not finish: ${error}` };
  return { words: 'Live light', tone: 'live', tip: 'Lit live by the light chosen; a baked Build bakes each placement\'s own. Bake preview bakes it here.' };
}

/** The line a stale or failed preview leaves beside the chip, or ''. */
export function chipLine({ stale = [], error = null }) {
  if (stale.length) return `Stale: ${list(stale)} changed`;
  if (error) return `Not baked: ${error}`;
  return '';
}

/** The expected time a bake takes, said before it runs: from the server's overview (bake_preview.py: the last run's
 *  time, scaled by the triangles, or a first bake's by the model's size). */
export function costWords(estimate) {
  if (!estimate || !Number.isFinite(estimate.seconds)) return 'Bake preview: the Build\'s relight of the model alone (a minute or so)';
  const s = estimate.seconds, time = s < 90 ? `about ${Math.max(5, Math.round(s / 5) * 5)} s` : `about ${Math.round(s / 60)} min`;
  const from = estimate.from === 'last' ? 'as the last one took, for its triangles' : 'a first one, by the model\'s size';
  return `Bake preview: ${time} (${from}). It uses the build slot while it runs; Cancel stops it`;
}

/** Why a bake can't start now, in words, or null: no model open, read only, or the view in a state the bake ignores. */
export function startProblem({ open, readOnly }) {
  if (!open) return 'Open a model first';
  if (readOnly) return 'This model is read only here: it is not baked from this editor';
  return null;
}

export const reasonsWords = list;
export const sentence = cap;
