// The words of the user's assets (the asset library plan, 10.1 and 10.8; designs 1A, 2A and 4B of its mock designs),
// worked out without the page so the node tests read them (tests/asset_words_test.mjs): an asset card's lines, which
// cards the Assets side shows, what an import found (the Import a model window's rows) or why it was refused, a
// picture's stored size and what each size costs, and the weight box (asset_weight.py's record) in words: two figures,
// the bar of what they are made of, the heaviest assets and, past the limit, the heaviest one and its cheapest remedy.
import { lookLines, showsLook } from './look_words.js';
import { plural } from './dom_words.js';
import { isFree } from './made_free.js';
import { assetOf, namedZones } from './made_materials.js';
import { sizeWords } from './made_models.js';
import { paintSources } from './paint_materials.js';

const MB = 1 << 20;
const grouped = n => Number(n).toLocaleString('en-GB');

/** Bytes in MB: one decimal from 0.1 MB, two below (never "0.0"); `digits` to fix them. */
export function mb(bytes, digits = null) {
  const v = (bytes ?? 0) / MB;
  const d = digits ?? (v >= 0.095 || v === 0 ? 1 : 2);
  return `${v.toFixed(d)} MB`;
}
/** A signed change in MB ("+1.8 MB", "−0.4 MB"). */
export const change = bytes => `${bytes < 0 ? '−' : '+'}${mb(Math.abs(bytes))}`;

/** What one placement of an asset adds to a map, in words: { disk: '1.6 MB', memory: 'about 2.2 MB in game' }. */
export function weightWords(w) {
  if (!w) return null;
  return { disk: mb(w.disk), memory: `about ${mb(w.memory)} in game` };
}

/** An asset card's small lines: its kind and size, its triangles and materials; a material's (from pictures), its
 *  repeat and how it repeats, its pictures and what it is. */
export function cardLines(row) {
  // (a saved look's: look_words.js, stage M6)
  if (row.kind === 'look') return lookLines(row);
  if (row.kind === 'material') {
    if (row.state === 'newer') return ['Material · saved by a newer editor', 'Listed, never written over: open it with that editor'];
    if (row.state !== 'ok' || !row.facts) return ['Material · can\'t be read', row.error ?? 'its files'];
    const f = row.facts, r = f.repeat ?? [192, 192], tiles = v => `${Math.round(v / 96 * 100) / 100}`;
    return [`Material · repeat ${tiles(r[0])}${Math.abs(r[0] - r[1]) > 1e-6 ? ` × ${tiles(r[1])}` : ''} ${r[0] === 96 && r[1] === 96 ? 'tile' : 'tiles'}${f.mapping === 'along' ? ', along' : ''}`,
            `${plural(f.pictures?.length ?? 0, 'picture')} · ${f.sizes?.colour ? `${f.sizes.colour[0]} colour · ` : ''}${f.surface ?? 'stone'}`];
  }
  if (row.state === 'newer') return ['Model · saved by a newer editor', 'Listed, never written over: open it with that editor'];
  if (row.state !== 'ok' || !row.facts) return ['Model · can\'t be read', row.error ?? 'its files'];
  return [`Model · ${sizeWords(row.facts.box)}`,
          `${grouped(row.facts.triangles)} triangles · ${plural(row.facts.slots, 'material')}`];
}

/** "Deleted on 16 Dec" from a deleted entry's `when` (YYYYMMDD). */
export function deletedWhen(when) {
  const m = /^(\d{4})(\d{2})(\d{2})$/.exec(String(when ?? ''));
  if (!m) return 'Deleted';
  const month = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][Number(m[2]) - 1];
  return `Deleted on ${Number(m[3])} ${month}`;
}

/** The Assets side's chips, in the mock's order: All, Models, Materials, Looks (stage M6), Favourites, In this map,
 *  Deleted. */
export const CHIPS = [['all', 'All'], ['models', 'Models'], ['materials', 'Materials'], ['looks', 'Looks'], ['favourites', '★ Favourites'],
                      ['here', 'In this map'], ['deleted', 'Deleted']];
// (the kinds each chip of one kind shows)
const ONE_KIND = { models: 'model', materials: 'material', looks: 'look' };

/** A made piece counts once for each material, even across several zones and painted layers. */
export function pieceMaterials(added) {
  const ids = new Set();
  for (const [, entry] of namedZones(added?.generated)) {
    const ref = assetOf(entry);
    if (ref) ids.add(ref.asset);
  }
  for (const ref of paintSources(added)) ids.add(ref.asset);
  return ids;
}

