// What is pure about the asset view (asset_view.js; the asset library plan, section 9 and 6.2): where the model stands
// for the size and pivot being edited, the explicit pivot commands, the edit's changes to save, the flags and the
// collision modes in words, held by tests/asset_view_test.mjs. Everything is in the game's axes (x, y across, z up) and
// game units; a tile is 96 across, a storey 192 up.
//
// The record's mesh (asset_page.py) is the model at its saved size s0 with its saved pivot p0: each point is
// G · s0 − p0 · s0, G the file's point in game units at size one. At an edited size s and pivot p a point is
// G · s − p · s = (point + p0 · s0) · k − p · s with k = s / s0: the drawn mesh scaled by k about the stage's origin
// and moved by s · (p0 − p). The stage's origin is the pivot (a placement stands its pivot on its place); the size
// scales about it (D19).

export const SIZE_LOW = 0.01, SIZE_HIGH = 100;
export const ROLES = ['walking', 'cover', 'sight', 'floor', 'mouse'];
export const ROLE_WORDS = { walking: 'blocks walking', cover: 'gives cover', sight: 'blocks sight', floor: 'a floor to stand on', mouse: 'takes the mouse' };
export const MODE_WORDS = { hulls: 'Hulls', boxes: 'Boxes', given: 'In the file', own: 'My boxes', none: 'None' };
export const DENSITIES = [0.05, 0.1, 0.2, 0.4, 0.8];

/** The edit's numbers as the record has them (what the view starts from and compares with). */
export function editOf(record) {
  return { name: record.name, tags: [...(record.tags ?? [])], size: record.size ?? 1, pivot: [...(record.pivot ?? [0, 0, 0])],
           // (the user's own boxes where it keeps any, whatever the mode: asset_boxes.js edits them in mode own)
           collision: { mode: record.collision?.mode ?? 'hulls', ...(record.collision?.cell != null ? { cell: record.collision.cell } : {}),
                        ...(record.collision?.boxes?.length ? { boxes: structuredClone(record.collision.boxes) } : {}) },
           light: { density: record.light?.density ?? 0.2 },
           flags: record.flags ? { ...record.flags } : null,
           // (each slot's glow strength, the game's EmsValue for it: 1 where the record leaves it out; and the user's
           // material from pictures it is bound to, the page record's `binding`, where it is: null in an edit is Reset;
           // in the record's order, each with its source, the file's material it is, which a save names it by: two
           // slots may be named alike, KB-176)
           slots: (record.slots ?? []).map(s => ({ name: s.name, source: s.source ?? null, glow: s.glow ?? 1,
                                                  ...(s.binding ? { material: { ...s.binding } } : {}) })),
           // (how it breaks: the record's own, whole, or null for a model that stays whole: asset_breaking.js)
           breaks: record.breaks ? structuredClone(record.breaks) : null };
}
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
// (a record's fields in one order, so a break whose fields were set again in another order is the same break)
const canonical = v => (Array.isArray(v) ? v.map(canonical) : v && typeof v === 'object'
  ? Object.fromEntries(Object.keys(v).sort().map(k => [k, canonical(v[k])])) : v);
export const sameBreaks = (a, b) => same(canonical(a ?? null), canonical(b ?? null));
/** The fields the edit changed from the saved record ({} for none): what Save sends (asset_writes.py EDITABLE). */
export function changesOf(base, edit) {
  const out = {};
  for (const key of ['name', 'tags', 'size', 'pivot', 'collision', 'light']) if (!same(base[key], edit[key])) out[key] = edit[key];
  const flags = edit.flags && Object.keys(edit.flags).length ? edit.flags : null;
  if (!same(base.flags ?? null, flags)) out.flags = flags;
  const slots = (edit.slots ?? []).filter((s, i) => !same(s, base.slots?.[i]));
  if (slots.length) out.slots = slots;
  // (its break sent whole, null for one that now stays whole: asset_writes.merged_record)
  if (!sameBreaks(base.breaks, edit.breaks)) out.breaks = edit.breaks ?? null;
  return out;
}
/** A slot's glow strength from what was typed: a number kept in GLOW_LOW to GLOW_HIGH (the store's range), never
 *  rounded; null for no number. */
