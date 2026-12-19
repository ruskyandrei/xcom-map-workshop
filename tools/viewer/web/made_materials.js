// Game materials named on a made piece's zones (the asset library plan, 11.1 as its sections 35, 39 and 41 correct it;
// stage M2's second half): the twin of tools/viewer/made_materials.py, which says what each zone and form is. A wall
// names a face's `surface`, `band` and `trim` (its trims alone) in its `sides` entry ({ base?, trims?, surface?, band?,
// trim? }: `trims` what the face's trims are, 'none' or a side of a look, stage M3b) and its `trim` (every trim and cap
// slot no face's own takes) and `inside` (the faces a break shows) in `materials`; a floor or roof its `top` (with its
// edges) and `underside`; a ground shape its `top` (with its sides).
// A zone is { material: { game: 'Package.Group.Name' }, mapping? }. The checks give null or { code, words }; the cases
// both pass are tests/made_material_cases.json (shared_cases_test.mjs). Pure: it imports asset_refs.js alone.
import { referenceProblem } from './asset_refs.js';

export const KINDS = Object.freeze({ fracWall: 'wall', fracSlab: 'slab', ground: 'ground' });
const FREE_VERSION = { fracWall: 5, fracSlab: 4, ground: 5 };          // made_free.js FREE_VERSION
export const ZONES = Object.freeze({ fracWall: ['trim', 'inside'], fracSlab: ['top', 'underside'], ground: ['top'] });
export const FACE_ZONES = ['surface', 'band', 'trim'];
const FACE_KEYS = ['base', 'trims', ...FACE_ZONES];
/** A face's trims taken away: one flat surface from foot to top (wall_profile.NO_TRIMS). */
export const NO_TRIMS = 'none';
export const LATER = Object.freeze({ fracWall: ['caps', 'ends'], fracSlab: ['edges', 'inside'], ground: ['sides'] });
export const ZONE_ORDER = ['A.surface', 'A.band', 'A.trim', 'B.surface', 'B.band', 'B.trim', 'trim', 'top', 'underside', 'inside', 'caps', 'ends', 'edges', 'sides'];
/** The mapping role a zone's own mapping is read as (uv_mapping.ROLES); a trim takes none. */
export const MAPPING_ROLE = Object.freeze({ surface: 'faces', band: 'faces', top: 'top', underside: 'underside' });
const MODES = ['size', 'fit', 'count'];
const SURFACE_KEYS = ['mode', 'modeV', 'u', 'v', 'turn', 'flipU', 'flipV', 'offsetU', 'offsetV', 'world'];

const record = v => v !== null && typeof v === 'object' && !Array.isArray(v);
const number = v => typeof v === 'number' && Number.isFinite(v);
const problemOf = (code, words) => ({ code, words });

/** Whether a face's value in `sides` is the entry form ({ base?, trims?, surface?, band?, trim? }), not a letter or
 *  { look, side }. */
export const isEntry = v => record(v) && !Object.hasOwn(v, 'look') && !Object.hasOwn(v, 'side');
/** What face X shows: a letter's or { look, side }'s value itself, an entry's base (its own side X where it has none). */
export const faceBase = (v, X) => (isEntry(v) ? (Object.hasOwn(v, 'base') ? v.base : X) : v);
/** A face's named zones, { surface?, band?, trim? } ({} for a letter or { look, side }). */
export const faceZones = v => (isEntry(v) ? Object.fromEntries(FACE_ZONES.filter(k => Object.hasOwn(v, k)).map(k => [k, v[k]])) : {});
/** A wall's faces' trims as its shape reads them ({ face: 'none', a letter or { look, side } }: the numbers' `trims`), the
 *  faces naming none left out; null where none does (made_materials.py trims_of). */
