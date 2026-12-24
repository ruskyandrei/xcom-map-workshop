// The made pieces' looks (refactor stage P7; the custom geometry plan's M4c, the look picker plan and the custom
// geometry editing plan's B2; looks.js holds the looks' catalogues and entries, look_picker.js the picker's panel).
// Here:
// - the look each tool draws in, remembered in this browser (storedLook, rememberLook), and the looks the project's
//   made pieces are in (usedLookKeys, madeLookKey), which the picker lists first;
// - the picker's samples: what the tool makes in a look, drawn large for its card (sampleRequest, prepareSample);
// - the picker opened for a tool or a piece (openLookPicker, closeLookPicker) and what choosing a look does when
//   nothing else was asked (lookChosen);
// - the eyedropper: the next click in the view takes the look of the piece under it (startLookPick, stopLookPick,
//   pieceLook, lookPickAt);
// - a made piece in another look, with the pieces the change takes, in one undo step (lookTargets, setMadeLook);
// - a made piece's Look row in the piece panel (lookRow) and its Choose… and Plain buttons.
//
// createMadeLooksWiring takes what it needs of app.js as one argument object, when app.js makes it: the gizmo, the
// renderer, the made pieces' tests, state and donor template, the drawing tools, the paste, the groups' changes, and
// the meshes' and materials' loading for a sample. It has no state of its own: what other areas read or set (the look
// picker, made with the Add panel's piece browser, and the eyedropper's state) is editor_state.js's.
import * as THREE from 'three';
import { data, faceTemplates, geometryCache, groupIndex, lookPicker, lookPicking, pieces, roots, selected,
         setLookPicking } from './editor_state.js';
import { GROUND_LOOKS, groundLookOf } from './ground.js';
import { catalogued, donorLook, entryForPiece, loadLooks, lookFromEntry, lookKey } from './looks.js';
import { freeRequest, isFree } from './made_free.js';
import { namedZones } from './made_materials.js';
import { fromOf, stateOfRoot } from './piece_records.js';
import { PAINT_CHANGE, paintTarget, floorPalette } from './surface_paint.js';
import { recall, remember } from './storage.js';
import { faceLooks, faceNeeds, faceOf, faceWords, matchedFace, other, withBody, withFace } from './wall_faces.js';
import { openingsInLook, SLAB_LOOKS, slabLookOf, storeysInLook, WALL_LOOKS, wallThickness, withStoreys } from './walls.js';
import { plural, short } from './dom_words.js';
import { withoutFaceZones } from './zone_rows.js';

