// The asset view's Lightmap view (the asset library plan, 9.4; stage L3b), pure: from the Build's own chart layout of
// the model (model_light.py's record and file: each page triangle's mesh and its corners' lightmap coordinates, at the
// light density chosen), the edges where one chart ends (an edge of one triangle only, or two triangles whose shared
// corners lie apart in the lightmap or in two meshes), each vertex's coordinates and its mesh's texels for the
// checker, and the words. The drawing is asset_lightmap_view.js.

const EPS_TEXEL = 0.25;     // two corners further apart than a quarter texel lie in two charts

/** A position's key for joining corners: rounded to a thousandth of a unit. */
const keyOf = (p, i) => `${Math.round(p[3 * i] * 1e3)},${Math.round(p[3 * i + 1] * 1e3)},${Math.round(p[3 * i + 2] * 1e3)}`;

/** The chart edges of the page mesh's corners `positions` (x, y, z a corner, three corners a triangle, the page's order)
 *  under the layout `file` ({ cuts, uvs, none }: readLayout's) and `rects` (each mesh's [w, h] texels): a Float32Array
 *  of segments (two points of three numbers each) and how many edges are inner and how many end a chart. */
export function chartEdges(positions, file, rects) {
  const n = file.cuts.length, edges = new Map();
  for (let t = 0; t < n; t++) {
    if (file.cuts[t] === file.none) continue;
    for (let e = 0; e < 3; e++) {
      const a = 3 * t + e, b = 3 * t + ((e + 1) % 3), ka = keyOf(positions, a), kb = keyOf(positions, b);
      if (ka === kb) continue;
      const k = ka < kb ? `${ka}|${kb}` : `${kb}|${ka}`, ends = ka < kb ? [a, b] : [b, a];
      (edges.get(k) ?? edges.set(k, []).get(k)).push({ t, ends });
    }
  }
  const out = [];
  let inner = 0;
  const apart = (x, y, rect) => Math.hypot((file.uvs[2 * x] - file.uvs[2 * y]) * rect[0], (file.uvs[2 * x + 1] - file.uvs[2 * y + 1]) * rect[1]) > EPS_TEXEL;
  for (const list of edges.values()) {
    let boundary = list.length !== 2;
    if (!boundary) {
      const [p, q] = list, cp = file.cuts[p.t], cq = file.cuts[q.t];
      boundary = cp !== cq || apart(p.ends[0], q.ends[0], rects[cp] ?? [1, 1]) || apart(p.ends[1], q.ends[1], rects[cp] ?? [1, 1]);
    }
    if (!boundary) { inner++; continue; }
    const [a, b] = list[0].ends;
    out.push(positions[3 * a], positions[3 * a + 1], positions[3 * a + 2], positions[3 * b], positions[3 * b + 1], positions[3 * b + 2]);
  }
  return { segments: new Float32Array(out), boundary: out.length / 6, inner };
}

/** Each vertex's lightmap coordinates and its mesh's texels ([w, h], 0 for a triangle in no mesh): the checker's. */
export function texelArrays(file, rects) {
  const n = file.cuts.length, uv = new Float32Array(n * 6), size = new Float32Array(n * 6);
  for (let t = 0; t < n; t++) {
    const cut = file.cuts[t], rect = cut === file.none ? [0, 0] : rects[cut] ?? [0, 0];
    for (let c = 0; c < 3; c++) {
      const i = 3 * t + c;
      uv[2 * i] = file.uvs[2 * i]; uv[2 * i + 1] = file.uvs[2 * i + 1];
      size[2 * i] = rect[0]; size[2 * i + 1] = rect[1];
    }
  }
  return { uv, size };
}

/** The Lightmap view's line: its density, its charts, meshes and texels, and what the Build makes of the corners. */
export function lightmapWords(record, edges = null) {
  if (!record) return 'Lightmap: working out the Build\'s layout…';
  const cuts = record.cuts ?? [], texels = cuts.reduce((s, c) => s + c.rect[0] * c.rect[1], 0);
  const n = (k, one, many = `${one}s`) => `${k} ${k === 1 ? one : many}`;
  const charts = record.counts?.charts;
  return `Lightmap at ${record.density} texels a unit: ${charts != null ? `${n(charts, 'chart')}, ` : ''}${n(cuts.length, 'mesh', 'meshes')}, `
    + `${cuts.map(c => `${c.rect[0]} × ${c.rect[1]}`).join(', ')} texels (${texels.toLocaleString('en-GB')} in all)`
    + `${edges ? `; ${n(edges.boundary, 'chart edge')} drawn` : ''}`;
}

/** The Notes' lines from the Build's counts (model_light.py's record): its corners joined into vertices, its meshes. */
export function buildNotes(counts) {
  if (!counts) return [];
  const out = [];
  if (counts.vertices < counts.corners) {
    out.push(`The Build joins its ${counts.corners.toLocaleString('en-GB')} corners into ${counts.vertices.toLocaleString('en-GB')} vertices where `
      + 'their place, normal and texture coordinates match');
  }
  if (counts.meshes > 1) out.push(`The Build cuts it into ${counts.meshes} meshes, each within the game's limit of vertices a mesh, each lit by its own lightmap`);
  return out;
}
