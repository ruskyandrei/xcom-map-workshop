// The user's assets asked of the server (research/editor-contracts.md sections 27, 27a and 27b; asset_page.py,
// asset_writes.py and asset_weight.py): one home for the routes under /assets/ that the Open window's Assets side, the
// Import a model window and the asset view use. Each call answers the server's JSON or throws its refusal (api.js call:
// the Error's message is the server's words, with status and body). An upload goes by XMLHttpRequest, the one way a
// page hears how far a body has gone (fetch does not), and can be stopped part way; nothing is kept of a file cut off.
import { call } from './api.js';

const id = aid => encodeURIComponent(aid);

/** The models (asset_page.listing): {models: [row], folder, deleted}. */
export const listModels = (words = '') => call('GET', `/assets/models.json${words ? `?q=${encodeURIComponent(words)}` : ''}`, undefined,
  { init: { cache: 'no-store' } });
/** A model's page record (asset_page.model). */
export const readModel = aid => call('GET', `/assets/models/${id(aid)}.json`, undefined, { init: { cache: 'no-store' } });
/** The solids a collision mode makes at the saved size and pivot: {mode, solids, notes}. */
export const collisionOf = (aid, mode, cell = null) =>
  call('GET', `/assets/models/${id(aid)}/collision.json?mode=${encodeURIComponent(mode)}${cell != null ? `&cell=${cell}` : ''}`);
/** What one placement of the model does to the tiles round it with that collision, at its saved size and pivot
 *  (asset_page.tiles: model_tiles.of_asset): {id, mode, cell, counts, words, filled, partly, gaps, covers} or {none}. */
export const tilesOf = (aid, mode, cell = null, turn = 0) =>
  call('GET', `/assets/models/${id(aid)}/tiles.json?mode=${encodeURIComponent(mode)}${cell != null ? `&cell=${cell}` : ''}${turn ? `&turn=${turn}` : ''}`);
/** The deleted models kept: {deleted: [{kind, id, entry, name, revision, when}]}. */
export const deletedModels = () => call('GET', '/assets/deleted.json', undefined, { init: { cache: 'no-store' } });
/** What one placement of the model adds to a map (asset_weight.asset_box); `project` the open project's id, whose last
 *  build may give a placement's light. */
export const modelWeight = (aid, project = null) => call('GET', `/assets/models/${id(aid)}/weight.json${project ? `?project=${encodeURIComponent(project)}` : ''}`);
/** A model's light layout at a scale and, for the Lightmap view, a density not saved yet (model_light.py): its record. */
export const lightLayout = (aid, scale, density = null) =>
  call('GET', `/assets/models/${id(aid)}/light.json?scale=${scale.join(',')}${density != null ? `&density=${density}` : ''}`);
/** Bake preview (bake_preview.py, contracts 27f): what runs and the expected time; a preview started (or the kept one:
 *  `look` asks only for that); a job's state; a job cancelled. */
export const bakeOverview = aid => call('GET', `/assets/bakes.json?asset=${id(aid)}`, undefined, { init: { cache: 'no-store' } });
export const startBake = (aid, request) => call('POST', '/assets/bakes', { asset: aid, ...request });
export const bakeStatus = job => call('GET', `/assets/bakes/${encodeURIComponent(job)}.json`, undefined, { init: { cache: 'no-store' } });
export const cancelBake = job => call('POST', `/assets/bakes/${encodeURIComponent(job)}/cancel`, {});
/** The forecast of a document as it is (asset_weight.forecast_box). */
export const forecastWeight = (document, project = null) => call('POST', '/assets/weight', { document, project });

/** A file sent to be imported, its progress told (`progress(sent, total)`): a promise of {upload, bytes, fileName}
 *  and `abort()`, which stops it (the promise then throws an Error with `aborted`); `bundle`: a bundle of assets. */
