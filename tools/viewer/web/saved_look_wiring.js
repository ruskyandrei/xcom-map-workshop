// Saved looks in the editor (the asset library plan, 12.4; mock 8A; stage M6): a made wall's look of the user's own,
// one card that sets the whole wall. What a look keeps, and what giving it does, is the server's rule
// (tools/viewer/look_writes.py, saved_looks.py); the page asks it. Here:
// - the listing (GET /assets/looks.json), read once and again after a save, rename, duplicate or delete (changed);
// - a look's sample: a wall three tiles long in its base look given the look by the server, drawn in the Game look as
//   the picker's look samples are (prepare), seen from face 1 or face 2; the Assets side's card pictures from it, one a
//   frame (pictureOf, drawFrame);
// - a look given to a made wall and the walls a look change takes with it (made_looks_wiring.js lookTargets: a room's
//   or a run's walls, or every wall picked), one undo step: the server gives each wall's numbers, then the wall is made
//   again on the base look's donor with them, as a look change does (setMadeLook); what did not fit is said (apply);
// - the picker's Looks side's Yours (pickerSide: the cards' list, their samples and what a click does);
// - how many walls of what is open show a look as saved (here: the listing's `left`, the fields each wall keeps).
//
// createSavedLooks takes what it needs of app.js as one argument object, when app.js makes it. Its own state is the
// listing and the cards' pictures.
import * as THREE from 'three';
import { call } from './api.js';
import { listLooks } from './asset_api.js';
import { data, geometryCache, pieces, roots } from './editor_state.js';
import { catalogued, loadLooks, lookFromEntry } from './looks.js';
import { appliedWords, sameData, showsLook } from './look_words.js';
import { freeRequest, isFree } from './made_free.js';
import { madeRequest, plainLook } from './made_requests.js';
import { fromOf } from './piece_records.js';
import { faceLooks } from './wall_faces.js';
import { WALL_LOOKS } from './walls.js';

const SIDE = { width: 512, height: 384 };
const el = (tag, props = {}) => Object.assign(document.createElement(tag), props);

