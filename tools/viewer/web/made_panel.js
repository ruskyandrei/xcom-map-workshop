// The piece panel's sections of a made piece (refactor stage P7; the custom geometry plan's M1 to M6 and the custom
// geometry editing plan's B3 and B4). Here:
// - the Wall section (wallPanel): the wall's size, its faces (a row for each, faceRows: the look and side each shows,
//   Match and Choose…) and joins, its openings listed with how each plays (a gap units walk through wants a door:
//   doorBoxes, openingWorldBox, boxesMeet), and its buttons: Add gap (addWallOpening), Flip and Shuffle; Delete with
//   an opening's handle last touched takes that opening out (deleteWallOpening);
// - the Floor section (slabPanel): a slab's size and look, its holes, Add hole and Shuffle;
// - the Ground section (groundPanel): a ground shape's size, slope and look, Turn, Another rock and Reset points;
// - the Room section: a drawn room picked whole (roomOfSelection, roomPanel), its walls' inside and outside (face
//   rows) and roof's look, and its walls a storey lower or taller (storeyButtons, roomStoreys).
// The Wall, Floor and Ground sections each show the Texture mapping fold after their Look row (made_mapping_wiring.js
// texturePanel fills it).
//
// createMadePanel takes what it needs of app.js as one argument object, when app.js makes it: the made pieces' state,
// changes and handles, their looks and Break row, the groups and the selection's group, and the hints. Its own state
// is the room shown; the opening last touched is editor_state.js's (wallFocus, which the handles set too).
import * as THREE from 'three';
import { TILE } from './constants.js';
import { transformedPaint, validPaintRecords } from './surface_paint.js';
import { onHub } from './edit_hub.js';
import { cachePrefix, data, groupIndex, roots, selected, setWallFocus, volumeRoots, wallFocus } from './editor_state.js';
import { joinWallCap } from './wall_cap_join.js';
import { anotherRock, GROUND, groundLookOf, groundWords as groundShapeWords, resetRock, slopeOf, slopeWords, toolGround,
         turnedGround } from './ground.js';
import { slabTileWords } from './floors.js';
import { catalogued, entryForPiece, madeLookName } from './looks.js';
import { gridOrigin } from './map_grid.js';
import { freeRequest, freeSizeWords, pivotedToCorner, toolFree } from './made_free.js';
import { shellWords } from './made_shells.js';
import { actorMatrix } from './gizmo.js';
import { flippedWall, gridCrossings, holeWords, joinedEnds, joinWords, openingPlay, openingWords, playWords, reshuffled,
         reshuffledSlab, rowTiles, rowWords, SLAB, slabLookOf, slabTiles, slabWords, sortedOpenings, steppedStoreys, storeyWords, toolSlab,
         toolWall, WALL, WALL_LOOKS, wallHeightOf, wallSpec, wallTop, wallWords, withHole, withOpening,
         withoutHole, withoutOpening } from './walls.js';
import { FACES, faceLooks, faceOf, faceWords, matchedFace, ownMesh } from './wall_faces.js';
import { cardKey } from './look_picker.js';
import { plural, segmented, short, text } from './dom_words.js';
import { slabBreaks } from './piece_records.js';