export const GLOW_LOW = 0, GLOW_HIGH = 16;
export function glowTyped(text) {
  const v = Number(String(text).trim());
  return String(text).trim() === '' || !Number.isFinite(v) ? null : Math.min(GLOW_HIGH, Math.max(GLOW_LOW, v));
}
/** The edit with the slot at place `k` (its index in the record's slots, never its name: KB-176) bound to the material
 *  `ref` ({asset, revision}), or back to the file's own (null). */
export const boundWith = (edit, k, ref) => ({ ...edit, slots: edit.slots.map((s, i) => (i === k ? { ...s, material: ref } : s)) });
/** The edit with the slot at place `k`'s glow strength `glow`. */
export const glowWith = (edit, k, glow) => ({ ...edit, slots: edit.slots.map((s, i) => (i === k ? { ...s, glow } : s)) });
export const dirtyOf = (base, edit) => Object.keys(changesOf(base, edit)).length > 0;

/** The drawn mesh's scale and move (game axes) for the edit: { k, move }. */
export function liveTransform(record, edit) {
  const s0 = record.size ?? 1, p0 = record.pivot ?? [0, 0, 0];
  return { k: edit.size / s0, move: [0, 1, 2].map(i => edit.size * (p0[i] - edit.pivot[i])) };
}
/** The model's box (x0, y0, z0, x1, y1, z1) as the edit stands it on the stage. */
export function liveBox(record, edit) {
  const b = record.facts.box, { k, move } = liveTransform(record, edit);
  return [0, 1, 2, 3, 4, 5].map(i => b[i] * k + move[i % 3]);
}
/** The model's box at size one about the file's origin (pivot 0): what the pivot commands measure. */
export function fileBox(record) {
  const b = record.facts.box, s0 = record.size ?? 1, p0 = record.pivot ?? [0, 0, 0];
  return [0, 1, 2, 3, 4, 5].map(i => b[i] / s0 + p0[i % 3]);
}
/** The pivot after an explicit command (the plan's 6.2): 'ground' its lowest point on the ground, 'corner' the box's
 *  low corner (a tile's corner when placed on one), 'centre' the middle of its foot, 'edge' the middle of its front
 *  edge, 'origin' the file's own origin. Exact values: a command is no drag, and nothing is rounded. */
export function pivotCommand(record, edit, which) {
  const f = fileBox(record), p = [...edit.pivot];
  const r = v => Math.round(v * 1e3) / 1e3;
  if (which === 'origin') return [0, 0, 0];
  if (which === 'ground') return [p[0], p[1], r(f[2])];
  if (which === 'corner') return [r(f[0]), r(f[1]), p[2]];
  if (which === 'centre') return [r((f[0] + f[3]) / 2), r((f[1] + f[4]) / 2), p[2]];
  if (which === 'edge') return [r((f[0] + f[3]) / 2), r(f[1]), p[2]];
  return p;
}
/** The pivot after the model was moved on its pivot by `move` (game units, the gizmo's): the pivot goes the other way,
 *  at the model's size. */