export function createMadeLooksWiring({ $, applyWall, assetUrl, boundsOf, camera, changeGroups, deleteNow, flashHint, gizmo, gltfLoader,
                                        isMadeGround, isMadeSlab, isMadeWall, isPlain, madeRequest, madeRoot,
                                        madeShape, material, materialCache, materialKey, memberOf, memberRecord,
                                        movedMatrix, pasteSnapshot, pick, plainLook, previewGroup, renderer, setWall,
                                        showPieces, startWallDrawing, stopPlacing, stopWallDrawing, track, wallState,
                                        wallTemplate, savedSide = () => null }) {
  // ---- looks from any piece (custom geometry plan, M4c)
  // The look each tool draws in: a look id, or a donor look chosen in the picker (lookFromEntry's), remembered in this
  // browser. A donor look no catalogue read holds is forgotten.
  const CURRENT_LOOK = { wall: 'workshop.wallLook', slab: 'workshop.slabLook', ground: 'workshop.groundLook' };
  function storedLook(kind) {
    try {
      const look = JSON.parse(recall(CURRENT_LOOK[kind]) ?? 'null');
      if (look?.donor && catalogued(kind, look.donor)) return look;
    } catch { /* a look id, or nothing */ }
    return null;
  }
  const rememberLook = (kind, look) => remember(CURRENT_LOOK[kind], look.donor ? JSON.stringify(look) : look.id);
  const LOOK_TITLES = { wall: 'Choose a wall look', slab: 'Choose a floor or roof look', ground: 'Choose a ground look' };
  const LOOK_NOUNS = { wall: 'wall', slab: 'floor or roof', ground: 'ground' };
  // The keys of the looks the project's made pieces of a kind are in (the picker lists them first).
  function usedLookKeys(kind) {
    const key = { wall: 'fracWall', slab: 'fracSlab', ground: 'ground' }[kind], out = new Set();
    for (const r of roots.values()) {
      const g = r.userData.source?.added?.generated, look = g?.[kind]?.look;
      if (g?.kind === key && !r.userData.deleted && look && typeof look === 'object') out.add(lookKey(kind, look.mesh, look.material));
    }
    return out;
  }
  // A made piece's look key (its donor look's), or null.
  function madeLookKey(root, kind) {
    const look = root?.userData.source?.added?.generated?.[kind]?.look;
    return look && typeof look === 'object' ? lookKey(kind, look.mesh, look.material) : null;
  }
  // ---- the look picker's samples (look picker plan, L1): what the tool makes in a look, drawn large for its card
  const SAMPLE_GROUND = {
    patch: { shape: 'patch', x0: 0, x1: 192, y0: 0, y1: 192 },
    block: { shape: 'block', x0: 0, x1: 192, y0: 0, y1: 192, height: 64 },
    ramp: { shape: 'ramp', x0: 0, x1: 192, y0: 0, y1: 96, height: 48 },
    rock: { shape: 'rock', x0: 0, x1: 192, y0: 0, y1: 192, height: 128, seed: 7 },
  };
  function sampleRequest(kind, look, sample) {
    if (kind === 'wall') return madeRequest('fracWall', look, { x0: 0, x1: 288, openings: [], seed: 1 });
    if (kind === 'slab') return madeRequest('fracSlab', look, { x0: 0, x1: 288, y0: 0, y1: 288, holes: [], seed: 1 });
    return madeRequest('ground', look, { ...(SAMPLE_GROUND[sample] ?? SAMPLE_GROUND.patch) });
  }
  /** A look's sample, ready to draw: its donor read (as a placed piece's), the made mesh asked of the server, its
   *  materials loaded; { paint(canvas) } for the picker, or null when it can't be made. */
  async function prepareSample(kind, entry, sample) {
    const look = lookFromEntry(kind, entry);
    const template = await wallTemplate(look);
    return samplePainter(template, sampleRequest(kind, look, sample), `sample:${kind}:${entry.mesh}`, String(sample).endsWith(':B'));
  }
  /** Both the picker and saved looks use the same material loading, framing and turn around the centre. */
  async function samplePainter(template, generated, id, reverse) {
    const shape = madeShape(template, generated);
    if (!shape.mesh) return null;
    const source = { ...template, ...shape, id, matrix: new THREE.Matrix4().toArray(), hidden: false,
                     added: { from: fromOf(template), generated } };
    track(geometryCache, source.mesh, () => gltfLoader.loadAsync(assetUrl(data.meshes[source.mesh].url)));
    await geometryCache.get(source.mesh);     // (one the server can't make throws: no picture, not its donor's)
    for (const m of source.materials) {
      const [key, tint] = materialKey(source, m);
      track(materialCache, key, () => material(m, tint));
      await materialCache.get(key);
    }
    const frame = new THREE.Matrix4(), box = boundsOf([source], frame);
    if (box.isEmpty()) return null;
    const c = box.getCenter(new THREE.Vector3());
    const matrix = reverse
      ? new THREE.Matrix4().makeTranslation(c.x, c.y, c.z).multiply(new THREE.Matrix4().makeRotationY(Math.PI)).multiply(new THREE.Matrix4().makeTranslation(-c.x, -c.y, -c.z))
      : new THREE.Matrix4();
    return { paint: canvas => pieces.paintPicture(previewGroup([{ source, matrix }], null, frame), box, canvas) };
  }
  // (lookPicker, made with the piece browser since it paints: editor_state.js)
  // What choosing a look does when nothing else was asked: it becomes the tool's look and a wall or slab is drawn in it at
  // once; a ground look goes back to the Ground kind, whose shapes are then drawn in it.
  function lookChosen(kind, look) {
    rememberLook(kind, look);
    if (kind === 'wall') { startWallDrawing(look, {}); return; }
    if (kind === 'slab') { startWallDrawing(look, { slab: true }); return; }
    if (pieces.open) showPieces(true);
    flashHint(`Ground in ${look.name.toLowerCase()}: pick a shape in the Ground kind, then drag it out`);
  }
  /** Open the look picker of `kind` ('wall', 'slab', 'ground'; look picker plan, L1) for a piece being given a look: a
   *  panel of its own over the view, each of the kind's looks a card with a large picture of a sample made in it
   *  (`sample`: a ground look's shape, the piece's or the tool's), a click choosing one (onChoose(look)), "Pick from the
   *  view" (I) for the eyedropper. `current`: the look key of the piece (its card ringed and first). */
  //  `face` ({ wall, X, ownEntry }: a made wall's numbers, the face, its own look's catalogue entry) opens it in face
  //  mode (the wall faces from any look plan, D1): every side of every look a card of its own, its sample seen from that
  //  side, a choice onChoose(look, side); a side the wall is too thin for (wall_faces.js faceNeeds) can't be chosen.
  //  `materials` (zone_rows_wiring.js materialsFor: a zone of a made piece) gives it its Materials side too.
  //  (`side`: the side it opens on, 'looks' or 'materials'; else the one last used)
  //  `saved` (saved_look_wiring.js pickerSide: a made wall's whole look) gives its Looks side the user's saved looks.
  async function openLookPicker(kind, { onChoose, title = null, sample = null, current = null, face = null, materials = null,
                                       side = null, saved = null, verb = null, onMaterials = null, lookScope = null }) {
    const list = await loadLooks(kind);
    if (list.error) { flashHint(`${list.error}: the editor asks again when the looks are opened again`); return; }
    stopWallDrawing(); stopPlacing();
    const stored = storedLook(kind)?.donor;
    const used = usedLookKeys(kind);
    if (stored) used.add(lookKey(kind, stored.mesh, stored.material));
    const units = v => `${Math.round(v * 10) / 10}`;
    const thin = face && ((entry, side) => {
      const need = faceNeeds(face.wall, face.X, entry, side, face.ownEntry), thick = wallThickness(face.wall);
      return need > thick + 1e-6 ? `Needs the wall ${units(need)} thick (it is ${units(thick)})` : null;
    });
    lookPicker.open({
      kind, title: title ?? LOOK_TITLES[kind], entries: list.looks, used, current, onMaterials, lookScope,
      sample: kind === 'ground' ? (sample ?? 'patch') : kind,
      verb: verb ?? (face ? `click to show it on face ${face.X === 'A' ? 1 : 2}` : 'click to give the piece this look'),
      ...(face ? { faces: true, faceWords, disabled: thin } : {}),
      onChoose: (entry, side) => onChoose(lookFromEntry(kind, entry), side),
      onPick: () => startLookPick(kind, onChoose, Boolean(face)),
      ...(materials ? { materials, side, verbShort: face ? `it sets the face's look, its surface and band its look's own` : 'it sets the piece\'s look' } : {}),
      ...(saved ? { saved } : {}),
    });
  }
  function closeLookPicker() { lookPicker?.close(); }
  // The eyedropper: the next click in the view takes the look of the piece under it.
  // (lookPicking, { kind, onChoose }: editor_state.js)
  // (`faces`: a face's look, which takes the side of the piece clicked that faces the camera: pickedSide)
  // (`material` { where, pick(hit) (true: given, the eyedropper stops), look (Shift+click: a face's whole look, or null) }:
  // the material of the section clicked for a zone of a made piece, zone_rows_wiring.js)
  function startLookPick(kind, onChoose = null, faces = false, material = null) {
    closeLookPicker(); stopWallDrawing(); stopPlacing();
    setLookPicking({ kind, onChoose, faces, material });
    gizmo.hold(true);
    renderer.domElement.style.cursor = 'crosshair';
    flashHint(material ? `Pick from the view: click a surface to give ${material.where} its material${material.look ? ' · Shift+click: its whole look' : ''} · Esc stops`
      : `Click a piece in the view to draw ${LOOK_NOUNS[kind] === 'ground' ? 'ground' : `${LOOK_NOUNS[kind]}s`} in its look (this map's, a copy, or one from another map) · Esc cancels`);
  }
  function stopLookPick() { if (lookPicking) gizmo.hold(false); setLookPicking(null); renderer.domElement.style.cursor = ''; }
  /** The look of a piece in the view: { kind, cat, source } (its catalogue entry and donor placing), or { why }. A made
   *  piece gives the look it is in. */
  function pieceLook(src) {
    const g = src?.added?.generated, made = { fracWall: 'wall', fracSlab: 'slab', ground: 'ground' }[g?.kind];
    const placing = src?.added?.from ? { package: src.added.from.package, actor: src.added.from.actor } : { package: data.name, actor: src?.actor };
    if (made) {
      const look = g[made]?.look, cat = typeof look === 'object' ? catalogued(made, look) : null;
      if (cat) return { kind: made, cat, source: placing };
      const fixed = made === 'wall' ? WALL_LOOKS[0] : made === 'slab' ? slabLookOf(g.slab) : groundLookOf(g.ground);
      return fixed ? { kind: made, fixed } : { why: 'its look is in none of the editor\'s catalogues' };
    }
    const mesh = data.meshes[src?.mesh]?.name, material = data.materials[src?.materials?.[0]]?.name;
    for (const kind of ['wall', 'slab', 'ground']) {
      const cat = entryForPiece(kind, mesh, kind === 'ground' ? material : null);
      if (cat) return { kind, cat, source: placing };
    }
    return { why: `${data.meshes[src?.mesh]?.name?.split('.').at(-1) ?? 'it'} is none of the game's fracturing walls, floors and roofs, or of its ground pieces, `
      + 'so nothing can be made in its look' };
  }
  // The side of a wall in the view that faces the camera, and the look it shows: { cat, source, side } or null. A made
  // wall's face toward the camera (its frame's +y face A) shows what its numbers say (wall_faces.js faceOf); a wall of
  // the game's is its look's donor mesh, turned and centred as its measurer had it (the catalogue's frame: walls.js
  // frame), side A toward +y.
  function pickedSide(root, src, found) {
    root.updateMatrixWorld(true);
    const eye = camera.position.clone().applyMatrix4(root.matrixWorld.clone().invert());      // (the view's axes: x, up, y)
    const g = src.added?.generated;
    if (g?.kind === 'fracWall') {
      const n = freeRequest(g).wall, X = eye.z >= (n.y0 + n.y1) / 2 ? 'A' : 'B', f = faceOf(n, X);
      if (!f.look) return found.cat ? { cat: found.cat, source: found.source, side: f.side } : null;
      const cat = catalogued('wall', f.look);
      return cat ? { cat, source: null, side: f.side } : null;
    }
    const frame = found.cat?.recipe?.frame ?? {};
    let y = frame.turned ? -eye.x : eye.z;
    y -= frame.centre ?? 0;
    return { cat: found.cat, source: found.source, side: y >= 0 ? 'A' : 'B' };
  }
  async function lookPickAt(x, y, shift = false) {
    const want = lookPicking;
    const hit = pick(x, y), src = hit ? roots.get(hit.object.userData.objectId)?.userData.source : null;
    // (a zone's material: the section clicked, judged for the piece; Shift+click a face's whole look, as below)
    if (want.material && !(shift && want.material.look)) {
      if (await want.material.pick(hit)) stopLookPick();
      return;
    }
    if (want.material) want.onChoose = want.material.look;
    if (!src) { flashHint('Nothing there: click a wall, a floor or roof, or a ground piece · Esc cancels'); return; }
    const unread = (await Promise.all(['wall', 'slab', 'ground'].map(kind => loadLooks(kind)))).find(l => l.error);
    if (unread) { flashHint(`${unread.error}: click again to ask again · Esc cancels`); return; }
    const found = pieceLook(src);
    if (found.why) { flashHint(`Not a look: ${found.why} · Esc cancels`); return; }
    if (want.faces) {
      // (a face's look: the side of the wall clicked that faces the camera, and the look that side shows)
      if (found.kind !== 'wall') { flashHint('Click a wall: a face takes a side of a wall\'s look · Esc cancels'); return; }
      const picked = pickedSide(roots.get(hit.object.userData.objectId), src, found);
      if (!picked) { flashHint('That wall\'s look is in none of the editor\'s catalogues · Esc cancels'); return; }
      stopLookPick();
      want.onChoose(lookFromEntry('wall', picked.cat, picked.source), picked.side);
      return;
    }
    stopLookPick();
    const look = found.fixed ?? lookFromEntry(found.kind, found.cat, found.source);
    // (a piece of another kind is drawn in its own kind's tool)
    if (found.kind !== want.kind) {
      flashHint(`That is ${found.kind === 'wall' ? 'a wall' : found.kind === 'slab' ? 'a floor or roof' : 'ground'}: drawing ${LOOK_NOUNS[found.kind]}s in its look`);
      lookChosen(found.kind, look);
      return;
    }
    (want.onChoose ?? (l => lookChosen(want.kind, l)))(look);
  }
  /** A made piece in another look (M4c: a look id, or a donor look from the picker or the eyedropper): made again on that
   *  look's donor where it stands, its numbers kept (a wall's openings brought under its new face's top), in one undo
   *  step; the tool's next pieces take the look too. */
  // The pieces a look change takes: the made pieces of its kind picked now; a lone wall picked takes the walls joined to
  // it, end to end or at corners, so a room or a run changes whole (19 November 2026: a room's look changed
  // from the piece panel had come out as one wall of it in the new look).
  const MADE_OF_KIND = { wall: isMadeWall, slab: isMadeSlab, ground: isMadeGround };
  function lookTargets(root, kind) {
    const picked = gizmo.selection().filter(r => !r.userData.deleted && MADE_OF_KIND[kind](r.userData.source));
    if (picked.length > 1) return picked.includes(root) ? picked : [root, ...picked];
    if (kind !== 'wall') return [root];
    const walls = new Map([...roots.values()].filter(r => !r.userData.deleted && isMadeWall(r.userData.source))
      .map(r => [r.userData.source.id, r]));
    const seen = new Set([root.userData.source.id]), queue = [root];
    while (queue.length)
      for (const j of queue.pop().userData.joins?.joins ?? [])
        if (!seen.has(j.other) && walls.has(j.other)) { seen.add(j.other); queue.push(walls.get(j.other)); }
    return [...seen].map(id => id === root.userData.source.id ? root : walls.get(id));
  }
  // `reshape` (a wall's faces, the wall faces from any look plan: wall_faces.js withBody or matchedFace): each wall's
  // free-form numbers as the change makes them, which a wall already in the look takes too (made again on its donor);
  // given the wall too, for numbers worked out for each (a saved look's: saved_look_wiring.js).
  async function setMadeLook(root, kind, look, { reshape = null, words = null } = {}) {
    if (!look.plain) rememberLook(kind, look);
    const defaults = { wall: WALL_LOOKS[0].id, slab: SLAB_LOOKS[0].id, ground: GROUND_LOOKS[0].id };
    const hasLook = r => {
      const o = r.userData.source, now = o.added.generated[kind]?.look;
      // (a plain piece has no look, whatever its numbers' shape; a plain look is had by plain pieces only)
      if (look.plain || isPlain(o.added.generated)) return Boolean(look.plain) && isPlain(o.added.generated);
      return look.donor ? typeof now === 'object' && now?.mesh === look.donor.mesh && now?.material === look.donor.material
        && short(o.added.from?.actor ?? '') === look.actor : (now ?? defaults[kind]) === look.id;
    };
    const reshaped = r => { const g = freeRequest(r.userData.source.added.generated); return reshape(g[kind], isPlain(g), r); };
    const changes = r => !hasLook(r) || (reshape && JSON.stringify(reshaped(r)) !== JSON.stringify(freeRequest(r.userData.source.added.generated)[kind]));
    const targets = lookTargets(root, kind).filter(changes);
    if (!targets.length) return;
    // (the looks the new faces show read first: their donors' materials draw them)
    if (reshape) {
      try { await Promise.all(targets.flatMap(r => faceLooks(reshaped(r)).map(f => faceTemplate(f.look)))); }
      catch (error) { flashHint(`${look.name} can't be used: ${error.message}`); return; }
    }
    // (plain: each in its kind's default look's shape, a slab by its own role)
    const lookOf = r => (look.plain ? plainLook(kind, r.userData.source.added.generated[kind]) : look);
    const templates = new Map();
    try {
      for (const r of targets) {
        const l = lookOf(r), k = l.donor ? JSON.stringify(l.donor) : l.id;
        if (!templates.has(k)) templates.set(k, await wallTemplate(l));
      }
    } catch (error) { flashHint(`${look.name} can't be used: ${error.message}`); return; }
    // each made again in the look where it stands, with its own numbers: one undo step for them all
    const entries = targets.map(r => {
      const had = r.userData.source.added.generated, gen = reshape ? freeRequest(had) : had, state = wallState(r), l = lookOf(r);
      const template = templates.get(l.donor ? JSON.stringify(l.donor) : l.id);
      let numbers = reshape ? reshaped(r) : { ...gen[kind] };
      if (l.donor) numbers.look = { ...l.donor }; else if (l.id === defaults[kind]) delete numbers.look; else numbers.look = l.id;
      if (isFree(gen)) {
        // (a free-form piece keeps its extents and its form: its look and `plain` change, nothing else; plain, a wall
        // shows no other look on its faces either)
        delete numbers.plain;
        // A plain upper floor keeps its floor identifier above. Without it a slab defaults to a roof.
        if (look.plain) { numbers.plain = true; delete numbers.sides; delete numbers.materials; }
        const was = stateOfRoot(r.userData), broken = { ...(gen.blasts ? { blasts: gen.blasts, ...(gen.breaksFurther ? { breaksFurther: true } : {}) } : {}),
                                                     ...(gen.breaksInBattle === true ? { breaksInBattle: true } : {}),
                                                     ...(gen.posts === false ? { posts: false } : {}) };
        return { source: template, matrix: movedMatrix(template, state.location, state.rotation),
                 state: { ...was, generated: { kind: gen.kind, version: gen.version, [kind]: numbers, ...broken } } };
      }
      if (kind === 'wall') {
        // (a look of another height: one storey if it was and the new look can be, else the look's own, and the openings
        // under its face's top)
        // (and on its bottom: openingsInLook)
        const { storeys: _, ...rest } = openingsInLook(gen[kind], numbers);
        numbers = withStoreys(rest, storeysInLook(gen[kind], rest)).wall;
      }
      // (its flags, tint, blasts, Breaks in battle and posts turned off stay with it: only its look changes;
      // piece_records.js)
      const was = stateOfRoot(r.userData), broken = { ...(gen.blasts ? { blasts: gen.blasts, ...(gen.breaksFurther ? { breaksFurther: true } : {}) } : {}),
                                                   ...(gen.breaksInBattle === true ? { breaksInBattle: true } : {}),
                                                   ...(gen.posts === false ? { posts: false } : {}) };
      return { source: template, matrix: movedMatrix(template, state.location, state.rotation),
               state: { ...was, generated: { ...madeRequest(gen.kind, l, numbers, Boolean(look.plain)), ...broken } } };
    });
    if (entries.some(e => e.state.surfacePaint && (!paintTarget(e.state.generated, e.state.surfacePaint.surfaces[0].palette)
        || (e.state.generated.ground?.look?.material ?? floorPalette(e.state.generated)?.material.game) !== e.state.surfacePaint.surfaces[0].palette.material.game))) {
      flashHint(PAINT_CHANGE);
      return;
    }
    // (only the pieces made again are deleted, not the rest of their locked group; pieces of one group, a room's,
    // take their places in it)
    const keys = targets.map(r => memberOf(r.userData.source)), held = groupIndex.get(keys[0]);
    const regroup = Boolean(held) && keys.every(k => groupIndex.get(k) === held);
    // The new pieces are made first (their meshes asked of the server), nothing changed meanwhile. Then, in one go after
    // that one wait, the old ones are deleted, the new ones placed and the group mended, joined as one undo step: nothing
    // done during the wait is joined to it, and a mesh that can't be had, or a piece changed meanwhile, leaves
    // everything as it was (review finding 30).
    const poses = targets.map(r => r.matrix.clone());
    const pasted = await pasteSnapshot({ entries, pivotIndex: Math.max(0, targets.indexOf(root)), name: look.name }, new THREE.Matrix4(), null, {
      whole: true, replace: targets,
      first: () => {
        if (targets.some((r, k) => roots.get(r.userData.source.id) !== r || r.userData.deleted || !r.matrix.equals(poses[k]))) return false;
        gizmo.setSelection(targets.map(r => r.userData.source.id));
        deleteNow(true, targets);
        return true;
      } });
    if (pasted.stopped) { flashHint(`${targets.length > 1 ? 'They' : 'It'} changed while the new look was made: choose ${look.name} again`); return; }
    if (pasted.lost) { flashHint(`${look.name} can't be used: ${plural(pasted.lost, 'piece')} in it could not be drawn (${pasted.why}); nothing changed`); return; }
    if (regroup) {
      const made = gizmo.picks().ids.map(id => roots.get(id)).filter(Boolean);
      changeGroups(next => {
        const g = next.get(held.id);
        if (!g) return;
        for (const k of keys) g.members.delete(k);
        for (const r of made) g.members.set(memberOf(r.userData.source), memberRecord(r.userData.source));
      });
    }
    gizmo.joinLast(regroup ? 3 : 2);
    const many = { wall: 'walls', slab: 'floors and roofs', ground: 'ground pieces' }[kind];
    flashHint(`${targets.length > 1 ? `${targets.length} ${many} now` : 'Now'} ${look.plain ? 'plain: the Build makes them in their kind\'s default look until one is chosen'
      : words ?? look.name.toLowerCase()} · Ctrl+Z puts the old ${targets.length > 1 ? 'ones' : 'one'} back`);
  }
  // ---- a made wall's faces (the wall faces from any look plan; wall_faces.js is the pure part)
  // The donor of a look a face shows, as a template (made_handles.js wallTemplate: this map's piece, or one read from its
  // home map), kept in faceTemplates for the drawing (made_free.js freeShape, made_handles.js applyWall). Its catalogue
  // entry's placing.
  async function faceTemplate(look) {
    if (faceTemplates.has(look.mesh)) return faceTemplates.get(look.mesh);
    const list = await loadLooks('wall'), entry = list.byKey.get(lookKey('wall', look.mesh));
    if (!entry) throw Error(`its look ${short(look.mesh)} is in no catalogue of the editor`);
    const template = await wallTemplate(lookFromEntry('wall', entry));
    faceTemplates.set(look.mesh, template);
    return template;
  }
  // The donors of the faces' looks some added records show (a project opened: document_state.js applyState), read
  // before the records are drawn. Gives what could not be had, as sentences.
  async function loadFaceTemplates(added) {
    const looks = new Map();
    for (const e of added ?? []) {
      const g = e.generated;
      if (g?.kind === 'fracWall' && isFree(g)) for (const f of faceLooks(g.wall)) looks.set(f.look.mesh, f.look);
    }
    const failed = [];
    await Promise.all([...looks.values()].map(look => faceTemplate(look)
      .catch(error => failed.push(`A wall's face in ${short(look.mesh)} can't be drawn in its look (${error.message})`))));
    return failed;
  }
  // A face's look the drawing wants and hasn't (scene_pieces.js madeShapeOf: a prefab placed, a piece pasted): read
  // once, then the walls that show it drawn again.
  const facesAsked = new Set();
  function wantFaceTemplate(look) {
    if (facesAsked.has(look.mesh) || faceTemplates.has(look.mesh)) return;
    facesAsked.add(look.mesh);
    faceTemplate(look).then(() => {
      for (const r of roots.values()) {
        const g = r.userData.source.added?.generated;
        if (!r.userData.deleted && g?.kind === 'fracWall' && isFree(g) && faceLooks(g.wall).some(f => f.look.mesh === look.mesh)) applyWall(r, wallState(r));
      }
    }, error => flashHint(`A wall's face can't be drawn in its look: ${error.message}`)).finally(() => facesAsked.delete(look.mesh));
  }
  /** Face X of a made wall (and the walls a look change takes with it: lookTargets) shows `side` of `look` (lookFromEntry's,
   *  from the picker or the eyedropper), in one undo step: face A's look is the wall's own, so a new one makes the walls
   *  again in it, face B keeping what it showed (wall_faces.js withBody); face B's is set on the walls as they are. */
  //  `dropZones` (a whole look chosen where the picker offers materials too, the asset library plan 12.2): the face's
  //  surface and band its new look's own, the game materials they named taken out (zone_rows.js withoutFaceZones).
  async function setWallFace(root, X, look, side, { dropZones = false } = {}) {
    const words = `face ${X === 'A' ? 1 : 2} ${look.name.toLowerCase()}, ${faceWords(catalogued('wall', look.donor), side) || `side ${side}`}`;
    const drop = n => (dropZones ? withoutFaceZones(n, X) : n);
    if (X === 'A') {
      // (the old look, written for face B where it showed it: at the measurer version the catalogue was read at)
      const measure = donorLook('wall', { mesh: WALL_LOOKS[0].mesh }).measure;
      await setMadeLook(root, 'wall', look, { reshape: (n, plain) => drop(withBody(n, look.donor, side, { plain, measure })), words });
      return;
    }
    await changeFaces(root, n => drop(withFace(n, 'B', look.donor, side)), `Its ${words}`);
  }
  /** The matching face of face X (wall_faces.js matchedFace: the other side of the look the other face shows), on the
   *  wall and the walls a look change takes with it, one undo step; face A matching a face B of another look takes that
   *  look (setWallFace). */
  async function matchFace(root, X) {
    const g = freeRequest(root.userData.source.added.generated), m = matchedFace(g.wall, X);
    if (!m) { flashHint(`Face ${X === 'A' ? 1 : 2} matches face ${X === 'A' ? 2 : 1} already`); return; }
    if (m.look) {
      const entry = (await loadLooks('wall')).byKey.get(lookKey('wall', m.look.mesh));
      if (!entry) { flashHint("The other face's look is in no catalogue the editor has read"); return; }
      await setWallFace(root, 'A', lookFromEntry('wall', entry), other(faceOf(g.wall, 'B').side));
      return;
    }
    await changeFaces(root, n => matchedFace(n, X)?.wall ?? n, `Face ${X === 'A' ? 1 : 2} matches face ${X === 'A' ? 2 : 1}`);
  }
  // A change of the walls' faces that keeps their looks: each wall's free-form numbers `reshape`d (the wall and those a
  // look change takes, lookTargets), the looks they now show read first (their faces' and their trims': faceLooks),
  // one undo step; a face's Trims line's changes too (zone_rows_wiring.js).
  async function changeFaces(root, reshape, words) {
    const targets = lookTargets(root, 'wall').map(r => {
      const before = wallState(r), g = freeRequest(before.generated);
      return { r, before, after: { ...before, generated: { ...g, wall: reshape(g.wall) } } };
    }).filter(t => JSON.stringify(t.after.generated) !== JSON.stringify(t.before.generated));
    if (!targets.length) return;
    try { await Promise.all(targets.flatMap(t => faceLooks(t.after.generated.wall).map(f => faceTemplate(f.look)))); }
    catch (error) { flashHint(`It can't be shown: ${error.message}`); return; }
    for (const t of targets) setWall(t.r, t.after, t.before);
    gizmo.joinLast(targets.length);
    flashHint(`${words}${targets.length > 1 ? ` (${targets.length} walls)` : ''} · Ctrl+Z puts it back`);
  }
  // A game look supplies the base under any materials already applied. A saved look supplies its own materials too.
  const lookWords = { wall: 'Set faces, trims and body together', slab: 'Set top, edges and underside', ground: 'Use a game terrain preset' };
  function lookRow(kind, g, name, tool, onMaterials) {
    const plain = isPlain(g), el = $(`${kind}LookName`);
    el.textContent = plain ? 'Look: none chosen' : `Look: ${name}`;
    el.title = name;
    el.closest('.lookrow').hidden = plain;
    const button = $(`${kind}LookChange`), custom = !plain && namedZones(g).length > 0;
    $(`${kind}Scope`).textContent = custom ? 'Game looks keep your materials' : lookWords[kind];
    button.disabled = !tool;
    button.onclick = () => {
      const root = madeRoot(selected);
      if (!root) return;
      const wall = kind === 'wall';
      const lookScope = custom ? (wall ? 'Game looks keep your materials. Saved looks replace them.' : 'Keeps your applied materials') : null;
      openLookPicker(kind, { onChoose: look => setMadeLook(root, kind, look), current: madeLookKey(root, kind), onMaterials, lookScope,
                             saved: wall ? savedSide(root) : null, sample: g.ground?.shape ?? null });
    };
    $(`${kind}LookPlain`).disabled = !tool || plain;
  }
  for (const kind of ['wall', 'slab', 'ground'])
    $(`${kind}LookPlain`).onclick = () => { const root = madeRoot(selected); if (root) setMadeLook(root, kind, plainLook(kind, root.userData.source.added.generated[kind])); };

  return { changeWallFaces: changeFaces, closeLookPicker, faceTemplate, loadFaceTemplates, lookPickAt, lookRow, lookTargets, matchFace,
           openLookPicker, prepareSample, samplePainter, setMadeLook, setWallFace, startLookPick, stopLookPick, storedLook, wantFaceTemplate };
}
