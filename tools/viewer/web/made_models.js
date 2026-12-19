// A placed model of the user's assets (the asset library plan, 7.3 and 10.2; research/editor-contracts.md sections 26
// and 27): what is pure about it on the page. A model stands as a made piece of kind 'model' whose numbers are its
// asset's id and revision and its own signed scale (`generated.scale`), drawn in its asset's geometry and textures
// (asset_page.py serves them: the mesh at scale one, the slots' textures the Build writes). Here:
// - the scale (scaleOf), its key and its mesh's key: one geometry for each asset and signed scale (modelMeshKey);
// - the page's triangles at a scale (scaledArrays): made_model.placed's rule (positions times the scale, normals by its
//   inverse made unit again, the corners' order turned round where an odd number of factors is negative) and the
//   Build's corner frames (made_mesh), held to asset_page.py page_arrays by tests/model_scale_cases.json;
// - its box at a scale (scaledBox) and the scene's bounds of a box (sceneBounds);
// - Size and Mirror in its numbers (sizedModel, mirroredModel), the Snap setting's steps being the Size tool's;
// - its words for the piece panel (modelWords), the meshes its placements make (meshesOf, extraMeshWords) and a
//   missing asset's (missingWords).
// Pure: no three.js, no page state; made_models_test.mjs and shared_cases_test.mjs hold it.
import { SCALE_HIGH, SCALE_LOW } from './asset_refs.js';

export const isModel = o => o?.added?.generated?.kind === 'model';
/** A placement's signed scale: its own, or one on each axis. */
export const scaleOf = generated => (Array.isArray(generated?.scale) && generated.scale.length === 3 ? generated.scale.map(Number) : [1, 1, 1]);
const tidy = v => { const r = Math.round(v * 1e6) / 1e6; return r === 0 ? 0 : r; };
export const scaleText = scale => scale.map(v => String(tidy(v))).join(',');
const identity = scale => scale.every(v => Math.abs(v - 1) < 1e-9);
/** The scene's key of an asset's mesh (its content digest) at a signed scale: one for every placement of that size. */
export const modelMeshKey = (digest, scale) => `model:${digest}:${scaleText(scale)}`;
/** A model's mesh drawn as a box until its files come, or for a missing asset (its box, or a marker's). */
export const modelBoxKey = (what, box) => `model-box:${what}:${box.map(v => tidy(v)).join(',')}`;
/** Whether an odd number of a scale's factors are negative (the mesh mirrored: made_model.mirrors). */
export const mirrors = scale => scale.filter(v => v < 0).length % 2 === 1;

/** A box [x0, y0, z0, x1, y1, z1] (game axes) under a signed scale. */
export function scaledBox(box, scale) {
  const out = [];
  // (+ 0: no -0 from a mirrored zero)
  for (let k = 0; k < 3; k++) { const a = box[k] * scale[k], b = box[k + 3] * scale[k]; out[k] = Math.min(a, b) + 0; out[k + 3] = Math.max(a, b) + 0; }
  return out;
}
/** A box [x0, y0, z0, x1, y1, z1] as the scene's mesh bounds: centre, half sizes and the sphere's radius. */
export function sceneBounds(box) {
  const h = [0, 1, 2].map(k => (box[k + 3] - box[k]) / 2);
  return [...[0, 1, 2].map(k => (box[k] + box[k + 3]) / 2), ...h, Math.hypot(...h)];
}

// ---- the triangles at a scale (made_model.placed, made_mesh's corner frames)
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = v => { const n = Math.sqrt(dot(v, v)); return n > 1e-12 ? v.map(x => x / n) : [0, 0, 0]; };
// made_mesh.tangent_frame: the tangent (where u grows along the face, made square to the normal) and the binormal's sign
function tangentFrame(p, uv, n) {
  const e1 = sub(p[1], p[0]), e2 = sub(p[2], p[0]);
  const du1 = uv[1][0] - uv[0][0], dv1 = uv[1][1] - uv[0][1], du2 = uv[2][0] - uv[0][0], dv2 = uv[2][1] - uv[0][1];
  const det = du1 * dv2 - du2 * dv1;
  if (Math.abs(det) < 1e-12) return [Math.abs(n[2]) < 0.9 ? unit(cross([0, 0, 1], n)) : [1, 0, 0], 1];
  const r = 1 / det;
  let t = [0, 1, 2].map(k => (e1[k] * dv2 - e2[k] * dv1) * r);
  const b = [0, 1, 2].map(k => (e2[k] * du1 - e1[k] * du2) * r);
  t = unit(sub(t, n.map(x => x * dot(n, t))));
  return [t, dot(cross(n, t), b) >= 0 ? 1 : -1];
}
/** The page's triangles of a model at the signed `scale` from its triangles at scale one as asset_page.py serves them
 *  (`base`: { positions, normals, uvs }, flat, three corners a triangle, in the page's axes, the game's x, z, y, each
 *  triangle's corners as the page draws its front): { positions, normals, tangents, uvs } in the same form, as the
 *  Build makes them at that scale (asset_page.py page_arrays is the twin), and `kept`, the base's triangles drawn, in
 *  order (a triangle of no area is left out: the light layout's corners follow them, model_light_rules.js). */
