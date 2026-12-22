// The Landing zones view (refactor stage P6; Clear map plan, section 4; spawns.js holds the zones' rules: their
// soldier points, the map's own landings and which zones plain Enemy Within lands at). Each landing zone, the map's or
// the project's, is drawn as its footprint on the landing zones' layer. Here:
// - the view on or off (setZonesShown), the Normal button's Landing zones switch (setNormalZones) and the Add panel's
//   Landing zones kind (zoneEntries);
// - the zones drawn (refreshLandingZones) and the map's own landing pieces a moved zone takes along
//   (movedLandingActors);
// - a zone picked (pickZone, zoneHit), in the view or in the normal view with the switch, its gizmo (moved as the snap
//   setting says, turned by quarter turns), its panel (landingPanel, its notes and its controls) and the tiles its
//   soldiers stand on, for the tile grid (zoneFootprint);
// - the zones changed, each change one undo step (setZones, changeZone): copied, deleted, a kind or a game's mark
//   changed; a zone added with a click (startZonePlacing, placeZone);
// - the missions that land at a zone (the Skyranger place plan, E1 to E4): a zone's `mission` ticks the mission levels
//   whose own landing is laid out there (an EXALT level's, or an added kind's donor's), one tick for each such mission
//   the project serves in the zone's panel, a level ticked on one zone at most (ticking it moves it), the zone drawn
//   once, in the missions' violet with their mark (EXALT) beside its number; a kept mission's level landing no zone ticks drawn where its level has it (levelZones), whose
//   first move writes a zone of its own ticked for it; the EXALT view's Place ticks the zone of the map's landing 1
//   (placeLevelLanding);
// - what follows a change of the cleared mark (clearedChanged), the Map menu's items among it (scene_start.js'
//   showMapMenu);
// - the map's one Skyranger, picked here as a zone is (its id SKYRANGER in pickedZone), which skyranger_wiring.js draws
//   and edits (`sky`: its draw, the pieces it hides, why it isn't copied or deleted, its quarter turn and mirror), and
//   the picked zone's own flight (stage 2: `sky.zoneFlightPanel` fills its row, the select's change is here).
//
// createZonesWiring takes what it needs of app.js as one argument object, when app.js makes it: the camera, the
// renderer and the scene, the landing zones' layer and its storage key, the other views' switches, the header's
// mission and the Clear map window's zones. Its own state is inside it (the gizmo's mode and drag, the floor tiles'
// tops); what other areas read or set (the view's switch, the Normal button's, the picked zone, the project's zones,
// whether a click places one) is editor_state.js's.
import * as THREE from 'three';
import { LEVEL, QUARTER, TILE } from './constants.js';
import { projectsAvailable } from './document_session.js';
import { onHub, runHub } from './edit_hub.js';
import { builderMode, cleared, data, diagonalOn, effectsOn, landingZones, lightsOn, normalZones, patchesOn,
         pickedSpawn, pickedZone, pieces, placing, project, roots, selected, setEffectsDirty, setLandingZones,
         setMergedBuildings, setNormalZonesValue, setPickedZone, setPlaceBanner, setZonePlacing, setZonesOn, snapMode, spawnsOn, stage,
         streamSet, volumesOn, zonePlacing, zonesOn } from './editor_state.js';
import { tileCorner } from './map_grid.js';
import { exaltKind, kindKey, zoneServes } from './missions.js';
import { uuid, zoneLevels } from './project.js';
import { mirroredYaw } from './mirror_rules.js';
import { showMapMenu } from './scene_start.js';
import { DIRECTIONS as ZONE_DIRECTIONS, draggedHeight, evacBox, explicitEw, frameMove, frameOf, groundOf, landingOwn,
         landingUnmoved, markedEw, ownLandings, ownSlots, place, placedZone, soldierSpots, turn as turnBy, unheldActors,
         yawOf } from './spawns.js';
import { levelOf } from './spawns_view.js';
import { recall, remember } from './storage.js';
import { plural } from './dom_words.js';
import { gameToView } from './handles.js';
import { createViewGizmo } from './view_gizmo.js';
import { SKYRANGER } from './skyranger_wiring.js';

