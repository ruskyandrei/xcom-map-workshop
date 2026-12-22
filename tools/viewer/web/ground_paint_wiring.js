// Paint shares the piece inspector, the made-piece undo path and the Build's ground mesh.
import * as THREE from 'three';
import { assetOpen, builder, builderMode, data, lookPicking, project, roots, selected, setTileKey, snapMode, starterSurface, tacticalOn } from './editor_state.js';
import { showBrush } from './panel_graphics.js';
import { surfaceSteps } from './made_mapping.js';
import { paintFits, floorLimit, floorPalette, textureTarget } from './surface_paint.js';
import { stepsOf, stepped } from './snap_steps.js';
import { paintSelection, slopeFrame } from './paint_tops.js';
import { addPoint, brushTop, brushProblem, brushSize, newStroke, paintRequest, withStroke } from './ground_brush.js';
import { groundBrushView } from './ground_brush_view.js';
import { paintSources } from './paint_sources.js';
import { layerSlots, pagesFor, ROCK, textureGrid } from './paint_palette.js';
import { texturePaint, textureStroke } from './texture_paint.js';
import { textureBrush } from './texture_brush.js';
import { shellCharts, editChart } from './paint_charts.js';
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
  const charts = shellCharts($, () => {
    if (owner && owner === roots.get(selected) && shape(owner).shell) { anchor = centre = null; panel(owner); }
  });
  const top = root => {
    const g = shape(root);
    return g.shell ? charts.top(root) : g.slab ?? brushTop(g.ground);
  };
  const frame = root => starter.eligible(root) ? starter.proxy : slopeFrame(root);
  const home = fold.parentElement, sibling = fold.nextElementSibling;
  function select(root) {
    const plane = starter.eligible(root);
    $('starterBox').hidden = !plane;
    const generated = root?.userData.source?.added?.generated;
    const target = plane ? $('starterBox') : generated?.slab ? $('slabBox')
      : generated?.shell?.role === 'ground' ? $('shellBox') : home;
    if (fold.parentElement !== target) {
      if ($('paintWhy').parentElement !== fold) fold.insertBefore($('paintWhy'), $('paintTools'));
      target.insertBefore(fold, target === home ? sibling : null);
    }
    if (plane || target === $('shellBox')) panel(root);
  }
  const queue = paintQueue(commit, count => {
    if (!count && !draft) view.clear();
    if (owner && owner === roots.get(selected)) panel(owner);
  }, e => flashHint(`Paint unchanged. ${e.message}`));
  const sources = paintSources($, flashHint, (root, palette) => {
    if (root === current() && !busy()) queue.push({ root, palette });
  });
  const textures = textureBrush(options, () => {
    brush.mode = 'paint';
    if (owner) panel(owner);
  });
  const needsPicture = () => !$('paintBrush').hidden && $('paintLayers').hidden && !textures.picture();
  const pending = () => queue.size() > 0;
  const busy = () => Boolean(draft || pending());
  const active = root => Boolean(root && owner === root && fold.open && !problem && !tacticalOn && !assetOpen && !lookPicking);
  const current = () => active(owner) && owner === roots.get(selected) && !owner.userData.deleted && owner.visible
    && (starter.eligible(owner) || charts.current(owner) || !$('paintScopeRow').hidden || handleWall() === owner) ? owner : null;
  $('paintResolution').onchange = () => {
    if (current() && !busy()) queue.push({ root: owner, detail: $('paintResolution').value });
  };
  $('paintScope').onchange = () => { cancel(); if (owner) panel(owner); };
  const strokes = root => {
    const surfaces = (starter.eligible(root) ? starterSurface : root?.userData.source.added)?.surfacePaint?.surfaces;
    return surfaces?.find(s => s.chart === charts.current(root)?.chart)?.strokes ?? [];
  };
  const field = key => $('paint' + key[0].toUpperCase() + key.slice(1));

  function syncFields() {
    for (const key of settings) {
      const input = field(key);
      input.value = brush[key];
      $(input.id + 'Bar').value = brush[key];
    }
    $('paintShape').value = brush.shape;
    showBrush($('brushSample'), brush);
    $('paintSeed').value = brush.seed;
    $('paintScatter').checked = brush.scatter;
    $('paintSmoothHelp').hidden = brush.mode !== 'smooth';
    $('paintBrushHelp').hidden = brush.mode === 'smooth';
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
      const chosen = b.dataset.mode ? b.dataset.mode === brush.mode : !textures.picture() && b.dataset.layer === brush.layer;
      b.classList.toggle('on', chosen);
      b.setAttribute('aria-pressed', String(chosen));
    }
    $('paintFill').disabled = busy() || brush.mode !== 'paint';
    $('paintReset').disabled = busy() || !(joining.group(owner)?.owners ?? [owner]).some(r => strokes(r).length);
    $('paintDone').disabled = pending();
    for (const id of ['paintScope', 'paintChart', 'paintResolution', 'paintMethod', 'starterRestore']) $(id).disabled = busy();
    const step = starter.eligible(owner) ? 24 : textures.picture() ? textureGrid(top(owner)).step
      : owner?.userData.source.added?.surfacePaint?.surfaces[0].palette.mode === 'baked' ? 768 / 496 : 0;
    const narrow = ['ellipse', 'rectangle'].includes(brush.shape) ? Math.min(brush.size, brush.depth) : brush.size;
    $('paintDetail').hidden = !step || narrow >= 2 * step;
    $('paintDetail').textContent = 'Fine marks may miss samples. Try a width of ' + Math.ceil(2 * step) + ' units or more.';
  }
  function panel(root) {
    const { source: o } = root.userData, generated = shape(root);
    const shellIssue = generated.shell ? charts.inspect(root, generated) : '';
    const chart = generated.shell && charts.current(root), floor = floorPalette(generated), g = top(root);
    $('paintChartRow').hidden = !chart || !charts.multiple();
    const plane = starter.eligible(root) ? starter.panel(root) : null;
    if (owner !== root) {
      cancel();
      owner = root;
      $('paintScope').value = 'single';
      centre = null;
      anchor = null;
    }
    if (!anchor || anchor[0] < g.x0 || anchor[0] > g.x1 || anchor[1] < g.y0 || anchor[1] > g.y1)
      anchor = plane?.block?.location.slice(0, 2) ?? [(g.x0 + g.x1) / 2, (g.y0 + g.y1) / 2];
    $('paintScopeRow').hidden = Boolean(plane || !generated.ground || gizmo.selection().length < 2);
    const across = !$('paintScopeRow').hidden && $('paintScope').value === 'joined';
    const material = plane?.material ?? data.materials[o.materials[chart?.skin ?? 0]];
    const savedField = o.added?.surfacePaint?.surfaces[0], savedPalette = savedField?.palette;
    const free = !plane && !across && textureTarget(generated);
    const presetIssue = generated.ground && !plane ? brushProblem(generated, material, true) : '';
    const preset = !texturePaint(savedPalette) && (!presetIssue || (free && savedPalette));
    problem = plane ? plane.why : generated.shell ? shellIssue : generated.slab ? floorLimit(generated)
      : joining.layout(root, across) || (free ? '' : presetIssue);
    if ((generated.slab || generated.shell) && gizmo.selection().length > 1) problem = 'Select one floor or high ground piece to paint.';
    const many = across && joining.group(root);
    $('paintResolutionRow').hidden = !generated.ground || !savedField || many || savedPalette.mode === 'baked';
    $('paintResolution').value = savedField?.detail ?? 'standard';
    if (many && (savedPalette?.mode === 'baked' || generated.ground.look?.material === ROCK))
      problem = 'Select one piece to paint a custom blend.';
    textures.sync(free && !problem ? root : null, savedPalette);
    $('paintLayers').hidden = !preset;
    sources.sync(root, plane || many || problem || !preset || textures.picture() ? null : generated.ground, savedPalette);
    const layers = floor ? [floor.layers[0].id] : ['earth', 'grass', 'leaves'];
    const phase = savedPalette?.mode;
    $('paintReset').title = phase === 'baked' || phase === 'tiled'
      ? 'Remove all strokes and layer texture assignments from this top' : 'Remove the strokes from this surface';
    for (const el of $('paintLayers').children) el.hidden = !layers.includes(el.dataset.layer);
    fold.querySelector('[data-mode=smooth]').disabled = Boolean(many || floor);
    if (!layers.includes(brush.layer)) brush.layer = layers[0];
    if ((many || floor) && brush.mode === 'smooth') brush.mode = 'paint';
    $('paintTools').hidden = Boolean(problem);
    $('paintWhy').textContent = problem;
    $('paintWhy').hidden = !problem;
    // A single unavailable reason belongs next to the surface. Keep selectors accessible if they can fix it.
    const inline = problem && $('paintChartRow').hidden && $('paintScopeRow').hidden;
    if (inline) {
      fold.before($('paintWhy'));
      fold.open = false;
    } else if ($('paintWhy').parentElement !== fold) {
      fold.insertBefore($('paintWhy'), $('paintTools'));
    }
    fold.hidden = Boolean(inline);
    const count = strokes(root).length;
    $('paintSummary').textContent = problem ? 'Unavailable' : many ? many.owners.length + ' tops' : count ? `Top · ${count}` : 'Top';
    if (problem) return;
    const slots = Object.values(material?.program?.textures ?? {});
    for (const b of $('paintLayers').children) {
      const param = generated.ground?.look?.material === ROCK ? layerSlots[b.dataset.layer] : b.dataset.layer === 'earth' ? 'Botom_Diffuse' : b.dataset.layer === 'leaves' ? 'Top_Diffuse' : 'Mid_Diffuse';
      const texture = data.textures[(floor ? slots[0] : slots.find(t => t.parameter === param))?.texture];
      const img = b.querySelector('img');
      img.hidden = !texture?.url;
      if (img.hidden) continue;
      const url = assetUrl(texture.url) + '.swatch.png';
      img.onerror = () => { img.hidden = true; };
      if (img.getAttribute('src') !== url) img.src = url;
    }
    sources.swatches();
    $('paintCount').textContent = count === 1 ? '1 stroke' : `${count} strokes`;
    const triangles = (many?.owners ?? [root]).reduce((n, item) => n + (item.userData.parts ?? [])
      .reduce((s, p) => s + (p.geometry.index ?? p.geometry.attributes.position).count / 3, 0)
      - (item.userData.source.added?.generated?.ground?.shape === 'ramp' ? 6 : 10), 0);
    $('paintCost').textContent = draft?.stroke ? 'Brush preview' : pending() ? `Checking… ${queue.size()}`
      : textures.picture() ? textureGrid(g).count + ' × 512² pages'
      : savedPalette?.mode === 'baked' ? pagesFor(g) + ' × 512² pages'
      : floor || chart ? (triangles + 10) + ' triangles'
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
    view.draw(frame(root), centre, anchor, brush, Boolean(draft?.stroke), top(root).z1);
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
    if (!problem) flashHint(needsPicture() ? 'Choose a brush material, then drag on the top to paint.' : 'Drag on the top to paint · White dot sizes the brush · Esc exits');
    update();
  });
  window.addEventListener('resize', () => { if (fold.open) fold.scrollIntoView({ block: 'nearest' }); });
  $('texFold').addEventListener('toggle', () => { if ($('texFold').open) fold.open = false; });
  $('paintDone').onclick = () => { fold.open = false; stop(); };
  $('paintFill').onclick = () => {
    const root = current();
    if (root && needsPicture()) return textures.choose();
    if (root) queue.push({ root, stroke: newStroke(top(root), brush, true), picture: textures.picture() });
  };
  $('paintReset').onclick = () => { if (current()) queue.push({ root: owner, stroke: null }); };
  fold.querySelectorAll('[data-mode], [data-layer]').forEach(b => {
    b.onclick = () => {
      if (b.dataset.layer) {
        brush.layer = b.dataset.layer;
        if (textures.picture()) { textures.clear(); panel(owner); }
      }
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
  async function commit({ root, stroke, palette, detail, picture }, valid) {
    if (root !== current()) throw Error('The selection changed.');
    if (starter.eligible(root)) return starter.commit(stroke, () => valid() && root === current());
    if (joining.group(root)) return joining.commit(stroke, valid, (records, replace) =>
      paintFits(roots, records, { starter: starterSurface, replace, kept: builderMode ? builder.kept : project?.carried?.added }));
    const before = wallState(root), previous = before.surfacePaint;
    const chart = charts.current(root), g = shape(root);
    if (palette?.mode === 'baked' && previous?.surfaces[0].detail !== 'standard')
      throw Error('Choose Standard detail before switching to baked pictures.');
    const next = (palette || detail) && previous ? { ...previous, surfaces: [{ ...previous.surfaces[0], ...(palette ? { palette } : { detail }) }] }
      : chart ? editChart(previous, chart, stroke)
      : !stroke ? null
      : picture || texturePaint(previous?.surfaces[0].palette) ? textureStroke(g.ground, previous, stroke, picture)
      : withStroke(previous, stroke, g.ground?.look?.material, floorPalette(g) ?? sources.forStroke(root, stroke));
    if (previous === next) return;
    const after = { ...before, generated: paintRequest(before.generated), surfacePaint: next };
    if (!paintFits(roots, [after], { starter: starterSurface, replace: [root], kept: builderMode ? builder.kept : project?.carried?.added })) {
      throw Error('This stroke or palette exceeds the paint budget. Check the brush spacing and surface size.');
    }
    let releasePreview;
    try {
      if (next) releasePreview = await preparePaint(root, after);
      if (!valid()) return;
      if (current() !== root || JSON.stringify(before) !== JSON.stringify(wallState(root)))
        throw Error('The piece changed during the preview.');
      setWall(root, after, before);
      if (chart) panel(root);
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
    if (charts.current(root)) {
      const q = charts.point(root, ray);
      if (!q || local.direction.y >= 0 || !paintVisible(ray, root, new THREE.Vector3(q[0], q[2], q[1]).applyMatrix4(root.matrixWorld))) return null;
      return q;
    }
    if (shape(root).slab) {
      const hit = ray.intersectObjects(root.userData.parts, false)[0];
      if (!hit || hit.face.normal.y < 0.99 || !paintVisible(ray, root, hit.point)) return null;
      const p = root.worldToLocal(hit.point.clone());
      if (Math.abs(p.y - g.z1) > 2) return null;
      return [p.x, p.z, p.y];
    }
    if (local.direction.y >= 0 || local.origin.y < g.z1) return null;
    const p = local.at((g.z1 - local.origin.y) / local.direction.y, new THREE.Vector3());
    if (p.x < g.x0 || p.x > g.x1 || p.z < g.y0 || p.z > g.y1) return null;
    if (starter.eligible(root) && !starter.contains(p.x, p.z)) return null;
    if (!paintVisible(ray, root, p.clone().applyMatrix4(frame(root).matrixWorld))) return null;
    return [p.x, p.z];
  }
  function dab(hit) {
    const previous = draft.path?.at(-1), q = addPoint(draft, hit?.slice(0, 2));
    if (!q) return;
    centre = hit.length > 2 ? [...q, hit[2]] : q;
    view.segment(previous ?? q, q, !previous, draft.stroke.paths.length - 1);
  }
  function start(e) {
    if (draft) return true;
    const root = current();
    if (!root || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return false;
    const g = top(root), size = view.near(frame(root), e);
    const hit = point(root, e.clientX, e.clientY);
    if (!size && !hit) return true;
    if (!size && brush.mode === 'paint' && needsPicture()) { textures.choose(); return true; }
    const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -(anchor?.[2] ?? g.z1)).applyMatrix4(frame(root).matrixWorld);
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
      draft.picture = textures.picture();
      draft.stroke = newStroke(g, brush);
      if (draft.picture && draft.stroke.op === 'paint') draft.stroke.layer = 'texture';
      const selection = joining.group(root);
      const joins = selection?.owners.map((r, i) => ({ frame: frame(r), top: top(r), offset: selection.offsets[i] }));
      view.begin(frame(root), g, draft.stroke, joins, draft.stroke.op === 'paint' && textures.preview());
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
    const { stroke, root, picture } = draft;
    detach();
    if (stroke) {
      if (!joining.group(root)) anchor = centre ?? anchor;
      queue.push({ root, stroke, picture });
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
  const wait = () => draft ? Promise.resolve(false) : queue.wait();
  return { active, busy, wait, panel, select, changed: starter.changed, key, start, move, release, cancel, update };
}