export function scaledArrays(base, scale) {
  const n = base.positions.length / 9, flip = mirrors(scale);
  const out = { positions: [], normals: [], tangents: [], uvs: [], kept: [] };
  // (a page corner k of the triangle is the game's corner GAME[k]: the page swaps the second and third)
  const at = (array, t, k, w) => { const c = 3 * t + k; return Array.from(array.slice(w * c, w * c + w)); };
  const game = v => [v[0], v[2], v[1]];
  for (let t = 0; t < n; t++) {
    // the game's corners at scale one (page corners 0, 2, 1), then placed: positions scaled, normals by the inverse
    let pts = [0, 2, 1].map(k => game(at(base.positions, t, k, 3)).map((v, j) => v * scale[j]));
    let ns = [0, 2, 1].map(k => unit(game(at(base.normals, t, k, 3)).map((v, j) => v / scale[j])));
    let uvs = [0, 2, 1].map(k => at(base.uvs, t, k, 2));
    if (flip) { pts = [pts[0], pts[2], pts[1]]; ns = [ns[0], ns[2], ns[1]]; uvs = [uvs[0], uvs[2], uvs[1]]; }
    let face = cross(sub(pts[1], pts[0]), sub(pts[2], pts[0]));
    const length = Math.sqrt(dot(face, face));
    if (length < 1e-12) continue;
    face = face.map(v => v / length);
    const sum = [0, 1, 2].map(j => ns[0][j] + ns[1][j] + ns[2][j]);
    if (dot(face, sum) < 0) face = face.map(v => -v);
    const [tf, sign] = tangentFrame(pts, uvs, face);
    out.kept.push(t);
    for (const k of [0, 2, 1]) {
      const ck = ns[k];
      let tk = unit(sub(tf, ck.map(x => x * dot(ck, tf))));
      if (!tk.some(Boolean)) tk = tf;
      const bk = sign > 0 ? cross(face, tf) : cross(tf, face);
      const sk = dot(cross(ck, tk), bk) >= 0 ? 1 : -1;
      out.positions.push(pts[k][0], pts[k][2], pts[k][1]);
      out.normals.push(ck[0], ck[2], ck[1]);
      out.tangents.push(tk[0], tk[2], tk[1], -sk);
      out.uvs.push(uvs[k][0], uvs[k][1]);
    }
  }
  return out;
}
/** Whether a scale needs a mesh of its own (anything but one on each axis). */
export const ownMesh = scale => !identity(scale);

// ---- Size and Mirror in its numbers
/** A model's request mirrored across its own plane `axis` (0, 1, 2: its X, Y, Z) through its pivot: that factor's sign
 *  turned (made_mirror.js's form: { generated, shift }, the shift none, its pivot staying where it is). */
export function mirroredModel(generated, axis) {
  const scale = scaleOf(generated);
  scale[axis] = -scale[axis];
  return { generated: withScale(generated, scale), shift: [0, 0, 0] };
}
/** The request with its scale `scale`: the key left out where it is one on each axis. */
export function withScale(generated, scale) {
  const { scale: _, ...rest } = generated;
  return identity(scale) ? rest : { ...rest, scale: scale.map(tidy) };
}
/** A model's request sized by `factors` along its own X, Y and Z (each over 0): { generated } or { refused } where a
 *  factor would take it past what a placement's scale can be (asset_refs.js SCALE_LOW to SCALE_HIGH in size). */
