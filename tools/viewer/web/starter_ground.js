// A New map owns a single world-space field. Keep the stock actors selectable and ask
// Build's layout reader which of them still participate after a move, deletion or resize.
import * as THREE from 'three';
import { sendJson } from './api.js';
import { builderMode, data, project, roots, selected, setStarterSurface, starterSurface, stage } from './editor_state.js';
import { SCHEMA_VERSION } from './project.js';
import { starterAssignment, paintFits } from './surface_paint.js';
import { brushProblem, withStroke } from './ground_brush.js';

const PLANE = 'Level_Design_Construction_Kit.Meshes.CFloor_864';
const donor = { package: 'CLrgScout_Stonewall', actor: 'TheWorld.PersistentLevel.XComLevelActor_57' };
const look = { mesh: 'grassPlanes.grassPlaneFlat', material: 'GroundForest.Materials.GroundForest_Dirt', measure: 1 };

async function request(path, document, block) {
  const response = await sendJson('POST', '/generated/starter-' + path, { document, block });
  if (!response.ok) throw Error((await response.json()).error ?? 'Could not draw the starter ground.');
  return response;
}

export function starterGround({ $, drawLook, editState, flashHint, gizmo, gltfLoader, libraryTemplate, projectChanged,
                                wakeView, world, touchShadows, refreshBaked }, refresh) {
  const proxy = new THREE.Group(), grown = new Map(), live = new Map(), cache = new Map();
  let dirty = true, preparedLayout = null, applied = '', ticket = 0, reading = false, reason = '', layout, material, binding, visible = false;
  const eligible = root => {
    const o = root?.userData.source;
    return Boolean(!builderMode && project?.doc.blankBase && o?.layer === 'base' && !o.added && data?.meshes[o.mesh]?.name === PLANE);
  };
  function generated() {
    const [x0, y0, x1, y1] = layout?.bounds ?? [0, 0, 1, 1];
    return { kind: 'ground', version: 5, ground: { shape: 'patch', free: 1, x0, x1, y0, y1, z0: -1, z1: 2, look } };
  }
  function documentFor(next) {
    const { source, blankBase } = project.doc, { overrides, cleared } = editState();
    return { source, blankBase, stage, overrides, cleared, schemaVersion: SCHEMA_VERSION, ...(next && { starterSurface: next }) };
  }
  async function palette() {
    if (!binding || !data.materials[binding]) {
      const template = await libraryTemplate(donor);
      binding = template.sources.find(o => o.actor === donor.actor)?.materials[0] ?? template.sources[template.pivotIndex].materials[0];
    }
    material = data.materials[binding];
    const why = brushProblem(generated(), material);
    if (why) throw Error(why);
  }
  function releaseUnused(needed) {
    for (const [key, item] of cache) if (!needed.has(key)) {
      cache.delete(key);
      item.then(g => g.scene.traverse(o => o.geometry?.dispose()), () => {});
    }
  }
  async function prepared(doc, ok) {
    await palette();
    const next = await (await request('layout.json', doc)).json();
    const jobs = [...new Map(next.blocks.map(b => [b.preview, b])).values()];
    if (jobs.some(b => !b.preview)) throw Error('Restart the editor server for starter ground.');
    async function worker() {
      while (jobs.length && ok()) {
        const { preview, block } = jobs.shift();
        if (cache.has(preview)) continue;
        const item = request('ground.glb', doc, block).then(r => r.arrayBuffer()).then(b => gltfLoader.parseAsync(b, ''));
        cache.set(preview, item);
        try { await item; } catch (e) { cache.delete(preview); throw e; }
      }
    }
    await Promise.all(Array.from({ length: Math.min(4, jobs.length) }, worker));
    return next;
  }
  // Swap just the visual children. The original object, its transform, flags, collision,
  // edit history and membership of the project's actor lists never change.
  async function display(next, ok) {
    const byActor = new Map(), keep = new Map(), used = new Set(), extra = new Set();
    for (const root of roots.values()) if (eligible(root)) byActor.set(root.userData.source.actor, root);
    for (const block of next?.blocks ?? []) {
      let root = byActor.get(block.actor);
      if (!block.actor) {
        const key = block.block.join(',');
        extra.add(key);
        if (!grown.has(key)) {
          const obj = new THREE.Group(), [x, y, z] = block.location;
          obj.position.set(x, z, y);
          obj.userData = { source: { ...block, id: 'grown-' + key }, parts: [] };
          grown.set(key, obj);
          world.add(obj);
        }
        root = grown.get(key);
      }
      if (!root) continue;
      used.add(block.preview);
      keep.set(root, block);
    }
    for (const [key, obj] of grown) if (!extra.has(key)) { world.remove(obj); grown.delete(key); }
    const changes = [];
    for (const [root] of live) if (!keep.has(root)) changes.push(drawLook(root, { draw: 'whole' }, true));
    for (const [root, block] of keep) if (live.get(root)?.preview !== block.preview || !root.userData.wholeLook) {
      const preview = await cache.get(block.preview);
      if (!ok()) return;
      changes.push(drawLook(root, { draw: 'look', look: { look: 'mesh', mesh: block.preview, preview,
        materials: [block.materials[0], binding] } }, true));
    }
    await Promise.all(changes);
    if (!ok()) return;
    layout = next;
    live.clear();
    for (const pair of keep) live.set(...pair);
    proxy.userData.source = { added: { generated: generated() } };
    releaseUnused(used);
    touchShadows();
    refreshBaked();
    wakeView();
  }
  function changed() { dirty = true; }
  function update() {
    if (!dirty && visible === Boolean(starterSurface)) return;
    dirty = false;
    visible = Boolean(starterSurface);
    if (!visible && !layout && !reading && !reason) return;
    const doc = visible ? documentFor(starterSurface) : null;
    const key = doc ? JSON.stringify(doc) : '';
    if (applied === key && !reason && !reading && [...live.keys()].every(root => root.userData.wholeLook)) return;
    const n = ++ticket, ok = () => n === ticket;
    reason = '';
    reading = true;
    (async () => {
      const next = doc ? (preparedLayout?.key === key ? preparedLayout.next : await prepared(doc, ok)) : null;
      preparedLayout = null;
      if (!ok()) return;
      await display(next, ok);
      if (ok()) applied = key;
    })().catch(e => {
      if (ok()) { reason = e.message; flashHint(reason); }
    }).finally(() => {
      if (ok()) { reading = false; refresh(); }
    });
  }
  function panel(root) {
    const assigned = Boolean(starterSurface), block = live.get(root);
    $('starterAssign').hidden = assigned;
    $('starterRestore').hidden = !assigned;
    $('starterAssign').disabled = reading;
    $('starterNote').textContent = !assigned ? 'Blend dirt, grass and leaves across the original ground planes.'
      : 'World aligned · 192 units per repeat' + (layout ? ' · ' + layout.blocks.length + ' planes · ' + layout.skipped.length + ' skipped' : '');
    const why = reason || (!assigned ? 'Choose Use Ground Forest Dirt above to enable the brush.'
      : !layout ? 'Preparing starter ground…' : !block ? layout.skipped.find(b => b.actor === root.userData.source.actor)?.reason
      ?? 'This plane is outside the active grid.' : '');
    return { g: generated().ground, material, why, block, cost: layout?.forecast.triangles };
  }
  function accept(next) {
    const before = starterSurface;
    const apply = value => { setStarterSurface(value); changed(); projectChanged(); };
    const step = { undo: () => apply(before), redo: () => apply(next) };
    // Keep the four undo captions with the transition they describe, as in the other paint tools.
    if (!next) gizmo.record({ label: 'Restore starter ground', ...step });
    else if (!before) gizmo.record({ label: 'Assign starter ground', ...step });
    else if (next.surfacePaint) gizmo.record({ label: 'Paint starter ground', ...step });
    else gizmo.record({ label: 'Reset starter paint', ...step });
    update();
    refresh();
  }
  $('starterAssign').onclick = async () => {
    if (reading || !eligible(roots.get(selected))) return;
    const owner = project, record = starterAssignment(project.doc.source);
    $('starterAssign').disabled = true;
    try {
      const doc = documentFor(record);
      await palette();
      const next = await (await request('layout.json', doc)).json();
      if (!next.blocks.length) throw Error('No intact starter planes remain in this grid.');
      if (owner === project && !starterSurface && eligible(roots.get(selected))) {
        accept(record);
        $('paintFold').open = true;
      }
    } catch (e) { flashHint(e.message); }
    finally { $('starterAssign').disabled = false; }
  };
  $('starterRestore').onclick = () => {
    if (eligible(roots.get(selected)) && starterSurface) accept(null);
  };
  async function commit(stroke, valid) {
    const before = starterSurface;
    if (!before || !layout) return;
    if (stroke && layout.skipped.length) stroke.clip.excluded = layout.skipped.map(b => b.bounds);
    const { surfacePaint, ...base } = before;
    const paint = stroke ? withStroke(surfacePaint, stroke) : null;
    if (paint === surfacePaint) return;
    const next = paint ? { ...base, surfacePaint: paint } : base;
    if (!paintFits(roots, [], { starter: next, kept: project.carried?.added })) throw Error('The project has reached its paint budget.');
    const doc = documentFor(next), ok = () => valid() && before === starterSurface;
    const key = JSON.stringify(doc), checked = await prepared(doc, ok);
    if (ok() && JSON.stringify(documentFor(next)) === key) {
      preparedLayout = { key, next: checked };
      accept(next);
    }
  }
  function contains(x, y) {
    return layout?.blocks.some(({ clip: [a, b, c, d] }) => x >= a && x <= c && y >= b && y <= d);
  }
  return { proxy, changed, eligible, contains, panel, commit, update, generated };
}