export function createMadePanel({ $, boxOf, breakRow, changeWall, flashHint, gizmo, handleWall, isMadeGround,
                                  isMadeSlab, isMadeWall, isPlain, liveKeys, liveMembers, lookRow, madeRoot,
                                  madeWallRoot, matchFace, openLookPicker, openMaterial, originalOf, plainLook, removeCap, selectionGroup,
                                  setMadeLook, setWall, setWallFace, showFace, slabTilesOf, texturePanel, paintPanel, paintSelect, wallLookOf,
                                  wallPiecesWords, wallState, zones, savedSide = () => null }) {
  // The first action and the empty Mine list both use the same picker. Keep the current materials in view
  // even if the surface details are folded. A room reports mixed faces instead of naming just its first wall's.
  const materialWords = { wall: 'Cover one or both faces', slab: 'Cover the top and edges', ground: 'Cover the top and sides',
                          roomWalls: 'Inside, outside or both', roomRoof: 'Cover the top and edges' };
  function materialAction(id, root, tool, room = null) {
    const button = $(`${id}Material`), summary = $(`${id}Finish`), walls = id === 'wall' || Boolean(room);
    button.disabled = !tool;
    const swatch = zone => {
      const samples = (room ?? [root]).map(r => zones.namedSwatch(r, zone));
      return samples.every(s => s?.key === samples[0]?.key) ? samples[0] : { name: 'Mixed materials' };
    };
    const a = swatch(walls ? 'A.surface' : 'top'), b = walls && swatch('B.surface');
    const both = a?.key && a.key === b?.key;
    summary.replaceChildren();
    function line(sample, where) {
      if (!sample) return;
      const entry = text(summary, 'span', '', 'finishsample');
      if (sample.url) text(entry, 'span', '', 'facechip').style.backgroundImage = `url("${sample.url}")`;
      const words = text(entry, 'span', '', 'facetext');
      text(words, 'strong', sample.name);
      text(words, 'small', where);
      entry.title = `${sample.name} · ${where}`;
    }
    if (!a && !b) summary.textContent = materialWords[id];
    else if (!walls) line(a, id === 'ground' ? 'Top and sides' : 'Top and edges');
    else if (both) line(a, room ? 'Inside and outside' : 'Both faces');
    else { line(a, room ? 'Inside' : 'Face 1'); line(b, room ? 'Outside' : 'Face 2'); }
    const choose = (mine, search) => {
      const plain = (room ?? [root]).every(r => isPlain(r.userData.source.added.generated));
      const face = !walls || plain || both ? null : room ? 'A' : $('wallFaceRows').dataset.side;
      openMaterial(root, { room, face, mine, search });
    };
    button.onclick = () => choose(false, '');
    return search => choose(true, search);
  }
  function appearance(kind, root, name, tool) {
    const g = root.userData.source.added.generated;
    lookRow(kind, g, name, tool, materialAction(kind, root, tool));
    $(`${kind}SurfaceDetails`).hidden = isPlain(g);
  }

  // ---- the piece panel's Wall section
  // A made wall's look name, for its Wall section and its room: its look's, its catalogue entry's or its donor's mesh
  const wallLookName = o => madeLookName(wallLookOf(o), catalogued('wall', o.added.generated.wall?.look),
                                         data.meshes[originalOf(o)?.mesh]?.name);

  function chooseBand(side) {
    const rows = $('wallFaceRows');
    rows.dataset.side = side;
    for (const button of rows.querySelectorAll('[data-face]')) {
      button.setAttribute('aria-pressed', String(button.dataset.face === side));
    }
  }
  for (const side of FACES) {
    const tab = $('wallFaceRows').querySelector(`[data-face="${side}"]`);
    tab.onclick = () => {
      chooseBand(side);
      zones.switchFace(side);
    };
    tab.onmouseenter = () => showFace([madeWallRoot(selected)].filter(Boolean), side);
    tab.onmouseleave = () => showFace([], null);
  }

  function wallPanel(root) {
    const o = root.userData.source, g = o.added.generated, w = g.wall, look = wallLookOf(o), free = w.free === 1;
    const tool = free ? toolFree('fracWall', w) : toolWall(w);
    const lookName = wallLookName(o);
    $('wallHead').textContent = `Wall · ${isPlain(g) ? 'plain' : lookName}`;
    appearance('wall', root, lookName, tool);
    faceRows('wall', isPlain(g) ? null : freeRequest(g).wall, o.materials ?? [], { tool, lookName });
    zones.zoneSection(root);
    const rows = $('wallFaceRows');
    if (rows.dataset.owner !== o.id) {
      rows.dataset.owner = o.id;
      chooseBand('A');
    }
    for (const button of rows.querySelectorAll('[data-face]')) {
      const face = $('wallFace' + button.dataset.face);
      button.title = 'Surface, band and trims · ' + face.querySelector('.facename').textContent;
      const swatch = face.querySelector('.facechip').cloneNode(true);
      swatch.setAttribute('aria-hidden', 'true');
      button.querySelector('.facechip').replaceWith(swatch);
      const band = $('wallBands' + button.dataset.face);
      button.classList.toggle('warn', Boolean(face.querySelector('.zonewarn:not([hidden])') || band.querySelector('.zonewarn:not([hidden])')));
    }
    texturePanel(root, tool);
    $('wallState').textContent = free ? freeSizeWords(w) : tool ? wallWords(w) : `${Math.round(w.x1 - w.x0)} long, made elsewhere: no handles here`;
    $('wallSize').textContent = free ? `${freeSizeWords(w)} (long, thick, tall). Its white handles size it as the snap setting says; the other end or the bottom stays.`
      : tool ? `${wallWords(w)}. Its white handles size it as the snap setting says; the one on top makes it taller or lower.${wallPiecesWords(w)}`
      : `${Math.round(w.x1 - w.x0)} long: numbers this tool doesn't draw (made elsewhere), so it has no handles here; the Build makes it as it is.`;
    root.userData.joinsShown = root.userData.joins?.joins ?? [];
    const joined = joinWords(root.userData.joinsShown);
    if (joined) $('wallSize').textContent += ` ${joined}`;
    const list = $('wallOpenings'), openings = sortedOpenings(w.openings ?? []);
    const doors = doorBoxes(root);
    // (a free-form wall's gaps are read on the map's grid, where the game's lines between tiles' centres cross it, and
    // where it stands over the tiles' middles, which it takes: F-146)
    const pose = wallState(root), origin = gridOrigin();
    const centres = w.free === 1 && origin ? gridCrossings(pose.location, pose.rotation, w, origin) : null;
    const taken = w.free === 1 && origin ? rowTiles(pose.location, pose.rotation, w, origin) : null;
    const row = rowWords(w, taken);
    if (row) $('wallSize').textContent += ` ${row}`;
    list.replaceChildren(...openings.map((p, index) => {
      const row = document.createElement('div');
      row.className = 'wallopening';
      row.classList.toggle('on', wallFocus?.id === o.id && wallFocus.index === index);
      // (a gap units walk through, with no wall under it to give cover, is a doorway: it wants a door; one they walk
      // through over a wall that gives cover, or one they neither walk through nor see through, plays oddly)
      const play = openingPlay(w, p, centres, taken), door = play.walk && doors.some(b => boxesMeet(openingWorldBox(root, p), b, 8));
      const words = playWords(w, p, { door, centres, taken });
      const warn = !play.tiles || (play.walk ? play.cover !== 'none' || !door : play.cover === 'none' || !play.sight);
      row.append(Object.assign(document.createElement('strong'), { textContent: openingWords(p, w) }),
                 Object.assign(document.createElement('small'), { textContent: words, className: warn ? 'warn' : '' }));
      row.title = words;
      if (warn) row.insertAdjacentHTML('beforeend', '<svg class="i warnmark" role="img" aria-label="Plays oddly"><use href="#i-warn"/></svg>');
      const remove = Object.assign(document.createElement('button'), { type: 'button', textContent: '\u00d7', title: 'Remove: take this gap out of the wall' });
      remove.setAttribute('aria-label', 'Remove this gap');
      remove.disabled = !tool;
      remove.onclick = () => { setWallFocus(null); changeWall(s => ({ ...s, generated: { ...s.generated, wall: withoutOpening(s.generated.wall, index) } })); };
      row.append(remove);
      row.onmouseenter = () => { setWallFocus({ id: o.id, index }); };
      return row;
    }));
    $('wallGap').disabled = !(tool && withOpening(w, 'doorway'));
    $('wallFlip').disabled = $('wallShuffle').disabled = $('wallPivot').disabled = !tool;
    // (design A) Taller than its look: where its height passes its look's own, how the rest is made (D3)
    const spec = wallSpec(w), height = free ? w.z1 - w.z0 : wallTop(w) - spec.bottom;
    $('wallTallRow').hidden = !(tool && height > spec.top - spec.bottom + 1e-6);
    $('wallTall').value = free ? w.tall ?? 'repeat' : 'repeat';
    // Join ends: with two made walls picked
    const two = pickedWalls();
    $('wallJoin').hidden = two.length !== 2;
    const button = $('wallJoinCap');
    button.hidden = two.length !== 2 || gizmo.picks().ids.length !== 2;
    if (!button.hidden) {
      const plan = capPlan(two);
      button.disabled = Boolean(plan.refused);
      button.title = plan.refused ?? (plan.trimChanged
        ? "Replace the upper wall with a cap. Its material will also replace the supporting wall’s trim."
        : "Replace the upper wall with a cap in the supporting wall’s trim material. It breaks with the wall.");
    }
    breakRow('wall', g, o.keepsPieces);
    $('wallNote').textContent = `Made with ${look ? `${look.package}'s` : 'its donor\'s'} materials. `
      + 'Doorways, windows and holes are walked, seen and shot through by the lines between tiles\' centres. '
      + (root.userData.durability === 'indestructible' ? 'The wall takes no damage in battle.'
        : 'It breaks a fragment at a time. A break can spread between touching walls and floors.');
  }
  // The Lower and Taller buttons of the room panel (`kind` 'room': a picked wall's own top handle does it) for the wall
  // `w` (null: neither).
  function storeyButtons(kind, w) {
    const down = w && steppedStoreys(w, -1), up = w && steppedStoreys(w, 1), spec = w ? wallSpec(w) : null;
    const tall = x => { const h = wallHeightOf(x.wall); return `${storeyWords(h.storeys)} (${Math.round(h.height)} tall)`; };
    $(`${kind}Shorter`).disabled = !down;
    $(`${kind}Storeys`).disabled = !up;
    $(`${kind}Shorter`).title = down ? `Lower: ${tall(down)}${down.removed ? '; openings over its top go' : ''}`
      : w ? 'As low as its look is made' : '';
    $(`${kind}Storeys`).title = up ? `Taller: ${tall(up)}${wallHeightOf(up.wall).storeys > spec.storeys ? `; the Build stacks walls of its look's ${storeyWords(spec.storeys)}` : ''}`
      : w ? `As tall as a wall is drawn here (${storeyWords(WALL.maxStoreys)})` : '';
  }
  // ---- a made wall's faces (the wall faces from any look plan; wall_faces.js is the pure part): a row for each face, its
  // swatch, its look and its face's words, Match and Choose… (the look picker in face mode); the face outlined in the
  // view while its row is pointed at (made_mapping_wiring.js showFace). A room's rows are its walls' inside (face A, a
  // drawn room's walls going round it anticlockwise: walls.js drawnRoom) and outside.
  // The catalogue entry of a wall's own look (the Bar's for its look id), or null where it isn't read.
  const ownEntryOf = w => (w?.look && typeof w.look === 'object' ? catalogued('wall', w.look) : entryForPiece('wall', WALL_LOOKS[0].mesh));
  // What face X of the wall `w` shows, for its row: { entry, side, other (another look's), slots (the piece's slots
  // its face draws in: bottom to top, [] for trims only, undefined where its look isn't read) }
  function faceInfo(w, X) {
    const f = faceOf(w, X), entry = f.look ? catalogued('wall', f.look) : ownEntryOf(w);
    const offset = f.look ? faceLooks(w).find(l => l.look.mesh === f.look.mesh)?.offset ?? 0 : 0;
    const faces = entry?.surfaces?.faces;
    return { entry, side: f.side, other: Boolean(f.look), look: f.look,
             slots: faces ? (faces[f.side]?.slots ?? []).map(s => s + offset) : undefined };
  }
  // The Wall's or Room's (`kind`) face rows for the wall `w` (null: hidden, the Look row as it was), the piece's
  // materials by slot; `mixed` {A, B}: a room whose walls show different things on that face.
  function faceRows(kind, w, materials, { tool = true, lookName = '', mixed = {} } = {}) {
    $(`${kind}FaceRows`).hidden = !w;
    if (!w) return;
    for (const X of FACES) {
      const row = $(`${kind}Face${X}`), info = faceInfo(w, X);
      const name = mixed[X] ? 'Mixed looks' : info.entry?.name ?? (info.other ? short(info.look.mesh) : lookName);
      const words = mixed[X] ? 'Its walls show different looks here' : `Side ${info.side}: ${faceWords(info.entry, info.side) || 'its face'}`;
      const home = info.other && info.entry && info.entry.map.toLowerCase() !== String(data.name).toLowerCase()
        ? `From ${info.entry.map}: the Build brings its materials and their textures into this map` : '';
      row.querySelector('.facechip').replaceWith(faceChip(mixed[X] ? undefined : info.slots, materials));
      row.querySelector('.facename').textContent = name;
      row.querySelector('.facewords').textContent = words;
      row.dataset.lookName = name;       // (a surface named on it says "on <look>'s trims": zone_rows_wiring.js)
      row.title = [name, words, home].filter(Boolean).join('\n');
      row.querySelector('.facematch').disabled = !tool || (!mixed[X] && !matchedFace(w, X));
      row.querySelector('.facechoose').disabled = !tool;
    }
  }
  // The wall a row's buttons act on: the picked one, or a room's first (the change takes the room's walls with it).
  const faceRoot = kind => (kind === 'room' ? roomShown?.walls[0] ?? null : madeWallRoot(selected));
  function chooseFace(kind, X) {
    const root = faceRoot(kind);
    if (!root) return;
    const w = freeRequest(root.userData.source.added.generated).wall, f = faceOf(w, X);
    const where = kind === 'room' ? `its walls' ${X === 'A' ? 'inside' : 'outside'}` : `face ${X === 'A' ? 1 : 2}`;
    // (its Materials side too, the asset library's stage M4: a game material for the face's surface alone; a look
    // chosen on the Looks side gives the face that look whole, its surface and band its look's own; the user's saved
    // looks under Yours set the whole wall, stage M6: saved_look_wiring.js)
    openLookPicker('wall', { face: { wall: w, X, ownEntry: ownEntryOf(w) }, current: cardKey('wall', { mesh: f.look?.mesh ?? ownMesh(w), side: f.side }),
                             title: `A look for ${where}: every side of every look`, onChoose: (look, side) => setWallFace(root, X, look, side, { dropZones: true }),
                             ...(w.plain ? {} : { materials: zones.faceMaterials(root, X, kind === 'room' ? roomShown?.walls ?? null : null) }),
                             saved: savedSide(root),
                             onMaterials: search => openMaterial(root, { mine: true, search, face: X, room: kind === 'room' ? roomShown?.walls : null }) });
  }
  for (const kind of ['wall', 'room'])
    for (const X of FACES) {
      const row = $(`${kind}Face${X}`);
      row.querySelector('.facechoose').onclick = e => { e.currentTarget.blur(); chooseFace(kind, X); };
      row.querySelector('.facematch').onclick = e => { e.currentTarget.blur(); const root = faceRoot(kind); if (root) matchFace(root, X); };
      row.onmouseenter = () => showFace(kind === 'room' ? roomShown?.walls ?? [] : [madeWallRoot(selected)].filter(Boolean), X);
      row.onmouseleave = () => showFace([], null);
    }
  // A swatch of a material for the row (its diffuse texture, small: viewer.py's <texture>.swatch.png), or null.
  function swatchUrl(key) {
    const url = data.textures[data.materials[key]?.diffuse]?.url;
    if (!url || !/\.(dds|png)$/i.test(url)) return null;
    return `${url.startsWith('/') ? url : cachePrefix + url}.swatch.png`;
  }
  // A face's chip: the swatches of its face slots (`slots`, bottom to top) stacked, the top one first; hatched for a side
  // of trims alone ([]), plain where a material has no texture to show or the slots aren't known (undefined).
  // `materials`: the piece's, by slot.
  function faceChip(slots, materials) {
    const chip = document.createElement('span');
    chip.className = 'facechip';
    if (slots === undefined) return chip;
    if (!slots?.length) { chip.classList.add('trims'); return chip; }
    const urls = [...slots].reverse().map(s => swatchUrl(materials[s]));
    if (urls.some(u => !u)) return chip;
    const n = urls.length;
    Object.assign(chip.style, {
      backgroundImage: urls.map(u => `url("${u}")`).join(', '),
      backgroundSize: urls.map(() => `100% ${100 / n}%`).join(', '),
      backgroundPosition: urls.map((_, k) => `0 ${n === 1 ? 50 : (k * 100) / (n - 1)}%`).join(', ') });
    return chip;
  }
  // ---- the piece panel's Floor section (made slabs)
  function slabPanel(root) {
    const o = root.userData.source, s = o.added.generated.slab, look = slabLookOf(s), free = s.free === 1;
    const tool = free ? toolFree('fracSlab', s) : toolSlab(s);
    $('slabHead').textContent = `${look?.role === 'roof' ? 'Roof' : 'Floor'} · ${isPlain(o.added.generated) ? 'plain' : madeLookName(look)}`;
    $('slabLookChange').textContent = look?.role === 'roof' ? 'Roof look…' : 'Floor look…';
    appearance('slab', root, madeLookName(look), tool);
    zones.zoneSection(root);
    texturePanel(root, tool);
    paintPanel(root);
    const breaks = slabBreaks(o.added.generated, root.userData.durability);
    const cut = slabTiles(s).some(n => n > SLAB.pieceTiles)
      ? ` The Build makes it as slabs of at most ${SLAB.pieceTiles} by ${SLAB.pieceTiles} tiles side by side`
        + `${breaks ? ' and damage can spread between them.' : '.'}` : '';
    breakRow('slab', o.added.generated, o.keepsPieces);
    // (the tiles it covers in part, short of their centres, are no floor: F-147)
    const footprint = slabTilesOf(root), tiles = slabTileWords(footprint);
    const bar = $('slabCoverage');
    bar.hidden = !tiles;
    if (tiles) bar.firstElementChild.style.width = 100 * footprint.floor.length / (footprint.floor.length + footprint.part.length) + '%';
    $('slabState').textContent = (free ? freeSizeWords(s) : tool ? slabWords(s) : 'Made elsewhere: no handles here') + (tiles ? ` · ${tiles.short}` : '');
    $('slabSize').textContent = (tool ? `${free ? freeSizeWords(s) : slabWords(s)}. Its white handles grow or shrink it as the snap setting says.${cut}`
      : 'Numbers this tool doesn\'t draw (made elsewhere), so it has no handles here; the Build makes it as it is.') + (tiles ? ` ${tiles.long}` : '');
    const holes = s.holes ?? [];
    $('slabHoles').replaceChildren(...holes.map((h, index) => {
      const row = document.createElement('div');
      row.className = 'wallopening';
      row.classList.toggle('on', wallFocus?.id === o.id && wallFocus.index === index);
      row.append(Object.assign(document.createElement('strong'), { textContent: holeWords(h) }),
                 Object.assign(document.createElement('small'), { textContent: 'Open: units fall through it only as the game lets them (they don\'t); a ladder or stairs of the game\'s go in it' }));
      row.title = row.querySelector('small').textContent;
      const remove = Object.assign(document.createElement('button'), { type: 'button', textContent: '\u00d7', title: 'Remove: fill this hole' });
      remove.setAttribute('aria-label', 'Remove this hole');
      remove.disabled = !tool;
      remove.onclick = () => { setWallFocus(null); changeWall(st => ({ ...st, generated: { ...st.generated, slab: withoutHole(st.generated.slab, index) } })); };
      row.append(remove);
      row.onmouseenter = () => { setWallFocus({ id: o.id, index }); };
      return row;
    }));
    $('slabHole').disabled = !tool || !withHole(s);
    $('slabShuffle').disabled = !tool;
    // Custom HP and Indestructible take precedence over the stored Breaks in battle setting.
    $('slabNote').textContent = `Made from numbers on ${look ? `${look.package}'s` : 'its donor\'s'} materials. `
      + (breaks
        ? `In battle it breaks as the game's ${look?.role === 'roof' ? 'roofs do' : 'floors do'}, a piece at a time, and a break passes to the walls and pieces it touches. `
        : 'In battle it holds: no blast breaks it. ')
      + (look?.role === 'roof' ? 'It is cut away with its building\'s top floor when the cursor is inside, and takes no clicks.'
        : 'Units walk on it on the tiles whose centre it covers, where the game looks for a tile\'s floor, and where there is '
          + 'standing room over it; a hole in it is no floor.');
  }
  $('slabHole').onclick = () => {
    const root = madeRoot(selected);
    if (!root || !isMadeSlab(root.userData.source)) return;
    const r = withHole(root.userData.source.added.generated.slab);
    if (!r) { flashHint('Every tile of it is a hole'); return; }
    setWallFocus({ id: root.userData.source.id, index: r.index });
    changeWall(st => ({ ...st, generated: { ...st.generated, slab: r.slab } }));
    flashHint('Added a hole, one tile · its blue handles move and size it');
  };
  $('slabShuffle').onclick = () => changeWall(st => ({ ...st, generated: { ...st.generated, slab: reshuffledSlab(st.generated.slab) } }));
  // ---- the piece panel's Ground section (M6)
  function groundPanel(root) {
    const o = root.userData.source, g = o.added.generated.ground, look = groundLookOf(g), free = g.free === 1;
    const tool = free ? toolFree('ground', g) : toolGround(g);
    const plain = isPlain(o.added.generated);
    $('groundHead').textContent = `Ground · ${plain ? 'plain' : madeLookName(look)}`;
    appearance('ground', root, madeLookName(look), tool);
    zones.zoneSection(root);
    texturePanel(root, tool);
    paintPanel(root);
    $('groundState').textContent = free ? freeSizeWords(g) : tool ? groundShapeWords(g) : 'Made elsewhere: no handles here';
    $('groundSize').textContent = tool ? `${free ? freeSizeWords(g) : groundShapeWords(g)}. Its white handles size it as the snap setting says${g.shape === 'patch' ? '' : '; the one on top raises or lowers it'}.`
      : 'Numbers this tool doesn\'t draw (made elsewhere), so it has no handles here; the Build makes it as it is.';
    const words = slopeWords(g);
    $('groundSlope').hidden = !words;
    $('groundSlope').textContent = words ? words[0].toUpperCase() + words.slice(1) + '.' : '';
    $('groundSlope').classList.toggle('warn', slopeOf(g) > GROUND.sloped);
    $('groundTurn').hidden = g.shape !== 'ramp';
    $('groundTurn').disabled = !tool;
    $('groundAnother').hidden = $('groundResetPoints').hidden = g.shape !== 'rock';
    $('groundAnother').disabled = !tool;
    $('groundResetPoints').disabled = !tool || !g.points;
    if (g.shape === 'rock' && tool)
      $('groundSize').textContent += g.points ? ' Its corners have been moved: its blue points move them again (click one, then drag its arrows).'
        : ' Its blue points are its corners: click one, then drag its arrows to move it.';
    $('groundNote').textContent = `Made from numbers on ${look ? `${look.package}'s ${look.name.toLowerCase()}` : 'its donor\'s material'}: `
      + (g.shape === 'rock' ? 'it stands in the way and gives cover by its height, as the game\'s rocks do, and it doesn\'t break.'
        : 'units walk on it and it doesn\'t break.')
      + (g.shape === 'patch' ? ' Its top lies level with the ground it covers, its plate under it.' : '');
  }
  $('groundAnother').onclick = () => changeWall(st => ({ ...st, generated: { ...st.generated, ground: anotherRock(st.generated.ground) } }));
  $('groundResetPoints').onclick = () => changeWall(st => ({ ...st, generated: { ...st.generated, ground: resetRock(st.generated.ground) } }));
  $('groundTurn').onclick = () => changeWall(st => {
    const t = turnedGround(st.generated.ground, st.location, st.rotation);
    return { generated: { ...st.generated, ground: t.ground }, location: t.location, rotation: t.rotation };
  });
  // ---- a room (custom geometry editing plan, B3): a drawn room is one locked group; picked whole, the panel is the
  // room's, its walls' and roof's own sections hidden (Ungroup edits them one by one)
  // A room's wall's or roof's look name (looks.js' madeLookName), or null when it is plain.
  function rootLookName(root) {
    const o = root.userData.source, g = o.added.generated;
    if (isPlain(g)) return null;
    if (g.kind === 'fracWall') return wallLookName(o);
    if (g.kind === 'fracSlab') return madeLookName(slabLookOf(g.slab));
    return madeLookName(groundLookOf(g.ground));
  }
  // The picked group as a room: its made walls (three or more, each joined at both ends to another of them) and the
  // made slab on them (its roof), with nothing else but its building; or null.
  function roomOfSelection() {
    const { kind, group: g } = selectionGroup();
    if (kind !== 'whole' || !g) return null;
    const keys = liveKeys(g), rs = keys.filter(k => !k.startsWith('building|')).map(k => liveMembers().get(k)?.[0]).filter(Boolean);
    const walls = rs.filter(r => isMadeWall(r.userData.source)), slabs = rs.filter(r => isMadeSlab(r.userData.source));
    if (walls.length < 3 || slabs.length > 1 || walls.length + slabs.length !== rs.length) return null;
    const ids = new Set(walls.map(r => r.userData.source.id));
    if (!walls.every(r => new Set((r.userData.joins?.joins ?? []).filter(j => ids.has(j.other)).map(j => j.end)).size === 2)) return null;
    return { group: g, walls, roof: slabs[0] ?? null };
  }
  let roomShown = null;
  function roomPanel() {
    const room = roomShown = volumeRoots.has(selected) ? null : roomOfSelection();
    $('roomBox').hidden = !room;
    if (!room) return;
    $('wallBox').hidden = $('slabBox').hidden = true;
    const box = new THREE.Box3();
    for (const r of room.walls) box.expandByObject(r);
    const tiles = [Math.round((box.max.x - box.min.x) / TILE), Math.round((box.max.z - box.min.z) / TILE)];
    const w = room.walls[0].userData.source.added.generated.wall, names = new Set(room.walls.map(rootLookName));
    const tool = room.walls.every(r => {
      const wall = r.userData.source.added.generated.wall;
      return wall.free === 1 ? toolFree('fracWall', wall) : toolWall(wall);
    });
    const storeys = storeyWords(wallHeightOf(w).storeys);
    $('roomHead').textContent = `Room · ${tiles[0]} by ${tiles[1]} tiles`;
    $('roomState').textContent = `${plural(room.walls.length, 'wall')}, ${storeys}${room.roof ? ', a roof' : ''} · picked as one`;
    $('roomSize').textContent = `${plural(room.walls.length, 'wall')}, ${storeys}${room.roof ? ', a roof' : ''}. Picked as one: it moves, turns and copies whole. Ungroup it to edit its walls one by one: their gaps, doors and own looks.`;
    const wallWord = names.size > 1 ? 'Walls: mixed looks' : names.has(null) ? 'Walls: no look chosen' : `Walls: ${[...names][0]}`;
    $('roomWallsLook').textContent = wallWord;
    $('roomWallsLook').classList.toggle('warn', names.has(null));
    $('roomWallsChoose').disabled = !tool;
    const onMaterials = materialAction('roomWalls', room.walls[0], tool, room.walls);
    $('roomWallsChoose').onclick = () => openLookPicker('wall', { onChoose: look => setMadeLook(room.walls[0], 'wall', look),
                                                                  saved: savedSide(room.walls[0]), onMaterials });
    $('roomWallsPlain').disabled = !tool || (names.size === 1 && names.has(null));
    // (its walls' inside and outside, where none is plain: as its first wall shows them, "mixed" where they differ)
    const walls = room.walls.map(r => freeRequest(r.userData.source.added.generated).wall);
    const shows = (wall, X) => { const f = faceOf(wall, X); return JSON.stringify([f.look?.mesh ?? ownMesh(wall), f.side]); };
    const mixed = Object.fromEntries(FACES.map(X => [X, new Set(walls.map(x => shows(x, X))).size > 1]));
    faceRows('room', names.has(null) ? null : walls[0], room.walls[0].userData.source.materials ?? [], { tool, lookName: [...names][0] ?? '', mixed });
    if (!names.has(null)) zones.zoneRoom(room.walls);
    $('roomRoofRow').hidden = $('roomRoofMaterialRow').hidden = !room.roof;
    if (room.roof) {
      const slab = room.roof.userData.source.added.generated.slab, canEdit = slab.free === 1 ? toolFree('fracSlab', slab) : toolSlab(slab);
      const browse = materialAction('roomRoof', room.roof, canEdit);
      $('roomRoofChoose').onclick = () => openLookPicker('slab', { onChoose: look => setMadeLook(room.roof, 'slab', look), onMaterials: browse });
      const name = rootLookName(room.roof);
      $('roomRoofLook').textContent = name ? `Roof: ${name}` : 'Roof: no look chosen';
      $('roomRoofLook').classList.toggle('warn', !name);
      $('roomRoofPlain').disabled = !name;
    }
    // (a room with a roof keeps its height: its roof and building stand on its walls' tops)
    $('roomStoreysRow').hidden = Boolean(room.roof);
    storeyButtons('room', tool && !room.roof ? w : null);
  }
  $('roomWallsPlain').onclick = () => { const r = roomShown; if (r) setMadeLook(r.walls[0], 'wall', plainLook('wall')); };
  $('roomRoofPlain').onclick = () => { const r = roomShown; if (r?.roof) setMadeLook(r.roof, 'slab', plainLook('slab', r.roof.userData.source.added.generated.slab)); };
  // (a room with no roof: its walls a storey lower or taller, in one undo step; each wall stepped as its numbers take it,
  // a free-form wall's top a storey of its look higher or lower: steppedStoreys)
  function roomStoreys(step) {
    const r = roomShown;
    if (!r) return;
    const before = r.walls.map(wallState), stepped = before.map(s => steppedStoreys(s.generated.wall, step));
    if (stepped.some(s => !s)) return;
    r.walls.forEach((root, k) => setWall(root, { ...before[k], generated: { ...before[k].generated, wall: stepped[k].wall } }, before[k]));
    gizmo.joinLast(r.walls.length);
    flashHint(`Its walls now ${storeyWords(wallHeightOf(stepped[0].wall).storeys)} · Ctrl+Z puts them back`);
  }
  $('roomStoreys').onclick = () => roomStoreys(1);
  $('roomShorter').onclick = () => roomStoreys(-1);
  // The boxes of the doors drawn now (copies, and the map's own where they stand), game units [x0, x1, y0, y1, z0, z1].
  function doorBoxes(except) {
    const out = [];
    for (const r of roots.values()) {
      if (r === except || r.userData.deleted || !r.visible || r.userData.source.actorClass !== 'XComInteractiveLevelActor') continue;
      const b = boxOf(r);
      if (b) out.push(b);
    }
    return out;
  }
  function openingWorldBox(root, p) {
    root.updateMatrixWorld(true);
    const pts = [], half = wallSpec(root.userData.source.added?.generated?.wall).half;
    for (const x of [p.x0, p.x1]) for (const y of [-half, half]) for (const z of [p.z0, p.z1]) {
      const v = new THREE.Vector3(x, z, y).applyMatrix4(root.matrixWorld);
      pts.push([v.x, v.z, v.y]);
    }
    return [0, 1, 2].flatMap(k => [Math.min(...pts.map(q => q[k])), Math.max(...pts.map(q => q[k]))]);
  }
  // (as the compiler's overlaps_by: across at all, along and up by more than `least`)
  function boxesMeet(a, b, least) {
    const along = a[1] - a[0] >= a[3] - a[2] ? 0 : 1, over = [0, 1, 2].map(k => Math.min(a[2 * k + 1], b[2 * k + 1]) - Math.max(a[2 * k], b[2 * k]));
    return over[along] > least && over[2] > least && over[1 - along] > 0;
  }
  // Add gap (19 November 2026: one button for the doorway's and the window's, as gaps are one kind): a gap
  // shaped as the game's doorways, which its middle handle takes up to make a window. (`kind` 'window': the tests'.)
  $('wallGap').onclick = () => addWallOpening('doorway');
  function addWallOpening(kind = 'doorway') {
    const root = madeWallRoot(selected);
    if (!root) return;
    const r = withOpening(root.userData.source.added.generated.wall, kind);
    if (!r) { flashHint('Every tile of the wall has an opening'); return; }
    setWallFocus({ id: root.userData.source.id, index: r.index });
    changeWall(s => ({ ...s, generated: { ...s.generated, wall: r.wall } }));
    flashHint('Added a gap · its blue handles move and size it, and cut the wall to its edges; drag its middle up to make a window');
  }
  $('wallFlip').onclick = () => changeWall(s => {
    const f = flippedWall(s.generated.wall, s.location, s.rotation);
    return { generated: { ...s.generated, wall: f.wall }, location: f.location, rotation: f.rotation };
  });
  $('wallShuffle').onclick = () => changeWall(s => ({ ...s, generated: { ...s.generated, wall: reshuffled(s.generated.wall) } }));
  // ---- the commands of design A (the improvements plan, 10.6): Pivot to corner, Taller than its look, Join ends
  const KEY = { fracWall: 'wall', fracSlab: 'slab', ground: 'ground' };
  // Pivot to corner (D1): renumbered from its low corner, its pivot moved there, nothing moving in the world: its
  // numbers, blasts and texture offsets shifted by what its origin moves (made_free.js pivotedToCorner); one undo step
  function pivotToCorner() {
    changeWall(s => {
      const g = freeRequest(s.generated), key = KEY[g.kind], r = pivotedToCorner(g.kind, g[key], g.blasts ?? null);
      if (!r.shift.some(v => Math.abs(v) > 1e-9)) { flashHint('Its pivot is at its corner already'); return null; }
      // (the shift in the piece's frame, turned into the world's by its pose)
      const at = new THREE.Vector3(r.shift[0], r.shift[2], r.shift[1]).applyMatrix4(actorMatrix(s.location, s.rotation));
      const location = [at.x, at.z, at.y].map(v => Math.round(v * 1e4) / 1e4);
      const after = { generated: { ...g, [key]: r.numbers, ...(r.blasts ? { blasts: r.blasts } : {}) }, location, rotation: s.rotation };
      if (s.surfacePaint) {
        after.surfacePaint = transformedPaint(s.surfacePaint, { shift: r.shift });
        if (!validPaintRecords([after])) { flashHint('Moving the pivot would put the paint outside its limits.'); return null; }
      }
      flashHint('Its pivot is at its low corner now: nothing moved · Ctrl+Z puts it back');
      return after;
    });
  }
  for (const id of ['wallPivot', 'slabPivot', 'groundPivot']) $(id).onclick = e => { pivotToCorner(); e.currentTarget.blur(); };
  segmented($('wallTall'), () => changeWall(s => {
    const g = freeRequest(s.generated);
    return { ...s, generated: { ...g, wall: { ...g.wall, tall: $('wallTall').value } } };
  }));
  // The made walls picked now (their roots), for Join ends.
  const pickedWalls = () => gizmo.picks().ids.map(id => madeWallRoot(id)).filter(Boolean);
  function capPlan(pair) {
    if (pair.length !== 2 || gizmo.picks().ids.length !== 2 || gizmo.selection().length !== 2
        || pair.some(({userData: {source: s}}) => groupIndex.has('added|' + s.actor) || s.prefab || s.partner
          || gizmo.linkedCount(s.id)))
      return {refused: 'Pick two ungrouped, unlinked walls.'};
    return joinWallCap(pair.map(root => {
      const {durability, flags, hidesWithFloor} = root.userData;
      return {...wallState(root), durability, flags, hidesWithFloor, tinted: root.userData.source.added.tinted};
    }));
  }
  $('wallJoinCap').onclick = e => {
    e.currentTarget.blur();
    const pair = pickedWalls(), plan = capPlan(pair);
    if (plan.refused) { flashHint(plan.refused); return; }
    const root = pair[plan.support], before = wallState(root);
    removeCap(pair[1 - plan.support]);
    setWall(root, {...before, generated: plan.generated}, before);
    gizmo.joinLast(2);
    flashHint((plan.trimChanged ? 'Joined the cap and applied its material to the wall trim' : 'Joined the cap to the wall')
      + ' · Ctrl+Z restores both walls');
  };
  $('wallJoin').onclick = e => {
    e.currentTarget.blur();
    const [ra, rb] = pickedWalls();
    if (!ra || !rb) return;
    const a = wallState(ra), b = wallState(rb), ga = freeRequest(a.generated), gb = freeRequest(b.generated);
    const joined = joinedEnds({ location: a.location, rotation: a.rotation, wall: ga.wall },
                              { location: b.location, rotation: b.rotation, wall: gb.wall });
    if (!joined) { flashHint("These walls run alongside each other: their ends don't meet"); return; }
    // (only the walls whose numbers change are set: each one an undo step, joined as one)
    const changes = [[ra, a, { ...a, generated: { ...ga, wall: joined[0] } }], [rb, b, { ...b, generated: { ...gb, wall: joined[1] } }]]
      .filter(([, before, after]) => JSON.stringify(after.generated) !== JSON.stringify(before.generated));
    if (!changes.length) { flashHint('Their ends meet already'); return; }
    for (const [root, before, after] of changes) setWall(root, after, before);
    gizmo.joinLast(changes.length);
    gizmo.setSelection([ra.userData.source.id, rb.userData.source.id]);
    flashHint('Joined their ends where their lines cross: they meet in a mitred corner · Ctrl+Z undoes it');
  };
  // Delete with an opening's handle last touched takes that opening out (the wall stays): true when it did.
  function deleteWallOpening() {
    const slabRoot = madeRoot(selected);
    if (slabRoot && isMadeSlab(slabRoot.userData.source) && wallFocus?.id === slabRoot.userData.source.id && handleWall()) {
      const index = wallFocus.index;
      if (index >= (slabRoot.userData.source.added.generated.slab.holes ?? []).length) return false;
      setWallFocus(null);
      changeWall(st => ({ ...st, generated: { ...st.generated, slab: withoutHole(st.generated.slab, index) } }));
      flashHint('Filled the hole · Ctrl+Z opens it again');
      return true;
    }
    const root = madeWallRoot(selected);
    if (!root || wallFocus?.id !== root.userData.source.id || !handleWall()) return false;
    const index = wallFocus.index;
    if (index >= (root.userData.source.added.generated.wall.openings ?? []).length) return false;
    setWallFocus(null);
    changeWall(s => ({ ...s, generated: { ...s.generated, wall: withoutOpening(s.generated.wall, index) } }));
    flashHint('Removed the opening · Ctrl+Z puts it back');
    return true;
  }

  // A material can finish loading after the edit. Refresh the room's swatches together, keeping its inside
  // and outside controls pointed at all the walls, even when just one wall's drawing changed.
  function refreshMadePanel(root) {
    if (roomShown && (roomShown.walls.includes(root) || roomShown.roof === root)) { roomPanel(); return; }
    const o = root.userData.source;
    if (selected === o.id) (isMadeGround(o) ? groundPanel : isMadeSlab(o) ? slabPanel : wallPanel)(root);
  }
  // After an edit (the edit hub, edit_hub.js).
  onHub('edit', 'room', () => { roomPanel(); });
  // As something is picked (the edit hub's select runs): a made piece's sections shown for it, and filled.
  onHub('select-sections', 'made', root => {
    $('wallBox').hidden = !isMadeWall(root?.userData.source);
    $('slabBox').hidden = !isMadeSlab(root?.userData.source);
    $('groundBox').hidden = !isMadeGround(root?.userData.source);
    paintSelect(root);
    $('shellBox').hidden = root?.userData.source?.added?.generated?.kind !== 'shell';
  });
  onHub('select-piece', 'made', (root, obj) => {
    if (isMadeWall(obj)) wallPanel(root);
    if (isMadeSlab(obj)) slabPanel(root);
    if (isMadeGround(obj)) groundPanel(root);
    if (obj?.added?.generated?.kind === 'shell') shellPanel(obj);
  });
  // A made shape's section (the made shells plan, section 4): what it is and that a script shapes it.
  function shellPanel(obj) {
    const words = shellWords(obj.added.generated.shell);
    $('shellHead').textContent = words.title;
    $('shellState').textContent = words.state;
    $('shellHow').textContent = words.how;
  }

  return { addWallOpening, deleteWallOpening, groundPanel, refreshMadePanel, roomOfSelection, slabPanel, wallPanel };
}