export function createSavedLooks({ assetUrl, boundsOf, faceTemplate, flashHint, gltfLoader, lookTargets, madeShape, material,
                                   materialCache, materialKey, prepareZones, previewGroup, setMadeLook, track, wallTemplate }) {
  let listing = null, reading = null;
  const pictures = new Map(), waiting = [];      // id|revision|side -> its drawn canvas; the jobs to draw

  /** The listing (GET /assets/looks.json): { looks, left }, read once until changed. */
  function list() {
    if (listing) return Promise.resolve(listing);
    if (reading) return reading;
    // A picker still waiting for an invalidated list follows the latest read, even after a late error.
    const request = listLooks().then(answer => {
      if (reading !== request) return list();
      listing = answer;
      return answer;
    }, error => {
      if (reading !== request) return list();
      throw error;
    }).finally(() => { if (reading === request) reading = null; });
    reading = request;
    return reading;
  }
  /** A look saved, renamed, duplicated, deleted or restored: the listing read again when next asked, its pictures
   *  drawn again. */
  function changed(id = null) {
    listing = reading = null;
    for (const k of [...pictures.keys()]) if (!id || k.startsWith(`${id}|`)) pictures.delete(k);
  }
  /** A material from pictures saved: the listing read again, whose `drawn` is new for the looks that name it. */
  function materialSaved() { listing = reading = null; }

  /** The look a saved look's base is (looks.js lookFromEntry's, the default look's, or a plain one), or { why }. */
  async function baseLook(choices) {
    if (choices?.plain === true) return plainLook('wall');
    const look = choices?.look;
    if (look == null) return WALL_LOOKS[0];
    if (typeof look === 'string') return WALL_LOOKS.find(l => l.id === look) ?? WALL_LOOKS[0];
    const list = await loadLooks('wall');
    if (list.error) return { why: list.error };
    const entry = catalogued('wall', look);
    return entry ? lookFromEntry('wall', entry) : { why: `its base look, ${String(look.mesh).split('.').at(-1)}, is in none of the editor's catalogues` };
  }
  /** The server's answer of the look `row` given to the walls' requests (each in the free form). */
  const given = (row, targets) => call('POST', '/assets/looks/applied.json', { look: row.id, targets });

  /** A saved look's sample, ready to draw: a wall three tiles long in its base look given the look, its faces' other
   *  looks and its zones' materials read, seen from face `side`: { paint(canvas) } or null where it can't be made. */
  async function prepare(row, side = 'A') {
    const look = await baseLook(row.choices);
    if (look.why) return null;
    const template = await wallTemplate(look);
    const sample = freeRequest(madeRequest('fracWall', look, { x0: 0, x1: 288, openings: [], seed: 1 }, Boolean(look.plain)));
    const answer = await given(row, [sample]);
    const generated = answer.applied?.[0]?.generated;
    if (!generated) return null;
    await Promise.all(faceLooks(generated.wall).map(f => faceTemplate(f.look)));
    await prepareZones([{ source: template, state: { generated } }]);
    const shape = madeShape(template, generated);
    if (!shape.mesh) return null;
    const source = { ...template, ...shape, id: `sample:look:${row.id}`, matrix: new THREE.Matrix4().toArray(), hidden: false,
                     added: { from: fromOf(template), generated } };
    track(geometryCache, source.mesh, () => gltfLoader.loadAsync(assetUrl(data.meshes[source.mesh].url)));
    await geometryCache.get(source.mesh);
    for (const m of source.materials) {
      const [key, tint] = materialKey(source, m);
      track(materialCache, key, () => material(m, tint));
      await materialCache.get(key);
    }
    const frame = new THREE.Matrix4(), box = boundsOf([source], frame);
    if (box.isEmpty()) return null;
    // (face 2: the sample turned round about its middle, as the picker's face B cards)
    const c = box.getCenter(new THREE.Vector3());
    const matrix = side === 'B'
      ? new THREE.Matrix4().makeTranslation(c.x, c.y, c.z).multiply(new THREE.Matrix4().makeRotationY(Math.PI)).multiply(new THREE.Matrix4().makeTranslation(-c.x, -c.y, -c.z))
      : new THREE.Matrix4();
    return { paint: canvas => pieces.paintPicture(previewGroup([{ source, matrix }], null, frame), box, canvas) };
  }
  /** A look's card picture (the Assets side's, the window's Open): a canvas, drawn by drawFrame when its sample is
   *  ready. */
  function pictureOf(row, side = 'A') {
    // (kept by what it shows: the listing's `drawn`, its content and each material from pictures it names)
    const key = `${row.id}|${row.drawn ?? row.revision}|${side}`;
    const canvas = el('canvas', { width: SIDE.width, height: SIDE.height });
    const copy = () => { const kept = pictures.get(key); if (kept?.dataset.drawn) canvas.getContext('2d').drawImage(kept, 0, 0); canvas.dataset.drawn = kept?.dataset.drawn ?? ''; };
    if (!pictures.has(key)) {
      const kept = el('canvas', { width: SIDE.width, height: SIDE.height });
      pictures.set(key, kept);
      waiting.push({ row, side, canvas: kept, job: null, asked: false });
    }
    copy();
    pictures.get(key).addEventListener('drawn', copy, { once: true });
    canvas.dataset.look = row.id;
    return canvas;
  }
  /** Called each frame before the view is drawn: one card's sample made ready, or drawn. */
  function drawFrame() {
    const next = waiting[0];
    if (!next) return;
    if (!next.asked) {
      next.asked = true;
      prepare(next.row, next.side).then(job => { next.job = job ?? 'none'; }, () => { next.job = 'none'; });
      return;
    }
    if (!next.job) return;
    if (next.job === 'none') { waiting.shift(); return; }
    let ok = false;
    try { ok = next.job.paint(next.canvas); } catch { ok = false; }
    if (!ok) return;           // (the view too small this frame: the next)
    waiting.shift();
    next.canvas.dataset.drawn = '1';
    next.canvas.dispatchEvent(new Event('drawn'));
  }

  /** The look `row` given to the made wall `root` and the walls a look change takes with it, one undo step: the
   *  server gives each one's numbers (its size, place, gaps and break pattern its own), then each is made again on the
   *  base look's donor (setMadeLook); what did not fit is said in the hint. */
  async function apply(root, row) {
    const look = await baseLook(row.choices);
    if (look.why) { flashHint(`${row.name} can't be given: ${look.why}`); return null; }
    const targets = lookTargets(root, 'wall');
    let answer;
    try { answer = await given(row, targets.map(r => freeRequest(r.userData.source.added.generated))); }
    catch (e) { flashHint(`${row.name} can't be given: ${e.message}`); return null; }
    const numbers = new Map(), notes = [];
    targets.forEach((r, k) => {
      const a = answer.applied[k];
      // (a wall that shows the look already keeps its numbers as they are: nothing to make again)
      const now = freeRequest(r.userData.source.added.generated).wall;
      if (a?.generated) numbers.set(r.userData.source.id, sameData(now, a.generated.wall) ? now : a.generated.wall);
      notes.push(...(a?.notes ?? []), ...(a?.problem ? [a.problem] : []));
    });
    // (each wall's own numbers, the server's, whatever it had: a wall already in the look takes them too)
    // (a copy each time: the change writes the base look into what it is given)
    await setMadeLook(root, 'wall', look, { reshape: (n, plain, r) => structuredClone(numbers.get(r?.userData.source.id) ?? n),
                                           words: appliedWords(`${row.name.toLowerCase()} (your look)`, targets.length, notes) });
    return { targets: targets.length, notes };
  }

  /** The picker's Looks side's Yours for the made wall `root` (look_picker.js spec.saved): the listing's looks, their
   *  samples, and a click giving the whole wall the look. */
  function pickerSide(root) {
    return { list: () => list().then(a => a.looks ?? []), prepare: row => prepare(row, 'A'),
             onChoose: row => { void apply(root, row); }, current: () => currentOf(root) };
  }
  // (the saved look a wall shows as saved, by the listing kept now, or null)
  function currentOf(root) {
    const n = root && isFree(root.userData.source.added?.generated) ? root.userData.source.added.generated.wall : null;
    return n && listing ? (listing.looks ?? []).find(l => l.state === 'ok' && showsLook(n, listing.left, l.choices))?.id ?? null : null;
  }

  /** How many made walls of what is open show the look `row` as saved (the Assets side's In this map), by the fields
   *  each wall keeps of its own (`left`: a listing's). */
  function here(row, left = listing?.left) {
    if (!left || row?.state !== 'ok') return 0;
    let n = 0;
    for (const r of roots.values()) {
      const g = r.userData.source.added?.generated;
      if (!r.userData.deleted && g?.kind === 'fracWall' && isFree(g) && showsLook(g.wall, left, row.choices)) n++;
    }
    return n;
  }
  return { apply, baseLook, changed, drawFrame, here, list, materialSaved, pickerSide, pictureOf, prepare, get busy() { return waiting.length > 0; } };
}
