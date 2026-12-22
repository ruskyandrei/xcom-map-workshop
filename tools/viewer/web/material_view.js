// The material view (the asset library plan, 10.6 and section 40's answers 1 and 9; mock 5B; stage L4b): a material
// made from the user's pictures open as a document of its own, in the asset view's frame (asset_view.js `frame`: the
// map put aside and back, its stage, floor and light), the header's second button reading "Material · <name>". Pictures
// dropped on the editor, on the Open window's Assets side or chosen by its Import… open it at once as a draft not saved:
// - the stage (material_stage.js): a wall panel with its foot band, a floor's patch and a ground patch in the material,
//   drawn in the Look the dock shows as the Build writes it (the draft's page record: material_writes.py), lit by the
//   asset view's light (Stage or As in map, T turns the stage's sun; Game camera, C); one repeat's box on each sample,
//   its white dot sizing the repeat under the Snap setting (Snap off: continuous; nothing rounded);
// - the panel: the name, tags and Save; what the editor read of the pictures (each file's role and why, each refusal
//   with its remedy, what was left out: material_reading.py, never a second rule here); the uses that work, said, not
//   chosen; the pictures, each slot a drop target with its picture, its line, its sizes with what each costs a map, a
//   normal map's green, and Clear for an optional one; the values (the surface, shine, glow strength and tint); the
//   repeat (its numbers, Keep its shape, how it repeats: both ways, or along and fitted once up); the test light; the
//   weight; the notes (licence, credits, where it came from);
// - the header's Material menu: Save (Ctrl+S), Save as new…, Export, Close; every edit one undo step (Ctrl+Z, Ctrl+Y),
//   the header's chip "•" while it is not saved, and leaving asked first (a draft not saved is not kept: the question
//   says so).
// While it is open the map's keys, picks and views stand aside (editor_state.js assetOpen, as the asset view's).
//
// createMaterialView takes what it needs of app.js as one argument object; app.js's draw loop calls tick() each frame.
// Its own state is the document open (doc).
import * as THREE from 'three';
import { draftMaterial, dropPicture, materialFileAddress, readMaterial, readPictures, saveMaterial, saveNewMaterial,
         uploadPicture } from './asset_api.js';
import { exportAsset } from './asset_library.js';
import { BAND, SAMPLES, SAMPLES_BOX, createMaterialStage } from './material_stage.js';
import { MAPPINGS, ROLES, ROLE_TIPS, ROLE_WORDS, SIZE_KEY, batchRefusal, changesOf, dirtyOf, drawnKey, editFromReading, editFromRecord,
         greenWords, hexTint, isPicture, pictureLine, readingRows, repeatDragged, repeatTyped, repeatWords, requestOf, sizeChoices, tintHex,
         usesLine, usesShort, valueTyped, weightWords, withPicture, withoutPicture, framedView } from './material_view_rules.js';
import { data, setMaterialOpen, snapMode } from './editor_state.js';
import { fitZoom, gameCameraPose } from './game_camera.js';
import { stepWords, stepsOf } from './snap_steps.js';
import { askLeave, modalOpen } from './modal.js';
import { commitTyping, fieldKey, typingIn } from './view_keys.js';

const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };
const P = (x, y, z) => new THREE.Vector3(x, z, y);
// the keys the map's own handlers keep while a material is open: the camera's and the Look (K)
const PASS = new Set(['w', 'a', 's', 'd', 'q', 'e', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright', 'shift', 'control', 'alt', 'k', 'pageup', 'pagedown']);
const when = iso => (iso ? new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }) : '');
const MARKS = { ok: '✓', warn: '!', none: '–', bad: '✕' };
const SURFACE_WORDS = { stone: 'Stone', brick: 'Brick', plaster: 'Plaster', concrete: 'Concrete', tile: 'Tiles', sand: 'Sand', dirt: 'Dirt',
                        grass: 'Grass', gravel: 'Gravel', snow: 'Snow', metal: 'Metal', wood: 'Wood', glass: 'Glass', water: 'Water',
                        cloth: 'Cloth', plastic: 'Plastic' };

