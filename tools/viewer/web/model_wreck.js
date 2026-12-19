// A placed model that breaks, in the map view and the prefab builder (the asset library plan, 32.1 and section 40's
// answer 7; mock design 7A's placement; stage B2; contracts 27h). Its asset says how it breaks (asset_breaks.py), a
// placement only its durability (durability.js), so here:
// - its Model section's line, naming its wreck and its effect and blast presets by name, with the blast's reach and
//   damage (asset_breaks_rules.js placedWords), and Open the asset (the asset view, where it is set);
// - Show the wreck: its wreck drawn where it stands, at the placement's pose and signed scale after the asset's own
//   offset to it (tools/bake/model_wrecks.py's rule), its own mesh put away meanwhile. A look on request: nothing of
//   the map changes, and it is forgotten with the page (until a placement can start broken, as a prop's Damage does);
// - its blast's ring round it, on the ground, while it is picked, and the map's tiles whose middles it reaches tinted
//   (blast_ring.js, in ember).
// The presets are the server's (GET /assets/presets.json: asset_break_page.py), read once a page; a blast's place,
// radius and reach on a placement are the Build's there, the server's for the model at the placement's signed scale
// (GET /assets/models/<id>/reach.json?scale=: the compiler's rule, so the small blast, counted from the model's sides,
// stands at its collision box's middle, its mirror counted), read once an asset's content and scale (stage B3).
// createModelWreck takes what it needs of app.js as one argument object; tick() runs each frame.
import * as THREE from 'three';
import { call } from './api.js';
import { offsetOf, placedRings, placedWords, ringsOf, tilesReached, wreckPose } from './asset_breaks_rules.js';
import { makeBlastRing } from './blast_ring.js';
import { isModel, scaleOf, scaleText } from './made_models.js';
import { gridOrigin } from './map_grid.js';
import { roots } from './editor_state.js';

