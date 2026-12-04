// The pose rule of ladders, doors, cars and vans (private/plans/done/cars-doors-ladders-plan.md, section 3.2), as the compiler
// has it (tools/editor/compiler.py grid_move and nearest_grid_pose). Such a piece moves by whole tiles (96 across) and
// storeys (64 up) and turns by quarter turns of yaw from where its original stands, about tile corners, with pitch and
// roll as they were: everything the map saves per tile then maps exactly. The editor's Align to game pose puts a piece
// at nearestGridPose. Both pass the cases in tools/editor/tests/pose_rule_cases.json.
// With a size (a piece's `sizeBy`, the size tool plan) the move is the full one, M = A(pose) · K · A(source)⁻¹: a
// mirror (each factor 1 or -1) keeps the rule when M keeps up up and maps the tile grid onto itself (quarter turns and
// mirrors across tile lines or tile middles); any other size, or a mirror upside down, never does.
// Locations are game units (x, y, z up), rotations rotator units (pitch, yaw, roll), the origin the tile grid's corner.
import { LEVEL as STOREY, QUARTER, TILE } from './constants.js';
export const POSE_SLACK = 0.5;

// Half away from zero, as the compiler rounds (game_round).
const gameRound = n => (n >= 0 ? Math.floor(n + 0.5) : Math.ceil(n - 0.5));
const tidy = v => { const r = Math.round(v * 1e4) / 1e4; return r === 0 ? 0 : r; };

/** (x, y) turned by `turns` quarter turns of yaw, as the game turns an actor (+yaw takes X towards Y). */
export function turned([x, y], turns) {
  for (let i = 0; i < ((turns % 4) + 4) % 4; i++) [x, y] = [-y, x];
  return [x, y];
}

/** How a pose moves its original: { turns (0 to 3), translation, valid, why } (why: what breaks the rule). `size`: the
 *  piece's sizeBy (null or 1 each way: none). */
export function gridMove(srcLocation, srcRotation, location, rotation, origin, size = null) {
  if (sized(size)) return sizedGridMove(srcLocation, srcRotation, location, rotation, origin, size);
  const dyaw = rotation[1] - srcRotation[1], turns = gameRound(dyaw / QUARTER), why = [];
  if (Math.abs(rotation[0] - srcRotation[0]) > POSE_SLACK || Math.abs(rotation[2] - srcRotation[2]) > POSE_SLACK) why.push('pitch or roll');
  if (Math.abs(dyaw - turns * QUARTER) > POSE_SLACK) why.push('quarter turns');
  const r = turned(srcLocation, turns), o = turned(origin, turns);
  const t = [location[0] - r[0], location[1] - r[1], location[2] - srcLocation[2]];
  const off = v => Math.abs(v - gameRound(v));
  if ([(o[0] + t[0] - origin[0]) / TILE, (o[1] + t[1] - origin[1]) / TILE].some(v => off(v) * TILE > POSE_SLACK)) why.push('whole tiles');
  if (off(t[2] / STOREY) * STOREY > POSE_SLACK) why.push('whole storeys');
  return { turns: ((turns % 4) + 4) % 4, translation: t, valid: !why.length, why };
}

/** The valid pose nearest a proposed one: { location, rotation }. The nearest quarter turn and storey, and in X and Y
 *  the nearest of the places c + 96·(i, j), c = o − R(o − L0). With a mirror, the yaw that makes the move's turn whole
 *  and the place that puts the grid's corner on a corner; with another size, or a mirror upside down, null. */
export function nearestGridPose(srcLocation, srcRotation, location, rotation, origin, size = null) {
  if (sized(size)) return sizedNearestPose(srcLocation, srcRotation, location, rotation, origin, size);
  const turns = gameRound((rotation[1] - srcRotation[1]) / QUARTER);
  const ro = turned([origin[0] - srcLocation[0], origin[1] - srcLocation[1]], turns);
  const c = [origin[0] - ro[0], origin[1] - ro[1]];
  const xy = [0, 1].map(k => c[k] + TILE * gameRound((location[k] - c[k]) / TILE));
  const z = srcLocation[2] + STOREY * gameRound((location[2] - srcLocation[2]) / STOREY);
  return { location: [tidy(xy[0]), tidy(xy[1]), tidy(z)],
           rotation: [Math.trunc(srcRotation[0]), Math.trunc(srcRotation[1]) + turns * QUARTER, Math.trunc(srcRotation[2])] };
}

// --- with a size ---
const sized = size => Boolean(size) && size.some(k => Math.abs(k - 1) > 1e-6);
const isMirror = size => size.every(k => Math.abs(Math.abs(k) - 1) <= 1e-6);

