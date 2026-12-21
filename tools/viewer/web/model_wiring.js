// A placed model of the user's assets on the page (the asset library plan, 7.3 and 7.4; research/editor-contracts.md
// sections 26 and 27): its asset's page record read from the server (asset_page.py), its mesh and materials put in the
// scene's tables, and the piece drawn in them. made_models.js holds what is pure about it. Here:
// - the records (readModels, recordOf, entryOf): each asset's read once a page, its slots' materials and textures put
//   in the scene's tables (one material a slot, one texture a key, shared by every placement); an asset the server
//   lacks is kept as missing, with what the server said of it;
// - the meshes (modelMeshes, the glTF loader's wrapper app.js makes once): an asset's mesh at scale one is the server's
//   file, shared; at another signed scale it is made from that one on the page (made_models.js scaledArrays), one
//   geometry for each scale; a box (a model whose files have not come, a missing one) is drawn by the page itself;
// - a placement's shape (modelShape: scene_pieces.js madeShapeOf's for kind 'model'): its mesh while its files are
//   here, else its box, the mesh asked for and drawn in place of the box when it comes (builtModel, swap);
// - its template (modelSource): the piece a placement is made as, its own and not its donor's (a model is drawn in
//   its own mesh and listed by its own box), its record's `from` the donor model_donor.js chooses in this map, else
//   the hint it had (the Build chooses again);
// - a change of its numbers (applyModel: a mirror or a size writes `generated.scale`, never `sizeBy`);
// - whether its mesh is drawn now (meshReady: Drop to surface lands on what is drawn, never on its box).
//
// createModelWiring takes what it needs of app.js as one argument object, when app.js makes it. Its own state is the
// records read and the roots waiting for their mesh.
import * as THREE from 'three';
import { call } from './api.js';
import { readModel as fetchModel } from './asset_api.js';
import { usesOf } from './asset_breaks_rules.js';
import { builderMode, chooseToken, clipboard, data, geometryCache, libraryScope, nextChooseToken, pieces, roots, selected,
         setClipboard } from './editor_state.js';
import { movedMatrix } from './gizmo.js';
import { isModel, modelBoxKey, modelMeshKey, ownMesh, scaledArrays, scaledBox, sceneBounds, scaleOf, scaleText } from './made_models.js';
import { chooseDonor } from './model_donor.js';
import { keptCorners } from './model_light_rules.js';

/** The address a box's mesh is drawn from (never asked of the server: modelMeshes makes it). */
export const MODEL_BOX_URL = '/models/box.glb';
// The material ids of a box: one whose files are coming, one whose asset is missing.
export const LOADING = 'model:loading', MISSING = 'model:missing';
// A marker's box where nothing is known of a missing model's size: a tile across, a level up, about its pivot.
const MARKER = [-48, -48, 0, 48, 48, 64];
// The hint a model placed where no plain piece lends (the prefab builder, a map without one): the blank test stage's
// plate, which lends for any prefab (model_donor_cases.json); nothing is read of it, and the Build chooses again.
export const BLANK_HINT = Object.freeze({ package: 'CTerrorTest_Blank', level: 'base', actor: 'TheWorld.PersistentLevel.StaticMeshActor_0' });
const IDENTITY = new THREE.Matrix4().toArray();
const AXES = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]];

/** The glTF loader with models' meshes: a box's made here, a scaled mesh made from the one at scale one (read once,
 *  shared). `meshes`: () => the scene's meshes. Returns the loader. */
