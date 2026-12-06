// The map's one Skyranger in the Landing zones view (the Skyranger place plan, stage 1: S2 to S5, S9, S10). The
// project's `skyranger` (schema 18: projectSkyranger, editor_state.js; project.js validSkyranger) says where the intro's
// dropship lands, which of the game's flights it plays there and whether it stays on the map after the landing. Here:
// - where it stands (spawns.js skyrangerPlace: the place set by hand, else landing 1's grounded Skyranger carried with
//   the zone that holds it, else the intro's flight place for group 0), drawn on the landing zones' layer as its box at
//   the grounded mesh's size with its nose, and the map's grounded Skyranger mesh drawn there; the picked flight's path
//   in, dashed, while it is picked;
// - picked with a click (its id SKYRANGER takes the picked zone's place: one thing is picked in the view), moved on all
//   three axes and turned to any angle by its gizmo, as the Snap setting says (view_gizmo.js freeTurn); [ and ] turn it
//   a quarter, Mirror X or Y mirrors its facing; each change one undo step; copy, cut, Shift+drag and Delete say a map
//   has one Skyranger (zones_wiring.js asks skyrangerWhy);
// - its panel (design A, chosen 6 December 2026): a chip (Beside zone 1, or Placed by hand) and Put back beside zone 1,
//   a line on what the game does, the flight (a drop-down of the eight, the map's own marked, the picked one's line
//   under it), "Stays on the map", and its notes (the compiler's skyranger-blocked and skyranger-tiles, here as the
//   view has them);
// - which of the map's own Skyranger pieces the view no longer shows (hiddenActors): every grounded Skyranger while it
//   leaves after the landing (the Build takes them out), and while it stays, the other landings' and landing 1's when
//   it is placed by hand (drawn at the place instead);
// - stage 2 (F1): each zone the squad lands at, but the one that holds landing 1 (whose flight lands at the Skyranger),
//   has its own flight place, the game's own layout behind it (spawns.js zoneFlightPlace), drawn faintly with its path
//   in while the zone is picked, and its own flight, the landing zone panel's Flight row (zoneFlightPanel; the
//   compiler's chain, skyranger_edits.py), noted where the ship lands in pieces.
// createSkyrangerWiring takes what it needs of app.js as one argument object; the flights come from the server
// (/dropship-flights.json: tools/viewer/dropship_flights.json).
import * as THREE from 'three';
import { ask } from './api.js';
import { QUARTER } from './constants.js';
import { builderMode, data, landingZones, normalZones, pickedZone, projectSkyranger, roots, setProjectSkyranger, snapMode, zonesOn } from './editor_state.js';
import { gameToView } from './handles.js';
import { tileCorner } from './map_grid.js';
import { mirroredYaw } from './mirror_rules.js';
import { SKYRANGER_FLIGHTS, tidySkyranger, zoneLevels } from './project.js';
import { SKYRANGER_BOX, footprintInside as inside, footprintOverlaps as overlaps, groundedMesh, ownLandings, ownSlots, skyrangerFootprint,
         skyrangerPlace, turn, zoneFlightPlace } from './spawns.js';
import { runHub } from './edit_hub.js';
import { createViewGizmo } from './view_gizmo.js';

/** The Skyranger's id in the picked zone's place (editor_state.js pickedZone). */
export const SKYRANGER = 'skyranger';
// (the ship's colour on the landing zones' layer: the map's own landings' blue, white while picked; a zone's flight place
// a fainter grey blue)
const SHIP = 0x4aa3ff, SHIP_PICKED = 0xffffff, ZONE_SHIP = 0x9fb7cc;
// the words for the snap setting's steps (snap_steps.js SNAP_STEPS)
const MOVE_WORDS = { off: 'smoothly', fine: 'in steps of 24 units', tile: 'by whole tiles across and storeys up' };
const TURN_WORDS = { off: 'to any angle', fine: 'by 15 degrees', tile: 'by quarter turns' };