// The actor's axes as the game makes them (export_math.transform): m[i][j] the world's i of its own axis j, scaled.
function transform(location, rotation, scale) {
  const [p, y, r] = rotation.map(v => v * 2 * Math.PI / 65536);
  const [cp, sp, cy, sy, cr, sr] = [Math.cos(p), Math.sin(p), Math.cos(y), Math.sin(y), Math.cos(r), Math.sin(r)];
  const axes = [[cp * cy, cp * sy, sp], [sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp],
                [-cr * sp * cy - sr * sy, cy * sr - cr * sp * sy, cr * cp]];
  return [0, 1, 2].map(i => [...[0, 1, 2].map(j => axes[j][i] * scale[j]), location[i]]);
}

// The full move's linear part (3 × 3) and translation.
export function moveParts(srcLocation, srcRotation, location, rotation, size) {
  const a = transform(srcLocation, srcRotation, [1, 1, 1]), b = transform(location, rotation, size);
  const at = [0, 1, 2].map(k => a[k][3]);
  const linear = [0, 1, 2].map(i => [0, 1, 2].map(j => [0, 1, 2].reduce((sum, k) => sum + b[i][k] * a[j][k], 0)));
  const translation = [0, 1, 2].map(i => b[i][3] - [0, 1, 2].reduce((sum, j) => sum + linear[i][j] * at[j], 0));
  return { linear, translation };
}

// What keeps a move from mapping the tile grid onto itself: [] when it does, else 'quarter turns', or the first of
// 'whole tiles' and 'whole storeys' it misses.
function onGrid(linear, t, origin) {
  const off = v => Math.abs(v - gameRound(v)), a = linear.map(row => row.map(Math.abs));
  if (Math.abs(linear[2][2] - 1) > 1e-3 || a[2][0] > 1e-3 || a[2][1] > 1e-3 || a[0][2] > 1e-3 || a[1][2] > 1e-3
      || [a[0][0], a[0][1], a[1][0], a[1][1]].some(v => Math.min(v, Math.abs(v - 1)) > 1e-3)) return ['quarter turns'];
  const why = [], corner = [0, 1].map(k => linear[k][0] * origin[0] + linear[k][1] * origin[1] + t[k]);
  if ([0, 1].some(k => off((corner[k] - origin[k]) / TILE) * TILE > POSE_SLACK)) why.push('whole tiles');
  if (off(t[2] / STOREY) * STOREY > POSE_SLACK) why.push('whole storeys');
  return why;
}

function sizedGridMove(srcLocation, srcRotation, location, rotation, origin, size) {
  const turns = gameRound((rotation[1] - srcRotation[1]) / QUARTER);
  const { linear, translation } = moveParts(srcLocation, srcRotation, location, rotation, size);
  let why;
  if (!isMirror(size)) why = ['its size'];
  else if (linear[2][2] < -1 + 1e-3) why = ['upside down'];
  else {
    why = onGrid(linear, translation, origin);
    if (why[0] === 'quarter turns' && (Math.abs(rotation[0] - srcRotation[0]) > POSE_SLACK || Math.abs(rotation[2] - srcRotation[2]) > POSE_SLACK)) why = ['pitch or roll'];
  }
  return { turns: ((turns % 4) + 4) % 4, translation, valid: !why.length, why };
}

function sizedNearestPose(srcLocation, srcRotation, location, rotation, origin, size) {
  const first = sizedGridMove(srcLocation, srcRotation, location, rotation, origin, size).why[0];
  if (!isMirror(size) || first === 'upside down' || first === 'pitch or roll') return null;
  // (the yaw that makes the move's turn whole: its turn about the vertical moves with the yaw one for one)
  const { linear } = moveParts(srcLocation, srcRotation, location, rotation, size);
  const angle = Math.atan2(linear[1][0], linear[0][0]) * 65536 / (2 * Math.PI);
  const rot = [Math.trunc(rotation[0]), Math.trunc(rotation[1]) + gameRound(QUARTER * gameRound(angle / QUARTER) - angle), Math.trunc(rotation[2])];
  const m = moveParts(srcLocation, srcRotation, location, rot, size), t = m.translation;
  const corner = [0, 1].map(k => m.linear[k][0] * origin[0] + m.linear[k][1] * origin[1] + t[k]);
  const xy = [0, 1].map(k => location[k] + origin[k] + TILE * gameRound((corner[k] - origin[k]) / TILE) - corner[k]);
  const z = location[2] - t[2] + STOREY * gameRound(t[2] / STOREY);
  return { location: [tidy(xy[0]), tidy(xy[1]), tidy(z)], rotation: rot };
}