export function createZonesWiring({ $, banner, camera, controls, copyThing, editChanged, flashHint, floorStays, gizmo,
                                   groundHeight, headerMission, headerMissions, isLanding, landHere, LANDING_SHOWN, landingLayer,
                                   lightButton, ownSize, projectChanged, rayAt, renderer, restingHint, select,
                                   setEffectsShown, setLightsShown, setPickedSpawn, setSpawnsShown, setVolumesShown,
                                   sky = {}, sourceBounds, stopPickBox, world, zonesNow }) {
  // ---------------------------------------------------------------- landing zones (Clear map plan, section 4)
  // Each zone drawn as its footprint: the evac zone's box (faint), the six soldier points as dots, an arrow the way the
  // squad faces, its number, and for a zone that is one of the map's own landings the grounded Skyranger's outline. A
  // click picks one (ahead of the pieces under it); dragged, it moves by whole tiles; the panel turns it, raises it,
  // orders, copies and deletes it. Every change is one undo step, and the first one makes the project's own list.
  // the Landing zones view (13 November 2026): the zones over everything, and only they are picked
  // (zonesOn, and the Normal button's switch, normalZones: editor_state.js)
  // The zones' layer shows in the Landing zones view, in the Spawns view (a click on a zone there describes it) and
  // wherever the Normal button's Landing zones switch is on, but in the Patches view (which shows a level over the dimmed
  // map alone).
  function showLandingLayer() { landingLayer.visible = zonesOn || spawnsOn || (normalZones && !patchesOn); }
  // The normal view with the switch on: a zone is picked there with the pieces, by its number or a soldier point
  const zonesInNormal = () => normalZones && Boolean(data) && data.scope === 'map' && !data.preview && !builderMode
    && !zonesOn && !volumesOn && !lightsOn && !effectsOn && !spawnsOn && !diagonalOn && !patchesOn;
  // Whether a zone can be picked in the view that is on (a zone left picked in another is let go: views.js lightButton)
  const zonesPickedHere = () => zonesOn || zonesInNormal();
  // The Landing zones view (Shift+Z): the zones shown and drawn over everything (under a floor, inside a piece), and a
  // click picks a zone or lets the picked one go, never a piece or a light. The zones' layer is put back as it was after.
  function setZonesShown(on) {
    on = Boolean(on) && Boolean(data) && data.scope === 'map' && !data.preview && !builderMode;
    if (on === zonesOn) return;
    if (on) {
      if (spawnsOn) setSpawnsShown(false);
      if (volumesOn) setVolumesShown(false);
      if (lightsOn) setLightsShown(false);
      if (effectsOn) setEffectsShown(false);
      stopPickBox(); select(null);
    } else {
      setPickedZone(null);
      stopZonePlacing();      // a zone asked for from the Add panel and not placed yet goes with its view
    }
    setZonesOn(on); showLandingLayer();
    refreshLandingZones(); lightButton();
    if (on) flashHint('Landing zones view: only landing zones are selected · Shift+Z leaves it');
  }
  // The Normal button's Landing zones switch (remembered): the zones drawn, and picked in the normal view by a click on
  // a zone's number (drawn over everything) or on a soldier point ahead of the piece behind it
  function setNormalZones(on) {
    setNormalZonesValue(Boolean(on));
    remember(LANDING_SHOWN, normalZones ? '1' : '0');
    showLandingLayer();
    if (pickedZone && !zonesPickedHere()) setPickedZone(null);
    refreshLandingZones(); lightButton();
  }
  // The piece list's Landing zones kind: one entry, placed with a click (the one way to add a zone)
  function zoneEntries() {
    if (!data || data.scope !== 'map' || data.preview || builderMode) return [];
    const count = zonesNow().length;
    return [{ key: 'zone', id: 'zone-new', zone: true, name: 'Landing zone', kind: 'Landing zones', pkg: 'where the squad lands',
              detail: 'Placed on a tile, facing north; moved and turned with its gizmo', count, builds: true,
              title: 'A new landing zone: click the tile it is to stand on. It starts as a copy of the first zone\'s kind, facing north, and is used by Long War (tick Plain EW in its panel for plain Enemy Within)',
              sources: [], pivotIndex: 0, materials: [], milestone: 1, role: null, size: [0, 0, 0], extent: 0, mesh: '',
              text: 'landing zone lz drop zone skyranger squad start spawn evac' }];
  }
  // (a zone missions land at, and a mission level's own landing: the objectives' violet, for it is the mission's own;
  // the missions' mark, missionMark, beside the number or as the level's landing's badge)
  const ZONE_OWN = 0x4aa3ff, ZONE_LWR = 0xffb347, ZONE_PICKED = 0xffffff, ZONE_LEVEL = 0xa55eea;
  // (whether the next click places a zone, zonePlacing, and the picked zone, pickedZone: editor_state.js)
  // While the zone gizmo is dragged: { id, change } drawn in place of the zone (zoneState)
  let zoneDragView = null;
  const zoneMaterial = (color, opacity, through = false) => (through
    ? new THREE.LineBasicMaterial({ color, transparent: true, opacity, depthWrite: false, depthTest: false })
    : new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false, side: THREE.DoubleSide }));
  // The zones and which are the map's own landings: { zones, own (the map's own landings), slots (zone index -> own
  // index), levels (the mission levels' own landings shown: levelZones) }
  function zoneState() {
    const zones = zonesNow().map(z => (zoneDragView?.change && z.id === zoneDragView.id ? { ...z, ...zoneDragView.change } : z)), own = data ? ownLandings(data) : [], slots = new Map(ownSlots(zones, own.length).map((z, k) => [z, k]));
    const levels = levelZones(zones).map(l => (zoneDragView?.change && l.id === zoneDragView.id ? { ...l, zone: { ...l.zone, ...zoneDragView.change } } : l));
    return { zones, own, slots, levels };
  }
  // A kept mission's level landing that no zone ticks (the Skyranger place plan, E3): each level the header's mission
  // streams that brings a landing of its own (export 54's `landings`), drawn where the level has its first landing:
  // [{ id: `level:<level>`, zone, level, own (spawns.js landingOwn) }]. Its first move writes a zone of its own ticked
  // for it (changeZone). An added kind's donor landing is placed by a tick alone (placeLevelLanding), so it is not
  // drawn until one is.
  function levelZones(zones) {
    if (!data || data.scope !== 'map' || data.preview || builderMode) return [];
    const bottom = data.tileGrid?.origin?.[2] ?? null, ticked = new Set(zones.flatMap(zoneLevels)), out = [];
    for (const level of streamSet) {
      if (ticked.has(level) || !data.streams?.[level]) continue;
      const landing = levelOf(data, level)?.landings?.[0], own = landing ? landingOwn(landing, bottom) : null;
      if (own) out.push({ id: `level:${level}`, zone: { id: `level:${level}`, ...own.zone }, level, own });
    }
    return out;
  }
  // The missions the project serves whose level brings a landing of its own, each once: [{ level, label, donor }] (a
  // kept record's level, or an added kind's donor), in the header's order: a zone's panel has a tick for each.
  function landingMissions() {
    if (!data || data.scope !== 'map' || data.preview || builderMode) return [];
    const out = [], seen = new Set();
    for (const m of headerMissions()) {
      // Paired Council choices also use kind: values, but keep their mission level's own landing.
      const kind = m.mission?.added ? m.entry?.kind : null;
      const levels = kind ? [data.donors?.[kind]?.stream].filter(Boolean) : (m.mission?.streams ?? []);
      for (const level of levels) {
        if (seen.has(level) || !levelOf(data, level)?.landings?.length) continue;
        seen.add(level);
        out.push({ level, label: m.label ?? level, donor: Boolean(kind), exalt: exaltKind(kind ?? kindKey(m.mission)) });
      }
    }
    return out;
  }
  // a level's mission's words, for the hints and notes
  const missionWords = level => landingMissions().find(m => m.level === level)?.label ?? levelLabel(level);
  // A paired rescue moves the squad start alone. The level's exit stays at its scripted position.
  // A zone shared with another mission still shows its normal evac when that mission is selected.
  const rescueLevel = () => data?.councilMissions?.['Special/Rescue']?.stream;
  const rescueNote = 'Only the squad start moves. The rescue evac stays at its original exit.';
  function rescueStart(z) {
    const level = rescueLevel();
    if (!level) return false;
    if (z.id === `level:${level}`) return true;
    const levels = zoneLevels(z);
    return levels.includes(level) && (streamSet.has(level) || (levels.length === 1 && z.lwr === false && !z.ew));
  }
  // the kinds a zone that missions land at may be (spawns.py TICK_KINDS): one place, with an evac
  // (a zone with an alternate place takes no tick either: the Codex review)
  const tickable = z => ['normal', 'inside'].includes(z?.kind ?? 'normal') && z?.alternate === undefined;
  // Where the map's own landing 1 lands as the project's zones have it (the zone that holds it, else the landing's own
  // zone), as a zone's place: { location, direction, kind }, or null on a map with no landing of its own
  function startZone(zones) {
    const mine = ownLandings(data), slots = ownSlots(zones, mine.length), z = slots.length ? zones[slots[0]] : mine[0]?.zone;
    return z ? { location: [...z.location], direction: z.direction, kind: ['normal', 'inside'].includes(z.kind) ? z.kind : 'normal' } : null;
  }
  // How far across a zone's frame stands from where the intro's dropship lands (the compiler's landing-exalt-intro,
  // stream_edits.py intro_apart): the map's one Skyranger (skyranger_wiring.js placeNow), else the map's own landing 1
  // as the project's zones move it. { units, from: the words for it }, or null with neither
  function introApart(z, zones) {
    const at = place(z).frame.location, ship = sky.placeNow?.()?.location;
    if (ship) return { units: Math.hypot(at[0] - ship[0], at[1] - ship[1]), from: 'the Skyranger' };
    const mine = ownLandings(data), landing = mine[0]?.landing, bottom = data.tileGrid?.origin?.[2] ?? null;
    if (!landing) return null;
    const slots = ownSlots(zones, mine.length), moved = slots.length ? frameMove(landing, zones[slots[0]], bottom) : null;
    const flight = moved ? moved.new[0] : frameOf(landing, bottom)?.[0];
    if (!flight) return null;
    return { units: Math.hypot(at[0] - flight[0], at[1] - flight[1]), from: "the map's landing 1" };
  }
  // (an added kind's landing this far from the intro's landing starts the squad away from it: stream_edits.py INTRO_APART)
  const INTRO_APART = 8 * TILE;
  /** A mission's landing placed by a tick (the EXALT view's Place, the Skyranger place plan E4): the level ticked on the
   *  zone that holds the map's landing 1, else on the first normal or inside zone; with no such zone, a zone of its
   *  own made where the map's landing 1 lands (else at the grid's middle). The Landing zones view opens with the zone
   *  picked; one undo step. A level ticked already has its zone picked. */
  function placeLevelLanding(level) {
    const zones = explicitZones(), have = zones.findIndex(z => zoneLevels(z).includes(level));
    if (!zonesPickedHere()) setZonesShown(true);
    if (have >= 0) { pickZone(zones[have].id); return true; }
    const slots = ownSlots(zones, ownLandings(data).length);
    const k = slots.length && tickable(zones[slots[0]]) ? slots[0] : zones.findIndex(tickable);
    const words = missionWords(level);
    if (k >= 0) {
      tickLevel(level, zones[k].id, true, `${words} lands at landing zone ${k + 1}${slots[0] === k ? ', where the map\'s landing 1 is' : ''} · move the zone, or tick another`);
      pickZone(zones[k].id);
      return true;
    }
    const start = startZone(zones) ?? gridMiddle();
    if (!start) return false;
    const id = uuid();
    setZones([...zones, { id, ...start, mission: [level], lwr: false }], `A landing zone of its own for ${words} · move it with its arrows`);
    pickZone(id);
    return true;
  }
  // the middle of the tile grid on its first level, as a zone's place (a map with no landing of its own)
  function gridMiddle() {
    const g = data?.tileGrid;
    if (!g?.origin || !g.dimensions) return null;
    const [sx, sy] = g.size ?? [TILE, TILE];
    const x = g.origin[0] + g.dimensions[0] * sx / 2, y = g.origin[1] + g.dimensions[1] * sy / 2;
    const xy = placedZone(x, y, tileCorner(), snapMode);
    return { location: [...xy, g.origin[2] + 64], direction: 'north', kind: 'normal' };
  }
  /** The level ticked on zone `id` (on: the tick taken from the zone that had it) or taken off it: one undo step. */
  function tickLevel(level, id, on, words = null) {
    const name = missionWords(level);
    changeZone(id, (zones, k) => {
      const out = zones.map((z, j) => {
        const mine = zoneLevels(z);
        if (!mine.includes(level) || (j === k && on)) return z;
        const { mission, ...rest } = z, left = mine.filter(l => l !== level);
        return left.length ? { ...rest, mission: left } : rest;
      });
      if (on && !zoneLevels(out[k]).includes(level)) out[k] = { ...out[k], mission: [...zoneLevels(out[k]), level] };
      return out;
    }, words ?? (on ? `${name} lands at the zone` : `${name} no longer lands at the zone: tick it on another`));
  }
  // (a state made without its levels, as zoneNotes makes one, reads them from its zones)
  const levelZoneOf = (id, st = zoneState()) => (st.levels ?? levelZones(st.zones)).find(l => l.id === id) ?? null;
  // a zone's number in the list as drawn (every zone is numbered: the Skyranger place plan, E3)
  const zoneNumber = (zones, k) => k + 1;
  // The floor's top under a point at a zone's ground: the map's floor tile there on the ground's level, by its saved
  // height (the tutorial's road is 18 over its level's start, so marks at the ground itself sink under it), else null
  let floorTopIndex = null;
  function floorTop(x, y, ground) {
    const grid = data?.tileGrid;
    if (!grid?.origin || !data.tactical?.floorTiles) return null;
    if (floorTopIndex?.data !== data) {
      const tops = new Map();
      for (const f of data.tactical.floorTiles) tops.set(f.tile.join(','), Math.max(tops.get(f.tile.join(',')) ?? -Infinity, f.location[2]));
      floorTopIndex = { data, tops };
    }
    const top = floorTopIndex.tops.get(soldierTile(x, y, ground).join(','));
    return top !== undefined && top >= ground - 8 && top <= ground + (grid.size?.[2] ?? LEVEL) ? top : null;
  }
  // The tile a point at a zone's ground stands on as the game counts it, [across, along, level] (the compiler's
  // check_zones: from the game's corner, map_grid.js tileCorner); its ground's level takes a ground up to a unit under a
  // level's start (the maps' floors are a unit over the game's corner: 2 over the origin, as before). null without a grid.
  function soldierTile(x, y, ground) {
    const corner = tileCorner();
    if (!corner) return null;
    const [ox, oy, oz] = corner, [sx, sy, sz] = data.tileGrid.size ?? [TILE, TILE, LEVEL];
    return [Math.floor((x - ox) / sx), Math.floor((y - oy) / sy), Math.floor((ground + 1 - oz) / sz)];
  }
  // The picked zone for the tile grid (cutaway.js updateTileGrid; view_layout.js tileGridAround): { key, foot }, the
  // tiles its soldiers stand on filled, the grid round them and its evac zone on its ground's level; null with no zone
  // picked or the zones hidden. The key changes as the zone moves or turns, a drag's place too.
  function zoneFootprint() {
    if (!pickedZone || !landingLayer.visible || !data?.tileGrid?.origin) return null;
    const st = zoneState(), z = levelZoneOf(pickedZone, st)?.zone ?? st.zones.find(v => v.id === pickedZone);
    if (!z) return null;
    const ground = groundOf(z), [nx, ny, nz] = data.tileGrid.dimensions ?? [Infinity, Infinity, 1], b = rescueStart(z) ? null : evacBox(z);
    const spots = zoneSoldiers(z, st).map(s => soldierTile(s.location[0], s.location[1], ground));
    const all = b ? [...spots, soldierTile(b[0], b[1], ground), soldierTile(b[3], b[4], ground)] : spots;
    const range = [[Math.min(...all.map(t => t[0])), Math.min(...all.map(t => t[1]))], [Math.max(...all.map(t => t[0])), Math.max(...all.map(t => t[1]))]];
    const tiles = new Set(spots.filter(([i, j]) => i >= 0 && j >= 0 && i < nx && j < ny).map(([i, j]) => `${i},${j}`));
    const level = Math.max(0, Math.min(nz - 1, Math.floor((ground + 1 - tileCorner()[2]) / (data.tileGrid.size?.[2] ?? LEVEL))));
    return { key: `zone:${z.id}:${z.location.join(',')}:${z.direction}:${z.kind ?? ''}:${Boolean(b)}:${spots.flat().join(',')}`,
             foot: { tiles, edges: new Set(), outlines: [], base: ground, level, range } };
  }
  // Where the squad stands for a zone (spawns.js soldierSpots): a landing with no frame (the tutorial's) keeps its own
  // points while its zone stays where the map has it
  function zoneSoldiers(z, st = zoneState()) {
    const level = levelZoneOf(z.id, st);
    if (level) return soldierSpots(z, level.own);
    const k = st.zones.findIndex(x => x.id === z.id);
    return soldierSpots(z, k >= 0 && st.slots.has(k) ? st.own[st.slots.get(k)] : null);
  }
  // A zone's badge: a round one for a number of one or two figures, a pill for a word (the missions' mark, EXALT)
  function zoneLabel(text, color) {
    const wide = text.length > 2, w = wide ? 40 + 24 * text.length : 64;
    const canvas = document.createElement('canvas'); canvas.width = w; canvas.height = 64;
    const c = canvas.getContext('2d');
    c.fillStyle = `#${color.toString(16).padStart(6, '0')}`; c.beginPath();
    if (wide) c.roundRect(4, 6, w - 8, 52, 26); else c.arc(32, 32, 28, 0, Math.PI * 2);
    c.fill();
    c.fillStyle = '#10161a'; c.font = `bold ${wide ? 30 : 34}px sans-serif`; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(text, w / 2, 34);
    const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(canvas), depthTest: false, transparent: true }));
    sprite.scale.set(70 * w / 64, 70, 1); sprite.renderOrder = 9; sprite.raycast = () => {};
    return sprite;
  }
  // The mark of the missions that land at a zone (its levels ticked, or a kept level's own landing): EXALT where every
  // one is an EXALT mission (today all are: the levels that bring a landing are EXALT's, F-328, and so are the added
  // kinds' donors), else M
  const missionMark = levels => (levels.length && levels.every(l => landingMissions().find(m => m.level === l)?.exalt) ? 'EXALT' : 'M');
  // The rigid move from one of the map's own landings to its zone: a point of the landing (the Skyranger) carried along
  function carried(point, from, to) {
    const d = yawOf(to.direction) - yawOf(from.direction), v = turnBy([point[0] - from.location[0], point[1] - from.location[1], 0], d);
    return [to.location[0] + v[0], to.location[1] + v[1], point[2] + (to.location[2] - from.location[2])];
  }
  function refreshLandingZones() {
    for (const child of [...landingLayer.children]) {
      child.traverse(o => { o.geometry?.dispose(); o.material?.map?.dispose(); o.material?.dispose?.(); });
      landingLayer.remove(child);
    }
    const on = data && !builderMode && data.scope === 'map' && !data.preview;
    $('normalZonesRow').hidden = !on;
    placeZoneGizmo();
    if (!on) { $('landingPanel').hidden = true; sky.draw?.(); return; }
    const st = zoneState(), { zones, own, slots } = st;
    // (every zone by its number; one that missions land at in the missions' violet, their mark beside the number; a
    // kept mission's level landing no zone ticks where its level has it, by the mark alone)
    zones.forEach((z, k) => {
      const levels = zoneLevels(z);
      drawZone(z, st, String(zoneNumber(zones, k)), levels.length ? ZONE_LEVEL : slots.has(k) ? ZONE_OWN : ZONE_LWR,
               slots.has(k) ? own[slots.get(k)] : null, levels.length ? missionMark(levels) : null);
    });
    for (const l of st.levels) drawZone(l.zone, st, null, ZONE_LEVEL, null, missionMark([l.level]));
    landingPanel();
    sky.draw?.(zones);  // the map's one Skyranger (skyranger_wiring.js), over the zones (as dragged)
  }
  // One zone's footprint: `badge` its number's words (null: none), `color` its colour unpicked, `o` the map's own
  // landing it holds, `mark` the missions' mark (missionMark) beside the number, or in its place
  function drawZone(z, st, badge, unpicked, o, mark = null) {
    {
      const group = new THREE.Group(), soldiers = zoneSoldiers(z, st), ground = groundOf(z), picked = z.id === pickedZone;
      // the marks lie on the floor under each soldier point, so a floor over the level's start doesn't hide them
      const tops = soldiers.map(s => floorTop(s.location[0], s.location[1], ground) ?? ground), lift = Math.max(...tops);
      const color = picked ? ZONE_PICKED : unpicked;
      Object.assign(group.userData, { zoneId: z.id, zoneColor: unpicked, zoneMark: mark });
      // the evac zone's footprint on the ground (picked by it) and its box faintly
      if (!rescueStart(z)) {
        const b = evacBox(z);
        const foot = new THREE.Mesh(new THREE.PlaneGeometry(b[3] - b[0], b[4] - b[1]).rotateX(-Math.PI / 2), zoneMaterial(color, picked ? 0.32 : 0.18));
        foot.position.set((b[0] + b[3]) / 2, lift + 3, (b[1] + b[4]) / 2); foot.userData.zoneId = z.id; foot.renderOrder = 3;
        group.add(foot);
        const box = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(b[3] - b[0], b[5] - b[2], b[4] - b[1])), zoneMaterial(color, 0.45, true));
        box.position.set((b[0] + b[3]) / 2, (b[2] + b[5]) / 2, (b[1] + b[4]) / 2); box.raycast = () => {}; group.add(box);
      }
      // the six soldier points, where the squad stands
      soldiers.forEach((s, n) => {
        const dot = new THREE.Mesh(new THREE.CircleGeometry(22, 20).rotateX(-Math.PI / 2), zoneMaterial(color, 0.85));
        dot.position.copy(gameToView([s.location[0], s.location[1], tops[n] + 4])); dot.renderOrder = 4;
        dot.userData.zoneId = z.id; dot.userData.zoneMark = true; group.add(dot);
      });
      // an arrow the way the squad faces (the soldier points' facing)
      const mid = soldiers.reduce((a, s) => [a[0] + s.location[0] / soldiers.length, a[1] + s.location[1] / soldiers.length], [0, 0]);
      const f = turnBy([1, 0, 0], soldiers[0].yaw), tip = [mid[0] + f[0] * 260, mid[1] + f[1] * 260], side = [-f[1] * 50, f[0] * 50];
      const arrow = [mid[0], mid[1], tip[0], tip[1], tip[0], tip[1], tip[0] - f[0] * 70 + side[0], tip[1] - f[1] * 70 + side[1], tip[0], tip[1],
                     tip[0] - f[0] * 70 - side[0], tip[1] - f[1] * 70 - side[1]];
      const pts = []; for (let i = 0; i < arrow.length; i += 2) pts.push(arrow[i], lift + 6, arrow[i + 1]);
      const line = new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(pts, 3)), zoneMaterial(color, 0.9, true));
      line.raycast = () => {}; group.add(line);
      // the number (or a kept level's landing's mark) is drawn over everything and picks its zone wherever the zone is
      // (under a floor, inside a piece)
      const label = zoneLabel(badge ?? mark, color); label.position.copy(gameToView([mid[0], mid[1], lift + 140])); group.add(label);
      delete label.raycast; label.userData.zoneId = z.id; label.userData.zoneBadge = true;
      // the missions that land at it (the Skyranger place plan, E3): their mark beside the number, a pill as tall as
      // the number's badge starting just past it
      if (badge !== null && mark) {
        const pill = zoneLabel(mark, color);
        pill.position.copy(label.position); pill.center.set(-(label.scale.x / 2 + 5) / pill.scale.x, 0.5);
        delete pill.raycast; pill.userData.zoneId = z.id; pill.userData.zoneBadge = true; group.add(pill);
      }
      // (the map's grounded Skyranger the landing carries is the Skyranger's own drawing: skyranger_wiring.js)
      // the Landing zones view: drawn over everything
      if (zonesOn) group.traverse(c => { if (c.material) { c.material.depthTest = false; c.renderOrder = Math.max(c.renderOrder, 8); } });
      landingLayer.add(group);
    }
  }
  // The map's own landing pieces (the frame, the Skyranger) the view doesn't show: a landing's whose zone has moved
  // from where the map has them (as the Build reckons it: spawns.js landingUnmoved, so a zone a unit off its frame
  // keeps them), which the zone draws, and a landing's that no zone holds, which the Build takes out (spawns.js
  // unheldActors; KNOWN-BUGS.md KB-38)
  function movedLandingActors() {
    const { zones, own, slots } = zoneState(), out = new Set([...unheldActors(own, zones).actors, ...(sky.hiddenActors?.() ?? [])]);
    for (const [k, j] of slots) {
      const o = own[j], z = zones[k];
      if (landingUnmoved(z, o)) continue;
      if (o.frame) out.add(o.frame);
      for (const a of o.landing?.skyranger?.actors ?? []) out.add(a.path);
      if (!o.landing) {     // an older export: the Skyranger nearest the frame
        const sky = [...roots.values()].map(r => r.userData.source).filter(s => isLanding(s) && /skyranger/i.test(s.archetype ?? ''))
          .sort((a, b) => Math.hypot(a.location[0] - o.zone.location[0], a.location[1] - o.zone.location[1])
                        - Math.hypot(b.location[0] - o.zone.location[0], b.location[1] - o.zone.location[1]))[0];
        if (sky) out.add(sky.actor);
      }
    }
    return out;
  }
  // A change of the zones as one undo step; the project's own list from the first change on
  function setZones(next, words) {
    const before = landingZones ? landingZones.map(z => ({ ...z })) : null, after = next.map(z => ({ ...z }));
    gizmo.record({ label: 'Change landing zones',
      redo: () => { setLandingZones(after.map(z => ({ ...z }))); zonesChanged(); },
      undo: () => { setLandingZones(before ? before.map(z => ({ ...z })) : null); zonesChanged(); },
    });
    if (words) flashHint(`${words} · Ctrl+Z undoes`);
  }
  function zonesChanged() {
    // (a level's landing stays picked as its zone is written or taken away: its id changes, its level doesn't)
    if (pickedZone && pickedZone !== SKYRANGER && !zonesNow().some(z => z.id === pickedZone) && !levelZoneOf(pickedZone)) {
      setPickedZone(pickedLevel ? levelZoneOf(`level:${pickedLevel}`)?.id ?? zoneState().levels.find(l => l.level === pickedLevel)?.id ?? null : null);
    }
    setEffectsDirty(true);     // (the landing's effects and sound follow a moved zone)
    refreshLandingZones();
    runHub('zone-edit');     // the ground grid and the cutaway (edit_hub.js)
    projectChanged(); editChanged();
  }
  // The zones with plain EW's marks written out (`ew: true`): a list saved before the mark goes by order (ownSlots),
  // and any change keeps the zones plain EW played
  function explicitZones() {
    const zones = zonesNow().map(z => ({ ...z }));
    if (!explicitEw(zones)) for (const k of ownSlots(zones, data ? ownLandings(data).length : 0)) zones[k].ew = true;
    return zones;
  }
  // (a kept mission's level landing no zone ticks: a zone of its own is written first, ticked for it)
  function changeZone(id, change, words) {
    let zones = explicitZones(), k = zones.findIndex(z => z.id === id), made = null;
    if (k < 0) {
      const l = levelZoneOf(id);
      if (!l) return;
      made = uuid();
      zones = [...zones, { id: made, location: [...l.zone.location], direction: l.zone.direction, kind: l.zone.kind ?? 'normal', mission: [l.level], lwr: false }];
      k = zones.length - 1;
    }
    const next = change(zones, k);
    if (!next) return;
    setZones(next, words);
    if (made) pickZone(made);
  }
  // A zone is picked and edited in the Landing zones view, or in the normal view with the Normal button's Landing zones
  // switch; picked from anywhere else, the view opens. It is picked alone: the pieces and the spawn point picked go.
  function pickZone(id) {
    if (id && !zonesPickedHere()) setZonesShown(true);
    setPickedZone(id);
    if (id && selected) select(null);
    if (id && pickedSpawn) setPickedSpawn(null);
    refreshLandingZones();
  }
  // The picked zone's gizmo (13 November: a gizmo in place of the panel's buttons), made by view_gizmo.js as
  // every view's is. Its handle stands on the drop zone's frame (StartLoc), on the ground. It moves the zone as the snap
  // setting says (21 November: smoothly with snap off, as everything else), and turns it by quarter turns
  // about the vertical, whatever the snap: a zone faces one of four ways, all an LZArray line or the game's landing can
  // take. G (the rail's Move) shows the arrows, R (Rotate) the ring, V (Select) neither; each drag is one undo step,
  // Escape during one puts it back, and Shift on an arrow drags off a copy.
  // the hints' words for the snap setting's steps (snap_steps.js SNAP_STEPS, spawns.js placedZone)
  const ZONE_MOVE_WORDS = { off: 'smoothly', fine: 'in steps of 24 units', tile: 'by whole tiles across and storeys up' };
  const ZONE_PLACE_WORDS = { off: 'anywhere', fine: 'on steps of 24 units', tile: 'soldier dots centred on tiles' };
  const zoneGizmoWanted = () => Boolean(pickedZone && pickedZone !== SKYRANGER && zonesPickedHere() && landingLayer.visible && !placing && !zonePlacing);
  const pickedZoneNow = () => zonesNow().find(v => v.id === pickedZone) ?? levelZoneOf(pickedZone)?.zone;
  // (a drag's change as the zone's own fields: the zone keeps its own height, moved by dz, and one saved under the grid
  // comes onto it: draggedHeight)
  const zoneChange = (z, change) => (change.move
    ? { location: [z.location[0] + change.move[0], z.location[1] + change.move[1], draggedHeight(z.location[2], change.move[2], data.tileGrid?.origin?.[2] ?? null)] }
    : { direction: ZONE_DIRECTIONS[(ZONE_DIRECTIONS.indexOf(z.direction) + change.turns) % 4] });
  const zoneView = createViewGizmo({ camera, dom: renderer.domElement, world, orbit: controls, flashHint,
    at: () => { const z = zoneGizmoWanted() ? pickedZoneNow() : null; return z ? gameToView([z.location[0], z.location[1], groundOf(z)]) : null; },
    modes: ['translate', 'rotate'], what: 'a landing zone',
    said: mode => (mode === 'rotate'
      ? 'Turn the landing zone by quarter turns: a zone faces north, east, south or west, the only ways LWR\'s lines and the game\'s landing take (G moves it)'
      : mode === 'translate' ? `Move the landing zone ${ZONE_MOVE_WORDS[snapMode]}, as the snap setting (R turns it)`
      : 'The landing zone picked, without handles (G moves it, R turns it)'),
    preview: change => { const z = pickedZoneNow(); zoneDragView = change && z ? { id: z.id, change: zoneChange(z, change) } : null; refreshLandingZones(); },
    commit: change => {
      const z = pickedZoneNow(), c = z ? zoneChange(z, change) : null;
      zoneDragView = null;
      if (c) changeZone(z.id, (zones, k) => { zones[k] = { ...zones[k], ...c }; return zones; }, c.direction ? 'Turned the landing zone' : 'Moved the landing zone');
    },
    revert: () => { zoneDragView = null; refreshLandingZones(); },
    copy: change => { const z = pickedZoneNow(); zoneDragView = null; if (z) copyZone(zoneChange(z, change).location); } });
  const { controls: zoneGizmo, helper: zoneGizmoHelper, proxy: zoneProxy, place: placeZoneGizmo } = zoneView;
  // What of a zone a click picks it by: in the Landing zones and Spawns views any of it; elsewhere (the normal view
  // with its switch) its number and its soldier points, so the floor under its faint evac zone stays a piece's
  const zonePart = o => Boolean(o.userData.zoneId) && (zonesOn || spawnsOn || o.userData.zoneBadge || o.userData.zoneMark);
  function zoneHit(clientX, clientY) {
    if (!landingLayer.visible || !landingLayer.children.length) return null;
    const hits = rayAt(clientX, clientY).intersectObjects(landingLayer.children, true).filter(h => zonePart(h.object));
    // a zone's number badge first: it is drawn over everything, so a click on it is meant for its zone
    const hit = hits.find(h => h.object.userData.zoneBadge) ?? hits[0];
    return hit ? { id: hit.object.userData.zoneId, distance: hit.distance, point: hit.point, badge: Boolean(hit.object.userData.zoneBadge) } : null;
  }
  // Every zone under a screen point, nearest first, each once: [{ id, distance }] (Ctrl and the wheel: pick_step.js).
  function zonesAt(clientX, clientY) {
    if (!landingLayer.visible || !landingLayer.children.length) return [];
    const seen = new Map();
    for (const h of rayAt(clientX, clientY).intersectObjects(landingLayer.children, true)) {
      const id = h.object.userData.zoneId;
      if (zonePart(h.object) && !seen.has(id)) seen.set(id, { id, distance: h.distance });
    }
    return [...seen.values()];
  }
  // The panel for the picked zone: its number, whether it is one of the map's own landings, its kind and mission, notes
  const kindTitle = $('landingKind').parentElement.title;
  function landingPanel() {
    const panel = $('landingPanel'), st = zoneState(), { zones, own, slots } = st, level = levelZoneOf(pickedZone, st);
    const k = level ? -1 : zones.findIndex(z => z.id === pickedZone);
    panel.hidden = (k < 0 && !level) || volumesOn;
    // (a level's landing where its level has it: no line, no Plain EW mark, no copy, nothing to delete: levelPanel)
    $('landingPanel').querySelector('.landingusers').hidden = Boolean(level);
    $('landingCopy').disabled = Boolean(level);
    $('landingCopy').title = level ? 'A level\'s own landing isn\'t copied: the mission lands at one place' : COPY_TITLE;
    $('landingDelete').disabled = Boolean(level);
    $('landingDelete').title = level ? 'It stands where its level has it: there is nothing to delete' : DELETE_TITLE;
    pickedLevel = level?.level ?? null;
    const rope = sky.ropeIntro?.();
    $('landingIntro').value = rope ? 'rope' : 'default';
    $('landingKind').parentElement.title = !panel.hidden && rescueStart(level?.zone ?? zones[k])
      ? 'Inside moves the squad back three tiles. The rescue evac stays at its original exit.' : kindTitle;
    if (level) { $('zoneBearing').setAttribute('hidden', ''); levelPanel(level, st); return; }
    if (k < 0) return;
    const z = zones[k];
    const bearing = $('zoneBearing');
    bearing.removeAttribute('hidden');
    bearing.querySelector('path').setAttribute('transform', `rotate(${ZONE_DIRECTIONS.indexOf(z.direction) * 90} 28 28)`);
    $('landingTitle').textContent = `Landing zone ${zoneNumber(zones, k)} of ${zones.length}`;
    missionTicks(z, k, zones);
    const group = own[slots.get(k)]?.group;
    $('landingInfo').textContent = [rescueStart(z) ? rescueNote : '',
      slots.has(k) && own.length > 1 ? `Plain EW lands here in place of the map's own landing ${slots.get(k) + 1}${/^Group/.test(group ?? '') ? ` (${group})` : ''}.` : '',
      z.missionType || z.councilType ? `Kept for ${[z.missionType, z.councilType].filter(Boolean).join(', ')}.` : '',
      `Facing ${z.direction}; ground at ${Math.round(groundOf(z))}.`].filter(Boolean).join(' ');
    $('landingKind').value = ['normal', 'inside'].includes(z.kind) ? z.kind : 'normal';
    $('landingKind').disabled = !['normal', 'inside'].includes(z.kind ?? 'normal');
    $('landingLwr').checked = z.lwr !== false;
    $('landingEw').checked = slots.has(k);
    $('landingEw').disabled = !own.length;
    $('landingEw').parentElement.title = own.length ? `Plain Enemy Within lands here: one of the map's own landings is moved to this zone in the package. This map has ${plural(own.length, 'landing')} of its own, so up to ${own.length} zone${own.length === 1 ? '' : 's'} can be marked; ticking one more moves the mark from another zone`
      : 'This map has no landing of its own that the editor can read, so plain Enemy Within plays none of these zones';
    $('landingPlay').hidden = !project || !projectsAvailable();
    const mission = headerMission(), serves = zoneServes(z, mission);
    $('landingPlay').disabled = !serves;
    $('landingPlay').title = serves ? 'Play in game, the squad landing at this zone' + (mission ? ` (${mission.label}, the mission the header shows)` : '')
      : `This zone is kept for another mission than the one the header shows (${mission?.label}): pick that mission in the header to land here`;
    // the intro's flight for this zone (skyranger_wiring.js: its row, and a note where it lands in pieces)
    const notes = [...zoneNotes(z, k, { zones, own, slots }), ...(sky.zoneFlightPanel?.(z, k, zones, slots) ?? [])];
    // (an added mission landing here: every record of the variant shares one intro, whose dropship lands at the
    // Skyranger, Long War landing it by no line: the compiler notes it, landing-exalt-intro)
    const apart = !rope && zoneLevels(z).some(l => !data.streams?.[l]) ? introApart(z, zones) : null;
    if (apart && apart.units > INTRO_APART) notes.push(`It stands ${Math.round(apart.units / TILE)} tiles from ${apart.from}, where the intro's dropship lands: the squad of ${zoneLevels(z).filter(l => !data.streams?.[l]).map(missionWords).join(' and ')} starts away from it.`);
    $('landingNotes').hidden = !notes.length; $('landingNotes').textContent = notes.join(' ');
  }
  // The zone's mission ticks (the Skyranger place plan, E2): one for each mission the project serves whose level brings
  // a landing ("<mission> lands here"), shown only while there is one; not on a zone of another kind than normal or
  // inside (an alternate zone is two places, a no-evac zone has no evac to leave by).
  function missionTicks(z, k, zones) {
    const box = $('landingMissions'), list = landingMissions();
    box.replaceChildren();
    box.hidden = !list.length;
    for (const m of list) {
      const row = document.createElement('label'), input = document.createElement('input'), elsewhere = zones.findIndex((v, j) => j !== k && zoneLevels(v).includes(m.level));
      row.className = 'check'; input.type = 'checkbox'; input.checked = zoneLevels(z).includes(m.level);
      input.disabled = !tickable(z) && !input.checked;
      const rescue = m.level === rescueLevel();
      row.title = !tickable(z) ? 'Missions land at a normal or inside zone: an alternate zone is two places, and a no-evac zone has no evac to leave by'
        : rescue ? rescueNote
        : `${m.label} lands here: ${m.donor ? 'its donor level\'s landing' : 'its level\'s own landing'} is laid out at this zone in the Build, its evac with it`
          + (elsewhere >= 0 && !input.checked ? `. It lands at landing zone ${elsewhere + 1} now: ticking it here moves it` : '');
      input.onchange = e => { tickLevel(m.level, z.id, e.target.checked); e.target.blur(); };
      row.append(input, rescue ? ` ${m.label} starts here (fixed evac)` : ` ${m.label} lands here`);
      box.append(row);
    }
  }
  const COPY_TITLE = $('landingCopy').title, DELETE_TITLE = $('landingDelete').title;
  // the level whose landing the panel shows (zonesChanged keeps it picked)
  let pickedLevel = null;
  // A kept mission's level landing no zone ticks (the Skyranger place plan, E3): where its level has it; a move or a
  // turn writes a zone of its own ticked for it, and a tick on another zone lands the mission there instead
  function levelPanel(l, st) {
    const z = l.zone, label = missionWords(l.level), rescue = rescueStart(z);
    $('landingFlightRow').hidden = true; $('landingFlightLine').hidden = true;
    $('landingTitle').textContent = rescue ? `${label} · squad start` : `${label}'s own landing`;
    $('landingInfo').textContent = rescue ? `${rescueNote} Facing ${z.direction}. Ground at ${Math.round(groundOf(z))}.`
      : `Where ${l.level} has it: the squad lands here on that mission, and Long War's lines are not used on it. `
        + `Moved or turned, it becomes a landing zone ticked for the mission; tick the mission on another zone to land it there. Facing ${z.direction}; ground at ${Math.round(groundOf(z))}.`;
    $('landingKind').value = ['normal', 'inside'].includes(z.kind) ? z.kind : 'normal';
    $('landingKind').disabled = true;
    $('landingMissions').hidden = true;
    $('landingPlay').hidden = true;
    const notes = zoneNotes(z, -1, st);
    $('landingNotes').hidden = !notes.length; $('landingNotes').textContent = notes.join(' ');
  }
  // the label of the mission a level is for: the header's mission's, else its kind's
  function levelLabel(level) {
    const m = (data.missions ?? []).find(x => (x.streams ?? []).includes(level));
    return m ? (headerMission()?.label ?? m.label ?? level) : headerMission()?.label ?? level;
  }
  // Whether the game counts a piece of the map for walking as the project leaves it: its own flags (the export's
  // piece_flags roles), the project's Walking setting for it taken first
  function ownWalking(root) {
    const asked = root.userData.flags?.walking;
    if (asked === false) return false;
    return asked === true || ['on', 'partial'].includes(root.userData.source.pieceFlags?.roles?.walking);
  }

  // Notes while editing, none of which blocks: outside the grid, a soldier point over no floor, a piece on one, played
  // under LWR only, played nowhere
  function zoneNotes(z, k, { zones, own, slots }) {
    const notes = [], grid = data.tileGrid, [ox, oy, oz] = grid.origin, [nx, ny, nz] = grid.dimensions, [sx, sy, sz] = grid.size ?? [TILE, TILE, LEVEL];
    const soldiers = zoneSoldiers(z, { zones, own, slots }), ground = groundOf(z);
    if (soldiers.some(s => s.location[0] < ox || s.location[0] > ox + nx * sx || s.location[1] < oy || s.location[1] > oy + ny * sy
                               || ground < oz - 1 || ground > oz + nz * sz)) notes.push('It is outside the tile grid: its soldiers would stand where there are no tiles.');
    // the floor tiles of the ground's level (the compiler's check_zones)
    const level = soldierTile(ox, oy, ground)[2];
    const floor = new Set((data.tactical?.floorTiles ?? []).filter(f => floorStays(f.actor) && f.tile[2] === level).map(f => `${f.tile[0]},${f.tile[1]}`));
    const added = [...roots.values()].filter(r => r.userData.source.added && !r.userData.deleted).map(r => sourceBounds(r));
    const flat = added.filter(b => b.max.y - b.min.y <= 40 && Math.abs(b.max.y - ground) <= 20);
    const tall = added.filter(b => b.max.y - b.min.y > 40 && b.min.y < ground + 150 && b.max.y > ground + 8);
    // and the map's own pieces the project leaves standing that the game counts for walking, standing on the ground
    // (a box starting more than a quarter level under it is the ground's), not the landing's own (the compiler's
    // map_blockers, KB-53)
    tall.push(...[...roots.values()].filter(r => !r.userData.source.added && !r.userData.deleted && !r.userData.source.foreign
                                            && r.userData.source.layer !== 'stream' && !isLanding(r.userData.source)
                                            && !r.userData.source.hidden && ownWalking(r))
      .map(r => sourceBounds(r))
      .filter(b => b.max.y - b.min.y > 40 && b.min.y >= ground - LEVEL / 4 && b.min.y < ground + 150 && b.max.y > ground + 8));
    // on a map grown as it is, the map's own low scenery past its far sides: the Build makes it walkable (F-100; the
    // compiler's scenery_floor), and the map's saved floor tiles stop at its own grid; not a piece whose Floor the
    // project turns off (F-100 gives way to it)
    const ownDims = ownSize()?.dims, ox1 = ownDims ? ox + ownDims[0] * sx : Infinity, oy1 = ownDims ? oy + ownDims[1] * sy : Infinity;
    const scenery = stage?.grid && !cleared ? [...roots.values()]
      .filter(r => !r.userData.source.added && !r.userData.deleted && r.userData.source.actorClass === 'XComLevelActor'
                   && r.userData.flags?.floor !== false)
      .map(r => sourceBounds(r))
      .filter(b => b.max.y - b.min.y <= 32 && b.min.y >= oz - sz / 4 && b.max.y <= oz + nz * sz && (b.max.x > ox1 || b.max.z > oy1) && Math.abs(b.max.y - ground) <= 20) : [];
    flat.push(...scenery);
    const bare = [], blocked = [];
    soldiers.forEach((s, n) => {
      // (the tile the game puts the soldier on, as the tile grid fills it and the compiler checks it)
      const [x, y] = s.location, key = soldierTile(x, y, ground).slice(0, 2).join(',');
      if (!floor.has(key) && !flat.some(b => x >= b.min.x && x <= b.max.x && y >= b.min.z && y <= b.max.z)) bare.push(n + 1);
      if (tall.some(b => x >= b.min.x && x <= b.max.x && y >= b.min.z && y <= b.max.z)) blocked.push(n + 1);
    });
    if (bare.length) notes.push(`Soldier point${bare.length === 1 ? '' : 's'} ${bare.join(', ')} ${bare.length === 1 ? 'is' : 'are'} over no floor: lay floor there.`);
    if (blocked.length) notes.push(`A piece stands on soldier point${blocked.length === 1 ? '' : 's'} ${blocked.join(', ')}.`);
    if (!slots.has(k) && z.lwr === false && !zoneLevels(z).length) notes.push('Neither Long War nor plain EW uses it: it is never played.');
    // (a landing no zone holds is taken out by the Build, its Skyranger with it: KB-38)
    const left = own.length - slots.size;
    if (slots.has(k) && left > 0) notes.push(`The map's other ${left === 1 ? 'landing is' : `${left} landings are`} taken out of the map with ${left === 1 ? 'its Skyranger' : 'their Skyrangers'}: mark ${left === 1 ? 'another zone' : 'more zones'} Plain EW to keep ${left === 1 ? 'it' : 'them'}.`);
    return notes;
  }
  setNormalZonesValue(recall(LANDING_SHOWN) !== '0'); showLandingLayer();
  $('normalZones').onchange = e => { setNormalZones(e.target.checked); e.target.blur(); };
  const zoneTurn = (k, dir) => (zones => { zones[k] = { ...zones[k], direction: ZONE_DIRECTIONS[(ZONE_DIRECTIONS.indexOf(zones[k].direction) + dir + 4) % 4] }; return zones; });
  $('landingPlay').onclick = landHere;
  const turnZone = dir => (pickedZone === SKYRANGER ? sky.turnQuarter?.(dir)
    : changeZone(pickedZone, (zones, k) => zoneTurn(k, dir)(zones), 'Turned the landing zone'));
  // The Mirror command (mirror.js, the size tool plan) on the picked zone: it stays where it lands (the plane goes
  // through it) and faces the mirrored way across the world's upright plane square to `axis`, by quarter turns as a
  // zone turns; one undo step. With `copy` (Shift), a mirrored copy instead, the zone staying: a copy as copyZone makes
  // it, on the zone's own place facing the mirrored way, picked; none where the mirror doesn't change its facing (it
  // would be the zone again, as a Shift+drag that doesn't move makes none). False with no zone picked here.
  function mirrorZone(axis, copy = false) {
    if (pickedZone === SKYRANGER) return Boolean(sky.mirror?.(axis, copy));
    const z = zonesPickedHere() ? pickedZoneNow() : null;
    if (!z) return false;
    if (axis > 1) { flashHint('A landing zone lands on the ground: Mirror X or Y mirrors its facing'); return true; }
    const yaw = yawOf(z.direction), quarters = ((Math.round((mirroredYaw(yaw, axis) - yaw) / QUARTER) % 4) + 4) % 4;
    const facing = zoneTurn(0, quarters)([{ direction: z.direction }])[0].direction;
    if (copy && levelZoneOf(z.id)) { flashHint('Not copied: a level\'s own landing is one place, where its mission lands'); return true; }
    if (copy) {
      if (!quarters) { flashHint('Not copied: mirrored where it lands, it faces as it faced, so its copy would be the zone itself · Shift+drag an arrow drags off a copy'); return true; }
      const id = uuid();
      changeZone(pickedZone, (zones, k) => { const { lwr, ew, mission, ...rest } = zones[k]; zones.push({ ...rest, id, location: [...zones[k].location], direction: facing }); return zones; },
                 `A mirrored copy of the landing zone, facing ${facing}, on the zone itself · drag it off by its arrows`);
      pickZone(id);
      return true;
    }
    if (!quarters) { flashHint('Mirrored where it lands, it faces as it faced'); return true; }
    changeZone(pickedZone, (zones, k) => { let out = zones; for (let n = 0; n < quarters; n++) out = zoneTurn(k, 1)(out); return out; },
               `Mirrored the landing zone: it faces ${facing}`);
    return true;
  }
  // The picked zone as a copy carries it (Ctrl+C, Ctrl+X, the panel's Copy): its fields but its name, the plain EW and
  // Long War marks (a copy is Long War's, as copyZone makes it) and its missions' ticks (a mission lands at one zone),
  // and where it stands; null with none picked.
  function zoneClip() {
    if (pickedZone === SKYRANGER && zonesPickedHere()) return { thing: 'zone', why: sky.why ?? 'a map has one Skyranger' };
    const z = zonesPickedHere() ? pickedZoneNow() : null;
    if (!z) return null;
    if (levelZoneOf(z.id)) return { thing: 'zone', why: 'a level\'s own landing is one place, where its mission lands' };
    const { id, lwr, ew, mission, ...rest } = z;
    return { thing: 'zone', name: 'the landing zone', zone: rest };
  }
  // A copy is played by Long War; plain EW keeps the zones it had. Ctrl+D's two tiles along x, or `at` (a Shift+drag's
  // drop).
  function copyZone(at = null) {
    if (pickedZone === SKYRANGER) { flashHint(`Not copied: ${sky.why ?? 'a map has one Skyranger'}`); return; }
    if (levelZoneOf(pickedZone)) { flashHint('Not copied: a level\'s own landing is one place, where its mission lands · move it with its arrows'); return; }
    const id = uuid();
    changeZone(pickedZone, (zones, k) => {
      const l = zones[k].location, { lwr, ew, mission, ...rest } = zones[k];
      zones.push({ ...rest, id, location: at ? [...at] : [l[0] + 192, l[1], l[2]] });
      return zones;
    }, 'Copied the landing zone');
    pickZone(id);
  }
  // Deleting the only zone marked Plain EW marks the first zone left, so plain EW always has one. A zone that held one
  // of the map's own landings takes the map's last held landing with it (the Build takes it out: KB-38), which the
  // hint says
  function deleteZone() {
    if (pickedZone === SKYRANGER) { flashHint(`Not deleted: ${sky.why ?? 'a map has one Skyranger'}`); return; }
    const level = levelZoneOf(pickedZone);
    if (level) { flashHint(`${missionWords(level.level)}'s own landing stands where ${level.level} has it: it isn't deleted, the mission lands there`); return; }
    let moved = false;
    const held = zoneState().slots.size, ticks = zoneLevels(zonesNow().find(z => z.id === pickedZone) ?? {}).map(missionWords);
    changeZone(pickedZone, (zones, k) => {
      const [gone] = zones.splice(k, 1);
      if (gone.ew && zones.length && !zones.some(z => z.ew)) { zones[0] = { ...zones[0], ew: true }; moved = true; }
      return zones;
    }, 'Deleted the landing zone');
    const lost = zoneState().slots.size < held;
    if (moved || lost || ticks.length) {
      flashHint(`Deleted the landing zone${moved ? ' · zone 1 is now plain EW\'s' : ''}${lost ? ` · the map's landing ${held} goes with it` : ''}`
        + `${ticks.length ? ` · ${ticks.join(' and ')} ${ticks.length === 1 ? 'lands' : 'land'} at no zone now: tick ${ticks.length === 1 ? 'it' : 'them'} on another` : ''} · Ctrl+Z undoes`);
    }
    pickZone(null);
  }
  // the panel's Copy copies, as a piece's does (Ctrl+V or a click then places it; Ctrl+D makes one beside at once)
  $('landingCopy').onclick = () => copyThing();
  $('landingDelete').onclick = deleteZone;
  $('landingKind').onchange = e => changeZone(pickedZone, (zones, k) => { zones[k] = { ...zones[k], kind: e.target.value }; return zones; }, 'Changed the landing zone\'s kind');
  // the zone's own flight (the Skyranger place plan, stage 2): none plays the Skyranger's
  $('landingFlight').onchange = e => {
    const v = e.target.value;
    changeZone(pickedZone, (zones, k) => { const { flight, ...rest } = zones[k]; zones[k] = v ? { ...rest, flight: v } : rest; return zones; },
      v ? `The intro plays flight ${v} when the squad lands at this zone` : 'This zone plays the Skyranger\'s flight');
    e.target.blur();
  };
  $('landingLwr').onchange = e => !levelZoneOf(pickedZone) && changeZone(pickedZone, (zones, k) => {
    const { lwr, ...rest } = zones[k]; zones[k] = e.target.checked ? rest : { ...rest, lwr: false }; return zones;
  }, e.target.checked ? 'Long War lands at the zone' : 'Long War no longer lands at the zone');
  // Plain EW: at least one zone, and no more than the map has landings of its own (13 November). A tick past them moves
  // the mark from the marked zone next in the list (markedEw), so every other zone keeps its landing; one undo step
  $('landingEw').onchange = e => {
    const zones = explicitZones(), k = zones.findIndex(z => z.id === pickedZone), own = data ? ownLandings(data).length : 0;
    const marked = zones.filter(z => z.ew).length;
    if (k < 0) return;
    if (!e.target.checked && zones[k].ew && marked <= 1) {
      e.target.checked = true;
      banner('Plain EW needs a landing zone: tick Plain EW on the zone it should land at instead, and the mark moves there.', [], { timeout: 8000 });
      return;
    }
    if (e.target.checked) {
      const { zones: next, from } = markedEw(zones, k, own);
      setZones(next, from === null ? 'Plain EW lands at the zone' : `Plain EW lands at zone ${k + 1} now, no longer at zone ${from + 1}`);
      return;
    }
    changeZone(pickedZone, (list, j) => {
      const { ew, ...rest } = list[j]; list[j] = rest;
      // the list keeps saying which zones plain EW plays when the last mark of an old list's order goes
      if (!list.some(z => z.ew)) list[j] = { ...rest, ew: true };
      return list;
    }, 'Plain EW no longer lands at the zone');
  };
  // Add a landing zone (the piece list's Landing zones kind): the zones are shown, and the next click on the view places
  // one on the tile under it, at the ground grid's height
  // (`template`: a pasted copy's zone, its fields but the place; none for a new zone from the Add panel)
  function startZonePlacing(template = null) {
    setZonesShown(true);
    setZonePlacing(template ?? true); renderer.domElement.style.cursor = 'crosshair';
    placeZoneGizmo();      // the picked zone's handles would take the placement click beside it
    setPlaceBanner({ icon: 'i-zone', words: `Click where the ${template ? 'copy of the landing zone' : 'new landing zone'} is to stand (${ZONE_PLACE_WORDS[snapMode]}, as the snap setting)` });
    restingHint();
  }
  function stopZonePlacing() {
    if (!zonePlacing) return;
    setZonePlacing(false); renderer.domElement.style.cursor = ''; pieces.setChosen?.(null);
    placeZoneGizmo(); restingHint();
  }
  function placeZone(clientX, clientY) {
    const template = typeof zonePlacing === 'object' ? zonePlacing : null;
    stopZonePlacing();
    const ground = groundHeight(), at = rayAt(clientX, clientY).ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), -ground), new THREE.Vector3());
    if (!at) return;
    const first = zonesNow()[0], [x, y] = placedZone(at.x, at.z, tileCorner(), snapMode), id = uuid();
    const zones = explicitZones(), ew = !zones.some(z => z.ew) && ownLandings(data).length > 0;
    setZones([...zones, template ? { ...template, id, location: [x, y, ground + 64] }
      : { id, location: [x, y, ground + 64], direction: 'north', kind: first?.kind === 'inside' ? 'inside' : 'normal', ...(ew ? { ew: true } : {}) }],
             template ? 'Placed a copy of the landing zone' : 'Added a landing zone');
    pickZone(id);
  }
  // After the cleared mark changes: the menu, the streamed patches' pieces and the view-only lights (a cleared map
  // draws none: the Build takes them out), the ground grid
  function clearedChanged() {
    if (!data) return;
    showMapMenu($);
    setMergedBuildings(null);
    setEffectsDirty(true);
    runHub('cleared');     // the mission picker, the lights drawn, the cutaway, the ground grid and the zones
  }

  // The project's landing zones changed or were read, and the cleared mark set (the edit hub's landing-zones and
  // cleared runs, edit_hub.js): the zones drawn.
  onHub('landing-zones', 'zones', () => { refreshLandingZones(); });
  onHub('cleared', 'zones', () => { refreshLandingZones(); });

  return { carried, levelZones, landingMissions, placeLevelLanding, tickLevel, zoneClip, clearedChanged, copyZone, deleteZone, explicitZones, movedLandingActors, pickZone,
           placeZone, placeZoneGizmo, refreshLandingZones, setNormalZones, setZones, setZonesShown, showLandingLayer,
           startZonePlacing, stopZonePlacing, turnZone, mirrorZone, zoneEntries, zoneFootprint, zoneGizmo, zoneGizmoHelper,
           zoneGizmoWanted, zoneHit, zoneProxy, zonesAt, zonesPickedHere, zoneSoldiers, zoneState };
}
