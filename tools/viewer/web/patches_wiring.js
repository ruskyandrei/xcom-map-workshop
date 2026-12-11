// The Patches view (Shift+P; the patch levels plan, Part C: read only): the Long War patch levels the header's mission
// streams into the map, what each brings and what its script changes. It behaves as the Diagonal cover view does: a
// view of its own, its row in the Views list only while the header's mission streams a patch level, its list under
// its row as the EXALT view's. Here:
// - the view on and off (setPatchesShown, a level to pick with it: the piece panel's Show in the Patches view): the
//   other views step aside (and it steps aside for them: views.js lightButton), and a piece picked that is no part of
//   the picked level takes the view off (selection.js asks patchesAside);
// - its list (renderList): each Long War level of the header's mission's record, its parts counted and the changes
//   its script makes, one sentence each with the number it takes (patch_rules.js changeWords); a script read as one
//   is one row, what could be read of it dimmed under it; the level's lights in one line that picks nothing (they light
//   nothing in the game: F-372, the plan's decision D10); the Firaxis levels and the landing intro named at its foot,
//   a mission level with a button to the Spawns or EXALT view (D3). A row's first place (.exaltmark) is left empty: a
//   level's and a change's tick go there when they can be switched (Parts D and E);
// - a level picked: the map's pieces dimmed (cutaway.js asks patchLook and patchFill for each root), the level's own
//   parts drawn bright whatever Hide patch helpers says, its hidden cover blocks and ladders in their colours, its
//   rework areas as dashed cubes (centre ± radius: the tiles the battle works out again as it starts; rework_draw.js,
//   as the Diagonal cover view draws them); a click picks one of its parts (a piece through select, so the piece panel
//   shows it with its Long War patch section; an area here), nothing else; Ctrl and the wheel step through those under
//   the cursor (pick_step.js asks patchPartsAt);
// - a change picked in the list: the pieces and actors it takes outlined in the accent colour (a removed or hidden one
//   drawn as a ghost), and the panel says it: its sentence, its author's comment, what each of its choosers finds,
//   how it chooses, the targets no rework area holds (rule 9) and its steps, folded;
// - the panel (#patchPanel): the picked change's, the picked area's, or the level's summary with nothing picked; the
//   piece panel's Long War patch section for a picked part (patchBox): what it is, what a block adds over the map's
//   tiles (rule 8: patch_rules.js partAdds), the changes that name it, and outside the view the button to it.
// Nothing here changes the project: no gizmo takes a part (app.js's gizmo keeps stream pieces fixed), and the keys
// that would edit say so.
//
// createPatchesWiring takes what it needs of app.js as one argument object, when app.js makes it, after the views and
// the Diagonal cover view (whose switches it calls): the world, the camera and the renderer, the pieces' ray, a box's
// edge under the pointer, the selection, the header's mission, the views' switches, the cutaway (made after it: called
// through) and the hints. Its own state is the layer it draws on and what it worked out last; whether the view is on and
// the level, change and area picked are editor_state.js's.
import * as THREE from 'three';
import { onHub } from './edit_hub.js';
import { areaPicked, changePicked, data, diagonalOn, effectsOn, families, lightsOn, missionPickValue, patchesOn, patchPicked, roots,
         selected, setAreaPicked, setChangePicked, setPatchesOnValue, setPatchPicked, spawnsOn, volumesOn, zonesOn } from './editor_state.js';
import { actorsOf, addedActor, areaName, changesNaming, changeWords, commonWords, levelWords, partAdds, partChip, partsOf, partTitle,
         patchLevels, piecesIn, reworkCubes, reworkedBox, stepWords, targetsOf, whyWords, wordsOf } from './patch_rules.js';
import { labelTexture, reworkLines } from './rework_draw.js';
import { boxLines } from './lights_view.js';
import { fullTiles } from './ladders.js';
import { BOX_EDGES, gameToView } from './handles.js';
import { isStream } from './piece_records.js';
import { exaltStreams } from './spawns_view.js';
import { ask } from './api.js';
import { TILE } from './constants.js';
import { plural, sentence, short, text } from './dom_words.js';

const SVG = 'http://www.w3.org/2000/svg';
// the parts' colours (the mock's): a hidden cover block, a ladder, a hidden floor or other hidden piece; the outline of
// what a change takes, a removed one's ghost, the picked area's outline
const BLOCK = 0xe7c594, LADDER = 0x9db4f0, HIDDEN = 0x9fd8a8, ACCENT = 0x82d5ce, GHOST = 0xe08a7a, PICKED = 0xffffff;
const AREA_LABEL_PX = 18;
// the words keys of the changes that take their targets out of the battle: drawn as ghosts
const GONE = new Set(['remove', 'hide', 'hide-pod-abductees', 'remove-narrative']);

