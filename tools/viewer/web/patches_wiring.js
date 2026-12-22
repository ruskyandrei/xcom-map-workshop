// The Patches view (Shift+P; the patch levels plan, Parts C and D): the Long War patch levels the header's mission
// streams into the map, what each brings and what its script changes, and the project's edits of them. It behaves as
// the Diagonal cover view does: a view of its own, its row in the Views list only while the header's mission streams a
// patch level, its list under its row as the EXALT view's. Here:
// - the view on and off (setPatchesShown, a level to pick with it: the piece panel's Show in the Patches view): the
//   other views step aside (and it steps aside for them: views.js lightButton), and a piece picked that is no part of
//   the picked level takes the view off (selection.js asks patchesAside);
// - its list (renderList): each Long War level of the header's mission's record with its tick (on or off for this map:
//   the project's `patches`, rule 5) and All on and All off in its head (Clear map's part for Long War's patch levels,
//   one home with its row; with the map's pieces or that part cleared every level is off and the ticks are dimmed
//   with the reason, rule 6), its parts counted and the changes its script makes, one sentence each with the number it
//   takes (patch_rules.js changeWords); the project's edits of the picked level, each with Reset; a script read as one
//   is one row, what could be read of it dimmed under it; the level's lights in one line that picks nothing (they light
//   nothing in the game: F-372, the plan's decision D10); the Firaxis levels and the landing intro named at its foot, a
//   mission level with a button to the Spawns or EXALT view (D3);
// - a level picked: the map's pieces dimmed (cutaway.js asks patchLook and patchFill for each root), the level's own
//   parts drawn bright whatever Hide patch helpers says, its hidden cover blocks and ladders in their colours, its
//   rework areas as dashed cubes (centre ± radius: the tiles the battle works out again as it starts; rework_draw.js,
//   as the Diagonal cover view draws them), as the project has them; a level off draws nothing of it, in any view
//   (cutaway.js); a click picks one of its parts (a piece through select, so the piece panel shows it with its Long
//   War patch section; an area here), nothing else; Ctrl and the wheel step through those under the cursor
//   (pick_step.js asks patchPartsAt);
// - its parts edited (Part D), each edit one undo step with its label, made in the variant's own copy of the level: a
//   piece or ladder of the picked level takes the pieces' gizmo while the view is on (app.js's gizmo asks
//   partEditable: moved and turned as any piece, in Snap's steps or freely), Delete takes it out (patchDelete) and
//   Reset puts it back; a rework area takes a view gizmo that moves it (view_gizmo.js, no turn) and one white handle on
//   a stem out of its top that sizes its reach in Snap's steps (continuously with Snap off), the panel's Reach field
//   beside it, Delete and Reset; the controls a part refuses (a copy, Mirror, Size, an area's turn) say so in one
//   sentence (patch_rules.js PATCH_HINTS), and the piece panel's Save as prefab and Mirror buttons are dimmed with it
//   on a part picked alone (refusedButtons), as the rail's Size is;
// - a change picked in the list: the pieces and actors it takes outlined in the accent colour (a removed or hidden one
//   drawn as a ghost), and the panel says it: its sentence, its author's comment, what each of its choosers finds,
//   how it chooses, the targets no rework area holds (rule 9) and its steps, folded;
// - the script and its changes switched (Part E), each one undo step with its label, cut out of the variant's own copy
//   of the level by the Build: each change's tick in its row, the script's tick on its head (a dash while some of its
//   changes are off; a script read as one has that tick alone, rule 4), On and Off in the picked change's panel, Delete
//   on a picked change; a change off is dimmed, outlines nothing and draws no ghost (what it would take stands in its
//   own look), and its panel says in one sentence what the game then does (patch_rules.js offWords); a change that goes
//   with a part or area the project deletes (rules 1 and 2), and every change of a script, level or map that is off,
//   shows off with the reason and its tick dimmed (patch_rules.js changeSwitch);
// - the panel (#patchPanel): the picked change's, the picked area's, or the level's summary with nothing picked (its
//   state, the changes that go with what the project deletes, rules 1 and 2, and the kept pieces no area reworks any
//   more, rule 3); the piece panel's Long War patch section for a picked part (patchBox): what it is, what a block
//   adds over the map's tiles (rule 8: patch_rules.js partAdds), the changes that name it, and outside the view the
//   button to it.
//
// createPatchesWiring takes what it needs of app.js as one argument object, when app.js makes it, after the views and
// the Diagonal cover view (whose switches it calls): the world, the camera, the camera's controls and the renderer, the
// pieces' ray, a box's edge under the pointer, a handle's drag along its line and the screen's projector, the pieces'
// gizmo (whose undo steps the edits are), the selection, the header's mission, the views' switches, the cleared mark's
// and the scene's follow-ups, the cutaway (made after it: called through) and the hints. Its own state is the layer it
// draws on, the area's gizmo and handle, a drag under way and what it worked out last; whether the view is on, the
// level, change and area picked and the project's edits of the levels are editor_state.js's.
import * as THREE from 'three';
import { onHub } from './edit_hub.js';
import { areaPicked, changePicked, clearedParts, data, diagonalOn, effectsOn, families, lightsOn, missionPickValue, patchAreas, patchesOn,
         patchPicked, projectPatches, roots, selected, setAreaPicked, setChangePicked, setClearedParts, setPatchAreas, setPatchesOnValue,
         setPatchPicked, setProjectPatches, snapMode, spawnsOn, volumesOn, zonesOn } from './editor_state.js';
import { actorsOf, addedActor, areaAs, areaKey, areaName, areaNeeded, changesNaming, changeSwitch, changeWords, chooserAreas, commonWords, joined,
         keptWords, kindsWords, levelOff, levelWords, needs, needWords, offWords, partAdds, partChip, partsAs, partsOf, partTitle, PATCH_HINTS, runsFor, runsWords,
         patchEditable, patchLevels, piecesIn, preferredLevel, reworkCubes, reworkedBox, stepWords, switchedPatches, targetsOf, whyWords, wordsOf } from './patch_rules.js';
import { labelTexture, reworkLines } from './rework_draw.js';
import { boxLines, scaleMarker } from './lights_view.js';
import { fullTiles } from './ladders.js';
import { BOX_EDGES, gameToView, HANDLE_PICK } from './handles.js';
import { isStream } from './piece_records.js';
import { exaltStreams } from './spawns_view.js';
import { ask } from './api.js';
import { TILE } from './constants.js';
import { clearedPartsOf, partCleared, partsAfter, patchesDropped } from './clear_parts.js';
import { AREA_RADIUS_MAX, tidyPatches } from './project.js';
import { stepped, stepsOf, stepWords as snapWords, typedStep } from './snap_steps.js';
import { createViewGizmo } from './view_gizmo.js';
import { plural, sentence, short, text } from './dom_words.js';

const SVG = 'http://www.w3.org/2000/svg';
// the parts' colours (the mock's): a hidden cover block, a ladder, a hidden floor or other hidden piece; the outline of
// what a change takes, a removed one's ghost, the picked area's outline
const BLOCK = 0xe7c594, LADDER = 0x9db4f0, HIDDEN = 0x9fd8a8, ACCENT = 0x82d5ce, GHOST = 0xe08a7a, PICKED = 0xffffff;
const AREA_LABEL_PX = 18;
// the words keys of the changes that take their targets out of the battle: drawn as ghosts
const GONE = new Set(['remove', 'hide', 'hide-pod-abductees', 'remove-narrative']);
// the reach handle's colours (a size handle's: cover_wiring.js) and the view's up
const HANDLE = 0xffffff, HANDLE_HOT = 0xffe27a, UP = new THREE.Vector3(0, 1, 0);
// a number for the words: whole where it is, else to two places
const fmt = v => String(Math.round(v * 100) / 100);

