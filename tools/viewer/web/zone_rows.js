// The rows of a made piece's zones in the piece panel (the asset library plan, 10.4 and 10.5; mock 6A with its section
// 40's answers 2 and 3; stage M4): what is pure about them. A row says what a zone of the piece shows (a game material
// it names, the material of the zone that names it for it, or its look's own) and what the Build makes of it (the
// server's lowering, POST /materials/zones.json: its row's status and words, never a second rule here).
//
// ZONE_ROWS is the one table of them, each kind's in the panel's order: a wall's faces' surfaces (the face rows, whose
// Choose… gives a look or a surface), their foot bands, each face's Trims line (what its trims are: as its look's, none
// or another look's side, and a material on them alone: stage M3b), and under the Body fold its top and the trims no
// face names (the record's one trim zone for the whole wall) and what a break shows inside; a floor's or roof's top
// with its edges and, under a fold, its underside and inside; a ground shape's top with its sides. A row whose zone the record offers is settable; one the
// record leaves to its look (made_materials.js LATER) shows what the look gives, marked not settable yet: a later stage
// switches it on by moving its zone into made_materials.js ZONES, nothing here.
//
// Here too: a piece's zones' slots from its look's zone table (pieceZones), a zone's mapping read and written
// (zoneMapping, withZoneMapping) and the mapping the Build gives a zone that names none (lowered: the server's
// answer's slotMapping or surfaces).
import { freeRequest } from './made_free.js';
import { assetOf, assetZone, bases, faceBase, faceTrims, gameZone, isEntry, LATER, MAPPING_ROLE, pathOf, setZone, STATUS_WORDS, trimsOf, ZONES,
         zoneOf } from './made_materials.js';
import { ID_LOOK_ZONES, pieceSlots } from './made_zones.js';

/** Each kind's zone rows, in the panel's order: { zone, label, face?, fold?, tag?, title }. */
export const ZONE_ROWS = Object.freeze({
  fracWall: [
    { zone: 'A.surface', face: 'A', label: 'Face 1', title: "Face 1's surface: every slot its look draws the face in" },
    { zone: 'A.band', face: 'A', label: 'Band', title: "The band at face 1's foot: the first of its look's slots up the face" },
    { zone: 'A.trim', face: 'A', trims: true, label: 'Trims', title: "Face 1's trims, its crown on its side among them: its look's, none (the face flat from foot to top) or another look's side, and a material on them alone" },
    { zone: 'B.surface', face: 'B', label: 'Face 2', title: "Face 2's surface: every slot its look draws the face in" },
    { zone: 'B.band', face: 'B', label: 'Band', title: "The band at face 2's foot: the first of its look's slots up the face" },
    { zone: 'B.trim', face: 'B', trims: true, label: 'Trims', title: "Face 2's trims, its crown on its side among them: its look's, none (the face flat from foot to top) or another look's side, and a material on them alone" },
    { zone: 'trim', fold: 'body', label: 'Top and trims', tag: 'both faces', title: "The wall's top and bottom, and both faces' trims where a face's Trims line names no material of its own (the record keeps one material for them)" },
    { zone: 'inside', fold: 'body', label: 'Inside: what a break shows', title: 'The faces a break opens inside the wall' },
  ],
  fracSlab: [
    { zone: 'top', label: 'Top and edges', tag: 'one material', title: "A floor's top and its edges: its look draws them in one slot, so they take one material" },
    { zone: 'underside', fold: 'under', label: 'Underside', title: 'Its underside' },
    { zone: 'inside', fold: 'under', label: 'Inside: what a break shows', title: 'The faces a break opens inside it' },
  ],
  ground: [
    { zone: 'top', label: 'Top and sides', tag: 'one material', title: "A ground shape's top and its sides: its look draws them in one slot, so they take one material" },
  ],
});
/** The words a row not settable yet says, by zone (made_materials.py LATER_WORDS says why at length). */
const LATER_TITLES = {
  inside: "Left to the look for now: the game's floors and roofs have no faces of their own for what a break shows inside them",
  caps: "A wall's top and bottom draw in its trims' slot: set the trims", ends: "A wall's ends draw as its faces do",
  edges: "A floor's edges draw in its top's slot: set the top", sides: "A ground shape's sides draw in its top's slot: set the top",
};

