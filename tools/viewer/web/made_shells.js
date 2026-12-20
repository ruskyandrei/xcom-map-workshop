// Made shapes on the page (the made shells plan, section 4: shown, not shaped). A copy whose `generated` is of kind
// 'shell' is drawn from the mesh the server makes of its numbers (POST /generated/shell.glb, its numbers the body, as
// tools/viewer/generated.py makes it with the Build's own generator); it is picked, moved, turned, copied, deleted,
// grouped and pasted as any copy is, by the same controls, and its panel says what it is and that a script shapes it
// (no handles on its parts). Pure but for `postedMeshes`, which the page's glTF loader is wrapped with once (app.js);
// node reads the rest (made_shells_test.mjs).

export const SHELL_URL = '/generated/shell.glb';
const PAINT_URL = '/generated/ground.glb';
const WEAR_URL = '/generated/fracslab.glb';
export function wearMesh(slab, blasts) {
  const post = { slab, ...(blasts?.length && { blasts }) }, key = 'made:slab:' + stableJson(post);
  return { key, url: WEAR_URL + '#' + digest(key), post };
}

/** A value's JSON with every record's keys in order (the same numbers, the same text: the mesh's key). */
export function stableJson(value) {
  if (Array.isArray(value)) return `[${value.map(stableJson).join(',')}]`;
  if (value && typeof value === 'object')
    return `{${Object.keys(value).sort().map(k => `${JSON.stringify(k)}:${stableJson(value[k])}`).join(',')}}`;
  return JSON.stringify(value);
}

// a short digest of a text (FNV-1a, 32 bits twice), for the mesh's address
function digest(text) {
  let a = 0x811c9dc5, b = 0x01000193 ^ text.length;
  for (let i = 0; i < text.length; i++) {
    const c = text.charCodeAt(i);
    a = Math.imul(a ^ c, 16777619) >>> 0;
    b = Math.imul(b ^ (c + i), 2246822519) >>> 0;
  }
  return a.toString(16).padStart(8, '0') + b.toString(16).padStart(8, '0');
}

/** A made shape's mesh key in the scene's meshes. */
export const shellKey = shell => `made:shell:${stableJson(shell)}`;

/** The address a made shape's mesh record is loaded by (its numbers go in the request's body: postedMeshes). */
export const shellUrl = shell => `${SHELL_URL}#${digest(stableJson(shell))}`;

// A stroke list can be far too long for a query string. Keep the complete, stable mesh key
// for sharing, and give only the loader's local address a short fragment.
const paintKeys = new WeakMap();
export function paintedMesh(ground) {
  const { surfacePaint, ...shape } = ground;
  // A committed record is immutable. Rechecking the world mapping during a drag must
  // not visit every pointer sample in that record for every scene change.
  let cached = paintKeys.get(surfacePaint);
  const geometry = stableJson(shape);
  if (cached?.geometry !== geometry) {
    const json = geometry + '|' + (cached?.paint ?? JSON.stringify(surfacePaint));
    cached = { geometry, paint: cached?.paint ?? json.slice(geometry.length + 1),
               key: `made:ground:${json}`, url: `${PAINT_URL}#${digest(json)}` };
    paintKeys.set(surfacePaint, cached);
  }
  return { key: cached.key, url: cached.url, post: { ground } };
}

const ROT = turn => {
  const [p, y, r] = (turn ?? [0, 0, 0]).map(v => (v * Math.PI) / 180);
  const sp = Math.sin(p), cp = Math.cos(p), sy = Math.sin(y), cy = Math.cos(y), sr = Math.sin(r), cr = Math.cos(r);
  // (made_shell.rotator: UE3's rows, the turned x, y and z axes)
  return [[cp * cy, cp * sy, sp], [sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp],
          [-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp]];
};

// [[lo a, lo b], [hi a, hi b]] round a line's points (a profile's, a section's), its arcs' bulges, a thickness behind
// it and a share of its size more (`more`) taken in
function flatBox(points, thickness = 0, more = 0) {
  const pts = points ?? [];
  if (!pts.length) return [[0, 0], [0, 0]];
  const as = pts.map(p => p[0]), bs = pts.map(p => p[1]);
  const span = Math.max(1, Math.max(...as) - Math.min(...as), Math.max(...bs) - Math.min(...bs));
  const pad = Math.max(0, ...pts.map(p => Math.abs(p[2]?.arc ?? 0))) * span + (thickness ?? 0) + more * span;
  return [[Math.min(...as) - pad, Math.min(...bs) - pad], [Math.max(...as) + pad, Math.max(...bs) + pad]];
}

/** [x0, x1, y0, y1, z0, z1] that holds the shape's every part (a box round each part's points, its arcs' bulges and
 * its profile's reach, turned and placed as the part is): the box the page draws by until the mesh has loaded, when
 * the mesh's own bounds take its place. */