export function trimsOf(sides) {
  if (!record(sides)) return null;
  const out = Object.fromEntries(Object.keys(sides).sort().filter(X => isEntry(sides[X]) && Object.hasOwn(sides[X], 'trims')).map(X => [X, sides[X].trims]));
  return Object.keys(out).length ? out : null;
}
/** What face X's trims are in its `sides` entry: 'none', a letter, { look, side }, or null for those of what it shows. */
export const faceTrims = (sides, X) => (isEntry(sides?.[X]) && Object.hasOwn(sides[X], 'trims') ? sides[X].trims : null);
/** A wall's `sides` as its shape reads them: each face's base, a face showing its own side left out; null for none. */
export function bases(sides) {
  if (!record(sides)) return sides ?? null;
  const out = {};
  for (const [X, v] of Object.entries(sides)) { const b = faceBase(v, X); if (b !== X) out[X] = b; }
  return Object.keys(out).length ? out : null;
}
/** A zone's game material path, or null. */
export const pathOf = entry => (record(entry?.material) && typeof entry.material.game === 'string' ? entry.material.game : null);
/** A zone's material from pictures, { asset, revision }, or null (made_materials.py asset_of). */
export const assetOf = entry => (record(entry?.material) && Object.hasOwn(entry.material, 'asset') && !referenceProblem(entry.material, 'material')
  ? { asset: entry.material.asset, revision: entry.material.revision } : null);

const numbersOf = g => (record(g) && KINDS[g.kind] && record(g[KINDS[g.kind]]) ? g[KINDS[g.kind]] : null);

function baseProblem(v, X, field = 'base') {
  if (v === 'A' || v === 'B' || (field === 'trims' && v === NO_TRIMS)) return null;
  const look = record(v) ? v.look : null;
  const keys = record(v) ? Object.keys(v).sort().join() : '';
  if (keys === 'look,side' && (v.side === 'A' || v.side === 'B') && record(look) && typeof look.mesh === 'string' && look.mesh.includes('.')
      && Number.isInteger(look.measure) && look.measure >= 1 && Object.keys(look).every(k => k === 'mesh' || k === 'measure')) return null;
  if (field === 'trims') return problemOf('face-trims', `face ${X}'s trims are 'none', 'A' or 'B', a side of the wall's own look, or {look: {mesh, measure}, side}, a side of another`);
  return problemOf('face-base', `face ${X}'s base is what it shows: 'A' or 'B', a side of the wall's own look, or {look: {mesh, measure}, side}, a side of another`);
}

// uv_mapping.check's twin for one surface
function surfaceProblem(s, role) {
  if (!record(s) || !MODES.includes(s.mode) || !MODES.includes(s.modeV ?? s.mode)) return `the ${role} surface needs a mode, one of ${MODES.join(', ')}`;
  const extra = Object.keys(s).filter(k => !SURFACE_KEYS.includes(k)).sort();
  if (extra.length) return `the ${role} surface has fields a mapping has not: ${extra.join(', ')}`;
  for (const k of ['u', 'v']) if (!number(s[k]) || s[k] <= 0) return `the ${role} surface needs a positive ${k}`;
  for (const k of ['turn', 'offsetU', 'offsetV']) if (Object.hasOwn(s, k) && !number(s[k])) return `the ${role} surface's ${k} is a number`;
  for (const k of ['flipU', 'flipV', 'world']) if (Object.hasOwn(s, k) && typeof s[k] !== 'boolean') return `the ${role} surface's ${k} is true or false`;
  return null;
}

/** Whether a zone's entry has the module's form: null, or { code, words }. */
export function zoneProblem(entry, zone, kind) {
  if (!record(entry) || Object.keys(entry).some(k => k !== 'material' && k !== 'mapping') || !Object.hasOwn(entry, 'material'))
    return problemOf('zone', `a zone is {material: {"game": "Package.Group.Name"}, mapping?} (the ${zone} has ${JSON.stringify(entry)})`);
  const p = referenceProblem(entry.material, 'material');
  if (p) return problemOf(p.code, `the ${zone}: ${p.words}`);
  if (Object.hasOwn(entry, 'mapping')) {
    const role = MAPPING_ROLE[zone] ?? null;
    if (!role) return problemOf('zone-mapping', `the ${zone} takes no mapping of its own: ${zone === 'trim' ? "a trim's strips keep their own"
      : zone === 'inside' ? "the faces a break shows take its material's own repeat" : 'it is not offered yet'}`);
    const why = surfaceProblem(entry.mapping, role);
    if (why) return problemOf('zone-mapping', `the ${zone}'s mapping: ${why}`);
  }
  return null;
}

