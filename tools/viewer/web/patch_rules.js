// The Patches view's rules, records and words (the patch levels plan, Part C; the export's streams and their scripts,
// research/editor-contracts.md sections 7 and 21; what the scripts' actions really do, the findings register F-366 to
// F-372). Pure: no three.js, no document; patches_wiring.js draws and wires what it says. Here:
// - the levels the picked mission's record streams (patchLevels): Long War's patch levels, then the Firaxis levels
//   and the landing intro, named only;
// - a level's parts (partsOf): its pieces (hidden cover blocks, hidden floors, ladders, other pieces) and its rework
//   areas; its lights are listed apart, since they light nothing in the game (F-372, the plan's decision D10);
// - what a hidden cover block adds over the map's baked tiles (partAdds, rule 8 of the plan's Part A results);
// - the actors a script's choosers can take (actorsOf), those a change takes (targetsOf, the contract's section 21:
//   name, archetype, class through classParents, layer, tag, all, filter; a volume chooser by the area's brush box),
//   and those of them no rework area holds (unreworked, rule 9);
// - the words: one table of templates keyed by the action table's words keys (WORDS: a change's sentence, or an
//   op's step), a change's sentence and what it touches (changeWords), its steps (stepWords), a level's summary
//   (levelWords), a part's (partWords), the parts an area holds by kind (kindsWords), and what a change cut with a
//   deleted part no longer does for the parts it keeps (keptWords, rule 1's cost).
import { LEVEL, TILE } from './constants.js';
import { plural, sentence, short } from './dom_words.js';
import { worldBox } from './floors.js';

// ---------------------------------------------------------------- names and words of names
const lower = v => String(v ?? '').toLowerCase();
const lastPart = v => String(v ?? '').split('.').pop();
/** An op's class: its short name less the number the package gave it (SeqAct_GetAllActors_12: SeqAct_GetAllActors). */
export const opClass = op => String(op ?? '').replace(/_\d+$/, '');
/** An op's title: the action table's (its ObjName), else its class's words (Set LOS Blocking). */
export function opTitle(op, actions = null) {
  const cls = opClass(op);
  return actions?.[cls]?.title ?? cls.replace(/^Seq(Act|Cond|Event|Var)_/, '').replace(/([a-z])([A-Z])/g, '$1 $2');
}
/** An area as the view and its words name it: a rework area by its number ("area 11"), another volume by its name. */
export const areaName = actor => {
  const name = lastPart(actor), n = /^XComRebuildWorldDataVolume_(\d+)$/.exec(name);
  return n ? `area ${n[1]}` : name;
};

// the parts of an archetype's, mesh's or class's name that say nothing of what it is (a suffix the kits add, a
// package's prefix)
const NOT_WORDS = new Set(['arc', 'destro', 'destructible', 'destruct', 'fractured', 'frac', 'nonbreak', 'static', 'mesh',
                           'meshes', 'prefab', 'prefabs', 'pre', 'veh', 'mod', 'full', 'xcom', 'actor', 'base']);
/** The words of a name (ARC_MetalFence192Cap_Destro: metal, fence, cap): camel case and underscores split, numbers,
 *  single letters, all-capital codes (XLA, DESTRO) and the kits' suffixes left out, each word once. */