export function uploadModel(file, progress = () => {}, { bundle = false } = {}) {
  const xhr = new XMLHttpRequest();
  const done = new Promise((resolve, reject) => {
    // (a bundle of assets, ?bundle=import: a larger limit, asset_writes.IMPORT_BYTES)
    xhr.open('POST', `/assets/uploads?name=${encodeURIComponent(file.name ?? 'model.glb')}${bundle ? '&bundle=import' : ''}`);
    xhr.setRequestHeader('Content-Type', 'application/octet-stream');
    xhr.upload.onprogress = e => progress(e.loaded, e.lengthComputable ? e.total : file.size);
    xhr.onload = () => {
      let body = {};
      try { body = JSON.parse(xhr.responseText || '{}'); } catch { /* none */ }
      if (xhr.status >= 200 && xhr.status < 300) resolve(body);
      else reject(Object.assign(new Error(body.error || `The server said ${xhr.status}`), { status: xhr.status, body }));
    };
    xhr.onerror = () => reject(Object.assign(new Error('The file could not be sent to the editor\'s server'), { status: 0, body: {} }));
    xhr.onabort = () => reject(Object.assign(new Error('Cancelled'), { aborted: true, status: 0, body: {} }));
    xhr.send(file);
  });
  return { done, abort: () => xhr.abort() };
}
/** What the reader makes of an upload (asset_writes.check). */
export const checkUpload = token => call('GET', `/assets/uploads/${token}.json`, undefined, { init: { cache: 'no-store' } });
/** The upload imported as a new model: {kind, id, name, revision}. */
export const importUpload = (token, name, tags, more = {}) => call('POST', `/assets/uploads/${token}/save`, { name, tags, ...more });
/** The upload let go (Cancel). */
export const dropUpload = token => call('DELETE', `/assets/uploads/${token}`).catch(() => null);

/** A model's edits saved at the revision they were made on (`changes`: only the fields edited); `asNew` {name}: a new
 *  model of the same file. A 409's body has the revision saved since. */
export const saveModel = (aid, expectedRevision, changes, asNew = null) =>
  call('PUT', `/assets/models/${id(aid)}.json`, { expectedRevision, changes, ...(asNew ? { asNew } : {}) });
export const renameModel = (aid, expectedRevision, name) => saveModel(aid, expectedRevision, { name });
export const duplicateModel = (aid, name = null) => call('POST', `/assets/models/${id(aid)}/duplicate`, name ? { name } : {});
export const starModel = (aid, on) => call('POST', `/assets/models/${id(aid)}/favourite`, { on });
export const deleteModel = (aid, expectedRevision) => call('DELETE', `/assets/models/${id(aid)}.json?expectedRevision=${expectedRevision}`);
export const restoreModel = entry => call('POST', '/assets/restore', { kind: 'model', entry });

// ---- passing assets on (research/editor-contracts.md section 27e; asset_exchange.py)
/** What the upload would change of the model `aid` if it were reimported from it (asset_reimport.preview_of), or
 *  {ok: false, refused}. Nothing is written. */
export const reimportCheck = (aid, token) => call('GET', `/assets/models/${id(aid)}/reimport.json?upload=${token}`, undefined, { init: { cache: 'no-store' } });
/** The model's next revision from the upload, at the revision the preview was made over. */
export const reimportModel = (aid, token, expectedRevision, more = {}) => call('POST', `/assets/models/${id(aid)}/reimport`, { upload: token, expectedRevision, ...more });
/** What an export of a model (kind 'model') or a prefab (kind 'prefab', `models` with its models) would hold. */
export const exportSummary = (kind, aid, models = true) =>
  call('GET', `/assets/bundles/${kind}/${id(aid)}.json${kind === 'prefab' ? `?models=${models ? 1 : 0}` : ''}`, undefined, { init: { cache: 'no-store' } });
/** The address of a bundle's file, to save (a link's `download`). */
export const bundleAddress = (kind, aid, models = true) => `/assets/bundles/${kind}/${id(aid)}.zip${kind === 'prefab' ? `?models=${models ? 1 : 0}` : ''}`;
/** A bundle sent (uploadModel's, `bundle`) checked whole and judged against the library (asset_exchange.plan), or
 *  {ok: false, refused}. Nothing is written. */
export const checkBundle = token => call('GET', `/assets/bundles/${token}.json`, undefined, { init: { cache: 'no-store' } });
/** The bundle written as judged: `choices` {key: 'keep' | 'replace'} for each conflict, `seen` {key: {state, revision}}
 *  as the check said them. */
export const importBundle = (token, choices, seen) => call('POST', `/assets/bundles/${token}/import`, { choices, seen });