/** One render's typed rows and usage counts. Direct placements alone count here. Replace also checks wrecks.
 *  Keep counts separate from the rows used for pictures and file actions. */
export function assetRows(models, materials, looks, left, roots) {
  const rows = [...models.map(m => ({ ...m, kind: 'model' })), ...materials.map(m => ({ ...m, kind: 'material' })),
                ...looks.map(m => ({ ...m, kind: 'look' }))];
  const counts = { model: new Map(), material: new Map(), look: new Map() }, walls = [];
  const count = (table, id) => table.set(id, (table.get(id) ?? 0) + 1);
  if (rows.length) for (const { userData } of roots) {
    if (userData.deleted) continue;
    const added = userData.source.added, g = added?.generated;
    if (!added) continue;
    if (g?.kind === 'model') {
      if (models.length && g.model?.asset) count(counts.model, g.model.asset);
      continue;
    }
    if (materials.length) for (const id of pieceMaterials(added)) count(counts.material, id);
    if (looks.length && left && g?.kind === 'fracWall' && isFree(g)) walls.push(g.wall);
  }
  for (const look of looks) {
    if (look.state !== 'ok') continue;
    for (const wall of walls) if (showsLook(wall, left, look.choices)) count(counts.look, look.id);
  }
  return { rows, here: row => counts[row.kind].get(row.id) ?? 0 };
}

/** The cards matching the find box and chip, ordered by latest save or by name. */
export function shownAssets({ rows, here }, deleted, { words = '', chip = 'all', order = 'saved' } = {}) {
  const want = words.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const matches = a => want.every(w => `${a.name ?? ''} ${a.id} ${(a.tags ?? []).join(' ')}`.toLowerCase().includes(w));
  const byName = (a, b) => String(a.name ?? a.id).localeCompare(String(b.name ?? b.id));
  if (chip === 'deleted') return deleted.filter(matches).map(d => ({ ...d, deleted: true }));
  const list = rows.filter(a => (!ONE_KIND[chip] || a.kind === ONE_KIND[chip]) && matches(a)
    && (chip !== 'favourites' || a.favourite) && (chip !== 'here' || here(a) > 0));
  return list.sort(order === 'name' ? byName : (a, b) => String(b.savedAt ?? '').localeCompare(String(a.savedAt ?? '')) || byName(a, b));
}
/** Each chip's count. */
export function chipCounts({ rows, here }, deleted) {
  const counts = { all: rows.length, models: 0, materials: 0, looks: 0, favourites: 0, here: 0, deleted: deleted.length };
  for (const row of rows) {
    counts[row.kind + 's']++;
    if (row.favourite) counts.favourites++;
    if (here(row)) counts.here++;
  }
  return counts;
}
/** The line under the chips: how what the chip shows is used, and how one is made (each chip its own). */
export function placeWords(chip) {
  if (chip === 'models') return 'A model is placed from the Add panel\'s Models (P). Drop a .glb file or a .zip bundle anywhere on this window to import it.';
  if (chip === 'materials') return 'A material is given to a made piece\'s zone with its Choose…, or to a model\'s slot in the asset view. Drop its pictures anywhere on this window to make one.';
  if (chip === 'looks') return 'A look is given to a made wall with its Look row\'s Choose… (yours come first). Pick a made wall and Save as look… in its Wall section to make one.';
  if (chip === 'deleted') return 'A deleted asset waits here until it is restored: Restore puts it back under its id.';
  return 'Models are placed from the Add panel\'s Models (P); materials and looks are given with a made piece\'s Choose…. Drop a .glb, a .zip bundle or pictures anywhere on this window to import them.';
}
/** The line a chip with no cards shows. */
export function emptyWords(chip, any) {
  if (chip === 'materials') return 'No materials yet: drop the pictures of a surface on this window (a colour picture, with its normal map and others if you have them), or choose them with Import…';
  if (chip === 'looks') return 'No looks yet: pick a made wall, then Save as look… in its Wall section. A look is its faces, trims, body and mapping, to give other walls in one click.';
  if (chip === 'deleted') return 'Nothing deleted: a deleted asset waits here until it is restored.';
  if (chip === 'favourites') return 'No favourites yet: star a card to keep it here.';
  if (chip === 'here') return 'This map uses none of your assets yet.';
  return any ? 'No asset matches: clear the find box.' : 'No assets yet: import a .glb model from Blender, a bundle, or the pictures of a material with Import…, or drop them on this window.';
}

