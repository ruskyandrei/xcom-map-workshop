// The look picker's Materials side (the asset library plan, 10.3; its mock 6A): what is pure
// about it. The list is the server's (POST /materials/offer.json, tools/viewer/material_offer.py): every game material
// judged by the fitness rule for the kind of piece being edited (the compiler's rule: an offered row is one the Build
// keeps; nothing here judges a material again), each with its kind of material. Here:
// - the chips (All, Game, Mine: Mine holds the materials made from the user's pictures, the offer's `mine` rows, each
//   given the path 'asset:<id>' here: mineRows), Tiles only, Favourites only, the setting and the find box's words
//   (shownRows);
// - the groups the cards stand in (groupsOf): the materials the project names already first, then the user's own
//   ("Yours"), then one group a kind of the game's in the server's order, then the game's parent materials themselves
//   (BLDG_Enterable and the like: real choices, but not the textured instances a user looks for first), each one row
//   of cards until it is opened ("All 212 ›"), and with Show them those that can't go there last, each with its reason;
// - a card's words (cardWords: its line, its tags, its tooltip with 6B's preview facts: where it comes from, what it
//   shows broken, what it adds to a map), the status line (statusWords) and the line for the card under the pointer
//   (pointerWords);
// - the sample a card's picture is drawn from (SAMPLES: a wall panel, a floor's patch, a ground patch) and the key it
//   is kept by (samplePictureKey).
// Pure: it imports dom_words.js and api.js' hex16 alone.
import { hex16 } from './api.js';
import { plural } from './dom_words.js';

/** The side's chips, in the mock's order. */
export const CHIPS = [['all', 'All'], ['game', 'Game'], ['mine', 'Mine']];
/** What Mine shows while the library holds no material made from pictures (asset_words.js emptyWords' for the Assets
 *  side). */
export const MINE_EMPTY = 'None of your materials yet: drop the pictures of a surface on the editor, or Import… them on the Open window\'s Assets side. The game\'s are under Game.';
/** The offer's rows of the user's materials (material_offer.mine_row) as the side lists them: each one's path
 *  'asset:<id>', the key its card and favourite go by. */
export const mineRows = answer => (answer?.mine ?? []).map(r => ({ ...r, path: `asset:${r.asset}` }));
/** The groups' rows of cards when shut, and the most cards a filtered list shows with every group open. */
export const OPEN_UNDER = 48;
/** The made piece's kind (the server's `on`) a use of the picker asks for, by the piece's kind. */
export const ON = Object.freeze({ fracWall: 'wall', fracSlab: 'floor', ground: 'ground' });
/** The sample a card is drawn on, by `on`: a wall panel, or a patch of floor or ground. */
export const SAMPLES = Object.freeze({ wall: 'panel', floor: 'patch', ground: 'patch' });
/** The version of the samples' drawing (a better drawing replaces the old pictures). */
export const SAMPLE_VERSION = 1;
const NOUNS = { wall: "a wall's face", floor: "a floor's or roof's top", ground: 'ground', slot: "a model's slot", paint: 'the brush' };
const TILING_WORDS = { tiles: 'Tiles', bands: 'Bands', once: 'One picture' };
const TILING_TITLES = {
  tiles: 'A picture the game repeats across its surfaces, not a part of a larger one',
  bands: 'A band: it repeats along its run only (a trim, a course of bricks)',
  once: "Each of the game's pieces lies within one repeat of it: tiled on a made piece it repeats its whole picture",
};
const NOTE_WORDS = {
  masked: 'Cut-out: where its picture is clear the piece shows holes',
  'see-through': 'See-through',
  'two-sided': 'Drawn from both sides',
  unlit: 'Unlit: the map\'s light does not change it',
  paint: 'The game\'s pieces paint it: a made piece\'s own colours change how it looks',
  'not-drawn-so': 'No map of the game draws it on this kind of piece: its shaders fit one',
  'repeat-unknown': 'Its repeat is not known',
  'repeat-ambiguous': 'Its uses disagree on its repeat',
};

const num = v => `${Math.round(v)}`;
const mb = bytes => (bytes >= 1e6 ? `${Math.round(bytes / 1e5) / 10} MB` : `${Math.max(1, Math.round(bytes / 1e3))} KB`);

/** The words a row is found by (its name, path, kind's words, tags and source map), lowercase. */
export function rowText(row, kindWords = {}) {
  return [row.name, row.path, kindWords[row.kind], ...(row.tags ?? []), row.source].filter(Boolean).join(' ').toLowerCase();
}

/** The settings a list's rows name (their tags), sorted, for the setting's drop-down. */
export const settingsOf = rows => [...new Set(rows.flatMap(r => r.tags ?? []))].sort((a, b) => a.localeCompare(b));