export function sizedModel(generated, factors) {
  const scale = scaleOf(generated).map((v, k) => v * factors[k]);
  const size = scale.map(Math.abs);
  if (size.some(v => !Number.isFinite(v) || v < SCALE_LOW - 1e-9 || v > SCALE_HIGH + 1e-9)) {
    return { refused: `A model is sized ${SCALE_LOW} to ${SCALE_HIGH} times its asset's size on each axis: this would take it past that` };
  }
  return { generated: withScale(generated, scale) };
}

// ---- words
const fixed = (v, places = 2) => String(+v.toFixed(places));
/** Its size in tiles and storeys at its scale, from its asset's box: "2.5 × 1.3 tiles, 0.9 storeys". */
export function sizeWords(box, scale = [1, 1, 1]) {
  const b = scaledBox(box, scale);
  return `${fixed((b[3] - b[0]) / 96, 1)} × ${fixed((b[4] - b[1]) / 96, 1)} tiles, ${fixed((b[5] - b[2]) / 192, 1)} storeys`;
}
/** The distinct meshes the placements `scales` (each a signed scale) of one asset make in a built map. */
export const meshesOf = scales => new Set(scales.map(scaleText)).size;
/** The line that a size or a mirror of its own makes a second mesh, or '' where it shares one: `scale` its own,
 *  `others` the other placements' of the same asset. */
export function extraMeshWords(scale, others) {
  if (!others.length || others.some(s => scaleText(s) === scaleText(scale))) return '';
  const what = mirrors(scale) && others.every(s => scaleText(s.map(Math.abs)) === scaleText(scale.map(Math.abs))) ? 'mirror' : 'size';
  return `Its own ${what} makes another mesh of this model in the built map (its other placements share theirs).`;
}
/** A model's section of the piece panel: { title, sub, state } from its page record (asset_page.py; null while it is
 *  read) and its request. */
export function modelWords(record, generated) {
  const g = generated?.model ?? {}, scale = scaleOf(generated);
  if (!record) return { title: g.asset ?? 'Model', sub: `Model · revision ${g.revision ?? '?'}`, state: 'Reading the model…' };
  const f = record.facts, sized = ownMesh(scale) ? ` · scale ${scale.map(v => fixed(v, 3)).join(' × ')}` : '';
  // (a solid is a box where the asset's collision is filled boxes, a hull where it is hulls, either where the file
  // gave them: model_collision.py)
  const count = record.collision?.solids?.length ?? 0, mode = record.collision?.mode;
  const noun = mode === 'boxes' ? (count === 1 ? 'box' : 'boxes') : mode === 'hulls' ? (count === 1 ? 'hull' : 'hulls') : (count === 1 ? 'solid' : 'solids');
  const solids = mode === 'none' ? 'no collision (scenery)' : mode === 'own' ? `${count} collision ${count === 1 ? 'box' : 'boxes'} of its own`
    : `${count} collision ${noun}`;
  return { title: record.name, sub: `Model · revision ${record.revision} · your library`,
           state: `${sizeWords(f.box, scale)}${sized} · ${f.triangles.toLocaleString('en-GB')} triangles · ${solids} · light ${record.light?.density ?? ''}` };
}
/** A missing model's words (plan section 5): { chip, head, state } from what the server said of it (its 404's body:
 *  its `deleted` entry, when the assets keep it). */
export function missingWords(id, said) {
  const d = said?.deleted;
  const when = d?.when && /^\d{8}$/.test(d.when) ? new Date(Date.UTC(+d.when.slice(0, 4), +d.when.slice(4, 6) - 1, +d.when.slice(6, 8)))
    .toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' }) : null;
  const head = d ? `Deleted from your library${when ? ` on ${when}` : ''}.` : 'Not in your library.';
  const where = d ? 'The view draws its last known box'
    : `${id} is a model of another computer's library, or one not imported here. The view draws a marker`;
  return { chip: 'Missing', head, state: `${where}, and the Build leaves it out, with a warning, until it is back. Its place, turn and size are kept.` };
}
/** The notes an opening says of its missing models (model_wiring.js readModels' entries): one each. */
export const missingNotes = missing => missing.map(e => `The model ${e.said?.id ?? 'named'} is ${e.said?.deleted ? 'deleted from your library'
  : e.status === 404 ? 'not in your library' : `not readable (${e.words})`}, so the view draws it as a box and the Build leaves it out until it is back`);
