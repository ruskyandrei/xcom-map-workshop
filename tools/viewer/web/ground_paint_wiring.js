// Paint shares the piece inspector, the made-piece undo path and the Build's ground mesh.
import * as THREE from 'three';
import { assetOpen, builder, builderMode, data, lookPicking, project, roots, selected, setTileKey, snapMode, starterSurface, tacticalOn } from './editor_state.js';
import { surfaceSteps } from './made_mapping.js';
import { paintFits } from './surface_paint.js';
import { stepsOf, stepped } from './snap_steps.js';
import { paintSelection, slopeFrame } from './paint_tops.js';
import { addPoint, brushTop, brushProblem, brushSize, newStroke, paintRequest, withStroke } from './ground_brush.js';
import { groundBrushView } from './ground_brush_view.js';
import { starterGround } from './starter_ground.js';
import { paintQueue } from './paint_queue.js';

export function createGroundPaint(options) {
  const { $, assetUrl, camera, controls, flashHint, gizmo, handleWall, paintVisible,
                                    preparePaint, projector, rayAt, renderer, setWall, wallState, world } = options;
  const el = renderer.domElement, fold = $('paintFold'), view = groundBrushView(world, camera, projector);
  const brush = { mode: 'paint', layer: 'earth', size: 192, strength: 100, hardness: 50,
                  shape: 'round', depth: 96, turn: 0, edge: 0, grain: 48, seed: 1, scatter: false, spacing: 120, jitter: 35 };
  const settings = ['size', 'strength', 'hardness', 'depth', 'turn', 'edge', 'grain', 'spacing', 'jitter'];
  let owner = null, problem = '', held = false, draft = null, anchor = null, centre = null;
  const starter = starterGround(options, () => {
    if (starter.eligible(owner) && owner === roots.get(selected)) panel(owner);
  });
  const joining = paintSelection(options, () => { if (owner && owner === roots.get(selected)) panel(owner); });
  const shape = root => starter.eligible(root) ? starter.generated() : paintRequest(root.userData.source.added.generated);
  const top = root => brushTop(shape(root).ground);
  const frame = root => starter.eligible(root) ? starter.proxy : slopeFrame(root);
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
  const current = () => active(owner) && (starter.eligible(owner) || joining.group(owner) || handleWall() === owner) ? owner : null;
  const strokes = root => (starter.eligible(root) ? starterSurface : root?.userData.source.added)?.surfacePaint?.surfaces[0].strokes ?? [];
  const field = key => $('paint' + key[0].toUpperCase() + key.slice(1));

  function syncFields() {
    for (const key of settings) {
      const input = field(key);
      input.value = brush[key];
      $(input.id + 'Bar').value = brush[key];
    }
    $('paintShape').value = brush.shape;
    $('paintSeed').value = brush.seed;
    $('paintScatter').checked = brush.scatter;
    $('paintScatter').parentElement.hidden = brush.mode === 'smooth';
    field('depth').parentElement.hidden = !['ellipse', 'rectangle'].includes(brush.shape);
    field('turn').parentElement.hidden = brush.shape === 'round';
    field('grain').parentElement.hidden = !brush.edge;
    field('spacing').parentElement.hidden = field('jitter').parentElement.hidden = !brush.scatter || brush.mode === 'smooth';
    $('paintSeed').parentElement.hidden = !brush.edge && (!brush.scatter || brush.mode === 'smooth');
    $('paintExtra').textContent = [brush.edge && 'Varied edge', brush.scatter && brush.mode !== 'smooth' && 'Scatter'].filter(Boolean).join(' · ');
    const tiles = brush.size / 96;
    $('paintTiles').textContent = `${+tiles.toPrecision(4)} ${tiles === 1 ? 'tile' : 'tiles'}`;
    for (const b of fold.querySelectorAll('[data-mode], [data-layer]')) {
      const chosen = b.dataset.mode ? b.dataset.mode === brush.mode : b.dataset.layer === brush.layer;
      b.classList.toggle('on', chosen);
      b.setAttribute('aria-pressed', String(chosen));
    }
    $('paintFill').disabled = busy() || brush.mode !== 'paint';
    $('paintReset').disabled = busy() || !(joining.group(owner)?.owners ?? [owner]).some(r => strokes(r).length);
    $('paintDone').disabled = pending();
  }
  function panel(root) {
    const { source: o } = root.userData, g = top(root);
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
    problem = plane ? plane.why : brushProblem(shape(root), material) || joining.layout(root);
    const many = !plane && joining.group(root);
    fold.querySelector('[data-layer=leaves]').hidden = Boolean(plane);
    fold.querySelector('[data-mode=smooth]').disabled = Boolean(many);
    if (plane && brush.layer === 'leaves') brush.layer = 'earth';
    if (many && brush.mode === 'smooth') brush.mode = 'paint';
    $('paintTools').hidden = Boolean(problem);
    $('paintWhy').textContent = problem;
    $('paintWhy').hidden = !problem;
    const count = strokes(root).length;
    $('paintSummary').textContent = problem ? 'Unavailable' : many ? many.owners.length + ' tops' : count ? `Top · ${count}` : 'Top';
    if (problem) return;
    const slots = Object.values(material.program.textures);
    for (const b of $('paintLayers').children) {
      const param = b.dataset.layer === 'earth' ? 'Botom_Diffuse' : b.dataset.layer === 'leaves' ? 'Top_Diffuse' : 'Mid_Diffuse';
      const texture = data.textures[slots.find(t => t.parameter === param)?.texture];
      const img = b.querySelector('img');
      img.hidden = !texture?.url;
      if (img.hidden) continue;
      const url = assetUrl(texture.url) + '.swatch.png';
      img.onerror = () => { img.hidden = true; };
      if (img.getAttribute('src') !== url) img.src = url;
    }
    $('paintCount').textContent = count === 1 ? '1 stroke' : `${count} strokes`;
    const triangles = (many?.owners ?? [root]).reduce((n, item) => n + (item.userData.parts ?? [])
      .reduce((s, p) => s + (p.geometry.index ?? p.geometry.attributes.position).count / 3, 0)
      - (item.userData.source.added?.generated?.ground?.shape === 'ramp' ? 6 : 10), 0);
    $('paintCost').textContent = draft?.stroke ? 'Brush preview' : pending() ? `Checking… ${queue.size()}`
      : plane ? `${plane.cost} triangles` : count ? `+${Math.max(0, triangles)} triangles` : '';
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
    const selection = joining.group(root);
    if (selection && centre) {
      for (const [i, r] of selection.owners.entries()) {
        const [x, y] = selection.offsets[i], point = [centre[0] - x, centre[1] - y], n = top(r);
        if (point[0] >= n.x0 && point[0] <= n.x1 && point[1] >= n.y0 && point[1] <= n.y1) {
          view.draw(frame(r), point, i ? point : anchor, brush, Boolean(i || draft?.stroke));
          return;
        }
      }
    }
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
    if (root) queue.push({ root, stroke: newStroke(top(root), brush, true) });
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
  $('paintShape').onchange = e => {
    brush.shape = e.target.value;
    if (brush.shape !== 'round') $('paintMore').open = true;
    syncFields();
  };
  $('paintScatter').onchange = e => { brush.scatter = e.target.checked; syncFields(); };
  $('paintSeed').onchange = e => {
    const seed = e.target.valueAsNumber;
    if (Number.isInteger(seed) && seed >= 0 && seed < 2 ** 32) brush.seed = seed;
    syncFields();
  };
  for (const key of settings) {
    const input = field(key), bar = $(input.id + 'Bar');
    const change = source => {
      const n = source.valueAsNumber;
      if (Number.isFinite(n)) {
        if (key === 'turn') brush.turn += stepped(n - brush.turn, stepsOf(snapMode).turn);
        else if (['size', 'depth', 'grain', 'spacing'].includes(key)) brush[key] = brushSize(n, brush[key], snapMode);
        else brush[key] = Math.max(0, Math.min(n, 100));
      }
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
    if (joining.group(root)) return joining.commit(stroke, valid, (records, replace) =>
      paintFits(roots, records, { starter: starterSurface, replace, kept: builderMode ? builder.kept : project?.carried?.added }));
    const before = wallState(root), previous = before.surfacePaint;
    const next = stroke ? withStroke(previous, stroke, shape(root).ground.look.material) : null;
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
    const selection = joining.group(root);
    if (!selection) return hitTop(root, x, y);
    for (const [i, item] of selection.owners.entries()) {
      const hit = hitTop(item, x, y);
      if (hit) return hit.map((v, k) => v + selection.offsets[i][k]);
    }
    return null;
  }
  function hitTop(root, x, y) {
    const g = top(root);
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
    view.segment(previous ?? q, q, !previous, draft.stroke.paths.length - 1);
  }
  function start(e) {
    if (draft) return true;
    const root = current();
    if (!root || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return false;
    const g = top(root), size = view.near(frame(root), e);
    const hit = point(root, e.clientX, e.clientY);
    if (!size && !hit) return true;
    const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -g.z1).applyMatrix4(frame(root).matrixWorld);
    const local = ev => {
      const p = rayAt(ev.clientX, ev.clientY).ray.intersectPlane(plane, new THREE.Vector3());
      if (!p) return null;
      frame(root).worldToLocal(p);
      const a = brush.turn * Math.PI / 180;
      return p.x * Math.cos(a) + p.z * Math.sin(a);
    };
    draft = { root, pointer: e.pointerId, x: e.clientX, y: e.clientY, controls: controls.enabled, snap: snapMode,
              steps: surfaceSteps('ground', 'top', snapMode), local, start: local(e), size: brush.size };
    el.setPointerCapture(e.pointerId);
    controls.enabled = false;
    if (size) centre = anchor;
    else {
      draft.stroke = newStroke(g, brush);
      const selection = joining.group(root);
      view.begin(frame(root), g, draft.stroke, selection?.owners.map((r, i) =>
        ({ frame: frame(r), top: top(r), offset: selection.offsets[i] })));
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
      if (!joining.group(root)) anchor = centre ?? anchor;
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