/** The rows that show for the find box's `words` (split, lowercase) and the filters { chip, setting, tiles,
 *  favourites, refused }: the chip's (All: both; Game: the game's; Mine: the user's, `mine`), a tag equal to
 *  `setting`, a material that tiles, a favourite (`isFavourite(path)`), and the offered alone unless `refused` (Show
 *  them). */
export function shownRows(rows, words, filters, isFavourite = () => false, kindWords = {}) {
  return rows.filter(r => (filters.chip !== 'mine' || r.mine) && (filters.chip !== 'game' || !r.mine)
    && (filters.refused || r.status === 'offered')
    && (!filters.setting || (r.tags ?? []).includes(filters.setting))
    && (!filters.tiles || r.tiling === 'tiles')
    && (!filters.favourites || isFavourite(r.path))
    && (!words.length || words.every(w => rowText(r, kindWords).includes(w))));
}

/** The groups the shown rows stand in, in order: { key, words, rows, count, more, open, title? }. First the materials
 *  the project names already (`project`, a Set of paths: offered or not, so a refused one is seen), then the user's
 *  own offered ones ("Yours"), then the server's kinds (`kinds` [{ key, words }]) with the game's offered rows of each,
 *  then the game's parent materials themselves, then (`refused` on) the ones that can't go there.
 *  A group shows `perRow` cards until it is in `open` (a Set of keys), or every group shows whole when no more than
 *  OPEN_UNDER rows are shown; `more` is how many it keeps back. */
export function groupsOf(rows, { kinds = [], project = new Set(), open = new Set(), perRow = 6, noun = '' } = {}) {
  const all = rows.length <= OPEN_UNDER;
  const out = [];
  const add = (key, words, list, title = null) => {
    if (!list.length) return;
    const whole = all || open.has(key);
    out.push({ key, words, rows: whole ? list : list.slice(0, perRow), count: list.length, more: whole ? 0 : Math.max(0, list.length - perRow),
               open: whole, ...(title ? { title } : {}) });
  };
  const mine = rows.filter(r => project.has(r.path));
  add('project', 'In this project', mine, 'The materials this project names already on its made pieces');
  const rest = rows.filter(r => !project.has(r.path));
  add('mine', 'Yours', rest.filter(r => r.mine && r.status === 'offered'), 'Materials you made from your own pictures');
  const game = rest.filter(r => !r.mine && !r.parent);
  for (const k of kinds) add(k.key, k.words, game.filter(r => r.status === 'offered' && r.kind === k.key));
  const known = new Set(kinds.map(k => k.key));
  add('other-kinds', 'Other', game.filter(r => r.status === 'offered' && !known.has(r.kind)));
  add('parents', "The game's parent materials", rest.filter(r => !r.mine && r.parent && r.status === 'offered'),
      "The parents the game's own materials are instances of: they draw with their own defaults, untextured or nearly so");
  add('refused', `Can't go on ${noun || 'this kind of piece'}`, rest.filter(r => r.status !== 'offered'),
      "Materials the Build would leave off on this kind of piece, each with why: they can't be chosen");
  return out;
}

/** A card's words: { line (where it comes from and its repeat), tags [[text, title]], title (the tooltip: 6B's preview
 *  facts), reason (a refused one's), disabled }. `here`: the open map's name (a material it holds adds nothing). */
export function cardWords(row, { here = '', zoneWords = '' } = {}) {
  const from = row.mine ? 'Yours, from pictures' : row.source ? `${row.source}${row.maps > 1 ? ` and ${row.maps - 1}` : ''}` : 'no map';
  const repeat = row.repeat ? ` · repeat ${num(row.repeat[0])}` : '';
  const tags = [];
  if (row.parent) tags.push(['Parent', "One of the game's parent materials itself, not an instance made of it"]);
  if (row.walls > 0) tags.push(['On game walls', `The game draws it on its own breaking walls and floors (${plural(row.walls, 'section')} in its maps)`]);
  if (TILING_WORDS[row.tiling]) tags.push([TILING_WORDS[row.tiling], TILING_TITLES[row.tiling]]);
  if (row.imported) tags.push(['Imported', 'Only maps of your library of imported maps hold it']);
  const facts = factLines(row, here);
  const refused = row.status !== 'offered';
  const title = [`${row.name} (${row.mine ? `${row.asset}, revision ${row.revision}` : row.path})`, ...facts.map(([k, v]) => `${k}: ${v}`),
                 refused ? `Can't be chosen: ${row.why}` : zoneWords ? `Click to put it on ${zoneWords}` : 'Click to choose it']
    .join('\n');
  return { line: `${from}${repeat}`, tags, title, reason: refused ? row.why : null, disabled: refused };
}

/** The facts 6B's preview showed, as [label, words]: where it comes from, its repeat, what it shows broken, what it
 *  adds to a map, and what a piece in it shows that its look's own would not. */
