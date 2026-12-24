// A made piece's game materials by zone, picked (the asset library plan, 10.3 to 10.5; mock 6A; stage M4): the rows of
// the Wall, Floor and Ground sections and of a room's faces (zone_rows.js is the pure part: which rows, their words),
// the look picker's Materials side for a zone (its list, POST /materials/offer.json: the fitness rule's verdict for the
// kind of piece; its cards' samples drawn in the page's Game look), a choice set on the piece and the pieces a look
// change takes with it in one undo step, Reset, the row picked (editor_state.js zoneActive: the Texture mapping fold
// maps that zone, I takes its material from the view) and the eyedropper's material: the material of the section hit,
// judged by the server for the kind of piece being edited (offered, or why not, in the hint line).
//
// A row's warning repeats what the compiler says of its zone: the server's lowering (POST /materials/zones.json,
// made_zone_wiring.js), never a rule of its own.
//
// Each face's Trims line (stage M3b; wall_body.js is the pure part): As the look, None, or Choose… (the look picker in
// face mode: a side of any look for the face's trims, or on its Materials side a material on them alone), and Reset of
// that material; the Body fold's Fragments choice. Each change is one undo step on the wall and those a look change
// takes with it, drawn by the Build's own mesh.
//
// createZoneRows takes what it needs of app.js and the made pieces' areas as one argument object: the made pieces'
// state and changes, the zones' answers (made_zone_wiring.js), the looks' targets, picker and eyedropper
// (made_looks_wiring.js), the scene's materials for the samples and the pictures' painter.
import * as THREE from 'three';
import { call } from './api.js';
import { short } from './dom_words.js';
import { cachePrefix, data, lookPicker, pieces, roots, selected, setZoneActive, zoneActive, zoneAnswers } from './editor_state.js';
import { catalogued, entryForPiece } from './looks.js';
import { freeRequest, zoneKey } from './made_free.js';
import { namedZones, zoneOf, zoneWords } from './made_materials.js';
import { paintSources } from './paint_materials.js';
import { ON, SAMPLES, sampleUvs } from './material_side.js';
import { cardKey } from './look_picker.js';
import { faceLooks, ownMesh } from './wall_faces.js';
import { FRAGMENT_CHOICES, fragmentsOf, trimsCard, trimsValue, trimsWords, withFragments, withTrims } from './wall_body.js';
import { slabLookOf, WALL_LOOKS } from './walls.js';
import { groundLookOf } from './ground.js';
import { materialZones, pieceZones, withPieceMaterial, withZoneMaterial, zoneNoun, zoneRows } from './zone_rows.js';
import { PAINT_CHANGE, paintTarget } from './surface_paint.js';

const KEY = { fracWall: 'wall', fracSlab: 'slab', ground: 'ground' };
// a sample's box in view units (x along, y up, z out): a wall panel two tiles long, a patch two tiles square
const SAMPLE_BOX = { panel: [-192, 192, -128, 128, -8, 8], patch: [-192, 192, -6, 6, -192, 192] };
const NOT_SCANNED = "The game's materials are not indexed in this cache yet: Cache everything (the Project menu) makes the index once, "
  + 'or `mapmaker looks material --scan`';
const capital = s => `${s[0].toUpperCase()}${s.slice(1)}`;
const pickedPath = row => row.mine ? { asset: row.asset, revision: row.revision } : row.path;
const targetWords = (zone, room) => zone === 'both' ? 'both faces'
  : room ? `its walls' ${zone[0] === 'A' ? 'inside' : 'outside'}` : zoneWords(zone);

