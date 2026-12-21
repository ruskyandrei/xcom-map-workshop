// The same compiled shader as the original donor, with EXP-217's measured texture parameters replaced.
// Keep every original donor slot for the sides. A tiled top gets one new slot, baked pages one each.
import { call, hex16 } from './api.js';
import { readMaterial } from './asset_api.js';
import { paintedMesh } from './made_shells.js';

export function paintSources(piece) {
  return (piece?.surfacePaint?.surfaces ?? []).flatMap(s => (s.palette?.layers ?? [])
    .map(layer => layer.source).filter(ref => ref?.asset));
}

const versions = new Map();
export function invalidatePaintMaterial(aid) {
  versions.set(aid, (versions.get(aid) ?? 0) + 1);
}

function rebind(record, program, replacements) {
  if (!program?.outputs?.diffuse) throw new Error('This look has no readable ground shader.');
  const copy = { ...record, program: structuredClone(program), textureParameters: { ...record.textureParameters } };
  const needed = new Set(Object.keys(replacements));
  for (const sampler of Object.values(copy.program.textures)) {
    const key = sampler.parameter;
    if (sampler.engine || !Object.hasOwn(replacements, key)) continue;
    sampler.texture = copy.textureParameters[key] = replacements[key];
    sampler.srgb = !key.endsWith('Normal');
    needed.delete(key);
  }
  if (needed.size) throw new Error('The shader does not read ' + [...needed].join(', ') + '.');
  return copy;
}

function input(page, role) {
  const id = Object.keys(page.textures).find(key => page.textures[key].role === role);
  if (!id) throw new Error('Missing ' + role + ' for paint material ' + page.id + '.');
  return id;
}

function install(textures, extra) {
  for (const [key, row] of Object.entries(extra ?? {})) textures[key] ??= row;
}

