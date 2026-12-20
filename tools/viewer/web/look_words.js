// The words of saved looks (the asset library plan, 12.4; mock 8A; stage M6): worked out without the page so the node
// tests read them (tests/look_words_test.mjs). What a look keeps is the server's rule (tools/viewer/saved_looks.py: the
// page keeps none of it); here are its card's lines, the Save as look window's rows, the line on its materials, the
// name a new look is offered, the hint after a look is given, the cards the picker's Looks side and the Assets side
// show of them, and whether a wall shows a look as saved (In this map: the listing's `left`, the fields each wall keeps
// of its own, set aside, the rest compared).
import { plural, short } from './dom_words.js';

/** A look's card lines (a row of GET /assets/looks.json): its base look, and its materials and setting. */
export function lookLines(row) {
  if (row.state === 'newer') return ['Look · saved by a newer editor', 'Listed, never written over: open it with that editor'];
  if (row.state !== 'ok') return ['Look · can\'t be read', row.error ?? 'its record'];
  const mats = row.materials ?? [], missing = mats.filter(m => m.state === 'missing').length;
  return [`Look · on ${row.base?.name ?? 'a wall look'}`,
          `${plural(mats.length, 'material')}${missing ? ` (${missing} not in your library)` : ''}${row.setting ? ` · ${row.setting}` : ''}`];
}

/** The Save as look window's rows: [{ mark: 'keep' | 'leave', text }], what it keeps then what it leaves. */
export const keepRows = (keeps = [], leaves = []) => [...keeps.map(text => ({ mark: 'keep', text })),
                                                      ...leaves.map(text => ({ mark: 'leave', text: `Not kept: ${text}` }))];

/** The line on what a look names by reference ({zone, game} | {zone, asset, name, state} rows): '' for none. */
export function referenceWords(materials = []) {
  const mine = materials.filter(m => m.asset);
  if (!mine.length) return materials.length ? 'Its game materials go by name: a wall given it brings them as a material change does.' : '';
  const names = [...new Set(mine.map(m => m.name ?? m.asset))];
  return `It names ${names.join(', ')} by reference: exported, the look takes ${names.length > 1 ? 'those materials' : 'the material'} with it.`;
}

/** The name a look saved from a wall is offered: its first face's surface's material on its base look, or the base. */
export function suggestedName(draft) {
  const first = (draft?.materials ?? []).find(m => m.zone === 'A.surface') ?? (draft?.materials ?? [])[0];
  const base = draft?.base?.name ?? 'Wall';
  if (!first) return `${base} look`;
  const what = first.game ? short(first.game).replace(/_/g, ' ') : first.name ?? first.asset;
  return `${what} on ${base}`.slice(0, 120);
}

/** The hint after a look is given to walls (`count`) with what did not fit (`notes`: [{code, words}]). */
export function appliedWords(name, count, notes = []) {
  const said = [...new Set(notes.map(n => n.words))];
  return `${name}${said.length ? `: ${said.join('; ')}` : ''}`;
}

const canonical = v => (Array.isArray(v) ? `[${v.map(canonical).join(',')}]`
  : v && typeof v === 'object' ? `{${Object.keys(v).sort().map(k => `${JSON.stringify(k)}:${canonical(v[k])}`).join(',')}}`
    : JSON.stringify(v));
/** Whether two records of plain data are the same, whatever their keys' order. */
export const sameData = (a, b) => canonical(a) === canonical(b);
/** Whether a made wall's free numbers show a look's choices as saved: every field but those each wall keeps (`left`, the
 *  listing's) the look's, and no other. */
export function showsLook(numbers, left, choices) {
  if (!numbers || !choices) return false;
  const keep = new Set(left ?? []);
  // Older looks could include the source wall's cap. Ignore wall-specific fields on both sides.
  const finish = record => Object.fromEntries(Object.entries(record).filter(([k]) => !keep.has(k)));
  return sameData(finish(numbers), finish(choices));
}

/** The picker's Looks side's chips (as the Materials side's: All, Game, Mine). */
export const LOOK_CHIPS = [['all', 'All'], ['game', 'Game'], ['mine', 'Mine']];
/** What Mine shows while the library holds no saved look. */
export const MINE_LOOKS_EMPTY = 'None of your looks yet: pick a made wall, then Save as look… in its Wall section. The game\'s are under Game.';
/** The saved looks that show for the find box's `words` (lowercase) and the setting: their name, tags, base and setting. */
export function shownLooks(rows, words = [], setting = '') {
  return (rows ?? []).filter(r => r.state === 'ok' && (!setting || (r.setting ?? r.base?.setting ?? '') === setting)
    && words.every(w => [r.name, r.id, ...(r.tags ?? []), r.base?.name, r.setting].filter(Boolean).join(' ').toLowerCase().includes(w)));
}
/** A saved look's card's tooltip in the picker. */
export const savedTitle = row => [`${row.name} (yours: ${row.id}, revision ${row.revision})`, ...(row.keeps ?? []),
  'Click to give the whole wall this look: both faces, the trims, the body and the mapping; Ctrl+Z puts the old one back'].join('\n');
