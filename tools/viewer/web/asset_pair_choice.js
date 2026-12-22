// A file holding a wreck beside its model, in the Import window (asset_pairs.py, the asset library plan's D26; stage
// B3). The server's check says so (`check.pair`: the halves' top-level objects, their ids and names, each half's found
// rows; a reimport's: the whole half's preview over the model, the wreck half's over its wreck, the wreck's other
// users), and this module adds one row to the window's list: what the file holds and a choice, A model and its wreck or
// One model (an import), or This model and its wreck or This model alone (a reimport), the list above it showing what
// the choice imports. The choice is kept on the check (`pairAs`) and sent with Import or Reimport (`pairBody`).
// asset_import.js calls `pairRows` where it lists a check's rows and `pairBody` where it sends one; nothing else of
// the window is changed. What is pure here (the choice, the check shown, the body, the words) the node test
// asset_pair_choice_test.mjs holds.
import { foundRows } from './asset_words.js';
import { reimportRows } from './asset_exchange_words.js';

const CHOICES = {
  import: [['pair', 'A model and its wreck'], ['one', 'One model']],
  reimport: [['both', 'This model and its wreck'], ['one', 'This model alone']],
};
const list = names => names.slice(0, 4).join(', ') + (names.length > 4 ? '…' : '');
const grouped = n => Number(n ?? 0).toLocaleString('en-GB');

/** The choice made for a check that holds a pair ('pair' or 'one' for an import, 'both' or 'one' for a reimport), or
 *  null where it holds none. */
export function pairChoice(check) {
  const p = check?.ok !== false ? check?.pair : null;
  if (!p || p.refused) return null;
  return check.pairAs ?? p.default;
}

/** The check as the choice shows it: an import of the pair lists the whole half's rows, a reimport of both the whole
 *  half's preview; else the check itself. */
export function pairShown(check, kind) {
  const how = pairChoice(check);
  if (kind === 'import' && how === 'pair') return { ...check, found: check.pair.whole };
  if (kind === 'reimport' && how === 'both') return { ...check, ...check.pair.whole };
  return check;
}

/** What Import or Reimport sends besides its own fields: {as} for an import of a file holding a pair, {both,
 *  wreckRevision} for a reimport of both; {} for any other. */
export function pairBody(check, kind) {
  const how = pairChoice(check);
  if (!how) return {};
  if (kind === 'reimport') return how === 'both' ? { both: true, wreckRevision: check.pair.wreck.revision } : {};
  return { as: how };
}

/** The pair row's words for the choice made: what the file holds and what the choice makes of it. */
export function pairWords(check, kind) {
  const p = check.pair, how = pairChoice(check), objects = p.objects ?? { whole: [], wreck: [] };
  const holds = `The file holds a wreck beside its model: ${list(objects.wreck)} beside ${list(objects.whole)}.`;
  if (kind === 'reimport') {
    const w = p.wreck, others = w.users?.length ? ` It is the wreck of ${list(w.users)} too: they take the new one.` : '';
    return how === 'both'
      ? `${holds} This model is taken from ${list(objects.whole)}, and its wreck ${w.name ?? w.id} from ${list(objects.wreck)}: `
        + `${grouped(p.wreckPreview?.before?.triangles)} → ${grouped(p.wreckPreview?.after?.triangles)} triangles, its revision ${w.revision + 1}.${others}`
      : `${holds} This model alone is taken from the whole file, the wreck's objects drawn with it; its wreck ${w.name ?? w.id} stays as it is.`;
  }
  return how === 'pair'
    ? `${holds} Two models: ${p.names.whole} will break at 90 HP, leaving its wreck ${p.names.wreck} `
      + `(${grouped(p.wreck?.facts?.triangles)} triangles), standing where the file puts it.`
    : `${holds} One model of the whole file, the wreck's objects drawn with it.`;
}

/** List a check's rows as the choice shows them through the window's `paint(rows)`, then the pair row with its choice
 *  (none where the check holds no pair) appended to `into`. */
export function pairRows(check, kind, paint, into) {
  const rowsOf = kind === 'reimport' ? reimportRows : foundRows;
  paint(rowsOf(pairShown(check, kind)));
  const how = pairChoice(check);
  if (!how) return;
  const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };
  const seg = el('div', { className: 'seg bundlechoice pairchoice' }, ...CHOICES[kind].map(([value, label]) => {
    const b = el('button', { type: 'button', textContent: label, className: how === value ? 'on' : '' });
    b.dataset.pair = value;
    b.setAttribute('aria-pressed', String(how === value));
    b.onclick = () => {
      check.pairAs = value;
      pairRows(check, kind, paint, into);
      into.querySelector('.pairchoice .on')?.focus({ preventScroll: true });
    };
    return b;
  }));
  const words = el('span', { className: 'words' }, pairWords(check, kind), seg);
  const row = el('div', { className: 'importrow pairrow', role: 'listitem' }, el('span', { className: 'mark', textContent: '✓' }),
                 el('span', { className: 'what', textContent: 'Wreck' }), words);
  into.insertBefore(row, into.querySelector('details'));
}