export const pivotMoved = (edit, move) => edit.pivot.map((v, i) => Math.round((v - move[i] / edit.size) * 1e4) / 1e4);
/** The size after a handle's drag made a length of `from` units `to`: the factor's, kept from 0.01 to 100. */
export function sizeDragged(size, from, to) {
  const next = size * (to / from);
  return Math.min(SIZE_HIGH, Math.max(SIZE_LOW, Math.round(next * 1e5) / 1e5));
}
/** The size in words: tiles across and storeys up at the edit's size, and its factor of the file's. */
export function sizeLine(record, edit) {
  const b = liveBox(record, edit), f = v => (Math.round(v * 10) / 10).toString();
  return `${f((b[3] - b[0]) / 96)} × ${f((b[4] - b[1]) / 96)} tiles, ${f((b[5] - b[2]) / 192)} storeys`;
}
export const factorLine = size => (size === 1 ? 'at the file\'s own size' : `${Math.round(size * 1000) / 1000} × the file's size`);
/** The pivot in words: where it is in the model's box. */
export function pivotLine(record, edit) {
  const f = fileBox(record), p = edit.pivot, near = (a, b) => Math.abs(a - b) < 0.5;
  const ground = near(p[2], f[2]) ? 'on its lowest point' : p[2] < f[2] ? 'under it' : 'above its lowest point';
  const across = near(p[0], f[0]) && near(p[1], f[1]) ? 'its box\'s corner' : near(p[0], (f[0] + f[3]) / 2) && near(p[1], (f[1] + f[4]) / 2) ? 'the middle of its foot'
    : near(p[0], (f[0] + f[3]) / 2) && near(p[1], f[1]) ? 'the middle of its front edge' : p.every(v => near(v, 0)) ? 'the file\'s origin' : 'a point of its own';
  return `At ${across}, ${ground}`;
}

/** The roles a placement takes before the asset's own flags (piece_flags.model_roles): a structure's, or scenery's
 *  where its collision mode is none, with `defaults.wreck` over a structure's where it breaks into a wreck (F-776).
 *  `defaults` {structure, scenery, wreck} the server's. */
function baseRoles(defaults, edit) {
  if (edit.collision.mode === 'none') return { ...defaults?.scenery };
  const wreck = edit.breaks?.wreck && typeof edit.breaks.wreck === 'object';
  return { ...defaults?.structure, ...(wreck ? defaults?.wreck : {}) };
}
/** The roles a placement takes from the asset (piece_flags.model_roles): baseRoles, the asset's own flags over them. */
export function rolesOf(defaults, edit) {
  const out = baseRoles(defaults, edit);
  for (const [k, v] of Object.entries(edit.flags ?? {})) if (k in out) out[k] = Boolean(v);
  return out;
}
/** The flags after a role is set: the asset's own where it differs from the default, none where it does not. */
export function flagsWith(defaults, edit, role, on) {
  const base = baseRoles(defaults, edit);
  const flags = { ...(edit.flags ?? {}) };
  if (Boolean(base?.[role]) === on) delete flags[role]; else flags[role] = on;
  return Object.keys(flags).length ? flags : null;
}
/** The roles in a short line ("blocks walking and sight, gives cover · no floor"). */
export function rolesLine(roles) {
  const blocks = ['walking', 'sight'].filter(k => roles[k]);
  return [blocks.length ? `blocks ${blocks.join(' and ')}` : 'blocks nothing', roles.cover ? 'gives cover' : 'no cover', roles.floor ? 'a floor' : 'no floor']
    .join(' · ');
}
/** The roles in a fold's one line ("blocks · cover · no floor"). */
export function rolesShort(roles) {
  return [roles.walking || roles.sight ? 'blocks' : 'open', roles.cover ? 'cover' : 'no cover', roles.floor ? 'floor' : 'no floor'].join(' · ');
}
/** The collision in a fold's one line ("Boxes of 24 · 13 solids"). */
export function collisionShort(mode, solids, cell = null) {
  const n = solids?.length ?? 0;
  if (mode === 'own') return `My boxes · ${n} ${n === 1 ? 'box' : 'boxes'}`;
  return mode === 'none' ? 'None' : `${MODE_WORDS[mode] ?? mode}${mode === 'boxes' && cell ? ` of ${cell}` : ''} · ${n} ${n === 1 ? 'solid' : 'solids'}`;
}
/** What each mode makes, for its button's tip. */
export const MODE_TIPS = { given: 'The shapes the file gives for it (UCX_ convex and UBX_ box helpers, exported from Blender)',
                           boxes: 'Boxes filled in a grid of cells round its drawing: the game\'s tiles and cover read them closely',
                           hulls: 'A convex hull round each of its parts',
                           own: 'Boxes of your own: add them, move, turn and size them in the Collision view (Shift+O)',
                           none: 'No collision: units walk through it, and it gives no cover' };
