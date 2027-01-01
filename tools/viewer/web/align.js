// Align (refactor stage P8; the custom geometry improvements plan, 3.1 and 3.3, decisions D4, D5 and D12): the piece
// panel's Align section. With two or more pieces or groups selected, the others lined up with one of them, the target,
// along the chosen game axes (any of X, Y and Z), their boxes' centres, low edges or high edges meeting, and with Turn
// ticked (Discord S24) each given the target's rotation first. With one or
// more, its Align to row: Grid (L) puts the selection's pivot on the nearest multiple of the snap setting's steps
// (gizmo.js alignToGrid), Floor and Ceiling move to first contact, Level puts a floor piece on its map's levels, Game pose puts
// a ladder, door, car, van or fracturing piece on its pose rule (gizmo.js alignToGamePose). What moves as one stays
// together (a locked group, and with linked pieces on, linked pieces), and each is one undo step. Here: the choices
// remembered in the browser (alignPrefs, saveAlignPrefs), the units moved and their names (alignUnits, unitBox,
// unitName, unitLabel), a unit's lead piece, whose rotation is the unit's (leadOf), the section with the white box on the target (alignPanel, targetHelper: the edit hub runs it
// after an edit, edit_hub.js) and the moves (align, alignToGrid, dropToSurface, alignToLevel, alignToGamePose).
//
// createAlign takes what it needs of app.js as one argument object, when app.js makes it: the gizmo, the scene, the
// pieces that can be copied, a piece's member key and its group (groups.js), its assembly (map_families.js) and its pose
// rule (scene_pieces.js recipeOf), a floor piece's support and levels (level_snap.js),
// the tile grid's corner and lowest level, and the hints. Its own state is inside it (the white box); the target chosen
// in the panel (alignTarget) is editor_state.js's, since app.js's handler of the target list sets it.
import * as THREE from 'three';
import { onHub } from './edit_hub.js';
import { alignTarget, data, groupIndex, roots, selected, setAlignTarget, snapMode, volumeRoots } from './editor_state.js';
import { dropPiece, surfaceDistance } from './drop_mesh.js';
import { nearestLevel } from './floors.js';
import { placedPose, recipeMove, turnMove, unsizedActor } from './gizmo.js';
import { stepsOf } from './snap_steps.js';
import { recall, remember } from './storage.js';
import { plural, short } from './dom_words.js';

