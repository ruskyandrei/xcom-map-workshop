// Packs use the server's kind/id keys. The keyboard's focused card is independent of the ticked set.
import { mb } from './asset_words.js';
import { plural, sentence } from './dom_words.js';

export const packKey = row => `${row.kind}/${row.id}`;
export const packable = row => Boolean(row && !row.deleted && row.state === 'ok');
export const packName = value => value.trim().replace(/\.zip$/i, '').trim();

/** Only matching, readable cards are offered. Selections from earlier searches stay in the pack. */
export function packSelection(selected, visible) {
  const shown = visible.filter(packable).map(packKey);
  const unticked = shown.filter(key => !selected.has(key));
  const hidden = selected.size - (shown.length - unticked.length);
  return { unticked, label: `${selected.size} selected · ${hidden ? `${hidden} hidden by filters` : 'Saved assets only'}` };
}

export function packSize(bytes) {
  if (bytes < 1024) return plural(bytes, 'byte');
  if (bytes < (1 << 20) / 10) return `${Math.round(bytes / 1024)} KB`;
  return mb(bytes);
}

/** Order the review by the user's picks, even when the file lists a wreck or a material first. */
export function packReview(preview) {
  const contents = new Map(preview.contents.map(r => [packKey(r), r]));
  const selected = new Set(preview.selected);
  const chosen = preview.selected.map(key => contents.get(key));
  const extra = preview.contents.filter(r => !selected.has(packKey(r)));
  const caption = row => {
    if (selected.has(packKey(row))) return `${sentence(row.kind)} · revision ${row.revision}`;
    const users = row.requiredBy.map(key => contents.get(key)?.name ?? key).join(', ');
    return `${row.kind === 'model' ? 'Wreck of' : 'Used by'} ${users}`;
  };
  const notes = ['Includes saved settings, asset files, retained sources, pictures and credits.'];
  if (preview.gameReferences) notes.push(`The recipient’s installation must supply ${plural(preview.gameReferences, 'referenced game asset')}.`);
  if (preview.bundleVersion === 2) notes.push('Multiple saved looks require an editor that supports bundle version 2.');
  return { chosen, extra, caption, note: notes.join(' '),
    total: `${plural(contents.size, 'asset')} · ${packSize(preview.zipBytes)} ZIP` };
}

/** Resolve the selection to this library's IDs after Keep both or reuse. A shared target gets one card. */
export function importedPack({ selected, imported }, keyOf) {
  const rows = imported.filter(r => r.kind !== 'prefab');
  const sources = new Map(rows.map(r => [`${r.kind}/${r.source}`, r]));
  return { first: selected.map(key => sources.get(key)).find(Boolean) ?? rows[0], keys: new Set(rows.map(keyOf)) };
}
