// The pictures of the user's materials made from pictures (stage L4b; the asset library plan, 10.1 and 10.3): a card's
// sample drawn in the page's Game look as the Build writes the material (its page record: material_page.py), a wall
// panel or a patch tiled at its repeat, as the look picker's Materials side draws the game's (zone_rows_wiring.js
// prepareSample). The Open window's Assets side shows them on its Materials cards (pictureOf: its colour picture as the
// Build makes it until the sample is drawn, one a frame from the draw loop), and the picker's Mine cards are drawn by
// prepare. named(id): how many made pieces of the open map or prefab name the material (the Assets side's In this map).
//
// createMaterialCards takes what it needs of app.js as one argument object.
import * as THREE from 'three';
import { readMaterial } from './asset_api.js';
import { data, pieces, roots } from './editor_state.js';
import { assetOf, namedZones } from './made_materials.js';
import { paintSources } from './paint_materials.js';
import { SAMPLES, sampleUvs } from './material_side.js';

const el = (tag, props = {}) => Object.assign(document.createElement(tag), props);
// a sample's box in view units (x along, y up, z out), as the picker's: a wall panel two tiles long, a patch two tiles square
const SAMPLE_BOX = { panel: [-192, 192, -128, 128, -8, 8], patch: [-192, 192, -6, 6, -192, 192] };
const SIDE = 256;

export function createMaterialCards({ material, materialCache, materialKey, track }) {
  const pages = new Map();          // id|revision -> a promise of its page material's id (its tables registered)
  const pictures = new Map(), waiting = [];      // id|revision -> its drawn canvas; the jobs to draw
  // a material's page record into the scene's tables: its page material's id
  function pageOf(id, revision) {
    const key = `${id}|${revision}`;
    if (!pages.has(key)) {
      pages.set(key, readMaterial(id).then(page => {
        if (!data) return null;
        for (const [k, t] of Object.entries(page.textures ?? {})) data.textures[k] ??= { ...t };
        for (const [k, m] of Object.entries(page.materials ?? {})) data.materials[k] ??= m;
        return page.material;
      }).catch(() => { pages.delete(key); return null; }));
    }
    return pages.get(key);
  }
  /** The sample of a material (`row`: {asset or id, revision, repeat, tiling}) for a use `on` (wall, floor, ground, or
   *  slot: a panel): a promise of { paint(canvas), dispose } or null where it can't be drawn. */
  async function prepare(on, row) {
    const id = await pageOf(row.asset ?? row.id, row.revision);
    if (!id) return null;
    const [key, tint] = materialKey({}, id);
    track(materialCache, key, () => material(id, tint));
    const mat = await materialCache.get(key);
    const b = SAMPLE_BOX[SAMPLES[on] ?? 'panel'];
    const geometry = new THREE.BoxGeometry(b[1] - b[0], b[3] - b[2], b[5] - b[4]);
    const p = geometry.attributes.position, n = geometry.attributes.normal;
    geometry.setAttribute('uv', new THREE.BufferAttribute(sampleUvs(p.array, n.array, row.repeat ?? [192, 192], b), 2));
    geometry.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(4 * p.count).fill(255), 4, true));
    // (its normal map's frame: three's tangents, their sign turned as the Build's are: made_models.js)
    geometry.computeTangents();
    const t = geometry.attributes.tangent;
    for (let i = 0; i < t.count; i++) t.setW(i, -t.getW(i));
    const group = new THREE.Group();
    group.add(new THREE.Mesh(geometry, mat));
    const box = new THREE.Box3().setFromObject(group);
    return { paint: canvas => pieces.paintPicture(group, box, canvas), dispose: () => geometry.dispose() };
  }
  /** A Materials card's picture (a row of the listing: GET /assets/materials.json): a canvas, its colour picture shown
   *  until its sample is drawn. */
  function pictureOf(row) {
    const key = `${row.id}|${row.revision}`;
    const canvas = el('canvas', { width: SIDE, height: SIDE });
    const copy = () => canvas.getContext('2d').drawImage(pictures.get(key), 0, 0);
    if (!pictures.has(key)) {
      const kept = el('canvas', { width: SIDE, height: SIDE });
      pictures.set(key, kept);
      if (row.sample) {
        const img = new Image();
        img.onload = () => { if (!kept.dataset.drawn) { kept.getContext('2d').drawImage(img, 0, 0, SIDE, SIDE); kept.dispatchEvent(new Event('drawn')); } };
        img.src = row.sample;
      }
      waiting.push({ row, canvas: kept, job: null, asked: false });
    }
    copy();
    pictures.get(key).addEventListener('drawn', copy);
    canvas.dataset.material = row.id;
    return canvas;
  }
  /** Called each frame before the view is drawn: one card's sample made ready, or drawn. */
  function drawFrame() {
    const next = waiting[0];
    if (!next) return;
    if (!next.asked) {
      next.asked = true;
      prepare('wall', { asset: next.row.id, revision: next.row.revision, repeat: next.row.facts?.repeat ?? null })
        .then(job => { next.job = job ?? 'none'; }, () => { next.job = 'none'; });
      return;
    }
    if (!next.job) return;
    if (next.job === 'none') { waiting.shift(); return; }
    let ok = false;
    try { ok = next.job.paint(next.canvas); } catch { ok = false; }
    if (!ok) return;           // (the view too small this frame: the next)
    next.job.dispose();
    waiting.shift();
    next.canvas.dataset.drawn = '1';
    next.canvas.dispatchEvent(new Event('drawn'));
  }
  /** Count pieces of the open map or prefab naming the material on a zone. For Replace, also count placements of
   *  models using it directly or on their wreck (the import plan's uses.models, even for wrecks never drawn). */
  function named(id, models = []) {
    const users = new Set(models);
    let n = 0;
    for (const r of roots.values()) {
      if (r.userData.deleted) continue;
      const g = r.userData.source.added?.generated;
      if (g?.kind === 'model' ? users.has(g.model?.asset) : namedZones(g).some(([, e]) => assetOf(e)?.asset === id)
          || paintSources(r.userData.source.added).some(ref => ref.asset === id)) n++;
    }
    return n;
  }
  /** A material saved again: its pictures and page asked for anew. */
  function changed(id) {
    for (const k of [...pictures.keys()]) if (!id || k.startsWith(`${id}|`)) pictures.delete(k);
    for (const k of [...pages.keys()]) if (!id || k.startsWith(`${id}|`)) pages.delete(k);
  }
  return { pictureOf, prepare, drawFrame, named, changed, get busy() { return waiting.length > 0; } };
}
