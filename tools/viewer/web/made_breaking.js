// Break and Repair (refactor stage P7; the custom geometry editing plan's B5 and E6): blasts set off on a made wall,
// floor or roof, or on one of the map's own fracturing pieces or a copy of one, each knocking out the fragments within
// its reach as the Build does (tools/bake/made_blasts.py), saved on the piece. Here:
// - the Break rows of the wall, floor and piece panels (breakRow) and their controls: Break, the blast's size, Repair
//   and Breaks further in battle (a made floor's or roof's Breaks in battle, the holding floors plan's C1; a made
//   wall's Posts at joints, its Part D);
// - the Break tool: the next click on the picked piece sets off a blast there (startBreak, stopBreak, blastAt,
//   breakAt), its marker following the pointer;
// - the map's own fracturing pieces broken (mapBreakable, changeBlasts, setBroken) and drawn without the fragments
//   their blasts knock out (drawBroken, knockedOut, middlesOf, fragmentSpans, sectionParts);
// - a destructible prop built broken (the broken props plan, S21): Break (B) steps every picked prop through its looks
//   and Repair makes it whole (propBreakable, stepStates, setStates), each drawn in its state's look, a car's or van's
//   members in the state of the whole (redrawStates; the rules in prop_breaking.js);
// - a placed model built broken (stage B3, D30) the same way, its states whole and destroyed: its Damage section, its
//   step and why it takes none are `modelBroken`'s (model_wreck.js, which draws it as its wreck).
//
// createMadeBreaking takes what it needs of app.js as one argument object, when app.js makes it: the gizmo, the
// renderer and the scene, the picking, the made pieces' changes, the other tools it stops, the selection and the
// hints, a piece's assembly (assemblyOf) and how a piece is drawn in a look (drawLook, scene_pieces.js). Its own state is inside it (the blast's size, its marker, the fragments' middles by mesh); whether Break is on
// (breaking) is editor_state.js's, since the keys (navigation.js) and app.js's pointer handlers read it.
import * as THREE from 'three';
import { TILE } from './constants.js';
import { onHub } from './edit_hub.js';
import { breaking, data, roots, selected, setBreaking } from './editor_state.js';
import { cloneBlasts, slabBreaks } from './piece_records.js';
import { assemblyState, memberLook, nextState, offered, propControls, propLooks, sharesState } from './prop_breaking.js';
import { recall, remember } from './storage.js';
import { plural } from './dom_words.js';