export function createPatchesWiring({ $, boxEdgeAt, camera, cutaway, editedKey, flashHint, headerMission, headerMissions, lightButton,
                                      pickAll, rayAt, renderer, restingHint, select, setDiagonalShown, setEffectsShown, setExaltShown,
                                      setLightsShown, setSpawnsShown, setVolumesShown, setZonesShown, showLandingLayer, stopPickBox,
                                      world }) {
  const layer = new THREE.Group();
  layer.name = 'patchLayer'; layer.renderOrder = 8;
  world.add(layer);
  // the action table's classes (patch_actions.json): the steps' titles and words, and the class an action that chooses
  // its own actors looks at; asked for once, as a map whose header's mission streams a patch level opens
  let actions = null, asked = false;
  function askActions() {
    if (asked) return;
    asked = true;
    ask('/patch-actions.json').then(r => { actions = r?.classes ?? null; if (patchesOn) refresh(); });
  }

  // ---------------------------------------------------------------- what the view reads
  const recordNow = () => (data && !data.preview ? headerMission() ?? null : null);
  const levelsNow = () => patchLevels(data, recordNow());
  /** Whether the header's mission streams a Long War patch level (the row and its key are shown while it does). */
  const patchesServed = () => Boolean(data) && !data.preview && levelsNow().lwr.length > 0;
  const entryOf = name => data?.streams?.[name] ?? null;
  const partsCache = new Map();
  const partsNow = (name = patchPicked) => {
    if (!name || !entryOf(name)) return { pieces: [], areas: [], lights: [] };
    if (!partsCache.has(name)) partsCache.set(name, partsOf(entryOf(name), data.meshes));
    return partsCache.get(name);
  };
  const cubesNow = () => reworkCubes(data, recordNow()?.streams ?? []);
  // A root's box in game axes [x0, y0, z0, x1, y1, z1] (the view's basis is x, up, y)
  const gameBox = box => [box.min.x, box.min.z, box.min.y, box.max.x, box.max.z, box.max.y];
  // The project's edits as the choosers see them (patch_rules.js actorsOf): the map's pieces it deletes, those it
  // moves (where they stand now), and its copies (by what they copy). Worked out again when the edits change.
  let actorsKey = null, actorsCache = [];
  function actorsNow() {
    const key = `${editedKey()}#${(recordNow()?.streams ?? []).join(',')}`;
    if (key === actorsKey) return actorsCache;
    const gone = new Set(), moved = new Map(), copies = new Map();
    for (const r of roots.values()) {
      const o = r.userData.source;
      if (!o || isStream(o) || !(r.userData.edit || r.userData.deleted || o.added)) continue;
      const k = `map|${o.actor}`;
      if (o.added) {
        if (r.userData.deleted) continue;
        const box = gameBox(new THREE.Box3().setFromObject(r)), was = copies.get(o.actor);
        copies.set(o.actor, was ? { ...was, box: [0, 1, 2].map(i => Math.min(was.box[i], box[i])).concat([3, 4, 5].map(i => Math.max(was.box[i], box[i]))) }
          : addedActor(o, [r.position.x, r.position.z, r.position.y], box));
      } else if (r.userData.deleted) gone.add(k);
      else if (!moved.has(k)) moved.set(k, { location: [r.position.x, r.position.z, r.position.y], box: gameBox(new THREE.Box3().setFromObject(r)) });
    }
    actorsCache = actorsOf(data, recordNow()?.streams ?? [], { gone, moved, added: [...copies.values()] });
    actorsKey = key;
    return actorsCache;
  }
  // The level's areas by their short names, with the brush box a volume chooser takes actors by
  const areasOf = name => Object.fromEntries((entryOf(name)?.rebuildSpheres ?? []).filter(s => s.box).map(s => [short(s.actor), s.box]));
  // What a level's choosers are matched with (patch_rules.js targetsOf): its class tree, its areas, its name, the actions
  const optionsOf = name => ({ classParents: entryOf(name)?.classParents ?? {}, areas: areasOf(name), level: name, actions });
  // A change of a level, its targets and its words (patch_rules.js targetsOf and changeWords)
  function changeNow(name, id) {
    const script = entryOf(name)?.script;
    if (!script) return null;
    const change = id === 'script' ? null : (script.changes ?? []).find(c => c.id === id);
    if (id !== 'script' && !change) return null;
    const options = optionsOf(name);
    const list = change ? [change] : script.changes ?? [];
    const results = list.map(c => targetsOf(c, actorsNow(), options));
    const words = list.map((c, k) => changeWords(c, results[k], { parts: partsNow(name), cubes: cubesNow() }));
    return { change, script, results, words, targets: [...new Map(results.flatMap(r => r.targets).map(a => [a.key, a])).values()],
             gone: list.some(c => GONE.has(c.words)) };
  }

  // ---------------------------------------------------------------- the view on and off
  function setPatchesShown(on, level = null) {
    on = Boolean(on) && patchesServed();
    const { lwr } = levelsNow();
    if (on && level && lwr.some(l => l.name === level) && level !== patchPicked) { setPatchPicked(level); setChangePicked(null); setAreaPicked(null); }
    if (on && !lwr.some(l => l.name === patchPicked)) { setPatchPicked(lwr[0]?.name ?? null); setChangePicked(null); setAreaPicked(null); }
    if (on === patchesOn) { refresh(); return; }
    if (on) {
      if (diagonalOn) setDiagonalShown(false);
      if (spawnsOn) setSpawnsShown(false);
      if (volumesOn) setVolumesShown(false);
      if (lightsOn) setLightsShown(false);
      if (zonesOn) setZonesShown(false);
      if (effectsOn) setEffectsShown(false);
      stopPickBox();
      askActions();
    } else {
      setChangePicked(null); setAreaPicked(null);
      $('dragHint').hidden = true; restingHint?.();
    }
    setPatchesOnValue(on);
    // (a part of the picked level stays picked into the view; anything else is let go)
    if (on && selected && !isPart(selected)) select(null);
    lightButton(); showLandingLayer(); cutaway(); draw(); renderList(); panel();
    // (out of the view, a hidden part picked in it is no longer drawn: let go)
    if (!on && selected && !roots.get(selected)?.visible) select(null);
    if (on) { flashHint(`Patches view: ${patchPicked} isolated · click its parts, or a change in its list (in the Views list) · Shift+P leaves it`); hint(); }
  }
  /** Whether a root is a part of the level picked in the view. */
  const isPart = id => { const o = roots.get(id)?.userData.source; return Boolean(o && isStream(o) && o.stream === patchPicked); };
  /** A piece picked another way (selection.js select): the view steps aside unless it is a part of its level. */
  function patchesAside(id) {
    if (!patchesOn || !id) return;
    if (!isPart(id)) { setPatchesShown(false); return; }
    // (a part picked lets the picked area go; a picked change stays outlined)
    if (areaPicked) { setAreaPicked(null); draw(); hint(); }
  }
  function pickLevel(name) {
    if (!patchesOn) { setPatchesShown(true, name); return; }
    if (name === patchPicked) { if (changePicked || areaPicked) { setChangePicked(null); setAreaPicked(null); refresh(); } return; }
    setPatchPicked(name); setChangePicked(null); setAreaPicked(null);
    if (selected) select(null);
    refresh();
  }
  function pickChange(id) {
    setChangePicked(changePicked?.level === patchPicked && changePicked.id === id ? null : { level: patchPicked, id });
    setAreaPicked(null);
    if (selected) select(null);
    refresh();
  }
  function pickArea(actor) {
    setAreaPicked(actor ? { level: patchPicked, actor } : null);
    setChangePicked(null);
    if (selected) select(null);
    refresh();
  }
  // After the view's state changed: the pieces' looks, the layer, the list and the panel, the hint
  let targetsNow = null;          // { ids (the export records of what the picked change takes), gone }
  function refresh() {
    const c = patchesOn && changePicked ? changeNow(changePicked.level, changePicked.id) : null;
    targetsNow = c ? { ids: new Set(c.targets.flatMap(a => a.ids ?? [])), gone: c.gone, targets: c.targets } : null;
    cutaway(); draw(); renderList(); panel(); hint();
  }

  // ---------------------------------------------------------------- the pieces' looks (cutaway.js asks)
  // What a root is in the view: null outside it; else 'dim' (a piece of the map, or of another level), a part's kind
  // ('block', 'floor', 'ladder', 'hidden' or 'piece': drawn whatever Hide patch helpers says), 'target' (a piece the
  // picked change takes) or 'gone' (one it takes out of the battle).
  const kindsCache = new Map();
  function patchLook(root) {
    if (!patchesOn || !patchPicked) return null;
    const o = root.userData.source;
    if (isStream(o) && o.stream === patchPicked) {
      if (!kindsCache.has(patchPicked)) kindsCache.set(patchPicked, new Map(partsNow().pieces.map(p => [p.actor, p.kind])));
      return kindsCache.get(patchPicked).get(o.actor) ?? 'piece';
    }
    if (targetsNow?.ids.has(o.id)) return targetsNow.gone ? 'gone' : 'target';
    return 'dim';
  }
  const fill = color => new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.42, depthWrite: false, side: THREE.DoubleSide });
  const FILLS = { block: fill(BLOCK), floor: fill(HIDDEN), hidden: fill(HIDDEN), gone: fill(GHOST) };
  FILLS.ladder = fill(LADDER);
  /** The material a look draws a root's meshes in, or null for its own (a visible part, a target) or the dimmed one. */
  const patchFill = look => FILLS[look] ?? null;

  // ---------------------------------------------------------------- the layer: areas, the picked area, the outlines
  const cubeOf = a => [0, 1, 2].map(k => a.centre[k] - a.radius).concat([0, 1, 2].map(k => a.centre[k] + a.radius));
  function edgesOf(points, b) {
    const at = ([i, j, k]) => gameToView([b[i * 3], b[1 + j * 3], b[2 + k * 3]]);
    for (const [lo, hi] of BOX_EDGES) points.push(at(lo), at(hi));
  }
  const screenScale = px => px / Math.max(1, renderer.domElement.clientHeight) * 2 * Math.tan(THREE.MathUtils.degToRad(camera.fov ?? 50) / 2);
  function clear() {
    for (const o of [...layer.children]) {
      layer.remove(o); o.geometry?.dispose();
      if (o.userData.ownMap) o.material?.map?.dispose();
      o.material?.dispose();
    }
  }
  function draw() {
    clear();
    if (!patchesOn || !patchPicked || !data) return;
    const parts = partsNow(), dashed = [];
    for (const a of parts.areas) edgesOf(dashed, cubeOf(a));
    if (dashed.length) layer.add(reworkLines(dashed));
    const area = areaPicked?.level === patchPicked ? parts.areas.find(a => a.actor === areaPicked.actor) : null;
    if (area) {
      const b = cubeOf(area);
      layer.add(boxLines([new THREE.Box3(gameToView(b.slice(0, 3)), gameToView(b.slice(3)))], PICKED));
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: labelTexture(area.label), depthTest: false, transparent: true, sizeAttenuation: false }));
      const image = s.material.map.image;
      s.scale.set(screenScale(AREA_LABEL_PX) * image.width / image.height, screenScale(AREA_LABEL_PX), 1);
      s.center.set(0.5, -0.25); s.position.copy(gameToView([area.centre[0], area.centre[1], b[5]])); s.renderOrder = 10; s.raycast = () => {};
      s.userData.ownMap = true;
      layer.add(s);
    }
    if (targetsNow?.targets.length) {
      const boxes = [];
      for (const a of targetsNow.targets) {
        const rs = (a.ids ?? []).map(id => roots.get(id)).filter(r => r && r.visible);
        if (rs.length) { for (const r of rs) boxes.push(new THREE.Box3().setFromObject(r)); continue; }
        if (!a.box) continue;
        const b = a.box[0] === a.box[3] ? [a.box[0] - 24, a.box[1] - 24, a.box[2] - 24, a.box[0] + 24, a.box[1] + 24, a.box[2] + 24] : a.box;
        boxes.push(new THREE.Box3(gameToView(b.slice(0, 3)), gameToView(b.slice(3))));
      }
      const lines = boxLines(boxes.filter(b => !b.isEmpty()), ACCENT);
      lines.userData.patchTargets = boxes.length;
      layer.add(lines);
    }
  }

  // ---------------------------------------------------------------- picking in the view
  // What a click could pick under a screen point: the picked level's pieces along the ray, and its areas by an edge
  // within reach or by the ray passing through their cube; as pick_step.js's candidates ({ kind, id | actor, distance }).
  function patchPartsAt(x, y) {
    if (!patchesOn || !patchPicked) return [];
    const out = [], seen = new Set();
    for (const h of pickAll(x, y)) {
      const id = h.object.userData.objectId;
      if (!isPart(id) || seen.has(id)) continue;
      seen.add(id); out.push({ kind: 'piece', id, distance: h.distance });
    }
    const ray = rayAt(x, y).ray;
    for (const a of partsNow().areas) {
      const b = cubeOf(a), edge = boxEdgeAt(b, x, y);
      const hit = ray.intersectBox(new THREE.Box3(gameToView(b.slice(0, 3)), gameToView(b.slice(3))), new THREE.Vector3());
      if (edge || hit) out.push({ kind: 'patch-area', actor: a.actor, edge: Boolean(edge), size: a.radius,
                                  distance: edge ? edge.distance : hit.distanceTo(ray.origin) });
    }
    return out.sort((a, b) => a.distance - b.distance);
  }
  /** A click in the view: a part of the picked level picked (a piece, else an area by its edge, else the smallest area
   *  the ray passes through), or, beside them, what was picked let go. */
  function patchClick(e) {
    const list = patchPartsAt(e.clientX, e.clientY);
    const piece = list.find(c => c.kind === 'piece');
    const area = list.find(c => c.kind === 'patch-area' && c.edge) ?? list.filter(c => c.kind === 'patch-area').sort((a, b) => a.size - b.size)[0];
    if (piece) { if (areaPicked) { setAreaPicked(null); draw(); } select(piece.id); return; }
    if (area) { pickArea(area.actor); return; }
    if (selected) select(null);
    if (areaPicked || changePicked) { setAreaPicked(null); setChangePicked(null); refresh(); }
  }
  // (pick_step.js: an area stepped to is picked as a click picks it, and named)
  const chooseArea = actor => pickArea(actor);
  const areaNameOf = actor => sentence(`rework ${areaName(actor)}`);
  /** The view's keys (navigation.js asks first; `ctrl`: with Ctrl or Cmd): Escape lets the picked change or area go;
   *  the keys that would edit (Delete, [ and ], Ctrl+C, X, V, D and G) say that the view shows and changes nothing. */
  function patchKey(key, ctrl = false) {
    if (!patchesOn) return false;
    if (!ctrl && key === 'escape' && (changePicked || areaPicked)) { setChangePicked(null); setAreaPicked(null); refresh(); return true; }
    if (ctrl ? ['c', 'x', 'v', 'd', 'g'].includes(key) : ['delete', '[', ']'].includes(key)) {
      flashHint('The Patches view shows what Long War\'s levels bring: it changes nothing in the project');
      return true;
    }
    return false;
  }
  function hint() {
    if (!patchesOn) return;
    const area = areaPicked && partsNow().areas.find(a => a.actor === areaPicked.actor);
    const words = changePicked ? 'The outlined pieces are those the picked change acts on · Esc lets it go · Shift+P leaves the view'
      : area ? `${sentence(area.label)} of ${patchPicked}: the battle works out its tiles again as it starts · Esc lets it go`
      : `Patches view: click a part of ${patchPicked} to see what it is · a change in its list outlines what it acts on · Shift+P leaves it`;
    $('dragHint').textContent = words; $('dragHint').hidden = false;
  }

  // ---------------------------------------------------------------- the list (under its row in the Views list)
  const icon = (id, title = '') => {
    const s = document.createElementNS(SVG, 'svg'), u = document.createElementNS(SVG, 'use');
    s.setAttribute('class', 'i'); s.setAttribute('aria-hidden', 'true'); u.setAttribute('href', `#${id}`); s.append(u);
    if (title) { const t = document.createElementNS(SVG, 'title'); t.textContent = title; s.append(t); }
    return s;
  };
  const missionLabel = () => headerMissions().find(m => m.value === missionPickValue)?.label ?? 'this mission';
  function row(list, cls, name, value, title = '') {
    const r = text(list, 'div', '', `exaltrow ${cls}`.trim());
    r.setAttribute('role', 'listitem');
    if (title) r.title = title;
    text(r, 'span', '', 'exaltmark');          // (the place of a level's or a change's tick: Parts D and E)
    const n = text(r, 'span', '', 'exaltname');
    text(n, 'span', name);
    if (value !== null) text(r, 'span', value, 'tickval');
    return { r, n };
  }
  function renderList() {
    const box = $('patchesFlyout');
    if (!box) return;
    box.closest('.viewrows')?.classList.toggle('wide', patchesOn);
    box.replaceChildren();
    if (!patchesOn) return;
    const { lwr, firaxis } = levelsNow();
    const head = text(box, 'div', '', 'exalthead');
    text(head, 'span', `Long War · ${plural(lwr.length, 'level')}`);
    text(head, 'span', missionLabel(), 'exaltcount').title = 'The mission the header shows: the levels its record streams into the map';
    const list = text(box, 'div', '', 'exaltlist patchlist');
    list.setAttribute('role', 'list');
    for (const l of lwr) {
      const parts = partsNow(l.name), words = levelWords(l.entry, parts), on = l.name === patchPicked;
      const { r, n } = row(list, `pick patchlevel${on && !changePicked ? ' on' : ''}`, l.name, words.line,
                           `${words.script}${l.missions > 1 ? ` Streamed by ${l.missions} of the map's missions.` : ''}`);
      r.dataset.level = l.name;
      if (l.missions > 1) text(n, 'span', `in ${l.missions} of the map's missions`, 'exaltwhen');
      r.onclick = () => pickLevel(l.name);
      if (on) levelRows(list, l, parts, words);
    }
    const foot = text(box, 'div', 'Firaxis · read only', 'exaltsect');
    foot.title = 'The mission\'s own levels and the landing intro: drawn with the map in every view';
    const fl = text(box, 'div', '', 'exaltlist');
    fl.setAttribute('role', 'list');
    const exalt = exaltStreams(data);
    for (const f of firaxis) {
      const { r, n } = row(fl, 'patchfiraxis', f.name, null, f.kind === 'intro' ? 'The Skyranger\'s landing, played as the battle opens' : 'The mission\'s own level: its spawn points and objectives');
      r.dataset.level = f.name;
      text(n, 'span', f.kind === 'intro' ? 'the landing intro' : 'the mission\'s own level', 'exaltwhen');
      if (f.kind !== 'mission') continue;
      const toExalt = exalt.has(f.name), b = text(r, 'button', toExalt ? 'EXALT view' : 'Spawns view');
      b.type = 'button';
      b.title = toExalt ? 'The EXALT view: this level\'s hold areas, radar arrays, the operative\'s point and the reinforcements'
        : 'The Spawns view: this level\'s spawn points and objectives';
      b.onclick = e => { e.stopPropagation(); if (toExalt) setExaltShown(true); else setSpawnsShown(true); };
    }
  }
  // The picked level's rows: its parts counted, its lights in a line of their own, its script's changes
  function levelRows(list, l, parts, words) {
    for (const [what, count] of words.counts) row(list, 'patchsub patchpart', what, String(count));
    if (words.lights) {
      row(list, 'patchsub patchpart patchdim', sentence(words.lights), null,
          'Its lights are made in the level but light nothing in the game: the battle draws the map\'s own baked light (F-372). The view draws no marker for them');
    }
    const script = l.entry?.script;
    if (!script) return;
    const live = changePicked?.level === l.name ? changePicked.id : null;
    if (script.whole) {
      const { r, n } = row(list, `patchsub pick${live === 'script' ? ' on' : ''}`, 'Its script', '', `Read as one change: ${whyWords(script.why)}`);
      text(n, 'span', `read as one: ${whyWords(script.why)}`, 'exaltwhen');
      r.dataset.change = 'script';
      r.onclick = () => pickChange('script');
    } else if (script.changes?.length) row(list, 'patchsub patchpart', 'What its script does', null);
    const options = optionsOf(l.name), cubes = cubesNow();
    for (const c of script.changes ?? []) {
      const result = targetsOf(c, actorsNow(), options), w = changeWords(c, result, { parts, cubes });
      const { r, n } = row(list, `patchsub pick${script.whole ? ' patchdim' : ''}${live === c.id ? ' on' : ''}`, w.sentence, w.countWords,
                           [w.comment ? `"${w.comment}"` : '', w.outside ?? ''].filter(Boolean).join('\n'));
      r.dataset.change = c.id;
      if (w.outside) { const m = r.querySelector('.exaltmark'); m.classList.add('warn'); m.append(icon('i-warn', w.outside)); }
      if (w.comment) text(n, 'span', `"${w.comment}"`, 'exaltwhen');
      r.onclick = () => pickChange(c.id);
    }
  }

  // ---------------------------------------------------------------- the panel
  const els = { panel: $('patchPanel'), title: $('patchTitle'), sub: $('patchSub'), chips: $('patchChips'), body: $('patchBody') };
  function chip(words, cls = 'chip', title = '') { const c = text(els.chips, 'span', words, cls); if (title) c.title = title; return c; }
  function terms(parent, pairs) {
    const dl = text(parent, 'dl', '');
    for (const [t, d] of pairs) { text(dl, 'dt', t); text(dl, 'dd', d); }
    return dl;
  }
  function panel() {
    els.panel.hidden = !patchesOn || !patchPicked || Boolean(selected && roots.get(selected));
    if (els.panel.hidden) return;
    els.chips.replaceChildren(); els.body.replaceChildren();
    const area = areaPicked?.level === patchPicked ? partsNow().areas.find(a => a.actor === areaPicked.actor) : null;
    if (changePicked?.level === patchPicked) changePanel(changeNow(patchPicked, changePicked.id));
    else if (area) areaPanel(area);
    else levelPanel();
  }
  function levelPanel() {
    const l = levelsNow().lwr.find(x => x.name === patchPicked), parts = partsNow(), words = levelWords(l?.entry, parts);
    els.title.textContent = patchPicked;
    els.sub.textContent = `A Long War patch level · streamed by ${l?.missions > 1 ? `${l.missions} of the map's missions` : 'this mission'}`;
    chip('Long War');
    terms(els.body, words.counts.map(([t, n]) => [t, String(n)]));
    text(els.body, 'div', words.script);
    if (words.lights) text(els.body, 'div', `${sentence(words.lights)}.`, 'lightnote');
    text(els.body, 'div', 'Click one of its parts in the view, or a change in its list (in the Views list).', 'lightnote');
  }
  function areaPanel(area) {
    const parts = partsNow(), held = piecesIn(area, parts).filter(p => p.kind !== 'area');
    els.title.textContent = sentence(`rework ${area.label}`);
    els.sub.textContent = `${patchPicked} · ${short(area.actor)}`;
    chip('Long War'); chip(`${plural(Math.round((2 * area.radius) / TILE), 'tile')} across`, 'chip', 'Centre ± its reach on every axis: the cube the battle reads');
    text(els.body, 'div', 'As the battle starts, the game works out the tiles in this cube again from what stands there then: a piece a script re-flags counts here, and a hidden cover block here gives its cover.');
    if (held.length) text(els.body, 'div', `It holds ${plural(held.length, 'part')} of the level: ${[...new Set(held.map(p => partTitle(p).toLowerCase()))].join(', ')}.`);
    const naming = changesNaming(entryOf(patchPicked)?.script, short(area.actor));
    if (naming.length) {
      text(els.body, 'div', 'Its script chooses by it:', 'lightnote');
      const options = optionsOf(patchPicked);
      const ol = text(els.body, 'ol', '');
      for (const c of naming) text(ol, 'li', changeWords(c, targetsOf(c, actorsNow(), options), { parts, cubes: cubesNow() }).sentence);
    }
  }
  function changePanel(c) {
    if (!c) { levelPanel(); return; }
    const script = c.script, whole = !c.change;
    els.title.textContent = whole ? `${patchPicked}'s script` : `A change of ${patchPicked}'s script`;
    els.sub.textContent = script.whole ? `Read as one: ${whyWords(script.why)}` : 'Runs as the map loads';
    chip('Long War');
    if (whole) {
      text(els.body, 'div', `What could be read of it: ${plural(c.words.length, 'change')}, each in its list.`);
      const ol = text(els.body, 'ol', '');
      for (const w of c.words) text(ol, 'li', w.sentence);
      text(els.body, 'div', `${plural(c.targets.length, 'actor')} of what the editor shows ${c.targets.length === 1 ? 'is' : 'are'} outlined.`, 'lightnote');
      return;
    }
    const w = c.words[0];
    text(els.body, 'div', w.sentence, 'patchsentence');
    if (w.comment) text(els.body, 'div', `"${w.comment}"`, 'patchquote').title = 'Its author\'s comment, in the script';
    if (w.touches.length) {
      text(els.body, 'div', 'What it looks for', 'lightnote');
      terms(els.body, w.touches.map(t => [t.words, t.count === null ? '' : String(t.count)]));
    }
    if (w.how) text(els.body, 'div', w.how, 'lightnote');
    if (w.none) text(els.body, 'div', w.none, 'lightnote');
    if (w.outside) {
      const warn = text(els.body, 'div', '', 'flagsask diagrework');
      warn.setAttribute('role', 'note');
      warn.append(icon('i-warn'));
      text(warn, 'span', w.outside);
    }
    const steps = stepWords(c.change, actions);
    if (steps.length) {
      const fold = text(els.body, 'details', '', 'fold');
      const sum = text(fold, 'summary', '', 'posehead');
      text(sum, 'span', 'Script steps', 'headname'); text(sum, 'span', String(steps.length), 'foldval');
      const ol = text(fold, 'ol', '');
      for (const s of steps) text(ol, 'li', s.words ? `${s.title}: ${s.words}` : s.title).title = s.op;
    }
  }

  // ---------------------------------------------------------------- the piece panel's Long War patch section
  // What a picked piece of a Long War level is (selection.js runs the edit hub's select-sections with its root)
  function patchBox(root) {
    const o = root?.userData?.source, lwr = Boolean(o && isStream(o) && entryOf(o.stream)?.kind === 'lwr' && !root.userData.light);
    $('patchBox').hidden = !lwr;
    if (!lwr) return;
    const part = partsNow(o.stream).pieces.find(p => p.actor === o.actor);
    $('patchBoxLevel').textContent = o.stream;
    const body = $('patchBoxText');
    body.replaceChildren();
    if (part) {
      text(body, 'div', `${partTitle(part)} · ${partChip(part)}`, 'patchsentence');
      if (part.kind === 'block') text(body, 'div', blockWords(o.stream, part));
      else if (part.kind === 'ladder') text(body, 'div', part.hidden ? 'A ladder hidden in the game: units climb where it stands, as Long War placed it.' : 'A ladder Long War adds to the map.');
      else if (part.kind === 'floor') text(body, 'div', 'A hidden floor: units stand on it in the game where it lies.');
    }
    const named = changesNaming(entryOf(o.stream)?.script, short(o.actor));
    if (named.length) {
      const options = optionsOf(o.stream);
      for (const c of named) {
        const w = changeWords(c, targetsOf(c, actorsNow(), options), { parts: partsNow(o.stream), cubes: cubesNow() });
        text(body, 'div', `Its script: ${w.sentence.charAt(0).toLowerCase()}${w.sentence.slice(1)}.`, 'lightnote');
      }
    }
    $('patchShow').hidden = patchesOn && patchPicked === o.stream;
  }
  // Rule 8: what a hidden cover block adds over the map's baked tiles, with the map's pieces it stands in (families'
  // coverHelpers) and whether a rework area holds it
  function blockWords(level, part) {
    const grid = data?.tileGrid ? { corner: data.tileGrid.tiles, dims: data.tileGrid.dimensions, size: data.tileGrid.size } : null;
    let full = grid ? fullTiles(data.tactical) : null;
    const inside = [];
    for (const [actor, blocks] of Object.entries(families?.coverHelpers ?? {})) {
      if (!blocks.some(b => b.stream === level && b.actor === part.name)) continue;
      const piece = [...roots.values()].find(r => r.userData.source.actor === actor && !isStream(r.userData.source));
      inside.push({ actor, mesh: data.meshes[piece?.userData.source.mesh]?.name ?? actor, gone: Boolean(piece && (piece.userData.deleted || piece.userData.edit)) });
    }
    // (a map piece it stands in that the project moves or deletes no longer fills its tiles: they count as open)
    if (full && inside.some(p => p.gone)) {
      full = new Set(full);
      for (const p of inside.filter(x => x.gone)) {
        const r = [...roots.values()].find(x => x.userData.source.actor === p.actor);
        const b = r && new THREE.Box3().setFromObject(r);
        if (b && !b.isEmpty()) for (let x = b.min.x; x <= b.max.x; x += 48) for (let y = b.min.z; y <= b.max.z; y += 48) for (let z = b.min.y; z <= b.max.y; z += 32) {
          const t = [Math.floor((x - grid.corner[0]) / grid.size[0]), Math.floor((y - grid.corner[1]) / grid.size[1]), Math.floor((z - grid.corner[2]) / grid.size[2])];
          full.delete(t.join(','));
        }
      }
    }
    const kept = inside.filter(p => !p.gone).map(p => p.mesh);
    const name = kept.length ? (commonWords(kept).join(' ') || wordsOf(kept[0]).join(' ')) : '';
    return partAdds(part, { full, grid }, name ? [name] : [], reworkedBox(part.box, cubesNow())).words;
  }
  $('patchShow').onclick = () => {
    const o = roots.get(selected)?.userData.source;
    if (o && isStream(o)) setPatchesShown(true, o.stream);
  };

  // ---------------------------------------------------------------- the row, and the header's mission
  /** The row and its key shown only while the header's mission streams a patch level; the view off when it stops,
   *  its picked level another of the record's when it is no longer one. */
  function syncPatchesRow() {
    const served = patchesServed();
    $('editPatches').hidden = !served;
    if (!served && patchesOn) { setPatchesShown(false); return; }
    if (patchesOn && !levelsNow().lwr.some(l => l.name === patchPicked)) { setPatchesShown(true); return; }
    lightButton();
    if (patchesOn) refresh();
  }
  $('editPatches').onclick = () => data && setPatchesShown(!patchesOn);
  // After an edit (a piece moved, copied or deleted changes what a change takes) and a change of the header's mission
  onHub('edit', 'patches', () => {
    if (!data) return;
    $('editPatches').hidden = !patchesServed();
    if (!asked && !$('editPatches').hidden) askActions();
    if (patchesOn && changePicked) { const was = actorsKey; actorsNow(); if (was !== actorsKey) refresh(); }
  });
  onHub('mission', 'patches', () => {
    if (!data) return;
    partsCache.clear(); kindsCache.clear();
    if (patchesServed()) askActions();
    syncPatchesRow();
  });
  onHub('select-sections', 'patches', root => { patchBox(root); panel(); });

  // (for the test hooks: the view as it is now)
  function patchesState() {
    const rows = [...($('patchesFlyout')?.querySelectorAll('.exaltrow') ?? [])].map(r => ({
      level: r.dataset.level ?? null, change: r.dataset.change ?? null, text: r.querySelector('.exaltname > span')?.textContent ?? '',
      value: r.querySelector('.tickval')?.textContent ?? null, on: r.classList.contains('on'), warn: r.querySelector('.exaltmark.warn') !== null,
      button: r.querySelector('button')?.textContent ?? null }));
    const looks = {};
    for (const r of roots.values()) { const l = patchLook(r); if (l && r.visible) looks[l] = (looks[l] ?? 0) + 1; }
    return { on: patchesOn, served: patchesServed(), shown: !$('editPatches').hidden, actions: Boolean(actions), level: patchPicked,
             change: changePicked, area: areaPicked,
             rows, looks, outlined: layer.children.find(o => o.userData.patchTargets)?.userData.patchTargets ?? 0,
             targets: targetsNow?.targets.map(a => a.name) ?? [], areas: layer.children.some(o => o.userData.reworkArea),
             panel: els.panel.hidden ? null : { title: els.title.textContent, sub: els.sub.textContent, text: els.body.textContent,
                                                 chips: [...els.chips.children].map(c => c.textContent) },
             box: $('patchBox').hidden ? null : { level: $('patchBoxLevel').textContent, text: $('patchBoxText').textContent, show: !$('patchShow').hidden } };
  }

  return { areaNameOf, chooseArea, patchClick, patchesAside, patchesServed, patchesState, patchFill, patchKey, patchLook, patchPartsAt,
           pickArea, pickChange, pickLevel, setPatchesShown, syncPatchesRow };
}
