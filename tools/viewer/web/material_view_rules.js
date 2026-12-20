// What is pure about the material view (material_view.js; the asset library plan, 10.6; mock 5B with the plan's section
// 40, answers 1 and 9; stage L4b), held by tests/material_view_test.mjs: the draft's edit (its pictures by role, what it
// is and how it repeats) made from the server's reading of pictures dropped together or from a saved material's page
// record, a picture put on a slot or cleared, the request the server's routes take (material_writes.py: the draft's
// page record, Save, an edit), what changed since the saved revision, and the words the panel and the hint line say:
// each picture's line, its size choices with what each costs a map, the repeat in units and tiles, a repeat sized by
// the dot on a sample under the Snap setting, the uses that work, the weight and the reading's rows.
//
// The roles (material_assets.py ROLES): colour (needed), normal, and either a packed mask (red shine, green glow, blue
// metal) or grey pictures of shine, metal and glow. Sizes are chosen for three textures (colour, normal and the mask the
// greys are packed into), each a power of two the server offers with its cost (material_weight.card's choices).
import { plural } from './dom_words.js';

export const TILE = 96;
/** The roles in the panel's order, with their words and what each is for. */
export const ROLES = ['colour', 'normal', 'shine', 'metal', 'glow', 'mask'];
export const ROLE_WORDS = { colour: 'Colour', normal: 'Normal', shine: 'Shine', metal: 'Metal', glow: 'Glow', mask: 'Shine and glow, packed' };
export const ROLE_TIPS = {
  colour: 'The colour picture: the one a material needs',
  normal: 'A normal map: the light on its small bumps. DirectX\'s green is the game\'s; an OpenGL one (Blender\'s) is turned once',
  shine: 'A grey picture of how shiny it is (white shiny); a roughness picture is read turned over',
  metal: 'A grey picture of where it is metal (white metal): metal shines more',
  glow: 'A grey picture of where it glows (white glows), at the glow strength in Values',
  mask: 'One picture packed as the game packs its own: red the shine, green the glow, blue the metal',
};
const GREYS = ['shine', 'metal', 'glow'];
/** The texture each role's size is chosen for (the greys are packed into the mask), and the game's name of it. */
export const SIZE_KEY = { colour: 'colour', normal: 'normal', mask: 'mask', shine: 'mask', metal: 'mask', glow: 'mask' };
export const BUILT = { colour: 'Diffuse', normal: 'Normal', mask: 'Spc_Ems_Mpc_Opc' };
export const REPEAT_LOW = 1, REPEAT_HIGH = 100000;
/** The most pictures the server reads together (material_writes.READING_MOST; test_material_writes holds them equal). */
export const PICTURES_AT_ONCE = 12;
/** Why `count` pictures dropped together are not sent (more than the server reads at once: KB-191), or null. */
export const batchRefusal = count => (count > PICTURES_AT_ONCE
  ? `${count} pictures dropped together: the editor reads at most ${PICTURES_AT_ONCE} at once, and none was sent. Drop one material's pictures together (it takes six at most), a few at a time.`
  : null);
export const VALUE_RANGES = { shine: [0, 1], glow: [0, 16] };
const round = v => Math.round(v * 1000) / 1000;
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const MB = 1 << 20;
/** Bytes in MB, as the asset view's sizes say them ("0.67 MB"). */
export const mbWords = (bytes, digits = 2) => `${((bytes ?? 0) / MB).toFixed(digits)} MB`;

/** A picture's record in the edit: { upload (a picture sent) or kept (the saved one's own), fileName, kind, width,
 *  height, why (what took it for its role), by (name | content | given), sha256 (a saved one's) }. `how` says which:
 *  {upload} or {kept: true}, never guessed from the row (KB-168: a row of the reading has its token as `key`). */
const pictureOf = (row, how) => ({ ...how, fileName: row.fileName ?? row.file ?? '',
                                   kind: row.kind ?? null, width: row.width ?? null, height: row.height ?? null,
                                   ...(row.why ? { why: row.why, by: row.by ?? null } : {}), ...(row.sha256 ? { sha256: row.sha256 } : {}) });