/** Whether a made piece's request names its zones' materials in the module's form: null, or { code, words }. */
export function zonesProblem(g) {
  const n = numbersOf(g);
  if (!n) return null;
  const kind = g.kind;
  if (kind === 'fracWall' && Object.hasOwn(n, 'trims')) return problemOf('trims-field', "a face's trims go in its sides entry ({A: {trims}}), not in the wall's numbers");
  const sides = kind === 'fracWall' && record(n.sides) ? n.sides : null;
  const entries = sides ? Object.entries(sides).filter(([, v]) => isEntry(v)) : [];
  for (const [X, v] of sides ? Object.entries(sides) : []) {
    if (record(v) && !isEntry(v) && Object.keys(v).some(k => k !== 'look' && k !== 'side'))
      return problemOf('face-entry', `face ${X} shows {look, side}, or its entry {base?, trims?, surface?, band?, trim?} names what it shows as its base (it has ${Object.keys(v).sort().join(', ')})`);
  }
  if (!Object.hasOwn(n, 'materials') && !entries.length) return null;
  if (g.version !== FREE_VERSION[kind] || n.free !== 1)
    return problemOf('zones-free', `materials are named on a made piece of the free form (numbers with free 1, version ${FREE_VERSION[kind]}): its numbers are an older form, which the editor writes anew when it is edited`);
  if (Object.hasOwn(n, 'materials')) {
    const m = n.materials, known = [...ZONES[kind], ...LATER[kind]];
    if (!record(m) || !Object.keys(m).length) return problemOf('materials', `a made piece's materials are {zone: {material}}, its zones ${ZONES[kind].join(', ')}`);
    const extra = Object.keys(m).filter(k => !known.includes(k)).sort();
    if (extra.length) return problemOf('zone-unknown', `a ${KINDS[kind]} has no zone ${extra.join(', ')} (its zones: ${ZONES[kind].join(', ')}${kind === 'fracWall' ? '; a face names its surface and band in its sides entry' : ''})`);
    for (const zone of Object.keys(m).sort()) { const p = zoneProblem(m[zone], zone, kind); if (p) return p; }
  }
  for (const [X, v] of entries) {
    const extra = Object.keys(v).filter(k => !FACE_KEYS.includes(k)).sort();
    if (extra.length || ![...FACE_ZONES, 'trims'].some(k => Object.hasOwn(v, k)))
      return problemOf('face-entry', `face ${X}'s entry is {base?, trims?, surface?, band?, trim?} with its trims or a zone (it has ${Object.keys(v).sort().join(', ') || 'nothing'})`);
    for (const field of ['base', 'trims']) if (Object.hasOwn(v, field)) { const p = baseProblem(v[field], X, field); if (p) return p; }
    for (const zone of FACE_ZONES) if (Object.hasOwn(v, zone)) { const p = zoneProblem(v[zone], zone, kind); if (p) return problemOf(p.code, `face ${X}: ${p.words}`); }
  }
  return null;
}

/** [[zone, entry]] of every zone a request names, in ZONE_ORDER. */
export function namedZones(g) {
  const n = numbersOf(g);
  if (!n) return [];
  const out = new Map();
  if (g.kind === 'fracWall' && record(n.sides)) for (const X of ['A', 'B']) for (const [z, e] of Object.entries(faceZones(n.sides[X]))) out.set(`${X}.${z}`, e);
  if (record(n.materials)) for (const [z, e] of Object.entries(n.materials)) out.set(z, e);
  return ZONE_ORDER.filter(z => out.has(z)).map(z => [z, out.get(z)]);
}