/** Whether the record offers a zone of `kind` (a face's zones, or one of made_materials.js ZONES). */
export const settable = (kind, zone) => zone.includes('.') || (ZONES[kind] ?? []).includes(zone);
/** Whether the record leaves a zone to its look for now (made_materials.js LATER). */
export const later = (kind, zone) => !zone.includes('.') && (LATER[kind] ?? []).includes(zone);

/** { zone: [slots] } of a made piece (made_zones.js pieceSlots) from its look's zone table: `own` its look's (a
 *  catalogue entry's `zones`, or a look id's: ID_LOOK_ZONES), `others` { mesh: table } of the other looks a wall's
 *  faces show, `ownMesh` its own look's donor mesh; null where its own look's table is not known. */
export function pieceZones(kind, n, own, others = {}, ownMesh = null) {
  // (a look id's: its own table, else its kind's first, which every look id of a slab or a ground shape shares)
  const table = own ?? (n?.look && typeof n.look === 'object' ? null
    : ID_LOOK_ZONES[kind]?.[n?.look] ?? Object.values(ID_LOOK_ZONES[kind] ?? {})[0] ?? null);
  if (!table) return null;
  try {
    return pieceSlots(kind, table, kind === 'fracWall' ? bases(n.sides) : null, others, ownMesh, kind === 'fracWall' ? trimsOf(n.sides) : null);
  } catch {
    return null;       // (a face of a look whose table is not read yet)
  }
}

/** The rows a made piece shows: [{ zone, label, title, face, fold, tag, settable, later, state ('named': the zone names
 *  its material; 'via': the zone of the face's surface names it for this band; 'look': the look's own), path (the
 *  material shown, null for the look's own), asset (a material made from pictures named instead: {asset, revision}, or
 *  null), newer (the revision the asset library holds of it where that is newer than the one named: the row offers
 *  "Update to revision n", never taken without it; else null), via (the zone naming it), slots, row (the server's
 *  answer row), warn
 *  (what the Build does instead, in words, or null) }]. A face's band and the trims show only where the look draws a
 *  slot for them (`zones`: pieceZones', null when not known: then a band shows only when named); what a break shows
 *  shows where the look has its slot. `answer`: the server's lowering of the piece (made_zone_wiring.js), or null
 *  while it is read. */
export function zoneRows(kind, g, zones, answer = null) {
  const out = [];
  for (const spec of ZONE_ROWS[kind] ?? []) {
    const { zone } = spec, entry = zoneOf(g, zone), slots = zones?.[zone] ?? null;
    // (a face's row and its Trims line always show: the line chooses what the trims are, slots or none)
    const isFace = zone.endsWith('.surface') || Boolean(spec.trims);
    if (!isFace && !entry) {
      if (zones === null && (zone.endsWith('.band') || zone === 'inside')) continue;
      if (zones !== null && !(slots?.length)) continue;
    }
    const surface = zone.endsWith('.band') ? zoneOf(g, `${spec.face}.surface`) : null;
    const state = entry ? 'named' : surface ? 'via' : 'look';
    const via = state === 'via' ? `${spec.face}.surface` : null;
    const row = (answer?.rows ?? []).find(r => r.zone === (via ?? zone)) ?? null;
    out.push({ ...spec, face: spec.face ?? null, fold: spec.fold ?? null, tag: spec.tag ?? null,
               // (a Trims line's trims: 'look' (as what the face shows), 'none', or 'other' (a side of a look, `shape`))
               ...(spec.trims ? trimsState(g, spec.face) : {}),
               settable: settable(kind, zone), later: later(kind, zone), state, via,
               path: pathOf(entry) ?? (via ? pathOf(surface) : null), slots,
               // (a material made from pictures, {asset, revision}: named by the server's row's label; a newer revision
               // the library holds, the lowering's slots' own: the Build takes it, the record is moved only by Update)
               asset: assetOf(entry) ?? (via ? assetOf(surface) : null),
               newer: newerOf(assetOf(entry) ?? (via ? assetOf(surface) : null), answer),
               row: state === 'look' ? null : row, warn: state === 'look' ? null : warnOf(row),
               ...(later(kind, zone) ? { laterTitle: LATER_TITLES[zone] ?? "Left to the look for now" } : {}) });
  }
  return out;
}

