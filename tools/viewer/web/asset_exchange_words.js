// The words of passing the user's assets on (the asset library plan, 4.2 and 5), worked out without the page so the
// node tests read them (tests/asset_exchange_words_test.mjs): a reimport's preview as the Import window's rows (what the
// new file changes: its size, where it stands about its pivot, its triangles, its slots kept, renamed, added and gone,
// its collision and what a placement adds), a bundle's check as rows (each model and its prefab: new, the same as one of
// the library's, the same as one under another id, or in conflict with one of the library's, with the choices and what a
// replace changes), a refused bundle, and what an export holds.
import { plural } from './dom_words.js';
import { sizeWords } from './made_models.js';
import { mb } from './asset_words.js';
import { packSize } from './asset_pack_rules.js';

const grouped = n => Number(n).toLocaleString('en-GB');
const quoted = names => names.map(n => `“${n}”`).join(', ');
const OVERRIDE_WORDS = { glow: 'glow strength', material: 'bound material' };
const overrides = keys => keys.map(k => OVERRIDE_WORDS[k] ?? k).join(' and ');

/** The rows of a reimport's preview (asset_reimport.preview_of): [{ mark, what, words }]. */
export function reimportRows(p) {
  if (!p) return [];
  const rows = [], notes = p.notes ?? [], has = code => notes.find(n => n.code === code);
  const b = p.before, a = p.after;
  const sizeSame = JSON.stringify(b.box) === JSON.stringify(a.box);
  rows.push({ mark: has('larger') ? 'warn' : 'ok', what: 'Size',
              words: sizeSame ? `${sizeWords(a.box)}, as before` : `${sizeWords(b.box)} → ${sizeWords(a.box)}${has('larger') ? `: ${has('larger').words}` : ''}` });
  rows.push({ mark: has('moved') ? 'warn' : 'ok', what: 'Pivot',
              words: has('moved') ? cap(has('moved').words) : 'It stands on its pivot as it did: its size, pivot and placements are kept' });
  rows.push({ mark: 'ok', what: 'Triangles', words: b.triangles === a.triangles ? `${grouped(a.triangles)}, as before`
    : `${grouped(b.triangles)} → ${grouped(a.triangles)}` });
  const slots = p.slots ?? [];
  const kept = slots.filter(s => s.state === 'kept'), renamed = slots.filter(s => s.state === 'renamed');
  const added = slots.filter(s => s.state === 'added'), gone = slots.filter(s => s.state === 'removed');
  const parts = [];
  if (kept.length) parts.push(`${quoted(kept.map(s => s.name))} kept${kept.some(s => s.kept?.length) ? ` with ${overrides([...new Set(kept.flatMap(s => s.kept))])}` : ''}`);
  for (const s of renamed) parts.push(`“${s.was}” is “${s.name}” now (matched by its place in the file)${s.kept?.length ? `, with its ${overrides(s.kept)}` : ''}`);
  if (added.length) parts.push(`${quoted(added.map(s => s.name))} added`);
  for (const s of gone) parts.push(`“${s.name}” gone${s.lost?.length ? `, and its ${overrides(s.lost)} with it` : ''}`);
  rows.push({ mark: gone.some(s => s.lost?.length) ? 'warn' : renamed.length || gone.length ? 'warn' : 'ok', what: 'Materials',
              words: `${plural(slots.length - gone.length, 'slot')}: ${parts.join('; ') || 'none'}` });
  const c = p.collision ?? {}, h = p.helpers ?? {};
  const helpers = has('helpers-gone') ?? has('helpers-new');
  rows.push({ mark: has('helpers-gone') ? 'warn' : 'ok', what: 'Collision',
              words: `${COLLISION[c.mode] ?? c.mode}${c.mode === 'boxes' ? ` of ${c.cell ?? 24}` : ''}, kept${helpers ? `; ${helpers.words}`
                : h.after != null && h.after !== h.before ? `; the file's helpers ${h.before ?? 0} → ${h.after}` : ''}` });
  if (p.weight) {
    rows.push({ mark: 'ok', what: 'Weight', words: `A placement: ${mb(p.weight.before.disk)} → ${mb(p.weight.after.disk)} on disk, `
      + `about ${mb(p.weight.before.memory)} → ${mb(p.weight.after.memory)} in game` });
  }
  const others = notes.filter(n => !['larger', 'moved', 'helpers-gone', 'helpers-new', 'slot-gone'].includes(n.code));
  rows.push({ mark: others.some(n => n.warn) ? 'warn' : 'none', what: 'Notes', words: others.length ? others.map(n => n.words).join('; ')
    : p.same ? 'The new file makes the same model: only where it came from changes' : 'Nothing else changes' });
  return rows;
}
const COLLISION = { hulls: 'Hulls', boxes: 'Boxes', given: 'The file\'s own', none: 'None' };
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);

/** The note under a reimport's rows. */
export function reimportNote(p) {
  if (!p) return '';
  return `Reimport saves it as revision ${p.revision + 1}, keeping revision ${p.revision}. Its placements follow it: a Build made before is stale.`;
}

/** A bundle plan's judged assets (asset_exchange.plan): its models, its materials from pictures, its saved look
 *  (stage M6) and its prefab, each a row that a conflict's choice and the import's `seen` name by key. */
export function judgedRows(plan) {
  return [...(plan?.models ?? []), ...(plan?.materials ?? []), ...(plan?.looks ?? []), ...(plan?.prefab ? [plan.prefab] : [])];
}

/** What the Import window reviewed, including dependencies left to this library (asset_exchange.seen_of). */
export function seenOf(plan) {
  const seen = Object.fromEntries(judgedRows(plan).map(r => [r.key, { state: r.state, revision: r.here?.revision ?? null,
    digest: r.here?.digest ?? null, reuse: r.reuse ?? null }]));
  if (plan.dependencies) seen.dependencies = plan.dependencies;
  return seen;
}

/** A bundle check's rows (asset_exchange.plan): [{ key, mark, what, words, choices?, keepAs?, uses? }], one an asset. */
export function bundleRows(check) {
  if (!check?.ok) return [];
  const plan = check.plan, rows = [];
  if (plan.selected) return packRows(plan);
  for (const m of plan.materials ?? []) {
    const row = { key: m.key, kind: 'material', what: m.name, mark: 'ok' };
    const size = `${plural(m.pictures?.length ?? 0, 'picture')}, ${mb(m.bytes)}`;
    if (m.state === 'add') row.words = `A new material from pictures (${m.id}): ${size}`;
    else if (m.state === 'same') row.words = `Your library has this very material (${m.id}, revision ${m.here.revision}): nothing is written`;
    else if (m.state === 'reuse') row.words = `Your library has this very material as ${m.reuse}: it is used, nothing is written`;
    else {
      row.mark = 'warn';
      row.words = m.here?.state === 'ok'
        ? `Your library has another material ${m.id} (“${m.here.name}”, revision ${m.here.revision}). Keep both (this one as ${m.keepAs}), or replace yours`
        : `Your library has a material ${m.id} it can't write over (${m.here?.state === 'newer' ? 'saved by a newer editor' : 'it can\'t be read'}): this one comes in as ${m.keepAs}`;
      row.choices = m.choices; row.keepAs = m.keepAs; row.uses = m.uses;
    }
    if (m.licence || m.credits) row.credits = [m.licence && `Licence: ${m.licence}`, m.credits && `Credits: ${m.credits}`].filter(Boolean).join(' · ');
    rows.push(row);
  }
  for (const m of plan.models) {
    const size = m.facts ? `${sizeWords(m.facts.box)}, ${grouped(m.triangles)} triangles` : `${grouped(m.triangles)} triangles`;
    const row = { key: m.key, kind: 'model', what: m.name, mark: 'ok' };
    if (m.state === 'add') row.words = `A new model (${m.id}): ${size}, ${mb(m.bytes)}`;
    else if (m.state === 'same') row.words = `Your library has this very model (${m.id}, revision ${m.here.revision}): nothing is written`;
    else if (m.state === 'reuse') row.words = `Your library has this very model as ${m.reuse}: it is used, nothing is written`;
    else {
      row.mark = 'warn';
      row.words = m.here?.state === 'ok'
        ? `Your library has another model ${m.id} (“${m.here.name}”, revision ${m.here.revision}). Keep both (this one as ${m.keepAs}), or replace yours`
        : `Your library has a model ${m.id} it can't write over (${m.here?.state === 'newer' ? 'saved by a newer editor' : 'it can\'t be read'}): this one comes in as ${m.keepAs}`;
      row.choices = m.choices; row.keepAs = m.keepAs; row.uses = m.uses;
    }
    if (m.licence || m.credits) row.credits = [m.licence && `Licence: ${m.licence}`, m.credits && `Credits: ${m.credits}`].filter(Boolean).join(' · ');
    rows.push(row);
  }
  // (a saved look, stage M6: its materials above it, the game's by name)
  for (const m of plan.looks ?? []) {
    const row = { key: m.key, kind: 'look', what: `Look “${m.name}”`, mark: 'ok' };
    if (m.state === 'add') row.words = `A new look (${m.id})${m.setting ? `, ${m.setting}` : ''}: one card under Yours in a wall's look picker`;
    else if (m.state === 'same') row.words = `Your library has this very look (${m.id}, revision ${m.here.revision}): nothing is written`;
    else if (m.state === 'reuse') row.words = `Your library has this very look as ${m.reuse}: nothing is written`;
    else {
      row.mark = 'warn';
      row.words = m.here?.state === 'ok'
        ? `Your library has another look ${m.id} (“${m.here.name}”, revision ${m.here.revision}). Keep both (this one as ${m.keepAs}), or replace yours: walls given yours keep theirs`
        : `Your library has a look ${m.id} it can't write over (${m.here?.state === 'newer' ? 'saved by a newer editor' : 'it can\'t be read'}): this one comes in as ${m.keepAs}`;
      row.choices = m.choices; row.keepAs = m.keepAs;
    }
    if (m.licence || m.credits) row.credits = [m.licence && `Licence: ${m.licence}`, m.credits && `Credits: ${m.credits}`].filter(Boolean).join(' · ');
    rows.push(row);
  }
  const p = plan.prefab;
  if (p) {
    const row = { key: p.key, kind: 'prefab', what: `Prefab “${p.name}”`, mark: 'ok' };
    if (p.state === 'add') row.words = `A new prefab of ${plural(p.pieces, 'piece')}, placing ${plural(p.uses.length, 'model')}`;
    else if (p.state === 'same') row.words = `Your library has this very prefab (revision ${p.here.revision}): nothing is written`;
    else {
      row.mark = 'warn';
      row.words = `Your library has this prefab as “${p.here.name}” (revision ${p.here.revision}), changed. Keep both (this one with “(imported)” after its name), or replace yours`;
      row.choices = p.choices;
    }
    rows.push(row);
  }
  for (const m of plan.missing ?? []) rows.push({ key: `missing/${m.kind}/${m.id}`, kind: 'missing', what: `Not in it: ${m.id}`, mark: 'warn', words: cap(m.words) });
  return rows;
}

// Pack dependencies can sit many rows away from their parents. Show the links in the review, with conflicts first.
function packRows(plan) {
  const assets = judgedRows(plan), names = new Map(assets.map(r => [r.key, r.name]));
  const groups = ['Conflicts', 'New assets', 'Already in your library'];
  return assets.map(m => {
    const group = m.state === 'conflict' ? 0 : m.state === 'add' ? 1 : 2;
    const owners = (m.requiredBy ?? []).map(key => names.get(key)).join(', ');
    const row = { key: m.key, kind: m.kind, what: m.name, group, heading: groups[group], mark: group === 0 ? 'warn' : 'ok',
      words: cap(m.kind) + ' · ' + m.id };
    if (m.bytes) row.words += ' · ' + packSize(m.bytes);
    if (m.state === 'conflict') {
      row.words += m.here?.state === 'ok' ? ` · Yours is “${m.here.name}” (revision ${m.here.revision})` : ' · Yours cannot be replaced';
      row.choices = m.choices;
      row.uses = m.uses;
      row.keepAs = m.keepAs;
      row.keepNote = `Keep yours and import as ${m.keepAs}.${owners ? ' Used by ' + owners + '.' : ''}`;
    } else if (m.state === 'reuse') row.words += ' · Reuse ' + m.reuse;
    else if (m.state === 'same') row.words += ' · Same content';
    else if (owners) row.words += (m.kind === 'model' ? ' · Wreck of ' : ' · Used by ') + owners;
    row.credits = [m.licence, m.credits].filter(Boolean).join(' · ');
    return row;
  }).sort((a, b) => a.group - b.group);
}

function packCounts(rows, choices) {
  let added = 0, replaced = 0, reused = 0;
  for (const r of rows) {
    if (r.action === 'replaced' || (r.state === 'conflict' && choices?.[r.key] === 'replace')) replaced++;
    else if (['same', 'reuse'].includes(r.action ?? r.state)) reused++;
    else added++;
  }
  return [added && added + ' new', replaced && replaced + ' replaced', reused && reused + ' reused'].filter(Boolean).join(' · ');
}

/** What a replace changes beyond the bundle. Count pieces for a material (zones, model slots and wreck slots),
 *  placements for a model, in what is open (`here`) and in saved work (the server's `uses`). */
export function replaceWords(row, here = 0) {
  const u = row.uses ?? { prefabs: [], projects: [] };
  const parts = [], material = row.kind === 'material', unit = material ? 'piece' : 'placement';
  if (here) parts.push(`${plural(here, unit)} in what is open`);
  for (const p of u.prefabs) parts.push(`the prefab “${p.name}” (${plural(p.placements, unit)})`);
  for (const p of u.projects) parts.push(`the project “${p.name}” (${plural(p.placements, unit)})`);
  if (material) {
    const affected = parts.length ? `Replacing it changes ${parts.join(', ')}. Rebuild affected maps to see the new material.`
      : 'No affected pieces found in open or saved work.';
    return u.models ? affected : `${parts.length ? affected + ' ' : ''}The open document's model slots could not be checked.`;
  }
  return parts.length ? `Replacing it changes ${parts.join(', ')}: they take the new model, and Builds made before are stale.`
    : 'Nothing open or saved places it: replacing it changes no map or prefab.';
}

/** The note under a bundle's rows: what Import writes, in one sentence. */
export function bundleNote(check, choices = {}) {
  if (!check?.ok) return '';
  const rows = judgedRows(check.plan);
  if (check.plan.selected) return packCounts(rows, choices);
  const writes = rows.filter(r => r.state === 'add' || r.state === 'conflict').length;
  if (!writes) return 'Your library holds all of it already: Import writes nothing.';
  const replaced = rows.filter(r => r.state === 'conflict' && choices[r.key] === 'replace').length;
  return `Import writes ${plural(writes, 'asset')}${replaced ? ` (${replaced} replacing yours, the one before kept)` : ''}, all together or none.`;
}

/** The words of a bundle's refusal: { reason, remedy }. */
export function bundleRefusal(refused) {
  const r = refused ?? {};
  return { reason: String(r.message ?? 'This bundle can\'t be imported.'), remedy: r.remedy ?? 'Export it again from the editor it came from.' };
}

/** What an export holds (asset_exchange's export summary), in one line, and what a prefab's export without its
 *  models leaves out. */
export function exportWords(summary) {
  if (!summary) return '';
  const models = summary.contents.filter(c => c.kind === 'model');
  const materials = summary.contents.filter(c => c.kind === 'material');
  const left = summary.missing ?? [];
  // (a saved look's, stage M6: the look, then the materials from pictures it names)
  const look = summary.contents.find(c => c.kind === 'look');
  if (look) {
    return `${summary.file}: the look “${look.name}”${materials.length ? ` with ${plural(materials.length, 'material')} from pictures (${materials.map(m => m.name).join(', ')})` : ''}`
      + `, ${mb(summary.zipBytes ?? summary.bytes)}${left.length ? `; left out: ${left.map(m => m.id).join(', ')}` : ''}`;
  }
  return `${summary.file}: ${models.length ? `${plural(models.length, 'model')} (${models.map(m => m.name).join(', ')})` : materials.length ? '' : 'no model'}`
    + `${materials.length ? `${models.length ? ', ' : ''}${plural(materials.length, 'material')} from pictures (${materials.map(m => m.name).join(', ')})` : ''}`
    + `${summary.contents.some(c => c.kind === 'prefab') ? ' and the prefab' : ''}, ${mb(summary.zipBytes ?? summary.bytes)}`
    + (left.length ? `; left out: ${left.map(m => m.id).join(', ')}` : '');
}
/** Offer a bundle even when a prefab only uses a picture material or one of its dependencies is missing. */
export function prefabExportChoice({contents, missing = [], zipBytes}) {
  const count = kind => contents.filter(c => c.kind === kind).length;
  const models = count('model'), materials = count('material');
  if (!models && !materials && !missing.length) return null;
  const list = [models && plural(models, 'model'), materials && plural(materials, 'material')].filter(Boolean).join(' and ');
  const left = missing.length ? ` Missing from this library: ${missing.map(m => m.id).join(', ')}.` : '';
  const usesModels = models || missing.some(m => m.kind === 'model');
  const usesMaterials = materials || missing.some(m => m.kind === 'material');
  const needed = usesMaterials && usesModels ? 'models and materials' : usesMaterials ? 'materials' : 'models';
  return {
    label: list ? `Include assets (${mb(zipBytes ?? 0)})` : 'Save as a ZIP',
    included: (list ? `The ZIP includes the prefab and ${list}.` : 'Only the prefab is available.') + left,
    excluded: (!usesMaterials && !missing.length ? referencesWords(models)
      : `The JSON names assets by ID. The recipient needs the ${needed} in their library.`) + left,
  };
}

/** What a prefab's export without its models leaves out, said before it is chosen. */
export function referencesWords(n) {
  return n === 1 ? 'Without it the file names its model by id only: whoever imports it needs that model in their own library, or sees a missing box.'
    : `Without them the file names its ${n} models by id only: whoever imports it needs those models in their own library, or sees missing boxes.`;
}

/** A bundle's import in one hint line, from the server's answer (asset_exchange.import_bundle). */
export function importedWords(answer) {
  const rows = answer?.imported ?? [];
  if (answer?.selected) return 'Asset pack · ' + packCounts(rows);
  const made = rows.filter(r => ['add', 'kept both', 'replaced'].includes(r.action));
  const words = made.map(r => (r.kind === 'prefab' ? `the prefab “${r.name}”` : `${r.kind === 'look' ? 'the look ' : ''}${r.id}${r.action === 'kept both' ? ' (beside yours)' : ''}`));
  const same = rows.filter(r => ['same', 'reuse'].includes(r.action)).length;
  const missing = answer?.missing?.length ?? 0;
  return (made.length ? `Imported ${words.join(', ')}` : 'Nothing to import: your library has all of it')
    + (same && made.length ? `; ${plural(same, 'asset')} your library had already` : '')
    + (missing ? `; ${plural(missing, 'asset')} it names is not in it` : '');
}