export function factLines(row, here = '') {
  const out = [];
  if (row.mine) {
    const USE = { wall: 'walls', floor: 'floors and roofs', ground: 'ground', slot: "models' slots" };
    out.push(['From', `your pictures (${row.asset}, revision ${row.revision})`]);
    out.push(['Repeat', row.repeat ? `${num(row.repeat[0])} × ${num(row.repeat[1])}${row.tiling === 'bands' ? ', along and fitted once up' : ''}` : 'two tiles']);
    if (row.weight) out.push(['In a map', `about ${mb(row.weight.memory)}, once however many pieces name it`]);
    if (row.uses) out.push(['Goes on', row.uses.map(u => USE[u] ?? u).join(', ') || 'nothing yet']);
    return out;
  }
  out.push(['From', row.source ? `${row.source}${row.maps > 1 ? `, and ${plural(row.maps - 1, 'map')} more` : ''}` : 'no map of the install']);
  out.push(['Repeat', row.repeat ? `${num(row.repeat[0])} × ${num(row.repeat[1])}${row.tiling === 'tiles' ? '' : ` (${TILING_WORDS[row.tiling]?.toLowerCase() ?? row.tiling})`}`
    : 'not known: it takes the look\'s mapping']);
  if (row.status === 'offered' && (row.notes ?? []).includes('break'))
    out.push(['Broken', row.twin ? `its own damaged look (${row.twin.split('.').at(-1)})` : 'it keeps its look: the game gives it no damaged one']);
  const sameMap = here && row.source && String(here).toLowerCase() === String(row.source).toLowerCase();
  if (row.bytes != null) out.push(['In a map', sameMap ? 'nothing more: this map holds it' : `about ${mb(row.bytes)} brought into a map that has none of it`]);
  const notes = (row.notes ?? []).map(n => NOTE_WORDS[n]).filter(Boolean);
  if (notes.length) out.push(['Note', notes.join('; ')]);
  return out;
}

/** The status line: how many can go on the zone (and how many can't, said where Show them lists them), how they are
 *  grouped, the pictures drawn, and what a choice does. */
export function statusWords({ offered, refused, on, shown, drawn = null, refusedShown = false, does = '', words = false }) {
  const parts = [`${offered.toLocaleString()} materials can go on ${NOUNS[on] ?? 'it'}${refused ? ` (${refused.toLocaleString()} can't${refusedShown ? ': listed last' : ''})` : ''}`];
  if (words || shown !== offered) parts.push(`${shown.toLocaleString()} shown`);
  parts.push('by kind, the project\'s first');
  if (drawn && drawn.done < drawn.of) parts.push(`Drawing pictures: ${drawn.done.toLocaleString()} of ${drawn.of.toLocaleString()}`);
  if (does) parts.push(does);
  return parts.join(' · ');
}

/** The line the status bar shows for the card under the pointer: its name and 6B's facts in one line. */
export function pointerWords(row, here = '') {
  if (!row) return '';
  if (row.status !== 'offered') return `${row.name}: can't go here (${row.why})`;
  return `${row.name} · ${factLines(row, here).filter(([k]) => k !== 'Note').map(([k, v]) => `${k.toLowerCase()} ${v}`).join(' · ')}`;
}

/** The 16 hex digits a material's sample picture is kept under (the look picker's pictures' store): its use's sample,
 *  its path and the drawing's version. */
export const samplePictureKey = (on, path, size) => hex16(`material-sample|${SAMPLE_VERSION}|${SAMPLES[on] ?? 'panel'}|${path}|${size[0]}x${size[1]}`);

/** The texture coordinates of a sample's box, by its vertices' places and normals (view axes: x along, y up, z out):
 *  a material that tiles at its repeat (world units a repeat, [u, v]), any other once across each face. */
export function sampleUvs(positions, normals, repeat, box) {
  const out = new Float32Array(positions.length / 3 * 2);
  const [ru, rv] = repeat && repeat[0] > 0 && repeat[1] > 0 ? repeat : [null, null];
  for (let i = 0; i < positions.length / 3; i++) {
    const x = positions[3 * i], y = positions[3 * i + 1], z = positions[3 * i + 2];
    const nx = Math.abs(normals[3 * i]), ny = Math.abs(normals[3 * i + 1]);
    // (a face's two axes: along x and down y on the front and back, z and down y on the ends, x and z on top)
    const [a, b, a0, a1, b0, b1] = ny > 0.5 ? [x, z, box[0], box[1], box[4], box[5]] : nx > 0.5 ? [z, -y, box[4], box[5], -box[3], -box[2]]
      : [x, -y, box[0], box[1], -box[3], -box[2]];
    out[2 * i] = ru ? a / ru : (a - a0) / Math.max(1e-6, a1 - a0);
    out[2 * i + 1] = rv ? b / rv : (b - b0) / Math.max(1e-6, b1 - b0);
  }
  return out;
}
