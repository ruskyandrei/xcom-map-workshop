// A placed model's baked light on the page (the asset library plan, 9.3, stage L3a; research/editor-contracts.md 26.6):
// whether a placement is lit by the project's last baked Build's lightmaps, part by part, or live and why, and the
// numbers its drawn parts are lit by. Pure: records, keys, words and arrays, no three.js. The wiring is model_light.js;
// the drawing baked_light.js.
//
// A baked Build lights each mesh of a placed model as a component of its own (a model too large for one mesh is cut
// into several). Its manifest names each placement's meshes in cut order with the identity of each one's light layout
// (the light key of the variant, and a layout digest a mesh: made_model.light_key and light_digest), which the server
// gives the page with each part's built component (build-light.json's `models`). The page's mesh of a placement comes
// with its light layout, made by the server with the Build's own functions for the asset as it is now at the
// placement's scale (model_light.py: each triangle's mesh, each corner's lightmap coordinates). A placement is lit by
// the Build's light only where everything matches: its record as built, its asset's content, its layout's key and
// every part's layout, and a lightmap for every part. Anything else is live light, with the reason in words.
//
// The page's mesh of a model is its mesh at scale one (asset_page.py's page GLB: a vertex a triangle corner), or that
// mesh made again at a placement's scale (made_models.js scaledArrays, which leaves out a triangle of no area at that
// scale): a part's vertex is the corner its `modelCorners` names, or its own index where it has none.

/** Where a part is lit live (baked_light.js's LIVE), and the marks of a Build's lightmap (1 to 3, plus 4). */
export const LIVE = 4, BUILT = 4;

/** The corners of the mesh at scale one a part made at another scale draws, a vertex each: each kept triangle's three
 *  (`kept`, made_models.js scaledArrays'), read through the part's index at scale one (`index`, or none: in order). */
export function keptCorners(index, kept) {
  const out = new Uint32Array(kept.length * 3);
  for (let i = 0; i < kept.length; i++) {
    for (let c = 0; c < 3; c++) out[3 * i + c] = index ? index[3 * kept[i] + c] : 3 * kept[i] + c;
  }
  return out;
}

/** The Build's record of a placement (build-light.json's `models` placements) by its project actor, or null. */
export const builtPlacement = (models, actor) => (models?.placements ?? []).find(p => p?.actor === actor) ?? null;

/** How a placement's record differs from its record as built, for the words: 'sized' (its scale or asset), 'moved'
 *  (its place or turn), 'changed' (anything else that lights it), or null (as built). `same(a, b)`: whether two values
 *  are the same for its light (build_light_rules.js sameRecord). */
export function changeOf(now, built, same) {
  if (!built) return 'changed';
  if (!same(now, built)) {
    if (!same({ generated: now?.generated }, { generated: built?.generated })) return 'sized';
    if (!same({ location: now?.location, rotation: now?.rotation }, { location: built?.location, rotation: built?.rotation })) return 'moved';
    return 'changed';
  }
  return null;
}

/** Whether a light layout (`layout`: its record's `triangles`) can be read for every part of a placement as it is drawn
 *  (`parts`: [{ count, corners }], a part's vertex count and its corners or null): a part at scale one has a vertex a
 *  corner of the whole mesh, one made at a scale names corners within it. */
export function layoutFits(parts, layout) {
  const corners = 3 * (layout?.triangles ?? 0);
  if (!corners || !parts.length) return false;
  return parts.every(p => (p.corners ? p.corners.length === p.count && p.corners.every(c => c < corners) : p.count === corners));
}

/** Whether a placement is lit by the last Build's light, or live and why: { baked, reason, parts? (each cut's built
 *  component, in order) }. In order, the first that holds:
 *  - `missing`: its asset is missing (the view draws its box); `look`: the Game look is off (only it draws baked
 *    light); then the Build's light (`build`): `unbuilt`, `quick`, `unlit` (the last Build relit nothing), `asking`,
 *    `failed`, `other-map`;
 *  - `placed-since` (not in the project as built), `left-out` (in it, but the Build made no light of it), its record
 *    since (`change`: `sized`, `moved`, `changed`), `reading` (its asset's record not read yet), `asset-changed`,
 *    `light-changed` (a light changed since reaches it), `drawing` (its own mesh not drawn yet);
 *  - its layout: `loading-layout`, `unreadable`, `layout` (not the layout the Build baked: another key, other parts,
 *    another layout of a part, or not one that fits the parts drawn); `part-missing` (a part has no record in the
 *    Build's light `pieces`, or `placed` says the page could not place its record); `no-lightmap` (the Build gave a
 *    part a record with no lightmap, only the sun's shadow: a model copied from a piece with no texture lightmap,
 *    which model_donor.js now passes over where a piece with one lends, F-572). */
export function modelLightState({ look, build, row = null, asBuilt = false, change = null, reached = false, entry = null,
                                  drawn = false, layout = null, fits = true, pieces = {}, placed = () => true }) {
  const live = reason => ({ baked: false, reason });
  if (entry?.missing) return live('missing');
  if (!look) return live('look');
  if (build !== 'ready') return live(build ?? 'unbuilt');
  if (!asBuilt) return live('placed-since');
  if (!row) return live('left-out');
  if (change) return live(change);
  if (!entry?.record) return live('reading');
  if (entry.record.digest !== row.digest) return live('asset-changed');
  if (reached) return live('light-changed');
  if (!drawn) return live('drawing');
  if (!layout || layout.state === 'loading') return live('loading-layout');
  if (layout.state !== 'ready') return live('unreadable');
  const parts = row.parts ?? [], cuts = layout.record?.cuts ?? [];
  if (layout.record?.key !== row.key || cuts.length !== parts.length || !fits
      || parts.some((p, k) => p?.cut !== k || cuts[k]?.layout !== p.layout)) return live('layout');
  if (parts.some(p => !p.component || !pieces?.[p.component])) return live('part-missing');
  if (parts.some(p => !pieces[p.component].lightmap)) return live('no-lightmap');
  if (parts.some(p => !placed(p.component))) return live('part-missing');
  return { baked: true, reason: null, parts: parts.map(p => p.component) };
}