export function createModelWreck({ $, content, flashHint, models, open, previewGroup, selection }) {
  const shown = new Map();         // root id -> { wid, group } of a placement whose wreck is shown
  const rings = new Map();         // root id -> { ring, tiles } of its blast while it is picked
  const reaches = new Map();       // an asset's content and a scale -> the server's blasts there, or a promise of them
  let presets = null, asking = null;

  const breaksOf = o => (isModel(o) ? models.recordOf(o.added.generated.model.asset)?.breaks ?? null : null);
  function readPresets() {
    if (presets || asking) return;
    asking = call('GET', '/assets/presets.json').then(p => { presets = p; }, () => { presets = { blasts: [], effects: [] }; }).finally(() => { asking = null; });
  }
  const rowOf = (kind, name) => (presets?.[kind === 'blast' ? 'blasts' : 'effects'] ?? []).find(r => r.name === name) ?? null;
  // (a placement's blasts: the server's for its asset's content at its signed scale, asked once each)
  function reachOf(o) {
    const aid = o.added.generated.model.asset, record = models.recordOf(aid), scale = scaleText(scaleOf(o.added.generated));
    const key = `${aid}|${record?.revision ?? 0}|${record?.digest ?? ''}|${scale}`;
    if (!reaches.has(key)) {
      reaches.set(key, call('GET', `/assets/models/${encodeURIComponent(aid)}/reach.json?scale=${scale}`)
        .then(answer => { reaches.set(key, answer); return answer; }, () => { const none = { blasts: [] }; reaches.set(key, none); return none; }));
    }
    const got = reaches.get(key);
    return got instanceof Promise ? { pending: got } : got;
  }
  const blastOf = (o, name) => (reachOf(o).blasts ?? []).find(r => r.name === name) ?? null;

  /** The Model section's rows of a placed model (model_panel.js calls it with the panel). */
  function panel(obj) {
    const b = breaksOf(obj), aid = obj.added.generated.model.asset, entry = models.entryOf(aid);
    if (b) readPresets();
    const wreckName = b?.wreck ? models.recordOf(b.wreck.asset)?.name ?? b.wreck.asset : null;
    // (its blast as the Build makes it on this placement: said once the server has answered for its scale)
    const reach = b?.blast ? reachOf(obj) : null, blast = b?.blast ? blastOf(obj, b.blast) : null;
    $('modelBreak').hidden = !b;
    $('modelBreak').textContent = b ? placedWords(b, { wreckName, blast, effect: rowOf('effect', b.effect) }) : '';
    $('modelBreak').classList.toggle('warn', Boolean(blast?.offered));
    if (reach?.pending) reach.pending.then(() => { const r = roots.get(obj.id); if (r && selection().includes(r)) panel(obj); });
    // (a model that stays whole is opened from its Durability row, which says why: one way each)
    $('modelActs').hidden = Boolean(entry?.missing) || !open || !b;
    $('modelOpen').onclick = () => open?.(aid);
    $('modelWreck').hidden = !b?.wreck;
    const on = shown.has(obj.id);
    $('modelWreck').textContent = on ? 'Hide the wreck' : 'Show the wreck';
    $('modelWreck').setAttribute('aria-pressed', String(on));
    $('modelWreck').classList.toggle('on', on);
    $('modelWreck').onclick = () => void toggle(obj.id);
    if (b && !presets && asking) asking.then(() => { const r = roots.get(obj.id); if (r && selection().includes(r)) panel(obj); });
  }

  // ---- Show the wreck: drawn as a child of the placement's root (pose only: its signed scale is in its mesh)
  async function toggle(id, on = !shown.has(id)) {
    const root = roots.get(id), o = root?.userData.source, b = breaksOf(o);
    if (!on) { hide(id); refreshButton(id); return false; }
    if (!b?.wreck) { flashHint('Its asset leaves no wreck: Open the asset to choose one'); return false; }
    const wid = b.wreck.asset, ready = await models.picture(wid).catch(() => null);
    if (!ready) { flashHint(`Its wreck, ${wid}, could not be read from your library: it breaks and leaves nothing until it is back`); return false; }
    hide(id);
    const group = new THREE.Group(); group.name = 'shown wreck';
    const drawing = previewGroup(ready.parts, null, new THREE.Matrix4());
    drawing.traverse(m => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } });
    group.add(drawing);
    group.matrixAutoUpdate = false;
    group.matrix.copy(matrixOf(o, b));
    shown.set(id, { wid, group, offset: JSON.stringify(b.wreckOffset ?? null), scale: JSON.stringify(scaleOf(o.added.generated)) });
    attach(id);
    flashHint(`Showing its wreck, ${ready.name}, as it is left once it breaks: the map is not changed`);
    refreshButton(id);
    return true;
  }
  // (the wreck's place in the root's frame: the placement's signed scale over the asset's offset, game axes on the page's)
  function matrixOf(o, b) {
    const p = wreckPose(offsetOf(b)), s = scaleOf(o.added.generated);
    const offset = new THREE.Matrix4().compose(new THREE.Vector3(...p.position), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), p.turnY),
                                               new THREE.Vector3(p.scale, p.scale, p.scale));
    return new THREE.Matrix4().makeScale(s[0], s[2], s[1]).multiply(offset);
  }
  function attach(id) {
    const root = roots.get(id), w = shown.get(id);
    if (!root || !w) return;
    if (w.group.parent !== root) root.add(w.group);
    for (const part of root.userData.parts ?? []) if (part.visible) { part.visible = false; part.userData.wreckHidden = true; }
    root.updateMatrixWorld(true);
  }
  function hide(id) {
    const w = shown.get(id);
    if (!w) return;
    w.group.removeFromParent();
    const root = roots.get(id);
    for (const part of root?.userData.parts ?? []) if (part.userData.wreckHidden) { part.visible = true; delete part.userData.wreckHidden; }
    shown.delete(id);
  }
  function refreshButton(id) {
    if (!$('modelBox').hidden && selection().some(r => r.userData.source?.id === id)) {
      const on = shown.has(id);
      $('modelWreck').textContent = on ? 'Hide the wreck' : 'Show the wreck';
      $('modelWreck').setAttribute('aria-pressed', String(on)); $('modelWreck').classList.toggle('on', on);
    }
  }

  // ---- the rings of the picked placements that blast, and the map's tiles they reach
  function ringFor(root) {
    const o = root.userData.source, b = breaksOf(o), row = b?.blast ? blastOf(o, b.blast) : null;
    return row?.offered && row.blasts ? row : null;       // (one this editor does not offer the Build leaves out)
  }
  // (a ring's middle in the map's frame: through the root's pose, game axes on the page's x and z)
  const mapPoint = root => (x, y) => { const v = new THREE.Vector3(x, 0, y).applyMatrix4(root.matrix); return [v.x, v.z]; };
  function tilesOf(root, row) {
    const origin = gridOrigin() ?? [0, 0];
    const around = placedRings(ringsOf(row), mapPoint(root));
    return { tiles: tilesReached(around, 96, origin), origin, lift: root.position.y + 1.5 };
  }

  /** Each frame: the shown wrecks kept on their roots (a root drawn anew loses them), and the rings on what is picked. */
  function tick() {
    for (const [id, w] of [...shown]) {
      const root = roots.get(id), o = root?.userData.source, b = breaksOf(o);
      if (!root || root.userData.deleted || b?.wreck?.asset !== w.wid) { hide(id); continue; }
      // (a mirror, a size or the asset's offset changed since: drawn where it is now)
      const offset = JSON.stringify(b.wreckOffset ?? null), scale = JSON.stringify(scaleOf(o.added.generated));
      if (offset !== w.offset || scale !== w.scale) { w.group.matrix.copy(matrixOf(o, b)); w.offset = offset; w.scale = scale; }
      if (w.group.parent !== root || (root.userData.parts ?? []).some(p => p.visible)) attach(id);
    }
    const picked = new Map(selection().filter(r => !r.userData.deleted && isModel(r.userData.source)).map(r => [r.userData.source.id, r]));
    const drop = id => { const r = rings.get(id); for (const g of [r.ring, r.tiles]) { g.removeFromParent(); g.dispose(); } rings.delete(id); };
    for (const id of [...rings.keys()]) if (!picked.has(id) || !ringFor(picked.get(id))) drop(id);
    for (const [id, root] of picked) {
      const row = ringFor(root);
      if (!row) continue;
      const key = `${row.name}|${JSON.stringify(row.blasts)}`;
      let r = rings.get(id);
      if (!r || r.key !== key) {
        if (r) drop(id);
        const ring = makeBlastRing(ringsOf(row));
        ring.userData.blast = row.name; ring.userData.radius = row.radius; ring.matrixAutoUpdate = false;
        content.add(ring);
        r = { key, ring, tiles: new THREE.Group(), tilesKey: '' };
        content.add(r.tiles); rings.set(id, r);
      }
      r.ring.matrix.copy(root.matrix); r.ring.matrixWorldNeedsUpdate = true;
      // (the map's tiles it reaches, drawn again only when they change: a move, a turn)
      const t = tilesOf(root, row), tilesKey = `${JSON.stringify(t.tiles)}|${Math.round(t.lift)}`;
      if (tilesKey !== r.tilesKey) {
        r.tiles.removeFromParent(); r.tiles.dispose?.();
        r.tiles = makeBlastRing([], { tiles: t.tiles, origin: t.origin, lift: t.lift });
        r.tilesKey = tilesKey; content.add(r.tiles);
      }
    }
  }

  return {
    panel, tick, toggle,
    /** The test hooks' look: the placements whose wreck is shown, and the rings drawn. */
    info: () => ({ shown: [...shown.entries()].map(([id, w]) => ({ id, wreck: w.wid, matrix: w.group.matrix.toArray().map(v => Math.round(v * 1e4) / 1e4) })),
                   rings: [...rings.entries()].map(([id, r]) => ({ id, blast: r.ring.userData.blast, radius: r.ring.userData.radius, rings: r.ring.userData.rings,
                                                                   tiles: r.tiles.userData.tileList ?? [] })),
                   presets: Boolean(presets) }),
  };
}
