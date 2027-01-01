// The piece list (Add): one entry for each distinct piece this map has, to place fresh copies of.
// An entry is what copying one placed instance takes along: the actor and its linked pieces (a car's body,
// glass and light bar, a prefab's parts). Instances alike in every part (class, archetype, mesh, materials,
// tint) make one entry, with a count. Only pieces the map has placed can be listed: the export holds no others.
// In the prefab builder the same list is This prefab: the pieces the prefab holds now, each as it stands (S19).
import * as THREE from 'three';
import { builderMode, data } from './editor_state.js';
import { actorLine, filterSummary, outcomeLine, pieceLabel } from './library_controls.js';
import { withoutLocalLights } from './lighting.js';
import { destroyedLook, matchesActor, outcomeLabel, pieceKind, inKind, setActorOptions, setKindOptions } from './piece_categories.js';
import { short } from './dom_words.js';
import { stateOfRoot } from './piece_records.js';
import { defaultDurability } from './durability.js';
import { stateHint } from './prop_breaking.js';
// Every piece is in a family (the compiler's FAMILIES, served by tools/viewer/families.py with the map's assemblies),
// which says whether the Build makes it: static scenery, destructible props, collectibles, ladders, doors, cars, vans,
// fracturing pieces (walls, storey floors) and physics props build; a class with no family of its own is drawn and
// saved, and the Build leaves its edits out with the reason. A piece of one of the map's assemblies (a car's parts,
// a door's leaf and frame, a ladder) takes the assembly's family, any other piece its class's; a piece naming a
// partner it isn't assembled with counts as a car's, as the compiler counts it (tools/editor/compiler.py family_of).
// A fracturing piece keeps the pose rule on its own (pieceGrid), as the assemblies do.
let families = null, assemblyFamily = () => null;
/** The families table (families.json) and assemblyFamily(obj): the family of the map's assembly the piece is in or
 *  was copied from, or null. With no table every piece counts as building. */
export function useFamilies(table, familyOfAssembly) { families = table; assemblyFamily = familyOfAssembly; }
const pieceFamily = obj => assemblyFamily(obj) ?? (obj.partner ? 'car' : families?.classFamily[obj.actorClass] ?? 'other');
const familyRecord = obj => families?.families[pieceFamily(obj)] ?? null;
/** Whether the piece keeps the pose rule (poserule.js): whole tiles, storeys and quarter turns from its original. */
export const pieceGrid = obj => Boolean(familyRecord(obj)?.grid);
// A collectible (a UFO power core and the like) is mission loot: at a mission's end the game counts every collectible
// in the level's actor list, an intact one as its item and a damaged one as the damaged item. The Build makes a
// collectible's copy a collectible in that list, so a copy counts too; a moved original still counts once, and a
// deleted one is taken out of the list, so it no longer counts (the compiler notes the same: LOOT_NOTES in
// tools/editor/compiler.py; native_edit.py).
export const lootNote = obj => (obj.actorClass !== 'XComCollectible' ? null
  : obj.added ? { label: 'Mission loot', title: 'A copy of a collectible: the Build makes it a collectible too, so the game counts it as mission loot, as it does the original. Its first damage destroys it, and a damaged one counts as the damaged item' }
  : { label: 'Mission loot', title: 'A collectible: the game counts it as mission loot at the mission\'s end, a damaged one as the damaged item. Its copies count too; moved, it still counts once; deleted, it no longer counts' });