const REASONS = {
  // (the wiring's own: model_light.js says it before asking anything)
  builder: 'the prefab builder draws live light; a prefab placed in a map takes the map\'s Build\'s',
  missing: 'its asset is missing',
  look: 'the Game look draws a baked Build\'s light',
  unbuilt: 'the project has no baked Build',
  quick: 'a quick build (it lights a model evenly)',
  unlit: 'the last Build relit nothing',
  asking: 'reading the last Build\'s light',
  failed: 'the last Build\'s light could not be read',
  'other-map': 'the last Build was of another map',
  'placed-since': 'placed since the last Build',
  'left-out': 'the last Build left it out',
  sized: 'sized or mirrored since the last Build',
  moved: 'moved or turned since the last Build',
  changed: 'changed since the last Build',
  reading: 'reading the model',
  'asset-changed': 'its asset changed since the last Build',
  'light-changed': 'a light changed since the last Build reaches it',
  drawing: 'its mesh is still coming',
  'loading-layout': 'reading its light layout',
  unreadable: 'its light layout could not be read',
  layout: 'its light layout is not the last Build\'s',
  'part-missing': 'a part\'s light is missing from the last Build',
  'no-lightmap': 'the last Build baked no lightmap on it, only the sun\'s shadow',
};
/** The words of every reason (the node test holds each to one). */
export const REASON_WORDS = Object.freeze({ ...REASONS });

/** The Model section's line for a placement's light: { text, title }. */
export function lightWords(state) {
  if (state?.baked) {
    const n = state.parts?.length ?? 1;
    return { text: `Baked light: the last Build's${n > 1 ? `, in ${n} parts` : ''}`,
             title: 'In the Game look this placement is lit by the lightmaps of the project\'s last baked Build, each part by its own' };
  }
  const why = REASONS[state?.reason] ?? REASONS.changed;
  return { text: `Live light: ${why}`,
           title: 'Lit by the view\'s lights. A placement shows its Build\'s baked light in the Game look only while it, its asset '
                  + 'and its light layout are as the last baked Build made them' };
}

/** The baked attributes of one drawn part of a placed model, its vertices lit each by its own cut's lightmap: { uvs (four
 *  a vertex: the packed lightmap's u, v, the packed sun shadow map's u, v), both (seven a vertex: scale0 and the mark,
 *  then scale1), live (the vertices left live) }. `count` its vertices, `corners` each one's corner (null: its own
 *  index); `layout` { cuts (a triangle's cut), uvs (a corner's coordinates, two each), none }; `lit` a cut's
 *  { affine, shadow (its shadow map's affine, or null), scale0, scale1, mark } (baked_rules.js packedAffine's, the
 *  record's scales, its mark 1 to 3), or null: lit live. A vertex of a triangle in no cut, or in one with no light, is
 *  lit live. */
export function modelBakedArrays(count, corners, layout, lit) {
  const uvs = new Float32Array(count * 4), both = new Float32Array(count * 7);
  let live = 0;
  for (let i = 0; i < count; i++) {
    const corner = corners ? corners[i] : i, cut = layout.cuts[(corner / 3) | 0], l = cut === layout.none ? null : lit[cut];
    if (!l) { both[i * 7 + 3] = LIVE; live++; continue; }
    const u = layout.uvs[2 * corner], v = layout.uvs[2 * corner + 1], a = l.affine;
    uvs[i * 4] = u * a[0] + a[2]; uvs[i * 4 + 1] = v * a[1] + a[3];
    if (l.shadow) { uvs[i * 4 + 2] = u * l.shadow[0] + l.shadow[2]; uvs[i * 4 + 3] = v * l.shadow[1] + l.shadow[3]; }
    both[i * 7] = l.scale0[0]; both[i * 7 + 1] = l.scale0[1]; both[i * 7 + 2] = l.scale0[2]; both[i * 7 + 3] = l.mark + BUILT;
    both[i * 7 + 4] = l.scale1[0]; both[i * 7 + 5] = l.scale1[1]; both[i * 7 + 6] = l.scale1[2];
  }
  return { uvs, both, live };
}

/** A light layout's file (model_light.py: a triangle's cut as uint16, then a corner's coordinates as float32 pairs,
 *  little-endian) read for its record: { cuts, uvs, none, triangles }, or null where its length is not the record's. */
export function readLayout(buffer, record) {
  const n = record?.triangles ?? 0;
  if (!(buffer instanceof ArrayBuffer) || !n || buffer.byteLength !== n * 2 + n * 24) return null;
  const view = new DataView(buffer), cuts = new Uint16Array(n), uvs = new Float32Array(n * 6);
  for (let t = 0; t < n; t++) cuts[t] = view.getUint16(2 * t, true);
  for (let k = 0; k < n * 6; k++) uvs[k] = view.getFloat32(n * 2 + 4 * k, true);
  return { cuts, uvs, none: record.none ?? 65535, triangles: n };
}

/** The key a placement's light layout is kept by on the page: its asset's content and its scale's text. */
export const layoutKey = (digest, scaleText) => `${digest}|${scaleText}`;