export function createAlign({ $, assemblyOf, copyablePieces, flashHint, floorBaseOf, floorSupportOf, gizmo, gridBase, liveGroup,
                              memberOf, poseRule, showPop, world }) {
  // Align (the piece panel, with two or more pieces or groups selected): lines the others up with one of them, the
  // target, along the chosen game axes, any of X, Y and Z: their boxes' centres, low edges or high edges meet. The
  // target is the last one picked (the one the gizmo sits on) unless another is chosen in the panel; a white box marks
  // it in the view. What moves as one stays together: a locked group, and with linked pieces on, linked pieces. With
  // Turn ticked each is first turned to the target's rotation, about its lead's pivot (or its box's middle with the
  // rail's Pivot on Centre), and its box measured after the turn. An explicit command: it rounds nothing, whatever the
  // snap. One undo step.
  const AXES = { x: 'x', y: 'z', z: 'y' };   // game axis -> the viewer's
  const ALIGN = 'workshop.align';
  const targetHelper = new THREE.Box3Helper(new THREE.Box3(), 0xffffff);
  targetHelper.visible = false; world.add(targetHelper);
  // (alignTarget, the id of a piece of the chosen target or null for the last one picked: editor_state.js)
  function alignPrefs() {
    try { const p = JSON.parse(recall(ALIGN)); if (p && Array.isArray(p.axes)) return { ...p, turn: p.turn === true }; } catch { /* the defaults */ }
    return { axes: ['x'], by: 'centre', turn: false };
  }
  function alignUnits() {
    const units = gizmo.units(copyablePieces()), holding = id => units.find(u => u.some(r => r.userData.source.id === id));
    const last = holding(gizmo.active) ?? units.at(-1);
    return { units, last, ref: holding(alignTarget) ?? last };
  }
  const unitBox = u => { const b = new THREE.Box3(); for (const r of u) b.expandByObject(r); return b; };
  // a unit's box were it moved by `m` (viewer space): its roots put there for the measure, and back
  function boxAt(u, m) {
    const saved = u.map(r => r.matrix.clone());
    for (const r of u) { r.matrix.premultiply(m); r.updateMatrixWorld(true); }
    const b = unitBox(u);
    u.forEach((r, i) => { r.matrix.copy(saved[i]); r.updateMatrixWorld(true); });
    return b;
  }
  // A unit's lead, whose rotation is the unit's: its assembly's pivot piece (a car's body, a door's leaf), else the
  // active piece when the unit holds it, else its first. Its actor's matrix where it is drawn now (viewer space).
  function leadOf(u) {
    const pivot = assemblyOf(u[0].userData.source)?.pivot, own = s => short(s.added?.from?.actor ?? s.actor);
    return (pivot && u.find(r => own(r.userData.source) === short(pivot))) ?? u.find(r => r.userData.source.id === gizmo.active) ?? u[0];
  }
  // (its actor matrix at render matrix `m`, its size divided out: a rotation, whatever its size or mirror)
  const actorNow = (r, m = r.matrix) => unsizedActor(r.userData.source, m, r.userData.sizeBy ?? null);
  // whether a move moves nothing (its turn within 1e-6, its shift within a hundredth of a unit: the maps' places are
  // thousands of units out, so a matrix worked out and back keeps that much of a float's error)
  const still = m => m.elements.every((v, k) => Math.abs(v - (k % 5 === 0 ? 1 : 0)) < (k >= 12 ? 1e-2 : 1e-6));
  // whether a piece with a pose rule stands at a game pose at render matrix `m`
  const atGamePose = (r, from, m) => still(recipeMove(new THREE.Matrix4(), actorNow(r, m), from, gridBase(), r.userData.sizeBy ?? null));
  function leavesGamePose(r, move) {
    const from = poseRule(r);
    return from && atGamePose(r, from, r.matrix) && !atGamePose(r, from, move.clone().multiply(r.matrix));
  }
  const unitName = u => {
    const g = liveGroup(memberOf(u[0].userData.source)), name = short(data.meshes[u[0].userData.source.mesh].name);
    return g && u.every(r => groupIndex.get(memberOf(r.userData.source)) === g) ? `the group of ${name}` : name;
  };
  // A target's label: its name and where its box's centre is (game X and Y), so two alike are told apart.
  function unitLabel(u, last) {
    const c = unitBox(u).getCenter(new THREE.Vector3()), name = unitName(u);
    return `${name[0].toUpperCase()}${name.slice(1)} · X ${Math.round(c.x)}, Y ${Math.round(c.z)}${u === last ? ' (last picked)' : ''}`;
  }
  // The units holding a floor piece (one component, the map's saved floor on it), each with that piece's root.
  const floorUnits = units => units.map(u => [u, u.find(r => floorSupportOf([r.userData.source]) != null)]).filter(([, r]) => r);
  function alignPanel() {
    const box = $('alignBox'), { units, last, ref } = alignUnits();
    box.hidden = units.length < 1;
    if (box.hidden) { targetHelper.visible = false; setAlignTarget(null); return; }
    // the Align to row, for one piece or more: Level and Game pose where the selection has such a piece
    const s = stepsOf(snapMode);
    $('alignGrid').title = `Move the selection's pivot onto the grid: the nearest ${s.across ? `multiple of ${s.across} across and ${s.up} up, turned to whole steps of ${s.turn}°` : 'tile corner and level, turned to quarter turns (snap is off)'}; one undo step (L)`;
    $('alignLevel').hidden = !floorUnits(units).length;
    $('alignSurface').hidden = !units.some(u => u.some(dropPiece));
    $('alignPose').hidden = !gizmo.gridPiece;
    const pair = units.length >= 2;
    $('alignPair').hidden = !pair;
    $('alignFold').textContent = pair ? `${units.length} targets` : '';
    targetHelper.visible = pair;
    if (!pair) { setAlignTarget(null); return; }   // a chosen target lasts while two or more stay selected
    targetHelper.box.copy(unitBox(ref));
    const prefs = alignPrefs();
    for (const a of ['x', 'y', 'z']) $(`align${a.toUpperCase()}`).checked = prefs.axes.includes(a);
    $('alignBy').value = prefs.by;
    $('alignTurn').checked = prefs.turn;
    $('alignGo').disabled = !prefs.axes.length && !prefs.turn;
    // The target list: one entry per piece or group selected, the target chosen.
    const select = $('alignTarget'), options = units.map(u => [u[0].userData.source.id, unitLabel(u, last)]);
    if (select.dataset.key !== JSON.stringify(options)) {
      select.replaceChildren(...options.map(([value, label]) => Object.assign(document.createElement('option'), { value, textContent: label })));
      select.dataset.key = JSON.stringify(options);
    }
    select.value = ref[0].userData.source.id;
    $('alignText').textContent = `Moves ${units.length === 2 ? 'the other one' : `the other ${units.length - 1}`} to line up with the target`
      + ' (the white box in the view). X and Y are across the floor, Z is up. Turn also gives each the target\'s rotation,'
      + ' about its own pivot (its middle with the Centre pivot), before it lines up.';
  }
  function saveAlignPrefs() {
    const axes = ['x', 'y', 'z'].filter(a => $(`align${a.toUpperCase()}`).checked), turn = $('alignTurn').checked;
    remember(ALIGN, JSON.stringify({ axes, by: $('alignBy').value, turn }));
    $('alignGo').disabled = !axes.length && !turn;
  }
  function align() {
    const { axes, by, turn } = alignPrefs(), { units, ref } = alignUnits();
    if (units.length < 2 || (!axes.length && !turn)) return;
    const at = (b, k) => (by === 'min' ? b.min[k] : by === 'max' ? b.max[k] : (b.min[k] + b.max[k]) / 2);
    // the target's rotation (rotator units), as its Place fields show it
    const rotation = turn ? placedPose(leadOf(ref).userData.source, leadOf(ref).matrix, leadOf(ref).userData.sizeBy ?? null).rotation : null;
    const goal = unitBox(ref), targets = [], before = [], after = [];
    let turned = 0, offPose = 0;
    for (const u of units) {
      if (u === ref) continue;
      // turned first, about its lead's pivot or its box's middle (the choice a typed turn makes), then measured
      let move = new THREE.Matrix4();
      if (turn) {
        const t = turnMove(actorNow(leadOf(u)), rotation, gizmo.pivot === 'centre' ? unitBox(u).getCenter(new THREE.Vector3()) : null);
        if (!still(t)) { move = t; turned++; }
      }
      const b = still(move) ? unitBox(u) : boxAt(u, move), d = new THREE.Vector3();
      for (const a of axes) d[AXES[a]] = at(goal, AXES[a]) - at(b, AXES[a]);
      if (d.lengthSq() >= 1e-8) move = new THREE.Matrix4().makeTranslation(d.x, d.y, d.z).multiply(move);
      if (still(move)) continue;
      // (a ladder, door, car, van or fracturing piece turned off its game pose: turned all the same, and said)
      if (u.some(r => leavesGamePose(r, move))) offPose++;
      for (const r of u) { targets.push(r); before.push(r.matrix.clone()); after.push(move.clone().multiply(r.matrix)); }
    }
    const where = axes.length ? `${axes.map(a => a.toUpperCase()).join(', ')} (${by === 'centre' ? 'centres' : by === 'min' ? 'low edges' : 'high edges'})` : '';
    if (!targets.length) { flashHint(turn ? `Already turned as the target${where ? ` and aligned on ${where}` : ''}` : `Already aligned on ${where}`); return; }
    gizmo.record({ label: 'Align', redo: () => gizmo.applyMatrices(targets, after), undo: () => gizmo.applyMatrices(targets, before) });
    const others = plural(units.length - 1, 'piece');
    const done = turn ? `Turned ${turned === units.length - 1 ? others : `${turned} of ${others}`} to ${unitName(ref)}'s rotation${where ? ` and aligned them on ${where}` : ''}`
      : `Aligned ${others} with ${unitName(ref)} on ${where}`;
    const pose = offPose ? `; ${offPose === 1 ? 'one left its' : `${offPose} left their`} game pose (Game pose puts one back)` : '';
    flashHint(`${done}${pose} · Ctrl+Z undoes it`);
  }
  // Align to grid (L): the selection's pivot on the nearest multiple of the snap setting's steps from the tile grid's
  // corner and lowest level (the world's middle without a grid).
  function alignToGrid() {
    if (!gizmo.selection().length) { flashHint('Select a piece to align to the grid (L)'); return; }
    const s = stepsOf(snapMode);
    const moved = gizmo.alignToGrid(gridBase());
    flashHint(moved ? `Aligned to the grid (${s.across ? `steps of ${s.across} across, ${s.up} up and ${s.turn}°` : 'whole tiles, levels and quarter turns: snap is off'}) · Ctrl+Z undoes it`
                    : 'Already on the grid');
  }
  function closeSurfaceMenu() {
    if ($('alignMenu').hidden) return;
    showPop(null);
    $('alignSurface').focus({ preventScroll: true });
  }
  $('alignFloor').onclick = () => dropToSurface();
  $('alignCeiling').onclick = () => dropToSurface('ceiling');
  // An explicit alignment, like Align to level. Only piece meshes can make contact, but
  // everything the gizmo moves (including a group's lights and boxes) goes with them.
  function dropToSurface(target = 'floor') {
    closeSurfaceMenu();
    function result(message, distance = 0, offPose = false) {
      flashHint(message);
      return { moved: distance > 0, distance, message, offPose, target };
    }
    const up = target === 'ceiling';
    if (!up && target !== 'floor') return result('Choose Floor or Ceiling');
    const all = copyablePieces(), pieces = all.filter(dropPiece);
    // A placeholder box cannot tell us where the model would touch.
    const boxed = all.find(r => r.userData.modelBox && !r.userData.deleted);
    if (boxed) {
      const o = boxed.userData.source;
      return result(`${o.model?.name ?? 'The model'} is drawn as its box (${o.model?.missing ? 'its asset is not in your library' : 'its files are still coming'}): `
        + 'Align to Floor or Ceiling needs the model’s mesh');
    }
    if (!pieces.length) return result('Select a piece to align to a surface');
    const distance = surfaceDistance(pieces, roots.values(), up);
    if (distance == null) return result('The selection has no mesh to align');
    if (!Number.isFinite(distance)) return result(`No visible surface ${up ? 'above' : 'below'} the selection`);
    if (distance < 1e-6) return result('The selection already touches or crosses a surface. Move it clear first.');
    const move = new THREE.Matrix4().makeTranslation(0, up ? distance : -distance, 0);
    const offPose = all.some(r => leavesGamePose(r, move));
    if (!gizmo.moveBy(move, `Align to ${target}`)) return result('The selection already touches a surface');
    const note = offPose ? ' · A piece left its game pose' : '';
    return result(`${up ? 'Raised' : 'Lowered'} ${plural(Number(distance.toFixed(6)), 'unit')}${note} · Ctrl+Z undoes it`, distance, offPose);
  }
  // Align to level (decision D5, in Level snap's place): each piece or group holding a floor piece moved up or down so
  // that the floor piece stands at its height in its map moved by whole levels (64), the nearest such height; one undo
  // step.
  function alignToLevel() {
    const targets = [], before = [], after = [];
    for (const [u, r] of floorUnits(alignUnits().units)) {
      const s = r.userData.source;
      const actor = actorNow(r);
      const z = new THREE.Vector3().setFromMatrixPosition(actor).y, dz = nearestLevel(z, floorBaseOf([s])) - z;
      if (Math.abs(dz) < 1e-6) continue;
      const move = new THREE.Matrix4().makeTranslation(0, dz, 0);
      for (const p of u) { targets.push(p); before.push(p.matrix.clone()); after.push(move.clone().multiply(p.matrix)); }
    }
    if (!targets.length) { flashHint('Already on its levels'); return; }
    gizmo.record({ label: 'Align to level', redo: () => gizmo.applyMatrices(targets, after), undo: () => gizmo.applyMatrices(targets, before) });
    flashHint('Aligned to its levels: its height in its map moved by whole levels (64 units) · Ctrl+Z undoes it');
  }
  // Align to game pose (decision D4, in the recipe snap's place)
  function alignToGamePose() {
    flashHint(gizmo.alignToGamePose()
      ? 'Aligned to its game pose: whole tiles and storeys and quarter turns from where its original stands, so the Build maps its tiles exactly · Ctrl+Z undoes it'
      : 'Already at a game pose');
  }

  // After an edit (the edit hub, edit_hub.js). (a building's box is not aligned)
  onHub('edit', 'align', () => {
    closeSurfaceMenu();
    if (volumeRoots.has(selected)) { $('alignBox').hidden = true; targetHelper.visible = false; } else alignPanel();
  });

  return { align, alignPanel, alignToGamePose, alignToGrid, alignToLevel, dropToSurface, saveAlignPrefs };
}