/** [[zone, code]] of the zones of a well-formed request the rule leaves to the look (made_materials.py left). */
export function leftZones(g) {
  const out = [];
  for (const [zone] of namedZones(g)) {
    const base = zone.split('.').pop();
    if (LATER[g.kind]?.includes(base)) out.push([zone, 'zone-not-offered']);
  }
  return out;
}

/** The request as its shape reads it: a wall's sides as their bases, its faces' trims as the numbers' `trims` and no
 *  `materials` (made_materials.py stripped). */
export function strippedRequest(g) {
  const n = numbersOf(g);
  if (!n || !(namedZones(g).length || (g.kind === 'fracWall' && trimsOf(n.sides)))) return g;
  const { materials: _m, trims: _t, ...rest } = n;
  if (Object.hasOwn(rest, 'sides')) {
    const b = bases(rest.sides), trims = trimsOf(rest.sides);
    if (b) rest.sides = b; else delete rest.sides;
    if (trims) rest.trims = trims;
  }
  return { ...g, [KINDS[g.kind]]: rest };
}

/** A zone naming the game material `path`, mapped by `mapping` where given (made_materials.py game_zone). */
export const gameZone = (path, mapping = null) => ({ material: { game: path }, ...(mapping ? { mapping: structuredClone(mapping) } : {}) });
/** A zone naming the material from pictures `asset` at `revision` (made_materials.py asset_zone). */
export const assetZone = (asset, revision, mapping = null) => ({ material: { asset, revision: Math.trunc(revision) },
                                                                 ...(mapping ? { mapping: structuredClone(mapping) } : {}) });

/** Every zone key a request of `kind` may name, the ones offered first (made_materials.py zone_keys). */
export const zoneKeys = kind => [...(kind === 'fracWall' ? ['A', 'B'].flatMap(X => FACE_ZONES.map(z => `${X}.${z}`)) : []),
                                 ...(ZONES[kind] ?? []), ...(LATER[kind] ?? [])];

/** {generated} of the request with `zone` naming `entry` (null: naming nothing), or {problem: {code, words}}
 * (made_materials.py set_zone: a face's zones in its sides entry, its base kept; every other in `materials`). */
export function setZone(g, zone, entry) {
  const n = numbersOf(g);
  if (!n) return { problem: problemOf('kind', 'materials are named on a made wall, floor, roof or ground shape') };
  if (g.version !== FREE_VERSION[g.kind] || n.free !== 1) return { problem: zonesProblem({ ...g, [KINDS[g.kind]]: { ...n, materials: { x: {} } } }) };
  if (!zoneKeys(g.kind).includes(zone)) return { problem: problemOf('zone-unknown', `a ${KINDS[g.kind]} has no zone ${zone} (its zones: ${zoneKeys(g.kind).join(', ')})`) };
  const out = structuredClone(n);
  if (zone.includes('.')) {
    const [X, part] = zone.split('.');
    const sides = record(out.sides) ? { ...out.sides } : {};
    const v = sides[X];
    const e = isEntry(v) ? { ...v } : (v === undefined ? {} : { base: v });
    if (entry === null) delete e[part]; else e[part] = structuredClone(entry);
    if ([...FACE_ZONES, 'trims'].some(k => Object.hasOwn(e, k))) sides[X] = e;
    else if (Object.hasOwn(e, 'base')) sides[X] = e.base;
    else delete sides[X];
    if (Object.keys(sides).length) out.sides = sides; else delete out.sides;
  } else {
    const m = record(out.materials) ? { ...out.materials } : {};
    if (entry === null) delete m[zone]; else m[zone] = structuredClone(entry);
    if (Object.keys(m).length) out.materials = m; else delete out.materials;
  }
  const next = { ...g, [KINDS[g.kind]]: out };
  const p = zonesProblem(next);
  return p ? { problem: p } : { generated: next };
}

