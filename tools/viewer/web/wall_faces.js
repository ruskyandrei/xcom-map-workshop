// A made wall's two faces (the wall sides plan and the wall faces from any look plan; tools/bake/wall_profile.py is the
// Build's side): a free-form wall's `sides` says what each face shows, face A toward the frame's +y and face B. A
// face shows a side of the wall's own look (a letter, 'A' or 'B'; left out, its own side) or a side of another look
// ({ look: { mesh, measure }, side }: wall_profile.faced, that look's slots after the wall's own, drawn in that look's
// donor's materials). The wall's own look (its body) gives its ends, top, broken edges and collision; the editor
// keeps face A in the body's look, so choosing face A's look makes the wall again in it (made_looks_wiring.js), and
// face B keeps what it showed. `sides` belongs to the wall's frame, as its openings do: Flip sides turns the wall and
// what each face shows turns with it.
//
// Here: what a face shows (faceOf, shownSide), `sides` in the one spelling a project keeps (tidySides), a face set
// (withFace), face A's look set with face B kept (withBody), the matching face (matchedFace: the other side of the
// look the other face shows, as the game's own wall is), the other looks a wall's faces show and where their slots
// start (faceLooks, faceSections), the thickness a face asks for (faceNeeds) and a face's words (faceWords).
// A face may also name game materials on its zones (schema 24: its entry { base?, trims?, surface?, band?, trim? },
// made_materials.js): what it shows is then its `base`, and its zones and trims stay with the face through every change
// here (tidySides keeps them).
import { catalogued } from './looks.js';
import { FACE_ZONES, faceTrims, isEntry } from './made_materials.js';
import { materialWords, WALL_LOOKS, wallSpec } from './walls.js';

export const FACES = ['A', 'B'];
export const other = X => (X === 'A' ? 'B' : 'A');
const letter = v => v === 'A' || v === 'B';
// a donor look in its one spelling ({ mesh, measure }), or null
const donor = look => (look && typeof look === 'object' && typeof look.mesh === 'string'
  ? { mesh: look.mesh, measure: look.measure ?? 1 } : null);
/** The donor mesh of the wall's own look: a donor look's, the Bar's for its look id or none. */
export const ownMesh = wall => donor(wall?.look)?.mesh ?? WALL_LOOKS[0].mesh;

/** What face X ('A' or 'B') of a wall shows: { look: the other look ({ mesh, measure }), or null for the wall's own,
 *  side }. A face naming the wall's own look is its own. */
export function faceOf(wall, X) {
  const v = baseOf(wall?.sides?.[X], X);
  if (letter(v)) return { look: null, side: v };
  const look = donor(v?.look);
  if (look && letter(v.side)) return look.mesh === ownMesh(wall) ? { look: null, side: v.side } : { look, side: v.side };
  return { look: null, side: X };
}
/** Which side of the wall's own look face X shows (a face of another look: its own, whose slots it doesn't draw). */
export const shownSide = (wall, X) => { const f = faceOf(wall, X); return f.look ? X : f.side; };

/** A wall's `sides` in the one spelling a project keeps (wall_profile.tidy_sides): only the faces that show something
 *  other than their own side, a face of another look as { look: { mesh, measure }, side }, one of the wall's own look
 *  (`own`, its donor mesh) as its letter; null when every face shows its own. */
export function tidySides(sides, own = null) {
  const out = {};
  for (const X of FACES) {
    const v = baseOf(sides?.[X], X), zones = zonesOf(sides?.[X]);
    let shown = null;
    if (letter(v)) { if (v !== X) shown = v; } else {
      const look = donor(v?.look);
      if (look && letter(v.side)) shown = look.mesh === own ? (v.side !== X ? v.side : null) : { look, side: v.side };
    }
    // (a face naming its zones' materials: its entry, its base where it shows anything but its own side)
    if (zones) out[X] = { ...(shown !== null ? { base: shown } : {}), ...zones };
    else if (shown !== null) out[X] = shown;
  }
  return Object.keys(out).length ? out : null;
}
/** A wall's faces' trims (made_materials.js trimsOf's { face: 'none', a letter or { look, side } }) in the one spelling
 *  the Build keeps (wall_profile.tidy_trims): a side of another look as { look: { mesh, measure }, side }, one of the
 *  wall's own look (`own`, its donor mesh) as its letter; null where none is set. */
