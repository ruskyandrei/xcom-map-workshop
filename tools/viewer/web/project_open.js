// Read one saved snapshot per navigation. The read runs alongside scene.json. A late reply still
// supplies the document to restore, even when we have already started building the entire map.
import { SCHEMA, SCHEMA_VERSION, targetKey, validAdded, validOverride } from './project.js';
import { isStream, sourceKey } from './piece_records.js';
import { paintOwner, validPaintRecords, validStarter } from './surface_paint.js';

export function readProject(id, load) {
  const started = performance.now();
  const read = { id };
  const settle = result => (read.result = { ...result, ms: Math.round(performance.now() - started) });
  read.done = load(id).then(doc => settle({ doc }), error => settle({ error }));
  return read;
}

const listOrNone = value => value === undefined || Array.isArray(value);
export const readableEdits = doc => listOrNone(doc?.overrides) && listOrNone(doc?.added) && typeof doc?.source?.sha256 === 'string'
  && doc.surfacePaint === undefined && !(doc.overrides ?? []).some(r => r?.surfacePaint !== undefined)
  && (doc.added ?? []).every(r => r?.surfacePaint === undefined || (doc.schemaVersion >= 25 && paintOwner(r)))
  && validStarter(doc) && validPaintRecords(doc.added ?? [], doc.starterSurface);

// This controls speculative work only. The document session always performs its normal checks
// and handles diagnostics, mismatched sources, recovery and redirects, even after a failed read.
export function earlyProject(read, map, scene) {
  const doc = read?.result?.doc;
  if (!doc || doc.id !== read.id || doc.schema !== SCHEMA || !Number.isInteger(doc.schemaVersion)
      || doc.schemaVersion < 1 || doc.schemaVersion > SCHEMA_VERSION || !readableEdits(doc)
      || !map || map.outdated || scene.scope !== 'map' || scene.preview || doc.source.map !== map.id
      || !doc.source.sha256 || doc.source.sha256 !== scene.source?.sha256) return null;
  return doc;
}

// Library records live under their own keys. Start loading them while the base pieces load.
// A failed batch can be retried by the usual restore. Individual failures keep the usual notices.
export function startTemplates(doc, load) {
  if (!doc?.added?.length) return null;
  let last, report;
  const pending = load(doc.added.filter(validAdded), (...args) => {
    last = args;
    report?.(...args);
  }).catch(() => null);
  // Base progress owns the overlay until applyState takes it over. Report the last batch
  // there as well, so a slow donor read still shows meaningful progress.
  return progress => {
    report = progress;
    if (last) report?.(...last);
    return pending;
  };
}

// The user's models the project places (the asset library plan, 7.3): their records and meshes asked for while the base
// pieces load, so that a heavy model does not slow the open; a model missing or failing is told of by the restore.
// `read`: the model wiring's readAhead (model_wiring.js), given the placements; null where there are none.
export function startModels(doc, read) {
  const placed = (doc?.added ?? []).filter(r => validAdded(r) && r.generated?.kind === 'model');
  return placed.length ? read(placed).catch(() => null) : null;
}

// Use the same deletion predicate as the saved override reader. A hidden mesh of a base actor
// remains a helper even when its other components are deleted.
export const deletedPart = o => isStream(o) || (!o.hidden && !o.environment);

// A clear mark alone never hides a piece. Only defer an unambiguous base deletion, all its
// components together. Keep dependencies that need a real render root during restoration eager.
export function deferredPieces(doc, scene, families) {
  const pending = new Set();
  if (!doc?.overrides?.length || !families || families.map !== scene.name || families.exportProblem
      || !Array.isArray(families.assemblies) || !Array.isArray(families.landing)) return pending;
  const deleted = new Set(), seen = new Set();
  for (const r of doc.overrides) {
    const t = r?.target;
    if (t?.package !== scene.name || t.level !== 'base') continue;
    const key = targetKey(t);
    if (seen.has(key)) deleted.delete(key);
    else if (r.deleted === true && validOverride(r) && Object.keys(r).length === 2 && Object.keys(t).length === 3)
      deleted.add(key);
    seen.add(key);
  }
  if (!deleted.size) return pending;

  const blocked = new Set(families.landing);
  for (const group of families.assemblies) {
    if (!Array.isArray(group?.members)) return pending;
    for (const name of group.members) blocked.add(name);
  }
  for (const list of [scene.spawns, scene.lights, scene.effects, scene.sounds, scene.flares]) {
    if (list != null && !Array.isArray(list)) return pending;
    for (const entity of list ?? []) blocked.add(entity?.actor);
  }
  for (const e of doc.added ?? []) if (e?.from?.package === scene.name) blocked.add(e.from.actor);
  if (Array.isArray(doc.groups)) for (const g of doc.groups)
    if (Array.isArray(g?.members)) for (const m of g.members) if (m?.package === scene.name) blocked.add(m.actor);
  if (Array.isArray(doc.areaLightBindings)) for (const b of doc.areaLightBindings) blocked.add(b?.owner?.target?.actor);
  for (const o of scene.objects) {
    if (o.layer !== 'base' || o.sourcePackage !== scene.name || !deleted.has(sourceKey(o))) continue;
    if (!deletedPart(o) || o.prefab || o.partner || o.areaLights?.length || o.referencedBy?.length
        || o.sceneryRole === 'helper' || o.provenance || !o.component || !scene.meshes?.[o.mesh]
        || scene.meshes[o.mesh].kind === 'skeletal' || o.initialState || o.initialBlasts || o.initialFlags || o.sizeBy)
      blocked.add(o.actor);
  }
  for (const o of scene.objects)
    if (o.layer === 'base' && o.sourcePackage === scene.name && !blocked.has(o.actor) && deleted.has(sourceKey(o)))
      pending.add(o.id);
  return pending;
}

// Ask for made shapes in advance of the normal assembly batches. Demand reads use the same
// cache. They still own retry, donor fallback and error reporting. Never reorder the pieces.
export async function warmShapes(objects, meshes, cache, load) {
  const needed = new Map();
  for (const obj of objects) if (meshes[obj.mesh]?.made && !cache.has(obj.mesh)) needed.set(obj.mesh, obj);
  const next = needed.values();
  async function worker() {
    for (const obj of next) {
      if (cache.has(obj.mesh)) continue;
      try { await load(obj); } catch { /* buildRoot retries when it reaches this piece */ }
    }
  }
  await Promise.all(Array.from({ length: Math.min(4, needed.size) }, worker));
}