export function shellBox(shell) {
  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
  for (const part of shell?.parts ?? []) {
    const corners = [];
    const reachOf = pts => Math.max(0, ...(pts ?? []).map(p => Math.hypot(p[0], p[1]) * (1 + Math.abs(p[2]?.arc ?? 0))));
    if (part.kind === 'sweep') {
      const pts = part.path?.points ?? [];
      const scale = Math.max(1, ...pts.map(p => p[3]?.scale ?? 1));
      const reach = reachOf(part.profile?.points) * scale * 1.5;
      for (const p of pts) for (const dx of [-reach, reach]) for (const dy of [-reach, reach]) for (const dz of [-reach, reach])
        corners.push([p[0] + dx, p[1] + dy, p[2] + dz]);
    } else if (part.kind === 'plate' || part.kind === 'surface') {
      const pts = part.outline ?? [];
      const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
      const span = Math.max(1, Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys));
      // (a surface's edge reaches out by its profile, and its top up to its highest height; a rough part moves by
      // its depths)
      const reach = part.kind === 'surface' ? 4 * Math.max(0, ...(part.edge ?? []).map(p => p[0] ?? 0)) : 0;
      const bulge = Math.max(0, ...pts.map(p => Math.abs(p[2]?.arc ?? 0))) * span + reach;
      const top = part.kind === 'surface' ? Math.max(part.z0 ?? 0, ...(part.heights ?? [])) : part.z1 ?? 0;
      for (const x of [Math.min(...xs) - bulge, Math.max(...xs) + bulge]) for (const y of [Math.min(...ys) - bulge, Math.max(...ys) + bulge])
        for (const z of [part.z0 ?? 0, top]) corners.push([x, y, z]);
    } else if (part.kind === 'turn') {
      // (a profile in (r, z) turned about the part's z axis: within its reach all round)
      const [lo2, hi2] = flatBox(part.profile?.points, part.profile?.thickness);
      const r = Math.max(Math.abs(lo2[0]), Math.abs(hi2[0]));
      for (const x of [-r, r]) for (const y of [-r, r]) for (const z of [lo2[1], hi2[1]]) corners.push([x, y, z]);
    } else if (part.kind === 'loft') {
      // (each section's box in its own plane, placed, scaled and turned as it is: the curve between stays near them; a
      // free section's points stand in the part's frame itself, [x, y, z], in no plane: made_shell_loft.py, review
      // finding 21)
      for (const s of part.sections ?? []) {
        if (s?.free) {
          const pts = s.points ?? [];
          if (!pts.length) continue;
          const span = Math.max(1, ...[0, 1, 2].map(k => Math.max(...pts.map(p => p[k] ?? 0)) - Math.min(...pts.map(p => p[k] ?? 0))));
          const pad = (part.thickness ?? 0) + 0.1 * span;
          for (const p of pts) for (const d of [-pad, pad]) corners.push([0, 1, 2].map(k => (p[k] ?? 0) + d));
          continue;
        }
        const [lo2, hi2] = flatBox(s.points, part.thickness, 0.1);
        const sc = Array.isArray(s.scale) ? s.scale : [s.scale ?? 1, s.scale ?? 1];
        const m = ROT(s.turn), at = s.at ?? [0, 0, 0];
        for (const u of [lo2[0], hi2[0]]) for (const v of [lo2[1], hi2[1]])
          corners.push([0, 1, 2].map(k => at[k] + m[1][k] * u * sc[0] + m[2][k] * v * sc[1]));
      }
    }
    const rough = (part.rough?.layers ?? []).reduce((s, l) => s + (l.depth ?? 0), 0);
    if (rough) for (const c of [...corners]) for (const d of [-rough, rough]) corners.push([c[0] + d, c[1] + d, c[2] + d]);
    const m = ROT(part.turn), at = part.at ?? [0, 0, 0];
    for (const c of corners) {
      const w = [0, 1, 2].map(k => c[0] * m[0][k] + c[1] * m[1][k] + c[2] * m[2][k] + at[k]);
      for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], w[k]); hi[k] = Math.max(hi[k], w[k]); }
    }
  }
  if (!Number.isFinite(lo[0])) return [0, 1, 0, 1, 0, 1];
  return [lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]];
}

/** Whether a made shape is a deck (made_cursors.is_deck's twin): its request `generated` of the structure role, its
 * record's `flags` turning its floor on (a structure is no floor by default), so it brings cursor floors of its own over
 * its box, as a made floor does (made shells plan, 6.4, 6.5; review finding 8). */
export function isShellDeck(generated, flags) {
  // (a shape that collides with nothing, collision mode 'none', is no floor and no deck whatever its flags)
  return generated?.kind === 'shell' && (generated.shell?.role ?? 'structure') === 'structure' && flags?.floor === true
    && generated.shell?.collision?.mode !== 'none';
}

