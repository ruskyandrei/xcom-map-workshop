// A ladder's climb ends, as tools/viewer/ladders.py has them (its ends(); private/plans/done/cars-doors-ladders-plan.md 2.1 and
// 5.2): the foot tile (the tile of B = L − 16·fwd + (0, 0, 8)) must have floor, and the top tile (of T = L + 76·fwd +
// (0, 0, h + 8), h the ladder's height, ladderHeight) or the tile below it must have floor too: that one, T′,
// gets the down link. The compiler warns of a ladder copy that fails (ladder-climb); the inspector marks both ends.
// (exported for tests/twin_constants_test.mjs, which holds them to tests/twin_constants.json as ladders.py's)
export const TOP_REACH = 76, FOOT_BACK = 16, END_LIFT = 8, TURN = 65536;
// An invisible ladder's height as the game reads it over its record's height (ladders.py PATH_OVER): its box mesh
// stands 30 over it and the bounds grow by 1 each way, so a one-storey path is taken as going up.
export const PATH_OVER = 32;
/** An invisible ladder's height as the game reads it (ladders.py path_height): the `h` its ends are counted with. */
export const pathHeight = height => Number(height) + PATH_OVER;
// A flat piece the project adds is expected to give floor, as the compiler has it (floor_edits.py added_floors;
// EXP-45): no more than FLOOR_THICK high, with HEADROOM clear over a tile (F-71).
export const FLOOR_THICK = 40, HEADROOM = 150;

/** The map's fully occupied tiles (the export's tactical.fullTiles, export 51: runs [x, y, z0, z1] up a column) as a
 *  Set of 'x,y,z', or null for an older export. ladders.py full_tiles is the twin. */
export function fullTiles(tactical) {
  const runs = tactical?.fullTiles;
  if (!Array.isArray(runs)) return null;
  const out = new Set();
  for (const [x, y, z0, z1] of runs) for (let z = z0; z <= z1; z++) out.add(`${x},${y},${z}`);
  return out;
}

// A model can be a thin deck on tall legs. Probe its actual collision at tile centres after
// scaling and rotation, using the same grid corner as model_tiles.tops. Keep separate heights
// in one column only with standing room. The returned flat boxes feed the ordinary floor checks.
export function deckFloors(grid, corner, solids) {
  const columns = new Map(), dims = grid.dimensions;
  for (const { box, spanAt } of solids) {
    const low = k => Math.max(0, Math.ceil((box[k*2] - corner[k]) / 96 - 0.5));
    const high = k => Math.min((dims?.[k] ?? Infinity) - 1, Math.floor((box[k*2+1] - corner[k]) / 96 - 0.5));
    for (let x = low(0); x <= high(0); x++) for (let y = low(1); y <= high(1); y++) {
      const cx = corner[0] + (x + 0.5)*96, cy = corner[1] + (y + 0.5)*96;
      const span = spanAt(cx, cy);
      if (!span) continue;
      const key = `${x},${y}`;
      if (!columns.has(key)) columns.set(key, { x, y, spans: [] });
      columns.get(key).spans.push(span);
    }
  }
  const pieces = [];
  for (const { x, y, spans } of columns.values()) {
    const ax = grid.origin[0] + x*96, ay = grid.origin[1] + y*96;
    for (const { top, walkable } of spans) {
      if (!walkable || spans.some(s => s.top > top + 1 && s.bottom < top + HEADROOM)) continue;
      pieces.push({ box: [ax, ax + 96, ay, ay + 96, top, top] });
    }
  }
  return pieces;
}

// A solid with Floor off can still take a tile's standing room. A missing role on a legacy
// export retains the flat-box estimate. The compiler's twin is FloorEdits.added_floors.
export function floorTops(pieces, origin, dimensions, full = null) {
  const solid = pieces.filter(p => p.box && p.collidesAfter !== false), tops = new Map();
  for (const p of solid) {
    const b = p.box;
    if (p.floorAfter === 'off' || p.floorAfter === 'closed' || b[5] - b[4] > FLOOR_THICK) continue;
    const z = Math.floor((b[5] + 2 - origin[2]) / 64);
    if (z < 0 || (dimensions && z >= dimensions[2])) continue;
    const low = k => Math.max(0, Math.ceil((b[k*2] - origin[k]) / 96 - 0.5));
    const high = k => Math.min((dimensions?.[k] ?? Infinity) - 1, Math.floor((b[k*2+1] - origin[k]) / 96 - 0.5));
    const near = solid.map(o => o.box).filter(o => b[5] + 8 < o[4] && o[4] < b[5] + HEADROOM);
    for (let x = low(0); x <= high(0); x++) {
      for (let y = low(1); y <= high(1); y++) {
        const cx = origin[0] + 96 * (x + 0.5), cy = origin[1] + 96 * (y + 0.5), key = `${x},${y},${z}`;
        if (full && (full.has(key) || full.has(`${x},${y},${z + 1}`))) continue;
        if (near.some(o => o[0] <= cx && cx <= o[1] && o[2] <= cy && cy <= o[3])) continue;
        tops.set(key, Math.max(b[5], tops.get(key) ?? -Infinity));
      }
    }
  }
  return tops;
}

