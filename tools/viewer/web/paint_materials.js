// The same compiled shader as the original donor, with EXP-217's measured texture parameters replaced.
// The GLB keeps the original sides in slot zero. A tiled top gets one new slot, baked pages one each.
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
                                       picture = readMaterial, bake = ground => call('POST', '/generated/baked-pages.json', { ground }) }) {
  const pictures = new Map(), pages = new Map();
  let serial = 0;

  // A baked page owns all its generated maps. Keep shared game resources and the donor untouched.
  // Resolve pending texture loads before disposing them, even when an edit was cancelled in flight.
  function discard(job) {
    job.discarded = true;
    for (const id of job.materials) delete job.data.materials[id];
    for (const key of job.keys) {
      materialCache.get(key)?.then(m => m.dispose(), () => {});
      materialCache.delete(key);
    }
    for (const id of job.textures) {
      job.data.textures[id]?.release?.();
      delete job.data.textures[id];
    }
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

  function baked(data, original, ground, surfacePaint) {
    // Prepare and apply can ask for the same stroke. Share that request, never a stale asset revision.
    const shape = { ...ground, surfacePaint };
    const key = paintedMesh(shape).key;
    const revision = JSON.stringify([original, paintSources({ surfacePaint }).map(ref => versions.get(ref.asset))]);
    const old = pages.get(key);
    if (old?.data === data && old.revision === revision) return old.promise;
    const job = { data, revision, materials: [], textures: [], keys: new Set(), serial: ++serial };
    const promise = bake(shape).then(result => {
      if (job.discarded || scene() !== data) throw new Error('The active paint changed.');
      const { base, values } = result;
      if (!base?.record || !result.pages?.length) throw new Error('Cannot draw the baked paint pages.');
      install(data.textures, base.textures);
      const ids = [original];
      for (const page of result.pages) {
        const bindings = {};
        const id = 'paint:baked:' + job.serial + ':' + page.slot;
        for (const [slot, role] of [['Diffuse', 'diffuse'], ['Normal', 'normal'], ['Spc_Ems_Mpc_Opc', 'packed']]) {
          const url = page[role];
          if (!url?.startsWith('data:image/png;base64,')) throw new Error('Missing baked ' + role + ' texture.');
          const texture = id + ':' + role;
          job.textures.push(texture);
          data.textures[texture] = { url, srgb: role !== 'normal', role: slot };
          bindings[slot] = texture;
        }
        if (!data.materials[id]) {
          const info = rebind(base.record, base.program, bindings);
          info.render = Object.fromEntries(Object.entries(info.render ?? {}).filter(([k]) => !k.startsWith('opacity')));
          info.scalars = { ...info.scalars, ...values?.scalars };
          info.vectors = { ...info.vectors, ...values?.vectors };
          data.materials[id] = { ...info, diffuse: bindings.Diffuse, normal: bindings.Normal, emissive: null, opacity: null };
          job.materials.push(id);
        }
        if (page.slot !== ids.length) throw new Error('The baked pages do not match the painted mesh.');
        ids.push(id);
      }
      return { ids, job };
    }).catch(error => {
      if (pages.get(key) === job) release(key);
      throw error;
    });
    if (old) discard(old);
    pages.set(key, Object.assign(job, { promise }));
    return promise;
  }

  async function prepare(o, ground, surfacePaint) {
    const data = scene(), original = o.lookMaterials?.[0] ?? o.materials[0];
    const spec = surfacePaint?.surfaces[0]?.palette;
    const changed = spec?.mode === 'tiled' ? spec.layers.filter(layer => layer.source) : [];
    if (!changed.length && spec?.mode !== 'baked') return [original];
    const { ids, job } = changed.length ? { ids: await tiled(data, original, changed) }
      : await baked(data, original, ground, surfacePaint);
    if (scene() !== data) throw new Error('The open map changed while preparing paint.');
    await Promise.all(ids.slice(1).map(id => {
      const [key, tint] = materialKey(o, id);
      job?.keys.add(key);
      track(materialCache, key, () => material(id, tint));
      return materialCache.get(key);
    }));
    return ids;
  }
  return { prepare, release };
}