/** A box [x0, x1, y0, y1, z0, z1] as the scene's mesh bounds ([centre x, y, z, half x, y, z, radius]). */
export function boundsOf(box) {
  const h = [0, 1, 2].map(k => (box[2 * k + 1] - box[2 * k]) / 2);
  return [(box[0] + box[1]) / 2, (box[2] + box[3]) / 2, (box[4] + box[5]) / 2, ...h, Math.hypot(...h)];
}

/** The scene's material for each of the shape's skins: the map's own material of that path (the export's `name`),
 * else `fallback` (the template's first, drawn until the Build brings the material). */
export function skinMaterials(shell, materials, fallback) {
  const byName = new Map();
  for (const [id, m] of Object.entries(materials ?? {})) if (m?.name) byName.set(m.name.toLowerCase(), id);
  return (shell?.skins ?? []).map(s => byName.get(String(s?.look?.material ?? '').toLowerCase()) ?? fallback);
}

/** The most materials one request asks of a map (library.py MATERIALS_MOST, which refuses a longer list whole;
 * pinned in tests/twin_constants.json, review finding 22). */
export const MATERIALS_MOST = 64;

/** A list cut into runs of at most `most` (a map's missing materials asked MATERIALS_MOST at a time). */
export function inChunks(list, most = MATERIALS_MOST) {
  const out = [];
  for (let k = 0; k < list.length; k += most) out.push(list.slice(k, k + most));
  return out;
}

/** What the scene lacks to draw some shapes' skins in their own materials, a map at a time: [{ package, names }], each
 * skin's material (its path) that no material of the scene has, asked of its look's map, or of the open map
 * (`mapName`) for a look that names none. A skin in a material the scene has (a placed piece of its map, the map's own
 * export) asks nothing; each material is asked once. */
export function skinsWanted(shells, materials, mapName = null) {
  const have = new Set(Object.values(materials ?? {}).map(m => String(m?.name ?? '').toLowerCase()).filter(Boolean));
  const out = new Map();
  for (const shell of shells ?? []) for (const s of Array.isArray(shell?.skins) ? shell.skins : []) {
    const name = s?.look?.material, map = s?.look?.map ?? mapName;
    if (typeof name !== 'string' || !name || typeof map !== 'string' || !map || have.has(name.toLowerCase())) continue;
    const key = map.toLowerCase();
    if (!out.has(key)) out.set(key, { package: map, names: [] });
    if (!out.get(key).names.some(n => n.toLowerCase() === name.toLowerCase())) out.get(key).names.push(name);
  }
  return [...out.values()];
}

/** A made shape's { mesh, materials } from its numbers (its mesh record put into `meshes`), or {} for numbers the
 * page can't ask for (no skins or parts). */
export function madeShellShape(template, shell, meshes, materials) {
  if (!shell || !Array.isArray(shell.skins) || !shell.skins.length || !Array.isArray(shell.parts) || !shell.parts.length) return {};
  const key = shellKey(shell);
  if (!meshes[key]) {
    meshes[key] = { name: `${shellWords(shell).title}, made from numbers`, kind: 'static', made: true, shell: true,
      look: meshes[template.mesh]?.name ?? null, fallback: { mesh: template.mesh, materials: [...template.materials] },
      url: shellUrl(shell), post: { shell }, sections: shell.skins.map((_, slot) => ({ slot, count: 1 })),
      bounds: boundsOf(shellBox(shell)) };
  }
  return { mesh: key, materials: skinMaterials(shell, materials, template.materials[0]) };
}

