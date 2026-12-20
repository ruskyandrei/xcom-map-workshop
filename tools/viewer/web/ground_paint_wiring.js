// Paint shares the piece inspector, the made-piece undo path and the Build's ground mesh.
import * as THREE from 'three';
import { assetOpen, builder, builderMode, data, lookPicking, project, roots, selected, setTileKey, snapMode, starterSurface, tacticalOn } from './editor_state.js';
import { surfaceSteps } from './made_mapping.js';
import { paintFits } from './surface_paint.js';
import { addPoint, brushProblem, brushSize, newStroke, paintRequest, withStroke } from './ground_brush.js';
import { groundBrushView } from './ground_brush_view.js';
import { starterGround } from './starter_ground.js';
import { paintQueue } from './paint_queue.js';

export function createGroundPaint(options) {
  const { $, assetUrl, camera, controls, flashHint, gizmo, handleWall, paintVisible,
                                    preparePaint, projector, rayAt, renderer, setWall, wallState, world } = options;
  const el = renderer.domElement, fold = $('paintFold'), view = groundBrushView(world, camera, projector);
  const brush = { mode: 'paint', layer: 'earth', size: 192, strength: 100, hardness: 50 };
  let owner = null, problem = '', held = false, draft = null, anchor = null, centre = null;
  const starter = starterGround(options, () => {
    if (starter.eligible(owner) && owner === roots.get(selected)) panel(owner);
  });
  const shape = root => starter.eligible(root) ? starter.generated() : paintRequest(root.userData.source.added.generated);
  const frame = root => starter.eligible(root) ? starter.proxy : root;
  const home = fold.parentElement, sibling = fold.nextElementSibling;
  function select(root) {
    const plane = starter.eligible(root);
    $('starterBox').hidden = !plane;
    if (plane) {
      if (fold.parentElement !== $('starterBox')) $('starterBox').append(fold);
      panel(root);
    } else if (fold.parentElement !== home) home.insertBefore(fold, sibling);
  }
  const queue = paintQueue(commit, count => {
    if (!count && !draft) view.clear();
    if (owner && owner === roots.get(selected)) panel(owner);
  }, e => flashHint(`Paint unchanged. ${e.message}`));
  const pending = () => queue.size() > 0;
  const busy = () => Boolean(draft || pending());
  const active = root => Boolean(root && owner === root && fold.open && !problem && !tacticalOn && !assetOpen && !lookPicking);
  const current = () => active(owner) && (starter.eligible(owner) || handleWall() === owner) ? owner : null;
  const strokes = root => (starter.eligible(root) ? starterSurface : root?.userData.source.added)?.surfacePaint?.surfaces[0].strokes ?? [];
  const field = key => $('paint' + key[0].toUpperCase() + key.slice(1));

  function syncFields() {
    for (const key of ['size', 'strength', 'hardness']) {
      const input = field(key);
      input.value = brush[key];
      $(input.id + 'Bar').value = brush[key];
    }
    const tiles = brush.size / 96;
    $('paintTiles').textContent = `${+tiles.toPrecision(4)} ${tiles === 1 ? 'tile' : 'tiles'}`;
    for (const b of fold.querySelectorAll('[data-mode], [data-layer]')) {
      const chosen = b.dataset.mode ? b.dataset.mode === brush.mode : b.dataset.layer === brush.layer;
      b.classList.toggle('on', chosen);
      b.setAttribute('aria-pressed', String(chosen));
    }
    $('paintFill').disabled = busy() || brush.mode === 'erase';
    $('paintReset').disabled = busy() || !strokes(owner).length;
    $('paintDone').disabled = pending();
  }
  function panel(root) {
    const { source: o, parts } = root.userData, g = shape(root).ground;
    const plane = starter.eligible(root) ? starter.panel(root) : null;
    if (owner !== root) {
      cancel();
      owner = root;
      centre = null;
      anchor = null;
    }
    if (!anchor || anchor[0] < g.x0 || anchor[0] > g.x1 || anchor[1] < g.y0 || anchor[1] > g.y1)
      anchor = plane?.block?.location.slice(0, 2) ?? [(g.x0 + g.x1) / 2, (g.y0 + g.y1) / 2];
    const material = plane?.material ?? data.materials[o.materials[0]];
    problem = plane ? plane.why : brushProblem(shape(root), material);
    $('paintTools').hidden = Boolean(problem);
    $('paintWhy').textContent = problem;
    $('paintWhy').hidden = !problem;
    const count = strokes(root).length;
    $('paintSummary').textContent = problem ? 'Unavailable' : count ? `Top · ${count}` : 'Top';
    if (problem) return;
    const slots = Object.values(material.program.textures);
    for (const b of $('paintLayers').children) {
      const param = b.dataset.layer === 'earth' ? 'Botom_Diffuse' : 'Mid_Diffuse';
      const texture = data.textures[slots.find(t => t.parameter === param)?.texture];
      const img = b.querySelector('img');
      img.hidden = !texture?.url;
      if (img.hidden) continue;
      const url = assetUrl(texture.url) + '.swatch.png';
      img.onerror = () => { img.hidden = true; };
      if (img.getAttribute('src') !== url) img.src = url;
    }
    $('paintCount').textContent = count === 1 ? '1 stroke' : `${count} strokes`;
    const triangles = (parts ?? []).reduce((n, p) => n + (p.geometry.index ?? p.geometry.attributes.position).count / 3, 0);
    $('paintCost').textContent = draft?.stroke ? 'Brush preview' : pending() ? `Checking… ${queue.size()}`
      : plane ? `${plane.cost} triangles` : count ? `+${Math.max(0, triangles - 10)} triangles` : '';
    syncFields();
  }

  function update() {
    starter.update();
    if (!owner || !fold.open) {
      if (held) stop();
      return;
    }
    if (owner !== roots.get(selected) || tacticalOn || assetOpen || lookPicking || !owner.visible || owner.userData.deleted) {
      fold.open = false;
      stop();
      return;
    }
    const root = current();
    if (!root) { if (held) stop(); return; }
    if (!held) { gizmo.hold(true, 'paint'); held = true; setTileKey(null); }
    view.draw(frame(root), centre, anchor, brush, Boolean(draft?.stroke));
  }
  function stop() {
    cancel();
    if (held) { gizmo.hold(false, 'paint'); setTileKey(null); }
    held = false;
    centre = null;
    view.draw(null);
  }
  fold.addEventListener('toggle', () => {
    if (!fold.open) { stop(); return; }
    $('texFold').open = false;
    fold.scrollIntoView({ block: 'nearest' });
    if (!problem) flashHint('Drag on the top to paint · White dot sizes the brush · Esc exits');
    update();
  });
  window.addEventListener('resize', () => { if (fold.open) fold.scrollIntoView({ block: 'nearest' }); });
  $('texFold').addEventListener('toggle', () => { if ($('texFold').open) fold.open = false; });
  $('paintDone').onclick = () => { fold.open = false; stop(); };
  $('paintFill').onclick = () => {
    const root = current();
    if (root) queue.push({ root, stroke: newStroke(shape(root).ground, brush, true) });
  };
  $('paintReset').onclick = () => { if (current()) queue.push({ root: owner, stroke: null }); };
  fold.querySelectorAll('[data-mode], [data-layer]').forEach(b => {
    b.onclick = () => {
      if (b.dataset.layer) brush.layer = b.dataset.layer;
      brush.mode = b.dataset.mode ?? 'paint';
      syncFields();
      b.blur();
    };
  });
  for (const key of ['size', 'strength', 'hardness']) {
    const input = field(key), bar = $(input.id + 'Bar');
    const change = source => {
      const n = source.valueAsNumber;
      if (Number.isFinite(n)) brush[key] = key === 'size' ? brushSize(n, brush.size, snapMode) : Math.max(0, Math.min(n, 100));
      syncFields();
    };
    input.onchange = () => change(input);
    bar.oninput = () => change(bar);
    input.onkeydown = e => { if (e.key === 'Enter') input.blur(); };
  }

  // Do not insert a stroke or clear redo while the generator can still refuse its output size.
  // A different selection, pose, edit, undo or document invalidates the waiting result.
  async function commit({ root, stroke }, valid) {
    if (root !== current()) return;
    if (starter.eligible(root)) return starter.commit(stroke, () => valid() && root === current());
    const before = wallState(root), previous = before.surfacePaint;
    const next = stroke ? withStroke(previous, stroke) : null;
    if (previous === next) return;
    const after = { ...before, generated: paintRequest(before.generated), surfacePaint: next };
    if (!paintFits(roots, [after], { starter: starterSurface, replace: [root], kept: builderMode ? builder.kept : project?.carried?.added })) {
      flashHint('This stroke exceeds the paint limit. Use a shorter path or reset paint.');
      return;
    }
    let releasePreview;
    try {
      if (next) releasePreview = await preparePaint(root, after);
      if (!valid() || current() !== root || JSON.stringify(before) !== JSON.stringify(wallState(root))) return;
      setWall(root, after, before);
    } finally {
      releasePreview?.();
    }
  }

  function point(root, x, y) {
    const g = shape(root).ground;
    const ray = rayAt(x, y), local = ray.ray.clone().applyMatrix4(frame(root).matrixWorld.clone().invert());
    if (local.direction.y >= 0 || local.origin.y < g.z1) return null;
    const p = local.at((g.z1 - local.origin.y) / local.direction.y, new THREE.Vector3());
    if (p.x < g.x0 || p.x > g.x1 || p.z < g.y0 || p.z > g.y1) return null;
    if (starter.eligible(root) && !starter.contains(p.x, p.z)) return null;
    if (!paintVisible(ray, root, p.clone().applyMatrix4(frame(root).matrixWorld))) return null;
    return [p.x, p.z];
  }
  function dab(hit) {
    const previous = draft.path?.at(-1), q = addPoint(draft, hit);
    if (!q) return;
    centre = q;
    view.segment(previous ?? q, q);
  }
  function start(e) {
    if (draft) return true;
    const root = current();
    if (!root || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return false;
    const g = shape(root).ground, size = view.near(frame(root), e);
    const hit = point(root, e.clientX, e.clientY);
    if (!size && !hit) return true;
    const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -g.z1).applyMatrix4(frame(root).matrixWorld);
    const local = ev => {
      const p = rayAt(ev.clientX, ev.clientY).ray.intersectPlane(plane, new THREE.Vector3());
      return p && frame(root).worldToLocal(p).x;
    };
    draft = { root, pointer: e.pointerId, x: e.clientX, y: e.clientY, controls: controls.enabled, snap: snapMode,
              steps: surfaceSteps('ground', 'top', snapMode), local, start: local(e), size: brush.size };
    el.setPointerCapture(e.pointerId);
    controls.enabled = false;
    if (size) centre = anchor;
    else {
      draft.stroke = newStroke(g, brush);
      view.begin(frame(root), g, draft.stroke);
      dab(hit);
      $('paintCost').textContent = 'Brush preview';
    }
    return true;
  }
  function move(e) {
    if (!draft) {
      const root = current();
      if (root && !e.buttons)
        centre = view.near(frame(root), e) ? anchor : point(root, e.clientX, e.clientY);
      return false;
    }
    const d = draft;
    if (d.pointer !== e.pointerId) return true;
    if (current() !== d.root) { cancel(); return true; }
    if (!d.stroke) {
      const x = d.local(e);
      if (x !== null && d.start !== null) brush.size = brushSize(d.size + 2 * (x - d.start), d.size, d.snap);
      syncFields();
    } else {
      const dx = e.clientX - d.x, dy = e.clientY - d.y;
      // Check along fast sweeps as well as the endpoints. A miss breaks the path.
      const steps = Math.ceil(Math.hypot(dx, dy) / 6);
      for (let i = 1; i <= steps; i++) {
        const hit = point(d.root, d.x + dx * i / steps, d.y + dy * i / steps);
        if (!hit) dab(null);
        else if (i === steps || !d.path) dab(hit);
      }
      d.x = e.clientX;
      d.y = e.clientY;
    }
    return true;
  }
  function detach() {
    const d = draft;
    draft = null;
    controls.enabled = d.controls;
    if (el.hasPointerCapture(d.pointer)) el.releasePointerCapture(d.pointer);
  }
  function release(e) {
    if (!draft || draft.pointer !== e.pointerId) return false;
    move(e);
    if (!draft) return true;
    const { stroke, root } = draft;
    detach();
    if (stroke) {
      anchor = centre ?? anchor;
      queue.push({ root, stroke });
    }
    return true;
  }
  function cancel(all = true) {
    if (!busy()) return;
    if (draft) { if (!draft.stroke) brush.size = draft.size; detach(); }
    if (all) queue.cancel();
    view.clear();
    if (owner && owner === roots.get(selected)) panel(owner);
  }
  el.addEventListener('lostpointercapture', e => { if (draft?.pointer === e.pointerId) cancel(false); });
  window.addEventListener('blur', () => { if (draft) cancel(false); });
  function key(e, name, save) {
    if (!fold.open) return false;
    if (name === 'escape') {
      if (draft) cancel(false);
      else if (pending()) queue.cancel(false);
      else { fold.open = false; stop(); }
      return true;
    }
    if (!busy()) return false;
    if (['control', 'meta', 'shift', 'alt'].includes(name)) return true;
    if (pending() && (e.ctrlKey || e.metaKey) && name === 's') { queue.onSaved(save); return true; }
    if ((e.ctrlKey || e.metaKey) && name === 'z') { if (draft) cancel(false); else queue.cancel(false); return true; }
    if (e.ctrlKey || e.metaKey || ['delete', 'backspace', 'g', 'r', 'h', 'v'].includes(name)) { cancel(); return false; }
    return true;
  }
  return { active, busy, panel, select, changed: starter.changed, key, start, move, release, cancel, update };
}