export function createPatchesWiring({ $, alongLine, boxEdgeAt, camera, clearedChanged, controls, cutaway, editedKey, flashHint, gizmo,
                                      headerMission, headerMissions, lightButton, pickAll, projector, rayAt, renderer, restingHint,
                                      sceneChanged, select, setDiagonalShown, setEffectsShown, setExaltShown, setLightsShown,
                                      setSpawnsShown, setVolumesShown, setZonesShown, showLandingLayer, sourceBounds, stopPickBox, world }) {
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
  const streamsNow = () => recordNow()?.streams ?? [];
  /** Whether the header's mission streams a Long War patch level (the row and its key are shown while it does). */
  const patchesServed = () => Boolean(data) && !data.preview && levelsNow().lwr.length > 0;
  const entryOf = name => data?.streams?.[name] ?? null;
  // Every Long War level off: the map's pieces or its patch levels' part cleared (rule 6); else a level the project
  // switches off (rule 5)
  const droppedNow = () => patchesDropped(clearedParts);
  const offNow = name => levelOff(name, projectPatches, droppedNow());
  const dropWords = () => (partCleared(clearedParts, 'pieces') ? 'The map\'s pieces are cleared (Clear map): every Long War level goes with them'
    : 'All off (Clear map, Long War\'s patch levels): every level is off · All on streams them again');
  /** Whether a piece (its source) is a part the pieces' gizmo takes now: a piece or ladder of the level picked, the view
   *  on and the level on (app.js's gizmo asks; every other test of a streamed piece stays shut). */
  const partEditable = o => patchEditable(o, { on: patchesOn, level: patchPicked, off: patchPicked ? offNow(patchPicked) : false });
  const partsCache = new Map();
  /** A level's parts as Long War made them (patch_rules.js partsOf). */
  const rawParts = (name = patchPicked) => {
    if (!name || !entryOf(name)) return { pieces: [], areas: [], lights: [] };
    if (!partsCache.has(name)) partsCache.set(name, partsOf(entryOf(name), data.meshes));
    return partsCache.get(name);
  };
  const rootsOf = p => (p.ids ?? []).map(id => roots.get(id)).filter(Boolean);
  // A root's box in game axes [x0, y0, z0, x1, y1, z1] (the view's basis is x, up, y), and where a root stands
  const gameBox = box => [box.min.x, box.min.z, box.min.y, box.max.x, box.max.z, box.max.y];
  const placeOf = r => { const e = r.matrix.elements; return [e[12], e[14], e[13]]; };
  // An area drag under way, the gizmo's move or the handle's reach ({ level, actor, edit }): drawn and counted as the
  // project would have it, before it is one
  let areaDrag = null, reachDrag = null;
  function areasNow() {
    const d = reachDrag ?? areaDrag;
    if (!d) return patchAreas;
    return new Map(patchAreas).set(areaKey(d.level, d.actor), d.edit);
  }
  /** A level's parts as the project has them: its pieces moved where they stand (`moved`), those it deletes in
   *  piecesGone, its areas placed, sized and deleted (patch_rules.js partsAs: areasGone). */
  function partsNow(name = patchPicked) {
    const raw = rawParts(name);
    if (!name || !entryOf(name)) return { ...raw, piecesGone: [], areasGone: [] };
    const pieces = [], piecesGone = [];
    for (const p of raw.pieces) {
      const rs = rootsOf(p);
      if (rs.some(r => r.userData.deleted)) { piecesGone.push({ ...p, gone: true }); continue; }
      if (!rs.some(r => r.userData.edit)) { pieces.push(p); continue; }
      const b = new THREE.Box3();
      for (const r of rs) b.union(sourceBounds(r));
      pieces.push({ ...p, moved: true, box: b.isEmpty() ? p.box : gameBox(b), location: placeOf(rs[0]) });
    }
    return { ...partsAs(raw, name, areasNow()), pieces, piecesGone };
  }
  const cubesNow = () => reworkCubes(data, streamsNow(), { areas: areasNow(), off: offNow });
  const cubesExported = () => reworkCubes(data, streamsNow());
  // The project's edits as the choosers see them (patch_rules.js actorsOf): the map's pieces it deletes, those it
  // moves (where they stand now), and its copies (by what they copy); a Long War level's parts and areas it moves,
  // sizes or deletes; the levels it switches off. Worked out again when the edits change.
  // (`level`: a level off whose changes are put in words as it makes them: its own actors counted with the rest)
  let actorsKey = null, actorsCache = [];
  function actorsNow(level = null) {
    const streams = streamsNow().filter(n => n === level || !(entryOf(n)?.kind === 'lwr' && offNow(n))), areas = areasNow();
    const key = `${editedKey()}#${streams.join(',')}#${JSON.stringify([...areas])}`;
    if (key === actorsKey) return actorsCache;
    const gone = new Set(), moved = new Map(), copies = new Map();
    for (const r of roots.values()) {
      const o = r.userData.source;
      if (!o || !(r.userData.edit || r.userData.deleted || o.added)) continue;
      if (isStream(o)) {
        const k = `${o.stream}|${o.actor}`;
        if (r.userData.deleted) gone.add(k);
        else if (!moved.has(k)) moved.set(k, { location: placeOf(r), box: gameBox(sourceBounds(r)) });
        continue;
      }
      const k = `map|${o.actor}`;
      if (o.added) {
        if (r.userData.deleted) continue;
        const box = gameBox(sourceBounds(r)), was = copies.get(o.actor);
        copies.set(o.actor, was ? { ...was, box: [0, 1, 2].map(i => Math.min(was.box[i], box[i])).concat([3, 4, 5].map(i => Math.max(was.box[i], box[i]))) }
          : addedActor(o, [r.position.x, r.position.z, r.position.y], box));
      } else if (r.userData.deleted) gone.add(k);
      else if (!moved.has(k)) moved.set(k, { location: [r.position.x, r.position.z, r.position.y], box: gameBox(sourceBounds(r)) });
    }
    for (const [k, edit] of areas) {
      if (edit.deleted) { gone.add(k); continue; }
      const at = k.indexOf('|'), area = rawParts(k.slice(0, at)).areas.find(a => a.actor === k.slice(at + 1)), now = area && areaAs(area, edit);
      if (now) moved.set(k, { location: now.centre, box: now.box ? [...now.box.min, ...now.box.max] : undefined });
    }
    actorsCache = actorsOf(data, streams, { gone, moved, added: [...copies.values()] });
    actorsKey = key;
    return actorsCache;
  }
  // The level's areas by their short names, with the brush box a volume chooser takes actors by, as the project has
  // them; one it deletes as Long War made it, so the change that chooses by it (off with it, rule 2) still says what it
  // did (patch_rules.js chooserAreas)
  const areasOf = name => chooserAreas(partsNow(name));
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
  // Rules 1 and 2: the changes of a level's script that go with what the project deletes, with the parts of the level
  // each also names that the project keeps (patch_rules.js needs)
  const namingOf = (rule, name) => {
    const p = partsNow(name);
    return rule(entryOf(name)?.script, new Set(p.piecesGone.map(x => x.name)), new Set(p.areasGone.map(a => a.name)), projectPatches?.[name],
                new Set(p.pieces.map(x => x.name)));
  };
  const needsOf = name => namingOf(needs, name);
  // Rule 1's other side: the changes that keep running for the parts kept, a part they name deleted (patch_rules.js runsFor)
  const runsOf = name => namingOf(runsFor, name);
  // Rule 1's cost: what a change cut with what it needs no longer does for the parts it also names that the project
  // keeps, one sentence (patch_rules.js keptWords), or null
  const keptOf = (name, need) => (need?.kept?.length ? keptWords(need, targetsOf(need.change, actorsNow(), optionsOf(name)), { parts: partsNow(name) }) : null);
  // The kept parts the changes `named` (needs' records) cut with what was just deleted also name, for its hint
  const keptAfter = (name, named) => [...new Set(needsOf(name).filter(n => named.some(m => m.change.id === n.change.id)).flatMap(n => n.kept))];
  // A Delete's hint about the `n` changes that go with what it deleted (`verb`: [one, several], 'acts on' or 'chooses
  // by'; `it`: what was deleted, 'it' or 'them'), with the kept parts they no longer run for (rule 1's cost) said in
  // the same few words, the hint being one line
  function goneHint(n, [one, several], it, kept) {
    const single = n === 1, verb = single ? one : several;
    return kept.length ? ` · ${single ? 'the change' : `${n} changes`} that ${verb} ${it} ${single ? 'goes' : 'go'} off too, and no longer ${single ? 'runs' : 'run'} for ${joined(kept)}`
      : ` · ${plural(n, 'change')} of its script that ${verb} ${it} ${single ? 'goes' : 'go'} off with ${it}`;
  }
  // Rule 3: the level's kept pieces no area reworks any more
  const lostOf = name => (offNow(name) ? [] : areaNeeded(partsNow(name).pieces, cubesExported(), cubesNow()));
  const lostWords = lost => `${joined(lost.map(p => p.name))}: ${lost.length === 1 ? 'its' : 'their'} cover will not count, `
    + `no area reworks ${lost.length === 1 ? 'its' : 'their'} tiles`;

  // ---------------------------------------------------------------- the view on and off
  // Only the view remembers each mission's level, for the lifetime of this map on the page.
  const levelByMission = new WeakMap();
  function setPatchesShown(on, level = null) {
    const mission = recordNow(), { lwr } = patchLevels(data, mission);
    on = Boolean(on && lwr.length);
    if (on) {
      const next = preferredLevel(lwr, level, levelByMission.get(mission), patchPicked);
      levelByMission.set(mission, next);
      if (next !== patchPicked) {
        setPatchPicked(next); setChangePicked(null); setAreaPicked(null);
        if (patchesOn && selected && !isPart(selected)) select(null);
      }
    }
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
      setChangePicked(null); setAreaPicked(null); targetsNow = null;
      $('dragHint').hidden = true; restingHint?.();
    }
    setPatchesOnValue(on);
    // (a part of the picked level stays picked into the view, the pieces' gizmo now taking it; anything else is let
    // go; out of the view the gizmo lets a part go)
    if (on && selected && !isPart(selected)) select(null);
    else if (selected && isStream(roots.get(selected)?.userData.source)) select(selected);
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
    if (areaPicked) { setAreaPicked(null); draw(); }
    hint();
  }
  function pickLevel(name) {
    if (!patchesOn || name !== patchPicked) { setPatchesShown(true, name); return; }
    if (changePicked || areaPicked) { setChangePicked(null); setAreaPicked(null); refresh(); }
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
  // { ids (the export records of what the picked change takes), gone, targets (outlined), off }: a change that is off
  // outlines nothing and draws no ghost, what it would take standing in its own look over the dimmed map (Part E)
  let targetsNow = null;
  // the edits the view last drew (the edit hub's run draws it again when they changed)
  let shownKey = null;
  const viewKey = () => `${editedKey()}#${JSON.stringify([...patchAreas])}#${JSON.stringify(projectPatches)}#${JSON.stringify(clearedParts)}`;
  function refresh() {
    shownKey = viewKey();
    const c = patchesOn && changePicked ? changeNow(changePicked.level, changePicked.id) : null;
    const off = c ? switchOf(changePicked.level, changePicked.id).off : false;
    targetsNow = c ? { ids: new Set(c.targets.flatMap(a => a.ids ?? [])), gone: c.gone && !off, targets: off ? [] : c.targets, off } : null;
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
      if (!kindsCache.has(patchPicked)) kindsCache.set(patchPicked, new Map(rawParts().pieces.map(p => [p.actor, p.kind])));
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
  // The picked area as the project has it (a drag under way with it), or null: the view on, its level picked and on
  function pickedAreaNow() {
    if (!patchesOn || !patchPicked || areaPicked?.level !== patchPicked || offNow(patchPicked)) return null;
    const a = rawParts().areas.find(x => x.actor === areaPicked.actor);
    return a ? areaAs(a, areasNow().get(areaKey(patchPicked, a.actor))) : null;
  }
  function draw() {
    clear();
    if (patchesOn && patchPicked && data && !offNow(patchPicked)) {
      const parts = partsNow(), dashed = [];
      for (const a of parts.areas) edgesOf(dashed, cubeOf(a));
      if (dashed.length) layer.add(reworkLines(dashed));
      const area = pickedAreaNow();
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
    areaGizmo.place();
  }

  // ---------------------------------------------------------------- picking in the view
  // What a click could pick under a screen point: the picked level's pieces along the ray, and its areas by an edge
  // within reach or by the ray passing through their cube; as pick_step.js's candidates ({ kind, id | actor, distance }).
  function patchPartsAt(x, y) {
    if (!patchesOn || !patchPicked || offNow(patchPicked)) return [];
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
  /** The view's keys (navigation.js asks first; `ctrl`: with Ctrl or Cmd): Escape puts a reach drag back, or lets the
   *  picked change or area go; Delete deletes the picked part or area; the copy and group keys, an area's turn and a
   *  change's move say why not (patch_rules.js PATCH_HINTS). */
  function patchKey(key, ctrl = false) {
    if (!patchesOn) return false;
    if (!ctrl && key === 'escape' && reachDrag) { endReachDrag(false); return true; }
    if (!ctrl && key === 'escape' && (changePicked || areaPicked)) { setChangePicked(null); setAreaPicked(null); refresh(); return true; }
    if (ctrl && ['c', 'x', 'v', 'd'].includes(key)) { flashHint(PATCH_HINTS.copy); return true; }
    if (ctrl && key === 'g') { flashHint(PATCH_HINTS.group); return true; }
    if (ctrl) return false;
    if (key === 'delete') return patchDelete();
    if (areaPicked && !selected && (key === '[' || key === ']')) { flashHint(PATCH_HINTS.turnArea); return true; }
    if (changePicked && !selected && !areaPicked && ['g', 'r', '[', ']'].includes(key)) { flashHint(PATCH_HINTS.change); return true; }
    return false;
  }
  /** Whether what is picked is a Long War level's part and nothing else the pieces' commands take: a part the pieces'
   *  gizmo holds in the view, or one picked out of it to look at (no selection takes it in there). Mirror and Save as
   *  prefab refuse it in one sentence (PATCH_HINTS), and their buttons are dimmed with it (refusedButtons). */
  function partAlone() {
    const o = roots.get(selected)?.userData.source;
    return Boolean(o && isStream(o) && entryOf(o.stream)?.kind === 'lwr') && gizmo.selection().every(r => isStream(r.userData.source));
  }
  /** Mirror (mirror.js asks first): a part or an area isn't mirrored, the hint says so; false for anything else. */
  function patchMirror() {
    if (!(patchesOn && areaPicked && !selected) && !partAlone()) return false;
    flashHint(PATCH_HINTS.mirror);
    return true;
  }
  // The piece panel's Save as prefab and its Place fold's Mirror buttons on a part picked alone: dimmed, each tip the
  // sentence its click and keys give, as the rail's Size is (navigation.js); their own tips back on anything else
  const REFUSED = [['selectionPrefab', PATCH_HINTS.copy], ['mirrorX', PATCH_HINTS.mirror], ['mirrorY', PATCH_HINTS.mirror],
                   ['mirrorZ', PATCH_HINTS.mirror]];
  const ownTitles = new Map(REFUSED.map(([id]) => [id, $(id)?.title ?? '']));
  function refusedButtons() {
    const alone = partAlone();
    for (const [id, words] of REFUSED) {
      const b = $(id);
      if (!b) continue;
      b.classList.toggle('dim', alone);
      b.title = alone ? words : ownTitles.get(id);
    }
  }
  function hint() {
    if (!patchesOn) return;
    const area = pickedAreaNow(), part = selected && isPart(selected);
    const s = changePicked ? switchOf(changePicked.level, changePicked.id) : null;
    const words = droppedNow() ? `${dropWords()} · Shift+P leaves the view`
      : s?.off ? `The picked ${changePicked.id === 'script' ? 'script' : 'change'} is off: the map stands as it does without it · ${s.can ? 'its tick or On switches it on again' : 'its panel says why'} · Esc lets it go`
      : changePicked ? `The outlined pieces are those the picked ${changePicked.id === 'script' ? 'script' : 'change'} acts on · Delete switches it off · Esc lets it go`
      : area ? `${sentence(area.label)} of ${patchPicked}: its arrows move it, its white handle sizes its reach (${snapWords(snapMode)}) · Delete takes it out of this map's copy · Esc lets it go`
      : part && gizmo.selection().length ? `A part of ${patchPicked}: the gizmo moves and turns it in this map's copy of the level · Delete takes it out · Shift+P leaves the view`
      : offNow(patchPicked) ? `${patchPicked} is off: this map streams none of it · its tick in the list streams it again · Shift+P leaves the view`
      : `Patches view: click a part of ${patchPicked} to see what it is · a change in its list outlines what it acts on · Shift+P leaves it`;
    $('dragHint').textContent = words; $('dragHint').hidden = false;
  }

  // ---------------------------------------------------------------- the edits (Part D): each one undo step
  /** Delete on what the view picks (the Delete key, the piece panel's Delete: delete_reset.js asks first, and the
   *  panel's own): the picked parts out of this map's copy of their level, or the picked area. False with neither. */
  function patchDelete() {
    if (!patchesOn || !patchPicked) return false;
    if (areaPicked && !selected) { deleteArea(); return true; }
    if (changePicked?.level === patchPicked && !selected) return deleteChange();
    const rs = gizmo.selection().filter(r => isStream(r.userData.source) && !r.userData.deleted);
    if (!rs.length) return false;
    const level = patchPicked, names = [...new Set(rs.map(r => short(r.userData.source.actor)))], before = gizmo.picks();
    gizmo.record({ label: 'Delete Long War part', size: rs.length,
      redo: () => { for (const r of rs) r.userData.deleted = true; gizmo.setSelection([]); sceneChanged(); refresh(); },
      undo: () => { for (const r of rs) r.userData.deleted = false; gizmo.setSelection(before.ids, before.active, before.loose); sceneChanged(); refresh(); } });
    const it = names.length === 1 ? 'it' : 'them', mine = n => n.parts.some(p => names.some(m => m.toLowerCase() === p.toLowerCase()));
    const named = needsOf(level).filter(mine), running = runsOf(level).filter(mine);
    flashHint(`Deleted ${joined(names)} from this map's copy of ${level} · Ctrl+Z brings ${it} back`
      + (named.length ? goneHint(named.length, ['acts on', 'act on'], it, keptAfter(level, named)) : '')
      + (running.length ? ` · ${running.length === 1 ? 'the change' : `${running.length} changes`} that ${running.length === 1 ? 'acts' : 'act'} on ${it} `
         + `${running.length === 1 ? 'keeps' : 'keep'} running for ${joined([...new Set(running.flatMap(n => n.kept))])}` : ''));
    return true;
  }
  // An area of `level` set to `next` ({ centre, radius }, { deleted: true }, or null: as Long War made it), as one
  // undo step of `kind` ('move', 'size', 'delete' or 'reset': its label); one back where the level has it is no edit.
  // False when nothing changes.
  function setArea(level, actor, next, kind) {
    const key = areaKey(level, actor), before = patchAreas.get(key) ?? null, area = rawParts(level).areas.find(a => a.actor === actor);
    if (!area) return false;
    if (next && !next.deleted && Math.abs(next.radius - area.radius) < 1e-6 && next.centre.every((v, k) => Math.abs(v - area.centre[k]) < 1e-6)) next = null;
    if (JSON.stringify(next) === JSON.stringify(before)) { draw(); panel(); return false; }
    const put = (v, pick) => {
      const m = new Map(patchAreas);
      if (v) m.set(key, v); else m.delete(key);
      setPatchAreas(m);
      if (patchesOn && patchPicked === level) setAreaPicked(pick && !selected ? { level, actor } : null);
      refresh();
    };
    const step = { redo: () => put(next, !next?.deleted), undo: () => put(before, true) };
    if (kind === 'move') gizmo.record({ label: 'Move rework area', ...step });
    else if (kind === 'size') gizmo.record({ label: 'Size rework area', ...step });
    else if (kind === 'delete') gizmo.record({ label: 'Delete rework area', ...step });
    else gizmo.record({ label: 'Reset rework area', ...step });
    return true;
  }
  function deleteArea() {
    const a = pickedAreaNow();
    if (!a) return;
    const level = patchPicked;
    setArea(level, a.actor, { deleted: true }, 'delete');
    const lost = lostOf(level), named = needsOf(level).filter(n => n.areas.includes(a.name));
    flashHint(`Deleted ${a.label} from this map's copy of ${level} · Ctrl+Z brings it back`
      + (lost.length ? ` · ${lostWords(lost)}` : '')
      + (named.length ? goneHint(named.length, ['chooses by', 'choose by'], 'it', [...new Set(named.flatMap(n => n.kept))]) : ''));
  }
  // A part of `level` put back as Long War placed it: brought back if deleted, moved home if moved; one undo step
  function resetPart(p) {
    const rs = rootsOf(p), deleted = rs.filter(r => r.userData.deleted), moved = rs.filter(r => r.userData.edit);
    if (!deleted.length && !moved.length) return;
    const before = moved.map(r => r.matrix.clone()), home = moved.map(r => gizmo.homeMatrix(r));
    gizmo.record({ label: 'Reset Long War part', size: rs.length,
      redo: () => { for (const r of deleted) r.userData.deleted = false; gizmo.applyMatrices(moved, home); sceneChanged(); refresh(); },
      undo: () => { for (const r of deleted) r.userData.deleted = true; gizmo.applyMatrices(moved, before); sceneChanged(); refresh(); } });
    flashHint(`${p.name} back where Long War placed it in ${p.level ?? patchPicked} · Ctrl+Z undoes`);
  }
  // The project's `patches` with `level` on or off (its script's switches kept)
  const patchesWith = (level, off) => tidyPatches(switchedPatches(projectPatches, level, 'level', off));
  // After a level is switched: a part or area of a level now off let go, and what the clear's mark draws drawn again
  // (the cutaway, the lights, the spawn points: the edit hub's cleared run)
  function levelSwitched() {
    const o = roots.get(selected)?.userData.source;
    if (o && isStream(o) && entryOf(o.stream)?.kind === 'lwr' && offNow(o.stream)) select(null);
    if (areaPicked && offNow(areaPicked.level)) setAreaPicked(null);
    clearedChanged(); refresh();
  }
  /** A level's tick: on or off for this map (rule 5), one undo step. */
  function switchLevel(level, off) {
    const before = projectPatches, next = patchesWith(level, off);
    const step = { redo: () => { setProjectPatches(next); levelSwitched(); }, undo: () => { setProjectPatches(before); levelSwitched(); } };
    if (off) gizmo.record({ label: 'Long War level off', ...step });
    else gizmo.record({ label: 'Long War level on', ...step });
    flashHint(off ? `${level} off: this map streams none of it, its parts, script and areas · the project's edits of it are kept for when it is on again · Ctrl+Z undoes`
      : `${level} on: this map streams it again, with the project's edits of it`);
  }
  /** All on and All off: Clear map's part for Long War's patch levels set or taken off (one home with its row), All
   *  on with every level's own switch on again; one undo step. */
  function allLevels(on) {
    const parts = clearedParts, patches = projectPatches;
    const nextParts = on ? clearedPartsOf({ cleared: Object.fromEntries(Object.entries(parts ?? {}).filter(([k]) => k !== 'patches')) })
      : partsAfter(parts, ['patches'], false);
    const nextPatches = on ? tidyPatches(Object.fromEntries(Object.entries(patches ?? {}).map(([k, r]) => { const { off, ...rest } = r; return [k, rest]; })))
      : patches;
    const step = { redo: () => { setClearedParts(nextParts); setProjectPatches(nextPatches); levelSwitched(); },
                   undo: () => { setClearedParts(parts); setProjectPatches(patches); levelSwitched(); } };
    if (on) gizmo.record({ label: 'All Long War levels on', ...step });
    else gizmo.record({ label: 'All Long War levels off', ...step });
    flashHint(on ? 'Every Long War level on: this map streams them again' : 'Every Long War level off: this map streams none of them (Clear map, Long War\'s patch levels) · Ctrl+Z undoes');
  }

  // ---------------------------------------------------------------- the script and its changes on and off (Part E)
  /** A change's switch as the project has it, or the script's as a whole (`id` 'script'): patch_rules.js changeSwitch,
   *  with Clear map's reason while every level is off and what the change goes with (rules 1 and 2). */
  function switchOf(level, id) {
    const need = id === 'script' || offNow(level) ? null : needsOf(level).find(x => x.change.id === id) ?? null;
    return changeSwitch(entryOf(level)?.script, id, projectPatches?.[level] ?? null, { cleared: droppedNow() ? dropWords() : null, need });
  }
  /** What the game does with a change off, one sentence ("Off: the metal fence pieces block sight as Firaxis built
   *  them."), or with the script off (`id` 'script'). */
  function offOf(level, id) {
    if (id === 'script') return offWords(null);
    const c = changeNow(level, id);
    return c ? offWords(c.change, c.results[0], { parts: partsNow(level) }) : 'Off: the map is left as it was here.';
  }
  /** A change's tick, its panel's On and Off, Delete on it picked, or the script's tick (`id` 'script'): on or off for
   *  this map, cut out of this map's copy of the level by the Build, one undo step. False where nothing changes. */
  function switchChange(level, id, off) {
    const s = switchOf(level, id);
    if (!s.can) { flashHint(s.why ?? 'It is switched with its script'); renderList(); panel(); return false; }
    if (s.off === off) { renderList(); panel(); return false; }
    const before = projectPatches, next = tidyPatches(switchedPatches(projectPatches, level, id, off));
    const step = { redo: () => { setProjectPatches(next); refresh(); }, undo: () => { setProjectPatches(before); refresh(); } };
    if (id === 'script' && off) gizmo.record({ label: 'Long War script off', ...step });
    else if (id === 'script') gizmo.record({ label: 'Long War script on', ...step });
    else if (off) gizmo.record({ label: 'Long War change off', ...step });
    else gizmo.record({ label: 'Long War change on', ...step });
    const on = id === 'script' ? `${level}'s script runs as the map loads` : (changeNow(level, id)?.words[0]?.sentence ?? 'it runs as the map loads');
    flashHint(off ? `${offOf(level, id)} · Ctrl+Z brings it back` : `On: ${on.charAt(0).toLowerCase()}${on.slice(1)} · Ctrl+Z undoes`);
    return true;
  }
  /** Delete on the picked change (or the picked script): switched off, as its tick does; said where it can't be. */
  function deleteChange() {
    const { level, id } = changePicked, s = switchOf(level, id);
    if (!s.can) flashHint(s.why ?? 'It is switched with its script');
    else if (s.off) flashHint(`${id === 'script' ? 'Its script' : 'This change'} is off already: its tick, or On in its panel, switches it on again`);
    else switchChange(level, id, true);
    return true;
  }

  // ---------------------------------------------------------------- an area's gizmo and its reach handle
  const areaGizmo = createViewGizmo({ camera, dom: renderer.domElement, world, orbit: controls, flashHint,
    at: () => { const a = reachDrag ? null : pickedAreaNow(); return a ? gameToView(a.centre) : null; },
    modes: ['translate'], leastSnap: null, what: 'a rework area', noTurn: PATCH_HINTS.turnArea, noCopy: PATCH_HINTS.copy,
    preview: change => {
      const a = pickedAreaNow();
      if (!a && !areaDrag) return;
      const from = areaDrag?.from ?? a;
      areaDrag = change?.move ? { level: patchPicked, actor: from.actor, from, edit: { centre: from.centre.map((v, k) => v + change.move[k]), radius: from.radius } } : null;
      draw(); panel();
    },
    commit: change => {
      const d = areaDrag;
      areaDrag = null;
      if (!d || !change?.move) { draw(); panel(); return; }
      setArea(d.level, d.actor, d.edit, 'move');
    },
    revert: () => { areaDrag = null; draw(); panel(); } });
  const handleLayer = new THREE.Group(); handleLayer.visible = false; world.add(handleLayer);
  const handleMaterial = new THREE.MeshBasicMaterial({ color: HANDLE, depthTest: false, transparent: true });
  const handle = new THREE.Mesh(new THREE.SphereGeometry(0.5, 16, 12), handleMaterial);
  handle.renderOrder = 9; handle.raycast = () => {};
  const stem = new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(6), 3)),
                                      new THREE.LineBasicMaterial({ color: HANDLE, transparent: true, opacity: 0.55, depthTest: false }));
  stem.renderOrder = 8; stem.raycast = () => {}; stem.frustumCulled = false;
  handleLayer.add(handle, stem);
  let reachHover = false;
  // Where the handle stands for an area: out of its top face's middle, a little more than the area's reach above its
  // centre (as a cover block's size handles stand: cover_wiring.js)
  function handlePoint(a) {
    const centre = gameToView(a.centre), d = camera.position.distanceTo(centre);
    return centre.clone().addScaledVector(UP, Math.max(a.radius + d * 0.035, d * 0.2));
  }
  /** The draw loop's: the handle on the picked area (none while a gizmo drags), lit under the pointer or dragged. */
  function updatePatchHandle() {
    const a = pickedAreaNow();
    handleLayer.visible = Boolean(a) && !areaGizmo.dragging && !gizmo.controls.dragging;
    if (!handleLayer.visible) { if (reachHover) hoverReach(false); return; }
    const top = gameToView([a.centre[0], a.centre[1], a.centre[2] + a.radius]);
    handle.position.copy(handlePoint(a));
    handleMaterial.color.setHex(reachDrag || reachHover ? HANDLE_HOT : HANDLE);
    scaleMarker(handle, camera, handle.position);
    const p = stem.geometry.attributes.position;
    p.setXYZ(0, top.x, top.y, top.z); p.setXYZ(1, handle.position.x, handle.position.y, handle.position.z); p.needsUpdate = true;
  }
  // The handle's place on the screen, or null where it isn't shown
  const handleScreen = () => (handleLayer.visible ? projector()(handle.position) : null);
  const reachNear = (x, y) => { const s = handleScreen(); return Boolean(s) && Math.hypot(s[0] - x, s[1] - y) <= HANDLE_PICK + 2; };
  function hoverReach(on) {
    if (on === reachHover) return;
    reachHover = on;
    renderer.domElement.style.cursor = on ? 'grab' : '';
    renderer.domElement.title = on ? `Reach: drag to size the area (${snapWords(snapMode)}, as the snap setting)` : '';
  }
  function reachHint(d) {
    $('dragHint').textContent = `Reach ${fmt(d.from.radius)} → ${fmt(d.edit.radius)} units (${plural(Math.round(2 * d.edit.radius / TILE), 'tile')} across) · ${snapWords(snapMode)} · Esc puts it back`;
    $('dragHint').hidden = false;
  }
  function endReachDrag(keep) {
    const d = reachDrag;
    if (!d) return false;
    reachDrag = null;
    try { renderer.domElement.releasePointerCapture(d.pointerId); } catch { /* already released */ }
    renderer.domElement.style.cursor = '';
    if (keep && Math.abs(d.edit.radius - d.from.radius) > 1e-9) setArea(d.level, d.actor, d.edit, 'size');
    else { draw(); panel(); }
    hint();
    return true;
  }
  // The handle takes a press on it ahead of the gizmos, the camera and picking (a capture listener on the canvas, made
  // before app.js's own); its drag sizes the reach along the vertical through the centre, in the Snap setting's steps
  // across, and keeps it from 1 unit to the most a project holds
  renderer.domElement.addEventListener('pointerdown', e => {
    if (e.button !== 0 || reachDrag || !handleLayer.visible || areaGizmo.busy() || !reachNear(e.clientX, e.clientY)) return;
    const a = pickedAreaNow(), from = a && alongLine(e.clientX, e.clientY, gameToView(a.centre), UP);
    if (from == null) return;
    reachDrag = { level: patchPicked, actor: a.actor, from: a, at: from, pointerId: e.pointerId, edit: { centre: [...a.centre], radius: a.radius } };
    renderer.domElement.setPointerCapture(e.pointerId);
    renderer.domElement.style.cursor = 'grabbing';
    reachHint(reachDrag);
    e.stopImmediatePropagation(); e.preventDefault();
  }, { capture: true });
  renderer.domElement.addEventListener('pointermove', e => {
    const d = reachDrag;
    if (!d) {
      if (handleLayer.visible && e.buttons === 0 && !areaGizmo.busy()) hoverReach(reachNear(e.clientX, e.clientY));
      return;
    }
    e.stopImmediatePropagation();
    if (e.pointerId !== d.pointerId) return;
    const t = alongLine(e.clientX, e.clientY, gameToView(d.from.centre), UP);
    if (t == null) return;
    const radius = Math.min(AREA_RADIUS_MAX, Math.max(1, d.from.radius + stepped(t - d.at, stepsOf(snapMode).across)));
    if (radius === d.edit.radius) return;
    d.edit = { centre: [...d.from.centre], radius };
    draw(); panel(); reachHint(d);
  }, { capture: true });
  renderer.domElement.addEventListener('pointerup', e => {
    if (!reachDrag || e.pointerId !== reachDrag.pointerId) return;
    e.stopImmediatePropagation(); endReachDrag(true);
  }, { capture: true });
  renderer.domElement.addEventListener('pointercancel', () => endReachDrag(false));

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
    text(r, 'span', '', 'exaltmark');          // (a level's tick; a change's goes there in Part E)
    const n = text(r, 'span', '', 'exaltname');
    text(n, 'span', name);
    if (value !== null) text(r, 'span', value, 'tickval');
    return { r, n };
  }
  // A level's tick in its row's first place: on or off for this map; dimmed with the reason while a clear takes them all
  function tick(r, level, off) {
    const mark = r.querySelector('.exaltmark'), box = document.createElement('input'), why = droppedNow() ? dropWords() : null;
    box.type = 'checkbox'; box.className = 'patchtick'; box.checked = !off; box.disabled = Boolean(why);
    box.setAttribute('aria-label', `${level} streamed in this map`);
    mark.title = box.title = why ?? (off ? `Off: this map streams none of ${level}. Tick it to stream it again, with the project's edits of it`
      : `On: this map streams ${level}. Untick it to stream none of it here (its parts, script and areas go; the project's edits of it are kept)`);
    box.onclick = e => e.stopPropagation();
    box.onchange = () => switchLevel(level, !box.checked);
    mark.append(box);
  }
  // A change's tick in its row's first place, or the script's (`id` 'script'; Part E): on or off for this map, dimmed
  // with the reason where its script, its level, a clear or what it needs holds it (patch_rules.js changeSwitch)
  function changeTick(r, level, id, s) {
    const mark = r.querySelector('.exaltmark'), box = document.createElement('input');
    box.type = 'checkbox'; box.className = 'patchtick'; box.checked = !s.off; box.disabled = !s.can;
    box.setAttribute('aria-label', id === 'script' ? `${level}'s script runs in this map` : 'This change runs in this map');
    mark.title = box.title = s.why ?? (s.off ? `Off: this map's copy of ${level} runs without ${id === 'script' ? 'its script' : 'it'}. Tick it to run ${id === 'script' ? 'the script' : 'it'} again`
      : id === 'script' ? `On: its script runs as the map loads. Untick it to switch the whole script off in this map's copy of ${level}`
        : `On: it runs as the map loads. Untick it (or Delete on it picked) to cut it out of this map's copy of ${level}`);
    box.onclick = e => e.stopPropagation();
    box.onchange = () => switchChange(level, id, !box.checked);
    mark.append(box);
    return box;
  }
  // The level's line in the list: its parts and changes counted, "2 of 3 changes" with some off, "script off"
  function levelLine(l, words) {
    const s = l.entry?.script, own = projectPatches?.[l.name];
    if (!s) return words.line;
    if (own?.script === false) return `${plural(words.total, 'part')} · script off`;
    const n = s.whole ? 0 : s.changes?.length ?? 0, off = n ? s.changes.filter(c => switchOf(l.name, c.id).off).length : 0;
    return off ? `${plural(words.total, 'part')} · ${n - off} of ${plural(n, 'change')}` : words.line;
  }
  function renderList() {
    const box = $('patchesFlyout');
    if (!box) return;
    box.closest('.viewrows')?.classList.toggle('wide', patchesOn);
    box.replaceChildren();
    if (!patchesOn) return;
    const { lwr, firaxis } = levelsNow(), dropped = droppedNow(), anyOff = partCleared(clearedParts, 'patches') || lwr.some(l => projectPatches?.[l.name]?.off);
    const head = text(box, 'div', '', 'exalthead');
    text(head, 'span', `Long War · ${plural(lwr.length, 'level')}`);
    const allOn = text(head, 'button', 'All on'), allOff = text(head, 'button', 'All off');
    allOn.type = allOff.type = 'button'; allOn.dataset.all = 'on'; allOff.dataset.all = 'off';
    allOn.disabled = partCleared(clearedParts, 'pieces') || !anyOff;
    allOn.title = partCleared(clearedParts, 'pieces') ? dropWords() : anyOff ? 'Every Long War level streamed in this map again (Clear map, Long War\'s patch levels, taken off)' : 'Every level is on';
    allOff.disabled = dropped;
    allOff.title = dropped ? 'Every level is off' : 'This map streams none of Long War\'s levels: Clear map, Long War\'s patch levels (the project\'s edits of them are kept)';
    allOn.onclick = () => allLevels(true); allOff.onclick = () => allLevels(false);
    text(head, 'span', missionLabel(), 'exaltcount').title = 'The mission the header shows: the levels its record streams into the map';
    const list = text(box, 'div', '', 'exaltlist patchlist');
    list.setAttribute('role', 'list');
    for (const l of lwr) {
      const parts = rawParts(l.name), words = levelWords(l.entry, parts), on = l.name === patchPicked, off = offNow(l.name);
      const { r, n } = row(list, `pick patchlevel${on && !changePicked ? ' on' : ''}${off ? ' patchdim' : ''}`, l.name, off ? 'off' : levelLine(l, words),
                           `${words.script}${l.missions > 1 ? ` Streamed by ${l.missions} of the map's missions.` : ''}`);
      r.dataset.level = l.name;
      tick(r, l.name, off);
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
  // The project's edits of a level, as the list and the test hooks read them: [{ part (a piece's or an area's record),
  // area (true for an area), words ('moved', 'deleted', 'sized', 'moved and sized') }]
  function editsOf(name) {
    const now = partsNow(name), raw = rawParts(name), out = [];
    for (const p of now.pieces) if (p.moved) out.push({ part: p, words: 'moved' });
    for (const p of now.piecesGone) out.push({ part: p, words: 'deleted' });
    for (const a of raw.areas) {
      const edit = patchAreas.get(areaKey(name, a.actor));
      if (!edit) continue;
      const moved = !edit.deleted && edit.centre.some((v, k) => Math.abs(v - a.centre[k]) > 1e-6), sized = !edit.deleted && Math.abs(edit.radius - a.radius) > 1e-6;
      out.push({ part: a, area: true, words: edit.deleted ? 'deleted' : moved && sized ? 'moved and sized' : moved ? 'moved' : 'sized' });
    }
    return out;
  }
  // The picked level's rows: its parts counted, its lights in a line of their own, the project's edits of it, its
  // script's changes
  function levelRows(list, l, parts, words) {
    for (const [what, count] of words.counts) row(list, 'patchsub patchpart', what, String(count));
    if (words.lights) {
      row(list, 'patchsub patchpart patchdim', sentence(words.lights), null,
          'Its lights are made in the level but light nothing in the game: the battle draws the map\'s own baked light (F-372). The view draws no marker for them');
    }
    const edits = editsOf(l.name);
    if (edits.length) {
      row(list, 'patchsub patchpart', 'The project\'s edits', String(edits.length), 'Made in this map\'s own copy of the level: the game\'s file and the other maps that stream it are not changed');
      for (const e of edits) {
        const gone = e.words === 'deleted', { r } = row(list, `patchsub patchedit${gone ? ' patchdim' : ' pick'}`, `${partTitle(e.part)} · ${e.part.name}`, e.words);
        r.dataset.edit = e.part.name;
        if (!gone) r.onclick = () => (e.area ? pickArea(e.part.actor) : select(rootsOf(e.part)[0]?.userData.source.id ?? null));
        const b = text(r, 'button', 'Reset');
        b.type = 'button'; b.title = 'Back as Long War made it: where it was, its reach as it was';
        b.onclick = ev => { ev.stopPropagation(); if (e.area) setArea(l.name, e.part.actor, null, 'reset'); else resetPart(e.part); };
      }
    }
    const script = l.entry?.script;
    if (!script) return;
    const live = changePicked?.level === l.name ? changePicked.id : null, off = offNow(l.name);
    // the script's own row and tick (Part E): a script read as one is its one row (rule 4); else the head of its changes,
    // whose tick switches the whole script and shows a dash while some of its changes are off
    const whole = switchOf(l.name, 'script');
    if (script.whole || script.changes?.length) {
      const { r, n } = row(list, `patchsub pick${script.whole ? '' : ' patchpart'}${whole.off ? ' patchdim' : ''}${live === 'script' ? ' on' : ''}`,
                           script.whole ? 'Its script' : 'What its script does', script.whole ? (whole.off ? 'off' : '') : null,
                           script.whole ? `Read as one change: ${whyWords(script.why)}` : 'The script as a whole: its tick switches all of it off or on');
      if (script.whole) text(n, 'span', `read as one: ${whyWords(script.why)}`, 'exaltwhen');
      r.dataset.change = 'script';
      r.onclick = () => pickChange('script');
      const box = changeTick(r, l.name, 'script', whole);
      box.indeterminate = !whole.off && !script.whole && script.changes.some(c => switchOf(l.name, c.id).off);
    }
    const options = optionsOf(l.name), cubes = cubesNow(), actors = actorsNow(off ? l.name : null);
    for (const c of script.changes ?? []) {
      const result = targetsOf(c, actors, options), w = changeWords(c, result, { parts, cubes }), s = switchOf(l.name, c.id);
      const dim = script.whole || off || s.off;
      const runs = s.off ? null : runsOf(l.name).find(x => x.change.id === c.id);
      const { r, n } = row(list, `patchsub pick${dim ? ' patchdim' : ''}${live === c.id ? ' on' : ''}`, w.sentence, w.countWords,
                           [w.comment ? `"${w.comment}"` : '', s.off ? s.why ?? offOf(l.name, c.id) : w.outside ?? '',
                            runs ? runsWords(runs) : ''].filter(Boolean).join('\n'));
      r.dataset.change = c.id;
      if (!script.whole) changeTick(r, l.name, c.id, s);
      // (rule 9's line on a change that is on: some of its targets lie in no rework area; rule 1's cost on a change cut
      // with what it needs: the parts it also names that the project keeps, which it no longer runs for either)
      const kept = s.by === 'needs' ? keptOf(l.name, needsOf(l.name).find(x => x.change.id === c.id)) : null;
      const warn = kept ?? (w.outside && !s.off ? w.outside : null);
      if (warn) {
        const value = r.querySelector('.tickval');
        value.classList.add('warn'); value.title = warn;
        if (!kept && w.unreworked.length) value.textContent = `${w.unreworked.length} of ${w.countWords} outside`;
        value.prepend(icon('i-warn'));
      }
      if (w.comment) text(n, 'span', `"${w.comment}"`, 'exaltwhen');
      r.onclick = () => pickChange(c.id);
    }
  }

  // ---------------------------------------------------------------- the panel
  const els = { panel: $('patchPanel'), title: $('patchTitle'), sub: $('patchSub'), chips: $('patchChips'), body: $('patchBody'),
                reachRow: $('patchReachRow'), reach: $('patchReach'), editRow: $('patchEditRow'), del: $('patchDelete'), reset: $('patchReset'),
                switchRow: $('patchSwitchRow'), on: $('patchOn'), off: $('patchOff'), switchNote: $('patchSwitchNote') };
  function chip(words, cls = 'chip', title = '') { const c = text(els.chips, 'span', words, cls); if (title) c.title = title; return c; }
  function terms(parent, pairs) {
    const dl = text(parent, 'dl', '');
    for (const [t, d] of pairs) { text(dl, 'dt', t); text(dl, 'dd', d); }
    return dl;
  }
  function warning(parent, words) {
    const warn = text(parent, 'div', '', 'flagsask diagrework');
    warn.setAttribute('role', 'note');
    warn.append(icon('i-warn'));
    text(warn, 'span', words);
  }
  function panel() {
    els.panel.hidden = !patchesOn || !patchPicked || Boolean(selected && roots.get(selected));
    if (els.panel.hidden) return;
    els.chips.replaceChildren(); els.body.replaceChildren();
    els.reachRow.hidden = els.editRow.hidden = els.switchRow.hidden = true;
    const area = pickedAreaNow();
    if (changePicked?.level === patchPicked) changePanel(changeNow(patchPicked, changePicked.id));
    else if (area) areaPanel(area);
    else levelPanel();
  }
  function levelPanel() {
    const l = levelsNow().lwr.find(x => x.name === patchPicked), parts = rawParts(), words = levelWords(l?.entry, parts), off = offNow(patchPicked);
    els.title.textContent = patchPicked;
    els.sub.textContent = `A Long War patch level · streamed by ${l?.missions > 1 ? `${l.missions} of the map's missions` : 'this mission'}`;
    chip('Long War');
    if (off) chip('Off', 'chip warn', droppedNow() ? dropWords() : 'Its tick in the list streams it again');
    if (off) text(els.body, 'div', droppedNow() ? `${dropWords()}.` : 'Off: this map streams none of it, its parts, script and areas. The project\'s edits of it are kept for when it is on again.');
    terms(els.body, words.counts.map(([t, n]) => [t, String(n)]));
    text(els.body, 'div', words.script);
    if (words.lights) text(els.body, 'div', `${sentence(words.lights)}.`, 'lightnote');
    if (off) return;
    const lost = lostOf(patchPicked);
    if (lost.length) warning(els.body, `${sentence(lostWords(lost))}.`);
    const own = projectPatches?.[patchPicked];
    if (own?.script === false) text(els.body, 'div', offWords(null), 'lightnote');
    else if (own?.skip?.length) text(els.body, 'div', `${plural(own.skip.length, 'change')} of its script ${own.skip.length === 1 ? 'is' : 'are'} off in this map.`, 'lightnote');
    for (const need of needsOf(patchPicked)) {
      text(els.body, 'div', `${needWords(need, { kept: true }).replace(/^Off with what it needs/, 'A change of its script is off with what it needs')}.`, 'lightnote');
    }
    for (const run of runsOf(patchPicked)) text(els.body, 'div', runsWords(run, { level: true }), 'lightnote');
    text(els.body, 'div', 'Click one of its parts in the view, or a change in its list (in the Views list).', 'lightnote');
  }
  function areaPanel(area) {
    const parts = partsNow(), held = piecesIn(area, parts).filter(p => p.kind !== 'area'), raw = rawParts().areas.find(a => a.actor === area.actor);
    els.title.textContent = sentence(`rework ${area.label}`);
    els.sub.textContent = `${patchPicked} · ${short(area.actor)}`;
    chip('Long War'); chip(`${plural(Math.round((2 * area.radius) / TILE), 'tile')} across`, 'chip', 'Centre ± its reach on every axis: the cube the battle reads');
    if (area.edited) chip('Edited', 'chip', 'Placed and sized in this map\'s own copy of the level');
    text(els.body, 'div', 'As the battle starts, the game works out the tiles in this cube again from what stands there then: a piece a script re-flags counts here, and a hidden cover block here gives its cover.');
    if (area.edited && raw) text(els.body, 'div', `Long War placed it at ${raw.centre.map(v => Math.round(v)).join(', ')}, reach ${fmt(raw.radius)}: this map's copy has it at ${area.centre.map(v => Math.round(v)).join(', ')}, reach ${fmt(area.radius)}.`, 'lightnote');
    if (held.length) text(els.body, 'div', `It holds ${plural(held.length, 'part')} of the level: ${kindsWords(held)}.`);
    const naming = changesNaming(entryOf(patchPicked)?.script, short(area.actor));
    if (naming.length) {
      text(els.body, 'div', 'Its script chooses by it:', 'lightnote');
      const options = optionsOf(patchPicked);
      const ol = text(els.body, 'ol', '');
      for (const c of naming) text(ol, 'li', changeWords(c, targetsOf(c, actorsNow(), options), { parts, cubes: cubesNow() }).sentence);
    }
    const lost = lostOf(patchPicked);
    if (lost.length) warning(els.body, `${sentence(lostWords(lost))}.`);
    els.reachRow.hidden = els.editRow.hidden = false;
    if (document.activeElement !== els.reach) els.reach.value = fmt(area.radius);
    els.reset.disabled = !area.edited;
  }
  // The picked change's or script's On and Off (Part E): the one sentence of what the game then does, or why it is held
  function switchPanel(id) {
    const s = switchOf(patchPicked, id);
    els.switchRow.hidden = false;
    els.on.classList.toggle('on', !s.off); els.off.classList.toggle('on', s.off);
    els.on.disabled = els.off.disabled = !s.can;
    els.on.title = s.can ? (id === 'script' ? 'Its script runs as the map loads' : 'It runs as the map loads') : s.why;
    els.off.title = s.can ? `Cut out of this map's copy of ${patchPicked} by the Build (Delete): the game's file and the other maps are not changed` : s.why;
    const why = s.why ? (s.why.endsWith('.') ? s.why : `${s.why}.`) : '';
    // (a change cut with what it needs: the parts it also names that the project keeps, rule 1's cost)
    const kept = s.by === 'needs' ? keptOf(patchPicked, needsOf(patchPicked).find(x => x.change.id === id)) : null;
    // (a change that keeps running for the parts kept, a part it names deleted: rule 1 as played, EXP-141)
    const runs = !s.off && id !== 'script' ? runsOf(patchPicked).find(x => x.change.id === id) : null;
    els.switchNote.textContent = s.by === 'skip' || (id === 'script' && s.by === 'script') ? offOf(patchPicked, id) : kept ? `${why} ${kept}`
      : runs ? runsWords(runs) : why;
    els.switchNote.hidden = !els.switchNote.textContent;
    if (s.off) chip('Off', 'chip warn', els.switchNote.textContent);
  }
  function changePanel(c) {
    if (!c) { levelPanel(); return; }
    const script = c.script, whole = !c.change;
    els.title.textContent = whole ? `${patchPicked}'s script` : `A change of ${patchPicked}'s script`;
    els.sub.textContent = script.whole ? `Read as one: ${whyWords(script.why)}` : 'Runs as the map loads';
    chip('Long War');
    if (whole) {
      text(els.body, 'div', script.whole ? `What could be read of it: ${plural(c.words.length, 'change')}, each in its list.`
        : `It makes ${plural(c.words.length, 'change')} as the map loads, each in its list.`);
      const ol = text(els.body, 'ol', '');
      for (const w of c.words) text(ol, 'li', w.sentence);
      if (!switchOf(patchPicked, 'script').off) {
        text(els.body, 'div', `${plural(c.targets.length, 'actor')} of what the editor shows ${c.targets.length === 1 ? 'is' : 'are'} outlined.`, 'lightnote');
      }
      switchPanel('script');
      return;
    }
    const w = c.words[0];
    text(els.body, 'div', w.sentence, 'patchsentence');
    if (w.outside && !switchOf(patchPicked, c.change.id).off) {
      const total = c.targets.length, outside = w.unreworked.length;
      if (total && outside <= total) {
        const bar = text(els.body, 'div', '', 'ui-track patch-split');
        text(bar, 'span', '').style.width = 100 * (total - outside) / total + '%';
        const key = text(els.body, 'div', '', 'patch-key');
        text(key, 'span', `${total - outside} inside rework areas`);
        text(key, 'span', `${outside} outside`);
      }
    }
    if (w.comment) text(els.body, 'div', `"${w.comment}"`, 'patchquote').title = 'Its author\'s comment, in the script';
    if (w.touches.length) {
      text(els.body, 'div', 'What it looks for', 'lightnote');
      terms(els.body, w.touches.map(t => [t.words, t.count === null ? '' : String(t.count)]));
    }
    if (w.how) text(els.body, 'div', w.how, 'lightnote');
    if (w.none) text(els.body, 'div', w.none, 'lightnote');
    const s = switchOf(patchPicked, c.change.id);
    if (w.outside && !s.off) warning(els.body, w.outside);
    if (!script.whole) switchPanel(c.change.id);
    else text(els.body, 'div', s.why, 'lightnote');
    const steps = stepWords(c.change, actions);
    if (steps.length) {
      const fold = text(els.body, 'details', '', 'fold');
      const sum = text(fold, 'summary', '', 'posehead');
      text(sum, 'span', 'Script steps', 'headname'); text(sum, 'span', String(steps.length), 'foldval');
      const ol = text(fold, 'ol', '');
      for (const s of steps) text(ol, 'li', s.words ? `${s.title}: ${s.words}` : s.title).title = s.op;
    }
  }
  // The picked area's Reach, typed: in the Snap setting's steps from the reach it has, as a drag is; Delete and Reset
  els.reach.onchange = () => {
    const a = pickedAreaNow(), typed = Number(els.reach.value);
    if (!a || !Number.isFinite(typed)) { panel(); return; }
    const radius = Math.min(AREA_RADIUS_MAX, Math.max(1, typedStep(typed, a.radius, snapMode, 'across')));
    if (!setArea(patchPicked, a.actor, { centre: [...a.centre], radius }, 'size')) panel();
  };
  els.del.onclick = () => deleteArea();
  els.reset.onclick = () => { const a = pickedAreaNow(); if (a) setArea(patchPicked, a.actor, null, 'reset'); };
  // the picked change's (or script's) On and Off, as its tick
  els.on.onclick = () => { if (changePicked) switchChange(changePicked.level, changePicked.id, false); };
  els.off.onclick = () => { if (changePicked) switchChange(changePicked.level, changePicked.id, true); };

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
      if (part.moved) text(body, 'div', 'Moved: its tiles are worked out again where it stands.', 'lightnote');
    }
    const named = changesNaming(entryOf(o.stream)?.script, short(o.actor));
    if (named.length) {
      const options = optionsOf(o.stream);
      for (const c of named) {
        const w = changeWords(c, targetsOf(c, actorsNow(), options), { parts: partsNow(o.stream), cubes: cubesNow() });
        const off = switchOf(o.stream, c.id).off;
        text(body, 'div', `Its script${off ? ', off here' : ''}: ${w.sentence.charAt(0).toLowerCase()}${w.sentence.slice(1)}.`, 'lightnote');
      }
    }
    // (the standing explanation is the section's how-to note, behind its info button: the panel keeps what the part is,
    // its edit and its script)
    $('patchBoxHow').textContent = partEditable(o)
      ? `Moved, turned and deleted in this map's own copy of ${o.stream}: the game's file and the other maps that stream it are not changed. Ctrl+Z undoes.`
      : `A part of Long War's ${o.stream}, which the mission streams in: the Patches view (Shift+P) edits it in this map's own copy of the level.`;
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
  /** Show the row only for missions with patches. Restore the mission's own choice even after a shared level. */
  function syncPatchesRow() {
    const served = patchesServed();
    $('editPatches').hidden = !served;
    if (!served && patchesOn) { setPatchesShown(false); return; }
    lightButton();
    if (patchesOn) setPatchesShown(true);
  }
  $('editPatches').onclick = () => data && setPatchesShown(!patchesOn);
  // After an edit (a piece moved, copied or deleted changes what a change takes; an undo of the view's own edits) and
  // a change of the header's mission
  onHub('edit', 'patches', () => {
    if (!data) return;
    refusedButtons();
    $('editPatches').hidden = !patchesServed();
    if (!asked && !$('editPatches').hidden) askActions();
    // (only when the edits changed: the cutaway's select runs this again)
    if (patchesOn && viewKey() !== shownKey) refresh();
  });
  onHub('mission', 'patches', () => {
    if (!data) return;
    partsCache.clear(); kindsCache.clear();
    if (patchesServed()) askActions();
    syncPatchesRow();
  });
  onHub('select-sections', 'patches', root => { patchBox(root); refusedButtons(); panel(); hint(); });

  // (for the test hooks: the view as it is now)
  function patchesState() {
    const rows = [...($('patchesFlyout')?.querySelectorAll('.exaltrow') ?? [])].map(r => ({
      level: r.dataset.level ?? null, change: r.dataset.change ?? null, edit: r.dataset.edit ?? null,
      text: r.querySelector('.exaltname > span')?.textContent ?? '',
      value: r.querySelector('.tickval')?.textContent ?? null, on: r.classList.contains('on'), warn: r.querySelector('.exaltmark.warn, .tickval.warn') !== null,
      dim: r.classList.contains('patchdim'),
      tick: r.querySelector('.patchtick') ? { checked: r.querySelector('.patchtick').checked, disabled: r.querySelector('.patchtick').disabled,
                                              mixed: r.querySelector('.patchtick').indeterminate, title: r.querySelector('.patchtick').title } : null,
      button: r.querySelector('button')?.textContent ?? null }));
    const looks = {};
    for (const r of roots.values()) { const l = patchLook(r); if (l && r.visible) looks[l] = (looks[l] ?? 0) + 1; }
    const all = [...($('patchesFlyout')?.querySelectorAll('.exalthead button') ?? [])].map(b => ({ text: b.textContent, disabled: b.disabled }));
    const area = pickedAreaNow(), s = handleScreen();
    return { on: patchesOn, served: patchesServed(), shown: !$('editPatches').hidden, actions: Boolean(actions), level: patchPicked,
             change: changePicked, area: areaPicked,
             rows, all, looks, outlined: layer.children.find(o => o.userData.patchTargets)?.userData.patchTargets ?? 0,
             targets: targetsNow?.targets.map(a => a.name) ?? [], areas: layer.children.some(o => o.userData.reworkArea),
             off: levelsNow().lwr.filter(l => offNow(l.name)).map(l => l.name), patches: projectPatches, areaEdits: Object.fromEntries(patchAreas),
             picked: area ? { actor: area.actor, centre: area.centre, radius: area.radius, edited: Boolean(area.edited) } : null,
             handle: s ? [s[0], s[1]] : null, areaGizmo: { enabled: areaGizmo.enabled, shown: areaGizmo.helper.visible, dragging: areaGizmo.dragging, axis: areaGizmo.controls.axis },
             editable: selected ? partEditable(roots.get(selected)?.userData.source) : false,
             refused: Object.fromEntries(REFUSED.map(([id]) => [id, { dim: $(id).classList.contains('dim'), title: $(id).title }])),
             panel: els.panel.hidden ? null : { title: els.title.textContent, sub: els.sub.textContent, text: els.body.textContent,
                                                 chips: [...els.chips.children].map(c => c.textContent),
                                                 reach: els.reachRow.hidden ? null : els.reach.value, reset: els.editRow.hidden ? null : !els.reset.disabled,
                                                 switch: els.switchRow.hidden ? null : { off: els.off.classList.contains('on'), can: !els.off.disabled,
                                                                                         note: els.switchNote.hidden ? '' : els.switchNote.textContent } },
             box: $('patchBox').hidden ? null : { level: $('patchBoxLevel').textContent, text: $('patchBoxText').textContent, show: !$('patchShow').hidden } };
  }

  return { areaNameOf, chooseArea, partEditable, patchClick, patchDelete, patchesAside, patchesServed, patchesState, patchFill, patchKey, patchLook,
           patchMirror, patchPartsAt, pickArea, pickChange, pickLevel, setPatchesShown, syncPatchesRow, updatePatchHandle };
}