export function addedFloors(boxes, origin, dimensions, full = null) {
  return new Set(floorTops(boxes.map(box => ({ box })), origin, dimensions, full).keys());
}

/** The ladder and EXALT snapshot. Keep actual floor positions and slope normals. A new flat top
 * carries its real height at the tile centre. The source of a real row may have moved or gone. */
export function floorSnapshot(grid, exported, gone, pieces, full, grownFrom = null) {
  const { origin, dimensions } = grid, size = grid.size ?? [96, 96, 64], rows = new Map();
  const at = tile => tile.map((v, k) => origin[k] + (v + (k === 2 ? 0 : 0.5)) * size[k]);
  for (const f of exported ?? []) {
    if (gone.has(f.actor) || f.tile.some((v, k) => v < 0 || (dimensions && v >= dimensions[k]))) continue;
    const key = f.tile.join(',');
    if (!rows.has(key)) rows.set(key, { ...f, location: f.location ?? at(f.tile), normal: f.normal ?? [0, 0, 1],
                                        ...(!f.location && { levelOnly: true }) });
  }
  const base = new Set(rows.keys()), tops = floorTops(pieces, origin, dimensions, full);
  if (grownFrom && dimensions) {
    for (let x = 0; x < dimensions[0]; x++) for (let y = x < grownFrom[0] ? grownFrom[1] : 0; y < dimensions[1]; y++) {
      const key = `${x},${y},0`;
      if (!tops.has(key)) tops.set(key, origin[2]);
    }
  }
  for (const [key, z] of tops) {
    const existing = rows.get(key);
    if (existing && !existing.levelOnly && existing.location[2] >= z) continue;
    const tile = key.split(',').map(Number), location = at(tile);
    location[2] = z;
    rows.set(key, { tile, location, normal: [0, 0, 1] });
  }
  return { base, floors: new Set(rows.keys()), rows: [...rows.values()] };
}

/** A ladder's height (ladders.py height, the game's GetHeight): its mesh's bounds box (the export's seven floats:
 *  origin, extent, radius) grown by 1, against the actor's own place: max(top, 0) - min(bottom, 0) in z. `size`: a
 *  sized ladder's sizeBy, whose Z multiplier stretches the box; the climb's offsets are not scaled (the Build puts a
 *  ladder's size on its mesh component, and the game takes them through the actor's frame). */
export function ladderHeight(bounds, size = null) {
  const kz = size ? Number(size[2]) : 1, oz = Number(bounds[2]) * kz, ez = Number(bounds[5]) * Math.abs(kz);
  return Math.max(oz + ez + 1, 0) - Math.min(oz - ez - 1, 0);
}

/** The climb's top and foot points for a ladder at `location` turned `rotation` (rotator units), `h` high. */
function ladderPoints(location, rotation, h) {
  const yaw = rotation[1] * 2 * Math.PI / TURN, fx = Math.cos(yaw), fy = Math.sin(yaw);
  return { top: [location[0] + TOP_REACH * fx, location[1] + TOP_REACH * fy, location[2] + h + END_LIFT],
           foot: [location[0] - FOOT_BACK * fx, location[1] - FOOT_BACK * fy, location[2] + END_LIFT] };
}

export const tileOf = (point, origin, size = [96, 96, 64]) => point.map((v, k) => Math.floor((v - origin[k]) / size[k]));

/** The ends against `floors` (a Set of 'x,y,z' tiles with floor), their tiles counted from `origin`, the corner the
 *  game counts its tiles from (map_grid.js tileCorner): { top, foot, topTile, footTile, linkedTop (or null), footFloor,
 *  climbs, why }. */
export function ladderEnds(location, rotation, h, origin, floors) {
  const { top, foot } = ladderPoints(location, rotation, h);
  const t = tileOf(top, origin), f = tileOf(foot, origin), below = [t[0], t[1], t[2] - 1];
  const has = tile => floors.has(tile.join(','));
  // (the tile under the top only from level 1 up: the link step looks no lower, research/native/ladder-links.md)
  const linkedTop = has(t) ? t : below[2] >= 1 && has(below) ? below : null;
  const why = [['foot', has(f)], ['top', Boolean(linkedTop)]].filter(([, ok]) => !ok).map(([w]) => w);
  return { top, foot, topTile: t, footTile: f, linkedTop, footFloor: has(f), climbs: !why.length, why };
}