export function tidyTrims(trims, own = null) {
  const out = {};
  for (const X of FACES) {
    const t = trims?.[X];
    if (t === undefined || t === null) continue;
    if (t === 'none' || letter(t)) { out[X] = t; continue; }
    const look = donor(t?.look);
    if (look && letter(t.side)) out[X] = look.mesh === own ? t.side : { look, side: t.side };
  }
  return Object.keys(out).length ? out : null;
}
// what a face's value shows (an entry's base, its own side where it gives none) and the zones an entry names, or null
const baseOf = (v, X) => (isEntry(v) ? v.base ?? X : v);
// (and its trims, apart from what it shows: stage M3b, made_materials.js)
const zonesOf = v => {
  if (!isEntry(v)) return null;
  const zones = Object.fromEntries(['trims', ...FACE_ZONES].filter(k => Object.hasOwn(v, k)).map(k => [k, structuredClone(v[k])]));
  return Object.keys(zones).length ? zones : null;
};
/** The zones face X names ({ trims?, surface?, band?, trim? }), or null: what a change of what the face shows keeps. */
export const faceZonesOf = (wall, X) => zonesOf(wall?.sides?.[X]);
const withSides = (wall, sides, from = wall) => {
  const { sides: _was, ...rest } = wall;
  // (each face keeps the zones it named: `from`'s face of the same letter, or the one `sides` gives)
  const kept = Object.fromEntries(FACES.map(X => {
    const zones = zonesOf(sides?.[X]) ?? faceZonesOf(from, X);
    return [X, zones ? { base: baseOf(sides?.[X], X), ...zones } : sides?.[X]];
  }));
  const tidy = tidySides(kept, ownMesh(wall));
  return tidy ? { ...rest, sides: tidy } : rest;
};
/** The wall with face X showing `side` of `look` (a donor look, or null for the wall's own). */
export function withFace(wall, X, look, side) {
  const now = Object.fromEntries(FACES.map(F => { const f = faceOf(wall, F); return [F, f.look ? { look: f.look, side: f.side } : f.side]; }));
  const l = donor(look);
  return withSides(wall, { ...now, [X]: l && l.mesh !== ownMesh(wall) ? { look: l, side } : side });
}
/** The wall with face A showing `side` of `look` (a donor look: the wall's own look from now on) and face B showing
 *  what it showed (a side of the old look, written as that look's where it was the wall's own; `plain`: a wall with
 *  no look chosen takes the new look's other side there, as the game's wall has it). */
export function withBody(wall, look, side, { plain = false, measure = 1 } = {}) {
  const l = donor(look), b = faceOf(wall, 'B');
  const old = donor(wall.look) ?? { mesh: WALL_LOOKS[0].mesh, measure };
  const faceB = plain ? other(side) : b.look ? { look: b.look, side: b.side } : { look: old, side: b.side };
  return withSides({ ...wall, look: l }, { A: side, B: faceB });
}
/** The matching face of face X: the other side of the look the other face shows (the game's own wall, seen from both
 *  sides). Gives { wall, look } (look: for face A matching a face B of another look, that look, which the wall is
 *  then made in: withBody; else null), or null where face X shows that already. */
export function matchedFace(wall, X) {
  const o = faceOf(wall, other(X)), now = faceOf(wall, X);
  if (now.side === other(o.side) && (now.look?.mesh ?? null) === (o.look?.mesh ?? null)) return null;
  if (X === 'A' && o.look) return { wall: withBody(wall, o.look, other(o.side)), look: o.look };
  return { wall: withFace(wall, X, o.look, other(o.side)), look: null };
}

/** The other look face X's trims come from (its `trims` naming a side of a look that is not the wall's own): { look,
 *  side }, or null (those of what it shows, 'none', or a side of the wall's own look). */
export function trimsLookOf(wall, X) {
  const t = faceTrims(wall?.sides, X), look = donor(t?.look);
  return look && letter(t.side) && look.mesh !== ownMesh(wall) ? { look, side: t.side } : null;
}
/** The other looks a wall's faces show, then those its faces' trims come from, in the order their slots follow the
 *  wall's own (face A's first; one look once: wall_profile.faced): [{ look, faces: [X], trims: [X], offset, sections }],
 *  each look's sections its catalogue entry's (6 where it isn't read). */
export function faceLooks(wall) {
  const out = [];
  let at = wallSpec(wall).sections;
  const add = (look, X, part) => {
    const seen = out.find(o => o.look.mesh === look.mesh);
    if (seen) { seen[part].push(X); return; }
    const sections = catalogued('wall', look)?.recipe?.sections ?? 6;
    out.push({ look, faces: part === 'faces' ? [X] : [], trims: part === 'trims' ? [X] : [], offset: at, sections });
    at += sections;
  };
  for (const X of FACES) { const f = faceOf(wall, X); if (f.look) add(f.look, X, 'faces'); }
  for (const X of FACES) { const t = trimsLookOf(wall, X); if (t) add(t.look, X, 'trims'); }
  return out;
}
/** A wall's mesh's sections: its own look's and each other look's its faces show. */
export const faceSections = wall => faceLooks(wall).reduce((n, o) => n + o.sections, wallSpec(wall).sections);

/** The least distance between a wall's faces that takes face X showing `side` of the look of catalogue entry `entry`
 *  (null: the wall's own), the other face as it is: each side's reach in from its face (its look's side facts: the
 *  least distance with that side on both faces, looks.side_facts), the two added; 0 where a look's facts aren't read.
 *  At least what the Build checks (wall_profile.faced). `ownEntry`: the wall's own look's entry. */
export function faceNeeds(wall, X, entry, side, ownEntry) {
  const o = faceOf(wall, other(X));
  const facts = e => e?.sides?.least ?? null;
  const theirs = o.look ? facts(catalogued('wall', o.look)) : facts(ownEntry);
  const mine = facts(entry ?? ownEntry);
  if (!theirs || !mine) return 0;
  return ((theirs[o.side] ?? 0) + (mine[side] ?? 0)) / 2;
}
/** A side of a look in words (its face's materials, bottom to top, as the catalogue entry `entry` names them), or
 *  'trims only' for a side with no face. */
export function faceWords(entry, side) {
  const face = entry?.surfaces?.faces?.[side];
  if (!face) return entry?.surfaces?.faces ? 'trims only' : '';
  const material = slot => entry.facts?.slots?.find(s => s.slot === slot)?.material;
  return [...new Set((face.slots ?? []).map(s => materialWords(material(s))))].join(' / ');
}
