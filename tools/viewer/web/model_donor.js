// The piece of the map a placed model is copied from (the asset library plan, 7.1, "The donor"): the twin of
// tools/viewer/model_donor.py, which says the rule, over the export's records. Both are held to
// tests/model_donor_cases.json (shared_cases_test.mjs, test_model_donor.py). Pure: it imports nothing.

export const PLAIN = ['XComLevelActor', 'StaticMeshActor'];
const EPS = 1e-4;
const IDENTITY = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]];

const identity = m => m == null || (Array.isArray(m) && m.length === 4
  && m.every((row, i) => Array.isArray(row) && row.length === 4 && row.every((v, j) => Math.abs(Number(v) - IDENTITY[i][j]) <= EPS)));

/** null when the export record `obj` can be a model's donor in the map `pkg`, else why not, in words. */
export function usableDonor(obj, pkg) {
  if (!obj || typeof obj !== 'object') return 'not a piece';
  if (!PLAIN.includes(obj.actorClass)) return `not a plain piece (${obj.actorClass})`;
  if (obj.layer !== 'base' || String(obj.sourcePackage ?? '').toLowerCase() !== String(pkg).toLowerCase()) return 'not a piece of the map\'s own level';
  if (!obj.mesh) return 'it draws no mesh';
  if (obj.collides === false) return 'its collision is off';
  if (obj.pieceFlags?.bodySetup === false) return 'its mesh has no simple collision';
  const scale = obj.scale ?? [1, 1, 1];
  if (scale.length !== 3 || scale.some(v => Math.abs(Number(v) - 1) > EPS)) return 'it is sized';
  if (!identity(obj.componentTransform)) return 'its mesh is set off from its actor';
  if (obj.hidden || obj.environment) return obj.hidden ? 'it is hidden' : 'it is part of the sky';
  if (obj.partner || obj.prefab) return 'it is part of an assembly';
  return null;
}

// (a texture lightmap first: a baked Build gives a model a lightmap of its own only on such a donor, F-572)
const weight = obj => [obj.lightmap ? 0 : 1, PLAIN.indexOf(obj.actorClass), (obj.materials ?? []).length, obj.paint ? 1 : 0];
// (Python's str order: by code point, as model_donor.py's min compares the actor's path)
const before = (a, b) => {
  const wa = weight(a), wb = weight(b);
  for (let k = 0; k < wa.length; k++) if (wa[k] !== wb[k]) return wa[k] - wb[k];
  return a.actor < b.actor ? -1 : a.actor > b.actor ? 1 : 0;
};

/** The donor of a model in the map `pkg` among the export's `objects`: {actor, component, mesh, from, hint}, or null. */
export function chooseDonor(objects, pkg, hint = null) {
  const byActor = new Map();
  for (const obj of objects ?? []) {
    // (an actor's components in the map's own level: the same path in an inherited level is another piece)
    if (obj && typeof obj.actor === 'string' && obj.layer === 'base' && String(obj.sourcePackage ?? '').toLowerCase() === String(pkg).toLowerCase())
      byActor.set(obj.actor, [...(byActor.get(obj.actor) ?? []), obj]);
  }
  const good = [...byActor.values()].filter(parts => parts.length === 1 && usableDonor(parts[0], pkg) === null).map(parts => parts[0]);
  if (!good.length) return null;
  let pick = null;
  if (hint && typeof hint === 'object' && String(hint.package ?? '').toLowerCase() === String(pkg).toLowerCase() && hint.level === 'base') {
    pick = good.find(o => o.actor === hint.actor) ?? null;
    // (a hint without a lightmap where a piece with one lends: the model would have no baked light)
    if (pick && !pick.lightmap && good.some(o => o.lightmap)) pick = null;
  }
  const taken = pick !== null;
  pick ??= [...good].sort(before)[0];
  return { actor: pick.actor, component: pick.component ?? null, mesh: pick.mesh ?? null,
           from: { package: pick.sourcePackage ?? null, level: 'base', actor: pick.actor }, hint: taken };
}