export function wordsOf(name) {
  const parts = lastPart(name).replace(/^ARC_/i, '').split(/[_\s]+/).flatMap(p => p.match(/[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+/g) ?? []);
  const out = [];
  for (const p of parts) {
    const w = p.toLowerCase();
    if (/^\d+$/.test(w) || w.length < 2 || (p === p.toUpperCase() && p.length > 1) || NOT_WORDS.has(w) || out.includes(w)) continue;
    out.push(w);
  }
  return out;
}
/** The words several names share from their start (the three metal fence archetypes: metal, fence), or []. */
export function commonWords(names) {
  const lists = [...new Set(names.map(String))].map(wordsOf).filter(l => l.length);
  if (!lists.length) return [];
  const out = [];
  for (let i = 0; i < lists[0].length && lists.every(l => l[i] === lists[0][i]); i++) out.push(lists[0][i]);
  return out;
}
// a class's noun, for the words of what a chooser takes (the first that matches)
const CLASS_NOUNS = [
  [/Ladder$/i, 'ladder'], [/^(Point|Spot|Sky|Directional|DominantDirectional|DominantPoint|DominantSpot|GeneratedMeshArea)?Light$/i, 'light'],
  [/AmbientSound/i, 'sound'], [/^Emitter$/i, 'effect'], [/LensFlare/i, 'lens flare'], [/^DecalActor/i, 'decal'],
  [/SquadVisiblePoint$/i, 'sight point'], [/MeldContainer/i, 'Meld canister'], [/AlienPod$/i, 'alien pod'],
  [/Collectible$/i, 'collectible'], [/PlayerStart$/i, 'start point'], [/RebuildWorldDataVolume$/i, 'rework area'],
  [/Volume$/i, 'volume'], [/^Actor$/i, 'actor'],
  [/(LevelActor|DestructibleActor|StaticMeshActor|InterpActor|KAsset|FracLevelActor)$/i, 'piece'],
];
/** What an actor of a class is called in words: a piece, a ladder, a light, a sight point; else its name's words. */
export function nounOf(cls) {
  const hit = CLASS_NOUNS.find(([re]) => re.test(String(cls ?? '')));
  return hit ? hit[1] : (wordsOf(cls).join(' ') || 'actor');
}
/** A noun's plural (a box: boxes; a sight point: sight points). */
export const nounsOf = noun => (/(s|x|z|ch|sh)$/.test(noun) ? `${noun}es` : /[^aeiou]y$/.test(noun) ? `${noun.slice(0, -1)}ies` : `${noun}s`);
const counted = (n, noun) => `${n} ${n === 1 ? noun : nounsOfKind(noun)}`;
export const joined = list => (list.length > 1 ? `${list.slice(0, -1).join(', ')} and ${list.at(-1)}` : list[0] ?? '');

// ---------------------------------------------------------------- the levels and their parts
/** The levels a mission's record (`record`, an entry of the export's `missions`) streams: { lwr: [{ name, entry,
 *  missions }] (Long War's patch levels, kind lwr, in the record's order; `missions`: how many of the map's records
 *  stream it), firaxis: [{ name, kind ('mission' or 'intro'), entry }] (the record's other levels, and the map's
 *  landing intro, which the export keeps apart: its `intro`) }. */
export function patchLevels(data, record) {
  const names = [...new Set(record?.streams ?? [])], records = data?.preview ? [] : data?.missions ?? [];
  const lwr = [], firaxis = [];
  for (const name of names) {
    const entry = data?.streams?.[name] ?? null;
    if (entry?.kind === 'lwr') lwr.push({ name, entry, missions: records.filter(m => (m.streams ?? []).includes(name)).length });
    else firaxis.push({ name, kind: 'mission', entry });
  }
  if (data?.intro?.stream && !names.includes(data.intro.stream)) firaxis.push({ name: data.intro.stream, kind: 'intro', entry: null });
  return { lwr, firaxis };
}

/** A piece can ask for its own level. On a return trip restore this mission's last level, even if the
 *  one still picked from the other mission is shared. Only levels streamed by this record are eligible. */
export function preferredLevel(levels, requested, remembered, current) {
  return [requested, remembered, current].find(name => levels.some(l => l.name === name)) ?? levels[0]?.name ?? null;
}

// Long War's cover blocks: a hidden actor on a CoverPatch mesh that is no floor, its cover by its mesh's name
// (tools/viewer/cover_helpers.py kind_of and COVER_WORDS, with the cases both read: tests/patch_part_cases.json)
const COVER_PATCH = 'CoverPatch.';
const COVER_WORDS = { highcover: 'high', high2x2: 'high', high3: 'high', halfcover: 'low' };
/** { block (whether a mesh is a cover block's), cover ('high', 'low' or null: its name doesn't say) }. */
export function coverKind(mesh) {
  if (!String(mesh ?? '').startsWith(COVER_PATCH)) return { block: false, cover: null };
  const own = String(mesh).slice(COVER_PATCH.length).toLowerCase();
  return { block: !own.includes('floor'), cover: COVER_WORDS[own] ?? null };
}
/** A level's piece's kind: 'ladder' (an XComLadder), 'block' (a hidden cover block), 'floor' (a hidden CoverPatch
 *  floor, or a block's mesh laid flat: less than half a level tall), 'hidden' (another hidden piece) or 'piece'.
 *  `box`: its world box [x0, y0, z0, x1, y1, z1], or null. */
export function partKind(o, mesh, box = null) {
  if (o?.actorClass === 'XComLadder') return 'ladder';
  if (o?.hidden && String(mesh ?? '').startsWith(COVER_PATCH)) {
    return coverKind(mesh).block && !(box && box[5] - box[2] < LEVEL / 2) ? 'block' : 'floor';
  }
  return o?.hidden ? 'hidden' : 'piece';
}
const finiteBox = b => (b && b.every(Number.isFinite) ? b : null);
/** A level's parts (an export's `streams[<name>]`, the meshes its records name): { pieces: [{ actor, name, kind,
 *  cover, hidden, mesh (its name), ids (its components' records), location, box }] (an actor once, its components'
 *  boxes joined), areas: [{ actor, name, label, centre, radius, box }] (its rework areas: the cube the battle reworks,
 *  centre ± radius, and the brush's own box a volume chooser takes actors by), lights: [{ actor, name, id, location }]
 *  (its point lights, no parts: F-372) }. */
export function partsOf(entry, meshes = {}) {
  const byActor = new Map();
  for (const o of entry?.objects ?? []) {
    if (!byActor.has(o.actor)) byActor.set(o.actor, []);
    byActor.get(o.actor).push(o);
  }
  const pieces = [...byActor].map(([actor, objects]) => {
    const o = objects[0], mesh = meshes[o.mesh]?.name ?? '', box = finiteBox(worldBox(objects, meshes));
    const kind = partKind(o, mesh, box);
    return { actor, name: short(actor), kind, cover: kind === 'block' ? coverKind(mesh).cover : null, hidden: Boolean(o.hidden),
             mesh, actorClass: o.actorClass, ids: objects.map(x => x.id).filter(Boolean), location: o.location, box };
  });
  const areas = (entry?.rebuildSpheres ?? []).map(s => ({ actor: s.actor, name: short(s.actor), label: areaName(s.actor),
                                                          centre: s.centre, radius: s.radius, box: s.box ?? null }));
  const seen = new Set(), lights = [];
  for (const l of entry?.lights ?? []) if (!seen.has(l.actor)) { seen.add(l.actor); lights.push({ actor: l.actor, name: short(l.actor), id: l.id, location: l.location }); }
  return { pieces, areas, lights };
}
// a part's kind in words, one and several
export const PART_WORDS = { block: ['hidden cover block', 'hidden cover blocks'], floor: ['hidden floor', 'hidden floors'],
                            ladder: ['ladder', 'ladders'], hidden: ['hidden piece', 'hidden pieces'], piece: ['piece', 'pieces'],
                            area: ['rework area', 'rework areas'] };
const kindWords = (kind, n, hidden = false) => {
  const [one, many] = kind === 'ladder' && hidden ? ['hidden ladder', 'hidden ladders'] : PART_WORDS[kind];
  return n === 1 ? one : many;
};
/** A part's name in words (Hidden cover block; Hidden ladder; Rework area 11). */
export const partTitle = p => (p.centre ? sentence(`rework ${p.label}`) : sentence(kindWords(p.kind, 1, p.hidden)));
// A level's pieces counted by kind, in the list's order (a hidden ladder apart from a ladder): [[words, n]]
function kindCounts(pieces) {
  const out = [];
  for (const kind of ['block', 'floor', 'ladder', 'hidden', 'piece']) {
    for (const hidden of kind === 'ladder' ? [true, false] : [null]) {
      const n = pieces.filter(p => p.kind === kind && (hidden === null || p.hidden === hidden)).length;
      if (n) out.push([kindWords(kind, n, hidden === true), n]);
    }
  }
  return out;
}
/** Pieces of a level counted by kind, in words ("6 hidden cover blocks", "4 hidden cover blocks and 2 hidden
 *  ladders"): what a rework area holds. */
export const kindsWords = pieces => joined(kindCounts(pieces).map(([words, n]) => `${n} ${words}`));
/** A block's reach in tiles, as cover_helpers.words has it: "2 × 2 tiles", "1 tile", "2 tiles wide". */
export function tilesWords(box) {
  if (!box) return '';
  const [a, b] = [Math.round((box[3] - box[0]) / TILE), Math.round((box[4] - box[1]) / TILE)].sort((x, y) => x - y);
  return a === 0 ? `${plural(b, 'tile')} wide` : a === 1 && b === 1 ? '1 tile' : `${a} × ${b} tiles`;
}
/** A part's chip: "High cover · 2 × 2 tiles" for a block, its kind's words for another. */
export function partChip(p) {
  if (p.kind === 'block') return `${p.cover ? `${sentence(p.cover)} cover` : 'Cover'} · ${tilesWords(p.box)}`;
  return sentence(kindWords(p.kind, 1, p.hidden));
}

// ---------------------------------------------------------------- rule 8: what a block adds over the map's tiles
/** The tiles a box takes in (game indices 'x,y,z'): a tile whose middle lies in it, on the grid (`grid`: { corner,
 *  dims, size }, the export's tileGrid.tiles, dimensions and size). */
export function tilesUnder(box, grid) {
  const c = grid?.corner, dims = grid?.dims, size = grid?.size ?? [TILE, TILE, LEVEL];
  if (!box || !c || !dims) return [];
  const span = k => {
    const lo = Math.max(0, Math.ceil((box[k] - c[k]) / size[k] - 0.5)), hi = Math.min(dims[k] - 1, Math.floor((box[k + 3] - c[k]) / size[k] - 0.5));
    return lo <= hi ? [lo, hi] : null;
  };
  const [x, y, z] = [span(0), span(1), span(2)];
  if (!x || !y || !z) return [];
  const out = [];
  for (let i = x[0]; i <= x[1]; i++) for (let j = y[0]; j <= y[1]; j++) for (let k = z[0]; k <= z[1]; k++) out.push(`${i},${j},${k}`);
  return out;
}
/** Whether a hidden cover block is a low one: by its mesh's name (HalfCover), else by its height where the name says
 *  nothing, less than two storeys (LWR's Cover2x4 and CoverSmallCar blocks stand a storey and a half, their actors
 *  forcing low cover: EXP-31; its high ones, highcover, High2x2 and High3, two storeys). */
export const lowBlock = part => part.cover === 'low' || (part.cover !== 'high' && Boolean(part.box) && part.box[5] - part.box[2] < 2 * LEVEL);
/** The storey a block's foot stands in, on the grid (tilesUnder's): a block reaches 12 units below the floor it stands
 *  on (EXP-31), so its foot is read a quarter storey above its bottom. */
export function footStorey(box, grid) {
  const c = grid?.corner, dims = grid?.dims, size = grid?.size ?? [TILE, TILE, LEVEL];
  if (!box || !c || !dims) return null;
  return Math.min(dims[2] - 1, Math.max(0, Math.floor((box[2] + LEVEL / 4 - c[2]) / size[2])));
}
/** What a hidden cover block adds over the map's baked tiles (rule 8: where it stands inside tiles its map piece
 *  already fills, it adds nothing that piece does not give; EXP-136, F-371), counted by the columns of tiles it stands
 *  on: a low block's where the map leaves the tile at its foot open (EXP-137: a low block, 96 tall, always reaches into
 *  the storey over its foot, and what it fills there alone is not the cover a unit beside it reads), a high block's
 *  where the map leaves any tile under it open (it raises a low piece's cover). `tiles`: { full (a Set of the map's
 *  fully occupied 'x,y,z' tiles the project leaves as they are, ladders.js fullTiles; null where the export has none),
 *  grid (tilesUnder's) }; `inside`: the words of the map's pieces it stands in (cover_helpers.py stands_in, the
 *  families' coverHelpers), [] for none; `reworked`: whether a rework area of its streamed levels holds it (null:
 *  not asked). Returns { kind ('inside', 'adds', 'partly' or 'unknown'), open (the columns it adds cover on), total
 *  (its columns), words }. */
export function partAdds(part, tiles, inside = [], reworked = null) {
  const cover = part.cover ? `${part.cover} cover` : 'cover', reach = tilesWords(part.box);
  const under = tiles?.full ? tilesUnder(part.box, tiles.grid) : [];
  const piece = inside.length ? joined([...new Set(inside)].map(w => `the ${w}`)) : null;
  let out;
  if (!under.length) out = { kind: 'unknown', open: null, total: null, words: `A hidden cover block, ${reach}: it gives ${cover} where it stands.` };
  else {
    const column = t => t.split(',').slice(0, 2).join(','), all = new Set(under.map(column)).size;
    let columns, every;
    if (lowBlock(part)) {
      const foot = footStorey(part.box, tiles.grid), open = [...new Set(under.map(column))].filter(c => !tiles.full.has(`${c},${foot}`));
      columns = open.length; every = columns === all;
    } else {
      const open = under.filter(t => !tiles.full.has(t));
      columns = new Set(open.map(column)).size; every = open.length === under.length;
    }
    if (!columns) out = { kind: 'inside', open: 0, total: all, words: piece ? `Inside ${piece}: it adds nothing ${piece} does not give.`
      : 'Inside tiles the map already fills: it adds nothing to them.' };
    else if (every) out = { kind: 'adds', open: columns, total: all, words: `Adds ${cover} on ${plural(columns, 'tile')} the map leaves open.` };
    else out = { kind: 'partly', open: columns, total: all, words: `Adds ${cover} on ${columns} of its ${plural(all, 'tile')}; ${piece ?? 'the map'} fills the rest.` };
  }
  if (reworked === false) out.words += ' No rework area holds it, so the game keeps the map\'s tiles there.';
  return out;
}

// ---------------------------------------------------------------- the actors a chooser can take
const CHOOSER_KINDS = ['objects', 'lights', 'effects', 'sounds', 'flares', 'decals', 'spawns', 'missionObjects'];
const KIND_OF_LIST = { objects: 'piece', lights: 'light', effects: 'effect', sounds: 'sound', flares: 'flare', decals: 'decal',
                       spawns: 'spawn', missionObjects: 'mission' };
const pointBox = p => (p ? [p[0], p[1], p[2], p[0], p[1], p[2]] : null);
function actorRecord(level, o, kind, meshes, parts = [o]) {
  const archetype = lastPart(o.archetype);
  return { key: `${level}|${o.actor}`, level, actor: o.actor, name: short(o.actor), cls: o.actorClass ?? null,
           archetype: archetype && archetype !== 'None' ? archetype : null,
           layers: Array.isArray(o.editorLayers) ? o.editorLayers.join(',') : null, tag: o.tag ?? null, location: o.location ?? null,
           box: kind === 'piece' ? finiteBox(worldBox(parts, meshes)) ?? pointBox(o.location) : pointBox(o.location), kind,
           ids: parts.map(p => p.id).filter(Boolean) };
}
/** Every actor of the map and of the levels `streams` names (the picked mission's record's) that a chooser can take,
 *  in the game's order of looking (the map's level first, then each stream's), each actor once: [{ key
 *  (`<level>|<actor path>`, level 'map' for the map's own), level, actor, name, cls, archetype (its last part, null
 *  for none), layers (its Layer, the names joined with a comma), tag, location, box ([x0, y0, z0, x1, y1, z1], game
 *  axes), kind, ids (the export's records of it) }]; a level's rework areas among them (class
 *  XComRebuildWorldDataVolume, their brush's box). `edits`: the project's, { gone (a Set of keys the project
 *  deletes), moved (a Map of key -> { location, box } where it stands now), added ([records as actorRecord makes
 *  them: the project's copies, by the class, archetype, layers and tag of what they copy]) }. */
export function actorsOf(data, streams = [], edits = {}) {
  const out = [], seen = new Set(), meshes = data?.meshes ?? {};
  const take = (level, list, kind, map = false) => {
    const byActor = new Map();
    for (const o of list ?? []) {
      if (!o?.actor || (map && o.layer && o.layer !== 'base')) continue;
      if (!byActor.has(o.actor)) byActor.set(o.actor, []);
      byActor.get(o.actor).push(o);
    }
    for (const [actor, parts] of byActor) {
      const key = `${level}|${actor}`;
      if (seen.has(key) || edits.gone?.has(key)) continue;
      seen.add(key);
      const record = actorRecord(level, parts[0], kind, meshes, parts), moved = edits.moved?.get(key);
      out.push(moved ? { ...record, location: moved.location ?? record.location, box: moved.box ?? record.box } : record);
    }
  };
  for (const list of CHOOSER_KINDS) take('map', data?.[list], KIND_OF_LIST[list], true);
  for (const a of edits.added ?? []) if (!seen.has(a.key)) { seen.add(a.key); out.push(a); }
  for (const name of streams) {
    const entry = data?.streams?.[name];
    if (!entry) continue;
    for (const list of CHOOSER_KINDS) take(name, entry[list], KIND_OF_LIST[list]);
    take(name, (entry.rebuildSpheres ?? []).map(s => ({ actor: s.actor, actorClass: 'XComRebuildWorldDataVolume', location: s.centre })), 'volume');
    for (const s of entry.rebuildSpheres ?? []) {
      const a = out.find(x => x.key === `${name}|${s.actor}`);
      if (a && s.box && !edits.moved?.has(a.key)) a.box = [...s.box.min, ...s.box.max];      // (an area the project moves or sizes: its box as it has it)
    }
  }
  return out;
}
/** The project's copy of a map's piece as a chooser sees it (actorsOf's `added`): the class, archetype, layers and
 *  tag of what it copies, where it stands now. `o`: the copy's record as the page holds it. */
export function addedActor(o, location, box) {
  return { ...actorRecord('map', o, 'piece', {}), key: `map|${o.actor}|copy`, location, box, added: true };
}

// ---------------------------------------------------------------- the actors a change takes
const ONE_OF = new Set(['first', 'last', 'random', 'index', 'mixed']);
const meets = (b, area) => b[0] <= area.max[0] && b[3] >= area.min[0] && b[1] <= area.max[1] && b[4] >= area.min[1]
  && b[2] <= area.max[2] && b[5] >= area.min[2];
const holds = (p, area) => Boolean(p) && [0, 1, 2].every(k => p[k] >= area.min[k] && p[k] <= area.max[k]);
// the classes a class name takes, as the game's IsA does: itself and those of the export's actors that descend from it
function classesOf(value, classParents) {
  const set = new Set();
  for (const v of Array.isArray(value) ? value : [value]) {
    set.add(lower(v));
    for (const [k, kin] of Object.entries(classParents ?? {})) if (lower(k) === lower(v)) for (const c of kin) set.add(lower(c));
  }
  return set;
}
// a test of an actor by one field of a chooser (by: name, archetype, class, layer, tag, all), or null for a kind the
// page can't tell (collectible, narrative, prefab, children)
function fieldTest(by, value, classParents) {
  if (by === 'name') return a => lower(a.name) === lower(value);
  if (by === 'archetype') return a => a.archetype !== null && lower(a.archetype) === lower(lastPart(value));
  if (by === 'class') { const set = classesOf(value, classParents); return a => set.has(lower(a.cls)); }
  if (by === 'layer') return a => a.layers !== null && lower(a.layers) === lower(value);
  if (by === 'tag') return a => lower(a.tag ?? a.cls) === lower(value);
  if (by === 'all') return () => true;
  return null;
}
// (a chooser of several fields, by: filter, takes what meets them all: Toggle Hidden's class and layer; an action that
// chooses its own actors, `self`, looks only at its class's: the action table's `over`, Kill All Lights' Light)
function selectTest(s, classParents, over = null) {
  let test;
  if (s.by !== 'filter') test = fieldTest(s.by, s.value, classParents);
  else {
    const tests = Object.entries(s.fields ?? {}).filter(([, v]) => v !== null && v !== '' && v !== undefined)
      .map(([k, v]) => fieldTest(k, v, classParents));
    test = tests.some(t => !t) ? null : a => tests.every(t => t(a));
  }
  if (!test || !s.self || !over || lower(over) === 'actor') return test;
  const kin = classesOf(over, classParents), t = test;
  return a => kin.has(lower(a.cls)) && t(a);
}
const areaBoxOf = (areas, name) => Object.entries(areas ?? {}).find(([k]) => lower(k) === lower(name))?.[1] ?? null;
/** The actors one chooser of a change finds: { select, matches, oneOf (it acts on one of them: a list read at First,
 *  Last, at random or at an index), area (its volume's short name, or null), unknown (why the page can't tell:
 *  'collectible', 'narrative', 'prefab', 'children', 'chosen' (a volume the script picks as it runs), 'area' (a
 *  volume the export lacks), or null) }. */
export function chooserTargets(s, actors, { classParents = {}, areas = {}, over = null } = {}) {
  const out = { select: s, matches: [], oneOf: ONE_OF.has(s.pick), area: null, unknown: null };
  const test = selectTest(s, classParents, over);
  if (!test) { out.unknown = s.by; return out; }
  let inside = () => true;
  if (Object.hasOwn(s, 'area')) {
    if (s.area === null) return out;          // (a volume chooser that names no volume chooses nothing)
    if (s.area === 'chosen') { out.unknown = 'chosen'; return out; }
    const box = areaBoxOf(areas, s.area);
    if (!box) { out.unknown = 'area'; return out; }
    out.area = s.area;
    inside = s.touch === 'encompasses' ? a => holds(a.location, box) : a => Boolean(a.box) && meets(a.box, box);
  }
  out.matches = actors.filter(a => test(a) && inside(a));
  // (a chooser that keeps its first match: by name, by one archetype; the game's order is the map's level first)
  if (s.pick === 'one') out.matches = out.matches.slice(0, 1);
  return out;
}
// The words keys of the actions whose change falls on actors their chooser does not give (Hide Pod Abductees hides the
// abductees of the pods it finds, which the export does not list): counted by nothing, outlined by nothing
const NOT_THE_CHOSEN = new Set(['hide-pod-abductees']);
/** The actors a change takes (the contract's section 21): { counted (false where its count can't be told: an action
 *  whose end is known only by playing, knownEnd false, a chooser the page can't follow, or an action that acts on
 *  others than those its chooser gives), groups (chooserTargets' answer for each of its selects, or one for the level's
 *  own actors its ops name where it has no chooser), targets (each actor found once: what the view outlines), count (how
 *  many it acts on, or null), oneOf (a list read at First of more than one) }. `options`: { classParents (the
 *  level's), areas ({ volume's short name: its brush box { min, max } as the project has it }), level (the change's
 *  level's name: its own actors named by its ops), actions (the action table's classes: an action that chooses its own
 *  actors looks at its `over` class's only) }. */
export function targetsOf(change, actors, options = {}) {
  const over = options.actions?.[`SeqAct_${change?.action}`]?.over ?? null;
  let groups = (change?.selects ?? []).map(s => chooserTargets(s, actors, { ...options, over }));
  // (no chooser: the action's own member names one of the level's actors, as Toggle Hidden names a piece to show)
  if (!groups.length && change?.names?.length) {
    const own = change.names.map(n => actors.find(a => a.level === options.level && lower(a.name) === lower(n))).filter(Boolean);
    groups = [{ select: { by: 'name', value: change.names.join(', '), pick: 'all', own: true }, matches: own, oneOf: false, area: null, unknown: null }];
  }
  const known = change?.knownEnd !== false && !NOT_THE_CHOSEN.has(change?.words);
  const counted = known && groups.length > 0 && groups.every(g => !g.unknown);
  const seen = new Map();
  if (known) for (const g of groups) for (const a of g.matches) seen.set(a.key, a);
  const count = counted ? groups.reduce((n, g) => n + (g.oneOf ? Math.min(1, g.matches.length) : g.matches.length), 0) : null;
  return { counted, groups, targets: [...seen.values()], count, oneOf: groups.some(g => g.oneOf && g.matches.length > 1) };
}

// ---------------------------------------------------------------- rule 9: what only counts where an area reworks it
// The actions whose change is in the tiles the battle works out: a piece's sight, cover or collision flags count only
// where a rework area of some streamed level reworks its tiles (F-367; the Bar's three north-west fences, EXP-136).
export const TILE_ACTIONS = new Set(['SetLOSBlocking', 'SetCover', 'SetCollision']);
/** The rework areas of the levels `streams` names, as the battle reads them: [{ stream, actor, label, centre, radius }].
 *  With the project's edits (the patch levels plan, Part D): `areas` (editor_state patchAreas) a Long War level's areas
 *  moved, sized or deleted, `off(name)` a Long War level the variant streams no more (levelOff: none of its areas). */
export function reworkCubes(data, streams = [], { areas = null, off = () => false } = {}) {
  return streams.flatMap(name => {
    const entry = data?.streams?.[name], lwr = entry?.kind === 'lwr';
    if (lwr && off(name)) return [];
    return (entry?.rebuildSpheres ?? []).map(s => {
      const edit = lwr ? areas?.get(areaKey(name, s.actor)) : null;
      if (edit?.deleted) return null;
      return { stream: name, actor: s.actor, label: areaName(s.actor), centre: edit ? edit.centre : s.centre, radius: edit ? edit.radius : s.radius };
    }).filter(Boolean);
  });
}
const inCube = (b, c) => [0, 1, 2].every(k => b[k] <= c.centre[k] + c.radius && b[k + 3] >= c.centre[k] - c.radius);
/** The targets whose box meets no rework area's cube (centre ± radius on every axis): unchanged in the game where
 *  the change is in the tiles (TILE_ACTIONS). */
export const unreworked = (targets, cubes) => targets.filter(a => a.box && !cubes.some(c => inCube(a.box, c)));
/** Whether a part's box lies in a rework area's cube (a block's cover reaches the battle through one). */
export const reworkedBox = (box, cubes) => Boolean(box) && cubes.some(c => inCube(box, c));

// ---------------------------------------------------------------- what a change takes, in words
// the kinds of chooser the page can't follow, in words
const UNKNOWN_WORDS = {
  collectible: s => `the ${wordsOf(String(s.value ?? '').replace(/^eItem_/i, '')).join(' ') || 'chosen'} collectibles`,
  narrative: s => `the narrative sight points ${s.value ? `named ${s.value}` : 'it names'}`,
  prefab: () => 'the prefabs it names', children: () => 'the pieces fixed to them',
  chosen: () => 'what stands in a volume the script picks as it runs', area: s => chooserWords({ ...s, pick: 'all' }),
};
const article = words => `${/^[aeiou]/i.test(words) ? 'an' : 'a'} ${words}`;
// the noun of what a group of choosers takes: the words their archetypes share, with the class's noun
function nounOfGroups(groups, targets) {
  const selects = groups.map(g => g.select);
  const classOf = s => (s.by === 'class' ? [].concat(s.value)[0] : s.by === 'filter' ? s.fields?.class ?? null : null);
  const classes = [...new Set(targets.map(a => a.cls).filter(Boolean))].map(nounOf);
  const asked = selects.map(classOf);
  const classNoun = classes.length && classes.every(c => c === classes[0]) ? classes[0]
    : asked.every(c => c && nounOf(c) === nounOf(asked[0])) ? nounOf(asked[0]) : selects.every(s => s.by === 'archetype') ? 'piece' : 'actor';
  const byArchetype = selects.every(s => s.by === 'archetype');
  const archetypes = [...new Set(selects.map(s => lastPart(s.value)))], words = byArchetype ? commonWords(archetypes) : [];
  const kinds = selects.some(s => s.by === 'name') ? 1 : distinctOf(groups).length;
  // (kinds that share no words: "piece of 7 kinds"; a class's noun among the words goes last: a ladder vehicle archetype
  // is a vehicle ladder)
  if (!words.length) return kinds > 1 ? `${classNoun} of ${kinds} kinds` : classNoun;
  const own = classNoun.split(' '), rest = words.filter(w => !own.includes(w));
  return own.every(w => words.includes(w.toLowerCase())) ? [...rest, classNoun].join(' ') : `${words.join(' ')} ${classNoun}`;
}
// a change's choosers that look for different things (by what and for what: two in different areas are one)
const distinctOf = groups => [...new Map(groups.map(g => [JSON.stringify([g.select.by, g.select.value ?? null, g.select.fields ?? null]), g])).values()];
// what one chooser looks for, as part of a list: "every Meld canister", "every sight point on the layer Meld",
// "everything tagged Overseer"
function phraseOf(g) {
  const s = g.select;
  if (s.by === 'layer') return `everything on the layer ${s.value}`;
  if (s.by === 'tag') return `everything tagged ${s.value}`;
  if (s.by === 'all') return 'every actor';
  const extra = s.by === 'filter' ? `${s.fields?.layer ? ` on the layer ${s.fields.layer}` : ''}${s.fields?.tag ? ` tagged ${s.fields.tag}` : ''}` : '';
  return `every ${nounOfGroups([g], g.matches)}${extra}`;
}
// one of what a list phrase names: "a Meld canister", "anything on the layer Meld"
const oneOfPhrase = p => (p.startsWith('everything') ? p.replace(/^everything/, 'anything') : article(p.replace(/^every /, '')));
// the plural of a noun that may carry "of 7 kinds"
const nounsOfKind = noun => noun.replace(/^(.*?)( of \d+ kinds)?$/, (m, head, kinds = '') => `${nounsOf(head)}${kinds}`);
// where its choosers look, when every one looks in an area: " in area 11", " in areas 1 and 2" (" in each of 2 rework
// areas" for a list read at First in each)
function whereOf(groups, each = false) {
  const areas = [...new Set(groups.map(g => g.select.area).filter(Boolean))];
  if (!areas.length || groups.some(g => !g.select.area)) return '';
  if (areas.length === 1) return ` in ${areaName(areas[0])}`;
  if (each) return ` in each of ${areas.length} rework areas`;
  const labels = areas.map(areaName), numbers = labels.map(l => /^area (\d+)$/.exec(l)?.[1]);
  return numbers.every(Boolean) ? ` in areas ${joined(numbers.sort((a, b) => a - b))}` : ` in ${joined(labels)}`;
}
/** What a change acts on, in words, for its sentence: { object (the verb's object and the sentence's subject:
 *  "every metal fence piece", "13 pieces by name", "one dumpster piece in each of 2 rework areas"), one (whether
 *  `object` takes a singular verb), pron ('it' or 'them', for `object`), any (one of them: "a barrel piece", for "when
 *  ... is destroyed") and anyOne (whether `any` takes a singular verb), counted (the count and noun, "2 ladders", or
 *  `object` where there is no count), countedOne, countedPron, noun, where (" in area 11", or ''), how ('by kind', 'by
 *  name', 'by layer', 'by tag', 'every actor', 'one of a list', 'as it runs' or null) }. `result`: targetsOf's. */
export function whoOf(change, result) {
  const groups = result?.groups ?? [], targets = result?.targets ?? [];
  const selects = groups.map(g => g.select);
  const plain = (object, one, how, extra = {}) => ({ object, one, pron: one ? 'it' : 'them', any: object, anyOne: one, counted: object,
                                                    countedOne: one, countedPron: one ? 'it' : 'them', noun: null, where: '', how, ...extra });
  if (!selects.length) return plain('it', true, null);
  if (groups.some(g => g.unknown)) {
    const words = joined([...new Set(groups.map(g => (g.unknown ? UNKNOWN_WORDS[g.unknown]?.(g.select) ?? 'what it chooses as it runs' : chooserWords(g.select))))]);
    return plain(words, /^(every|everything|what) /.test(words) && !/ and /.test(words), 'as it runs');
  }
  const noun = nounOfGroups(groups, targets), where = whereOf(groups, groups.every(g => g.oneOf));
  if (selects.every(s => s.by === 'name')) {
    const n = selects.length, own = selects.some(s => s.own);
    const words = own ? `the level's own ${n === 1 ? noun : nounsOfKind(noun)} ${joined(selects.map(s => s.value))}` : `${counted(n, noun)} by name`;
    return plain(words, n === 1, 'by name', { noun, any: n === 1 ? words : `one of ${words}`, anyOne: true });
  }
  if (groups.every(g => g.oneOf)) {
    const found = groups.reduce((m, g) => m + g.matches.length, 0);
    const words = where.startsWith(' in each') || groups.length === 1 ? `one ${noun}${where}` : `one of the ${nounsOfKind(noun)}${where}`;
    return plain(words, true, 'one of a list', { noun, where, found });
  }
  const single = distinctOf(groups).length === 1, first = selects[0];
  const layer = single && first.by === 'layer' ? ` on the layer ${first.value}` : '', tag = single && first.by === 'tag' ? ` tagged ${first.value}` : '';
  const n = result?.count ?? null, rest = `${layer}${tag}${where}`;
  const how = selects.some(s => ['archetype', 'class', 'filter'].includes(s.by)) ? 'by kind' : layer ? 'by layer' : tag ? 'by tag' : 'every actor';
  // (none found: the words say what it looks for, the count says none)
  const some = n === null || n === 0 ? `every ${noun}${rest}` : `${counted(n, noun)}${rest}`, someOne = n === null || n <= 1;
  // (choosers that look for things that share no name: up to three named one by one, "every alien bomb piece and every
  // Meld canister"; more counted, "48 pieces of 7 kinds", or "pieces of 7 kinds" where none is found)
  const phrases = / of \d+ kinds$/.test(noun) ? [...new Set(distinctOf(groups).map(phraseOf))] : [];
  if (phrases.length && phrases.length <= 3) {
    const words = `${joined(phrases)}${where}`;
    return { object: words, one: false, pron: 'them', any: `${phrases.map(oneOfPhrase).join(' or ')}${where}`, anyOne: true, counted: words,
             countedOne: false, countedPron: 'them', noun, where, how };
  }
  if (/ of \d+ kinds$/.test(noun) && n !== null) {
    const kinds = n ? some : `${nounsOfKind(noun)}${rest}`, one = n === 1;
    return { object: kinds, one, pron: one ? 'it' : 'them', any: `one of ${kinds}`, anyOne: true, counted: kinds, countedOne: one,
             countedPron: one ? 'it' : 'them', noun, where, how };
  }
  return { object: `every ${noun}${rest}`, one: true, pron: 'it', any: `${article(noun)}${rest}`, anyOne: true, counted: some, countedOne: someOne,
           countedPron: someOne ? 'it' : 'them', noun, where, how };
}

// ---------------------------------------------------------------- the words' templates
const TRIGGERS = { Destroyed: 'destroyed', Damaged: 'damaged' };
const triggerOf = values => TRIGGERS[values?.EventTrigger ?? 'Damaged'] ?? 'damaged';
// the level's own actors an op names, in words, and whether they take a singular verb: each destruction event's
// block ("its hidden cover block", where a change merged of several names one each), one named, several. A part the
// project deletes (partsNow's piecesGone) is named as Long War made it: the change's sentence says what it did.
function namesOf(change, parts) {
  const names = change?.names ?? [], pieces = [...(parts?.pieces ?? []), ...(parts?.piecesGone ?? [])];
  if (!names.length) return { words: 'an actor of the level', one: true };
  const kinds = names.map(n => pieces.find(p => lower(p.name) === lower(n))).filter(Boolean).map(p => kindWords(p.kind, 1, p.hidden));
  const kind = kinds.length === names.length && new Set(kinds).size === 1 ? kinds[0] : null;
  if (kind && names.length > 1 && (change.merged ?? 1) === names.length) return { words: `its ${kind}`, one: true };
  if (kind) return names.length === 1 ? { words: `the level's ${kind} ${names[0]}`, one: true } : { words: `${names.length} ${nounsOf(kind)} of the level`, one: false };
  return { words: joined(names), one: names.length === 1 };
}
const flagValue = v => (v === 'SET_TRUE' || v === true ? true : v === 'SET_FALSE' || v === false ? false : null);
// Set Cover's members in words (F-367: climb over is written only where climb onto is, and then as its own member says)
function coverFlags(values = {}, one = true) {
  const out = [], on = k => flagValue(values[k]), s = (a, b) => (one ? a : b);
  const force = { SET_HIGH: 'high cover', SET_LOW: 'low cover', SET_DEFAULT: 'the cover its shape gives' };
  if (force[values.CoverForceFlag]) out.push(`${s('gives', 'give')} ${force[values.CoverForceFlag]}`);
  if (force[values.CoverIgnoreFlag]) out.push(values.CoverIgnoreFlag === 'SET_DEFAULT' ? `${s('ignores', 'ignore')} none of its cover` : `${s('gives', 'give')} no ${force[values.CoverIgnoreFlag]}`);
  if (on('bAlwaysConsiderForCover') !== null) out.push(on('bAlwaysConsiderForCover') ? `always ${s('counts', 'count')} for cover` : `${s('counts', 'count')} for cover by its shape`);
  if (on('bIgnoreForCover') !== null) out.push(on('bIgnoreForCover') ? `${s('gives', 'give')} no cover` : `${s('gives', 'give')} cover`);
  if (on('bCanClimbOnto') !== null) out.push(`${on('bCanClimbOnto') ? s('can', 'can') : 'can\'t'} be climbed onto`, `${on('bCanClimbOver') ? 'can' : 'can\'t'} be climbed over`);
  if (on('bCanStepUpOn') !== null) out.push(`${on('bCanStepUpOn') ? 'can' : 'can\'t'} be stepped up on`);
  if (on('bBlockUnitVisibility') !== null) out.push(on('bBlockUnitVisibility') ? `${s('blocks', 'block')} sight` : `${s('stops', 'stop')} blocking sight`);
  if (on('bPathColliding') !== null) out.push(on('bPathColliding') ? `${s('blocks', 'block')} the way` : `${s('lets', 'let')} units walk through`);
  return out;
}
function collisionFlags(values = {}, one = true) {
  const out = [], on = k => flagValue(values[k]), s = (a, b) => (one ? a : b);
  if (on('bPathColliding') !== null) out.push(on('bPathColliding') ? `${s('blocks', 'block')} the way` : `${s('lets', 'let')} units walk through`);
  if (on('bCanStepUpOn') !== null) out.push(`${on('bCanStepUpOn') ? 'can' : 'can\'t'} be stepped up on`);
  if (on('bCollideComplex') !== null) out.push(`${s('collides', 'collide')} by ${on('bCollideComplex') ? 'its mesh' : 'its simple shape'}`);
  if (on('bNoEncroachCheck') !== null || on('bPhysRigidBodyOutOfWorldCheck') !== null) out.push(`${s('changes', 'change')} its physics checks`);
  return out;
}
const COLLISIONS = { COLLIDE_NoCollision: ['collides with nothing', 'collide with nothing'], COLLIDE_BlockAll: ['blocks everything', 'block everything'],
                     COLLIDE_BlockWeapons: ['blocks shots only', 'block shots only'], COLLIDE_TouchAll: ['blocks nothing', 'block nothing'],
                     COLLIDE_TouchWeapons: ['blocks nothing', 'block nothing'], COLLIDE_BlockAllButWeapons: ['blocks all but shots', 'block all but shots'],
                     COLLIDE_TouchAllButWeapons: ['blocks nothing', 'block nothing'], COLLIDE_BlockWeaponsKickable: ['blocks shots', 'block shots'],
                     COLLIDE_CustomDefault: ['collides as it was made to', 'collide as they were made to'] };
const verb = (one, a, b) => (one ? a : b);
const place = v => (Array.isArray(v) ? v.map(n => Math.round(n)).join(', ') : null);
// where Set Actor Location puts its targets, and whether it turns them (F-367: with no bSetRotation saved false, its
// turn is set too: to its RotationValue, which is 0, 0, 0 where the op saves none, so the target stands square to the
// map; said only where the target stays in play, a turn under the map being of no use to anyone)
function moveWords(values = {}, one = true) {
  const to = values['link Location'] ?? (values.bSetLocation === false ? null : values.LocationValue ?? [0, 0, 0]);
  const away = Array.isArray(to) && to[0] === 0 && to[1] === 0 && to[2] < 0;
  const where = to === 'computed' ? 'to a place the script works out'
    : Array.isArray(to) ? `to ${place(to)}${away ? ', under the map, out of play' : ''}` : 'where it is';
  const turn = values.bSetRotation === false || away ? ''
    : values.RotationValue || values['link Rotation'] ? `, and sets ${one ? 'its' : 'their'} turn`
      : `, and turns ${one ? 'it' : 'them'} square to the map (rotation 0, 0, 0)`;
  return `${where}${turn}`;
}
const nearOne = s => Array.isArray(s) && s.every(x => Math.abs(x - 1) < 0.01);
const exactlyOne = s => Array.isArray(s) && s.every(x => x === 1);
// the destruction events' start: "When one dumpster piece in each of 2 rework areas is destroyed, "
const when = (w, values) => `When ${w.any} ${verb(w.anyOne, 'is', 'are')} ${triggerOf(values)}, `;
// what a destruction event (Add Destructible Actor Event, by its EventType) has its target do: [one, several]
const EVENT_DOES = {
  PlaySoundCue: v => [`plays a sound${v.Sound ? ` (${lastPart(v.Sound)})` : ''}`, `play a sound${v.Sound ? ` (${lastPart(v.Sound)})` : ''}`],
  PlayEffectCue: () => ['shows an effect', 'show an effect'],
  RadialDamage: v => [`explodes${v.DamageRadius ? `, ${Math.round(v.DamageRadius)} across` : ''}`, `explode${v.DamageRadius ? `, ${Math.round(v.DamageRadius)} across` : ''}`],
  DamageOverTime: () => ['burns for some turns', 'burn for some turns'], SwapStaticMesh: () => ['takes another mesh', 'take another mesh'],
  ToggleEffect: () => ['switches an effect', 'switch an effect'],
  RemoteEvent: v => [`calls the map's script${v.RemoteEvent ? ` (${v.RemoteEvent})` : ''}`, `call the map's script${v.RemoteEvent ? ` (${v.RemoteEvent})` : ''}`],
};
// what the destruction events a change adds have their target do (its own and those it adds as well: `also`), joined
function eventsDo(values, one) {
  const events = [values, ...(values?.also ?? []).filter(a => a.action === 'AddDestructibleActorEvent').map(a => a.values ?? {})];
  return joined([...new Set(events.map(v => EVENT_DOES[v.EventType]?.(v)?.[one ? 0 : 1]).filter(Boolean))]);
}
const eventSentence = ({ who: w, values }) => `${when(w, values)}${w.anyOne ? 'it' : 'they'} ${eventsDo(values, w.anyOne) || verb(w.anyOne, 'does what the event says', 'do what the event says')}`;

/** The sentence templates, keyed by the action table's words keys (patch_actions.json's `words` and `wordsBy`): each a
 *  function of a context { change, values, who (whoOf's), parts (partsOf's of the change's level) } giving a change's
 *  sentence, or, for an op that changes nothing in the world (a chooser, a loop, a list, a log, an event), of { op,
 *  select } giving its step's words. Every key of the table has one (patch_rules_test.mjs holds it). */
export const WORDS = {
  // actions: what a change does
  'sight-off': ({ who: w }) => `${w.object} ${verb(w.one, 'stops', 'stop')} blocking sight`,
  'sight-on': ({ who: w }) => `${w.object} ${verb(w.one, 'blocks', 'block')} sight`,
  'cover-flags': ({ who: w, values }) => `${w.object} ${joined(coverFlags(values, w.one)) || verb(w.one, 'keeps its cover', 'keep their cover')}`,
  'collision-flags': ({ who: w, values }) => `${w.object} ${joined(collisionFlags(values, w.one)) || verb(w.one, 'keeps its collision', 'keep their collision')}`,
  collision: ({ who: w, values }) => `${w.object} ${(COLLISIONS[values?.CollisionType ?? 'COLLIDE_CustomDefault'] ?? ['collides another way', 'collide another way'])[w.one ? 0 : 1]}`,
  'cutaway-flags': ({ who: w, values }) => `${w.object} ${flagValue(values?.HideableWhenBlockingObjectOfInterest) === false ? verb(w.one, 'stays', 'stay') : verb(w.one, 'fades', 'fade')} when in the camera's way`
    + `${flagValue(values?.bIgnoreFor3DCursorCollision) === true ? ', and the cursor passes through' : ''}`,
  'cutaway-flags-tint': ({ who: w, values }) => `${w.object} ${flagValue(values?.HideableWhenBlockingObjectOfInterest) === false ? verb(w.one, 'stays', 'stay') : verb(w.one, 'fades', 'fade')} when in the camera's way, and ${verb(w.one, 'is', 'are')} tinted`,
  remove: ({ who: w }) => `Removes ${w.object}`,
  hide: ({ who: w }) => `Hides ${w.object}`,
  show: ({ who: w }) => `Shows ${w.object}`,
  scale: ({ who: w, values }) => {
    const s = values?.DrawScale3D;
    if (exactlyOne(s)) return `Sets ${w.counted} to ${w.countedOne ? 'its' : 'their'} own size anew`;
    if (nearOne(s) && /\bladder$/.test(w.noun ?? '')) return `Stretches ${w.counted} a little so the game links ${w.countedPron} again`;
    return nearOne(s) ? `Stretches ${w.object} a little` : `Sizes ${w.object} to ${Array.isArray(s) ? s.map(x => Math.round(x * 1000) / 1000).join(' × ') : 'another size'}`;
  },
  move: ({ who: w, values }) => `Moves ${w.object} ${moveWords(values, w.one)}`,
  tint: ({ who: w }) => `Tints ${w.object}`,
  'tint-children': ({ who: w }) => `Gives the pieces fixed to ${w.object} ${w.one ? 'its' : 'their'} tint`,
  'swap-mesh': ({ who: w, values }) => `Gives ${w.object} another mesh${values?.PathToMesh ? ` (${lastPart(values.PathToMesh)})` : ''}`,
  repair: ({ who: w }) => `Mends ${w.object}`,
  toughness: ({ who: w, values }) => `${w.object} ${verb(w.one, 'takes', 'take')} damage as ${values?.Toughness ? `${lastPart(values.Toughness).replace(/^Toughness_/i, '').replace(/_/g, ' ').toLowerCase()} does` : 'another toughness does'}`,
  'attach-child': ({ who: w, change, parts }) => `Fixes ${namesOf(change, parts).words} to ${w.object}, so they break together`,
  'detach-children': ({ who: w }) => `Frees the pieces fixed to ${w.object}`,
  'unlink-from-walls': ({ who: w }) => `${w.object} no longer ${verb(w.one, 'breaks', 'break')} when a wall or window beside ${w.pron} breaks`,
  'clean-fires': ({ who: w }) => `Puts out the fires and their lights${w.where || (w.how === 'as it runs' ? ' in a volume the script picks as it runs' : '')}`,
  // (F-367: it switches the events off, never tests DamageOverTime; the events it adds as well say what is done instead)
  'clear-destruction-events': ({ who: w, values }) => {
    const what = [['PlayEffectCue', 'showing an effect'], ['PlaySoundCue', 'playing a sound'], ['RadialDamage', 'exploding'],
                  ['SwapStaticMesh', 'taking another mesh'], ['ToggleEffect', 'switching an effect']].filter(([k]) => values?.[k] === true).map(([, v]) => v);
    const now = eventsDo({ also: values?.also }, w.one), trigger = triggerOf(values);
    if (now) return `Replaces what ${w.object} ${verb(w.one, 'does', 'do')} when ${trigger}: ${w.one ? 'it' : 'they'} now ${now}`;
    return what.length ? `Stops ${w.object} ${joined(what).replace(/ and ([^,]*)$/, ' or $1')} when ${trigger}`
      : `Switches off what ${w.object} ${verb(w.one, 'does', 'do')} when ${trigger}`;
  },
  'remove-narrative': ({ who: w }) => `Removes ${w.object}: nothing is said when they are seen`,
  'hide-pod-abductees': () => 'Hides the abductees the alien pods stand with',
  'lights-off': ({ who: w }) => `Switches off ${w.object}`,
  'sounds-off': ({ who: w }) => `Silences ${w.object}`,
  explode: ({ values }) => `Sets off an explosion at ${place(values?.Location) ?? 'a place the script works out'}${values?.Radius ? `, ${values.Radius} across` : ''}: what it breaks is seen only in the battle`,
  'rebuild-tiles': () => 'Works out the map\'s tiles again: what that changes is seen only in the battle',
  // a destruction event added to the targets (Add Destructible Actor Event, by its EventType; F-367: one that saves no
  // trigger acts when they are damaged)
  'destruction-event': eventSentence, 'sound-with': eventSentence, 'effect-with': eventSentence, 'explode-with': eventSentence,
  'burn-with': eventSentence, 'event-with': eventSentence, 'swap-mesh-with': eventSentence, 'toggle-effect-with': eventSentence,
  'destroy-with': ({ who: w, values, change, parts }) => {
    const n = namesOf(change, parts), more = eventsDo({ also: values?.also }, w.anyOne);
    return `${when(w, values)}${n.words} ${verb(n.one, 'goes', 'go')} with ${w.anyOne ? 'it' : 'them'}${more ? `, and ${w.anyOne ? 'it' : 'they'} ${more}` : ''}`;
  },
  'hide-with': ({ who: w, values, change, parts }) => {
    const n = namesOf(change, parts), more = eventsDo({ also: values?.also }, w.anyOne);
    return `${when(w, values)}${n.words} ${verb(n.one, 'is', 'are')} hidden${more ? `, and ${w.anyOne ? 'it' : 'they'} ${more}` : ''}`;
  },
  nothing: ({ who: w, values }) => `${when(w, values)}nothing happens that the game shows`,
  // a step of a change that changes nothing in the world (its op's words among the panel's steps)
  choose: ({ select }) => (select ? `finds ${chooserWords(select)}` : 'finds actors'),
  'choose-volumes': () => 'finds the volumes an actor stands in',
  'pick-from-list': ({ select }) => (select && ONE_OF.has(select.pick) ? `takes ${select.pick === 'first' ? 'the first' : select.pick === 'last' ? 'the last' : 'one'} of the list`
    : 'takes each of the list in turn'),
  add: () => 'counts them', loop: () => 'for each one', copy: () => 'copies a value', log: () => 'writes a line in the game\'s log',
  'read-names': () => 'reads their names', 'read-tint': () => 'reads a tint', 'read-place': () => 'reads a place',
  'random-tint': () => 'picks a tint at random', 'vector-split': () => 'splits a place into its parts', 'vector-join': () => 'makes a place of its parts',
  'read-config': () => 'reads Long War\'s settings', 'commit-map-change': () => 'changes the map', 'load-content': () => 'loads content',
  'stream-levels': () => 'streams levels in', 'wait-for-battle': () => 'waits for the battle to start', 'test-actor': () => 'tests an actor',
  compare: () => 'tests a value', 'second-wave-option': () => 'takes a way by a Second Wave option',
  'level-loaded': () => 'as the map loads', 'remote-event': () => 'when the map\'s script calls it', 'sight-point-seen': () => 'when a sight point is seen',
};
/** What one chooser looks for, in words (the panel's Touches and the steps): "every ARC_MetalFence", "XComLevelActor_44
 *  by name", "every ARC_Dumpster_A in area 0, the first of them". */
export function chooserWords(s) {
  const area = s.area === 'chosen' ? ' in a volume chosen as it runs' : s.area ? ` in ${areaName(s.area)}` : Object.hasOwn(s, 'area') ? ' in no volume' : '';
  const value = Array.isArray(s.value) ? s.value.join(' or ') : s.value;
  const filter = () => Object.entries(s.fields ?? {}).filter(([, v]) => v)
    .map(([k, v]) => (k === 'layer' ? `on the layer ${v}` : k === 'tag' ? `tagged ${v}` : v)).join(' ') || 'actor';
  const by = { name: () => `${value} by name`, archetype: () => `every ${value}`, class: () => `every ${value}`, layer: () => `everything on the layer ${value}`,
               tag: () => `everything tagged ${value}`, all: () => 'every actor', filter: () => `every ${filter()}`,
               collectible: () => `the ${value} collectibles`, narrative: () => `the narrative sight points ${value}`, prefab: () => 'the prefabs it names',
               children: () => 'the pieces fixed to it' }[s.by];
  const pick = s.pick === 'first' ? ', the first of them' : s.pick === 'last' ? ', the last of them' : s.pick === 'random' ? ', one at random'
    : s.pick === 'index' ? ', one by its place in the list' : '';
  return `${by ? by() : 'actors'}${area}${pick}`;
}

/** A change in words: { sentence (one, from WORDS by its words key, with its count and choosers), comment (the
 *  author's, or null), count (how many it acts on, or null), countWords (the list's count: "9", "one of 6", "2 of 6", or
 *  "" where it can't be told), touches ([{ words, count }]: what each chooser finds), how (how it chooses, in a line,
 *  or null), outside (rule 9's line, or null), unreworked (the targets rule 9 leaves unchanged) }. `result`:
 *  targetsOf's; `parts`: partsOf's of its level; `cubes`: reworkCubes' of the record's levels. */
export function changeWords(change, result, { parts = null, cubes = [] } = {}) {
  const who = whoOf(change, result), template = WORDS[change?.words];
  const text = template ? template({ change, values: change?.values ?? {}, who, parts }) : `${opTitle(change?.id)} acts on ${who.object}`;
  const known = change?.knownEnd !== false, n = known ? result?.count ?? null : null;
  const found = (result?.groups ?? []).reduce((m, g) => m + g.matches.length, 0);
  const countWords = n === null ? '' : result.oneOf ? (n === 1 ? `one of ${found}` : `${n} of ${found}`) : String(n);
  const touches = (result?.groups ?? []).map(g => ({ words: g.select.own ? `its own ${g.select.value}` : chooserWords(g.select), count: g.unknown ? null : g.matches.length }));
  let outside = null, left = [];
  if (known && TILE_ACTIONS.has(change?.action) && result?.targets?.length) {
    left = unreworked(result.targets, cubes);
    const all = result.targets.length;
    if (left.length) outside = `${left.length === all ? (all === 1 ? 'It lies' : `All ${all} lie`) : `${left.length} of ${all} lie`} in no rework area: unchanged in the game, which keeps the map's baked tiles there.`;
  }
  const how = !known ? 'What it leaves is seen only in the battle: the editor counts nothing.'
    : result && !result.counted && result.groups.every(g => !g.unknown) ? 'What it acts on is found as the battle runs: the editor counts nothing.'
    : { 'by kind': 'Chosen by kind: a copy the project makes of one is changed too.', 'by name': 'Chosen by name: a copy the project makes is not.',
        'one of a list': 'The game takes the first it finds, which the editor can\'t tell: each it could be is outlined.',
        'as it runs': 'What it takes is found as the battle runs: the editor counts nothing.' }[who.how] ?? null;
  const none = n === 0 ? 'Nothing the editor shows of this map matches it.' : null;
  return { sentence: sentence(text.trim()), comment: change?.comment ?? null, count: n, countWords, touches, how, none, outside, unreworked: left };
}
// ---------------------------------------------------------------- a change off (the patch levels plan, Part E)
// What a change's targets are, said as what stays when it is off: "the metal fence pieces" (a plural that names them),
// "the ladder it names", or "what it acts on" where the editor can't name them; `one` whether it takes a singular verb.
function theOf(w) {
  if (w.how === 'as it runs' || !w.noun) return { words: 'what it acts on', one: true };
  if (w.how === 'by name') return w.one ? { words: `the ${w.noun} it names`, one: true } : { words: `the ${nounsOfKind(w.noun)} it names`, one: false };
  return { words: `the ${nounsOfKind(w.noun)}${w.where ?? ''}`, one: false };
}
/** What the game then does where a change is off, by the action table's words keys (OFF_WORDS[key] of { the (theOf's),
 *  who (whoOf's), values, change, parts, named (the words of the level's actors its ops name, where the caller gives
 *  them: keptWords) }): what stays as Firaxis built it, a clause after "Off: ". A key with none says the map is left as
 *  it was there. */
export const OFF_WORDS = {
  'sight-off': ({ the: t }) => `${t.words} ${verb(t.one, 'blocks', 'block')} sight as Firaxis built ${t.one ? 'it' : 'them'}`,
  'sight-on': ({ the: t }) => `${t.words} ${verb(t.one, 'lets', 'let')} sight through as Firaxis built ${t.one ? 'it' : 'them'}`,
  'cover-flags': ({ the: t }) => `${t.words} ${verb(t.one, 'gives', 'give')} the cover Firaxis gave ${t.one ? 'it' : 'them'}`,
  'collision-flags': ({ the: t }) => `${t.words} ${verb(t.one, 'collides', 'collide')} as Firaxis built ${t.one ? 'it' : 'them'}`,
  collision: ({ the: t }) => `${t.words} ${verb(t.one, 'collides', 'collide')} as Firaxis built ${t.one ? 'it' : 'them'}`,
  'cutaway-flags': ({ the: t }) => `${t.words} ${verb(t.one, 'fades', 'fade')} in the camera's way as Firaxis made ${t.one ? 'it' : 'them'}`,
  'cutaway-flags-tint': ({ the: t }) => `${t.words} ${verb(t.one, 'looks', 'look')} as Firaxis made ${t.one ? 'it' : 'them'}`,
  remove: ({ the: t }) => `${t.words} ${verb(t.one, 'stays', 'stay')} in the battle`,
  hide: ({ the: t }) => `${t.words} ${verb(t.one, 'stays', 'stay')} in sight`,
  show: ({ the: t }) => `${t.words} ${verb(t.one, 'stays', 'stay')} hidden`,
  scale: ({ the: t }) => `${t.words} ${verb(t.one, 'keeps', 'keep')} the size the map gives ${t.one ? 'it' : 'them'}`,
  move: ({ the: t }) => `${t.words} ${verb(t.one, 'stays', 'stay')} where the map has ${t.one ? 'it' : 'them'}`,
  tint: ({ the: t }) => `${t.words} ${verb(t.one, 'keeps', 'keep')} ${t.one ? 'its' : 'their'} own colour`,
  'tint-children': ({ the: t }) => `the pieces fixed to ${t.words} keep their own colour`,
  'swap-mesh': ({ the: t }) => `${t.words} ${verb(t.one, 'keeps', 'keep')} ${t.one ? 'its' : 'their'} own mesh`,
  repair: ({ the: t }) => `${t.words} ${verb(t.one, 'stays', 'stay')} as the map has ${t.one ? 'it' : 'them'}`,
  toughness: ({ the: t }) => `${t.words} ${verb(t.one, 'takes', 'take')} damage as Firaxis made ${t.one ? 'it' : 'them'}`,
  'attach-child': () => 'the pieces it fixes together break on their own, as Firaxis built them',
  'detach-children': ({ the: t }) => `the pieces fixed to ${t.words} stay fixed`,
  'unlink-from-walls': ({ the: t }) => `${t.words} ${verb(t.one, 'breaks', 'break')} when a wall or window beside ${t.one ? 'it' : 'them'} breaks, as Firaxis built ${t.one ? 'it' : 'them'}`,
  'clean-fires': () => 'the fires there keep burning, with their lights',
  'clear-destruction-events': ({ the: t, values }) => `${t.words} ${verb(t.one, 'does', 'do')} what Firaxis made ${t.one ? 'it' : 'them'} do when ${triggerOf(values)}`,
  'remove-narrative': () => 'the narrative sight points stay, and what they say is said when they are seen',
  'hide-pod-abductees': () => 'the abductees stand with the alien pods',
  'lights-off': ({ the: t }) => `${t.words} ${verb(t.one, 'stays', 'stay')} on`,
  'sounds-off': ({ the: t }) => `${t.words} ${verb(t.one, 'keeps', 'keep')} playing`,
  explode: () => 'no explosion is set off there',
  'destroy-with': ({ who: w, values, change, parts, named }) => { const n = named ?? namesOf(change, parts); return `${n.words} ${verb(n.one, 'stays', 'stay')} when ${w.any} ${verb(w.anyOne, 'is', 'are')} ${triggerOf(values)}`; },
  'hide-with': ({ who: w, values, change, parts, named }) => { const n = named ?? namesOf(change, parts); return `${n.words} ${verb(n.one, 'stays', 'stay')} in sight when ${w.any} ${verb(w.anyOne, 'is', 'are')} ${triggerOf(values)}`; },
};
for (const key of ['destruction-event', 'sound-with', 'effect-with', 'explode-with', 'burn-with', 'event-with', 'swap-mesh-with', 'toggle-effect-with']) {
  OFF_WORDS[key] = ({ the: t, values }) => `${t.words} ${verb(t.one, 'does', 'do')} only what Firaxis made ${t.one ? 'it' : 'them'} do when ${triggerOf(values)}`;
}
/** The one sentence a change off says, what the game then does ("Off: the metal fence pieces block sight as Firaxis
 *  built them."), from its words key (OFF_WORDS), else "Off: the map is left as it was here."; a script off as a whole
 *  (`change` null) says that none of it runs. `result`: targetsOf's; `parts`: partsOf's of its level; `named`: the
 *  words for the level's actors its ops name ({ words, one }), in place of their names. */
export function offWords(change, result, { parts = null, named = null } = {}) {
  if (!change) return 'Off: none of its script runs as the map loads, and the level brings its parts alone.';
  const template = OFF_WORDS[change.words];
  const who = whoOf(change, result);
  const text = template ? template({ the: theOf(who), who, values: change.values ?? {}, change, parts, named }) : 'the map is left as it was here';
  return `Off: ${text}.`;
}
/** What a change's tick and its panel's On and Off show (Part E): { off (whether the variant runs it no more), can
 *  (whether its tick switches it), why (one sentence where something else than its own switch takes it off or keeps
 *  its tick dimmed, else null), by ('cleared', 'level', 'script', 'whole', 'needs', 'skip' or null: what takes it off
 *  or holds it) }. `id`: a change's id, or 'script' for the script as a whole (a script read as one has that tick only:
 *  rule 4). `own`: the level's record of the project's `patches`; `cleared`: Clear map's reason, in words, while every
 *  level is off (rule 6), else null; `need`: needs' record of it (rules 1 and 2: it goes with a part or area the
 *  project deletes), else null. */
export function changeSwitch(script, id, own = null, { cleared = null, need = null } = {}) {
  const scriptOff = own?.script === false;
  if (cleared) return { off: true, can: false, why: cleared, by: 'cleared' };
  if (own?.off) return { off: true, can: false, why: 'The level is off: its tick streams it again, its script as the project switches it', by: 'level' };
  if (id === 'script') return { off: scriptOff, can: true, why: null, by: scriptOff ? 'script' : null };
  if (scriptOff) return { off: true, can: false, why: 'Its script is off: the script\'s tick switches it on again', by: 'script' };
  if (script?.whole) return { off: false, can: false, why: `Its script is read as one (${whyWords(script.why)}): it is switched with the script`, by: 'whole' };
  if ((own?.skip ?? []).includes(id)) return { off: true, can: true, why: null, by: 'skip' };
  if (need) return { off: true, can: false, why: needWords(need), by: 'needs' };
  return { off: false, can: true, why: null, by: null };
}
/** The project's `patches` with one switch of `level` set (`what`: 'level' for its tick, 'script' for its script's, or
 *  a change's id; `off` whether it is switched off), its other switches kept: an empty record and an empty skip go
 *  (project.js tidyPatches makes the saved form). */
export function switchedPatches(patches, level, what, off) {
  const next = { ...(patches ?? {}) }, own = { ...(next[level] ?? {}) };
  if (what === 'level') { if (off) own.off = true; else delete own.off; } else if (what === 'script') { if (off) own.script = false; else delete own.script; } else {
    const skip = new Set(own.skip ?? []);
    if (off) skip.add(what); else skip.delete(what);
    if (skip.size) own.skip = [...skip].sort(); else delete own.skip;
  }
  if (Object.keys(own).length) next[level] = own; else delete next[level];
  return next;
}

/** A change's steps (its ops, in the order the script reaches them) in words: [{ op, title, words }]. `actions`: the
 *  action table's classes (its titles and words keys), or null (the titles from the classes' names, no words). */
export function stepWords(change, actions = null) {
  const selects = new Map((change?.selects ?? []).map(s => [s.op, s]));
  const listed = (change?.selects ?? []).find(s => ONE_OF.has(s.pick)) ?? (change?.selects ?? [])[0] ?? null;
  return (change?.ops ?? []).map(op => {
    const entry = actions?.[opClass(op)], key = entry?.words;
    const select = selects.get(op) ?? (key === 'pick-from-list' ? listed : null);
    const words = entry?.role === 'action' || !key || !WORDS[key] ? '' : WORDS[key]({ op, select });
    return { op, title: opTitle(op, actions), words };
  });
}

// ---------------------------------------------------------------- a level in words
const WHY_WHOLE = {
  latent: 'it waits for the battle to start', condition: 'it takes a way by a test', events: 'it runs from more than one event, or from none',
  'unknown-op': 'it uses an op the editor does not know', flow: 'its links do not come apart into changes', unread: 'a part of it could not be read',
};
/** Why a script is read as one change, in words. */
export const whyWords = why => WHY_WHOLE[why] ?? WHY_WHOLE.flow;
/** A level in words: { counts ([[words, n]]: its parts by kind), total, line (the list's: "25 parts · 3 changes"),
 *  script (its script's line), lights (the folded line of its lights, or null) }. `parts`: partsOf's. */
export function levelWords(entry, parts) {
  const counts = kindCounts(parts.pieces).map(([words, n]) => [sentence(words), n]);
  if (parts.areas.length) counts.push([sentence(kindWords('area', parts.areas.length)), parts.areas.length]);
  const total = parts.pieces.length + parts.areas.length, s = entry?.script, changes = s?.changes?.length ?? 0;
  const script = entry?.error ? `Not read: ${entry.error}.` : !s ? 'It has no script: its parts are all it brings.'
    : s.whole ? `Its script is read as one change: ${whyWords(s.why)}.` : changes ? `Its script makes ${plural(changes, 'change')} as the map loads.`
      : 'Its script changes nothing in the map.';
  const lights = parts.lights.length ? `${plural(parts.lights.length, 'working light')}: ${parts.lights.length === 1 ? 'it lights' : 'they light'} nothing in the game` : null;
  return { counts, total, line: `${plural(total, 'part')} · ${!s ? 'no script' : s.whole ? 'its script' : plural(changes, 'change')}`, script, lights };
}
/** The changes of a level's script whose ops name one of its actors (rule 1: a block a destruction event destroys) or
 *  whose choosers look in one of its volumes (rule 2): [change]. */
export function changesNaming(script, name) {
  return (script?.changes ?? []).filter(c => (c.names ?? []).some(n => lower(n) === lower(name)) || (c.areas ?? []).some(n => lower(n) === lower(name)));
}
/** The pieces of a level a rework area's cube holds a part of (rule 3: their tiles are reworked there): [piece]. */
export const piecesIn = (area, parts) => parts.pieces.filter(p => p.box && inCube(p.box, area));

// ---------------------------------------------------------------- the project's edits (the patch levels plan, Part D)
/** Whether a Long War level is off for the variant: every one with the map's pieces or its patch levels cleared
 *  (`dropped`: clear_parts.js patchesDropped, rule 6), else one the project switches off (`patches`: the project's
 *  `patches`, editor_state projectPatches; rule 5). */
export const levelOff = (name, patches = null, dropped = false) => Boolean(dropped) || patches?.[name]?.off === true;
/** Whether a piece of a level is the project's to move, turn and delete: a piece or ladder (no light, no effect) of the
 *  Long War level picked in the Patches view (`level`), while the view is `on` and the level is not `off`. `o`: its
 *  source. Every other test of a streamed piece stays shut (it is never copied, grouped, flagged, broken or sized). */
export function patchEditable(o, { on = false, level = null, off = false } = {}) {
  return Boolean(on && level && !off && o && o.layer === 'stream' && o.stream === level && !o.isLight && !o.isEffect && !o.added);
}
/** A level's area's key in the project's edits (editor_state patchAreas). */
export const areaKey = (level, actor) => `${level}|${actor}`;
/** A rework area as the project has it: `area` (partsOf's) placed and sized by `edit` ({ centre, radius }), its brush's
 *  box (what a volume chooser takes actors by) grown or shrunk about the centre by the same ratio, as the Build's copy
 *  makes it (stream_copy.py area_pose: its own proportions kept); null where the project deletes it ({ deleted: true });
 *  the area itself with no edit. An edited one says `edited`. */
export function areaAs(area, edit) {
  if (!edit) return area;
  if (edit.deleted) return null;
  const k = area.radius > 0 ? edit.radius / area.radius : 1;
  const at = (v, i) => edit.centre[i] + k * (v - area.centre[i]);
  const box = area.box ? { min: area.box.min.map(at), max: area.box.max.map(at) } : null;
  return { ...area, centre: [...edit.centre], radius: edit.radius, box, edited: true };
}
/** A level's parts as the project has them (partsOf's): its areas placed, sized and deleted by `areas` (editor_state
 *  patchAreas), the deleted ones in `areasGone`. */
export function partsAs(parts, level, areas = new Map()) {
  const kept = [], areasGone = [];
  for (const a of parts.areas) {
    const now = areaAs(a, areas.get(areaKey(level, a.actor)));
    if (now) kept.push(now); else areasGone.push(a);
  }
  return { ...parts, areas: kept, areasGone };
}
/** The volumes a level's choosers look in, by their short names, with the brush box a volume chooser takes actors by
 *  (targetsOf's `areas`): its areas as the project has them (partsAs'), and one it deletes as Long War made it, so a
 *  change that chooses by it, which goes off with it (rule 2), still says what it did. */
export const chooserAreas = parts => Object.fromEntries([...(parts?.areasGone ?? []), ...(parts?.areas ?? [])]
  .filter(a => a.box).map(a => [a.name, a.box]));
/** The changes of a level's script that name what the project deletes: one whose ops name a part it deletes (its
 *  `names`: a destruction event's block) or whose chooser looks in an area it deletes (its `areas`): [{ change, parts,
 *  areas, kept, running }] (the short names; `kept`: the other parts of the level its ops name, which the project
 *  keeps). `running`: it keeps running, for its kept parts (rule 1 as played in EXP-141, F-376: every part it no longer
 *  finds is one the project deletes, and it has others), else it goes (needs). `gone`, `areasGone`: Sets of the short
 *  names deleted; `own`: the level's record of the project's `patches` (a change it switches off, or its script off,
 *  names nothing); `pieces`: a Set of the short names of the level's pieces the project keeps (null: every name not
 *  deleted counts as kept). A script read as one tells no names. The compiler's twin: patch_edits.py needs. */
function naming(script, gone, areasGone, own, pieces) {
  if (!script || script.whole || own?.script === false) return [];
  const skip = new Set(own?.skip ?? []), lowered = s => new Set([...s].map(lower));
  const g = lowered(gone), a = lowered(areasGone), here = pieces ? lowered(pieces) : null, out = [];
  for (const change of script.changes ?? []) {
    if (skip.has(change.id)) continue;
    const parts = (change.names ?? []).filter(n => g.has(lower(n))), areas = (change.areas ?? []).filter(n => a.has(lower(n)));
    const kept = (change.names ?? []).filter(n => !g.has(lower(n)) && (!here || here.has(lower(n))));
    if (parts.length || areas.length) out.push({ change, parts, areas, kept, running: Boolean(parts.length && !areas.length && kept.length) });
  }
  return out;
}
/** Rules 1 and 2: the changes of a level's script that go with what the project deletes, each with why (naming's
 *  records): every part its ops name deleted, or an area its chooser looks in; with `kept`, the other parts of the
 *  level it names, which the project keeps and the change, cut whole, no longer runs for either (an area deleted). */
export const needs = (script, gone = new Set(), areasGone = new Set(), own = null, pieces = null) =>
  naming(script, gone, areasGone, own, pieces).filter(n => !n.running);
/** Rule 1's other side: the changes of a level's script whose ops name a part the project deletes and still have parts
 *  it keeps to act for (naming's records with `running`): they keep running, and do nothing for the deleted ones. */
export const runsFor = (script, gone = new Set(), areasGone = new Set(), own = null, pieces = null) =>
  naming(script, gone, areasGone, own, pieces).filter(n => n.running);
/** Rule 3: the pieces of a level (partsNow's: `moved` and `gone` marked) that a rework cube covered as exported
 *  (`before`) and none covers as the project has them (`after`): kept, neither ladders nor moved (the Build reworks a
 *  moved piece's tiles itself). A cube covers a box that lies in it across (x and y, within a unit), as the compiler's
 *  twin has it (patch_edits.py area_needed). */
const holdsAcross = (b, c) => [0, 1].every(k => c.centre[k] - c.radius <= b[k] + 1 && b[k + 3] - 1 <= c.centre[k] + c.radius);
export const areaNeeded = (pieces, before, after) => pieces.filter(p => p.box && p.kind !== 'ladder' && !p.moved && !p.gone
  && before.some(c => holdsAcross(p.box, c)) && !after.some(c => holdsAcross(p.box, c)));
/** The hints of the controls a Long War level's part refuses (the plan's section 7), one sentence each. */
export const PATCH_HINTS = Object.freeze({
  copy: 'A Long War level\'s part isn\'t copied: add your own from the Add panel',
  mirror: 'Not mirrored: a Long War level\'s part is moved, turned or deleted, never mirrored',
  size: 'a Long War level\'s part keeps its own size',
  group: 'A Long War level\'s part isn\'t grouped: it stays a part of its level',
  turnArea: 'A rework area isn\'t turned: the game reads it unturned',
  change: 'A change has no place of its own: it acts where its choosers find their targets',
});
/** A need in words, for the list and the panel (rules 1 and 2; Part E cuts such a change out of the level's copy):
 *  "Off with what it needs: it acts on XComLevelActor_3, which the project deletes. Reset on it in the project's edits
 *  brings the change back too". With `kept`, its first sentence names the parts the change also names that the project
 *  keeps (", so it no longer runs for the kept XComLevelActor_1 either": the level's panel). */
export function needWords(need, { kept = false } = {}) {
  const why = [need.parts.length ? `it acts on ${joined(need.parts)}, which the project deletes` : '',
               need.areas.length ? `it chooses by ${joined(need.areas.map(areaName))}, which the project deletes` : ''].filter(Boolean);
  const what = need.parts.length && need.areas.length ? 'them' : need.parts.length + need.areas.length === 1 ? 'it' : 'them';
  const also = kept && need.kept?.length ? `, so it no longer runs for the kept ${joined(need.kept)} either` : '';
  return `Off with what it needs: ${why.join('; ')}${also}. Reset on ${what} in the project's edits brings the change back too`;
}
/** A change that keeps running with some of the parts it names deleted (runsFor's record), one sentence: "It runs for
 *  XComLevelActor_1, which the project keeps; for XComLevelActor_3, which the project deletes, it does nothing." With
 *  `level`, it is named as one of the level's ("A change of its script acts on XComLevelActor_3, ..."). */
export function runsWords(run, { level = false } = {}) {
  const gone = joined(run.parts), kept = joined(run.kept);
  return level
    ? `A change of its script acts on ${gone}, which the project deletes: it still runs for ${kept}, which the project keeps, and does nothing for ${run.parts.length === 1 ? 'it' : 'them'}.`
    : `It runs for ${kept}, which the project keeps; for ${gone}, which the project deletes, it does nothing.`;
}
/** Rule 1's cost said (and rule 2's): a change cut whole with what it needs (needs' record) no longer runs for the
 *  parts of its level it also names that the project keeps (`need.kept`) either. One sentence naming them and what the
 *  game then does there, from the change's off words where its words key has them ("It also names XComLevelActor_1,
 *  which the project keeps: it stays when one dumpster piece in each of 2 rework areas is destroyed."), else that the
 *  change no longer runs for them; null where it names none the project keeps. `result`: targetsOf's of the change;
 *  `parts`: partsOf's of its level (partsNow's). */
export function keptWords(need, result = null, { parts = null } = {}) {
  const kept = need?.kept ?? [];
  if (!kept.length) return null;
  const one = kept.length === 1, change = { ...need.change, names: kept, merged: kept.length };
  const clause = OFF_WORDS[change.words]
    ? offWords(change, result, { parts, named: { words: one ? 'it' : 'they', one } }).replace(/^Off: /, '').replace(/\.$/, '')
    : `the change no longer runs for ${one ? 'it' : 'them'} either`;
  return `It also names ${joined(kept)}, which the project keeps: ${clause}.`;
}
