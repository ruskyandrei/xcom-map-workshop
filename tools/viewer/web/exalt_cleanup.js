// EXALT cleanup on the shared map (EXP-139). The writer's twin is tools/bake/exalt_choices.py (exalt_cleanup.py writes).
// Actor choices follow a placed object, including a moved original and each independent copy.
export function validCleanup(value) {
  if (value == null) return true;
  const a = value.actors === undefined ? {} : value.actors;
  return ['game', 'keep'].includes(value.mode) && Object.keys(value).every(k => ['mode', 'actors'].includes(k))
    && a != null && typeof a === 'object' && !Array.isArray(a) && Object.entries(a).every(([key, v]) =>
      /^TheWorld\.PersistentLevel\.[A-Za-z0-9_]+$/.test(key) && ['keep', 'remove'].includes(v));
}

export function tidyCleanup(value) {
  if (!value || !validCleanup(value)) return null;
  const entries = Object.entries(value.actors ?? {}).sort(([a], [b]) => a.localeCompare(b));
  return entries.length ? { mode: value.mode, actors: Object.fromEntries(entries) } : value.mode === 'keep' ? { mode: 'keep' } : null;
}

// Projects saved before the switch kept all dressing on maps with an added EXALT donor.
export function cleanupOf(doc) {
  if (!doc.exaltCleanup && doc.schemaVersion < 20 && Array.isArray(doc.missions)
      && doc.missions.some(m => ['CaptureAndHold', 'CovertOpsExtraction'].includes(m?.kind))) return { mode: 'keep' };
  return tidyCleanup(doc.exaltCleanup);
}

// The choices as a project is saved: one naming a copy the project no longer has (deleted; a copy's name,
// <actor>_copy<n>, is never given again) is dropped. One naming the map's own actor is kept, deleted or not: a
// record naming a piece the export lacks is kept and saved back too (document_state.js applyState), and the
// Build ignores a choice that names no actor it places (exalt_choices.py). `added`: the saved document's added
// records, those carried unread among them.
export function savedCleanup(value, added) {
  if (!value?.actors) return tidyCleanup(value);
  const held = new Set((added ?? []).map(r => r?.actor));
  const actors = Object.entries(value.actors).filter(([name]) => !/_copy\d+$/.test(name) || held.has(name));
  return tidyCleanup({ ...value, actors: Object.fromEntries(actors) });
}

export function withChoice(value, name, choice) {
  const actors = { ...value?.actors };
  if (choice === 'auto') delete actors[name];
  else actors[name] = choice;
  return tidyCleanup({ mode: value?.mode ?? 'game', actors });
}

// The classes whose actors take a choice of their own (exalt_choices.py PIECES and Emitter): the Build ignores a
// choice that names any other actor, and so does removedActors.
const PIECES = new Set(['XComLevelActor', 'XComOpacityFadeLevelActor', 'StaticMeshActor', 'XComDestructibleActor',
                        'XComFracLevelActor', 'XComDecoFracLevelActor', 'KAsset']);
const taggable = o => PIECES.has(o.actorClass) || o.actorClass === 'Emitter';
export const canTag = o => Boolean(o && (o.added || o.layer === 'base') && !o.landingActor && !o.landingRole
  && !o.environment && !o.cover && !o.ladder && !o.added?.generated && taggable(o));
export const isPod = o => o.actorClass === 'XComLevelActor' && o.tag?.toLowerCase() === 'fogpod';
export const vapour = o => o.actorClass === 'Emitter' && ['P_Alien_Vapor_Constant', 'P_Alien_Vapor_Constant_Unlit']
  .includes((o.template ?? o.system ?? '').split('.').at(-1));

// What Keep dressing protects with no choice of the actor's own: dressing removed by a tag the map saves. A level
// that removes by class (the gas station's own abduction pods, XComAlienPod_Abduction) still does under Keep
// dressing. The Build's twin is exalt_choices.py DRESSING, which says why.
const DRESSING = new Set(['fogpod', 'deleteme', 'ext_deleteme']);

export function cleanupTags(streams) {
  const names = (streams ?? []).map(s => s.toLowerCase());
  const out = new Set(['fogpod', names.some(s => s.includes('portent')) ? 'ext_deleteme' : 'deleteme']);
  if (names.includes('urb_gasstation_cnh')) out.add('xcomalienpod_abduction');
  return out;
}

// Decide each actor once. A pod's vapour inherits its choice unless the author picks the emitter itself.
export function removedActors(rows, value, tags, autoFor = null) {
  const pods = rows.filter(r => isPod(r) && r.location);
  const gone = new Set(), game = value?.mode !== 'keep';
  for (const row of rows) {
    let choice = row.actor === autoFor || !taggable(row) ? null : value?.actors?.[row.actor];
    if (!choice && vapour(row) && row.location) {
      let distance = 192, nearest = null;
      for (const pod of pods) {
        const d = Math.hypot(...pod.location.map((x, k) => x - row.location[k]));
        if (d < distance || (d === distance && (!nearest || pod.actor < nearest))) {
          distance = d; nearest = pod.actor;
        }
      }
      if (nearest) choice = value?.actors?.[nearest] ?? (game ? 'remove' : 'keep');
    }
    const tag = (row.tag ?? row.actorClass).toLowerCase();
    if (choice ? choice === 'remove' : tags.has(tag) && (game || !DRESSING.has(tag))) gone.add(row.actor);
  }
  return gone;
}