/** A picture sent, as the reading's row names its upload (`key`) or a caller does (`upload`). */
function sent(row) {
  const upload = row?.upload ?? row?.key;
  if (!upload) throw new Error(`A picture put on a slot is one sent, and ${row?.fileName || 'this one'} names no upload`);
  return { upload };
}

/** The draft's edit from the server's reading (material_reading.py) of pictures sent together: each role's picture,
 *  the normal's green as read, a roughness picture's turn, the name proposed, the rest the record's defaults. */
export function editFromReading(reading) {
  const pictures = {};
  for (const [role, key] of Object.entries(reading?.roles ?? {})) {
    const row = reading.rows.find(r => r.key === key);
    if (row) pictures[role] = pictureOf(row, sent(row));
  }
  return { name: reading?.name || 'New material', tags: [], licence: null, credits: null, pictures,
           normal: pictures.normal ? { green: reading.normal?.green ?? 'directx', by: reading.normal?.by ?? 'default' } : null,
           roughness: Boolean(reading?.roughness && pictures.shine), repeat: [192, 192], mapping: 'tile', surface: 'stone', sizes: {}, values: {} };
}
/** A saved material's edit from its page record (material_page.py): its pictures kept, its fields as saved. */
export function editFromRecord(page) {
  const f = page.fields ?? {}, pictures = {};
  for (const [role, file] of Object.entries(f.pictures ?? {})) {
    const p = page.pictures?.[role] ?? {};
    pictures[role] = pictureOf({ file, kind: p.kind, width: p.width, height: p.height, sha256: p.sha256 }, { kept: true });
  }
  return { name: page.name, tags: [...(page.tags ?? [])], licence: page.licence ?? null, credits: page.credits ?? null, pictures,
           normal: f.normal ? { green: f.normal.green, by: f.normal.by } : null, roughness: Boolean(f.roughness),
           repeat: [...(f.repeat ?? [192, 192])], mapping: f.mapping ?? 'tile', surface: f.surface ?? 'stone',
           sizes: structuredClone(f.sizes ?? {}), values: structuredClone(f.values ?? {}) };
}

/** The edit with `picture` (a row of the reading of one picture sent: { key (its upload's token) or upload, fileName,
 *  kind, width, height, why, by, roughness? }) on `role`, the picture sent and saved with its own bytes: its texture's
 *  size chosen before let go (the new picture's own is taken), a normal map's green as its reading says, a roughness
 *  picture's turn; a packed mask takes the greys' place and a grey the mask's. */
export function withPicture(edit, role, picture, reading = null) {
  const next = structuredClone(edit);
  next.pictures[role] = pictureOf(picture, sent(picture));
  delete next.sizes[SIZE_KEY[role]];
  if (role === 'mask') for (const g of GREYS) delete next.pictures[g];
  if (GREYS.includes(role)) delete next.pictures.mask;
  if (role === 'normal') next.normal = { green: reading?.normal?.green ?? 'directx', by: reading?.normal?.by ?? 'default' };
  if (role === 'shine') next.roughness = Boolean(picture.roughness);
  if (!next.pictures.shine) next.roughness = false;
  return next;
}
/** The edit with `role`'s picture taken away (the colour stays: a material needs it). */
export function withoutPicture(edit, role) {
  if (role === 'colour') return edit;
  const next = structuredClone(edit);
  delete next.pictures[role];
  if (role === 'normal') next.normal = null;
  if (role === 'shine') next.roughness = false;
  const key = SIZE_KEY[role];
  if (!Object.keys(next.pictures).some(r => SIZE_KEY[r] === key)) delete next.sizes[key];
  return next;
}

/** The request the draft's routes take: { source (a saved one's {id, revision}, or null), pictures {role: {upload} |
 *  {kept: true}}, fields, name }. A picture neither sent nor kept is sent as neither, which the server refuses. */
