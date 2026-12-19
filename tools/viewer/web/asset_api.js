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
export const tilesOf = (aid, mode, cell = null) =>
  call('GET', `/assets/models/${id(aid)}/tiles.json?mode=${encodeURIComponent(mode)}${cell != null ? `&cell=${cell}` : ''}`);
/** The deleted models kept: {deleted: [{kind, id, entry, name, revision, when}]}. */
export const deletedModels = () => call('GET', '/assets/deleted.json', undefined, { init: { cache: 'no-store' } });
/** What one placement of the model adds to a map (asset_weight.asset_box); `project` the open project's id, whose last
 *  build may give a placement's light. */
export const modelWeight = (aid, project = null) => call('GET', `/assets/models/${id(aid)}/weight.json${project ? `?project=${encodeURIComponent(project)}` : ''}`);
/** The forecast of a document as it is (asset_weight.forecast_box). */
export const forecastWeight = (document, project = null) => call('POST', '/assets/weight', { document, project });

/** A file sent to be imported, its progress told (`progress(sent, total)`): a promise of {upload, bytes, fileName}
 *  and `abort()`, which stops it (the promise then throws an Error with `aborted`). */
export function uploadModel(file, progress = () => {}) {
  const xhr = new XMLHttpRequest();
  const done = new Promise((resolve, reject) => {
    xhr.open('POST', `/assets/uploads?name=${encodeURIComponent(file.name ?? 'model.glb')}`);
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
export const importUpload = (token, name, tags) => call('POST', `/assets/uploads/${token}/save`, { name, tags });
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