export function createPaintMaterials({ scene, material, materialCache, materialKey, track,
                                       picture = readMaterial, bake = (ground, known, signal) =>
                                         call('POST', '/generated/baked-pages.json', { ground, known }, { init: { signal } }) }) {
  const pictures = new Map(), pages = new Map();
  const shared = new WeakMap();
  let serial = 0;

  // Successive brush strokes normally touch only a few pages. Keep the other decoded textures
  // and their materials alive until the last mesh (or request borrowing them) is released.
  function drop(page) {
    if (--page.refs) return;
    if (page.key) shared.get(page.data).delete(page.key);
    delete page.data.materials[page.id];
    for (const key of page.keys) {
      materialCache.get(key)?.then(m => m.dispose(), () => {});
      materialCache.delete(key);
    }
    for (const id of page.textures) {
      if (--page.data.textures[id].refs) continue;
      page.data.textures[id]?.release?.();
      delete page.data.textures[id];
    }
  }
  function discard(job) {
    job.request.abort();
    for (const page of job.used) drop(page);
    if (job.previous) discard(job.previous);
  }

  function release(key) {
    const job = pages.get(key);
    if (!job) return;
    pages.delete(key);
    discard(job);
  }
  function get(ref) {
    const key = [ref.asset, ref.revision, versions.get(ref.asset)].join('|');
    if (pictures.get(ref.asset)?.key !== key) {
      const promise = picture(ref.asset).catch(error => {
        if (pictures.get(ref.asset)?.key === key) pictures.delete(ref.asset);
        throw error;
      });
      pictures.set(ref.asset, { key, promise });
    }
    return pictures.get(ref.asset).promise;
  }

  async function tiled(data, original, layers) {
    const choices = await Promise.all(layers.map(layer => get(layer.source)));
    const bindings = {};
    for (const [i, page] of choices.entries()) {
      install(data.textures, page.textures);
      const slot = layers[i].slot;
      bindings[slot] = input(page, 'Diffuse');
      if (slot !== 'Grass') bindings[slot + '_Normal'] = input(page, 'Normal');
    }
    const id = 'paint:tiled:' + hex16(JSON.stringify([original, bindings]));
    if (!data.materials[id]) {
      const donor = data.materials[original];
      const info = rebind(donor, donor?.program, bindings);
      info.diffuse = bindings.Dirt ?? Object.values(info.program.textures).find(t => t.parameter === 'Dirt')?.texture;
      info.normal = bindings.Dirt_Normal ?? donor.normal;
      data.materials[id] = info;
    }
    return [original, id];
  }

  function baked(data, ground, surfacePaint) {
    // Prepare and apply can ask for the same stroke. Share that request, never a stale asset revision.
    const shape = { ...ground, surfacePaint };
    const key = paintedMesh(shape).key;
    const revision = JSON.stringify(paintSources({ surfacePaint }).map(ref => versions.get(ref.asset)));
    const old = pages.get(key);
    if (old?.data === data && old.revision === revision) return old.promise;
    const job = { data, revision, used: [], serial: ++serial, request: new AbortController() };
    // A material revision can change while its old mesh is still visible. Keep that mesh's
    // last complete set until its replacement has loaded, including on a failed retry.
    if (old?.data === data) job.previous = old.ready ? old : old.previous;
    if (old && old !== job.previous) {
      old.previous = null;
      discard(old);
    }
    function cancel() {
      if (pages.get(key) !== job || job.ready) return;
      if (job.previous) pages.set(key, job.previous);
      else pages.delete(key);
      job.previous = null;
      discard(job);
    }
    function ready() {
      job.request.signal.throwIfAborted();
      job.ready = true;
      if (job.previous) discard(job.previous);
      job.previous = null;
    }
    if (!shared.has(data)) shared.set(data, new Map());
    const available = shared.get(data);
    const known = [...available.values()].slice(-256);
    for (const page of known) page.refs++;
    const promise = bake(shape, known.map(p => p.key), job.request.signal).then(result => {
      if (job.request.signal.aborted || scene() !== data) throw new Error('The active paint changed.');
      const { base, values } = result;
      if (!base?.record || !result.pages?.length) throw new Error('Cannot draw the baked paint pages.');
      install(data.textures, base.textures);
      for (const page of result.pages) {
        const held = available.get(page.key);
        if (held) {
          held.refs++;
          job.used.push(held);
          continue;
        }
        const bindings = {};
        const id = 'paint:baked:' + job.serial + ':' + page.slot;
        const own = { data, id, key: page.key, refs: 1, keys: new Set(), textures: [] };
        job.used.push(own);
        if (own.key) available.set(own.key, own);
        for (const [slot, role] of [['Diffuse', 'diffuse'], ['Normal', 'normal'], ['Spc_Ems_Mpc_Opc', 'packed']]) {
          const url = page[role];
          if (typeof url !== 'string' || !/^\/generated\/baked-pages\/[0-9a-f]{64}\.png$/.test(url))
            throw new Error('Missing baked ' + role + ' texture.');
          // A constant packed map in particular can serve hundreds of pages.
          const texture = 'paint:baked:' + role + ':' + url;
          own.textures.push(texture);
          data.textures[texture] ??= { url, srgb: role !== 'normal', role: slot, refs: 0 };
          data.textures[texture].refs++;
          bindings[slot] = texture;
        }
        if (!data.materials[id]) {
          const info = rebind(base.record, base.program, bindings);
          info.render = Object.fromEntries(Object.entries(info.render ?? {}).filter(([k]) => !k.startsWith('opacity')));
          info.scalars = { ...info.scalars, ...values?.scalars };
          info.vectors = { ...info.vectors, ...values?.vectors };
          data.materials[id] = { ...info, diffuse: bindings.Diffuse, normal: bindings.Normal, emissive: null, opacity: null };
        }
      }
      // An evicted PNG can be redrawn. Only retry the original immutable URL, even if an asset changed.
      const refresh = () => job.retry ??= bake(shape, [], job.request.signal);
      return { slots: result.pages.map(p => p.slot), used: job.used, refresh, ready, cancel };
    }).finally(() => known.forEach(drop)).catch(error => {
      cancel();
      throw error;
    });
    pages.set(key, Object.assign(job, { promise }));
    return promise;
  }

  async function prepare(o, ground, surfacePaint, originals = o.lookMaterials ?? o.materials) {
    const data = scene();
    const spec = surfacePaint?.surfaces[0]?.palette;
    const changed = spec?.mode === 'tiled' ? spec.layers.filter(layer => layer.source) : [];
    if (!changed.length && spec?.mode !== 'baked') return originals;
    const batch = changed.length ? null : await baked(data, ground, surfacePaint);
    try {
      const ids = await loadMaterials(data, o, originals, changed, batch);
      if (scene() !== data) throw new Error('The open map changed while preparing paint.');
      batch?.ready();
      return ids;
    } catch (error) {
      batch?.cancel();
      throw error;
    }
  }

  async function loadMaterials(data, o, originals, changed, batch) {
    if (batch?.slots.some((slot, i) => slot !== originals.length + i))
      throw new Error('The baked pages do not match the painted mesh.');
    const ids = batch ? [...originals, ...batch.used.map(page => page.id)] : await tiled(data, originals[0], changed);
    if (scene() !== data) throw new Error('The open map changed while preparing paint.');
    const load = () => Promise.all(ids.slice(originals.length).map((id, i) => {
      const [key, tint] = materialKey(o, id);
      batch?.used[i].keys.add(key);
      track(materialCache, key, () => material(id, tint));
      return materialCache.get(key);
    }));
    try { await load(); }
    catch (error) {
      if (!batch || !error.paintExpired) throw error;
      await batch.refresh();
      await load();
    }
    return ids;
  }
  return { prepare, release };
}