// ---------------------------------------------------------------- pictures and their sizes

/** The game texture each of the file's pictures goes into, and its side limit (material_make.LIMITS). */
const PICTURE_LIMIT = { baseColor: 1024, emissive: 1024, normal: 1024, metallicRoughness: 512, occlusion: 512 };
export const ROLE_WORDS = { Diffuse: 'Colour', Normal: 'Normal', Spc_Ems_Mpc_Opc: 'Shine and glow' };
const PICTURE_WORDS = { baseColor: 'colour', emissive: 'glow', normal: 'normal', metallicRoughness: 'metal-rough', occlusion: 'occlusion' };
/** The side a picture of `side` pixels is stored at for a limit (material_make.side_of): the largest power of two from
 *  64 up to it. */
export function storedSide(side, limit) {
  let s = 64;
  while (s * 2 <= Math.min(side, limit)) s *= 2;
  return s;
}
/** The bytes of a DXT1 texture of `side` with every mip down to one pixel (material_make.encode: a mip under four
 *  pixels one block), as the game holds it. */
export function dxtBytes(side) {
  let total = 0;
  for (let s = side; s >= 1; s = Math.floor(s / 2)) total += Math.max(1, Math.ceil(s / 4)) ** 2 * 8;
  return total;
}
/** A texture's sizes to show beside it ({side, bytes, on}): the one stored and the two below it (no smaller than 64). */
export function pictureSizes(texture) {
  const sides = [texture.side / 4, texture.side / 2, texture.side].filter(s => s >= 64);
  return sides.map(side => ({ side, bytes: dxtBytes(side), on: side === texture.side }));
}
/** A texture's line: its pictures and their sides ("base.png 2048 × 2048"), or that it is made of none. */
export function textureLine(texture) {
  const pics = texture.pictures ?? [];
  if (!pics.length) return 'none in the file: made plain';
  return pics.map(p => `${p.name || PICTURE_WORDS[p.role] || p.role} ${p.width} × ${p.height}`).join(', ');
}

// ---------------------------------------------------------------- an import's check

const fixed = (v, d = 1) => (Math.round(v * 10 ** d) / 10 ** d).toString();
/** The rows of what an import found ({mark: ok|warn|none|bad, what, words}): its size, triangles, materials, collision,
 *  light and what was left out; for a refusal, the refused thing (✕) and the file. */