export function createZoneRows({ $, changeWallFaces, flashHint, gizmo, lookTargets, madeRoot, material, materialCache, materialKey, mineSample,
                                 openLookPicker, previewMade, select, setMadeLook, setWall, setWallFace, startLookPick, track, wallState, zones }) {
  // ---- the lists (one a kind of piece, read once a page; a failed read asked again)
  const lists = new Map(), names = new Map();
  function offerList(on) {
    if (!lists.has(on)) {
      lists.set(on, call('POST', '/materials/offer.json', { on }).then(a => {
        for (const r of a.rows) names.set(r.path, r.name);
        for (const r of a.mine ?? []) names.set(`asset:${r.asset}`, r.name);
        return a;
      }, error => {
        lists.delete(on);
        throw Object.assign(new Error(error.body?.code === 'materials-not-scanned' ? NOT_SCANNED : error.message), { code: error.body?.code });
      }));
    }
    return lists.get(on);
  }
  /** A material's name in words: the list's, else its path's last part. */
  const nameOf = path => names.get(path) ?? short(path ?? '');
  /** A row's material in words: a material made from pictures by its name (the server's row's label), else nameOf. */
  const rowName = r => (r.asset ? r.row?.label ?? r.asset.asset : nameOf(r.path));

  // ---- a card's sample: a wall panel or a patch in the material, drawn as the page draws it in the Game look
  async function prepareSample(on, row) {
    // (one of the user's materials from pictures: its page record's material, material_cards.js)
    if (row.mine) return mineSample(on, row);
    const { ids } = await zones.materialRecords([row.path]);
    const id = ids[row.path];
    if (!id) return null;
    const [key, tint] = materialKey({}, id);
    track(materialCache, key, () => material(id, tint));
    const mat = await materialCache.get(key);
    const b = SAMPLE_BOX[SAMPLES[on] ?? 'panel'];
    const geometry = new THREE.BoxGeometry(b[1] - b[0], b[3] - b[2], b[5] - b[4]);
    const p = geometry.attributes.position, n = geometry.attributes.normal;
    geometry.setAttribute('uv', new THREE.BufferAttribute(sampleUvs(p.array, n.array, row.tiling === 'tiles' ? row.repeat : null, b), 2));
    geometry.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(4 * p.count).fill(255), 4, true));
    const group = new THREE.Group();
    group.add(new THREE.Mesh(geometry, mat));
    const box = new THREE.Box3().setFromObject(group);
    return { paint: canvas => pieces.paintPicture(group, box, canvas), dispose: () => geometry.dispose() };
  }

  // ---- the piece's zones as its look draws them
  // The zone table of a made piece's look (its catalogue entry's, a look id's) and of the other looks a wall's faces show.
  function zonesOf(kind, n) {
    if (kind === 'fracWall') {
      const own = n.look && typeof n.look === 'object' ? catalogued('wall', n.look) : entryForPiece('wall', WALL_LOOKS[0].mesh);
      const others = Object.fromEntries(faceLooks(n).map(f => [f.look.mesh, catalogued('wall', f.look)?.zones]).filter(([, z]) => z));
      return pieceZones(kind, n, own?.zones ?? null, others, ownMesh(n));
    }
    const look = kind === 'fracSlab' ? slabLookOf(n) : groundLookOf(n);
    const entry = n.look && typeof n.look === 'object' ? catalogued(KEY[kind], n.look) : null;
    return pieceZones(kind, n, entry?.zones ?? null, {}, look?.mesh ?? null);
  }
  // The material id a zone draws in now, at its first slot: the piece's drawn (`own`: its look's own)
  function drawnId(o, slots, own = false) {
    const list = own ? o.lookMaterials ?? o.materials : o.materials;
    return slots?.length ? list?.[slots[0]] ?? null : null;
  }
  // A swatch of a material: its colour texture, small (viewer.py's <texture>.swatch.png), or null
  function swatchUrl(id) {
    const url = data.textures[data.materials[id]?.diffuse]?.url;
    if (!url || !/\.(dds|png)$/i.test(url)) return null;
    const digest = url.match(/^\/materials\/textures\/([^/]+)\.(?:dds|png)$/i)?.[1];
    if (digest) return `/materials/swatches/${digest}.png`;
    return `${url.startsWith('/') ? url : cachePrefix + url}.swatch.png`;
  }
  // The compact material row survives closing the detailed rows. A library material's
  // picture is available by id even before its mesh and slot records finish loading.
  function namedSwatch(root, zone) {
    const o = root.userData.source, g = o.added.generated, ref = zoneOf(g, zone)?.material;
    if (!ref) return null;
    const answer = zoneAnswers.get(zoneKey(g)), row = answer?.rows?.find(r => r.zone === zone);
    if (ref.asset) {
      const key = 'asset:' + ref.asset, label = row?.label, tag = ` (${ref.asset})`;
      const name = (label?.endsWith(tag) ? label.slice(0, -tag.length) : label) ?? names.get(key) ?? ref.asset;
      return { name, key, url: row?.status === 'missing' ? null : `/assets/materials/${encodeURIComponent(ref.asset)}/sample.png` };
    }
    return { name: nameOf(ref.game), key: ref.game, url: swatchUrl(answer?.ids?.[row?.slots?.[0]]) };
  }
  function paintChip(chip, id) {
    const url = id ? swatchUrl(id) : null;
    Object.assign(chip.style, { backgroundImage: url ? `url("${url}")` : '', backgroundSize: url ? 'cover' : '', backgroundPosition: '' });
    chip.classList.remove('trims');
  }

  // ---- the rows
  // A row's parts, made once a kind and zone and kept
  const made = new Map();
  function rowOf(kind, zone) {
    const k = `${kind}|${zone}`;
    if (!made.has(k) && zone.endsWith('.trim')) made.set(k, trimsRowOf(zone));
    if (!made.has(k)) {
      const row = document.createElement('div');
      row.className = 'facerow zonerow';
      row.dataset.zone = zone;
      row.innerHTML = '<span class="facewho"><span class="zonelabel"></span><span class="chip zonechip" hidden></span></span>'
        + '<div class="faceline"><span class="facechip"></span><span class="facetext"><strong class="facename"></strong><small class="facewords"></small></span>'
        + '<button type="button" class="zonechoose">Choose…</button>'
        + '<button type="button" class="textbutton zoneupdate" hidden></button>'
        + '<button type="button" class="icon facereset" aria-label="Reset" hidden><svg class="i"><use href="#i-reset"/></svg></button></div>'
        + '<div class="zonewarn" hidden></div>';
      row.querySelector('.zonechoose').onclick = e => { e.stopPropagation(); e.currentTarget.blur(); chooseZone(zone); };
      row.querySelector('.facereset').onclick = e => { e.stopPropagation(); e.currentTarget.blur(); resetZone(zone); };
      row.querySelector('.zoneupdate').onclick = e => { e.stopPropagation(); e.currentTarget.blur(); void updateZone(zone); };
      row.onclick = () => activate(zone);
      made.set(k, row);
    }
    return made.get(k);
  }
  let shown = null;      // { kind, root, room (a room's walls, or null) }: the piece whose rows are shown
  /** The zone rows of a made piece's section (made_panel.js calls it as it fills the Wall, Floor or Ground section),
   *  with a wall's face rows' surfaces. */
  function zoneSection(root) {
    const o = root.userData.source, kind = o.added.generated.kind;
    shown = { kind, root, room: null };
    if (zoneActive && zoneActive.id !== o.id) setZoneActive(null);
    const box = $(`${KEY[kind]}Box`), rows = rowsOf(root);
    for (const slot of box.querySelectorAll('.zoneslot')) slot.replaceChildren();
    const places = { 'A.band': box.querySelector('.zoneslot[data-after="A"]'), 'B.band': box.querySelector('.zoneslot[data-after="B"]'),
                     top: box.querySelector('.zoneslot[data-after="top"]') };
    places['A.trim'] = places['A.band'];
    places['B.trim'] = places['B.band'];
    const fold = box.querySelector('.zonefold'), foldSlot = fold?.querySelector('.zoneslot');
    let folded = 0;
    for (const r of rows) {
      if (r.zone.endsWith('.surface')) { faceRow($(`wallFace${r.face}`), r, o); continue; }
      const el = rowOf(kind, r.zone);
      if (r.trims) fillTrims(el, r, o); else fillRow(el, r, o);
      if (r.fold && foldSlot) { foldSlot.append(el); folded++; } else places[r.zone]?.append(el);
    }
    if (kind === 'fracWall') for (const X of ['A', 'B']) if (!rows.some(r => r.zone === `${X}.surface`)) clearFace($(`wallFace${X}`));
    if (fold) {
      fold.hidden = !rows.length || !(folded || kind === 'fracWall');
      fold.querySelector('.foldval').textContent = kind === 'fracWall' ? "as face 1's look" : 'as the look';
    }
    if (kind === 'fracWall') fillFragments(box, o);
    light(box);
  }
  /** A room's face rows (made_panel.js's room section): its first wall's faces' surfaces, a choice taking every wall. */
  function zoneRoom(walls) {
    if (!walls?.length) return;
    shown = { kind: 'fracWall', root: walls[0], room: walls };
    for (const r of rowsOf(walls[0]).filter(x => x.zone.endsWith('.surface'))) faceRow($(`roomFace${r.face}`), r, walls[0].userData.source);
  }
  // The rows a made piece shows (none for a plain one)
  function rowsOf(root) {
    const g0 = root.userData.source.added.generated, kind = g0.kind, g = freeRequest(g0), n = g[KEY[kind]];
    if (n.plain) return [];
    return zoneRows(kind, g, zonesOf(kind, n), zoneAnswers.get(zoneKey(g0)) ?? null);
  }
  function light(box) {
    const id = shown?.root.userData.source.id;
    for (const el of box.querySelectorAll('.facerow'))
      el.classList.toggle('on', Boolean(zoneActive) && zoneActive.id === id && el.dataset.zone === zoneActive.zone);
  }
  // A row's swatch, name, words, chip, buttons and warning.
  function fillRow(el, r, o) {
    el.querySelector('.zonelabel').textContent = r.label;
    const chip = el.querySelector('.zonechip');
    chip.hidden = !(r.tag || r.state === 'via');
    chip.textContent = r.state === 'via' ? 'with the surface' : r.tag ?? '';
    chip.title = r.state === 'via' ? `Its face's surface names ${rowName(r)}, which takes the band too: Choose… here gives the band its own` : r.title;
    const id = r.state === 'look' ? drawnId(o, r.slots, true) : drawnId(o, r.row?.slots ?? r.slots);
    paintChip(el.querySelector('.facechip'), id);
    const lookName = id ? nameOf(data.materials[id]?.name) : '';
    el.querySelector('.facename').textContent = r.state === 'look' ? lookName || "its look's own" : rowName(r);
    el.querySelector('.facewords').textContent = r.later ? 'as the look · not set here yet' : r.state === 'named'
      ? (r.asset ? 'your material, from pictures' : 'a game material') : r.state === 'via' ? "as its face's surface" : 'as the look';
    el.title = r.later ? r.laterTitle : `${r.title}${r.path ? `\n${r.path}` : ''}`;
    const choose = el.querySelector('.zonechoose');
    choose.hidden = !r.settable;
    choose.title = `A game material for ${zoneNoun(r.zone)}: the picker's Materials side (I in the view takes one from a surface)`;
    const reset = el.querySelector('.facereset');
    reset.hidden = r.state !== 'named';
    reset.title = `Back to its look's own on ${zoneNoun(r.zone)} (one undo step)`;
    el.classList.toggle('later', r.later);
    updateButton(el, r);
    warnOn(el, r);
  }
  // "Update to revision n": a newer revision of the user's material the zone names, which the asset library holds
  // (the record moved to it only by this, one undo step: the Build takes the library's either way, and says so)
  function updateButton(el, r) {
    let b = el.querySelector('.zoneupdate');
    if (!b && r.newer) {
      b = Object.assign(document.createElement('button'), { type: 'button', className: 'textbutton zoneupdate' });
      b.onclick = e => { e.stopPropagation(); e.currentTarget.blur(); void updateZone(el.dataset.zone); };
      el.querySelector('.faceline')?.append(b);
    }
    if (!b) return;
    b.hidden = !(r.newer && r.state === 'named');
    b.textContent = r.newer ? `Update to revision ${r.newer}` : '';
    b.title = r.newer ? `The asset library holds revision ${r.newer} of ${rowName(r)}; this names revision ${r.asset.revision}. A Build takes the library's either way: Update writes it here (one undo step)` : '';
  }
  function updateZone(zone) {
    const root = shown?.root;
    if (!root) return;
    const r = rowsOf(root).find(x => x.zone === zone);
    if (!r?.asset || !r.newer) return;
    setZoneOn(targetsOf(root, shown.room), zone, { asset: r.asset.asset, revision: r.newer });
  }
  function warnOn(el, r) {
    const warn = el.querySelector('.zonewarn');
    warn.hidden = !r.warn;
    warn.textContent = r.warn ?? '';
    warn.classList.toggle('warn', Boolean(r.row && r.row.status !== 'named'));
  }
  // A wall's or room's face row (made_panel.js fills its look and side): its surface named, its chip, Reset and warning
  function faceRow(el, r, o) {
    el.dataset.zone = r.zone;
    const named = r.state === 'named';
    el.querySelector('.zonechip').hidden = !named;
    const reset = el.querySelector('.facereset');
    reset.hidden = !named;
    reset.title = "Back to its look's own surface and band (one undo step)";
    if (named) {
      el.querySelector('.facename').textContent = rowName(r);
      el.querySelector('.facewords').textContent = `on ${el.dataset.lookName || 'its look'}'s trims`;
      paintChip(el.querySelector('.facechip'), drawnId(o, r.row?.slots ?? r.slots));
      el.title = `${rowName(r)} (${r.asset ? `${r.asset.asset}, from pictures` : r.path}) on its look's trims\n${el.title}`;
    }
    updateButton(el, r);
    warnOn(el, r);
  }
  function clearFace(el) {
    for (const s of ['.zonechip', '.facereset', '.zonewarn']) el.querySelector(s).hidden = true;
  }
  for (const [box, X] of [['wall', 'A'], ['wall', 'B'], ['room', 'A'], ['room', 'B']]) {
    const el = $(`${box}Face${X}`);
    el.querySelector('.facereset').onclick = e => { e.stopPropagation(); e.currentTarget.blur(); resetZone(`${X}.surface`); };
    if (box === 'wall') el.addEventListener('click', e => { if (!e.target.closest('button')) activate(`${X}.surface`); });
  }

  // ---- a face's Trims line (wall_body.js): As the look, None, Choose…; its material's Reset
  function trimsRowOf(zone) {
    const row = document.createElement('div'), X = zone[0];
    row.className = 'facerow zonerow trimsrow';
    row.dataset.zone = zone;
    row.innerHTML = '<span class="facewho"><span class="zonelabel">Trims</span><span class="seg trimseg" role="group" aria-label="What the face\'s trims are">'
      + '<button type="button" data-trims="look" title="Its trims as the look the face shows has them">As the look</button>'
      + '<button type="button" data-trims="none" title="No trims: the face flat from its foot to its top on its plane, in its surface\'s material; the wall that much thinner there (its collision and cover its look\'s)">None</button>'
      + '<button type="button" data-trims="choose" title="Trims from a side of any look (the Looks side), or a material on them alone (the Materials side)">Choose…</button></span>'
      + '<span class="chip zonechip" hidden></span></span>'
      + '<div class="faceline trimsline" hidden><span class="facechip"></span><span class="facetext"><strong class="facename"></strong><small class="facewords"></small></span>'
      + '<button type="button" class="textbutton zoneupdate" hidden></button>'
      + '<button type="button" class="icon facereset" aria-label="Reset" hidden><svg class="i"><use href="#i-reset"/></svg></button></div>'
      + '<div class="zonewarn" hidden></div>';
    for (const b of row.querySelectorAll('.trimseg button'))
      b.onclick = e => { e.stopPropagation(); e.currentTarget.blur(); void trimsChoice(X, b.dataset.trims); };
    row.querySelector('.facereset').onclick = e => { e.stopPropagation(); e.currentTarget.blur(); resetZone(zone); };
    row.querySelector('.zoneupdate').onclick = e => { e.stopPropagation(); e.currentTarget.blur(); void updateZone(zone); };
    row.onclick = () => activate(zone);
    return row;
  }
  const lookNameOf = mesh => catalogued('wall', { mesh, measure: 1 })?.name ?? null;
  // the catalogue entry of a wall's own look (the Bar's for its look id), or null
  const ownEntry = n => (n.look && typeof n.look === 'object' ? catalogued('wall', n.look) : entryForPiece('wall', WALL_LOOKS[0].mesh)) ?? null;
  function fillTrims(el, r, o) {
    for (const b of el.querySelectorAll('.trimseg button'))
      b.classList.toggle('on', b.dataset.trims === (r.trims === 'other' ? 'choose' : r.trims));
    const n = freeRequest(o.added.generated).wall, own = ownEntry(n)?.name ?? 'its own look';
    const named = r.state === 'named', line = el.querySelector('.trimsline');
    line.hidden = r.trims === 'look' && !named;
    const shape = trimsWords(r, lookNameOf, own);
    el.querySelector('.facename').textContent = named ? rowName(r) : shape.name;
    el.querySelector('.facewords').textContent = named ? `on ${r.trims === 'look' ? 'its trims' : `${shape.name}'s ${shape.words}`}` : shape.words;
    paintChip(el.querySelector('.facechip'), named ? drawnId(o, r.row?.slots ?? r.slots) : null);
    if (!named) el.querySelector('.facechip').classList.toggle('trims', r.trims !== 'none');
    const chip = el.querySelector('.zonechip');
    chip.hidden = !named;
    chip.textContent = named ? 'material' : '';
    const reset = el.querySelector('.facereset');
    reset.hidden = !named;
    reset.title = `Back to its look's own material on ${zoneNoun(r.zone)} (one undo step)`;
    el.title = `${r.title}${named ? `\n${rowName(r)}${r.path ? ` (${r.path})` : ''}` : ''}`;
    updateButton(el, r);
    warnOn(el, r);
  }
  /** A Trims line's button: As the look (null), None, or Choose… (the picker for its trims). */
  async function trimsChoice(X, choice) {
    const root = shown?.root;
    if (!root) return;
    if (choice === 'choose') { chooseTrims(root, X); return; }
    await setTrimsOn(root, X, choice === 'none' ? 'none' : null);
  }
  async function setTrimsOn(root, X, value) {
    const face = `face ${X === 'A' ? 1 : 2}`;
    const words = value === null ? `${capital(face)}'s trims as its look's` : value === 'none' ? `${capital(face)} with no trims`
      : `${capital(face)}'s trims from ${trimsWords({ trims: 'other', shape: value }, lookNameOf, 'its own look').name}, side ${typeof value === 'string' ? value : value.side}`;
    const version = freeRequest(root.userData.source.added.generated).version;
    await changeWallFaces(root, n => withTrims(n, X, value, version), words);
  }
  function chooseTrims(root, X) {
    const w = freeRequest(root.userData.source.added.generated).wall, r = rowsOf(root).find(x => x.zone === `${X}.trim`);
    const card = trimsCard(w, X, r?.shape ?? null), face = `face ${X === 'A' ? 1 : 2}`;
    setZoneActive({ id: root.userData.source.id, zone: `${X}.trim` });
    openLookPicker('wall', { face: { wall: w, X, ownEntry: ownEntry(w) }, current: cardKey('wall', card), side: 'looks',
                             title: `Trims for ${face}: a side of any look, or a material on them`, verb: `click to take its trims for ${face}`,
                             onChoose: (look, side) => setTrimsOn(root, X, trimsValue(w, look, side)),
                             ...(w.plain ? {} : { materials: materialsFor(root, `${X}.trim`) }) });
  }

  // ---- the Body fold's Fragments choice (wall_body.js): the wall and those a look change takes, one undo step
  function fillFragments(box, o) {
    const el = box.querySelector('.fragrow');
    if (!el) return;
    const n = freeRequest(o.added.generated).wall, now = fragmentsOf(n);
    const choice = FRAGMENT_CHOICES.find(c => c.value === now);
    for (const b of el.querySelectorAll('.fragseg button')) b.classList.toggle('on', (b.dataset.value || null) === now);
    el.querySelector('.fragwords').textContent = choice.words;
    el.title = choice.title;
  }
  async function setFragmentsOn(value) {
    const root = shown?.root;
    if (!root || shown.kind !== 'fracWall') return;
    const changes = lookTargets(root, 'wall').map(r => {
      const before = wallState(r), next = withFragments(freeRequest(before.generated), value);
      return { r, before, next };
    }).filter(c => c.next.generated && JSON.stringify(c.next.generated) !== JSON.stringify(c.before.generated));
    if (!changes.length) return;
    for (const c of changes) setWall(c.r, { ...c.before, generated: c.next.generated }, c.before);
    gizmo.joinLast(changes.length);
    const choice = FRAGMENT_CHOICES.find(c => c.value === value);
    flashHint(`Fragments ${choice.label.toLowerCase()}: ${choice.words}${changes.length > 1 ? ` (${changes.length} walls)` : ''} · Ctrl+Z puts it back`);
  }
  for (const b of document.querySelectorAll('.fragseg button'))
    b.onclick = e => { e.stopPropagation(); e.currentTarget.blur(); void setFragmentsOn(b.dataset.value || null); };

  // ---- the row picked: the Texture mapping fold maps its zone, I takes its material from the view
  // A hidden face must never receive an eyedropper or mapping edit. Follow a picked face to the
  // visible surface, but leave whole-piece mapping alone until a row is explicitly picked.
  function switchFace(side) {
    if (!zoneActive || !/^[AB]\./.test(zoneActive.zone) || zoneActive.zone[0] === side) return;
    activate(side + '.surface');
  }
  function activate(zone) {
    const root = shown?.root;
    if (!root || shown.room) return;
    const id = root.userData.source.id, off = zoneActive?.id === id && zoneActive.zone === zone;
    setZoneActive(off ? null : { id, zone });
    redraw(root);
    if (!off) flashHint(`${capital(zoneWords(zone))} picked: Texture mapping maps it once it names a material, and I takes a material for it from the view`);
  }
  // the piece's section filled again (its rows lit, the fold on the zone), as a selection fills it
  const redraw = root => { if (madeRoot(selected) === root) select(selected, false, true); };

  // ---- choosing
  // The pieces a choice on a piece takes: the made pieces of its kind picked, a lone wall and those joined to it (the
  // look change's, made_looks_wiring.js lookTargets), or a room's walls
  const targetsOf = (root, room = null) => room ?? lookTargets(root, KEY[root.userData.source.added.generated.kind]);
  /** The zone `zone` of the pieces `targets` set to the game material `path` (null: the look's own back; {asset,
   *  revision}: one of the user's materials from pictures), one undo step (an older piece put into the free form
   *  first). Only the drawing waits for the material. False where one can't take it (said). */
  function materialChanges(targets, zone, path) {
    if (targets.some(r => r.userData.deleted || roots.get(r.userData.source.id) !== r))
      return { problem: 'The selection changed. Choose a material again.' };
    const changes = targets.map(r => {
      const before = wallState(r);
      return { r, before, next: withPieceMaterial(before.generated, zone, path) };
    });
    const bad = changes.find(c => c.next.problem);
    if (bad) return { problem: bad.next.problem.words };
    const real = changes.filter(c => JSON.stringify(c.next.generated) !== JSON.stringify(c.before.generated));
    if (real.some(c => c.before.surfacePaint && !paintTarget(c.next.generated, c.before.surfacePaint.surfaces[0].palette)))
      return { problem: PAINT_CHANGE };
    return { real };
  }
  function setZoneOn(targets, zone, path) {
    const { real, problem } = materialChanges(targets, zone, path);
    if (problem) { flashHint(problem); return false; }
    if (!real.length) return true;
    for (const c of real) setWall(c.r, { ...c.before, generated: c.next.generated }, c.before);
    gizmo.joinLast(real.length);
    const named = path && typeof path === 'object' ? `${names.get(`asset:${path.asset}`) ?? path.asset} (revision ${path.revision})` : path ? nameOf(path) : null;
    flashHint(`${named ? `${named} on ${targetWords(zone)}` : `${capital(targetWords(zone))} in its look's own`}`
      + `${real.length > 1 ? ` (${real.length} pieces)` : ''} · Ctrl+Z puts it back`);
    return true;
  }
  /** Reset a row: its zone the look's own again (a face's surface: its band too), one undo step. */
  function resetZone(zone) {
    const root = shown?.root;
    if (!root) return;
    const targets = targetsOf(root, shown.room);
    if (!zone.endsWith('.surface')) { setZoneOn(targets, zone, null); return; }
    const X = zone[0];
    const changes = targets.map(r => {
      const before = wallState(r);
      let g = freeRequest(before.generated);
      for (const z of [`${X}.surface`, `${X}.band`]) { const next = withZoneMaterial(g, z, null); if (next.generated) g = next.generated; }
      return { r, before, g };
    }).filter(c => JSON.stringify(c.g) !== JSON.stringify(c.before.generated));
    if (!changes.length) return;
    for (const c of changes) setWall(c.r, { ...c.before, generated: c.g }, c.before);
    gizmo.joinLast(changes.length);
    flashHint(`Face ${X === 'A' ? 1 : 2} in its look's own surface and band again · Ctrl+Z puts it back`);
  }
  /** The look picker's Materials side for a zone of a piece (look_picker.js open's `materials`): `room` a room's walls,
   *  whose rows' choice takes them all. */
  function materialsFor(root, zone, room = null) {
    const g = root.userData.source.added.generated, on = ON[g.kind];
    const where = targetWords(zone, room);
    const project = new Set();
    for (const r of roots.values()) {
      if (r.userData.deleted) continue;
      for (const ref of paintSources(r.userData.source.added)) project.add('asset:' + ref.asset);
      for (const [, e] of namedZones(r.userData.source.added?.generated)) {
        if (e?.material?.game) project.add(e.material.game);
        if (e?.material?.asset) project.add(`asset:${e.material.asset}`);
      }
    }
    const does = zone.endsWith('.surface') ? "A material sets the face's surface alone; its look's trims stay"
      : zone.endsWith('.band') ? "A material sets the band at the face's foot alone"
        : zone.endsWith('.trim') ? "A material sets the face's trims alone, whichever look they come from" : `A material sets ${zoneNoun(zone)}`;
    return {
      title: `A material for ${where}`, on, list: () => offerList(on), prepare: row => prepareSample(on, row), project,
      current: zoneOf(freeRequest(g), zone)?.material?.game ?? ((a => (a ? `asset:${a}` : null))(zoneOf(freeRequest(g), zone)?.material?.asset)),
      here: data?.name ?? '', scope: zone, zoneWords: where, does,
      noun: { wall: "a wall's face", floor: "a floor's or roof's top", ground: 'ground' }[on],
      onChoose: row => setZoneOn(targetsOf(root, room), zone, pickedPath(row)),
      onPick: () => pickInto(root, zone, room),
    };
  }
  /** A material choice with preview. Freeze the affected pieces when opening, so drawing,
   *  the count and Apply refer to the very same pieces. A slow response from a previous
   *  card must never redraw after switching cards, changing faces, applying or cancelling. */
  function directMaterials(root, zone, room = null) {
    const targets = targetsOf(root, room), parts = materialZones(zone);
    const keys = new Set(targets.flatMap(r => parts.map(z => namedSwatch(r, z)?.key ?? null)));
    let generation = 0, showing = [];
    function clearPreview() {
      ++generation;
      for (const r of showing) void previewMade(r, null);
      showing = [];
    }
    async function onPreview(row) {
      clearPreview();
      const token = generation;
      const { real, problem } = materialChanges(targets, zone, pickedPath(row));
      if (problem) return problem;
      try {
        const answers = await Promise.all(real.map(c => zones.zoneAnswer(c.next.generated)));
        if (token !== generation) return null;
        for (const answer of answers) for (const part of parts) {
          const result = answer?.rows?.find(r => r.zone === part);
          if (result?.status !== 'named') return result?.words || `This look has no surface for ${zoneWords(part)}.`;
          if (!result.slots?.some(slot => answer.ids[slot])) return 'The editor could not load this material.';
        }
        if (real.some(c => c.r.userData.deleted || roots.get(c.r.userData.source.id) !== c.r
          || JSON.stringify(wallState(c.r)) !== JSON.stringify(c.before))) return 'The selection changed. Choose a material again.';
        showing = real.map(c => c.r);
        await Promise.all(real.map(c => previewMade(c.r, { ...c.before, generated: c.next.generated })));
      } catch (error) {
        if (token !== generation) return null;
        clearPreview();
        return `Could not preview this material. ${error.message}`;
      }
      return null;
    }
    return { ...materialsFor(root, zone, room), targets, count: targets.length, current: keys.size === 1 ? [...keys][0] : null,
      onPreview, clearPreview,
      onChoose(row) { clearPreview(); return setZoneOn(targets, zone, pickedPath(row)); },
      onPick() { clearPreview(); pickInto(root, zone, room, targets); } };
  }
  /** Choose… on a row: the picker on its Materials side; a floor's or ground's top with its Looks side too, which gives
   *  the piece its look as its Look row's Choose… does; a band or the top and trims the Materials side alone; a face's
   *  Trims line both sides (chooseTrims). */
  function chooseZone(zone) {
    const root = shown?.root;
    if (!root) return;
    if (zone.endsWith('.trim')) { chooseTrims(root, zone[0]); return; }
    const kind = root.userData.source.added.generated.kind, look = KEY[kind];
    setZoneActive({ id: root.userData.source.id, zone });
    light($(`${look}Box`));
    const materials = materialsFor(root, zone);
    if (zone === 'top') {
      openLookPicker(look, { onChoose: l => setMadeLook(root, look, l), materials, side: 'materials',
                             ...(kind === 'ground' ? { sample: root.userData.source.added.generated.ground?.shape ?? 'patch' } : {}) });
      return;
    }
    lookPicker.open({ kind: look, materials });
  }
  /** A face's Materials side (made_panel.js's face Choose…: its Looks side gives the face its look). */
  const faceMaterials = (root, X, room = null) => materialsFor(root, `${X}.surface`, room);

  // ---- the eyedropper: the material of the section under the pointer
  /** Start the eyedropper for a zone: the next click in the view gives it the material of the section clicked, if the
   *  fitness rule offers it there (Shift+click for a face: the whole look of the wall clicked, as the look's
   *  eyedropper). */
  function pickInto(root, zone, room = null, targets = null) {
    const kind = root.userData.source.added.generated.kind, on = ON[kind];
    if (!room && zone !== 'both') setZoneActive({ id: root.userData.source.id, zone });
    const where = targetWords(zone, room);
    const want = { on, where, apply: path => setZoneOn(targets ?? targetsOf(root, room), zone, path) };
    startLookPick(KEY[kind], null, zone.endsWith('.surface'), {
      where, pick: hit => materialPickAt(hit, want),
      look: zone.endsWith('.surface') ? (l, side) => setWallFace(room?.[0] ?? root, zone[0], l, side, { dropZones: true }) : null,
    });
  }
  /** I in the view: the eyedropper for the row picked, while its piece is the one handled (false: none). */
  function pickKey() {
    const root = zoneActive ? roots.get(zoneActive.id) : null;
    if (!root || root.userData.deleted || madeRoot(selected) !== root) return false;
    pickInto(root, zoneActive.zone);
    return true;
  }
  /** What a section in the view is drawn in: { path (its material's full name, or null), id, slot, words (what was
   *  hit), model (a placed model's) }, or null for nothing. The section is the part of the piece hit, read from the
   *  drawing (its parts are its slots), never a slot number kept in the record. */
  function sectionAt(hit) {
    const root = hit ? roots.get(hit.object.userData.objectId) : null;
    if (!root) return null;
    const o = root.userData.source, slot = (root.userData.parts ?? []).indexOf(hit.object);
    const id = slot >= 0 ? o.materials?.[slot] ?? null : null, info = id ? data.materials[id] : null;
    const g = o.added?.generated;
    const what = g ? { fracWall: 'a made wall', fracSlab: 'a made floor or roof', ground: 'a made ground shape', shell: 'a made shape', model: 'a placed model' }[g.kind] ?? 'an added piece'
      : `a piece of ${o.added?.from?.package ?? data?.name ?? 'the map'}`;
    const asset = zoneAnswers.get(zoneKey(g))?.slots?.find(s => s.slot === slot)?.asset;
    return { path: info?.name ?? null, asset, id, slot, words: what, model: g?.kind === 'model' };
  }
  /** The eyedropper's click on a section: its material judged for the kind of piece (the server's offer for that one
   *  path) and given to the zone, or the hint says why not. True when it was given (the eyedropper stops). */
  async function materialPickAt(hit, want) {
    const s = sectionAt(hit);
    if (!s) { flashHint(`Nothing there: click a surface to give ${want.where} its material · Esc stops`); return false; }
    if (s.asset) {
      try {
        const row = (await offerList(want.on)).mine?.find(m => m.asset === s.asset);
        if (row?.status === 'offered') return want.apply({ asset: row.asset, revision: row.revision });
        flashHint(`This material isn't available for ${want.where}. Pick another surface or press Esc.`);
      } catch (error) { flashHint(error.message); }
      return false;
    }
    if (s.model || !s.path || !s.path.includes('.')) {
      flashHint(`${s.model ? "That is a placed model's own material: a made piece takes the game's materials"
        : "That section's material can't be read"} · click another, Esc stops`);
      return false;
    }
    let row;
    try {
      row = (await call('POST', '/materials/offer.json', { on: want.on, paths: [s.path] })).rows?.[s.path];
    } catch (error) {
      flashHint(`${error.body?.code === 'materials-not-scanned' ? NOT_SCANNED : error.message} · Esc stops`);
      return false;
    }
    if (!row || row.status !== 'offered') {
      flashHint(`${row?.name ?? short(s.path)} (${s.words}) can't go on ${want.where}: ${row?.why ?? 'no map of the install holds it'} · click another, Esc stops`);
      return false;
    }
    names.set(row.path, row.name);
    return want.apply(row.path);
  }

  /** The lists read again at their next use: a material from pictures saved, renamed or deleted meanwhile. */
  const forgetOffers = () => lists.clear();
  return { directMaterials, faceMaterials, forgetOffers, materialsFor, namedSwatch, offerList, pickInto, pickKey, prepareSample, resetZone, sectionAt, setZoneOn, switchFace, zoneRoom,
           zoneSection };
}
