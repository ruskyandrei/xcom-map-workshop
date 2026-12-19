// A made wall's trims and body apart from its faces, in the piece panel (the asset library plan, 12.2 and 12.3; mock
// 6A; stage M3b): what is pure about each face's Trims line (As the look, None, Choose…: what its trims are, and a
// material on them alone) and the Body fold's Fragments choice (As the look, Smaller, Larger: the pieces a break makes,
// tools/bake/wall_fragments.py, whose presets FRAGMENTS lists: tests/twin_constants.json holds the two to one list).
// The rows' wiring is zone_rows_wiring.js's; what the Build makes of them is the server's (the mesh, the zones'
// answer), never a rule here.
import { faceOf, ownMesh } from './wall_faces.js';
import { setTrims, setZone } from './made_materials.js';

/** The pieces a break makes against its look's (wall_fragments.PRESETS' names), in the choice's order. */
export const FRAGMENTS = Object.freeze(['smaller', 'larger']);
/** The Fragments choice's buttons and what each does, in words (wall_fragments.py's measures). */
export const FRAGMENT_CHOICES = Object.freeze([
  { value: null, label: 'As the look', words: "its look's own pieces", title: "The pieces its look's own walls break into (none written)" },
  { value: 'smaller', label: 'Smaller', words: "about twice its look's pieces · its mesh about twice as heavy",
    title: "Smaller pieces: cells about 0.7 of its look's each way, so about twice the fragments, and its mesh (and the Build) about as much heavier; never smaller than the game's own walls' pieces" },
  { value: 'larger', label: 'Larger', words: "about half its look's pieces · its mesh about half as heavy",
    title: "Larger pieces: cells about 1.4 of its look's each way, so about half the fragments, and its mesh about half as heavy; never larger than the game's own walls' pieces" },
]);

/** The choice a wall's numbers make (null: its look's), and its line of words. */
export const fragmentsOf = n => (FRAGMENTS.includes(n?.fragments) ? n.fragments : null);

/** The request `g` with its wall's fragments set to `value` (a preset's name, null: its look's): { generated } or
 *  { problem }. */
export function withFragments(g, value) {
  if (g?.kind !== 'fracWall' || !g.wall) return { problem: { code: 'kind', words: "fragments are a made wall's" } };
  if (value !== null && !FRAGMENTS.includes(value)) return { problem: { code: 'fragments', words: `a wall's fragments are its look's or ${FRAGMENTS.join(' or ')}` } };
  const { fragments: _was, ...rest } = g.wall;
  return { generated: { ...g, wall: value === null ? rest : { ...rest, fragments: value } } };
}

/** The value a face's trims take from a look's side chosen for them (`look` the picker's look, its `donor` { mesh,
 *  measure }, or a donor look itself; `side` 'A' or 'B'): a side of the wall's own look (its donor mesh) as its letter,
 *  of another as { look: { mesh, measure }, side }. */
export function trimsValue(wall, look, side) {
  const l = look?.donor ?? look;
  return typeof l?.mesh === 'string' && l.mesh !== ownMesh(wall) ? { look: { mesh: l.mesh, measure: l.measure ?? 1 }, side } : side;
}

/** The wall's numbers `n` with face X's trims set to `value` ('none', a letter, { look, side }, or null: as what it
 *  shows; made_materials.js setTrims), or `n` itself where the record can't take it. With None its trims' material goes
 *  too (it has nothing to go on); with another value it stays, on the trims it then has. */
export function withTrims(n, X, value, version) {
  const r = setTrims({ kind: 'fracWall', version, wall: n }, X, value);
  if (!r.generated) return n;
  if (value !== 'none') return r.generated.wall;
  const z = setZone(r.generated, `${X}.trim`, null);
  return z.generated ? z.generated.wall : r.generated.wall;
}

/** The card the picker opens on for face X's trims: their look's side (another look's, or the wall's own look's
 *  letter), else what the face shows. */
export function trimsCard(wall, X, trims) {
  if (trims && typeof trims === 'object' && trims.look) return { mesh: trims.look.mesh, side: trims.side };
  if (trims === 'A' || trims === 'B') return { mesh: ownMesh(wall), side: trims };
  const f = faceOf(wall, X);
  return { mesh: f.look?.mesh ?? ownMesh(wall), side: f.side };
}

/** A Trims line's name and words: { name, words } for its state (zone_rows.js zoneRows' `trims` and `shape`), `lookName`
 *  a look's name from its mesh (the catalogue's, null where it isn't read), `own` the wall's own look's name. */
export function trimsWords(row, lookName, own) {
  if (row.trims === 'none') return { name: 'None', words: 'the face flat from its foot to its top, on its plane' };
  if (row.trims === 'other') {
    const s = row.shape, mesh = s?.look?.mesh ?? null;
    const name = mesh ? lookName(mesh) ?? mesh.split('.').pop() : own;
    return { name, words: `side ${typeof s === 'string' ? s : s?.side}'s trims` };
  }
  return { name: 'As the look', words: "the trims of the look the face shows" };
}