// What a face's trims are (made_materials.js faceTrims): { trims: 'look' | 'none' | 'other', shape (the value: a letter
// or { look, side }, else null) }
function trimsState(g, X) {
  const v = faceTrims((g?.wall ?? {}).sides, X);
  return { trims: v === null ? 'look' : v === 'none' ? 'none' : 'other', shape: v === null || v === 'none' ? null : v };
}

// the library's revision of a material from pictures a zone names, where the lowering's slots say it is newer
function newerOf(ref, answer) {
  if (!ref) return null;
  const held = (answer?.slots ?? []).find(s => s.asset === ref.asset)?.revision ?? null;
  return held != null && held > ref.revision ? held : null;
}
/** What the Build does with a zone instead of naming its material, in words (the server's row's status and the
 *  compiler's words: material-refused, material-missing, material-unknown, zone-empty, zone-shares-slot, left,
 *  materials-not-scanned with what makes the index), or null for a zone it names; a zone it names that another draws
 *  in too says so. */
export function warnOf(row) {
  if (!row) return null;
  if (row.status === 'named') return row.shared?.length ? `Also drawn on ${row.shared.map(zoneNoun).join(' and ')}: its look draws them in the same slot` : null;
  const lead = STATUS_WORDS[row.status] ?? row.status;
  return `Not built: ${lead}${row.words ? ` (${row.words})` : ''}. The Build keeps the look's own material here`;
}
const NOUNS = { 'A.surface': "face 1's surface", 'A.band': "face 1's band", 'A.trim': "face 1's trims", 'B.surface': "face 2's surface",
                'B.band': "face 2's band", 'B.trim': "face 2's trims", trim: "the top and the trims no face names", caps: 'its top and bottom',
                top: 'the top', underside: 'the underside', inside: 'what a break shows' };
/** A zone in words, as the rows' notes say it. */
export const zoneNoun = zone => NOUNS[zone] ?? zone;

/** The piece's request with `zone` naming the game material `path` (null: naming nothing, the look's own back), its
 *  own mapping kept; or (`path` {asset, revision}) one of the user's materials from pictures, which brings its own
 *  repeat: a mapping the zone had for a game material is left out; { generated } or { problem } (made_materials.js
 *  setZone). Naming a face's surface leaves its band as it was. */
export function withZoneMaterial(g, zone, path) {
  const was = zoneOf(g, zone);
  if (path && typeof path === 'object') return setZone(g, zone, assetZone(path.asset, path.revision));
  return setZone(g, zone, path === null ? null : gameZone(path, was?.mapping ?? null));
}
/** The direct picker and the individual rows make the same edit. A plain piece already has its
 *  default donor. Keep that donor and all dimensions, and stop displaying it as plain as soon
 *  as a material is assigned. A pair of faces is one new request, never two visible edits. */
export const materialZones = scope => scope === 'both' ? ['A.surface', 'B.surface'] : [scope];
export function withPieceMaterial(g, scope, path) {
  let generated = freeRequest(g);
  const key = { fracWall: 'wall', fracSlab: 'slab', ground: 'ground' }[g.kind];
  if (path !== null && generated[key]?.plain) {
    const { plain, ...numbers } = generated[key];
    generated = { ...generated, [key]: numbers };
  }
  for (const zone of materialZones(scope)) {
    const next = withZoneMaterial(generated, zone, path);
    if (next.problem) return next;
    generated = next.generated;
  }
  return { generated };
}
/** A zone's own mapping (uv_mapping's surface), or null. */
export const zoneMapping = (g, zone) => zoneOf(g, zone)?.mapping ?? null;
/** The request with a zone's own mapping set (`surface`), or taken out (null): { generated } or { problem }; a zone
 *  naming no material takes no mapping ({ problem }). */
