// The preview owns only a question and a lease on a verified grid. No authoring state.
import { createArea } from './tactical_area.js';
import { createMovement } from './tactical_movement.js';
import { call } from './api.js';
import { short, text, sentence } from './dom_words.js';
import { assigning, breaking, builder, builderMode, data, gridDrag, gridTool, lastBuild, lookPicking,
  coverDrag, lightDrag, pickDrag, sizeDrag, textureDrag, volumeDrag, wallDrag,
  missionPickValue, pickBox, pickTool, placing, project, roots, setTacticalOn, spawnPlacing, streamSet,
  tacticalOn, wallDrawing, zonePlacing } from './editor_state.js';
import { anyGizmoBusy } from './view_gizmo.js';
import { createTacticalOverlay } from './tactical_overlay.js';
import { address, directions, localRow, sameTile, statuses, viewGrid, shotWords } from './tactical_rules.js';

const post = (part, body) => call('POST', '/tactical/' + part, body);
const get = part => call('GET', '/tactical/' + part, undefined, { init: { cache: 'no-store' } });
const release = id => id && post('jobs/' + id + '/cancel', {}).catch(() => {});
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

export function createTacticalPreview({ $, camera, world, renderer, rayAt, chosenStorey, flashHint, restingHint, dirty,
  drawFloorTiles, setNormalView, setGridTool, setPickTool, select, lightButton, showPop, saveProject, openBuild,
  prefabTest, zoneSoldiers, zoneState, actorPose, showPieces, stopPickBox }) {
  const overlay = createTacticalOverlay({ camera, world, rayAt, chosenStorey });
  const panel = $('tacticalPanel'), detail = $('tacDetails'), levels = $('tacLevel');
  let lease, snapshot, grid, level = null, source, context, unsaved, checking, basis, target, hovered, question, info;
  let shooter, result, occupied, choosing = false, timer, pairId = 0, radii = [27,27];
  let tileId = 0, sequence = 0, epoch = 0, levelRequest = 0, nextCheck = 0, pending = false, dock;
  const rows = new Map(), loaded = new Set();
  const doc = () => builderMode ? builder.doc : project?.doc;
  const revision = () => builderMode ? builder.doc?.revision : project?.revision;
  // Only the small selection and build identity can change between edit notifications. Comparing a
  // document to its saved state serialises the entire map or prefab and must stay out of the frame loop.
  const state = () => JSON.stringify([doc()?.id, revision(), missionPickValue, [...streamSet], lastBuild?.state,
    lastBuild?.package?.buildId, lastBuild?.package?.builtAt, builderMode ? prefabTest.previewState() : null]);
  const coords = t => address(t, grid.offset);
  const rowAt = t => t && (rows.get(String(t)) ?? { tile: t, status: 'no-floor', faces: [] });
  let moving = false;
  const area = createArea({ $, overlay, release, get, post, flashHint, noReach: () => movement.noReach(),
    current: () => ({ snapshot, level: level ?? (moving ? movement.start() : target)?.[2], moving, fixed: moving ? movement.start() : target,
      metres: radii[0], occupied, basis: movement.options().basis }) });
  const movement = createMovement({ area, $, ask, overlay, coords, rowAt, levelOf: () => level, loadLevel, changeLevel,
    zoneSoldiers, zoneState, gridOf: () => grid, onError: failure, flashHint,
    handOff: async t => { clearShot(); task(false); if (level != null) await changeLevel(t[2]); if (grid) inspect(t); } });
  function task(move) {
    moving = move; area.mode(move);
    hovered = null; choosing = false;
    if (!shooter) cancelPair();
    for (const [button, on] of [[$('tacInspect'), !move], [$('tacMove'), move]]) {
      button.classList.toggle('on', on); button.setAttribute('aria-pressed', on);
    }
    $('tacRoute').hidden = !move || !grid;
    panel.hidden = !tacticalOn || !$('tacRoute').hidden;
    if (grid && move) movement.show(target);
    else if (grid) { movement.hide(); overlay.paint([], {}); render(); }
    restingHint();
  }
  $('tacMove').onclick = () => task(true);
  $('tacInspect').onclick = () => task(false);
  function action(parent, label, fn) {
    const button = text(parent, 'button', label);
    button.type = 'button'; button.onclick = fn;
    return button;
  }
  function reset() {
    epoch++; sequence++; clearTimeout(timer); pairId++; result = null; choosing = false; levelRequest++;
    area.cancel(); movement.hide(); $('tacRoute').hidden = true; panel.hidden = !tacticalOn;
    release(lease); lease = snapshot = source = grid = hovered = info = null;
    delete panel.dataset.build; delete panel.dataset.tile; delete panel.dataset.pair;
    painted = appliedSide = null;
    rows.clear(); loaded.clear(); overlay.clear();
    $('tacReady').hidden = true; $('tacActions').replaceChildren(); $('tacStatus').textContent = '';
    $('tacTitle').textContent = 'Tactical Preview'; levels.replaceChildren();
  }
  function unavailable(message, retry = true) {
    reset(); pending = false;
    $('tacSource').textContent = message;
    if (retry) action($('tacActions'), 'Retry', () => prepare());
    if (!doc()?.revision || unsaved) action($('tacActions'), builderMode ? 'Save prefab…' : 'Save project…', () => saveProject());
    else if (builderMode) action($('tacActions'), 'Prepare quick stage', () => {
      if (!dirty() && builder.doc?.revision) prefabTest.start(builder.doc, true, false, false, false);
    });
    else action($('tacActions'), 'Build…', openBuild);
  }
  function failure(error) {
    if (tacticalOn) unavailable(error.message);
  }
  async function prepare(hasEdits = dirty()) {
    reset(); pending = true; context = state(); unsaved = hasEdits; nextCheck = performance.now() + 3000;
    if (doc()?.id !== question) { question = doc()?.id; target = basis = level = null; }
    if (unsaved || builderMode && !revision()) return unavailable('Save changes first. A quick build is enough.', false);
    if (builderMode && ['preparing','building'].includes(prefabTest.previewState()[1])) {
      $('tacSource').textContent = 'Preparing the prefab stage…';
      return;
    }
    const token = epoch;
    $('tacSource').textContent = 'Checking the saved package…';
    action($('tacActions'), 'Cancel', () => toggle(false));
    try {
      const selector = builderMode ? { prefab: doc().id, revision: revision() } :
        project ? { project: doc().id, revision: revision() } : { original:data.name, sha256:data.source.sha256 };
      if (project && data.source.sha256 !== doc().source.sha256) throw new Error('This project belongs to another base export.');
      let job = await post('prepare', { ...selector, mission: String(missionPickValue) });
      if (epoch !== token) return release(job.job);
      lease = job.job;
      while (job.state !== 'ready') {
        if (job.state === 'failed') throw new Error(job.error);
        if (job.state === 'reading') $('tacSource').textContent = 'Reading floors and cover…';
        await sleep(140);
        if (epoch !== token) return;
        job = await get('jobs/' + lease);
        if (epoch !== token) return;
      }
      snapshot = job.snapshot; source = job.source; panel.dataset.build = source.buildId; grid = viewGrid(job.grid, source.placement);
      const key = JSON.stringify([grid.corner, grid.dims, grid.offset, source.source?.sha256]);
      if (basis !== key) { movement.reset(); target = shooter = occupied = null; level = null; radii = [27,27]; }
      basis = key;
      levels.add(new Option('Any floor', 'auto'));
      grid.levels.forEach((n, i) => levels.add(new Option('Level ' + i, String(i))));
      $('tacActions').replaceChildren();
      $('tacSource').textContent = source.original ? 'Original package · ' + source.variant : (source.omissions.length ? 'Partial · ' : '') +
        (builderMode ? 'Stage' : 'Base package') + ' · Built ' + new Date(source.builtAt).toLocaleString();
      $('tacLimits').textContent = (source.original ? '' : 'Revision ' + revision() + ' · ') + source.variant + ' · ' + source.mode +
        '. ' + source.exclusions.join(' ') + (source.omissions.length ? ' Omitted ' + JSON.stringify(source.omissions) : '');
      await changeLevel(level);
      if (epoch !== token) return;
      if (target) {
        await loadLevel(target[2]);
        if (epoch !== token) return;
        await inspect(target);
        if (epoch !== token) return;
        if (shooter) {
          await loadLevel(shooter[2]);
          if (epoch !== token) return;
          if (rowAt(target).status !== 'stop' || rowAt(shooter).status !== 'stop')
            flashHint('An endpoint can no longer be used. Clear the shot to pick again.');
          else requestPair(shooter);
        }
      }
      if (epoch === token) {
        const pins = movement.pins();
        await Promise.all([...new Set(pins.map(t => t[2]))].map(loadLevel));
        if (epoch === token) { pending = false; task(moving); }
      }
    } catch (error) { if (epoch === token) failure(error); }
  }
  async function loadLevel(n) {
    if (loaded.has(n)) return;
    const reply = await get('snapshots/' + snapshot + '/levels/' + n);
    if (reply.snapshot !== snapshot) return;
    for (const r of reply.rows) rows.set(String(r.tile), localRow(r, grid));
    loaded.add(n);
  }
  async function changeLevel(n) {
    if (!grid) return;
    area.cancel();
    const id = ++levelRequest;
    try {
      if (n === null) await Promise.all(grid.floorLevels.map(loadLevel));
      else await loadLevel(n);
      if (id !== levelRequest) return;
      if (!shooter) cancelPair();
      level = n; levels.value = n == null ? 'auto' : String(n); hovered = null; dock = $('floor').value;
      overlay.show(grid, n, rows); $('tacReady').hidden = false;
      render();
    } catch (error) { if (id === levelRequest) failure(error); }
  }
  function pieces(parent, record) {
    const names = [...new Set([...record.ways.map(w => w.hit?.hit), ...record.blockers, record.floorActor].filter(Boolean))];
    for (const name of names) {
      const pose = record.poses?.[name];
      const matches = [];
      for (const [id, root] of roots) {
        const obj = root.userData.source;
        if (!obj || obj.environment || !obj.location || !obj.rotation) continue;
        const own = !obj.added && short(obj.actor ?? '') === short(name);
        if (!own && !obj.added) continue;
        if (!pose || !pose.location) continue;
        const placed = actorPose(obj, root.matrix);
        if (placed.location.every((v,i) => Math.abs(v + grid.shift[i] - pose.location[i]) <= .6) &&
            placed.rotation.every((v,i) => Math.abs(((v - pose.rotation[i] + 98304) % 65536) - 32768) <= 2))
          matches.push([id,root]);
      }
      const candidates = matches.map(([,root]) => short(root.userData.source.actor ?? 'unnamed'));
      text(parent, 'div', name + (matches.length > 1 ? ' · Possible matches · ' + candidates.join(', ') : ''));
      if (matches.length !== 1) continue;
      const [[id, root]] = matches;
      const buttons = text(parent, 'div', '', 'tacRow');
      action(buttons, 'Highlight', () => overlay.highlight(root));
      action(buttons, 'Select piece', () => { toggle(false); select(id); });
    }
  }
  function evidence(record) {
    const div = $('tacEvidence');
    div.replaceChildren();
    if (!record) return;
    if (record.levels?.length) text(div, 'div', 'Floors here · ' + record.levels.join(', '));
    if (record.blockers?.length) text(div, 'div', 'Overlapping pieces · ' + record.blockers.join(', '));
    if (record.floorActor) text(div, 'div', 'Floor · ' + record.floorActor);
    for (const l of record.links ?? []) text(div, 'div', l.action + ' → ' + coords(l.to) + ' · ' + l.cost.toFixed(2));
    if (!record.ways) return;
    for (const w of record.ways) {
      text(div, 'div', directions[w.face] + ' · ' + (w.hit?.hit ?? w.reason ?? 'No hit') +
        (w.agrees ? '' : ' · Predicted ' + (w.rule ?? 'none') + ' differs from stored'));
      for (const [side, test] of Object.entries(w.sides)) text(div, 'small', side + ' ' + test.reason + '  ');
    }
    const steps = links => links.map(l => [l.action, l.to, l.cost.toFixed(3)].join(':')).sort().join('|');
    if (steps(record.links) !== steps(record.predictedLinks))
      text(div, 'div', 'Rebuilt links differ · ' + record.predictedLinks.map(l => l.action + ' ' + coords(l.to)).join(' / '));
    pieces(div, record);
  }
  function cancelPair() {
    clearTimeout(timer); pairId++; result = null; delete panel.dataset.pair;
  }
  function clearShot() {
    cancelPair(); hovered = shooter = null; render();
  }
  function requestPair(t, delay = 0) {
    cancelPair();
    const id = pairId;
    render();
    timer = setTimeout(async () => {
      try {
        const answer = await ask('pair', { from: t, to: target, metres: radii[0], occupied });
        if (id !== pairId || !answer) return;
        result = answer; panel.dataset.pair = JSON.stringify(answer); render();
      } catch (error) { if (id === pairId) failure(error); }
    }, delay);
  }
  function showResult() {
    $('tacShot').hidden = !result;
    $('tacShotTools').hidden = !shooter;
    $('tacOrigins').replaceChildren();
    $('tacPrediction').textContent = 'Predicted · Ordinary units · ' + radii[0] + ' m sight';
    $('tacOccupy').textContent = choosing ? 'Cancel pick' : occupied ? 'Free ' + coords(occupied) : 'Occupied…';
    if (document.activeElement !== $('tacRadius')) $('tacRadius').value = radii[0];
    if (!result) return;
    const words = shotWords(result);
    $('tacShooter').textContent = 'Shooter ' + coords(result.from);
    $('tacLock').textContent = shooter ? 'Pinned' : 'Hover';
    $('tacCover').textContent = words.cover;
    $('tacWhy').textContent = words.why + (result.uncertainties.includes('pawn-offset-may-change-height') ?
      ' Close call. Pawn offsets could change the height.' : '');
    if (result.possiblePointBlank) $('tacWhy').append(' Adjacent tiles · LWR may show Point Blank.');
    $('tacLos').textContent = words.los;
    $('tacFlank').textContent = words.flank;
    $('tacOrigin').hidden = !words.lean;
    $('tacFires').textContent = words.lean ? coords(result.firingTile) : '';
    for (const o of result.origins) text($('tacOrigins'), 'div',
      (o.face ? directions[o.face] + ' · ' + o.lean : 'Standing') + ' ' + coords(o.tile) + ' · ' +
      (o.visible ? 'Clear' : o.reason.replaceAll('-', ' ')));
    if (result.blocker) text($('tacOrigins'), 'div', 'Blocked edge ' + coords(result.blocker.tile) + ' → ' + coords(result.blocker.next));
    for (const f of result.faceScores ?? []) text($('tacOrigins'), 'div', directions[f.face] + ' · ' + f.height + ' · facing score ' + f.score.toFixed(3));
    for (const f of result.flankCandidates) text($('tacOrigins'), 'div',
      (f.lean === 'none' ? 'Standing' : sentence(f.lean) + ' offset') + ' · ' +
      (f.bypass === null ? 'Unresolved angle' : f.bypass ? 'Bypasses every face' : 'Protected by ' +
        Object.keys(f.tests).filter(k => !f.tests[k]).map(k => directions[k]).join(', ')));
    for (const why of result.uncertainties) text($('tacOrigins'), 'div', why.replaceAll('-', ' '));
    return words.active;
  }
  let painted = null, appliedSide = null;
  function render() {
    if (!grid) return;
    if (moving) { movement.draw(); return; }
    const applied = showResult();
    const row = info ?? rowAt(target ?? hovered);
    $('tacTitle').textContent = row ? (target && row.status === 'stop' ? 'Target ' : 'Tile ') + coords(row.tile).split(', ').slice(0,2).join(', ') : 'Inspect a tile';
    $('tacStatus').textContent = row ? statuses[row.status] ?? 'Unknown' : level == null ? 'Any floor' : 'Level ' + level;
    $('tacTile').hidden = !row;
    if (row && (row !== painted || applied !== appliedSide)) {
      painted = row; appliedSide = applied;
      $('tacHeight').textContent = 'Level ' + row.tile[2] + (row.location ? ' · Height ' + Number(row.location[2].toFixed(2)) : '');
      const box = $('tacFaces'); box.replaceChildren();
      for (const [key, name] of Object.entries(directions)) {
        const side = row.faces.find(s => s.face === key);
        const cell = text(box, 'div', row.diagonal ? ({N:'North-east',S:'South-west',E:'South-east',W:'North-west'})[key] : name,
                          side ? 'covered' + (applied === key ? ' applied' : '') : '');
        text(cell, 'span', side ? sentence(side.height) : '—', side ? 'tacShield ' + side.height : '');
      }
    }
    overlay.draw(row, applied, result, occupied);
    restingHint();
  }
  async function ask(op, params) {
    const reply = await post('query', { snapshot, requestId: ++sequence, op, ...params });
    return reply.snapshot === snapshot ? reply.result : null;
  }
  async function inspect(t) {
    delete panel.dataset.tile;
    target = t; info = hovered = null; overlay.highlight(null); evidence(null); render();
    if (!t) return;
    const id = epoch, token = ++tileId;
    try {
      const record = await ask('tile', { tile: t, explain: detail.open });
      if (!record || target !== t || token !== tileId) return;
      info = localRow(record, grid); panel.dataset.tile = String(t); evidence(info); render();
    } catch (error) { if (epoch === id) failure(error); }
  }
  function hover(e) {
    if (area.outgoing() || moving || !grid || pending || shooter || choosing) return;
    const t = e && overlay.pick(e.clientX, e.clientY);
    if (sameTile(t, hovered) || !t && !hovered) return;
    hovered = t;
    if (target && t && !sameTile(t, target) && rowAt(t).status === 'stop' && rowAt(target).status === 'stop')
      requestPair(t, 95);
    else { cancelPair(); render(); }
  }
  function click(e) {
    if (!grid || pending) return;
    pickTile(overlay.pick(e.clientX, e.clientY));
  }
  function pickTile(t) {
    if (!t) return back();
    const outgoing = area.picked(t);
    if (moving) return movement.pick(t);
    if (outgoing && target && !sameTile(t, target) && rowAt(t).status === 'stop') {
      area.cancel(); shooter = target; inspect(t); requestPair(shooter); return;
    }
    if (choosing) {
      if (sameTile(t,target) || sameTile(t,shooter) || rowAt(t).status !== 'stop') return flashHint('Pick another free tile');
      area.cancel(); occupied = t; choosing = false;
      if (shooter) requestPair(shooter); else render();
      return;
    }
    if (target && rowAt(target).status === 'stop') {
      if (sameTile(t, target)) return;
      if (rowAt(t).status !== 'stop' || sameTile(t, occupied)) return flashHint(sameTile(t, occupied) ? 'Occupied' : statuses[rowAt(t).status]);
      shooter = t; hovered = null; requestPair(t);
    } else {
      area.cancel(); cancelPair(); shooter = null; inspect(t);
    }
  }
  let wheelDelta = 0;
  async function stepProbe(x,y,dir) {
    const token = epoch;
    if (level != null) await changeLevel(null);
    if (epoch !== token) return;
    const t = overlay.step(x,y,dir);
    if (!t) return flashHint('No visible floor here');
    hover({ clientX:x, clientY:y });
    flashHint('Tile ' + coords(t) + ' · Ctrl+wheel for the next floor');
  }
  function wheel(e) {
    if (!tacticalOn || !e.ctrlKey) return false;
    e.preventDefault();
    if (!grid || pending) return true;
    wheelDelta += e.deltaY * (e.deltaMode === 1 ? 33 : e.deltaMode === 2 ? 800 : 1);
    if (Math.abs(wheelDelta) >= 50) {
      stepProbe(e.clientX, e.clientY, Math.sign(wheelDelta)); wheelDelta = 0;
    }
    return true;
  }
  function toggle(on) {
    if (on === tacticalOn || !data) return;
    if (on) {
      if (anyGizmoBusy() || coverDrag || lightDrag || pickDrag || sizeDrag || textureDrag || volumeDrag || wallDrag || placing || gridDrag || lookPicking || breaking || assigning || wallDrawing || spawnPlacing || zonePlacing)
        return flashHint('Finish the current tool first');
      setNormalView(); showPop(null); showPieces(false);
      if (gridTool) setGridTool(false);
      if (pickBox) stopPickBox();
      if (pickTool) setPickTool(false);
      select(null);
    }
    setTacticalOn(on); panel.hidden = !on;
    document.body.classList.toggle('tactical', on);
    drawFloorTiles(); lightButton(); restingHint();
    if (on) prepare(); else reset();
  }
  function tick(now) {
    if (!tacticalOn) return;
    if (grid) overlay.orient(camera);
    if (grid && !pending && $('floor').value !== dock) changeLevel(null);
    if (now < nextCheck) return;
    nextCheck = now + 2500;
    if (state() !== context) return prepare();
    if (snapshot && !pending && checking !== lease) {
      // Job status verifies the saved bytes and package, and already has the grid summary. A fresh
      // summary query would walk the grid and verify the same source twice on every heartbeat.
      const job = checking = lease;
      get('jobs/' + job).catch(() => { if (lease === job) prepare(); })
        .finally(() => { if (checking === job) checking = null; });
    }
  }
  function back() {
    if (!grid) return toggle(false);
    if (moving) { if (!movement.back()) toggle(false); return; }
    if (choosing) { choosing = false; render(); }
    else if (shooter || result) clearShot();
    else if (target) { area.cancel(); cancelPair(); inspect(null); }
    else toggle(false);
  }
  function changed() {
    if (!tacticalOn) return;
    const hasEdits = dirty();
    if (unsaved !== hasEdits || context !== state()) prepare(hasEdits);
  }
  $('tacClear').onclick = clearShot;
  $('tacSwap').onclick = () => {
    if (!shooter) return;
    area.cancel(); [target, shooter] = [shooter, target]; radii.reverse(); cancelPair();
    inspect(target); requestPair(shooter);
  };
  $('tacOccupy').onclick = () => {
    area.cancel();
    if (occupied) { occupied = null; if (shooter) requestPair(shooter); }
    else { choosing = !choosing; if (choosing) flashHint('Pick a temporary occupant'); }
    render();
  };
  $('tacRadius').onchange = e => {
    if (!e.target.checkValidity() || !e.target.value) { e.target.value = radii[0]; return; }
    area.cancel(); radii[0] = Number(e.target.value);
    if (shooter) requestPair(shooter); else render();
  };
  $('editTactical').onclick = () => toggle(!tacticalOn);
  levels.onchange = () => { changeLevel(levels.value === 'auto' ? null : Number(levels.value)); levels.blur(); };
  detail.ontoggle = () => { if (detail.open && grid && target && !info?.ways) inspect(target); };
  $('tacPick').onsubmit = e => {
    e.preventDefault();
    const t = $('tacCoords').value.trim().split(/[, ]+/).map((v,i) => Number(v) + (grid.offset[i] ?? 0));
    if (t.length !== 3 || !t.every((v,i) => Number.isInteger(v) && v >= 0 && v < grid.dims[i])) return flashHint('Outside grid');
    if (level === null && loaded.has(t[2])) return pickTile(t);
    changeLevel(t[2]).then(() => { if (grid) pickTile(t); });
  };
  renderer.domElement.addEventListener('pointerleave', () => { if (tacticalOn) hover(null); });
  window.addEventListener('focus', () => { nextCheck = 0; });
  window.addEventListener('pagehide', () => { if (tacticalOn) reset(); });
  window.addEventListener('pageshow', e => { if (tacticalOn && e.persisted) prepare(); });
  document.addEventListener('click', e => {
    if (!tacticalOn || !e.target.closest('#rail button, #editGrid, #editUndo, #editRedo, #editResetAll')) return;
    if (e.target.closest('#viewsFly') && !e.target.closest('#editGrid')) return;
    if (e.target.closest('#frame')) return;
    e.preventDefault(); e.stopImmediatePropagation(); flashHint('Leave Tactical Preview to edit');
  }, true);
  return { toggle, back, hover, click, wheel, tick, changed };
}