export function createSkyrangerWiring({ $, camera, controls, editChanged, flashHint, floorStays, gizmo, isLanding, landingLayer,
                                        projectChanged, redraw, renderer, world, zonesNow }) {
  // ---------------------------------------------------------------- the flights (the Skyranger place plan, S9)
  let flights = null;       // [{ id, name, line, path, ... }], the eight first (null until read)
  ask('/dropship-flights.json').then(d => { flights = d?.flights ?? []; redraw(); });
  const flightOf = id => (flights ?? []).find(f => f.id === id) ?? null;
  // the map's own flight for group 0 (the export's intro places: 57), '01' to '08' or another event's own name, or null
  const baseFlight = () => ((data?.intro?.places ?? []).find(p => p.group === null || p.group === undefined || p.group === 0)?.flight) ?? null;

  // ---------------------------------------------------------------- where it stands
  let drag = null;          // while the gizmo is dragged: { location, yaw } drawn in place of the place
  const editing = () => Boolean(data) && data.scope === 'map' && !data.preview && !builderMode;
  const sky = () => projectSkyranger ?? {};
  /** Where it stands now: { location, yaw, how } (spawns.js skyrangerPlace; a drag's place while one goes on), or null. */
  function placeNow() {
    if (!editing()) return null;
    const at = skyrangerPlace(data, zonesNow(), sky());
    return at && drag ? { ...at, location: drag.location, yaw: drag.yaw } : at;
  }
  // landing 1's grounded Skyranger mesh (export 22's landing record), and its box (its mesh's bounds, else the plan's)
  const landing1 = () => (data ? ownLandings(data)[0]?.landing ?? null : null);
  function shipBox() {
    const mesh = groundedMesh(landing1()), obj = mesh ? (data.objects ?? []).find(o => o.actor === mesh.path) : null;
    const b = obj && data.meshes?.[obj.mesh]?.bounds;
    return b && (obj.scale ?? [1, 1, 1]).every(v => Math.abs(v - 1) < 1e-6) ? [[b[0], b[1], b[2]], [b[3], b[4], b[5]]] : SKYRANGER_BOX;
  }

  // ---------------------------------------------------------------- the changes, each one undo step
  function setSky(next, words) {
    const before = projectSkyranger ? { ...projectSkyranger } : null, after = next ? tidySkyranger(next) : null;
    gizmo.record({ label: 'Change the Skyranger',
      redo: () => { setProjectSkyranger(after ? JSON.parse(JSON.stringify(after)) : null); changed(); },
      undo: () => { setProjectSkyranger(before ? JSON.parse(JSON.stringify(before)) : null); changed(); },
    });
    if (words) flashHint(`${words} · Ctrl+Z undoes`);
  }
  // (the zones' layer drawn again: the ship with it, zones_wiring.js refreshLandingZones; the Build's pieces hidden anew)
  function changed() { redraw(); runHub('zone-edit'); projectChanged(); editChanged(); }
  // the place set by hand: where it stands now, moved or turned
  const placed = (location, yaw) => ({ ...sky(), location: location.map(v => Math.round(v * 100) / 100), yaw: Math.round(((yaw % 65536) + 98304) % 65536 - 32768) });
  /** [ and ]: a quarter turn left or right (an explicit command, whatever the snap). */
  function turnQuarter(way) {
    const at = placeNow();
    if (!at) return;
    setSky(placed(at.location, at.yaw + way * QUARTER), `Turned the Skyranger a quarter ${way > 0 ? 'right' : 'left'}`);
  }
  /** Mirror X or Y (mirror.js): it faces the mirrored way where it stands; with `copy` it says why none is made. */
  function mirror(axis, copy = false) {
    const at = placeNow();
    if (!at) return false;
    if (copy) { flashHint('Not copied: a map has one Skyranger'); return true; }
    if (axis > 1) { flashHint('The Skyranger lands on the ground: Mirror X or Y mirrors its facing'); return true; }
    setSky(placed(at.location, mirroredYaw(at.yaw, axis)), 'Mirrored the Skyranger\'s facing');
    return true;
  }
  /** Why the Skyranger isn't copied, cut or deleted (zones_wiring.js: Ctrl+C, Ctrl+X, Ctrl+D, Delete). */
  const skyrangerWhy = 'a map has one Skyranger, while it has landing zones (untick "Stays on the map" and it leaves after the landing)';

  // ---------------------------------------------------------------- its gizmo
  const wanted = () => pickedZone === SKYRANGER && zonesOn && landingLayer.visible;
  const view = createViewGizmo({ camera, dom: renderer.domElement, world, orbit: controls, flashHint, freeTurn: true,
    at: () => { const p = wanted() ? placeNow() : null; return p ? gameToView(p.location) : null; },
    modes: ['translate', 'rotate'], what: 'the Skyranger',
    said: mode => (mode === 'rotate' ? `Turn the Skyranger ${TURN_WORDS[snapMode]}, as the snap setting ([ and ] turn it a quarter; G moves it)`
      : mode === 'translate' ? `Move the Skyranger ${MOVE_WORDS[snapMode]}, as the snap setting (R turns it)`
      : 'The Skyranger picked, without handles (G moves it, R turns it)'),
    preview: change => {
      const at = skyrangerPlace(data, zonesNow(), sky());
      drag = change && at ? moved(at, change) : null;
      redraw();
    },
    commit: change => {
      const at = skyrangerPlace(data, zonesNow(), sky());
      drag = null;
      if (!at) return;
      const m = moved(at, change);
      setSky(placed(m.location, m.yaw), change.yaw ? 'Turned the Skyranger' : 'Moved the Skyranger');
    },
    revert: () => { drag = null; redraw(); },
    noCopy: 'Not copied: a map has one Skyranger · the drag moves it' });
  const moved = (at, change) => (change.move
    ? { location: [at.location[0] + change.move[0], at.location[1] + change.move[1], at.location[2] + change.move[2]], yaw: at.yaw }
    : { location: [...at.location], yaw: at.yaw + (change.yaw ?? (change.turns ?? 0) * QUARTER) });

  // ---------------------------------------------------------------- drawn
  const lineMaterial = (color, opacity, dashed = false) => (dashed
    ? new THREE.LineDashedMaterial({ color, transparent: true, opacity, depthWrite: false, depthTest: false, dashSize: 70, gapSize: 50 })
    : new THREE.LineBasicMaterial({ color, transparent: true, opacity, depthWrite: false, depthTest: false }));
  const segments = (pts, material) => {
    const line = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(pts.map(gameToView)), material);
    line.raycast = () => {}; line.renderOrder = 9;
    return line;
  };
  let ghost = null;         // the grounded Skyranger's mesh drawn at the place (a clone of its piece), in the world
  function dropGhost() { if (ghost) { world.remove(ghost); ghost = null; } }
  // A ship's box at `at` ({ location, yaw }) into `group`: its box's edges and its nose (the mesh's -y end; the ramp at
  // +y faces the squad), at `opacity`, and the flight `flight`'s path in, dashed, where given; returns its corners and
  // its local point maker
  function outline(group, at, color, opacity, flight = null) {
    const [[cx, cy, cz], [hx, hy, hz]] = shipBox(), [x, y, z] = at.location;
    const local = ([u, v, w]) => { const d = turn([u, v, 0], at.yaw); return [x + d[0], y + d[1], z + w]; };
    const z0 = cz - hz, z1 = cz + hz, c = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([sx, sy]) => [cx + sx * hx, cy + sy * hy]);
    const edges = [];
    for (let k = 0; k < 4; k++) {
      const a = c[k], b = c[(k + 1) % 4];
      edges.push(local([...a, z0]), local([...b, z0]), local([...a, z1]), local([...b, z1]), local([...a, z0]), local([...a, z1]));
    }
    group.add(segments(edges, lineMaterial(color, opacity)));
    const nose = cy - hy;
    group.add(segments([local([-200, nose + 180, z0 + 6]), local([0, nose - 10, z0 + 6]), local([0, nose - 10, z0 + 6]), local([200, nose + 180, z0 + 6])],
                       lineMaterial(color, Math.min(1, opacity + 0.15))));
    if (flight?.path?.length > 1) {
      const pts = flight.path.map(([u, v, w]) => local([u, v, w]));
      const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts.map(gameToView)), lineMaterial(0x7fc8ff, 0.7, true));
      line.computeLineDistances(); line.raycast = () => {}; line.renderOrder = 9;
      group.add(line);
    }
    return { corners: c, local };
  }
  /** The ship on the landing zones' layer (zones_wiring.js refreshLandingZones calls it after the zones). */
  function draw() {
    dropGhost();
    const at = placeNow();
    placeGizmo();
    refresh();
    drawZoneFlight();
    if (!at) return;
    const picked = pickedZone === SKYRANGER, shown = sky().shown === true, color = picked ? SHIP_PICKED : SHIP;
    const group = new THREE.Group();
    group.userData.zoneId = SKYRANGER;
    // its box, nose and (shown only while it is picked: S9) the picked flight's path in
    const { corners: c, local } = outline(group, at, color, shown || picked ? 0.75 : 0.45, picked ? flightOf(sky().flight ?? baseFlight()) : null);
    // its footprint, picked by it, faint (fainter while it leaves after the landing)
    const foot = new THREE.Mesh(new THREE.ShapeGeometry(new THREE.Shape(c.map(([u, v]) => { const p = local([u, v, 0]); return new THREE.Vector2(p[0], p[1]); }))),
      new THREE.MeshBasicMaterial({ color, transparent: true, opacity: picked ? 0.3 : shown ? 0.2 : 0.12, depthWrite: false, depthTest: false, side: THREE.DoubleSide }));
    foot.geometry.rotateX(Math.PI / 2); foot.position.y = at.location[2] + 4; foot.userData.zoneId = SKYRANGER; foot.renderOrder = 8;
    group.add(foot);
    landingLayer.add(group);
    // the grounded Skyranger's mesh at the place, where the map has one (its own piece hidden: hiddenActors)
    const mesh = groundedMesh(landing1()), root = mesh ? [...roots.values()].find(r => r.userData.source?.actor === mesh.path) : null;
    if (root && (zonesOn || normalZones || shown)) {
      ghost = new THREE.Group(); ghost.matrixAutoUpdate = false;
      const from = gameToView(mesh.location), to = gameToView(at.location), d = -(at.yaw - mesh.rotation[1]) * Math.PI / 32768;
      ghost.matrix.makeTranslation(to.x, to.y, to.z).multiply(new THREE.Matrix4().makeRotationY(d)).multiply(new THREE.Matrix4().makeTranslation(-from.x, -from.y, -from.z));
      const copy = root.clone(true);
      copy.visible = true; copy.traverse(o => { o.raycast = () => {}; });
      ghost.add(copy); world.add(ghost);
    }
  }
  /** The map's own Skyranger pieces the view doesn't show (cutaway.js, with zones_wiring.js movedLandingActors). */
  function hiddenActors() {
    const out = new Set();
    if (!editing()) return out;
    const shown = sky().shown === true, hand = Boolean(projectSkyranger?.location);
    ownLandings(data).forEach((o, k) => {
      if (shown && k === 0 && !hand) return;
      for (const a of o.landing?.skyranger?.actors ?? []) out.add(a.path);
    });
    return out;
  }
  function placeGizmo() { view.place(); }

  // ---------------------------------------------------------------- each zone's flight (stage 2: F1)
  // The picked zone's flight as the Build writes it (skyranger_edits.py chain): { zone, k, place, flight (its own or
  // null), first (it holds landing 1: its flight lands at the Skyranger) }, or null for a zone the squad lands at no
  // flight of its own for (no project list of zones, no squad there, or no place to land behind it)
  function zoneFlightOf(id) {
    if (!editing() || !landingZones || !id || id === SKYRANGER) return null;
    const zones = zonesNow(), k = zones.findIndex(z => z.id === id);
    if (k < 0) return null;
    const z = zones[k], slots = ownSlots(zones, ownLandings(data).length);
    if (k === slots[0]) return { zone: z, k, place: null, flight: null, first: true };
    if (z.lwr === false && !slots.includes(k) && !zoneLevels(z).length) return null;
    const at = zoneFlightPlace(data, z);
    return at ? { zone: z, k, place: at, flight: z.flight ?? null, first: false } : null;
  }
  // the flight a zone plays where it names none: the Skyranger's (the map's own where that says none)
  const skyFlight = () => sky().flight ?? baseFlight();
  let zoneShip = null;      // the picked zone's flight place drawn (a group on the landing zones' layer)
  function drawZoneFlight() {
    zoneShip = null;
    const f = zonesOn && landingLayer.visible ? zoneFlightOf(pickedZone) : null;
    if (!f?.place) return;
    zoneShip = new THREE.Group();
    outline(zoneShip, f.place, ZONE_SHIP, 0.4, flightOf(f.flight ?? skyFlight()));
    landingLayer.add(zoneShip);
  }
  /** The landing zone panel's Flight row for zone k (zones_wiring.js landingPanel): filled, shown for a zone with a
   *  flight of its own, and the notes on it (the ship landing in pieces there). */
  function zoneFlightPanel(z, k) {
    const f = zoneFlightOf(z?.id), row = $('landingFlightRow'), line = $('landingFlightLine');
    row.hidden = !f?.place; line.hidden = !f;
    if (!f) return [];
    if (f.first) { line.textContent = 'The intro lands at the Skyranger when the squad lands here: its panel picks the place and the flight.'; return []; }
    const own = skyFlight(), select = $('landingFlight');
    const options = [['', `The Skyranger's${own ? ` (${`${own} ${flightOf(own)?.name ?? ''}`.trim()})` : ''}`],
                     ...SKYRANGER_FLIGHTS.map(id => [id, `${id} ${flightOf(id)?.name ?? ''}`.trim()])];
    select.replaceChildren(...options.map(([v, t]) => Object.assign(document.createElement('option'), { value: v, textContent: t })));
    select.value = f.flight ?? '';
    const flight = flightOf(f.flight ?? own);
    line.textContent = `The ship lands behind the zone, as the game lays a landing out.${flight?.line ? ` ${flight.line}` : ''}`;
    const met = piecesIn(f.place);
    return met.length ? [`The intro's ship lands in ${met.length === 1 ? 'a piece' : `${met.length} pieces`} behind this zone (${met.slice(0, 4).join(', ')}${met.length > 4 ? ', ...' : ''}): seen during the landing only.`] : [];
  }

  // ---------------------------------------------------------------- its panel (design A)
  function refresh() {
    const panel = $('skyrangerPanel');
    const at = placeNow(), on = pickedZone === SKYRANGER && Boolean(at) && editing();
    panel.hidden = !on;
    if (!on) return;
    const s = sky(), hand = at.how === 'hand', shown = s.shown === true, mesh = groundedMesh(landing1());
    $('skyrangerChip').textContent = hand ? 'Placed by hand' : 'Beside zone 1';
    $('skyrangerChip').title = hand ? 'Moved or turned by hand: it stays where it was put when zone 1 moves'
      : at.how === 'landing' ? 'Where landing 1\'s grounded Skyranger stands, carried with the zone that holds that landing: it follows zone 1 until it is moved by hand'
      : 'Where the intro\'s flight lands on this map (it has no grounded Skyranger), moved with zone 1: it follows zone 1 until it is moved by hand';
    $('skyrangerBack').disabled = !hand;
    $('skyrangerInfo').textContent = shown
      ? `The intro's Skyranger lands here and stays after the landing. Plain EW: ${mesh ? 'the map\'s grounded Skyranger stands here' : 'the landed ship stands here'} through the battle. Long War, which takes the grounded one away, keeps the intro's ship here until a save is loaded.`
      : `The intro's Skyranger lands here, the squad walks off its ramp, and it leaves when the squad is out.${mesh ? ' The map\'s grounded Skyranger is taken out (plain EW too).' : ''}`;
    // the flights: the eight, the map's own marked (or first, where it is none of them)
    const select = $('skyrangerFlight'), base = baseFlight(), own = SKYRANGER_FLIGHTS.includes(base);
    const options = [...(own ? [] : [['', `The map's own${base ? ` (${flightOf(base)?.name ?? base})` : ''}`]]),
                     ...SKYRANGER_FLIGHTS.map(id => [id, `${id} ${flightOf(id)?.name ?? ''}${id === base ? ' (the map\'s own)' : ''}`.trim()])];
    select.replaceChildren(...options.map(([v, t]) => Object.assign(document.createElement('option'), { value: v, textContent: t })));
    select.value = s.flight ?? (own ? base : '');
    const flight = flightOf(s.flight ?? base);
    $('skyrangerLine').textContent = flight?.line ?? '';
    $('skyrangerLine').hidden = !flight?.line;
    $('skyrangerShown').checked = shown;
    const notes = shipNotes(at, shown, s.flight ?? base);
    $('skyrangerNotes').hidden = !notes.length; $('skyrangerNotes').textContent = notes.join(' ');
  }
  // Notes while editing, none of which blocks (the compiler's skyranger-blocked and skyranger-tiles: warnings for a
  // Skyranger kept on the map, notes for one that leaves; and flight 05's hover)
  // the pieces that stand in a ship's box at `at` (taller than a floor, across its height), by name
  function piecesIn(at) {
    const [[, , cz], [, , hz]] = shipBox();
    const { corners } = skyrangerFootprint(at, shipBox()), z0 = at.location[2] + cz - hz, z1 = at.location[2] + cz + hz;
    const own = new Set([...ownLandings(data).flatMap(o => [...(o.landing?.actors ?? []), ...(o.landing?.skyranger?.actors ?? [])].map(a => a.path))]);
    const met = [];
    for (const r of roots.values()) {
      const o = r.userData.source;
      if (!o || r.userData.deleted || o.hidden || o.layer === 'stream' || own.has(o.actor) || isLanding(o)) continue;
      const b = new THREE.Box3().setFromObject(r);
      if (b.isEmpty() || b.max.y - b.min.y <= 40 || b.min.y >= z1 || b.max.y <= z0 + 8) continue;
      if (overlaps(corners, [b.min.x, b.max.x, b.min.z, b.max.z])) met.push(String(o.actor ?? o.id).split('.').pop());
    }
    return met;
  }
  function shipNotes(at, shown, flight) {
    const out = [], { corners } = skyrangerFootprint(at, shipBox()), met = piecesIn(at);
    const words = shown ? '' : ' (seen during the landing only)';
    if (met.length) out.push(`It stands in ${met.length === 1 ? 'a piece' : `${met.length} pieces`} (${met.slice(0, 4).join(', ')}${met.length > 4 ? ', ...' : ''})${words}: move it clear.`);
    if (shown) {
      const corner = tileCorner(), grid = data.tileGrid;
      if (corner && grid) {
        const [sx, sy, sz] = grid.size ?? [96, 96, 64], level = Math.floor((at.location[2] + 1 - corner[2]) / sz);
        const over = (data.tactical?.floorTiles ?? []).filter(f => f.tile[2] === level && floorStays(f.actor)
          && inside(corners, corner[0] + (f.tile[0] + 0.5) * sx, corner[1] + (f.tile[1] + 0.5) * sy)).length;
        if (over) out.push(`It stands over ${over} floor tile${over === 1 ? '' : 's'} soldiers can reach: the grounded Skyranger is in the tiles the Build makes, and soldiers can't stand there.`);
      }
      if (flight === '05') out.push('Flight 05 ends with the ship still hovering about 230 up: kept on the map, it stays in the air.');
    }
    return out;
  }
  $('skyrangerBack').onclick = () => {
    const { location, yaw, ...rest } = sky();
    setSky(rest, 'The Skyranger is beside zone 1 again: it follows the zone');
  };
  $('skyrangerFlight').onchange = e => {
    const v = e.target.value, base = baseFlight(), { flight, ...rest } = sky();
    // (the map's own flight is said by saying nothing: each of its places keeps its own)
    setSky(v && v !== base ? { ...rest, flight: v } : rest, v && v !== base ? `The intro plays flight ${v} (${flightOf(v)?.name ?? ''}) at the Skyranger` : 'The intro plays the map\'s own flight');
    e.target.blur();
  };
  $('skyrangerShown').onchange = e => {
    const { shown, ...rest } = sky();
    setSky(e.target.checked ? { ...rest, shown: true } : rest, e.target.checked ? 'The Skyranger stays on the map after the landing' : 'The Skyranger leaves after the landing');
    e.target.blur();
  };

  return { draw, hiddenActors, mirror, placeGizmo, placeNow, refresh, skyrangerGizmo: view.controls, skyrangerGizmoWanted: wanted,
           skyrangerProxy: view.proxy, skyrangerWhy, turnQuarter, view, flights: () => flights, zoneFlightOf, zoneFlightPanel,
           zoneShip: () => zoneShip };
}