export function withZoneMapping(g, zone, surface) {
  const entry = zoneOf(g, zone);
  if (!entry) return { problem: { code: 'zone-unnamed', words: 'name a material on it first: a mapping goes with its material' } };
  if (!MAPPING_ROLE[zone.split('.').pop()]) return { problem: { code: 'zone-mapping', words: zone === 'inside' ? "the faces a break shows take its material's own repeat, each by its own plane" : "a trim's strips keep their own mapping" } };
  const { mapping: _was, ...rest } = entry;
  return setZone(g, zone, surface ? { ...rest, mapping: structuredClone(surface) } : rest);
}
/** A wall's numbers `n` with face X's zones and trims taken out (its surface, band, trims and their material; what it
 *  shows kept): a whole look chosen for the face replaces them (the plan, 12.2). */
export function withoutFaceZones(n, X) {
  const v = n?.sides?.[X];
  if (!isEntry(v)) return n;
  const sides = { ...n.sides }, base = faceBase(v, X);
  if (base === X) delete sides[X]; else sides[X] = base;
  const { sides: _was, ...rest } = n;
  return Object.keys(sides).length ? { ...rest, sides } : rest;
}
/** The server's answer for a piece as a texture handle's drag shows it before the server answers again: the zone's
 *  mapping `surface` in place of the one it had (a wall face's zone's slotMapping entry, a slab's surface, a ground
 *  top's top and sides); null where the zone is not one the answer names. The server's answer replaces it when the
 *  drag ends. */
export function previewAnswer(kind, zone, answer, surface) {
  const row = (answer?.rows ?? []).find(r => r.zone === zone);
  if (!row || row.status !== 'named') return null;
  if (kind === 'fracWall') {
    const slots = JSON.stringify(row.slots ?? []), list = (answer.slotMapping ?? []).filter(m => JSON.stringify(m.slots) !== slots);
    return { ...answer, slotMapping: [...list, { face: zone[0], slots: [...(row.slots ?? [])], surface: structuredClone(surface) }] };
  }
  const roles = kind === 'ground' ? ['top', 'sides'] : [zone];
  return { ...answer, surfaces: { ...(answer.surfaces ?? {}), ...Object.fromEntries(roles.map(r => [r, structuredClone(surface)])) } };
}
/** A wall face zone's heights [bottom, top] in the piece's frame, those the Build maps it over (the server's answer's
 *  zoneHeights: frac_wall.zone_heights), where the texture handles stand for it (KB-142); null for another kind, a
 *  zone not named or one the answer has none for. */
export function zoneHeights(kind, zone, answer) {
  if (kind !== 'fracWall' || !zone.includes('.')) return null;
  const row = (answer?.rows ?? []).find(r => r.zone === zone);
  if (!row || row.status !== 'named') return null;
  const slots = JSON.stringify(row.slots ?? []);
  return (answer.zoneHeights ?? []).find(m => m.face === zone[0] && JSON.stringify(m.slots) === slots)?.heights ?? null;
}
/** The mapping the Build gives a zone that names a material but no mapping of its own (the server's lowering: a wall
 *  face's zone's slotMapping entry, a slab's or ground shape's surfaces), or null (the look's own, or the piece's). */
export function lowered(kind, zone, answer) {
  const row = (answer?.rows ?? []).find(r => r.zone === zone);
  if (!row || row.status !== 'named' || row.mapping !== 'material') return null;
  if (kind === 'fracWall') {
    const slots = JSON.stringify(row.slots ?? []);
    return (answer.slotMapping ?? []).find(m => JSON.stringify(m.slots) === slots)?.surface ?? null;
  }
  return answer.surfaces?.[kind === 'ground' ? 'top' : zone] ?? null;
}
