// The parts of a map a clear takes (private/plans/done/modular-clear-plan.md, section 2): the rules the page shares for
// them, with no state of its own (clear_map.js makes the clear and its window; editor_state.js keeps the parts the
// project cleared), and the words of the window's rows that read only the export.
//
// A project's `cleared` (schema 9) is { part: { keepOutside?: true } } for the parts of CLEAR_PARTS it cleared, the
// marks the Build acts on (tools/bake/native_copy.py CLEAR_PARTS): its pieces and ground, its lights, its effects and
// sounds, its triggers and sight points, and (schema 13) Long War's patch levels, which the variant's records then
// stream none of (the compiler's dropPatches; a clear of the pieces drops them too, KB-23). `keepOutside` says that
// part's clear left what stands wholly outside the play area; a patch level goes whole, so its part never keeps it.
// `cleared: true` (schema 1 to 8) is the first four parts, `clearKeepsOutside` on each and the triggers left out with
// `clearKeepsTriggers`. The window's other rows, the spawn points and the landing zones, leave no mark: a clear deletes
// them by records, as a hand edit does.

import { plural } from './dom_words.js';

// the parts the project marks, in the order the Build and the window name them (the compiler's mission_edits.py
// CLEAR_PARTS and the server's projects.py, pinned in tests/twin_constants.json)
export const CLEAR_PARTS = ['pieces', 'lights', 'effects', 'triggers', 'patches'];
// the parts `cleared: true` of schema 1 to 8 meant, before Long War's patch levels were a part of their own
const LEGACY_PARTS = ['pieces', 'lights', 'effects', 'triggers'];
// the Clear map window's rows, in its order
export const WINDOW_PARTS = ['pieces', 'lights', 'effects', 'spawns', 'zones', 'triggers', 'patches'];
export const PART_LABELS = { pieces: 'Pieces and ground', lights: 'Lights', effects: 'Effects and sounds', spawns: 'Spawn points',
                             zones: 'Landing zones', triggers: 'Triggers and scripts', patches: "Long War's patch levels" };
// the parts whose clear can keep the scenery outside the play area
const OUTSIDE_PARTS = new Set(LEGACY_PARTS);

/** The parts a document or an edit state names as cleared, tidied: { part: {} | { keepOutside: true } } in
 *  CLEAR_PARTS' order, or null for none. Reads schema 9's record (a part it doesn't know, or one that isn't a record,
 *  is left out) and schema 1 to 8's `cleared: true` with its two ticks. */
export function clearedPartsOf(state) {
  const c = state?.cleared;
  let parts = null;
  if (c === true) {
    const keep = state.clearKeepsOutside === true;
    parts = Object.fromEntries(LEGACY_PARTS.filter(k => !(k === 'triggers' && state.clearKeepsTriggers === true))
      .map(k => [k, keep ? { keepOutside: true } : {}]));
  } else if (c && typeof c === 'object' && !Array.isArray(c)) {
    parts = Object.fromEntries(CLEAR_PARTS.filter(k => c[k] && typeof c[k] === 'object' && !Array.isArray(c[k]))
      .map(k => [k, c[k].keepOutside === true && OUTSIDE_PARTS.has(k) ? { keepOutside: true } : {}]));
  }
  return parts && Object.keys(parts).length ? parts : null;
}

/** Whether `parts` (clearedPartsOf's) has `part` cleared. */
export const partCleared = (parts, part) => Boolean(parts?.[part]);
/** Whether `part`'s clear kept the scenery outside the play area. */
export const keepsOutside = (parts, part) => parts?.[part]?.keepOutside === true;

/** The parts cleared after a clear of `asked` (window parts; those of CLEAR_PARTS are marked) over `before`
 *  (clearedPartsOf's), the clear keeping the outside or not: a part cleared twice keeps the outside only if both clears
 *  kept it (the first one took what stood out there). null for none. */
export function partsAfter(before, asked, keepOutside) {
  const out = { ...(before ?? {}) };
  for (const k of CLEAR_PARTS) {
    if (!asked.includes(k)) continue;
    out[k] = keepOutside && OUTSIDE_PARTS.has(k) && (!before?.[k] || before[k].keepOutside === true) ? { keepOutside: true } : {};
  }
  return clearedPartsOf({ cleared: out });
}

/** Whether the variant's records stream none of Long War's patch levels: the patch levels' part cleared, or the
 *  pieces' (a cleared map is built on: KB-23). */
export const patchesDropped = parts => partCleared(parts, 'patches') || partCleared(parts, 'pieces');

/** Long War's patch levels the map's missions stream (export 13's `streams` of kind `lwr`, named by a record of
 *  `missions`), in the records' order: the names, and how many hidden pieces of theirs stand in the map (the cover
 *  blocks and ladders that stand in for the map's own). */
export function patchLevels(data, missions = data?.missions) {
  const names = [...new Set((missions ?? []).flatMap(m => m?.streams ?? []))].filter(s => data?.streams?.[s]?.kind === 'lwr');
  const hidden = names.reduce((n, s) => n + (data.streams[s].objects ?? []).filter(o => o.hidden).length, 0);
  return { names, hidden };
}

// The map's triggers (F-159; export 39's triggerCounts): its touch and water volumes and its sight points, none of
// which the editor shows, and (export 51, the fixes batch plan C2) the voice lines its script plays at a moment of the
// battle, which the clear switches off. In words for the window, or '' for a map with none (an older export says
// nothing of them).
export const triggerCount = t => t ? t.volumes + t.sight + (t.talk || 0) : 0;
export function triggerWords(t) {
  if (!triggerCount(t)) return '';
  const touch = t.volumes - t.water;
  return [touch && plural(touch, 'touch trigger'), t.water && plural(t.water, 'water volume'), t.sight && plural(t.sight, 'sight point'),
          t.talk && plural(t.talk, 'voice line')]
    .filter(Boolean).join(', ').replace(/, ([^,]*)$/, ' and $1');
}