/** The tile and cover forecast in a few lines ({ text, warn }), from the server's tiles.json (model_tiles.of_asset):
 *  the tiles it fills whole and in part, the sides of the tiles round it that get high and low cover from it, the
 *  floor it makes, and the tiles beside a filled one that get none because its side ends too far into its tile. */
export function tileLines(f) {
  if (!f) return [];
  if (f.none) return [{ text: 'Tiles and cover: none. Soldiers walk and see through it.' }];
  const c = f.counts, n = (k, one, many = `${one}s`) => `${k} ${k === 1 ? one : many}`;
  const lines = [{ text: `Tiles: it fills ${n(c.filled, 'tile')}${c.partly ? `, and ${c.partly} in part` : ''}.` }];
  lines.push({ text: c.covered ? `Cover: ${n(c.covered, 'tile')} round it ${c.covered === 1 ? 'gets' : 'get'} cover from it, ${n(c.high, 'side')} high and ${n(c.low, 'side')} low.`
                               : 'Cover: no tile round it gets cover from it.' });
  if (c.floors) lines.push({ text: `Floor: ${n(c.floors, 'tile')} on it to stand on.` });
  if (c.gaps) {
    lines.push({ warn: true, text: `${n(c.gaps, 'tile')} beside a filled one ${c.gaps === 1 ? 'gets' : 'get'} no cover from it: its side ends too far into `
                 + `the filled tile. Pivot's Box corner puts its sides on tile lines.` });
  }
  return lines;
}
/** The collision line: what the mode makes, with the solids drawn. */
export function collisionLine(mode, solids, cell = null) {
  if (mode === 'none') return 'None: units walk through it, and it gives no cover';
  const n = solids?.length ?? 0;
  const what = { hulls: 'a hull round each of its parts', boxes: `boxes filled in cells of ${cell ?? 24} units`,
                 given: 'the shapes its file gives (UCX_, UBX_)', own: 'boxes of your own' }[mode] ?? MODE_WORDS[mode] ?? mode;
  return `${n} ${n === 1 ? 'solid' : 'solids'}: ${what}`;
}

/** Which light charts the Build lays a model's lightmap on, and why (the page's light layout record, model_light.py:
 *  `charts`, `chartsWhy`): the Light section's line and the light chip's tip (stage C1). */
export const CHART_WORDS = { second: 'its file\'s own second texture coordinates', first: 'laid out by the Build from its texture\'s islands',
                             split: 'laid out by the Build, split into pieces facing one way' };
// (why its own were passed over, or, kept, why they may light unevenly)
const chartsWhy = (method, why) => ({ passed: method !== 'second' ? why.find(w => w.method === 'second') : null,
                                      thin: method === 'second' ? why.find(w => w.code === 'light-charts-thin') : null });
/** The Light section's line of the light charts: which, and in a word why (chartsTip says it whole). */
export function chartsLine(method, why = []) {
  if (!method) return '';
  const { passed, thin } = chartsWhy(method, why);
  const own = method === 'second' ? 'the file\'s own' : method === 'split' ? 'the Build\'s, split' : 'the Build\'s';
  return `Light charts: ${own}${passed ? ' (its own passed over)' : thin ? ' (they may light unevenly)' : ''}`;
}
/** The light charts in full, for the line's tip and the light chip's: which, and why. */
export function chartsTip(method, why = []) {
  if (!method) return '';
  const { passed, thin } = chartsWhy(method, why);
  const reason = passed ? `, since ${passed.words}` : thin ? `; ${thin.words}` : '';
  return `Light charts: ${CHART_WORDS[method] ?? method}${reason}`;
}