export function foundRows(check) {
  if (!check) return [];
  if (!check.ok) {
    const r = check.refused ?? {};
    const rows = [{ mark: 'bad', what: refusedWhat(r.code), words: [r.where && r.where !== 'the file' ? r.where : null,
      r.limit != null && r.found != null ? `${grouped(r.found)}, more than ${grouped(r.limit)}` : null].filter(Boolean).join(' · ') || r.message }];
    rows.push({ mark: 'ok', what: 'File', words: `${check.fileName ?? 'model.glb'}, ${mb(check.bytes)}` });
    return rows;
  }
  const f = check.found, facts = f.facts, rows = [];
  const metres = f.metres ?? [0, 0, 0];
  const big = Math.max(facts.tiles[0], facts.tiles[1]) > 40 || facts.storeys > 12, small = Math.max(facts.tiles[0], facts.tiles[1]) < 0.05;
  rows.push({ mark: big || small ? 'warn' : 'ok', what: 'Size',
              words: `${sizeWords(facts.box)} (${fixed(metres[0])} × ${fixed(metres[2])} × ${fixed(metres[1])} m, read as metres)`
                + (big || small ? `: ${big ? 'larger' : 'smaller'} than most pieces of a map; set its size in the asset view if it is wrong` : '') });
  rows.push({ mark: 'ok', what: 'Triangles', words: `${grouped(facts.triangles)} in ${plural(facts.parts, 'part')} (one model may have ${grouped(f.limits?.triangles?.limit ?? 250000)})` });
  const slots = f.slots ?? [];
  const resized = slots.flatMap(s => (s.pictures ?? []).filter(p => storedSide(Math.max(p.width, p.height), PICTURE_LIMIT[p.role] ?? 1024) < Math.max(p.width, p.height)));
  const names = slots.map(s => `“${s.name}”`);
  const kinds = [...new Set(slots.flatMap(s => (s.pictures ?? []).map(p => PICTURE_WORDS[p.role] ?? p.role)))];
  rows.push({ mark: resized.length ? 'warn' : 'ok', what: 'Materials',
              words: `${plural(slots.length, 'slot')}, ${names.slice(0, 3).join(', ')}${names.length > 3 ? '…' : ''}`
                + (kinds.length ? `: ${kinds.join(', ')} pictures` : ': no pictures (drawn in plain colour)') });
  rows.push(collisionRow(f.collision, facts.parts));
  rows.push({ mark: 'ok', what: 'Light', words: `Lightmap charts made from its texture coordinates, at density ${f.light?.density ?? 0.2}` });
  if (f.mirrored) rows.push({ mark: 'ok', what: 'Mirrored', words: `${plural(f.mirrored, 'part')} mirrored in the file, turned the right way round` });
  const left = (f.notes ?? []).map(n => n.message ?? n.code);
  rows.push({ mark: 'none', what: 'Left out', words: left.length ? left.join('; ') : 'Nothing' });
  return rows;
}
/** The import's collision row (asset_model.collision_facts: its mode, cell, pieces, leaks, closed spaces, notes). */
export function collisionRow(c, parts = 0) {
  c = c ?? {};
  const mode = c.mode ?? 'hulls', pieces = typeof c.pieces === 'number' ? c.pieces : c.pieces?.length ?? parts;
  if (c.error) return { mark: 'warn', what: 'Collision', words: `None made: ${c.error.message ?? c.error.code}. Choose another mode in the asset view` };
  const said = mode === 'none' ? 'None: units walk through it'
    : mode === 'boxes' ? `${c.boxes ?? pieces} ${(c.boxes ?? pieces) === 1 ? 'box' : 'boxes'} filled in cells of ${c.cell ?? 24} units`
    : mode === 'given' ? `${plural(pieces, 'shape')} from the file's collision helpers (UCX_, UBX_)`
    : mode === 'own' ? `${c.given ?? pieces} ${(c.given ?? pieces) === 1 ? 'box' : 'boxes'} of your own`
    : `A hull round each of its ${plural(c.hulls ?? pieces, 'part')}`;
  const trouble = (c.notes ?? []).filter(n => /collision-(leak|closed|own-closed)/.test(n.code ?? '')).map(n => n.words ?? n.message ?? n.code);
  return { mark: trouble.length ? 'warn' : 'ok', what: 'Collision',
           words: `${said}${trouble.length ? `; ${trouble[0]}${trouble.length > 1 ? ` (and ${trouble.length - 1} more)` : ''}` : ''}`
             + (mode === 'none' ? '' : ': check it in the asset view\'s Collision view') };
}
const REFUSED = { skin: 'Skin', morph: 'Shape keys', 'limit-triangles': 'Triangles', 'limit-slots': 'Materials', 'limit-picture': 'Picture',
                  'limit-bytes': 'File size', container: 'File', compression: 'Compression', image: 'Picture', 'no-triangles': 'Triangles' };
const refusedWhat = code => REFUSED[code] ?? 'Refused';
/** A refusal's words for the warning box: { reason (one sentence), remedy }. */
export function refusalWords(refused) {
  const r = refused ?? {};
  const message = String(r.message ?? 'the file is not a model the editor takes').replace(/\.$/, '');
  return { reason: `Not imported: ${message}.`, remedy: r.remedy ?? 'Export it again from Blender as glTF Binary (.glb).' };
}
/** The note under the found rows: pictures stored smaller than they are, and what the model adds to a map. */
export function foundNote(check) {
  if (!check?.ok) return '';
  const parts = [];
  for (const s of check.found.slots ?? []) for (const p of s.pictures ?? []) {
    const side = Math.max(p.width, p.height), stored = storedSide(side, PICTURE_LIMIT[p.role] ?? 1024);
    if (stored < side) parts.push(`The ${PICTURE_WORDS[p.role] ?? p.role} picture is ${p.width} × ${p.height}; it is kept, and stored for the game at ${stored} × ${stored} (${mb(dxtBytes(stored), 2)}).`);
  }
  const w = check.weight?.assets?.[0];
  if (w) parts.push(`In a map: ${mb(w.disk)} on disk and about ${mb(w.memory)} of memory in the game (its pictures, mesh and collision); its light comes with a baked Build.`);
  return parts.join(' ');
}

// ---------------------------------------------------------------- the weight box

