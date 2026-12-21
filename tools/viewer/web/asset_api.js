// The user's assets asked of the server (research/editor-contracts.md sections 27, 27a and 27b; asset_page.py,
// asset_writes.py and asset_weight.py): one home for the routes under /assets/ that the Open window's Assets side, the
// Import a model window and the asset view use. Each call answers the server's JSON or throws its refusal (api.js call:
// the Error's message is the server's words, with status and body). An upload goes by XMLHttpRequest, the one way a
// page hears how far a body has gone (fetch does not), and can be stopped part way; nothing is kept of a file cut off.
import { call, refusal, sendJson } from './api.js';

const id = aid => encodeURIComponent(aid);

/** The models (asset_page.listing): {models: [row], folder, deleted}. */
export const listModels = (words = '') => call('GET', `/assets/models.json${words ? `?q=${encodeURIComponent(words)}` : ''}`, undefined,
  { init: { cache: 'no-store' } });
/** A model's page record (asset_page.model). */
export const readModel = aid => call('GET', `/assets/models/${id(aid)}.json`);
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
 *  and `abort()`, which stops it (the promise then throws an Error with `aborted`); `bundle`: a bundle of assets;
 *  `picture`: a material's picture (material_writes.py: its own pile, the reader's limit). */
export function uploadModel(file, progress = () => {}, { bundle = false, picture = false } = {}) {
  const xhr = new XMLHttpRequest();
  const done = new Promise((resolve, reject) => {
    // (a bundle of assets, ?bundle=import: a larger limit, asset_writes.IMPORT_BYTES)
    xhr.open('POST', picture ? `/assets/pictures?name=${encodeURIComponent(file.name ?? 'picture')}`
      : `/assets/uploads?name=${encodeURIComponent(file.name ?? 'model.glb')}${bundle ? '&bundle=import' : ''}`);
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
/** A deleted asset put back (`kind` model or material; the deleted list's rows say theirs). */
export const restoreModel = (entry, kind = 'model') => call('POST', '/assets/restore', { kind, entry });

// ---- materials made from pictures (research/editor-contracts.md sections 27g and 27i; material_page.py,
// material_writes.py, material_reading.py)
/** The materials: {materials: [row], folder, deleted}, each row with its record's and sample's addresses and facts. */
export const listMaterials = (words = '') => call('GET', `/assets/materials.json${words ? `?q=${encodeURIComponent(words)}` : ''}`, undefined,
  { init: { cache: 'no-store' } });
/** A material's page record (material_page.record). */
export const readMaterial = aid => call('GET', `/assets/materials/${id(aid)}.json`, undefined, { init: { cache: 'no-store' } });
/** A picture sent (uploadModel's, its pile): {done, abort}. */
export const uploadPicture = (file, progress = () => {}) => uploadModel(file, progress, { picture: true });
/** A picture let go (`keepalive`: sent on as the page itself goes). */
export const dropPicture = (token, keepalive = false) =>
  call('DELETE', `/assets/pictures/${token}`, undefined, keepalive ? { init: { keepalive: true } } : {}).catch(() => null);
/** The reading of pictures sent together: each one's role and why, the refusals, what is left out, the green, a name. */
export const readPictures = uploads => call('POST', '/assets/materials/reading.json', { uploads });
/** A draft's page record ({source?, pictures, fields, name}): what the material view draws before it is saved. */
export const draftMaterial = body => call('POST', '/assets/materials/draft.json', body);
/** A draft saved as a new material: {kind, id, name, revision}. */
export const saveNewMaterial = body => call('POST', '/assets/materials.json', body);
/** A material's edit at the revision it was made on ({expectedRevision, changes, pictures?, fields?, asNew?}). */
export const saveMaterial = (aid, body) => call('PUT', `/assets/materials/${id(aid)}.json`, body);
export const renameMaterial = (aid, expectedRevision, name) => saveMaterial(aid, { expectedRevision, changes: { name } });
export const duplicateMaterial = (aid, name = null) => call('POST', `/assets/materials/${id(aid)}/duplicate`, name ? { name } : {});
export const starMaterial = (aid, on) => call('POST', `/assets/materials/${id(aid)}/favourite`, { on });
export const deleteMaterial = (aid, expectedRevision) => call('DELETE', `/assets/materials/${id(aid)}.json?expectedRevision=${expectedRevision}`);
// Saved looks (look_writes.py, stage M6): the listing, a rename, a copy, a star and a delete; a look saved from a wall,
// read and given to walls are look_window.js's and saved_look_wiring.js's own calls.
export const listLooks = (words = '') => call('GET', `/assets/looks.json${words ? `?q=${encodeURIComponent(words)}` : ''}`, undefined,
  { init: { cache: 'no-store' } });
export const renameLook = (aid, expectedRevision, name) => call('PUT', `/assets/looks/${id(aid)}.json`, { expectedRevision, changes: { name } });
export const duplicateLook = (aid, name = null) => call('POST', `/assets/looks/${id(aid)}/duplicate`, name ? { name } : {});
export const starLook = (aid, on) => call('POST', `/assets/looks/${id(aid)}/favourite`, { on });
export const deleteLook = (aid, expectedRevision) => call('DELETE', `/assets/looks/${id(aid)}.json?expectedRevision=${expectedRevision}`);
/** The address of a saved material's picture. */
export const materialFileAddress = (aid, name, sha256) => `/assets/materials/${id(aid)}/file?name=${encodeURIComponent(name)}&sha256=${sha256}`;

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
/** The saved assets and dependencies a pack will carry, and the stamp to hold the download to. */
export const previewPack = (selected, signal) => call('POST', '/assets/packs/preview', { selected }, { init: { signal } });
/** The checked ZIP. Keep the name the server chose after making it safe for a file. */
export async function exportPack(selected, stamp, name, signal) {
  const response = await sendJson('POST', '/assets/packs/export', { selected, stamp, name }, { signal });
  if (!response.ok) throw await refusal(response);
  const file = response.headers.get('Content-Disposition')?.match(/filename\*=UTF-8''([^;]+)/i)?.[1];
  return { blob: await response.blob(), file: file ? decodeURIComponent(file) : `${name}.zip` };
}
/** A bundle sent (uploadModel's, `bundle`) checked whole and judged against the library (asset_exchange.plan), or
 *  {ok: false, refused}. Nothing is written. */
export const checkBundle = token => call('GET', `/assets/bundles/${token}.json`, undefined, { init: { cache: 'no-store' } });
/** The bundle written as judged: `choices` {key: 'keep' | 'replace'} for each conflict, `seen` {key: {state, revision,
 *  digest, reuse}} as the check said them (asset_exchange.seen_of). */
export const importBundle = (token, choices, seen) => call('POST', `/assets/bundles/${token}/import`, { choices, seen });