export function requestOf(edit, source = null) {
  const pictures = Object.fromEntries(Object.entries(edit.pictures).map(([role, p]) => [role, p.upload ? { upload: p.upload } : p.kept ? { kept: true } : {}]));
  const values = Object.fromEntries(Object.entries(edit.values ?? {}).filter(([, v]) => v != null));
  const fields = { repeat: edit.repeat, mapping: edit.mapping, surface: edit.surface, sizes: edit.sizes, values,
                   roughness: Boolean(edit.roughness), ...(edit.normal ? { normal: edit.normal } : {}) };
  return { source, pictures, fields, name: edit.name };
}
/** What of the edit its textures are made from (its pictures, green, sizes, values and roughness): a change of it asks
 *  the server for the draft's page record again; the repeat, mapping and surface are drawn and said here. */
export function drawnKey(edit) {
  const r = requestOf(edit);
  return JSON.stringify([r.pictures, r.fields.normal ?? null, r.fields.sizes, r.fields.values, r.fields.roughness]);
}
/** What Save sends for a saved material: { changes (name, tags, licence, credits that changed), pictures and fields
 *  (whole, where any changed) }; {} where nothing changed. */
export function changesOf(base, edit) {
  if (!base) return { new: true };
  const out = {}, changes = {};
  for (const k of ['name', 'tags', 'licence', 'credits']) if (!same(base[k] ?? null, edit[k] ?? null)) changes[k] = edit[k];
  if (Object.keys(changes).length) out.changes = changes;
  const a = requestOf(base), b = requestOf(edit);
  if (!same(a.pictures, b.pictures) || !same(a.fields, b.fields)) { out.pictures = b.pictures; out.fields = b.fields; }
  return out;
}
/** Whether the edit is not saved: a draft never saved always is. */
export const dirtyOf = (base, edit) => !base || Object.keys(changesOf(base, edit)).length > 0;

// ---------------------------------------------------------------- words

/** A length in tiles, to a quarter where it is not whole ("2 tiles", "2.25 tiles"). */
export function tilesWords(units) {
  const t = Math.round(units / TILE * 100) / 100;
  return `${t} ${t === 1 ? 'tile' : 'tiles'}`;
}
/** A repeat in words: "192 × 192 units, 2 tiles" (one figure of tiles when square, else both). */
export function repeatWords([u, v]) {
  const n = x => `${round(x)}`;
  const tiles = Math.abs(u - v) < 1e-6 ? tilesWords(u) : `${tilesWords(u).split(' ')[0]} × ${tilesWords(v)}`;
  return `${n(u)} × ${n(v)} units, ${tiles}`;
}
/** A repeat dragged by the dot on a sample: the repeat at the drag's start `start` [u, v], the dot moved `delta` [du,
 *  dv] (units along and up the sample), in steps of `step` (a number, or one an axis [su, sv]; 0: continuous, Snap off,
 *  nothing rounded) taken on the distance moved, kept between REPEAT_LOW and REPEAT_HIGH and never under a step;
 *  `keep` (Keep its shape): both sized by the same factor, the axis moved further (as a share of its length) leading
 *  in its steps. */
export function repeatDragged(start, delta, step = 0, keep = true) {
  const steps = Array.isArray(step) ? step : [step, step];
  const clamp = (v, i) => Math.min(REPEAT_HIGH, Math.max(steps[i] > 0 ? steps[i] : REPEAT_LOW, v));
  const moved = (i, d) => clamp(steps[i] > 0 ? start[i] + Math.round(d / steps[i]) * steps[i] : round(start[i] + d), i);
  if (!keep) return [moved(0, delta[0]), moved(1, delta[1])];
  const lead = Math.abs(delta[0]) / Math.max(start[0], 1e-9) >= Math.abs(delta[1]) / Math.max(start[1], 1e-9) ? 0 : 1;
  const led = moved(lead, delta[lead]), factor = led / start[lead];
  const other = Math.min(REPEAT_HIGH, Math.max(REPEAT_LOW, round(start[1 - lead] * factor)));
  return lead === 0 ? [led, other] : [other, led];
}
/** A repeat typed into the Repeat fold's field `which` (0 along, 1 up): the number kept in range, never rounded; with
 *  `keep` the other in proportion. Null for no number. */
