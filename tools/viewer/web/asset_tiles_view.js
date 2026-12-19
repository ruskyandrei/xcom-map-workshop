// The asset view's Tiles view (the asset library plan, 9.4): a row of views.js's Views list (Shift+I), shown only while
// a model is open, as its Collision view is. It draws on the stage's floor what the Collision section says in words: what
// one placement does to the tiles round it, a forecast (asset_page.tiles: the Build's tile emulation over flat ground at
// the model's foot, its pivot on a tile corner), at the saved size, pivot and flags and the collision mode and cell
// looked at, at one of four quarter turns (R steps it, the section's Turn chooses it). The drawing is Tactical
// Preview's Inspect drawing (tactical_overlay.js `show` and `forecast`): a tile filled solid red, filled in part dotted
// red, a floor on the model teal, each side's cover a shield (high whole, low half) on the side it is taken from, a tile
// beside a filled one that gets no cover from it (F-318) dotted amber.
//
// forecastCells turns the server's answer into the overlay's grid, rows and cells (the node tests read it:
// tests/asset_tiles_view_test.mjs). createTilesView takes the camera and the group of the stage it draws into, and
// gives draw(answer), clear() and tick() (its shields turned to the camera each frame).
import * as THREE from 'three';
import { createTacticalOverlay } from './tactical_overlay.js';

const WAY = { '+X': [1, 0], '-X': [-1, 0], '+Y': [0, 1], '-Y': [0, -1] };
export const TURNS = [0, 1, 2, 3];
export const TURN_WORDS = ['0°', '90°', '180°', '270°'];
const LEVEL = 64;

/** The overlay's grid, rows (Map of String(tile) to {tile, location, normal, faces}) and cells ({tile, filled, partly,
 *  floor, gap, faces}) of a forecast (asset_page.tiles' answer): every ground tile at the model's foot, a floor on the
 *  model at its height; another storey's tile with no floor is left out (it is inside the model). */
export function forecastCells(f) {
  if (!f || f.none || !f.rows) return null;
  const grid = { corner: [...f.corner], size: [96, 96, LEVEL] };
  const ground = f.corner[2] + 1, rows = new Map(), cells = [];
  for (const r of f.rows) {
    const onFloor = r.floor && r.onModel;
    if (r.tile[2] !== 0 && !onFloor) continue;
    const faces = Object.entries(r.cover ?? {}).filter(([way]) => WAY[way]).map(([way, height]) => ({ direction: WAY[way], height, face: way }));
    rows.set(String(r.tile), { tile: r.tile, location: [r.at[0], r.at[1], onFloor ? r.at[2] : ground], normal: [0, 0, 1], faces, status: null });
    cells.push({ tile: r.tile, filled: Boolean(r.filled), partly: Boolean(r.partly), floor: Boolean(onFloor), gap: Boolean(r.gaps?.length), faces });
  }
  return { grid, rows, cells };
}

export function createTilesView({ camera, parent }) {
  const holder = new THREE.Group(); holder.name = 'asset tiles';
  parent.add(holder);
  const overlay = createTacticalOverlay({ camera, world: holder, rayAt: () => null, chosenStorey: () => null });
  let shown = null;
  function draw(f) {
    const drawn = forecastCells(f);
    if (!drawn) { clear(); return; }
    overlay.show(drawn.grid, drawn.rows);
    overlay.forecast(drawn.cells);
    shown = f;
  }
  function clear() { if (shown) overlay.clear(); shown = null; }
  function tick() { if (shown) overlay.orient(camera); }
  return { draw, clear, tick, get drawn() { return shown; } };
}