// What the game's damage does to a piece: export 17's `destruction` (the toughness the piece names, its health and
// flags; tools/viewer/scene_metadata.py has the game's rules), as the panel's Destructible and Health lines.
const FRACTURING_DAMAGE = 'explosions, fire, lasers, plasma, heavy guns and melee';
const FLAG_WORDS = { bFragile: 'fragile', bImmuneToAreaBurnDamage: 'immune to burning', bSuccumbsToDamage: 'one damage type breaks it' };
/** { destructible, health (null when there is none to show), title } for a piece of an export of `version`. */
export function destructionNote(obj, version) {
  if (!(version >= 17) || obj.destruction === undefined) return { destructible: 'Unknown: export the map again', health: null,
    title: 'Exports before version 17 don\'t record toughness: delete the map\'s export folder and open the map again' };
  const d = obj.destruction;
  if (!d) return { destructible: 'No', health: null, title: `A ${obj.actorClass} has no toughness or health: the game's damage doesn't break it` };
  const flags = d.flags.filter(f => f !== 'bInvincible').map(f => FLAG_WORDS[f] ?? f);
  const why = d.defaulted ? 'no toughness set: the class default' : d.toughness;
  const health = d.health != null ? `${d.health} (${[why, ...flags].join(', ')})`
    : d.toughness ? `Unknown (${d.toughness} is in another package)` : null;
  if (d.kind === 'fracture') {
    const hp = defaultDurability(obj);
    if (hp === 'indestructible') return { destructible: 'No', health: null,
      title: 'This floor holds by default. Choose Custom durability to let it break.' };
    const source = [d.toughness || 'no toughness set', ...flags].join(', ');
    return { destructible: 'Yes, a part at a time', health: hp == null ? health : `${hp} per fragment (${source})`,
      title: 'Each fragment takes damage from every affected tile column it touches. A blast can hit it more than once. '
        + 'Fragile fragments and fragments without a toughness setting start with 1 HP.' };
  }
  if (d.flags.includes('bInvincible')) {
    const only = d.flags.includes('bSuccumbsToDamage');
    return { destructible: only ? 'Only by one damage type' : 'No: invincible', health: only ? health : null,
      title: `Its toughness, ${d.toughness}, is invincible: ${only ? 'only the one damage type it succumbs to hurts it' : 'damage doesn\'t break it'}` };
  }
  const damage = `Hits take their damage off its health (75 to 125% of each hit's), and at 0 it is destroyed. ${d.flags.includes('bFragile')
    ? 'Any damage can hurt a fragile prop.' :`Damage depends on the game version and weapon. Typical sources include ${FRACTURING_DAMAGE}.`}`;
  if (obj.actorClass === 'XComCollectible') return { destructible: 'Yes: its first damage destroys it', health,
    title: `A collectible blows itself up as soon as it is damaged, whatever its health. ${damage}` };
  return { destructible: d.flags.includes('bFragile') ? 'Yes, by any damage' : 'Yes', health,
    title: [damage, stateHint(obj)].filter(Boolean).join(' ') };
}
const ROLES = { interior: 'Play area', backdrop: 'Backdrop', roof: 'Roofs', helper: 'Helpers' };
const SORTS = {
  name: (a, b) => a.name.localeCompare(b.name) || b.count - a.count,
  size: (a, b) => b.extent - a.extent || a.name.localeCompare(b.name),
  count: (a, b) => b.count - a.count || a.name.localeCompare(b.name),
};
const THUMB = 48;   // thumbnail size, CSS pixels
// a picture's size in the Add panel made large (its maximise button: the look picker's way, a grid of cards), CSS pixels
export const LARGE_THUMB = 168;
// The Lights kind: entries lights_wiring.js makes for a new point or spot light (editor lights plan 3.3), with `light` set to the
// light's kind, `colour` (0 to 1) and `detail`; no sources and no thumbnail scene, an icon drawn instead.
const LIGHTS = 'Lights';
/** A light entry's icon: a bulb with its glow for a point light, a lamp head with its cone and pool for a spot light,
 *  in the light's colour. */