export const PART_WORDS = { texture: 'pictures', mesh: 'meshes', light: 'light', material: 'materials', effect: 'effects and sounds' };
/** The cheapest remedy of a warning in words. */
export function remedyWords(remedy, memory = mb) {
  if (!remedy) return '';
  const saves = `about ${memory(remedy.saves)}`;
  if (remedy.what === 'light') return remedy.density ? `Its light at density ${remedy.density} saves ${saves}.` : `Its light at half its density saves ${saves}.`;
  if (remedy.what === 'pictures') return `Its pictures at half their size save ${saves}.`;
  if (remedy.what === 'sizes') return `Placed at one size, not ${remedy.sizes}, it saves ${saves}.`;
  return `Half its triangles (Decimate in Blender) save ${saves}.`;
}
/** The box's words (asset_weight.py's record): { head, sub, tag, figures [{big, small, hot}], bar [{kind, share}],
 *  rows [{id, name, placed, meshes, disk, memory}], more (the count past the rows shown), note, warn {words, id, name}
 *  or null }. `names`: {id: name} the page knows (a measured box names none of its own); `top`: rows shown (null: all). */
export function boxWords(box, { names = {}, top = null, memory = mb } = {}) {
  if (!box) return null;
  const nameOf = a => a.name ?? names[a.id] ?? a.id;
  const measured = box.state === 'measured';
  const assets = box.assets ?? [];
  const figures = [
    { big: mb(box.disk), small: measured && box.map ? `of the map's ${mb(box.map.disk)} on disk` : 'on disk' },
    { big: `about ${mb(box.memory)}`, small: 'memory in the game, all battle', hot: Boolean(box.warn) },
  ];
  const total = Object.values(box.parts ?? {}).reduce((a, b) => a + b, 0) || 1;
  // (the bar: what the memory is made of, each part with its share and its bytes)
  const bar = ['texture', 'mesh', 'light'].map(kind => {
    const bytes = (box.parts?.[kind] ?? 0) + (kind === 'mesh' ? box.parts?.material ?? 0 : 0);
    return { kind, bytes, size: mb(bytes), share: bytes / total };
  }).filter(b => b.share > 0);
  const rows = assets.map(a => ({ id: a.id, name: a.paint ? 'Painted ground' : nameOf(a), kind: a.paint ? null : a.kind,
    placed: a.paint ? '–' : a.zones != null ? plural(a.zones, 'zone') : measured ? String(a.placements) : `×${a.placements}${a.sizes > 1 ? `, ${a.sizes} sizes` : ''}`,
    meshes: `${a.meshes}${a.sizes > 1 ? ` · ${a.sizes === 2 ? 'two' : a.sizes} sizes` : ''}`, disk: mb(a.disk), memory: `about ${mb(a.memory)}` }));
  const shown = top == null ? rows : rows.slice(0, top);
  const notes = [];
  if (!measured && box.light) {
    if (box.light.left) notes.push(`Not counted: the light of ${plural(box.light.left, 'placement')} the last build did not make.`);
    if (box.light.known && box.light.quick) notes.push('Light going by the last build, a quick one: a baked Build\'s is larger.');
  }
  if (box.missing?.length) notes.push(`Not counted: ${box.missing.join(', ')}, missing from your library.`);
  if (measured) notes.push('Disk sizes estimate each asset compressed separately at standard settings. The package total includes shared blocks and any extra compression.');
  if (measured && box.quick) notes.push('A quick build: each placement\'s light is the flat light it takes; a baked one\'s is larger.');
  let warn = null;
  if (box.warn) {
    const heavy = assets.find(a => a.id === box.warn.id);
    const name = heavy?.paint ? 'Painted ground' : box.warn.name ?? heavy?.name ?? names[box.warn.id] ?? box.warn.id;
    const part = heavy ? Object.entries(heavy.bytes ?? {}).sort((a, b) => b[1] - a[1])[0]?.[0] : null;
    warn = { id: box.warn.id, name,
             words: `More than the ${memory(box.limit, 0)} of custom art the editor advises for one map: the game holds all of it for the whole battle. `
               + `Heaviest: ${name}, about ${memory(box.warn.memory)}${part ? `, most of it ${PART_WORDS[part] ?? part}` : ''}. ${remedyWords(box.warn.remedy, memory)}` };
  }
  return { head: 'Your assets', sub: measured ? 'measured in the built map' : plural(assets.length, 'asset'),
           tag: measured ? (box.since ? `${change(box.since.disk)} since the last build` : '') : 'a forecast',
           figures, bar, rows: shown, more: rows.length - shown.length, all: rows.length, note: notes.join(' '), warn };
}
