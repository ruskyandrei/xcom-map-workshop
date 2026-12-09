// The EXALT parts' own models (8 December 2026): a hold area's capture point (the encoder, the transmitter) and a radar
// array drawn as the game shows them, in place of their markers, in every view once they stand in the map (9 December:
// as pieces are).
// - A capture point of the map's own level is its stream's piece, drawn already (spawns_wiring.js placeStreamRoots
//   moves it); one of an added mission's level stands on its donor's map, so it is read from the piece library (GET
//   /library/piece.json: its donor stream's piece).
// - An array saves no mesh: the game gives it ExaltTriArray from a content package as the battle starts (F-342), read
//   once (GET /library/model.json?name=radarArray: library.content_model).
// - A capture point's mesh has its origin at a corner of a tile and fills the tile beside it, so the game shows it in
//   the middle of that tile: its marker, gizmo and the room it needs in its hold area go by its model's footprint
//   about its place (footprint), not by its place itself.
// Here, for spawns_wiring.js: the models drawn at the shown entries' places (placeModels), the footprint of an entry's
// model (footprint), the entry whose model is under the pointer (modelHit), whether an entry is drawn by a model
// (hasModel) and the object that draws it (rootOf: the tile grid goes round it). A model not read (an install without
// the package, a piece the library can't give) keeps its marker.
import * as THREE from 'three';
import { ask } from './api.js';
import { data, roots } from './editor_state.js';
import { movedMatrix } from './gizmo.js';
import { short } from './dom_words.js';
import { isStream } from './piece_records.js';