export function createMadeBreaking({ $, assemblyOf, changeWall, drawLook, flashHint, gizmo, isMadeSlab, isMadeWall, madeRoot,
                                     modelBroken = null, pick, renderer, select, stopLookPick, stopPlacing, stopWallDrawing, world }) {
  // ---- Break and Repair (custom geometry editing plan, B5): blasts set off on a made wall, floor or roof, each knocking
  // out the fragments within its reach as the Build does (tools/bake/made_blasts.py), saved on the piece as blasts (D-4)
  // so they stay where they are when it is made longer, taller or in another look.
  const MAX_BLASTS = 64;
  const BREAK_ROWS = ['wall', 'slab', 'piece'];     // the panels with a Break row: made walls, made slabs, the map's pieces (E6)
  // (breaking, the piece Break is on: editor_state.js)
  let blastTiles = 1;
  blastTiles = Math.min(3, Math.max(1, Math.round(Number(recall('workshop.blastTiles')) || 1)));
  const blastMarker = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 16),
    new THREE.MeshBasicMaterial({ color: 0xff7a3d, transparent: true, opacity: 0.25, depthTest: false, depthWrite: false }));
  blastMarker.renderOrder = 9; blastMarker.visible = false; blastMarker.raycast = () => {}; world.add(blastMarker);
  // The Break row of the wall, floor or piece panel (`kind`) for the piece's request `g` (its blasts, breaksFurther):
  // Breaks further in battle shows on a broken piece the game keeps whole (`keeps`: the export's keepsPieces, its
  // donor's for a copy or a made piece), most roofs and floors (F-139). A made floor or roof shows Breaks in battle
  // instead, broken or not (the holding floors plan, C1): left off it holds; an older one's breaksFurther reads as it.
  function breakRow(kind, g, keeps) {
    const n = g.blasts?.length ?? 0;
    $(`${kind}Break`).classList.toggle('on', Boolean(breaking));
    $(`${kind}BlastSize`).value = String(blastTiles);
    $(`${kind}Repair`).disabled = !n;
    $(`${kind}Broken`).textContent = n ? `Broken by ${plural(n, 'blast')}` : '';
    // The stored battle switches remain the default. An explicit durability takes precedence.
    const override = roots.get(selected)?.userData.durability;
    if (kind === 'slab') {
      // (an older slab's breaksFurther counts only with its blasts, as the compiler reads it: made_edits.py battle_breaks)
      const on = slabBreaks(g, override);
      $('slabBattleRow').hidden = override != null;
      $('slabBattle').checked = on;
      $('slabBattleNote').hidden = !on;
      return;
    }
    $(`${kind}FurtherRow`).hidden = override != null || !(keeps && n);
    $(`${kind}Further`).checked = Boolean(g.breaksFurther);
    // (a made wall's posts at its joints with other made walls: on unless its request says posts false, D9)
    if (kind === 'wall') $('wallPosts').checked = g.posts !== false;
  }
  function startBreak() {
    const root = madeRoot(selected) ?? roots.get(selected), o = root?.userData.source;
    if (propBreakable(o)) { stepStates(); return; }     // (a prop steps at once: there is no blast to place)
    if (!root || !(isMadeWall(o) || isMadeSlab(o) || mapBreakable(o))) {
      flashHint('Pick a wall, floor or roof to break it: a made one, or one of the map\'s fracturing pieces'); return;
    }
    stopLookPick(); stopWallDrawing(); stopPlacing();
    setBreaking({ id: o.id });
    gizmo.hold(true);
    renderer.domElement.style.cursor = 'crosshair';
    for (const k of BREAK_ROWS) $(`${k}Break`).classList.add('on');
    flashHint(`Click the ${isMadeSlab(o) ? 'floor' : isMadeWall(o) ? 'wall' : 'piece'} where a blast goes off: it knocks out the fragments within ${plural(blastTiles, 'tile')} · Esc stops`);
  }
  function stopBreak() {
    if (!breaking) return;
    setBreaking(null);
    gizmo.hold(false);
    renderer.domElement.style.cursor = '';
    blastMarker.visible = false;
    for (const k of BREAK_ROWS) $(`${k}Break`).classList.remove('on');
  }
  // Where a blast at the pointer goes off on the piece being broken: { point (the view's), at (its frame's: x, y, z) }.
  function blastAt(x, y) {
    const root = breaking && roots.get(breaking.id), hit = root ? pick(x, y) : null;
    if (!hit || roots.get(hit.object.userData.objectId) !== root) return null;
    // (in its mesh's frame, the made numbers' frame: x along, y across, z up)
    hit.object.updateMatrixWorld();
    const p = hit.object.worldToLocal(hit.point.clone());
    return { point: hit.point, at: [p.x, p.z, p.y].map(v => Math.round(v * 10) / 10) };
  }
  function breakAt(x, y) {
    if (selected !== breaking.id) { stopBreak(); return; }
    const b = blastAt(x, y);
    if (!b) { flashHint('Click on the piece itself · Esc stops'); return; }
    const piece = roots.get(breaking.id);
    if (mapBreakable(piece?.userData.source)) {
      changeBlasts(piece, blasts => {
        if (blasts.length < MAX_BLASTS) return [...blasts, { at: b.at, radius: blastTiles * TILE }];
        flashHint(`It has the most blasts a piece takes (${MAX_BLASTS}): Repair mends it as the map has it`);
        return undefined;
      });
      return;
    }
    changeWall(s => {
      const blasts = s.generated.blasts ?? [];
      if (blasts.length >= MAX_BLASTS) { flashHint(`It has the most blasts a piece takes (${MAX_BLASTS}): Repair mends it whole`); return null; }
      return { ...s, generated: { ...s.generated, blasts: [...blasts, { at: b.at, radius: blastTiles * TILE }] } };
    });
  }
  renderer.domElement.addEventListener('pointermove', e => {
    if (!breaking) return;
    const b = blastAt(e.clientX, e.clientY);
    blastMarker.visible = Boolean(b);
    if (b) { blastMarker.position.copy(world.worldToLocal(b.point.clone())); blastMarker.scale.setScalar(blastTiles * TILE); }
  });
  for (const k of BREAK_ROWS) {
    $(`${k}Break`).onclick = () => (breaking ? stopBreak() : startBreak());
    $(`${k}BlastSize`).onchange = e => {
      blastTiles = Number(e.target.value) || 1;
      remember('workshop.blastTiles', String(blastTiles));
      for (const j of BREAK_ROWS) $(`${j}BlastSize`).value = String(blastTiles);
    };
    if (k === 'piece') {
      $('pieceRepair').onclick = () => {
        const r = roots.get(selected);
        if (propBreakable(r?.userData.source)) repairStates();
        else if (mapBreakable(r?.userData.source)) changeBlasts(r, () => null);
      };
      $('pieceFurther').onchange = e => {
        const r = roots.get(selected);
        if (mapBreakable(r?.userData.source) && r.userData.blasts?.length) setBroken(r, { blasts: r.userData.blasts, further: e.target.checked });
      };
      continue;
    }
    $(`${k}Repair`).onclick = () => changeWall(s => {
      if (!s.generated.blasts) return null;
      const { blasts: _, breaksFurther: __, ...generated } = s.generated;
      // (a made slab's breaksFurther read as Breaks in battle, which Repair leaves as it is)
      return { ...s, generated: s.generated.kind === 'fracSlab' && s.generated.breaksFurther ? { ...generated, breaksInBattle: true } : generated };
    });
    if (k === 'wall')
      $('wallPosts').onchange = e => changeWall(s => {
        const { posts: _, ...generated } = s.generated;
        return { ...s, generated: e.target.checked ? generated : { ...generated, posts: false } };
      });
    if (k === 'slab') {
      $('slabBattle').onchange = e => changeWall(s => {
        const { breaksInBattle: _, breaksFurther: __, ...generated } = s.generated;
        return { ...s, generated: e.target.checked ? { ...generated, breaksInBattle: true } : generated };
      });
      continue;
    }
    $(`${k}Further`).onchange = e => changeWall(s => {
      if (!s.generated.blasts) return null;
      const { breaksFurther: _, ...generated } = s.generated;
      return { ...s, generated: e.target.checked ? { ...generated, breaksFurther: true } : generated };
    });
  }
  // ---- Break on the map's own fracturing pieces (custom geometry editing plan, E6, decision D-5): the same blasts on
  // any of the map's fracturing pieces or a copy of one, saved on its record (an override's or added copy's `blasts`,
  // in its mesh's frame). The Build paints out the fragments whose middle (that of their vertices' box) a blast
  // reaches, with those the map paints out (tools/bake/made_blasts.py fragment_centres, hidden_at); the page works the
  // middles out the same way from the mesh it draws and draws the piece without those fragments.
  const FRACTURING_CLASSES = new Set(['XComFracLevelActor', 'XComDecoFracLevelActor']);
  function mapBreakable(o) {
    return Boolean(o && !o.cover && !o.added?.generated && FRACTURING_CLASSES.has(o.actorClass)
      && data?.meshes[o.mesh]?.sections?.some(s => s.fragments?.length));
  }
  // A root's parts with the sections they draw: [{ section, part }] (the glb has a primitive for each section with
  // triangles, in order); none when they don't match.
  function sectionParts(root) {
    const parts = root.userData.parts ?? [], sections = (data.meshes[root.userData.source.mesh].sections ?? []).filter(s => s.count);
    return sections.length === parts.length ? sections.map((section, k) => ({ section, part: parts[k] })) : [];
  }
  // Where each fragment's triangles lie in a section's primitive: [start, count] in its indices (null: none drawn), as
  // the export wrote them (its fragments' ranges, packed in order where the map paints fragments out: export.py).
  function fragmentSpans(mesh, section) {
    const mask = mesh.fragmentMask;
    let packed = 0;
    return section.fragments.map(([first, triangles], i) => {
      if (!mask) return triangles ? [first - section.first, 3 * triangles] : null;
      if (!mask[i]) return null;
      const at = packed;
      packed += 3 * triangles;
      return triangles ? [at, 3 * triangles] : null;
    });
  }
  const fragmentMiddles = new Map();     // mesh key -> [[x, y, z] | null]: each fragment's middle in its mesh's frame
  function middlesOf(root) {
    const key = root.userData.source.mesh, mesh = data.meshes[key];
    if (fragmentMiddles.has(key)) return fragmentMiddles.get(key);
    const lo = [], hi = [];
    for (const { section, part } of sectionParts(root)) {
      const g = part.userData.baseGeometry ?? part.geometry, idx = g.index.array, pos = g.attributes.position;
      fragmentSpans(mesh, section).forEach((span, i) => {
        if (!span) return;
        for (let k = span[0]; k < span[0] + span[1]; ++k) {
          const v = idx[k], p = [pos.getX(v), pos.getZ(v), pos.getY(v)];     // (the mesh's frame: z up)
          if (!lo[i]) { lo[i] = [...p]; hi[i] = [...p]; continue; }
          for (let a = 0; a < 3; ++a) { lo[i][a] = Math.min(lo[i][a], p[a]); hi[i][a] = Math.max(hi[i][a], p[a]); }
        }
      });
    }
    const n = Math.max(0, ...(mesh.sections ?? []).map(s => s.fragments?.length ?? 0));
    const out = Array.from({ length: n }, (_, i) => (lo[i] ? lo[i].map((v, a) => (v + hi[i][a]) / 2) : null));
    fragmentMiddles.set(key, out);
    return out;
  }
  // The fragments a root's blasts knock out (made_blasts.hidden_at), in order.
  function knockedOut(root) {
    const blasts = root.userData.blasts ?? [];
    if (!blasts.length) return [];
    return middlesOf(root).flatMap((c, i) => (c && blasts.some(b => Math.hypot(c[0] - b.at[0], c[1] - b.at[1], c[2] - b.at[2]) <= b.radius) ? [i] : []));
  }
  // A root drawn without the fragments its blasts knock out (each part a geometry of its own then, with the mesh's
  // attributes and the kept triangles), or with its mesh's own again. (The old geometry isn't disposed: it shares the
  // mesh's attributes, which other pieces draw.)
  function drawBroken(root) {
    const mesh = data.meshes[root.userData.source.mesh], gone = new Set(knockedOut(root));
    for (const { section, part } of sectionParts(root)) {
      // A copy can lose its lighting wrapper while undone. Keep the unlit source for repair.
      const base = part.userData.baseGeometry ?? (root.userData.source.added && part.userData.bakedFrom || part.geometry);
      if (!gone.size) { part.geometry = base; delete part.userData.baseGeometry; continue; }
      part.userData.baseGeometry = base;
      const idx = base.index.array, kept = [];
      fragmentSpans(mesh, section).forEach((span, i) => {
        if (span && !gone.has(i)) for (let k = span[0]; k < span[0] + span[1]; ++k) kept.push(idx[k]);
      });
      const g = new THREE.BufferGeometry();
      for (const [name, attribute] of Object.entries(base.attributes)) g.setAttribute(name, attribute);
      g.setIndex(kept);
      g.boundingBox = base.boundingBox?.clone() ?? null;
      g.boundingSphere = base.boundingSphere?.clone() ?? null;
      part.geometry = g;
    }
  }
  // One of the map's pieces given other blasts (`change` from its blasts to the new ones; null mends it, and takes
  // Breaks further in battle off with them; undefined changes nothing), as one undo step.
  function changeBlasts(root, change) {
    const before = root.userData.blasts ?? null, next = change(before ? cloneBlasts(before) : []);
    if (next === undefined) return;
    const after = next?.length ? next : null;
    if (JSON.stringify(after) === JSON.stringify(before)) return;
    setBroken(root, { blasts: after, further: Boolean(after && root.userData.breaksFurther) });
  }
  // One of the map's pieces broken as `after` says ({ blasts, further: Breaks further in battle }), as one undo step.
  function setBroken(root, after) {
    const before = { blasts: root.userData.blasts ?? null, further: Boolean(root.userData.breaksFurther) };
    const id = root.userData.source.id;
    const set = v => {
      root.userData.blasts = v.blasts ? cloneBlasts(v.blasts) : null; root.userData.breaksFurther = v.further;
      drawBroken(root); select(id, false, true);
    };
    gizmo.record({ label: 'Change breaking', redo: () => set(after), undo: () => set(before) });
  }

  // ---- A destructible prop built broken (the broken props plan, S21): its looks are export 52's (destruction.states).
  // Break steps each picked prop that has a next look (whole, damaged, destroyed: prop_breaking.js), Repair makes them
  // whole, one undo step each; the record is the piece's `state` (document_state.js, piece_records.js). A look that is
  // gone is never offered (the section says Delete does that).
  const placedModel = o => Boolean(modelBroken?.isModel(o));
  const propBreakable = o => offered(o).length > 0 || placedModel(o);
  // (a piece's next state: a placed model's is modelBroken's, a prop's its next look)
  const nextOf = r => (placedModel(r.userData.source) ? modelBroken.next(r.userData.source, r.userData.propState ?? null)
    : nextState(r.userData.propState ?? null, offered(r.userData.source)));
  // The pieces a Break or Repair reaches: the picked pieces (a car's parts with its body, when it is picked whole)
  const pickedPieces = () => gizmo.selection().filter(r => r.userData.source && !r.userData.light && !r.userData.volume
                                                         && !r.userData.effect && !r.userData.deleted);
  // The map's own pieces of a car's or van's assembly (its state is the whole's: the plan's decision 6)
  const membersOf = assembly => [...roots.values()].filter(r => !r.userData.source.added && assembly.members.includes(r.userData.source.actor));
  /** Each of these pieces drawn in its state: its own, or, a part of a car or van of the map's, the whole's (its
   *  members' highest), each by its own look; the other members of their cars and vans with them. */
  function redrawStates(list) {
    const todo = new Set();
    for (const r of list) {
      todo.add(r);
      const assembly = assemblyOf(r.userData.source);
      if (sharesState(assembly) && !r.userData.source.added) for (const m of membersOf(assembly)) todo.add(m);
    }
    for (const r of todo) {
      const assembly = assemblyOf(r.userData.source), shared = sharesState(assembly) && !r.userData.source.added;
      const state = r.userData.propState ?? (shared ? assemblyState(membersOf(assembly).map(m => m.userData.propState ?? null)) : null);
      void drawLook(r, memberLook(r.userData.source, state, shared));
    }
  }
  /** Pieces put in states (`after`, one each; null: whole), as one undo step. */
  function setStates(list, after) {
    const before = list.map(r => r.userData.propState ?? null);
    const set = states => { list.forEach((r, k) => { r.userData.propState = states[k]; }); redrawStates(list); if (selected) select(selected, false, true); };
    gizmo.record({ label: 'Change broken state', redo: () => set(after), undo: () => set(before) });
  }
  function stepStates() {
    const picked = pickedPieces(), steps = picked.map(r => [r, nextOf(r)]).filter(([, s]) => s);
    if (!steps.length) {
      const why = picked.map(r => placedModel(r.userData.source) && modelBroken.why(r.userData.source, r.userData.propState ?? null)).find(Boolean);
      flashHint(why ?? 'Nothing picked breaks further: its last look is on'); return;
    }
    setStates(steps.map(([r]) => r), steps.map(([, s]) => s));
    const states = new Set(steps.map(([, s]) => s));
    flashHint(`${steps.length === 1 ? 'It starts' : `${steps.length} pieces start`} ${states.size === 1 ? [...states][0] : 'broken'} in the battle · Ctrl+Z takes it back`);
  }
  function repairStates() {
    const broken = pickedPieces().filter(r => r.userData.propState);
    if (broken.length) setStates(broken, broken.map(() => null));
  }
  // The Damage section of a prop: Break steps, Repair mends, the note says its state; no blast size, no Breaks further
  const FRACTURE_WORDS = { break: $('pieceBreak').title, repair: $('pieceRepair').title, how: $('pieceBreakHow').textContent };
  function sectionWords(words, prop) {
    $('pieceBreak').title = words.break; $('pieceRepair').title = words.repair;
    $('pieceBreakHow').textContent = words.how;
    $('pieceBlastSize').hidden = prop;
  }
  function propRow(controls) {
    sectionWords(controls, true);
    $('pieceBreak').classList.remove('on');
    $('pieceBreak').disabled = !controls.canBreak;
    $('pieceRepair').disabled = !controls.canRepair;
    $('pieceBroken').textContent = controls.note;
    $('pieceFurtherRow').hidden = true;
  }

  // As something is picked (the edit hub's select runs, edit_hub.js): the Break row of one of the map's fracturing
  // pieces or of a destructible prop, shown for it and filled.
  onHub('select-sections', 'break', root => {
    const o = root?.userData.source;
    // A prop that disappears gets an explanation without enabling B on the rest of the selection.
    const controls = (propLooks(o) && propControls(o, root.userData.propState, assemblyOf(o)))
      || modelBroken?.controls(o, root?.userData.propState ?? null) || null;
    // The Model section already explains an intact placement that cannot break. Keep Repair for an
    // older placement saved broken before its source changed.
    const inactiveModel = o?.added?.generated?.kind === 'model' && !controls?.canBreak && !controls?.canRepair;
    $('pieceBreakBox').hidden = inactiveModel || (!mapBreakable(o) && !controls);
    if (controls) propRow(controls);
  });
  onHub('select-piece', 'break', (root, obj) => {
    if (!mapBreakable(obj)) return;
    sectionWords(FRACTURE_WORDS, false);
    $('pieceBreak').disabled = false;
    breakRow('piece', { blasts: root.userData.blasts, breaksFurther: root.userData.breaksFurther }, obj.keepsPieces);
  });

  return { breakAt, breakRow, drawBroken, mapBreakable, propBreakable, redrawStates, startBreak, stopBreak };
}
