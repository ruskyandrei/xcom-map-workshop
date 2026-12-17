// Read one saved snapshot per navigation. The read runs alongside scene.json. A late reply still
// supplies the document to restore, even when we have already started building the entire map.
import { SCHEMA, SCHEMA_VERSION, validAdded } from './project.js';

export function readProject(id, load) {
  const started = performance.now();
  const read = { id };
  const settle = result => (read.result = { ...result, ms: Math.round(performance.now() - started) });
  read.done = load(id).then(doc => settle({ doc }), error => settle({ error }));
  return read;
}

const listOrNone = value => value === undefined || Array.isArray(value);
export const readableEdits = doc => listOrNone(doc?.overrides) && listOrNone(doc?.added) && typeof doc?.source?.sha256 === 'string';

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
  return load(doc.added.filter(validAdded)).catch(() => null);
}