/** The entry a request names on `zone`, or null. */
export const zoneOf = (g, zone) => namedZones(g).find(([z]) => z === zone)?.[1] ?? null;

/** {generated} of the wall's request with face X's trims `value` ('none', a letter or { look: { mesh, measure }, side };
 *  null: those of what it shows), its base and zones kept, or {problem} (made_materials.py set_trims). */
export function setTrims(g, X, value) {
  const n = numbersOf(g);
  if (!n || g.kind !== 'fracWall') return { problem: problemOf('kind', "a face's trims are a made wall's") };
  if (g.version !== FREE_VERSION.fracWall || n.free !== 1) return { problem: zonesProblem({ ...g, wall: { ...n, materials: { x: {} } } }) };
  const out = structuredClone(n);
  const sides = record(out.sides) ? { ...out.sides } : {};
  const v = sides[X];
  const e = isEntry(v) ? { ...v } : (v === undefined ? {} : { base: v });
  if (value === null) delete e.trims; else e.trims = structuredClone(value);
  if ([...FACE_ZONES, 'trims'].some(k => Object.hasOwn(e, k))) sides[X] = e;
  else if (Object.hasOwn(e, 'base')) sides[X] = e.base;
  else delete sides[X];
  if (Object.keys(sides).length) out.sides = sides; else delete out.sides;
  const next = { ...g, wall: out };
  const p = zonesProblem(next);
  return p ? { problem: p } : { generated: next };
}

/** A zone's key in words: "face A's surface", "the trim". */
export const zoneWords = zone => {
  const [X, z] = zone.includes('.') ? zone.split('.') : [null, zone];
  return X ? `face ${X === 'A' ? 1 : 2}'s ${z}` : `the ${z}`;
};

/** What the Build does with a zone of each status of the server's lowering (zone_edits.py's rows), in words. */
export const STATUS_WORDS = Object.freeze({ refused: 'not offered on this kind of piece', unknown: 'not judged by the index',
                                            missing: 'no map of the install holds it', left: 'kept to its look',
                                            empty: 'its look draws no slot for it', lost: 'an earlier zone takes its slots' });
// (a material from pictures the Build leaves off: custom_zones.py's rows)
const MINE_WORDS = { missing: "not in the asset library: its look's own kept", refused: "its use not offered yet: its look's own kept" };

/** The record's materials in words for a piece's panel (one line), or '' for a piece that names none: each zone and
 *  its material, with what the page or the Build does instead where it is not drawn (`answer`: the server's lowering
 *  as the page keeps it, made_zone_wiring.js; null while it is read). */
export function zoneLine(generated, answer) {
  const named = namedZones(generated);
  if (!named.length) return '';
  const rows = new Map((answer?.rows ?? []).map(r => [r.zone, r]));
  const left = new Map(leftZones(generated));
  const parts = named.map(([zone, entry]) => {
    // (a material from pictures by its name, as the server's lowering gives it, else its id)
    const path = entry?.material?.game, mine = assetOf(entry), r = rows.get(zone);
    const what = path ? path.split('.').at(-1) : r?.label ?? (mine ? `${mine.asset} (from pictures)` : 'a material');
    const words = mine ? MINE_WORDS : STATUS_WORDS;
    const why = left.has(zone) ? 'kept to its look' : r && r.status !== 'named' ? words[r.status] ?? STATUS_WORDS[r.status] ?? r.status
      : path && answer?.unread?.includes(path) ? 'not drawn here, its look\'s own shown'
        : mine && answer?.unread?.includes(`asset:${mine.asset}`) ? 'not drawn here, its look\'s own shown' : null;
    return `${zoneWords(zone)} ${what}${why ? ` (${why})` : ''}`;
  });
  const games = named.some(([, e]) => pathOf(e)), mineToo = named.some(([, e]) => assetOf(e));
  return `${games && !mineToo ? 'Game materials' : 'Materials'}: ${parts.join('; ')}.${answer ? '' : ' (read as it is drawn)'}`;
}