export function createMaterialView({ $, frame, camera, controls, renderer, viewport, projector, flashHint, banner, showPop, mapName,
                                      material, materialCache, materialKey, track, closeModel, importer, lightButton, onSaved = () => {} }) {
  let doc = null, saving = false, drag = null, hover = null, cameraTurn = -1, lookBefore = null;
  const stage = createMaterialStage({ stage: frame.stage, camera, projector, material, materialCache, materialKey, track });
  const objectUrls = new Map();       // upload token -> an object URL of the file sent (its picture in the panel)
  // Pictures sent let go on the server, and their object URLs revoked (KB-191: every way out of a batch, a slot's drop,
  // a document closed or replaced lets go what it sent; `keepalive` as the page itself goes)
  function letGo(tokens, keepalive = false) {
    for (const token of tokens ?? []) {
      void dropPicture(token, keepalive);
      const url = objectUrls.get(token);
      if (url) { URL.revokeObjectURL(url); objectUrls.delete(token); }
    }
  }

  // ---- the page record drawn: the draft's (asked again when what its textures are made from changes) or the saved one's
  function register(page) {
    if (!data) return;
    for (const [k, t] of Object.entries(page.textures ?? {})) data.textures[k] ??= { ...t };
    for (const [k, m] of Object.entries(page.materials ?? {})) data.materials[k] ??= m;
  }
  async function redraw() {
    if (!doc) return;
    const key = drawnKey(doc.edit), d = doc;
    stage.draw({ repeat: doc.edit.repeat, mapping: doc.edit.mapping });
    if (key === d.drawnKey) return;
    d.drawnKey = key;
    const token = d.drawToken = {};
    let page = null, error = null;
    try {
      page = !doc.aid || dirtyOf(doc.base, doc.edit) || !doc.saved
        ? await draftMaterial(requestOf(doc.edit, doc.aid ? { id: doc.aid, revision: doc.saved.revision } : null))
        : doc.saved;
    } catch (e) { error = e; }
    if (doc !== d || d.drawToken !== token) return;
    if (error) {
      d.drawError = error.body?.remedy ? `${error.message} ${error.body.remedy}` : error.message;
      render();
      return;
    }
    d.drawError = null;
    d.page = page;
    register(page);
    stage.draw({ id: page.material, repeat: d.edit.repeat, mapping: d.edit.mapping });
    frame.stageLight.askShadows();        // (the samples drawn: the sun's shadow map drawn again over them)
    render();
  }

  // ---- opening: a draft from pictures, or a saved material
  /** Pictures dropped or chosen (a FileList or array of File): sent, read together, and opened as a draft not saved
   *  (or, while a material is open, put on it by their roles, one undo step). */
  async function openPictures(files) {
    const list = [...files].filter(isPicture);
    if (!list.length) return false;
    if (modalOpen()) return false;
    // (more than the server reads together: none sent, the limit said)
    const many = batchRefusal(list.length);
    if (many) { banner(many); return false; }
    if (!doc && !await closeModel()) return false;
    flashHint(`Reading ${list.length === 1 ? list[0].name : `${list.length} pictures`}…`);
    const sent = [];
    try {
      for (const file of list) {
        const up = await uploadPicture(file).done;
        objectUrls.set(up.upload, URL.createObjectURL(file));
        sent.push(up.upload);
      }
    } catch (e) {
      letGo(sent);
      banner(`${list.length === 1 ? list[0].name : 'The pictures'} could not be sent: ${e.message}${e.body?.remedy ? ` ${e.body.remedy}` : ''}`);
      return false;
    }
    let reading;
    try { reading = await readPictures(sent); } catch (e) {
      letGo(sent);
      banner(`The pictures could not be read: ${e.message}${e.body?.remedy ? ` ${e.body.remedy}` : ''}`);
      return false;
    }
    // (a picture no role takes is let go at once: what was read of it stays in the panel's rows)
    const taken = sent.filter(t => Object.values(reading.roles ?? {}).includes(t));
    letGo(sent.filter(t => !taken.includes(t)));
    if (doc) { doc.uploads.push(...taken); addRead(reading); return true; }
    if (!reading.roles?.colour) {
      // (no colour picture: nothing opens; what was read is said, each refusal with its remedy)
      const why = readingRows(reading).map(r => `${r.what}: ${r.words}`).join(' · ');
      banner(`No material made: a material needs a colour picture. ${why}`);
      letGo(taken);
      return false;
    }
    start({ aid: null, saved: null, base: null, edit: editFromReading(reading), reading, uploads: taken });
    flashHint(`${doc.edit.name}: a draft, not saved · Save (Ctrl+S) keeps it in your library`);
    return true;
  }
  // a reading's pictures put on the open material by their roles (one undo step)
  function addRead(reading) {
    const roles = Object.entries(reading.roles ?? {});
    doc.reading = reading;
    doc.open.Reading = true;
    if (!roles.length) { render(); flashHint('Nothing taken: see what was read, at the top of the panel'); return; }
    edit(e => roles.reduce((x, [role, key]) => withPicture(x, role, reading.rows.find(r => r.key === key), reading), e),
         `${roles.map(([r]) => ROLE_WORDS[r]).join(', ')} taken`);
  }
  /** A saved material opened (the Assets side's Open, `mapmaker shots asset`). */
  async function open(aid) {
    if (modalOpen()) return false;
    if (doc && doc.aid !== aid && !await leave('opening another material')) return false;
    if (!doc && !await closeModel()) return false;
    let page;
    try { page = await readMaterial(aid); } catch (e) { banner(`${aid} can't be opened: ${e.message}`); return false; }
    start({ aid, saved: page, base: editFromRecord(page), edit: editFromRecord(page), reading: null, uploads: [], page });
    return true;
  }
  function start({ aid, saved, base, edit: e, reading, uploads, page = null }) {
    const fresh = !doc;
    // (the document it replaces lets go what it sent: after a save the server has let go those saved, the rest too)
    if (doc) letGo(doc.uploads.filter(t => !uploads.includes(t)));
    if (fresh) {
      frame.enter('material');
      lookBefore = $('lighting').value;
      if (lookBefore !== 'game') $('lighting').querySelector('[data-value="game"]')?.click();
    }
    setMaterialOpen(true);
    if (fresh) lightButton();
    doc = { aid, saved, base, edit: structuredClone(e), undo: [], redo: [], reading, uploads, page, open: { Reading: Boolean(reading), Pictures: true },
            drawnKey: null, drawToken: null, drawError: null, refusals: {} };
    frame.buildFloor(SAMPLES_BOX);
    frame.stageLight.opened(SAMPLES_BOX);
    stage.show(true);
    if (page) { register(page); doc.drawnKey = drawnKey(doc.edit); stage.draw({ id: page.material, repeat: doc.edit.repeat, mapping: doc.edit.mapping }); frame.stageLight.askShadows(); }
    else void redraw();
    if (fresh) frameSamples();
    render();
  }
  // Frame (F): the samples from above at the side, fitted to the part of the view the panel leaves (framedView)
  function frameSamples() {
    camera.fov = frame.fov; cameraTurn = -1;
    const b = SAMPLES_BOX, centre = P((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, 120);
    const way = new THREE.Vector3(0.55, 0.62, 1).normalize();
    controls.target.copy(centre);
    camera.position.copy(centre).addScaledVector(way, 1150);
    camera.near = 2; camera.updateProjectionMatrix();
    controls.update(); camera.updateMatrixWorld(true);
    const right = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 0), upward = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 1);
    const corners = [];
    for (const x of [b[0], b[3]]) for (const y of [b[1], b[4]]) for (const z of [b[2], b[5]]) {
      const d = P(x, y, z).sub(centre);
      corners.push([d.dot(right), d.dot(way), d.dot(upward)]);
    }
    const view = viewport.getBoundingClientRect(), panel = $('assetPanel');
    const covered = panel && !panel.hidden && getComputedStyle(panel).visibility !== 'hidden'
      ? Math.max(0, view.right - panel.getBoundingClientRect().left) : 0;
    const { distance, shift } = framedView({ width: view.width, covered, fov: camera.fov, aspect: camera.aspect, corners, least: 1150 });
    controls.target.copy(centre).addScaledVector(right, shift);
    camera.position.copy(centre).addScaledVector(way, distance).addScaledVector(right, shift);
    controls.update();
  }
  /** The camera near one sample (`mapmaker shots asset`'s near pictures): 'wall' (square to its face), 'floor' or
   *  'ground' (from above, leaning), the editor's own field of view; null for another name or no material open. */
  function closeOn(name) {
    const s = SAMPLES[name];
    if (!doc || !s) return null;
    const wall = name === 'wall';
    const c = [(s.x0 + s.x1) / 2, wall ? s.y1 : (s.y0 + s.y1) / 2, wall ? (s.z0 + s.z1) / 2 : s.z1];
    const span = wall ? Math.max(s.x1 - s.x0, s.z1 - s.z0) : Math.max(s.x1 - s.x0, s.y1 - s.y0);
    const dist = span / 2 / Math.tan(frame.fov * Math.PI / 360) * 1.2;
    const way = new THREE.Vector3(...(wall ? [0, 0.12, 1] : [0.2, 1, 0.5])).normalize();     // (the view's axes: x, up, y)
    camera.fov = frame.fov; camera.near = 2; camera.updateProjectionMatrix(); cameraTurn = -1;
    controls.target.copy(P(...c));
    camera.position.copy(P(...c)).addScaledVector(way, dist);
    controls.update();
    return { sample: name, fov: camera.fov, eye: camera.position.toArray(), target: controls.target.toArray() };
  }
  function gameCamera(at = null) {
    if (!doc) return null;
    const b = SAMPLES_BOX;
    cameraTurn = at?.turn !== undefined ? ((at.turn % 8) + 8) % 8 : (cameraTurn + 1) % 8;
    const radius = Math.hypot(b[3] - b[0], b[4] - b[1], b[5] - b[2]) / 2;
    const zoom = at?.zoom === 'fit' ? fitZoom(radius) : at?.zoom ?? 1;
    const pose = gameCameraPose([(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, 0], { turn: cameraTurn, zoom, aspect: camera.aspect });
    camera.fov = pose.fov; camera.near = 2; camera.updateProjectionMatrix();
    camera.position.set(...pose.eye); controls.target.set(...pose.target); controls.update();
    flashHint(`Game camera: the battle camera's view, ${Math.round(pose.fov)}° high, turn ${cameraTurn * 45}° · C turns it, F frames the samples`);
    return { turn: cameraTurn, ...pose };
  }

  // ---- the edit: its undo steps, the stage and the panel drawn again
  function edit(change, label = null) {
    if (!doc) return;
    doc.undo.push(structuredClone(doc.edit)); doc.redo = [];
    doc.edit = change(structuredClone(doc.edit));
    changed(label);
  }
  function changed(label = null) {
    if (label) flashHint(label);
    void redraw();
    render();
  }
  function undo(back) {
    if (!doc) return;
    const from = back ? doc.undo : doc.redo, to = back ? doc.redo : doc.undo;
    if (!from.length) { flashHint(back ? 'Nothing to undo in this material' : 'Nothing to redo in this material'); return; }
    to.push(structuredClone(doc.edit));
    doc.edit = from.pop();
    changed(back ? 'Undone' : 'Redone');
  }

  // ---- a picture for one slot: dropped on it or chosen by its button
  const chooser = el('input', { type: 'file', accept: 'image/*,.tga,.dds', hidden: true });
  document.body.append(chooser);
  function choosePicture(role) {
    chooser.value = '';
    chooser.multiple = false;
    chooser.onchange = () => { const f = chooser.files[0]; if (f) void putPicture(role, f); };
    chooser.click();
  }
  async function putPicture(role, file) {
    if (!doc) return;
    const d = doc;
    let up, reading;
    try {
      up = await uploadPicture(file).done;
      objectUrls.set(up.upload, URL.createObjectURL(file));
      reading = await readPictures([up.upload]);
    } catch (e) {
      if (up) letGo([up.upload]);
      d.refusals[role] = { what: file.name, words: e.message, remedy: e.body?.remedy ?? null };
      render();
      return;
    }
    if (doc !== d) { letGo([up.upload]); return; }
    const row = reading.rows[0];
    if (row.refused) { letGo([up.upload]); d.refusals[role] = { what: row.fileName, words: row.refused.words, remedy: row.refused.remedy }; render(); return; }
    d.uploads.push(up.upload);
    delete d.refusals[role];
    // (the slot says the role: the reading's guess of the green and of a roughness picture kept)
    const picked = { ...row, why: row.role === role ? row.why : `dropped on its ${ROLE_WORDS[role].toLowerCase()} slot`, by: row.role === role ? row.by : 'given' };
    edit(e => withPicture(e, role, picked, reading), `${ROLE_WORDS[role]}: ${row.fileName}`);
  }

  // ---- the panel (design 5B: the asset view's inspector, its folds)
  const fold = (name, value, open, ...body) => {
    const det = el('details', { className: 'fold assetfold', open });
    det.append(el('summary', {}, el('span', { className: 'headname', textContent: name }), el('span', { className: 'foldval', textContent: value })), ...body);
    det.ontoggle = () => { if (doc) doc.open[name] = det.open; };
    return det;
  };
  const segOf = (options, value, onPick) => el('div', { className: 'seg' }, ...options.map(([v, label, title]) => {
    const b = el('button', { type: 'button', textContent: label, className: v === value ? 'on' : '', title: title ?? '' });
    b.setAttribute('aria-pressed', String(v === value));
    b.onclick = () => { if (v !== value) onPick(v); };
    return b;
  }));
  const pictureSrc = p => (p.upload ? objectUrls.get(p.upload) : doc.aid && p.sha256 ? materialFileAddress(doc.aid, p.fileName, p.sha256) : null);
  function render() {
    if (!doc) return;
    const e = doc.edit, page = doc.page, dirty = dirtyOf(doc.base, e), panel = $('assetPanel');
    $('materialTitle').textContent = `${e.name}${dirty ? ' •' : ''}`;
    $('editUndo').hidden = $('editRedo').hidden = false;
    $('editUndo').disabled = !doc.undo.length; $('editRedo').disabled = !doc.redo.length;
    // the head: its name, what it is, its tags and Save
    const nameInput = el('input', { type: 'text', value: e.name, maxLength: 120, className: 'assetname', spellcheck: false });
    nameInput.setAttribute('aria-label', 'The material\'s name');
    nameInput.onchange = () => { const v = nameInput.value.trim(); if (v && v !== doc.edit.name) edit(x => ({ ...x, name: v }), `Renamed ${v}`); else render(); };
    nameInput.onkeydown = ev => { if (ev.key === 'Enter') { ev.preventDefault(); nameInput.blur(); } };
    const tags = el('div', { className: 'importtags' }, ...e.tags.map(t => {
      const x = el('button', { type: 'button', className: 'icon chipx', textContent: '×', title: `Take the tag ${t} off` });
      x.onclick = () => edit(y => ({ ...y, tags: y.tags.filter(z => z !== t) }), `Tag ${t} taken off`);
      return el('span', { className: 'chip' }, t, x);
    }));
    const add = el('button', { type: 'button', className: 'textbutton', textContent: '+ Tag', title: 'Add a tag' });
    add.onclick = () => {
      const input = el('input', { type: 'text', maxLength: 40, className: 'taginput', placeholder: 'A tag' });
      input.onkeydown = ev => {
        if (ev.key === 'Enter') { ev.preventDefault(); const v = input.value.trim(); if (v && !doc.edit.tags.includes(v)) edit(y => ({ ...y, tags: [...y.tags, v] }), `Tagged ${v}`); else render(); }
        else if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); render(); }
      };
      add.replaceWith(input); input.focus();
    };
    tags.append(add);
    const save = el('button', { type: 'button', className: 'accent', textContent: 'Save',
                                title: doc.aid ? 'Save its changes as its next revision (Ctrl+S)' : 'Keep it in your asset library (Ctrl+S): a draft not saved is not kept' });
    save.disabled = !dirty || saving;
    save.onclick = () => void saveIt();
    const status = doc.aid ? `Material · revision ${doc.saved.revision}${doc.saved.savedAt ? ` of ${when(doc.saved.savedAt)}` : ''}${dirty ? ', changed since' : ''}`
      : 'Material · new, not saved';
    const head = [el('div', { className: 'assethead' }, nameInput, el('div', { className: 'row assetacts' }, save)),
      el('div', { className: 'lightnote', textContent: status })];
    if (doc.drawError) head.push(el('p', { className: 'lightnote warn', textContent: `Not drawn: ${doc.drawError}` }));
    if (page?.approximation) head.push(el('p', { className: 'lightnote', textContent: page.approximation }));
    const folds = [];
    // what was read of the pictures dropped (a draft's first fold, or the last drop's)
    if (doc.reading) {
      const rows = readingRows(doc.reading);
      folds.push(fold('Read from your pictures', `${rows.filter(r => r.mark === 'ok').length} of ${rows.length}`, doc.open.Reading ?? true,
        el('div', { className: 'importfound readrows' }, ...rows.map(r => el('div', { className: `importrow ${r.mark}` },
          el('span', { className: 'mark', textContent: MARKS[r.mark] }), el('span', { className: 'what', textContent: r.what }),
          el('span', { className: 'words', textContent: r.words })))),
        ...(doc.reading.normal ? [el('p', { className: 'lightnote', textContent: `${greenWords(e.normal ?? doc.reading.normal, doc.reading.normal.why)}: change it on the Normal picture below if its bumps look turned inside out.` })] : []),
        ...(doc.reading.notes ?? []).map(n => el('p', { className: 'lightnote warn', textContent: n.words ?? n.message ?? n.code }))));
    }
    // the uses, said (section 40, answer 1: no choice of them)
    const uses = page?.uses ?? [];
    // the pictures: each a slot that takes a drop
    const weight = page?.weight;
    const texture = role => weight?.textures?.find(t => t.role === SIZE_KEY[role]) ?? null;
    const slot = role => {
      const p = e.pictures[role], t = texture(role), refused = doc.refusals[role];
      const box = el('div', { className: `matslot${p ? '' : ' empty'}`, title: ROLE_TIPS[role] });
      box.dataset.role = role;
      const src = p ? pictureSrc(p) : null;
      const thumb = src ? el('img', { className: 'matthumb', src, alt: '', draggable: false }) : el('span', { className: 'matthumb none', textContent: p ? (p.kind ?? '').toUpperCase() : '+' });
      const acts = el('span', { className: 'matslotacts' });
      const word = ROLE_WORDS[role].toLowerCase();
      const pick = el('button', { type: 'button', className: 'icon', innerHTML: '<svg class="i"><use href="#i-folder"/></svg>',
        title: `${p ? 'Replace' : 'Add'} ${word} picture…` });
      pick.setAttribute('aria-label', pick.title);
      pick.onclick = () => choosePicture(role);
      acts.append(pick);
      if (p && role !== 'colour') {
        const clear = el('button', { type: 'button', className: 'icon', innerHTML: '<svg class="i"><use href="#i-trash"/></svg>', title: `Clear: no ${ROLE_WORDS[role].toLowerCase()} picture (one undo step)` });
        clear.setAttribute('aria-label', `Clear the ${ROLE_WORDS[role].toLowerCase()} picture`);
        clear.onclick = () => edit(x => withoutPicture(x, role), `${ROLE_WORDS[role]} cleared`);
        acts.append(clear);
      }
      const name = el('div', { className: 'matslothead' }, el('strong', { textContent: ROLE_WORDS[role] }), acts);
      const lines = [name];
      if (p) box.title = [ROLE_TIPS[role], pictureLine(p, t?.size ?? null, role === 'shine' && e.roughness), p.why].filter(Boolean).join('\n');
      if (!p || role === 'colour' || role === 'shine' && e.roughness) lines.push(el('div', { className: 'lightnote',
        textContent: role === 'colour' ? 'Required' : p ? 'Roughness' : 'Drop a picture here' }));
      box.classList.toggle('optional', !p && role !== 'colour' && !refused);
      if (p && role === 'normal') {
        // (its green: the reading's guess, by its name or the game's DirectX, changed here)
        lines.push(el('div', { className: 'row glowrow' }, el('span', { className: 'lightnote', textContent: 'Green' }),
          segOf([['directx', 'DirectX', 'The game\'s green (Substance, Unreal, most kits\' "DX")'], ['opengl', 'OpenGL', 'Blender\'s green ("GL"): turned once for the game']],
                e.normal?.green ?? 'directx', g => edit(x => ({ ...x, normal: { green: g, by: 'given' } }), `Normal's green: ${g === 'opengl' ? 'OpenGL, turned once' : 'DirectX'}`))));
      }
      if (refused) lines.push(el('div', { className: 'lightnote warn', textContent: `${refused.what}: not read: ${refused.words}.${refused.remedy ? ` ${refused.remedy}.` : ''}` }));
      // (its texture's sizes, each with what it costs: the three largest the picture gives)
      const choices = p && t ? sizeChoices(weight.choices?.[SIZE_KEY[role]], t.size) : [];
      const own = SIZE_KEY[role];
      const first = Object.keys(e.pictures).find(r => SIZE_KEY[r] === own);
      if (choices.length > 1 && first === role) {
        const size = el('select', { className: 'matselect matsize',
          title: [`Built at ${t.size.join(' × ')}`, ...choices.map(c => `${c.size.join(' × ')} · ${c.cost} memory · ${c.disk} on disk`)].join('\n') },
          ...choices.map((c, i) => el('option', { value: String(i), selected: c.on, textContent: `${c.label} px · ${c.cost}` })));
        size.setAttribute('aria-label', `${ROLE_WORDS[role]} texture size`);
        size.onchange = () => {
          const choice = choices[Number(size.value)];
          edit(x => ({ ...x, sizes: { ...x.sizes, [own]: choice.size } }), `${ROLE_WORDS[role]} · ${choice.size.join(' × ')} · ${choice.cost}`);
        };
        acts.prepend(size);
      }
      box.append(thumb, el('div', { className: 'matslotbody' }, ...lines));
      // a picture dropped on the slot: that picture for its role
      box.addEventListener('dragover', ev => { if ([...(ev.dataTransfer?.items ?? [])].some(i => i.kind === 'file')) { ev.preventDefault(); ev.stopPropagation(); box.classList.add('dropping'); } });
      box.addEventListener('dragleave', () => box.classList.remove('dropping'));
      box.addEventListener('drop', ev => {
        ev.preventDefault(); ev.stopPropagation(); box.classList.remove('dropping');
        const f = ev.dataTransfer.files[0];
        if (f) void putPicture(role, f);
      });
      return box;
    };
    const shown = ROLES.filter(r => e.pictures[r] || r === 'colour' || r === 'normal' || (!e.pictures.mask && ['shine', 'metal', 'glow'].includes(r)) || (r === 'mask' && e.pictures.mask));
    const slots = shown.map(slot);
    const pictures = el('div', { className: 'assetfold materialpictures' },
      el('div', { className: 'row' }, el('strong', { textContent: 'Pictures' }),
        el('span', { className: 'chip', textContent: `${shown.filter(role => e.pictures[role]).length} of ${shown.length}` })), ...slots);
    const optional = slots.filter(s => s.classList.contains('optional'));
    if (optional.length) {
      const addPicture = el('select', { className: 'matselect', title: 'Add picture or drop one on a channel' },
        el('option', { textContent: '+ Add picture…', value: '', disabled: true, selected: true }),
        ...optional.map(({ dataset: { role } }) => el('option', { value: role, textContent: ROLE_WORDS[role] })));
      addPicture.setAttribute('aria-label', 'Add picture');
      addPicture.onchange = () => { choosePicture(addPicture.value); addPicture.value = ''; };
      pictures.append(addPicture);
    }
    // the values: the surface, and shine, glow and tint where the record reads them
    const surfaces = Object.keys(page?.surfaces ?? SURFACE_WORDS);
    const surface = el('select', { className: 'matselect', title: 'What it is: the game\'s physical material a surface of it takes (its footsteps, its bullet marks)' },
      ...surfaces.map(s => el('option', { value: s, textContent: `${SURFACE_WORDS[s] ?? s}${page?.surfaces?.[s] ? ` · ${page.surfaces[s]}` : ''}`, selected: s === e.surface })));
    surface.onchange = () => edit(x => ({ ...x, surface: surface.value }), `Surface: ${SURFACE_WORDS[surface.value] ?? surface.value}`);
    const number = (key, value, title) => {
      const input = el('input', { type: 'number', step: 0.05, value: value == null ? '' : String(value), className: 'glowinput', title });
      input.setAttribute('aria-label', key);
      input.onchange = () => {
        const v = valueTyped(key, input.value);
        if (v === (doc.edit.values?.[key] ?? null)) { render(); return; }
        edit(x => ({ ...x, values: { ...x.values, [key]: v } }), v == null ? `${key} as the picture gives it` : `${key} ${v}`);
      };
      input.onkeydown = ev => { if (ev.key === 'Enter') { ev.preventDefault(); input.blur(); } };
      return input;
    };
    const tint = el('input', { type: 'color', value: tintHex(e.values?.tint), className: 'colourinput', title: 'A tint over its colour (white: none)' });
    tint.onchange = () => { const t = hexTint(tint.value); edit(x => ({ ...x, values: { ...x.values, tint: t && t.every(v => v === 1) ? null : t } }), 'Tint'); };
    const glowing = Boolean(e.pictures.glow || e.pictures.mask);
    const shineLine = e.pictures.shine || e.pictures.mask ? 'from its picture' : `shine ${e.values?.shine ?? 0.25}`;
    folds.push(fold('Values', `${SURFACE_WORDS[e.surface] ?? e.surface} · ${shineLine}${glowing ? ` · glow ${e.values?.glow ?? 1}` : ' · no glow'}`, doc.open.Values ?? false,
      el('div', { className: 'row glowrow' }, el('span', { className: 'lightnote', textContent: 'Surface' }), surface),
      ...(e.pictures.shine || e.pictures.mask ? [] : [el('div', { className: 'row glowrow' }, el('span', { className: 'lightnote', textContent: 'Shine (0 to 1)' }),
        number('shine', e.values?.shine ?? null, 'How shiny it is all over, with no shine picture: 0 matt, 1 a mirror (0.25 when left empty)'))]),
      ...(glowing ? [el('div', { className: 'row glowrow' }, el('span', { className: 'lightnote', textContent: 'Glow strength' }),
        number('glow', e.values?.glow ?? null, 'How strongly its glow picture lights it in the game, 0 to 16 (1 when left empty)'))] : []),
      el('div', { className: 'row glowrow' }, el('span', { className: 'lightnote', textContent: 'Tint' }), tint)));
    // the repeat: its numbers, Keep its shape, and how it repeats
    const keep = doc.keepShape ?? true;
    const field = which => {
      const input = el('input', { type: 'number', min: 1, step: 1, value: String(e.repeat[which]), className: 'glowinput' });
      input.setAttribute('aria-label', which ? 'Repeat up, game units' : 'Repeat along, game units');
      input.onchange = () => {
        const r = repeatTyped(doc.edit.repeat, which, input.value, keep);
        if (!r || JSON.stringify(r) === JSON.stringify(doc.edit.repeat)) { render(); return; }
        edit(x => ({ ...x, repeat: r }), `Repeat ${repeatWords(r)}`);
      };
      input.onkeydown = ev => { if (ev.key === 'Enter') { ev.preventDefault(); input.blur(); } };
      return input;
    };
    const keepBox = el('input', { type: 'checkbox', checked: keep });
    keepBox.onchange = () => { doc.keepShape = keepBox.checked; render(); };
    const mapping = MAPPINGS.find(m => m[0] === e.mapping) ?? MAPPINGS[0];
    const repeat = el('div', { className: 'assetfold matrepeat' },
      el('div', { className: 'row', title: `Drag the white dot on a sample (${stepWords(snapMode)})` },
        el('strong', { textContent: 'Repeat' }), el('small', { textContent: repeatWords(e.repeat) })),
      el('div', { className: 'row' }, el('label', { className: 'matlabel' }, 'Along', field(0)),
        el('label', { className: 'matlabel' }, 'Up', field(1)),
        el('label', { className: 'check', title: 'Both values change together when typed or dragged' }, keepBox, ' Link')),
      segOf(MAPPINGS.map(([v, label, title]) => [v, label, title]), e.mapping, m => edit(x => ({ ...x, mapping: m }),
        m === 'along' ? 'Along, fitted once up' : 'Both ways')));
    repeat.title = mapping[2];
    // the test light (the stage light's own part), the weight, the notes
    folds.push(fold('Light', frame.stageLight.mode === 'map' ? `as in ${mapName()}` : 'the stage\'s', doc.open.Light ?? false,
      ...frame.stageLight.panel(el, false)));
    const ww = weightWords(weight);
    folds.push(fold('Weight', ww?.short ?? '…', doc.open.Weight ?? false,
      ...(ww ? [el('p', { className: 'lightnote', textContent: ww.line }),
                el('table', { className: 'weighttable' }, el('tr', {}, el('th', { textContent: 'Part' }), el('th', { textContent: 'On disk' }), el('th', { textContent: 'In game' })),
                   ...ww.rows.map(r => el('tr', {}, el('td', { textContent: r.what }), el('td', { textContent: r.disk }), el('td', { textContent: r.memory }))))]
        : [el('p', { className: 'lightnote', textContent: 'Working it out…' })])));
    const licence = el('input', { type: 'text', value: e.licence ?? '', maxLength: 200, className: 'matfield', placeholder: 'Its licence (CC0, your own…)' });
    licence.setAttribute('aria-label', 'Licence');
    licence.onchange = () => { const v = licence.value.trim() || null; if (v !== (doc.edit.licence ?? null)) edit(x => ({ ...x, licence: v }), 'Licence'); };
    const credits = el('textarea', { value: e.credits ?? '', maxLength: 2000, className: 'matfield', rows: 2, placeholder: 'Who made the pictures, where they came from' });
    credits.setAttribute('aria-label', 'Credits');
    credits.onchange = () => { const v = credits.value.trim() || null; if (v !== (doc.edit.credits ?? null)) edit(x => ({ ...x, credits: v }), 'Credits'); };
    const notes = [...(page?.notes ?? [])].map(n => n.words ?? n.message ?? n.code);
    folds.push(fold('Material details', usesShort(uses), doc.open['Material details'] ?? false,
      tags, el('p', { className: 'lightnote', textContent: usesLine(uses) }),
      el('label', { className: 'matlabel' }, 'Licence', licence), el('label', { className: 'matlabel' }, 'Credits', credits),
      ...(notes.length ? [el('ul', { className: 'notelist' }, ...notes.map(n => el('li', { textContent: n })))] : []),
      el('p', { className: 'lightnote', textContent: doc.aid ? `${doc.aid}${doc.saved.origin?.at ? ` · made ${when(doc.saved.origin.at)}` : ''}` : 'Not in your library until it is saved.' })));
    panel.replaceChildren(...head, ...folds.splice(0, doc.reading ? 1 : 0), repeat, pictures, ...folds);
    renderMenu();
  }

  // ---- the header's Material menu
  function renderMenu() {
    if (!doc) return;
    const dirty = dirtyOf(doc.base, doc.edit);
    $('materialInfo').replaceChildren(el('strong', { textContent: doc.edit.name }),
      el('div', { textContent: doc.aid ? `Revision ${doc.saved.revision}${doc.saved.savedAt ? `, saved ${when(doc.saved.savedAt)}` : ''}${dirty ? ' · changed since' : ''}` : 'New, not saved' }));
    $('materialSave').disabled = !dirty;
    $('materialSaveAs').hidden = !doc.aid;
    $('materialExport').disabled = !doc.aid;
    $('materialCloseTo').textContent = `back to ${mapName()}`;
  }
  $('materialSave').onclick = () => { showPop(null); void saveIt(); };
  $('materialSaveAs').onclick = () => {
    const row = $('materialSaveAsRow');
    row.hidden = false;
    $('materialSaveAsName').value = `${doc.edit.name} copy`;
    $('materialSaveAsName').focus(); $('materialSaveAsName').select();
  };
  $('materialSaveAsOk').onclick = () => {
    const name = $('materialSaveAsName').value.trim();
    if (name) { showPop(null); $('materialSaveAsRow').hidden = true; void saveIt({ asNew: name }); }
  };
  $('materialSaveAsName').onkeydown = e => { e.stopPropagation(); if (e.key === 'Enter') { e.preventDefault(); $('materialSaveAsOk').click(); } };
  $('materialClose').onclick = () => { showPop(null); void close(); };
  $('materialExport').onclick = async () => {
    showPop(null);
    if (!doc?.aid) return;
    if (dirtyOf(doc.base, doc.edit)) flashHint('The bundle holds the material as saved, without the changes not saved yet');
    try { flashHint(`Exported ${await exportAsset('material', doc.aid)}`); } catch (e) { flashHint(`Not exported: ${e.message}`); }
  };

  // ---- saving: a draft as a new material; a saved one's changes at the revision they were made on
  async function saveIt({ asNew = null, over = null } = {}) {
    if (!doc || saving) return false;
    const d = doc, name = d.edit.name;
    if (d.aid && !asNew && !dirtyOf(d.base, d.edit)) { flashHint('Nothing to save: the material is as saved'); return true; }
    saving = true; render();
    try {
      let saved, body;
      if (!d.aid) {
        const r = requestOf(d.edit);
        body = { pictures: r.pictures, fields: r.fields, name, tags: d.edit.tags, licence: d.edit.licence, credits: d.edit.credits };
        saved = await saveNewMaterial(body);
      } else {
        const c = changesOf(d.base, d.edit);
        body = { expectedRevision: over ?? d.saved.revision, changes: c.changes ?? {}, ...(c.pictures ? { pictures: c.pictures, fields: c.fields } : {}),
                 ...(asNew ? { asNew: { name: asNew } } : {}) };
        saved = await saveMaterial(d.aid, body);
      }
      // (the server let go the pictures the save sent: the document lets go the rest of what it sent as it is replaced)
      const saveSent = Object.values(body.pictures ?? {}).map(p => p.upload).filter(Boolean);
      d.uploads = d.uploads.filter(t => !saveSent.includes(t));
      flashHint(asNew ? `Saved as ${asNew} (a new material)` : d.aid ? `Saved ${name} (revision ${saved.revision})` : `Saved ${name} in your library`);
      onSaved(saved.id);
      if (doc === d) {
        const page = await readMaterial(saved.id);
        const keep = { open: d.open, keepShape: d.keepShape };
        start({ aid: saved.id, saved: page, base: editFromRecord(page), edit: editFromRecord(page), reading: null, uploads: [], page });
        Object.assign(doc, keep);
        render();
      }
      return true;
    } catch (error) {
      if (error.status === 409 && error.body?.code === 'conflict') {
        const revision = error.body.revision;
        banner(`${name} was saved elsewhere (revision ${revision}).`, [['Overwrite it with this', () => saveIt({ over: revision })], ['Open the saved one', () => open(d.aid)]]);
      } else banner(`${name} was not saved: ${error.message}${error.body?.remedy ? ` ${error.body.remedy}` : ''}`);
      return false;
    } finally { saving = false; render(); }
  }

  // ---- the unsaved question (the builder's dialog), and leaving
  async function leave(what) {
    if (!doc || !dirtyOf(doc.base, doc.edit)) return true;
    const answer = await askLeave($, doc.aid ? `Save changes to ${doc.edit.name} before ${what}?`
      : `Save ${doc.edit.name} before ${what}? A draft that is not saved is not kept: its pictures are let go.`);
    if (answer === 'cancel') return false;
    if (answer === 'save') return saveIt();
    return true;
  }
  /** Close: asked first where it is not saved; the map or prefab back as it was. */
  async function close() {
    if (!doc) return true;
    if (!await leave('closing it')) return false;
    closeNow();
    return true;
  }
  function closeNow() {
    if (!doc) return;
    if (drag) endDrag(false);
    // (a draft's pictures not saved let go: the store keeps none of them)
    letGo(doc.uploads);
    for (const url of objectUrls.values()) URL.revokeObjectURL(url);
    objectUrls.clear();
    doc = null;
    stage.show(false);
    frame.stageLight.closed();
    setMaterialOpen(false);
    frame.leave();
    if (lookBefore && lookBefore !== 'game') $('lighting').querySelector(`[data-value="${lookBefore}"]`)?.click();
    lookBefore = null;
  }
  window.addEventListener('beforeunload', e => { if (doc && dirtyOf(doc.base, doc.edit)) e.preventDefault(); });
  // (the page left with a material open: what it sent let go, as Close lets it go; not when it only goes into the
  // back-forward cache, from which it can come back with the material still open)
  window.addEventListener('pagehide', e => { if (doc && !e.persisted) letGo(doc.uploads, true); });

  // ---- the repeat's dot dragged: the repeat sized under the Snap setting
  function startDrag(e) {
    const dot = stage.dotNear(e.clientX, e.clientY);
    if (!dot) return false;
    const rect = renderer.domElement.getBoundingClientRect(), from = stage.planeHit(dot, e.clientX, e.clientY, rect);
    if (!from) return false;
    drag = { dot, from, start: [...doc.edit.repeat], now: [...doc.edit.repeat], pointerId: e.pointerId, rect };
    stage.light(dot);
    controls.enabled = false;
    return true;
  }
  function moveDrag(e) {
    const hit = stage.planeHit(drag.dot, e.clientX, e.clientY, drag.rect);
    if (!hit) return;
    const s = stepsOf(snapMode), wall = drag.dot.userData.which === 'wall';
    drag.now = repeatDragged(drag.start, [hit[0] - drag.from[0], hit[1] - drag.from[1]], [s.across, wall ? s.up : s.across], doc.keepShape ?? true);
    stage.draw({ repeat: drag.now, mapping: doc.edit.mapping });
    frame.hint(`One repeat: ${repeatWords(drag.now)} (${stepWords(snapMode)})`);
  }
  function endDrag(keep) {
    const d = drag;
    drag = null; controls.enabled = true; stage.light(null); frame.hint('');
    if (keep && JSON.stringify(d.now) !== JSON.stringify(d.start)) edit(x => ({ ...x, repeat: d.now }), `Repeat ${repeatWords(d.now)} · Ctrl+Z puts it back`);
    else stage.draw({ repeat: doc.edit.repeat, mapping: doc.edit.mapping });
  }
  viewport.addEventListener('pointerdown', e => {
    if (!doc || e.button !== 0 || !startDrag(e)) return;
    e.stopPropagation(); e.preventDefault();
  }, { capture: true });
  window.addEventListener('pointermove', e => {
    if (!doc) return;
    if (drag) { if (e.pointerId === drag.pointerId) moveDrag(e); return; }
    if (e.buttons || e.target !== renderer.domElement) return;
    const dot = stage.dotNear(e.clientX, e.clientY);
    if (dot !== hover) { hover = dot; stage.light(dot); renderer.domElement.style.cursor = dot ? 'grab' : ''; }
  });
  window.addEventListener('pointerup', e => { if (drag && e.pointerId === drag.pointerId) endDrag(true); });

  // ---- pictures dropped on the view: a draft, or put on the material open by their roles; a model or bundle imported
  const fileDrag = e => [...(e.dataTransfer?.items ?? [])].some(i => i.kind === 'file');
  // Expose every valid channel while files are over the window, including empty optional channels.
  const showTargets = e => {
    if (doc && fileDrag(e) && !modalOpen()) $('assetPanel').classList.add('filedrag');
  };
  const hideTargets = () => $('assetPanel').classList.remove('filedrag');
  window.addEventListener('dragenter', showTargets, true);
  window.addEventListener('dragleave', e => { if (!e.relatedTarget) hideTargets(); }, true);
  window.addEventListener('drop', hideTargets, true);
  window.addEventListener('dragend', hideTargets);
  viewport.addEventListener('dragover', e => { if (fileDrag(e) && !modalOpen()) { e.preventDefault(); e.dataTransfer.dropEffect = 'copy'; } });
  viewport.addEventListener('drop', e => {
    if (!fileDrag(e) || modalOpen()) return;
    e.preventDefault();
    const files = [...e.dataTransfer.files];
    if (files.some(isPicture)) void openPictures(files);
    else if (files[0] && !doc) importer().start(files[0]);
  });

  // ---- the keys while a material is open: its own, the camera's and the Look's; the map's stand aside
  window.addEventListener('keydown', e => {
    if (!doc || modalOpen() || e.defaultPrevented) return;
    const key = e.key.toLowerCase(), ctrl = e.ctrlKey || e.metaKey, typing = typingIn(e);
    const own = () => { e.preventDefault(); e.stopImmediatePropagation(); };
    // (Ctrl+S saves what is being typed, the field committed first; the field's own Ctrl keys are its: view_keys.js)
    if (ctrl && key === 's') { own(); commitTyping(e.target); void saveIt(); return; }
    if (fieldKey(e, key)) return;
    if (ctrl && (key === 'z' || key === 'y')) { own(); undo(key === 'z' && !e.shiftKey); return; }
    if (ctrl && ['o', 'b', 'c', 'v', 'x', 'd', 'a', 'g'].includes(key)) { own(); flashHint('The material is open: Close it (its menu) to work on the map again'); return; }
    if (typing) return;
    if (key === 'escape') { own(); if (drag) endDrag(false); else frame.stageLight.letGo(); return; }
    if (!e.shiftKey && !ctrl && !e.altKey) {
      if (key === 'f') { own(); frameSamples(); return; }
      if (key === 'c') { own(); gameCamera(); return; }
      if (key === 't') { own(); frame.stageLight.pickSun(); return; }
    }
    if (e.shiftKey && key === 'n') { own(); return; }
    if (PASS.has(key) || e.key === 'Shift') return;
    own();
  }, { capture: true });
  // the dock's Frame and Game camera, and the header's Undo and Redo, are this view's while it is open
  $('frame').addEventListener('click', e => { if (!doc) return; e.stopImmediatePropagation(); frameSamples(); }, { capture: true });
  $('gameCamera').addEventListener('click', e => { if (!doc) return; e.stopImmediatePropagation(); gameCamera(); }, { capture: true });
  for (const [id, back] of [['editUndo', true], ['editRedo', false]]) {
    $(id).addEventListener('click', e => { if (!doc) return; e.stopImmediatePropagation(); undo(back); }, { capture: true });
  }
  $('materialBoxes').addEventListener('change', () => { stage.setBoxes($('materialBoxes').checked); });

  return {
    open, openPictures, close, gameCamera, closeOn,
    /** Each frame, before the view is drawn: the dots kept a size on the screen. */
    tick() { if (doc) stage.tick(); },
    get isOpen() { return Boolean(doc); },
    get drawing() { return Boolean(drag) || frame.stageLight.busy; },
    /** For a picture (`mapmaker shots asset`): the repeat boxes and the light's markers put away (true), or back. */
    forPicture(on) { if (!doc) return; stage.setBoxes(!on && $('materialBoxes').checked); frame.stageLight.forPicture(on); },
    /** The test hooks' look at it: the document, its edit, whether it changed, what is drawn. */
    info: () => (doc ? { id: doc.aid, revision: doc.saved?.revision ?? null, edit: structuredClone(doc.edit), dirty: dirtyOf(doc.base, doc.edit),
                         draft: !doc.aid, undo: doc.undo.length, redo: doc.redo.length, reading: doc.reading ? readingRows(doc.reading) : null,
                         page: doc.page ? { material: doc.page.material, uses: doc.page.uses, weight: doc.page.weight } : null,
                         drawError: doc.drawError, refusals: structuredClone(doc.refusals), stage: stage.info(),
                         // (the sun's shadow map over the samples: 'asked' until a frame has drawn it, asset_stage_light.js)
                         shadows: frame.stageLight.info()?.shadows ?? null,
                         drawnNow: Boolean(doc.page) && drawnKey(doc.edit) === doc.drawnKey && stage.info().id === doc.page.material } : null),
    /** The test hooks': the samples' box on the screen, [left, top, right, bottom] (its eight corners projected). */
    samplesOnScreen: () => {
      const b = SAMPLES_BOX, at = [];
      for (const x of [b[0], b[3]]) for (const y of [b[1], b[4]]) for (const z of [b[2], b[5]]) at.push(projector()(P(x, y, z)));
      if (at.some(s => !s)) return null;
      return [Math.min(...at.map(s => s[0])), Math.min(...at.map(s => s[1])), Math.max(...at.map(s => s[0])), Math.max(...at.map(s => s[1]))];
    },
    /** The test hooks': an edit made as the panel makes it (one undo step). */
    edit: (change, label = 'Edited') => edit(x => ({ ...x, ...change }), label),
    undo, save: saveIt, putPicture, closeNow,
    BAND,
  };
}
