// Game materials named on a made piece's zones, drawn (the asset library plan, 11.1 and 11.2; stage M2's second half):
// a wall's face's surface and band, its trim, a floor's or roof's top and underside, a ground shape's top, each naming a
// game material by its path (made_materials.js, the record's one rule). The page draws them from what the Build makes
// of them: the server lowers the piece's zones as the Build lowers them (POST /materials/zones.json: their slots, a
// wall face's zones mapped by their slots, a slab's or ground shape's into its surfaces; refused, unknown, missing and
// left zones kept as rows), then gives the materials' records (POST /materials/records.json: the textures and records
// of the material index, in /library/materials.json's shapes). The answer goes into editor_state.js's zoneAnswers by
// the piece's zone key (made_free.js zoneKey), and every piece of that key is drawn again (made_handles.js applyWall).
// A material the page cannot draw, or a zone the Build leaves off, keeps the look's own there and is said on the
// piece's panel line (zoneLine): never an error.
//
// Here: wantZones (asked once a key, the pieces drawn again when it answers), loadZoneMaterials (a project or prefab
// opened: every piece's answer read before it is drawn), prepareZones (a prefab's card and placing) and the test hooks
// setZoneMaterial and zoneMaterialOf. createZoneWiring takes what it needs of app.js as one argument object.
import { call } from './api.js';
import { data, roots, zoneAnswers } from './editor_state.js';
import { isFree, zoneKey } from './made_free.js';
import { assetOf, gameZone, namedZones, setZone, zoneLine } from './made_materials.js';
import { inChunks } from './made_shells.js';
import { PAINT_CHANGE, paintTarget } from './surface_paint.js';
import { invalidatePaintMaterial, paintSources } from './paint_materials.js';