/** What a made shape is, in words: { title, state, how }. */
export function shellWords(shell) {
  const parts = shell?.parts ?? [], skins = shell?.skins ?? [];
  const role = (shell?.role ?? 'structure') === 'ground' ? 'ground' : 'structure';
  const kinds = [...new Set(parts.map(p => p.kind))].sort();
  // (the ground role's collision is filled to its surface unless it says otherwise: made_shell.default_mode)
  const mode = shell?.collision?.mode ?? (role === 'ground' ? 'land' : 'shell');
  const collision = { shell: 'thin pieces behind its surface', solid: 'its parts filled', none: 'none (scenery)', given: 'solids given by hand',
                      land: 'filled up to its surface' }[mode] ?? mode;
  const openings = parts.reduce((n, p) => n + (Array.isArray(p.openings) ? p.openings.length : 0), 0);
  // (a see-through skin: made_shell.SEE_THROUGH, its flags piece_flags.shell_roles')
  const through = ['glass', 'field'].filter(k => skins.some(s => s?.seeThrough === k));
  const rough = parts.filter(p => p.rough).length, painted = skins.filter(s => s?.paint).length;
  const kindsExtra = [rough ? `${rough} rough` : '', painted ? `${painted} skin${painted === 1 ? '' : 's'} painted by slope` : '']
    .filter(Boolean).join(', ');
  const extra = [openings ? `${openings} opening${openings === 1 ? '' : 's'}` : '', through.length ? `see-through (${through.join(', ')})` : '']
    .filter(Boolean).map(t => `; ${t}`).join('');
  return {
    title: role === 'ground' ? 'Made ground shape' : 'Made shape',
    state: `${parts.length} part${parts.length === 1 ? '' : 's'} (${kinds.join(', ')}${kindsExtra ? `; ${kindsExtra}` : ''}), ${skins.length} skin${skins.length === 1 ? '' : 's'}; collision: ${collision}${extra}`,
    how: 'Shaped by a script (tools/shapes): it moves, turns, copies, pastes and groups as any piece does, by the same '
      + 'controls, and has no handles on its parts. '
      + (through.includes('field') ? 'Units see and walk through it and get no cover from it, unless its flags say otherwise.'
        : role === 'ground' ? 'Units walk on it as on made ground; it is in no building\'s floors.'
          : through.includes('glass') ? 'Units see through it; it blocks walking and gives cover, and is no floor, unless its flags say otherwise.'
            : 'It blocks walking, gives cover and blocks sight, and is no floor (units stand on no roof of it), unless its flags say otherwise.'),
  };
}

/** The page's glTF loader with made shapes' meshes loaded by POST: a mesh record whose address is a made shape's
 * (`post` its body) is fetched with its numbers as the request's body, its bytes parsed by the loader, and its record's
 * bounds made its mesh's own. `meshes`: () => the scene's meshes. `waiting` (optional) is told what is waited for,
 * (left, total, seconds): the shapes asked for and not yet come, of how many asked for since none was waited for, and
 * the seconds since then; at each one asked for or come, once a second between, and (0, total, seconds) when the last
 * has come. Returns the loader. */
export function postedMeshes(loader, meshes, waiting = null) {
  const load = loader.loadAsync.bind(loader);
  let left = 0, total = 0, since = 0, tick = null;
  const tell = () => waiting?.(left, total, Math.round((Date.now() - since) / 1000));
  const asked = () => {
    if (!left) { total = 0; since = Date.now(); if (waiting) tick = setInterval(tell, 1000); }
    left++; total++; tell();
  };
  const come = () => {
    left--;
    if (!left) { clearInterval(tick); tick = null; }
    tell();
  };
  loader.loadAsync = async (url, ...rest) => {
    const path = String(url);
    const endpoint = [SHELL_URL, PAINT_URL, WEAR_URL].find(url => path.includes(`${url}#`));
    if (!endpoint) return load(url, ...rest);
    asked();
    try { return await posted(path, endpoint); } finally { come(); }
  };
  async function posted(path, endpoint) {
    const record = Object.values(meshes() ?? {}).find(m => m?.post && path.endsWith(m.url));
    if (!record) throw new Error('a made shape\'s mesh with no numbers to ask for');
    const response = await fetch(endpoint, { method: 'POST', headers: { 'Content-Type': 'application/json' },
                                              body: JSON.stringify(record.post) });
    if (!response.ok) {
      let why = `${response.status}`;
      try { why = (await response.json()).error ?? why; } catch { /* (no JSON) */ }
      throw new Error(why);
    }
    const gltf = await loader.parseAsync(await response.arrayBuffer(), '');
    try {
      const box = { lo: [Infinity, Infinity, Infinity], hi: [-Infinity, -Infinity, -Infinity] };
      gltf.scene.traverse(o => {
        const p = o.geometry?.attributes?.position;
        if (!p) return;
        for (let i = 0; i < p.count; i++) {
          // (the page's axes are x z y: the game's x, y and z are its x, z and y)
          const v = [p.getX(i), p.getZ(i), p.getY(i)];
          for (let k = 0; k < 3; k++) { box.lo[k] = Math.min(box.lo[k], v[k]); box.hi[k] = Math.max(box.hi[k], v[k]); }
        }
      });
      if (Number.isFinite(box.lo[0])) record.bounds = boundsOf([box.lo[0], box.hi[0], box.lo[1], box.hi[1], box.lo[2], box.hi[2]]);
    } catch { /* (the drawn box stays) */ }
    return gltf;
  }
  return loader;
}

/** What the loading overlay says while made shapes' meshes are waited for (postedMeshes' `waiting`), '' for none. */
export function waitingWords(left, total, seconds) {
  if (!left) return '';
  const which = total === 1 ? 'a made shape' : left === total ? `${total} made shapes` : `${left} of ${total} made shapes`;
  return `Waiting for the editor to make ${which} from ${left === 1 ? 'its' : 'their'} numbers · ${seconds} s`
    + (seconds >= 5 ? ' · a shape is made once, then kept' : '');
}