export function repeatTyped(repeat, which, text, keep = true) {
  const v = Number(String(text).trim());
  if (String(text).trim() === '' || !Number.isFinite(v) || v <= 0) return null;
  const next = Math.min(REPEAT_HIGH, Math.max(REPEAT_LOW, v));
  const out = [...repeat];
  out[which] = next;
  if (keep) out[1 - which] = Math.min(REPEAT_HIGH, Math.max(REPEAT_LOW, round(repeat[1 - which] * next / repeat[which])));
  return out;
}
/** A value typed (shine 0 to 1, glow 0 to 16): kept in its range, never rounded; null for no number. */
export function valueTyped(key, text) {
  const v = Number(String(text).trim()), [lo, hi] = VALUE_RANGES[key];
  return String(text).trim() === '' || !Number.isFinite(v) ? null : Math.min(hi, Math.max(lo, v));
}
/** A tint [r, g, b] 0..1 as a colour input's "#rrggbb", and back. */
export const tintHex = t => `#${(t ?? [1, 1, 1]).map(v => Math.round(Math.min(1, Math.max(0, v)) * 255).toString(16).padStart(2, '0')).join('')}`;
export const hexTint = hex => (/^#[0-9a-f]{6}$/i.test(hex) ? [1, 3, 5].map(i => round(parseInt(hex.slice(i, i + 2), 16) / 255)) : null);

/** A picture's line: its file, its sides, and the size it is built at ("brick.png · 2048 × 2048 → 1024 × 1024"; a side
 *  not a power of two "resampled"; a roughness picture "turned over into shine"). `built` [w, h] or null. */
export function pictureLine(p, built = null, roughness = false) {
  const pow = v => v > 0 && (v & (v - 1)) === 0;
  const sides = p.width ? ` · ${p.width} × ${p.height}` : '';
  const to = built ? ` → ${built[0]} × ${built[1]}${p.width && (!pow(p.width) || !pow(p.height)) ? ', resampled' : ''}` : '';
  return `${p.fileName || 'its picture'}${sides}${to}${roughness ? ' · turned over into shine' : ''}`;
}
/** A texture's size choices beside it (mock 5B: the three largest the server offers, its card's `choices` [{size,
 *  memory, disk}]), each { size, label (its longer side), cost (memory, as the asset view says it), on (the built
 *  one) }. */
export function sizeChoices(choices, built) {
  return (choices ?? []).slice(0, 3).reverse().map(c => ({ size: c.size, label: String(Math.max(...c.size)), cost: mbWords(c.memory),
                                                        disk: mbWords(c.disk), on: same(c.size, built) }));
}
/** The uses line (section 40, answer 1: no "For" choice): which uses work and which do not yet, in plain words. */
export function usesLine(uses) {
  const WORDS = { wall: 'walls', floor: 'floors and roofs', ground: 'ground', slot: "models' slots" };
  const works = (uses ?? []).filter(u => u.works).map(u => WORDS[u.use] ?? u.use);
  const not = (uses ?? []).filter(u => !u.works);
  const list = xs => (xs.length > 1 ? `${xs.slice(0, -1).join(', ')} and ${xs.at(-1)}` : xs[0] ?? '');
  const head = works.length ? `It goes on ${list(works)}` : 'No use takes it yet';
  return `${head}${not.length ? `; not yet on ${list(not.map(u => WORDS[u.use] ?? u.use))} (${not[0].words})` : ''}.`;
}
/** The uses in a fold's short line ("walls, floors, ground, models"). */
export function usesShort(uses) {
  const SHORT = { wall: 'walls', floor: 'floors', ground: 'ground', slot: 'models' };
  return (uses ?? []).filter(u => u.works).map(u => SHORT[u.use] ?? u.use).join(', ') || 'none yet';
}
/** The weight's words (material_weight.card): { short ("1.5 MB · about 1.7 MB in game"), line, rows [{what, disk,
 *  memory}] }. */
export function weightWords(card) {
  if (!card) return null;
  const ROLE = { colour: 'Colour', normal: 'Normal', mask: 'Shine and glow' };
  const rows = (card.textures ?? []).map(t => ({ what: `${ROLE[t.role] ?? t.role} ${t.size?.[0]} × ${t.size?.[1]}`, disk: mbWords(t.disk), memory: `about ${mbWords(t.memory ?? t.bytes)}` }));
  const textures = (card.textures ?? []).reduce((a, t) => [a[0] + t.disk, a[1] + t.bytes], [0, 0]);
  if (card.instances) rows.push({ what: plural(card.instances, 'material instance'), disk: mbWords(card.disk - textures[0]), memory: `about ${mbWords(card.memory - textures[1])}` });
  return { short: `${mbWords(card.disk, 1)} · about ${mbWords(card.memory, 1)} in game`,
           line: `In a map: ${mbWords(card.disk, 1)} on disk, about ${mbWords(card.memory, 1)} of memory, once however many pieces use it.`, rows };
}
/** The reading's rows for the drop zone and the Pictures fold ({ mark: ok | warn | none | bad, what (the file), words }):
 *  each picture taken with its role and why, each refused with its remedy, each left out with why. */
export function readingRows(reading) {
  return (reading?.rows ?? []).map(r => {
    if (r.refused) return { key: r.key, mark: 'bad', what: r.fileName, words: `Not read: ${r.refused.words}. ${cap(r.refused.remedy)}.` };
    if (r.left) return { key: r.key, mark: 'none', what: r.fileName, words: `Left out: ${r.left.replace(/^left out: /, '')}` };
    return { key: r.key, mark: 'ok', what: r.fileName, words: `${ROLE_WORDS[r.role]}${r.roughness ? ' (roughness, turned over)' : ''}: ${r.why}` };
  });
}
const cap = s => (s ? s[0].toUpperCase() + s.slice(1) : '');
/** The normal's green in words, and what chose it. */
export function greenWords(normal, why = '') {
  if (!normal) return '';
  const g = normal.green === 'opengl' ? 'OpenGL (turned once)' : 'DirectX, the game\'s';
  const by = normal.by === 'given' ? 'chosen here' : normal.by === 'name' ? `its name says so${why ? `: ${why}` : ''}` : 'nothing says otherwise';
  return `Green: ${g}; ${by}`;
}
/** The mapping's two ways in words, for its choice. */
export const MAPPINGS = [['tile', 'Both ways', 'It repeats along and up (or across a floor), at its repeat'],
                         ['along', 'Along, fitted once up', 'It repeats along a run and is fitted once up its height, its foot at the zone\'s foot: a band such as a dado. The wall panel\'s foot band shows it']];

/** Whether a file is taken as a picture for a material (by its name: the server reads its bytes, and refuses one it
 *  can't read with the remedy). A model (.glb) and a bundle (.zip) are not. */
export const isPicture = file => Boolean(file?.name) && !/\.(glb|gltf|zip)$/i.test(file.name);

/** Where Frame (F) stands the camera for the samples so they fit the part of the view the panel leaves (a narrow
 *  window's panel covers the right of the view): {distance, shift}, `shift` how far the camera and its target move
 *  along its right, in world units. `corners`: the samples' box corners from the target, each [across (along the
 *  camera's right), toward the camera, up]; `width` the view's width in pixels, `covered` how many of them the panel
 *  covers on the right, `fov` the camera's height in degrees, `aspect` its width over height, `least` the distance
 *  kept where they fit. Each corner in perspective stands within nine tenths of the part left (never taken as less than
 *  a third of the view) and of the view's height; the target stays in that part's middle where the samples allow. */
export function framedView({ width, covered = 0, fov, aspect, corners, least }) {
  const free = Math.max(width / 3, width - Math.max(0, covered));
  const tanY = Math.tan(fov * Math.PI / 360), tanX = tanY * aspect;
  const middle = free / width - 1, half = 0.9 * free / width;        // (the part left, in the view's -1 to 1 across)
  let distance = least;
  for (let i = 0; i < 200; i++, distance *= 1.03) {
    let lo = -Infinity, hi = Infinity, tall = true;
    for (const [a, b, c] of corners) {
      const depth = distance - b;
      if (depth <= 1) { lo = Infinity; break; }
      lo = Math.max(lo, a - (middle + half) * depth * tanX);
      hi = Math.min(hi, a - (middle - half) * depth * tanX);
      tall &&= Math.abs(c) <= 0.9 * depth * tanY;
    }
    if (lo <= hi && tall) return { distance, shift: Math.min(hi, Math.max(lo, -middle * distance * tanX)) + 0 };
  }
  return { distance, shift: -middle * distance * tanX };
}