function drawLightIcon(canvas, kind, colour) {
  const g = canvas.getContext('2d'), s = canvas.width, rgb = colour.map(c => Math.round(Math.min(1, c) * 255)).join(', ');
  g.fillStyle = '#1f2a33'; g.fillRect(0, 0, s, s);
  g.save(); g.scale(s / 48, s / 48);
  if (kind === 'point') {
    const glow = g.createRadialGradient(24, 21, 2, 24, 21, 22);
    glow.addColorStop(0, `rgba(${rgb}, 0.95)`); glow.addColorStop(0.45, `rgba(${rgb}, 0.35)`); glow.addColorStop(1, `rgba(${rgb}, 0)`);
    g.fillStyle = glow; g.fillRect(0, 0, 48, 48);
    g.fillStyle = `rgb(${rgb})`; g.strokeStyle = '#0d1418'; g.lineWidth = 1.5;
    g.beginPath(); g.arc(24, 20, 8, Math.PI * 0.8, Math.PI * 2.2); g.lineTo(28, 32); g.lineTo(20, 32); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = '#8a9da9'; g.fillRect(20, 33, 8, 3); g.fillRect(21, 37, 6, 2);
  } else {
    const cone = g.createLinearGradient(0, 12, 0, 42);
    cone.addColorStop(0, `rgba(${rgb}, 0.8)`); cone.addColorStop(1, `rgba(${rgb}, 0.12)`);
    g.fillStyle = cone; g.beginPath(); g.moveTo(20, 13); g.lineTo(28, 13); g.lineTo(40, 40); g.lineTo(8, 40); g.closePath(); g.fill();
    g.fillStyle = `rgba(${rgb}, 0.55)`; g.beginPath(); g.ellipse(24, 40, 16, 4, 0, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#8a9da9'; g.strokeStyle = '#0d1418'; g.lineWidth = 1.5;
    g.beginPath(); g.moveTo(18, 5); g.lineTo(30, 5); g.lineTo(28, 13); g.lineTo(20, 13); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = `rgb(${rgb})`; g.fillRect(20, 12, 8, 2);
  }
  g.restore();
}
/** A landing zone entry's icon: the drop zone's box, the six soldier points and the arrow they face along. */
function drawZoneIcon(canvas) {
  const g = canvas.getContext('2d'), s = canvas.width;
  g.fillStyle = '#1f2a33'; g.fillRect(0, 0, s, s);
  g.save(); g.scale(s / 48, s / 48);
  g.strokeStyle = '#5ab0ff'; g.lineWidth = 2; g.strokeRect(14, 30, 20, 12);
  g.fillStyle = '#5ab0ff';
  for (const [x, y] of [[12, 14], [24, 10], [36, 14], [12, 23], [24, 19], [36, 23]]) { g.beginPath(); g.arc(x, y, 3, 0, Math.PI * 2); g.fill(); }
  g.beginPath(); g.moveTo(24, 6); g.lineTo(20, 2); g.moveTo(24, 6); g.lineTo(28, 2); g.stroke();
  g.restore();
}
// A new diagonal cover mark's icon (diagonal_wiring.js diagonalEntries): a tile's outline with an arrow to its corner, in
// the Diagonal cover view's teal
function drawDiagonalIcon(canvas) {
  const g = canvas.getContext('2d'), s = canvas.width;
  g.fillStyle = '#1f2a33'; g.fillRect(0, 0, s, s);
  g.save(); g.scale(s / 48, s / 48);
  g.strokeStyle = '#82d5ce'; g.lineWidth = 2; g.strokeRect(9, 9, 30, 30);
  g.beginPath(); g.moveTo(24, 24); g.lineTo(35, 13); g.moveTo(35, 13); g.lineTo(27, 13); g.moveTo(35, 13); g.lineTo(35, 21); g.stroke();
  g.restore();
}
// A new spawn point's icon (spawns_wiring.js spawnAddEntries): the Spawns view's marker, an orange ring for a pod, a
// green dot for a Meld point and a grey box for a no-spawn volume, in its halo; the EXALT view's violet gem for a radar
// array
function drawSpawnIcon(canvas, kind) {
  const g = canvas.getContext('2d'), s = canvas.width, colour = { pod: '#ff9f43', noSpawn: '#8a94a6', radar: '#a55eea' }[kind] ?? '#20bf6b';
  g.fillStyle = '#1f2a33'; g.fillRect(0, 0, s, s);
  g.save(); g.scale(s / 48, s / 48);
  g.strokeStyle = colour; g.globalAlpha = 0.45; g.lineWidth = 3;
  g.beginPath(); g.arc(24, 24, 18, 0, Math.PI * 2); g.stroke();
  g.globalAlpha = 1;
  if (kind === 'pod') { g.lineWidth = 4; g.beginPath(); g.arc(24, 24, 9, 0, Math.PI * 2); g.stroke(); }
  else if (kind === 'noSpawn') {
    g.lineWidth = 2.5; g.globalAlpha = 0.25; g.fillStyle = colour; g.fillRect(14, 16, 20, 16); g.globalAlpha = 1;
    g.strokeRect(14, 16, 20, 16); g.beginPath(); g.moveTo(14, 16); g.lineTo(19, 11); g.lineTo(39, 11); g.lineTo(34, 16);
    g.moveTo(39, 11); g.lineTo(39, 27); g.lineTo(34, 32); g.stroke();
  } else if (kind === 'radar') {
    g.fillStyle = colour; g.beginPath(); g.moveTo(24, 13); g.lineTo(33, 24); g.lineTo(24, 35); g.lineTo(15, 24); g.closePath(); g.fill();
  } else { g.fillStyle = colour; g.beginPath(); g.arc(24, 24, 8, 0, Math.PI * 2); g.fill(); }
  g.restore();
}
const tiles = units => Math.max(1, Math.round(units / 96));   // a floor piece's size across in whole tiles (a curb drops out)
// The package path an archetype sits in: a prefab's parts share their prefab's (VEH_MovingVan.Prefab.PRE_MovingVanA).
const outer = a => (a && a !== 'None' && a.includes('.') ? a.slice(0, a.lastIndexOf('.')) : null);
const recipe = o => [o.actorClass, o.archetype, o.mesh, o.materials.join(','), (o.tint ?? []).join(',')].join('|');

/** The map's distinct pieces. groups: the ids of the map's own pieces as copies take them along (deleted ones
 *  included: the list is the map as exported); frameOf(source): the matrix into that actor's own frame;
 *  boundsOf(sources, frame): their box in that frame.
 *  live(root), This prefab's (the builder's): an added piece's source as it stands now (its matrix and pose where it
 *  was moved to). The list is then the prefab's own pieces, those deleted left out, each entry with its parts' states
 *  (`states`: tint, flags, blasts, as a copy takes them) and the prefab's count; made pieces, cover blocks and invisible
 *  ladders are left out, each made to its own measure (the Build menu, the Invisible rows). */
export function collectPieces({ roots, data, groups, frameOf, boundsOf, live = null }) {
  const byKey = new Map();
  const radius = s => data.meshes[s.mesh].bounds?.[6] ?? 0;
  const kept = live ? ({ userData: { source: s, deleted } }) => s.added && !deleted && !s.hidden && !s.cover && !s.ladder && !s.added.generated
                    : ({ userData: { source: s } }) => !s.hidden && !s.environment && !s.added;
  for (const ids of groups) {
    const parts = ids.map(i => roots.get(i)).filter(kept);
    if (!parts.length) continue;
    const sources = parts.map(r => (live ? live(r) : r.userData.source));
    const key = sources.map(recipe).sort().join('\n');
    const known = byKey.get(key);
    if (known) { known.count++; continue; }
    // The biggest part names the entry and holds the pivot: a car's body, not its glass.
    const pivot = sources.reduce((a, b) => (radius(b) > radius(a) ? b : a));
    const frame = frameOf(pivot), box = boundsOf(sources, frame);
    // Frame the whole crown but report the same source dimensions as All maps.
    const size = (sources.some(s => s.tree) ? boundsOf(sources, frame, false) : box).getSize(new THREE.Vector3());
    const mesh = data.meshes[pivot.mesh].name, kind = pieceKind(pivot.actorClass, pieceFamily(pivot));
    const look = destroyedLook(pivot);
    // A prefab's parts go by the prefab's name; anything else by its biggest mesh.
    const prefab = sources.length > 1 && outer(pivot.archetype) && sources.every(s => outer(s.archetype) === outer(pivot.archetype))
      ? short(outer(pivot.archetype)) : null;
    const materials = sources.flatMap(s => s.materials.map(m => short(data.materials[m]?.name ?? '')));
    byKey.set(key, {
      key, id: `piece-${byKey.size}`, name: prefab ?? short(mesh), mesh, pkg: mesh.split('.')[0], kind, role: pivot.sceneryRole ?? 'interior',
      sources, pivotIndex: sources.indexOf(pivot), actorClass: pivot.actorClass, destroyedLook: look, count: 1, materials,
      ...(live ? { states: parts.map(r => stateOfRoot(r.userData)), inPrefab: true } : {}),
      // Viewer basis in the actor's frame: x is game X, y is up, z is game Y.
      frame, box, size: [size.x, size.z, size.y], extent: size.length(),
      text: [prefab ?? short(mesh), pieceLabel(prefab ?? short(mesh)), ...sources.map(s => data.meshes[s.mesh].name), ...sources.map(s => s.archetype).filter(a => a !== 'None'),
             pivot.actorClass, outcomeLabel(look), kind, ...materials].join(' ').toLowerCase(),
    });
  }
  return [...byKey.values()];
}

// One row of a list: its thumbnail (drawn here by `draw`, else by the list's painter later), the entry's name, details
// under it (`detail`: words, or a small's properties) and its tags (each a tag's properties).
function listRow(entry, pixelRatio, choose, { draw = null, sub, detail, tags, title, size = THUMB }) {
  const button = document.createElement('button');
  button.type = 'button'; button.className = 'libitem'; button.dataset.id = entry.id;
  const slot = document.createElement('span');
  slot.className = 'thumbSlot';
  button.mountThumb = ratio => {
    if (!ratio) {
      if (button.thumb) button.thumb.replaceWith(slot);
      button.thumb = null;
      return;
    }
    const px = Math.round(size * ratio);
    if (button.thumb?.width === px) return;
    const thumb = document.createElement('canvas');
    thumb.width = thumb.height = px;
    if (draw) { draw(thumb); thumb.dataset.drawn = '1'; }
    (button.thumb ?? slot).replaceWith(thumb);
    button.thumb = thumb;
  };
  const label = document.createElement('span');
  label.append(Object.assign(document.createElement('strong'), { textContent: entry.mesh ? pieceLabel(entry.name) : entry.name }),
    entry.actorClass ? actorLine(entry) : Object.assign(document.createElement('small'), { textContent: sub }),
    Object.assign(document.createElement('small'), typeof detail === 'object' ? detail : { textContent: detail }));
  if (entry.destroyedLook) label.append(outcomeLine(entry));
  const box = Object.assign(document.createElement('span'), { className: 'tags' });
  box.append(...tags.map(tag => Object.assign(document.createElement('span'), { className: 'tag', ...tag })));
  button.title = title;
  button.append(slot, label, box);
  button.onclick = choose;
  button.mountThumb(pixelRatio);
  return button;
}

// Rows for pieces of This map and recipes in either scope (`size`: the picture's, CSS pixels).
export function pieceRow(entry, pixelRatio, choose, size = THUMB) {
  if (entry.spawnAdd) {     // the Spawn points kind (spawns_wiring.js spawnAddEntries): placed with a click in the
                            // Spawns view
    return listRow(entry, pixelRatio, choose, { size, draw: c => drawSpawnIcon(c, entry.spawnAdd), sub: `Spawn points · ${entry.pkg}`,
      detail: entry.detail, title: entry.title, tags: [{ textContent: `×${entry.count}`, title: `${entry.count} on this map` }] });
  }
  if (entry.diagonal) {     // the Diagonal cover kind (diagonal_wiring.js diagonalEntries): put down with a click in the
                            // Diagonal cover view
    return listRow(entry, pixelRatio, choose, { size, draw: drawDiagonalIcon, sub: `Diagonal cover · ${entry.pkg}`, detail: entry.detail,
      title: entry.title, tags: [{ textContent: `×${entry.count}`, title: `${entry.count} diagonal cover mark${entry.count === 1 ? '' : 's'} on this map now` }] });
  }
  if (entry.zone) {     // the Landing zones kind (zones_wiring.js zoneEntries): placed with a click, as View options'
                        // button does
    return listRow(entry, pixelRatio, choose, { size, draw: drawZoneIcon, sub: `Landing zones · ${entry.pkg}`, detail: entry.detail,
      title: entry.title, tags: [{ textContent: `×${entry.count}`,
                                   title: `${entry.count} landing zone${entry.count === 1 ? '' : 's'} on this map now` }] });
  }
  if (entry.light) {
    return listRow(entry, pixelRatio, choose, { size, draw: c => drawLightIcon(c, entry.light, entry.colour), sub: `${LIGHTS} · ${entry.pkg}`,
      detail: entry.detail, title: entry.title, tags: [
        ...(entry.count ? [{ textContent: `×${entry.count}`, title: `${entry.count} ${entry.light} lights in this map` }] : [])] });
  }
  const parts = entry.sources.length > 1 ? ` · ${entry.sources.length} parts` : '';
  const [w, d, h] = entry.size.map(Math.round);
  return listRow(entry, pixelRatio, choose, { size,
    sub: `${entry.kind} · ${entry.pkg}${parts}`,
    detail: entry.ladder
      ? { textContent: 'Any height, ladder, drain pipe or alien lift: set once placed',
          title: 'Placed three storeys tall, at the middle of the tile under the cursor; its height and animation are set with its white handle and in the piece panel' }
      : entry.cover
      ? (entry.cover.type === 'floor'
        ? { textContent: 'Any size: set once placed', title: 'Placed as one tile; its width and length are set in the piece panel' }
        : { textContent: 'Any size and height, high or low: set once placed',
            title: 'Placed as one tile of high cover; its width, length, height and cover are set in the piece panel' })
      : { textContent: `${w} × ${d} × ${h}${parts}${entry.floor ? ` · floor, ${tiles(w)} × ${tiles(d)} tiles` : ''}`,
          title: 'Width × depth × height in game units (a floor tile is 96 across)' },
    // a cover block, invisible floor or invisible ladder (cover_wiring.js coverEntries) is the editor's own piece: none
    // in the map to count
    tags: [entry.cover || entry.ladder ? { textContent: 'Invisible', title: 'Hidden in the game' }
                       : { textContent: `×${entry.count}`, title: `${entry.count} in this ${entry.inPrefab ? 'prefab' : 'map'}` }],
    title: entry.title ?? [entry.name, entry.mesh, entry.actorClass, outcomeLabel(entry.destroyedLook), `${entry.kind} · ${entry.pkg}`,
      entry.size.join(' × '), ...[...new Set(entry.materials)].map(m => `Material: ${m}`)].filter(Boolean).join('\n'),
  });
}

/** The panel: filter, kind, where and sort; rows with a thumbnail, name, kind, size and count.
 *  preview(entry) gives a drawn-only copy in the entry's frame (or null); onChoose(entry or null) on a click. */
export function createPieceBrowser({ els, renderer, preview, onChoose, prepare = () => null }) {
  let entries = null, chosen = null, queue = [], large = false, shown = [], mounted = new Set();
  const rows = new Map();
  // Thumbnails use the main renderer so they share the view's tone mapping and colour.
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#1f2a33');
  const key = new THREE.DirectionalLight(0xfff4e6, 2.4);
  key.position.set(0.7, 1, 0.9);
  scene.add(new THREE.HemisphereLight(0xdde8f0, 0x4a4540, 2.2), key);
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 10000);
  const view = new THREE.Vector3(1, 0.9, 1.3).normalize();

  function load(list) {
    // (a list collected again, This prefab's as the prefab changes: a row whose count changed is made again, a row of
    // an entry gone is let go, and the menus keep what they show)
    const was = new Map((entries ?? []).map(e => [e.key, e.count])), now = new Map(list.map(e => [e.key, e.count]));
    for (const k of [...rows.keys()]) if (now.get(k) !== was.get(k)) rows.delete(k);
    entries = list;
    setKindOptions(els.kind, entries);
    setActorOptions(els, entries);
    const roles = [...new Set(entries.filter(e => !e.light && !e.zone && !e.spawnAdd).map(e => e.role))], where = els.where.value;
    els.where.replaceChildren(new Option('Anywhere', 'all'), ...roles.map(r => new Option(ROLES[r] ?? r, r)));
    if (roles.includes(where)) els.where.value = where;
    els.where.hidden = roles.length < 2;
  }
  function row(entry) {
    if (!rows.has(entry.key)) {
      // (a row stands for its key: a click chooses that key's entry as the list has it now)
      const current = () => entries?.find(e => e.key === entry.key) ?? entry;
      rows.set(entry.key, pieceRow(entry, null, () => onChoose(chosen?.key === entry.key ? null : current()), large ? LARGE_THUMB : THUMB));
    }
    return rows.get(entry.key);
  }
  function render() {
    if (!entries) return;
    const words = els.filter.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const kind = els.kind.value, actor = els.actor.value, destroyed = els.destroyed.value;
    shown = entries.filter(e => inKind(e, kind) && matchesActor(e, actor, destroyed)
      && (els.where.value === 'all' || e.light || e.zone || e.spawnAdd || e.role === els.where.value) && words.every(w => e.text.includes(w)));
    shown.sort(SORTS[els.sort.value]);
    els.list.replaceChildren(...shown.map(row));
    for (const [k, b] of rows) b.classList.toggle('on', k === chosen?.key);
    // pieces and lights counted apart
    const count = (list, what) => list.filter(e => (what === 'light' ? Boolean(e.light) : !e.light && !e.zone && !e.spawnAdd)).length;
    const say = (n, of, what) => (n === of ? `${of} ${what}${of === 1 ? '' : 's'}` : `${n} of ${of} ${what}s`);
    const total = [count(shown, 'piece') && say(count(shown, 'piece'), count(entries, 'piece'), 'piece'),
                   count(shown, 'light') && say(count(shown, 'light'), count(entries, 'light'), 'light')].filter(Boolean).join(' and ');
    const empty = builderMode && !entries.some(e => e.inPrefab);
    const heading = builderMode ? 'This prefab' : data?.name;
    els.foot.replaceChildren(...(heading && !empty
      ? [Object.assign(document.createElement('strong'), { textContent: pieceLabel(heading), title: heading })] : []),
      empty ? 'Nothing in the prefab yet: All maps has every piece of the game'
        : shown.length ? total || `${shown.length} shown` : 'No piece matches');
    filterSummary(els.list.parentElement);
    windowPictures();
  }
  // Keep the lightweight buttons in keyboard and search order. Only the visible rows and
  // one row on each side get a canvas. Binary search works for both rows and the card grid.
  function windowPictures() {
    const next = new Set(), visible = [], nearby = [], ratio = renderer.getPixelRatio();
    if (!els.panel.hidden && shown.length && els.list.clientHeight) {
      const bounds = els.list.getBoundingClientRect(), extra = large ? 250 : 75;
      let first = 0, end = shown.length;
      while (first < end) {
        const mid = (first + end) >> 1;
        if (row(shown[mid]).getBoundingClientRect().bottom < bounds.top - extra) first = mid + 1;
        else end = mid;
      }
      for (let i = first; i < shown.length; i++) {
        const entry = shown[i], item = row(entry), rect = item.getBoundingClientRect();
        if (rect.top > bounds.bottom + extra) break;
        next.add(item);
        (rect.bottom > bounds.top && rect.top < bounds.bottom ? visible : nearby).push(entry);
      }
    }
    for (const item of mounted) if (!next.has(item)) item.mountThumb(null);
    mounted = next;
    for (const item of mounted) item.mountThumb(ratio);
    queue = [...visible, ...nearby].filter(e => !row(e).thumb.dataset.drawn);
  }
  els.list.addEventListener('scroll', windowPictures, { passive: true });
  new ResizeObserver(windowPictures).observe(els.list);
  /** Draw pictures ({ object, box, thumb: a canvas } each) as the list's own are drawn, each at its canvas's size; only
   *  while a frame is drawn, before the view. False when the view is too small to draw in. */
  function paintThumbs(jobs) {
    const size = renderer.getSize(new THREE.Vector2()), canvas = renderer.domElement, ratio = renderer.getPixelRatio();
    const cssOf = thumb => Math.max(1, Math.round(thumb.width / ratio));
    if (jobs.some(({ thumb }) => size.x < cssOf(thumb) || size.y < cssOf(thumb))) return false;
    renderer.setScissorTest(true);
    withoutLocalLights(() => {
      for (const { object, box, thumb } of jobs) {
        const css = cssOf(thumb), px = Math.round(css * ratio);
        renderer.setViewport(0, 0, css, css); renderer.setScissor(0, 0, css, css);
        const sphere = box.getBoundingSphere(new THREE.Sphere()), r = Math.max(sphere.radius, 1);
        const distance = r / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2)) * 1.02;
        camera.position.copy(sphere.center).addScaledVector(view, distance);
        camera.near = Math.max(0.1, distance - r * 1.5); camera.far = distance + r * 1.5;
        camera.lookAt(sphere.center); camera.updateProjectionMatrix();
        scene.add(object); renderer.render(scene, camera); scene.remove(object);
        object.traverse(part => part.isSkinnedMesh && part.skeleton.dispose());
        thumb.getContext('2d').drawImage(canvas, 0, canvas.height - px, px, px, 0, 0, thumb.width, thumb.height);
        thumb.dataset.drawn = '1';
      }
    });
    renderer.setScissorTest(false); renderer.setViewport(0, 0, size.x, size.y);
    return true;
  }
  /** Draw one larger picture (the look picker's, look picker plan P0): `object` framed by `box` into `canvas` at its
   *  own size and shape, lit and seen as the list's pictures are; only while a frame is drawn, before the view. False
   *  when the view is too small to draw in. */
  function paintPicture(object, box, canvas) {
    const size = renderer.getSize(new THREE.Vector2()), target = renderer.domElement, ratio = renderer.getPixelRatio();
    // (the canvas's shape kept: a view smaller than it draws smaller, scaled up)
    const fit = Math.min(1, size.x * ratio / canvas.width, size.y * ratio / canvas.height);
    const w = Math.round(canvas.width / ratio * fit), h = Math.round(canvas.height / ratio * fit);
    if (w < 64 || h < 48) return false;
    const viewport = renderer.getViewport(new THREE.Vector4()), scissor = renderer.getScissor(new THREE.Vector4());
    const enabled = renderer.getScissorTest(), previous = camera.clone();
    try {
      const aspect = w / h, fov = camera.fov;
      renderer.setScissorTest(true);
      renderer.setViewport(0, 0, w, h); renderer.setScissor(0, 0, w, h);
      withoutLocalLights(() => {
        const sphere = box.getBoundingSphere(new THREE.Sphere()), r = Math.max(sphere.radius, 1);
        // (the sphere fits the narrower of the two angles)
        const half = Math.min(THREE.MathUtils.degToRad(fov / 2), Math.atan(Math.tan(THREE.MathUtils.degToRad(fov / 2)) * aspect));
        const distance = r / Math.sin(half) * 1.02;
        camera.aspect = aspect;
        camera.position.copy(sphere.center).addScaledVector(view, distance);
        camera.near = Math.max(0.1, distance - r * 1.5); camera.far = distance + r * 1.5;
        camera.lookAt(sphere.center); camera.updateProjectionMatrix();
        scene.add(object);
        try { renderer.render(scene, camera); }
        finally { scene.remove(object); }
        const pw = Math.round(w * ratio), ph = Math.round(h * ratio);
        canvas.getContext('2d').drawImage(target, 0, target.height - ph, pw, ph, 0, 0, canvas.width, canvas.height);
      });
    } finally {
      camera.copy(previous);
      renderer.setScissorTest(enabled);
      renderer.setScissor(scissor);
      renderer.setViewport(viewport);
    }
    return true;
  }
  // A pending row has geometry for placement but its picture needs the actual materials.
  // Limit concurrent requests and let a scroll, close or filter change discard its draw.
  const waiting = new Set(), failed = new Set();
  // Called each frame before the view is drawn.
  function drawThumbs() {
    if (!queue.length || els.panel.hidden) return;
    const size = renderer.getSize(new THREE.Vector2()), jobs = [], need = large ? LARGE_THUMB : THUMB;
    if (size.x < need || size.y < need) return;
    for (let n = 0; n < 4 && queue.length && waiting.size < 4; n++) {
      const entry = queue.shift();
      if (waiting.has(entry) || failed.has(entry)) continue;
      const pending = prepare(entry.sources ?? []);
      if (pending) {
        waiting.add(entry);
        pending.catch(() => failed.add(entry)).finally(() => {
          waiting.delete(entry);
          if (!els.panel.hidden && mounted.has(rows.get(entry.key))) windowPictures();
        });
        continue;
      }
      const object = preview(entry);
      if (object) jobs.push({ object, box: entry.box, thumb: row(entry).thumb });
    }
    paintThumbs(jobs);
  }
  els.filter.addEventListener('input', render);
  els.filter.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    if (els.filter.value) { els.filter.value = ''; render(); } else els.filter.blur();
    e.preventDefault();
  });
  for (const el of [els.kind, els.where, els.actor, els.destroyed, els.sort]) el.addEventListener('change', () => {
    els.list.scrollTop = 0;
    render();
  });

  return {
    get open() { return !els.panel.hidden; },
    /** Show or hide the panel; collect() gives the entries the first time it opens, and again with `fresh` (This
     *  prefab: the prefab's pieces as they are now). */
    show(on, collect, fresh = false) {
      if (on) failed.clear();
      if (on && (!entries || fresh)) load(collect());
      els.panel.hidden = !on;
      if (on) render(); else windowPictures();
    },
    /** The panel made large or back (its maximise button): the rows' pictures drawn again at their size. */
    setLarge(on) {
      if (large === Boolean(on)) return;
      large = Boolean(on); rows.clear();
      if (!els.panel.hidden) render();
    },
    /** Mark the entry being placed (null: none). */
    setChosen(entry) {
      chosen = entry;
      for (const [k, b] of rows) b.classList.toggle('on', k === entry?.key);
    },
    entries: () => entries ?? [],
    drawThumbs, paintThumbs, paintPicture, refit: windowPictures,
  };
}