export function modelMeshes(loader, meshes) {
  const load = loader.loadAsync.bind(loader), bases = new Map();
  loader.loadAsync = async (url, ...rest) => {
    const path = String(url);
    if (path.startsWith(MODEL_BOX_URL)) return boxScene(meshes()?.[decodeURIComponent(path.split('#')[1] ?? '')]);
    if (!path.includes('/cache-assets/')) return load(url, ...rest);
    const [file, hash] = path.split('#');
    if (!bases.has(file)) {
      const asked = load(file, ...rest);
      bases.set(file, asked);
      asked.catch(() => { if (bases.get(file) === asked) bases.delete(file); });
    }
    const base = await bases.get(file);
    const scale = /^scale=/.test(hash ?? '') ? hash.slice(6).split(',').map(Number) : null;
    return scale && scale.length === 3 && scale.every(Number.isFinite) ? scaledScene(base, scale) : base;
  };
  return loader;
}
// The model at a signed scale: each primitive's triangles made again from the one at scale one, in its order.
function scaledScene(base, scale) {
  const scene = new THREE.Group();
  base.scene.updateMatrixWorld(true);
  base.scene.traverse(part => {
    if (!part.isMesh) return;
    const g = part.geometry, index = g.index?.array, count = index ? index.length : g.attributes.position.count;
    const pick = (attr, w) => {
      const out = new Float32Array(count * w);
      for (let i = 0; i < count; i++) for (let k = 0; k < w; k++) out[i * w + k] = attr.array[(index ? index[i] : i) * w + k];
      return out;
    };
    const arrays = scaledArrays({ positions: pick(g.attributes.position, 3), normals: pick(g.attributes.normal, 3),
                                  uvs: pick(g.attributes.uv, 2) }, scale);
    const made = new THREE.BufferGeometry();
    made.setAttribute('position', new THREE.Float32BufferAttribute(arrays.positions, 3));
    made.setAttribute('normal', new THREE.Float32BufferAttribute(arrays.normals, 3));
    made.setAttribute('tangent', new THREE.Float32BufferAttribute(arrays.tangents, 4));
    made.setAttribute('uv', new THREE.Float32BufferAttribute(arrays.uvs, 2));
    // (each vertex's corner of the mesh at scale one, by which its light layout is read: model_light_rules.js; the
    // mesh at scale one is drawn as it is, its vertices its corners)
    made.userData.modelCorners = keptCorners(index, arrays.kept);
    made.computeBoundingBox(); made.computeBoundingSphere();
    scene.add(new THREE.Mesh(made, part.material));
  });
  return { scene };
}
// A box the page draws (a model loading, a missing one): see-through faces that pick it, its edges, and a missing one's
// edges dashed and its sides hatched.
const boxMaterials = new Map();
function boxLines(style) {
  if (!boxMaterials.has(style)) {
    boxMaterials.set(style, style === 'missing'
      ? new THREE.LineDashedMaterial({ color: 0xe0b25a, dashSize: 10, gapSize: 7, transparent: true, opacity: 0.95 })
      : new THREE.LineBasicMaterial({ color: 0xb8c7cf, transparent: true, opacity: 0.7 }));
  }
  return boxMaterials.get(style);
}
function boxScene(record) {
  const box = record?.box ?? MARKER, style = record?.model?.missing ? 'missing' : 'loading';
  // (the page's axes: the game's x, z up, y)
  const lo = new THREE.Vector3(box[0], box[2], box[1]), hi = new THREE.Vector3(box[3], box[5], box[4]);
  const size = hi.clone().sub(lo).max(new THREE.Vector3(1, 1, 1)), centre = lo.clone().add(hi).multiplyScalar(0.5);
  const scene = new THREE.Group();
  const faces = new THREE.BoxGeometry(size.x, size.y, size.z).translate(centre.x, centre.y, centre.z);
  scene.add(new THREE.Mesh(faces));
  const edges = new THREE.LineSegments(new THREE.EdgesGeometry(faces), boxLines(style));
  if (style === 'missing') {
    // the hatching: lines across each side at 45 degrees, every 16 units, and the dashed edges
    const points = [], step = 16;
    const side = (o, u, v, lu, lv) => {
      for (let d = step; d < lu + lv; d += step) {
        const a = Math.max(0, d - lv), b = Math.min(d, lu);
        points.push(o.clone().addScaledVector(u, a).addScaledVector(v, d - a), o.clone().addScaledVector(u, b).addScaledVector(v, d - b));
      }
    };
    const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1);
    for (const z of [lo.z, hi.z]) side(new THREE.Vector3(lo.x, lo.y, z), X, Y, size.x, size.y);
    for (const x of [lo.x, hi.x]) side(new THREE.Vector3(x, lo.y, lo.z), Z, Y, size.z, size.y);
    side(new THREE.Vector3(lo.x, hi.y, lo.z), X, Z, size.x, size.z);
    const hatch = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(points),
                                         new THREE.LineBasicMaterial({ color: 0xe0b25a, transparent: true, opacity: 0.45 }));
    hatch.raycast = () => {};
    scene.add(hatch);
    edges.computeLineDistances();
  }
  edges.raycast = () => {};
  scene.add(edges);
  return { scene };
}