// the most paths one records request takes (material_index.py PATHS_MOST)
const PATHS_MOST = 64;
export function createZoneWiring({ applyWall, wallState, madeShape, material, materialCache, materialKey, track }) {
  const asked = new Map();
  // Include pieces temporarily absent from the scene (undo and prefab previews).
  const picturedByKey = new Map();
  // the records of the materials an answer's slots name, into the scene's tables (data.materials, data.textures): their
  // ids by path, and the paths none could be had for
  async function records(paths) {
    const ids = {}, unread = [];
    for (const chunk of inChunks([...new Set(paths)], PATHS_MOST)) {
      try {
        const answer = await call('POST', '/materials/records.json', { paths: chunk });
        for (const a of answer.answers ?? []) {
          for (const [k, t] of Object.entries(a.textures ?? {})) data.textures[k] ??= { ...t, url: (a.base ?? '') + t.url };
          for (const [k, m] of Object.entries(a.materials ?? {})) data.materials[k] ??= m;
        }
        for (const p of chunk) {
          const found = answer.found?.[p];
          if (found && data.materials[found.key]) ids[p] = found.key; else unread.push(p);
        }
      } catch {
        unread.push(...chunk);
      }
    }
    return { ids, unread };
  }
  // the page records of the materials from pictures an answer's slots name (GET /assets/materials/<id>.json, its
  // textures the DDS files of the Build's exact blocks: material_page.py), into the scene's tables: their ids by
  // 'asset:<id>', and the ones none could be had for
  async function pictured(assets) {
    const ids = {}, unread = [];
    for (const aid of [...new Set(assets)]) {
      try {
        const answer = await call('GET', `/assets/materials/${encodeURIComponent(aid)}.json`);
        for (const [k, t] of Object.entries(answer.textures ?? {})) data.textures[k] ??= { ...t };
        for (const [k, m] of Object.entries(answer.materials ?? {})) data.materials[k] ??= m;
        if (data.materials[answer.material]) ids[`asset:${aid}`] = answer.material; else unread.push(`asset:${aid}`);
      } catch {
        unread.push(`asset:${aid}`);
      }
    }
    return { ids, unread };
  }
  // The answer of a piece's zones (asked of the server once a key; a failure answers with nothing drawn)
  // (`fresh`: asked again over what is kept, which a texture handle's drag kept a preview of: zone_rows.js previewAnswer)
  function answerOf(generated, fresh = false) {
    const key = zoneKey(generated);
    if (!key) return Promise.resolve(null);
    if (zoneAnswers.has(key) && !fresh) return Promise.resolve(zoneAnswers.get(key));
    if (asked.has(key)) return asked.get(key);
    const dependencies = namedZones(generated).map(([, e]) => assetOf(e)?.asset).filter(Boolean);
    if (dependencies.length) picturedByKey.set(key, new Set(dependencies));
    const asking = (async () => {
      let answer;
      try {
        answer = await call('POST', '/materials/zones.json', { generated });
      } catch (error) {
        answer = { slots: [], rows: namedZones(generated).map(([zone, e]) => ({ zone, material: e?.material?.game ?? null, status: 'unknown',
                                                                                 words: error.message })) };
      }
      if (asked.get(key) !== asking) return null;
      const slots = answer.slots ?? [];
      const game = await records(slots.filter(s => s.path).map(s => s.path));
      const mine = await pictured(slots.filter(s => s.asset).map(s => s.asset));
      const idOf = s => (s.asset ? mine.ids[`asset:${s.asset}`] : game.ids[s.path]);
      const bySlot = Object.fromEntries(slots.filter(idOf).map(s => [s.slot, idOf(s)]));
      const kept = { ...answer, ids: bySlot, unread: [...game.unread, ...mine.unread] };
      if (asked.get(key) !== asking) return null;
      zoneAnswers.set(key, kept);
      return kept;
    })().finally(() => { if (asked.get(key) === asking) asked.delete(key); });
    asked.set(key, asking);
    return asking;
  }
  /** A piece's zones wanted by the drawing (scene_pieces.js madeShapeOf): asked once, then every piece of that key drawn
   *  again in them. */
  function wantZones(generated, fresh = false) {
    const key = zoneKey(generated);
    if (!key || (zoneAnswers.has(key) && !fresh) || asked.has(key)) return;
    answerOf(generated, fresh).then(answer => {
      if (!answer || answer !== zoneAnswers.get(key)) return;
      for (const r of roots.values()) {
        const g = r.userData.source.added?.generated;
        if (!r.userData.deleted && isFree(g) && zoneKey(g) === key) applyWall(r, wallState(r));
      }
    });
  }
  /** The answers of the zones some added records name (a project or prefab opened: document_state.js), read before
   *  they are drawn. Gives no sentence: a zone not drawn says so on its piece's panel. */
  async function loadZoneMaterials(added) {
    await Promise.all((added ?? []).map(e => e?.generated).filter(isFree).map(g => answerOf(g)));
    return [];
  }
  /** A prefab's or a clip's entries ({ source, state }) ready to draw in their named zones' materials (prefab_place.js
   *  prefabClip: its card and the placing preview, clipboard.js previewGroup, draw only what is loaded): each answer
   *  read, then each named material loaded as the piece's own are. */
  async function prepareZones(entries) {
    const made = (entries ?? []).filter(e => isFree(e.state?.generated) && zoneKey(e.state.generated));
    await Promise.all(made.map(e => answerOf(e.state.generated)));
    await Promise.all(made.flatMap(e => {
      const ids = Object.values(zoneAnswers.get(zoneKey(e.state.generated))?.ids ?? {});
      const materials = madeShape(e.source, e.state.generated).materials ?? [];
      return [...new Set(materials.filter(m => ids.includes(m)))].map(m => {
        const [key, tint] = materialKey(e.source, m);
        track(materialCache, key, () => material(m, tint));
        return materialCache.get(key)?.catch(() => null);
      });
    }));
  }
  /** The test hook: the piece `id`'s zone `zone` set to name the game material `path` (null: naming nothing), one undo
   *  step, through the record's rule (made_materials.js setZone). Gives { generated } or { problem }. */
  async function setZoneMaterial(id, zone, path, { setWall, mapping = null } = {}) {
    const root = roots.get(id), g = root?.userData.source.added?.generated;
    if (!g) return { problem: { code: 'piece', words: 'no added piece of that id' } };
    const next = setZone(g, zone, path === null ? null : gameZone(path, mapping));
    if (next.problem) return next;
    const before = wallState(root), after = { ...before, generated: next.generated };
    if (before.surfacePaint && !paintTarget(next.generated, before.surfacePaint.surfaces[0].palette))
      return { problem: { code: 'surface-paint', words: PAINT_CHANGE } };
    setWall(root, after, before);
    await answerOf(next.generated);
    return next;
  }
  /** The test hook's read: what piece `id`'s zone names, its row as the server lowered it, and the material id drawn in
   *  each of its slots. */
  function zoneMaterialOf(id, zone) {
    const root = roots.get(id), g = root?.userData.source.added?.generated;
    if (!g) return null;
    const answer = zoneAnswers.get(zoneKey(g)) ?? null, row = answer?.rows?.find(r => r.zone === zone) ?? null;
    const entry = namedZones(g).find(([z]) => z === zone)?.[1] ?? null;
    return { entry, row, drawn: (row?.slots ?? []).map(s => ({ slot: s, id: root.userData.source.materials?.[s] ?? null,
                                                               name: data.materials[root.userData.source.materials?.[s]]?.name ?? null })),
             line: zoneLine(g, answer) };
  }
  /** One of the user's materials saved again: every made piece naming it asked of the server anew and drawn again, so
   *  it draws the library's revision and its rows can offer "Update to revision n" (zone_rows.js newerOf). */
  function materialSaved(aid) {
    invalidatePaintMaterial(aid);
    for (const [key, assets] of picturedByKey) {
      if (!assets.has(aid)) continue;
      zoneAnswers.delete(key);
      asked.delete(key);
      picturedByKey.delete(key);
    }
    for (const r of roots.values()) {
      const g = r.userData.source.added?.generated;
      if (!r.userData.deleted && paintSources(r.userData.source.added).some(ref => ref.asset === aid))
        applyWall(r, wallState(r));
      if (!r.userData.deleted && isFree(g) && namedZones(g).some(([, e]) => assetOf(e)?.asset === aid)) wantZones(g, true);
    }
  }
  return { loadZoneMaterials, materialRecords: records, materialSaved, prepareZones, setZoneMaterial, wantZones, zoneAnswer: answerOf, zoneMaterialOf };
}