export function createExaltModels({ buildRoot, world, redraw }) {
  const layer = new THREE.Group(); world.add(layer);
  layer.visible = false;
  const records = new Map();      // a model's id -> its object to build (null while it reads, false where it can't)
  const drawn = new Map();        // an entry's key -> {id, root} (root null while it builds)
  const feet = new Map();         // an entry's key -> {id, rotation, offsets} (its model's footprint about its place)
  const isCapturePoint = o => o?.role === 'captured' && String(o?.group ?? '').startsWith('capture:');
  // the model an entry takes ({id, url}), or null: none, or the map draws it already (a capture point of its own level)
  function modelOf(e) {
    const o = e?.record;
    if (o?.kind === 'radar' && ['stream', 'donor', 'added'].includes(e.layer)) return { id: 'model:radarArray', url: '/library/model.json?name=radarArray' };
    if (isCapturePoint(o) && e.layer === 'donor') {
      return { id: `piece:${e.stream}|${short(o.actor)}`, url: `/library/piece.json?${new URLSearchParams({ package: e.stream, level: 'base', actor: short(o.actor) })}` };
    }
    return null;
  }
  // a capture point of the map's own level: its stream's piece, as the page draws it
  function streamRoot(e) {
    if (!isCapturePoint(e?.record) || e.layer !== 'stream') return null;
    for (const root of roots.values()) {
      const s = root.userData.source;
      if (isStream(s) && s.actor === e.record.actor && (s.stream ?? s.sourcePackage) === e.stream) return root;
    }
    return null;
  }
  // a model's record read once, its tables joined to the page's as a piece of another map's are (library_templates.js)
  function read(model) {
    if (records.has(model.id)) return records.get(model.id);
    records.set(model.id, null);
    ask(model.url).then(record => {
      const obj = record?.objects?.[0];
      if (!obj) { records.set(model.id, false); return; }
      for (const [k, m] of Object.entries(record.meshes ?? {})) data.meshes[k] ??= { ...m, url: record.base + m.url };
      for (const [k, m] of Object.entries(record.materials ?? {})) data.materials[k] ??= m;
      for (const [k, t] of Object.entries(record.textures ?? {})) data.textures[k] ??= { ...t, url: record.base + t.url };
      records.set(model.id, { ...obj, id: model.id, hidden: false, environment: false });
      redraw();
    }).catch(() => records.set(model.id, false));
    return null;
  }
  /** Whether an entry is drawn by a model now (its marker then hidden): its stream's piece, or a model read and built. */
  const hasModel = e => Boolean(streamRoot(e)?.visible) || Boolean(drawn.get(e?.key)?.root);
  /** The object that draws an entry's model (its own, or its stream's piece), or null. */
  const rootOf = e => drawn.get(e?.key)?.root ?? streamRoot(e);
  /** The models of `shown` ([{e, at, rotation}]: an entry, its place and turn now) drawn there, the others taken away;
   *  `visible`: whether they show. */
  function placeModels(shown, visible) {
    layer.visible = visible;
    const keep = new Set();
    for (const { e, at, rotation } of shown) {
      const model = modelOf(e), obj = model ? read(model) : null;
      if (!obj) continue;
      let entry = drawn.get(e.key);
      if (!entry || entry.id !== model.id) {
        if (entry?.root) layer.remove(entry.root);
        // (a root of its own for each entry, built from the meshes and materials the page keeps: a clone would copy its
        // data through JSON, scene_pieces.js buildRoot)
        const mine = entry = { id: model.id, root: null };
        drawn.set(e.key, entry);
        buildRoot(obj).then(root => {
          if (drawn.get(e.key) !== mine) return;
          mine.root = root;
          root.matrixAutoUpdate = false;
          layer.add(root);
          redraw();
        }).catch(() => records.set(model.id, false));
      }
      keep.add(e.key);
      if (entry.root) {
        entry.root.matrix.copy(movedMatrix(obj, at, rotation));
        entry.root.matrixWorldNeedsUpdate = true;
      }
    }
    for (const [key, entry] of drawn) {
      if (keep.has(key)) continue;
      if (entry.root) layer.remove(entry.root);
      drawn.delete(key);
    }
  }
  /** An entry's model's footprint about its place: [x0, y0, x1, y1], its box across with its place at the origin
   *  (game units; a capture point's from its corner, about [6, 1, 89, 90] unturned), or null with no model drawn. Kept
   *  for its turn: it moves, it doesn't turn. rotation: its turn now. */
  function footprint(e, rotation = [0, 0, 0]) {
    const mine = drawn.get(e?.key)?.root, root = mine ?? streamRoot(e);
    if (!root) return null;
    const id = mine ? drawn.get(e.key).id : 'stream', turn = rotation.join(','), kept = feet.get(e.key);
    if (kept && kept.id === id && kept.turn === turn) return kept.offsets;
    // (its meshes as they would stand with its place at the origin, wherever it is drawn now: a stream's piece may be
    // in the middle of a drag)
    const at = movedMatrix(root.userData.source, [0, 0, 0], rotation), box = new THREE.Box3(), part = new THREE.Box3();
    root.updateMatrixWorld(true);
    const inverse = root.matrixWorld.clone().invert(), m = new THREE.Matrix4();
    root.traverse(mesh => {
      if (!mesh.isMesh) return;
      if (!mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox();
      box.union(part.copy(mesh.geometry.boundingBox).applyMatrix4(m.copy(at).multiply(inverse).multiply(mesh.matrixWorld)));
    });
    if (box.isEmpty()) return null;
    const offsets = [box.min.x, box.min.z, box.max.x, box.max.z];      // (the view's z is the game's y)
    feet.set(e.key, { id, turn, offsets });
    return offsets;
  }
  /** The entry among `entries` (those shown) whose model `ray` (a THREE.Ray) meets first, as {key, distance (from the
   *  ray's origin)}, or null. */
  function modelHit(ray, entries) {
    if (!layer.visible) return null;
    const owner = new Map();
    for (const e of entries) {
      const root = drawn.get(e.key)?.root ?? streamRoot(e);
      if (root && (root.visible || drawn.get(e.key)?.root)) owner.set(root, e.key);
    }
    if (!owner.size) return null;
    const hit = new THREE.Raycaster(ray.origin, ray.direction).intersectObjects([...owner.keys()], true)[0];
    for (let node = hit?.object; node; node = node.parent) if (owner.has(node)) return { key: owner.get(node), distance: hit.distance };
    return null;
  }
  return { footprint, hasModel, modelHit, placeModels, rootOf };
}