export function createModelWiring({ buildRoot, flashHint, gizmo, gltfLoader, loaded, material, materialCache, materialKey, pickables,
                                    sceneChanged, select, startPlacing, stopPlacing, track }) {
  const asked = new Map(), entries = new Map();      // asset id -> Promise of its entry; the entries come
  // An asset's entry: { record } (its page record), or { missing: true, said } (what the server said: its 404's body,
  // or a 409's or 422's), the words a hint says.
  function readModel(aid) {
    // A network failure (status zero) is retried by the next reader. Keep request identity until then, so an
    // older completion can follow its replacement even when that replacement failed.
    if (!asked.has(aid) || entries.get(aid)?.status === 0) {
      entries.delete(aid);
      const promise = fetchModel(aid)
        .then(record => ({ record }), error => ({ missing: true, status: error.status ?? 0, said: error.body ?? {}, words: error.message }))
        .then(entry => {
          if (asked.get(aid) !== promise) return asked.get(aid);
          entries.set(aid, entry);
          if (entry.record) register(entry.record);
          return entry;
        });
      asked.set(aid, promise);
    }
    return asked.get(aid);
  }
  /** The assets' entries read (each once a page): a list of the words of those that are missing. */
  async function readModels(ids) {
    const got = await Promise.all([...new Set(ids)].map(readModel));
    return got.filter(e => e.missing);
  }
  const entryOf = aid => entries.get(aid) ?? null;
  const recordOf = aid => entries.get(aid)?.record ?? null;
  // A record's materials and textures in the scene's tables (again for a scene opened since: data is the scene's).
  function register(record) {
    if (!data) return;
    for (const [id, m] of Object.entries(record.materials ?? {})) if (!data.materials[id]) data.materials[id] = m;
    for (const [id, t] of Object.entries(record.textures ?? {})) if (!data.textures[id]) data.textures[id] = t;
  }
  // The boxes' own materials, made here and put in the materials' cache as if loaded (material() never makes them)
  const boxFaces = {
    [LOADING]: new THREE.MeshBasicMaterial({ color: 0x9fb2bd, transparent: true, opacity: 0.18, depthWrite: false }),
    [MISSING]: new THREE.MeshBasicMaterial({ color: 0xe0b25a, transparent: true, opacity: 0.1, depthWrite: false, side: THREE.DoubleSide }),
  };
  function boxMaterialsReady() {
    for (const [id, m] of Object.entries(boxFaces)) {
      if (data && !data.materials[id]) data.materials[id] = { name: id === LOADING ? 'Model (its files coming)' : 'Model (missing)', render: { family: 'model-box' } };
      track(materialCache, materialKey({}, id)[0], () => Promise.resolve(m));
    }
  }
  // A box's mesh record: its box in its own frame (game axes) and what it stands for.
  function boxMesh(what, box, model) {
    const key = modelBoxKey(what, box);
    if (!data.meshes[key]) data.meshes[key] = { name: model.name, kind: 'static', made: true, model, box: [...box],
      url: `${MODEL_BOX_URL}#${encodeURIComponent(key)}`, bounds: sceneBounds(box), sections: [{ slot: 0, count: 1 }] };
    return key;
  }
  // The mesh record of an asset at a signed scale (one for every placement of that size).
  function realMesh(record, scale) {
    const key = modelMeshKey(record.digest, scale);
    if (!data.meshes[key]) {
      // (its box stands in where its mesh can't be read: scene_pieces.js buildRoot's fallback, which says why)
      const box = boxMesh(`failed:${record.digest}:${scaleText(scale)}`, scaledBox(record.facts.box, scale), { asset: record.id, name: record.name });
      data.meshes[key] = { name: record.name, kind: 'static', made: true, fallback: { mesh: box, materials: [LOADING] },
        model: { asset: record.id, digest: record.digest, scale: [...scale], triangles: record.facts.triangles },
        url: `${record.mesh.url}${ownMesh(scale) ? `#scale=${scaleText(scale)}` : ''}`,
        bounds: sceneBounds(scaledBox(record.facts.box, scale)),
        sections: record.mesh.sections.map(slot => ({ slot, count: 1 })) };
    }
    return key;
  }
  const materialsOf = record => record.mesh.sections.map(s => record.slots[s].material);
  const loadMesh = key => {
    track(geometryCache, key, () => gltfLoader.loadAsync(data.meshes[key].url));
    return geometryCache.get(key);
  };

  /** A placement's { mesh, materials } (scene_pieces.js madeShapeOf's): its asset's mesh at its scale when that has
   *  come; its box while it comes (the mesh asked for now), or when the asset is missing; {} while its record has not
   *  been read (its template's own, a box: modelSource). */
  function modelShape(template, generated) {
    if (!data) return {};
    boxMaterialsReady();
    const aid = generated?.model?.asset, scale = scaleOf(generated), entry = entries.get(aid);
    if (!entry) { void readModel(aid); return {}; }
    if (entry.missing) {
      const box = entry.said?.deleted?.facts?.box ?? MARKER;
      return { mesh: boxMesh(`missing:${aid}:${scaleText(scale)}`, scaledBox(box, scale), { missing: true, asset: aid, name: `${aid} (missing)`, entry }),
               materials: [MISSING] };
    }
    register(entry.record);
    const key = realMesh(entry.record, scale);
    if (loaded(geometryCache, key)) return { mesh: key, materials: materialsOf(entry.record) };
    void loadMesh(key)?.catch(() => null);
    return { mesh: boxMesh(`loading:${entry.record.digest}:${scaleText(scale)}`, scaledBox(entry.record.facts.box, scale),
                           { loading: key, asset: aid, name: entry.record.name }), materials: [LOADING] };
  }
  /** Each record's asset id of the placed models among `records` (a project's added records, a prefab's pieces). */
  const modelsOf = records => (records ?? []).filter(r => r?.generated?.kind === 'model' && typeof r.generated.model?.asset === 'string')
    .map(r => r.generated.model.asset);
  /** Whether a placed model's own mesh is drawn now (not its box): Drop to surface takes it, or says why not. */
  const meshReady = o => isModel(o) && !data.meshes[o.mesh]?.box && Boolean(loaded(geometryCache, o.mesh));

  // ---- a root drawn as a box gets its mesh when it comes (scene_pieces.js buildRoot tells of each one built)
  const waiting = new Set();
  function builtModel(root) {
    // (drawn as a box: Drop to surface neither drops it nor lands on it, drop_mesh.js)
    root.userData.modelBox = Boolean(data.meshes[root.userData.source.mesh]?.box);
    const o = root.userData.source, wanted = data.meshes[o.mesh]?.model?.loading;
    if (!wanted) return;
    waiting.add(root);
    loadMesh(wanted)?.then(() => {
      if (!waiting.delete(root)) return;
      const shape = modelShape(o, o.added.generated);
      if (shape.mesh && shape.mesh !== o.mesh) void swap(root, shape);
    }, () => {
      waiting.delete(root);
      const record = recordOf(o.added.generated.model.asset);
      if (record && !record.warned) { record.warned = true; flashHint(`${record.name}: its mesh could not be read, so the view draws its box; the Build makes it from your library`); }
    });
  }
  // A root's parts drawn again in another mesh (its box's in its own, a size's or a mirror's): a piece made as its
  // source is and its parts taken, the root kept (its pose, selection, groups and history stay as they are).
  async function swap(root, shape) {
    const o = root.userData.source, token = root.userData.modelToken = (root.userData.modelToken ?? 0) + 1;
    const aid = o.added.generated.model.asset, request = asked.get(aid), scene = data;
    const current = () => data === scene && asked.get(aid) === request && root.userData.modelToken === token;
    let fresh;
    try { fresh = await buildRoot({ ...o, mesh: shape.mesh, materials: [...shape.materials] }); }
    catch (error) {
      if (current()) flashHint(`${data.meshes[shape.mesh]?.name ?? 'The model'} could not be drawn (${error.message}): the view keeps what it drew`);
      return;
    }
    waiting.delete(fresh);       // (the root kept is the one that waits: told again below)
    if (!current()) return;
    waiting.delete(root);
    o.mesh = shape.mesh; o.materials = [...shape.materials];
    root.userData.modelBox = Boolean(data.meshes[shape.mesh]?.box);      // (before the panel is filled again: Drop's row)
    const old = new Set(root.userData.parts);
    root.clear();
    for (const child of [...fresh.children]) root.add(child);
    root.userData.parts = fresh.userData.parts;
    if (roots.get(o.id) === root) pickables.splice(0, pickables.length, ...pickables.filter(p => !old.has(p)), ...root.userData.parts);
    root.updateMatrixWorld(true);
    sceneChanged();
    if (selected === o.id) select(o.id, false, true);
    // (a box's drawn mesh comes later: told again)
    builtModel(root);
  }
  /** A placed model's numbers and pose set (a mirror's, a size's, or their undo): its pose, its scale, its mesh drawn
   *  anew for its scale (no undo step: the caller records one). */
  async function applyModel(root, state) {
    const o = root.userData.source;
    o.added = { ...o.added, generated: structuredClone(state.generated) };
    gizmo.applyMatrices([root], [movedMatrix(o, state.location, state.rotation, null)], [null]);
    root.updateMatrixWorld(true);
    const shape = modelShape(o, o.added.generated);
    if (shape.mesh && shape.mesh !== o.mesh) await swap(root, shape);
    else { sceneChanged(); if (selected === o.id) select(o.id, false, true); }
  }

  /** The template a placed model is made as (addedObject's), from its record (an added record, a prefab's piece, or the
   *  Add panel's { generated }): a piece of its own, its donor the one model_donor.js chooses in this map, the record's
   *  `from` a hint (the Build chooses again). Its mesh is its box until its own is drawn (modelShape). */
  function modelSource(rec) {
    boxMaterialsReady();
    const g = rec.generated, aid = g.model.asset, entry = entries.get(aid), hint = rec.from ?? null;
    const donor = !builderMode && data?.objects ? chooseDonor(data.objects, data.name, hint) : null;
    const from = donor?.from ?? hint ?? BLANK_HINT;
    const lend = donor ? data.objects.find(x => x.actor === donor.actor && x.layer === 'base') : null;
    const box = entry?.record?.facts?.box ?? entry?.said?.deleted?.facts?.box ?? MARKER;
    // (a model whose asset breaks in battle carries its record's `breaks` and their words, asset_breaks.describe's)
    const model = entry?.record ? { asset: aid, name: entry.record.name, collision: entry.record.collision, flags: entry.record.flags ?? null,
                                    ...(entry.record.breaks ? { breaks: entry.record.breaks, breaksWords: entry.record.breaksWords ?? [] } : {}) }
      : { asset: aid, name: aid, collision: { mode: 'hulls' }, flags: null, missing: Boolean(entry?.missing) };
    return { id: `model:${aid}`, actor: from.actor, component: donor?.component ?? rec.components?.[0] ?? `${from.actor}.StaticMeshComponent_0`,
      sourcePackage: from.package, layer: from.level ?? 'base', editorLayers: [], actorClass: 'XComLevelActor', archetype: 'None',
      mesh: boxMesh(`loading:${aid}`, box, { loading: null, asset: aid, name: model.name }), materials: [LOADING],
      location: [0, 0, 0], rotation: [0, 0, 0], scale: [1, 1, 1], matrix: [...IDENTITY], tint: [1, 1, 1, 1],
      componentTransform: AXES.map(r => [...r]), prefab: null, partner: null, referencedBy: [], breaks: [], destruction: null,
      // (its copy keeps its donor's component and so its cutout flag, cloned with it, native_copy: a floor lists it and
      // the cutaway cuts it by that flag, as the Build lists it; KB-202)
      environment: false, cutout: Boolean(lend?.cutout), hidden: false, floors: [], areaLights: [],
      // (what the Build makes of it: a level piece whose flags are its roles, collision as its asset's mode)
      pieceFlags: lend?.pieceFlags ?? { family: 'level', raw: {}, collides: model.collision.mode !== 'none', bodySetup: true },
      collides: model.collision.mode !== 'none', model };
  }
  /** Why a map gives a model no donor (words for the hint), or null: the Build leaves it out until the map has one. */
  function donorWhy() {
    if (builderMode || !data?.objects) return null;
    return chooseDonor(data.objects, data.name, null) ? null
      : 'this map has no plain piece to copy a model from (a piece of its own level that collides, at its own size): '
        + 'the Build leaves models out until it has one, such as a floor plate placed from This map';
  }
  /** The asset's mesh at a scale read now (a prefab's card and placing draw it, not its box). */
  async function meshFor(generated) {
    const entry = await readModel(generated.model.asset);
    if (!entry.record) return null;
    const key = realMesh(entry.record, scaleOf(generated));
    try { await loadMesh(key); } catch { return null; }
    return key;
  }
  /** A placed model's collision solids at its mesh's scale (each a flat list of its triangles' corners, game axes, as
   *  the map's collision.json gives a piece's: cover_wiring.js collisionMesh), or null for a box or an unknown mesh. */
  function solidsOf(mesh) {
    const m = data?.meshes[mesh]?.model;
    if (!m?.digest) return null;
    const record = recordOf(m.asset);
    if (!record?.collision?.solids || record.collision.mode === 'none') return null;
    return record.collision.solids.map(t => t.map((v, i) => v * m.scale[i % 3]));
  }
  /** The records and meshes of the placements `records` (a project's added records) read ahead, each asset's mesh at
   *  each of its scales once (project_open.js startModels, while the base pieces load). */
  async function readAhead(records) {
    await readModels(modelsOf(records));
    const wanted = new Map(records.map(r => [`${r.generated.model.asset}|${scaleText(scaleOf(r.generated))}`, r.generated]));
    await Promise.all([...wanted.values()].map(g => meshFor(g)));
  }
  /** An asset read again (saved, imported, reimported, deleted or restored since; the asset view, the Assets side): its
   *  entry, and every placement of it drawn again in its record's mesh at its scale (a box while that comes; a missing
   *  one's box where it is gone), taking what its template takes of the record with it (followRecord). */
  async function refreshAsset(aid) {
    asked.delete(aid);
    const request = readModel(aid), entry = await request;
    if (asked.get(aid) !== request) return entry;      // its successor owns the redraw
    for (const root of [...roots.values()]) {
      const o = root.userData.source;
      if (root.userData.deleted || !isModel(o) || o.added.generated.model.asset !== aid) continue;
      const followed = followRecord(o);
      const shape = modelShape(o, o.added.generated);
      // (a slot's material named anew: a bound material saved since, asset_page.py's slots)
      if (shape.mesh && (shape.mesh !== o.mesh || String(shape.materials) !== String(o.materials ?? ''))) void swap(root, shape);
      else if (followed) { sceneChanged(); if (selected === o.id) select(o.id, false, true); }
    }
    return entry;
  }
  // An import, deletion or restore can also replace a record that has not arrived yet.
  const refreshIfRead = aid => asked.has(aid) ? refreshAsset(aid) : null;
  /** A placement's template brought up to its asset's record as read now, as modelSource makes one: its break, flags and
   *  collision (its `model`), whether it collides and the flags it is planned on, which its Durability, Flags and Model
   *  sections and the floors read (KB-188). Whether any changed. */
  function followRecord(o) {
    const fresh = modelSource(o.added);
    const was = JSON.stringify([o.model ?? null, o.collides, o.pieceFlags ?? null]);
    o.model = fresh.model; o.collides = fresh.collides; o.pieceFlags = fresh.pieceFlags;
    return JSON.stringify([o.model, o.collides, o.pieceFlags]) !== was;
  }
  /** A material from pictures saved (the material view): every model read whose slot is bound to it read again, and
   *  its placements drawn in it as it is now. */
  function materialSaved(id) {
    // A pending model's bindings are not known yet and its reply can still contain the previous material.
    const bound = [...asked.keys()].filter(aid => !entries.has(aid) || entries.get(aid).record?.slots?.some(s => s.bound === id));
    return Promise.all(bound.map(refreshAsset));
  }
  /** The listing of the user's models (the Add panel's Models scope). */
  const listing = (words = '') => call('GET', `/assets/models.json${words ? `?q=${encodeURIComponent(words)}` : ''}`);
  /** The asset id of each placed model in what is open now, a placement an entry. */
  const placedAssets = () => [...roots.values()].filter(r => !r.userData.deleted && isModel(r.userData.source))
    .map(r => r.userData.source.added.generated.model.asset);
  /** How many times this map places the asset `aid` now. */
  const placements = aid => placedAssets().filter(id => id === aid).length;
  /** How many placements in what is open use the asset `aid`: placing it, or placing a model whose record, as the page
   *  has read it (every placement's is read as it is drawn), leaves it as its wreck. The Import window's Replace counts
   *  these, as the server counts saved work (asset_breaks_rules.js usesOf, KB-195). */
  const usesHere = aid => usesOf(placedAssets(), aid, recordOf);
  /** A model at scale one ready to draw (its record, mesh and materials read): { parts (a clip's entries), box (its
   *  box, the view's axes), name }, or null where it can't be read. The Models tab's picture and its placing. */
  async function picture(aid) {
    const entry = await readModel(aid);
    if (!entry.record) return null;
    const r = entry.record, generated = { kind: 'model', version: 1, model: { asset: aid, revision: r.revision } };
    if (!await meshFor(generated)) return null;
    await Promise.all(materialsOf(r).map(id => {
      const [key, tint] = materialKey({}, id);
      track(materialCache, key, () => material(id, tint));
      return materialCache.get(key)?.catch(() => null);
    }));
    const b = r.facts.box;
    return { parts: [{ source: modelSource({ generated }), matrix: new THREE.Matrix4(), state: { tinted: false, flags: null, generated,
                                                                                               blasts: null, breaksFurther: false } }],
             box: new THREE.Box3(new THREE.Vector3(b[0], b[2], b[1]), new THREE.Vector3(b[3], b[5], b[4])), name: r.name };
  }
  /** A row of the Models tab chosen: the model on the pointer, placed as a piece of the Add panel is (a click puts it
   *  down, Shift+click more, Esc stops: clipboard.js); null stops. A map that lends it no donor is told why. */
  async function chooseModel(entry) {
    const token = nextChooseToken();
    if (!entry) { stopPlacing(); return; }
    const ready = await picture(entry.model.id);
    if (token !== chooseToken || !pieces.open || libraryScope !== 'models') return;
    if (!ready) { flashHint(`${entry.name} could not be read from your library: ${entryOf(entry.model.id)?.words ?? 'its files'}`); return; }
    // (not the All maps library's entry: a model is no piece of a map, and heads none of its recently used)
    setClipboard({ entries: ready.parts, pivot: [0, 0, 0], pivotIndex: 0, name: ready.name });
    startPlacing(clipboard, entry);
    const why = donorWhy();
    if (why) flashHint(`${ready.name}: ${why}`);
  }

  return { applyModel, builtModel, chooseModel, donorWhy, entryOf, listing, meshFor, meshReady, modelShape, modelSource, modelsOf,
           materialSaved, picture, placements, readAhead, readModels, recordOf, refreshAsset, refreshIfRead, solidsOf, usesHere };
}
