// The Mirror command's rules (the size tool plan, stage M): what a reflection across a plane does to each kind of thing,
// in game space (x, y, z up; units; rotators in native units, 65536 a turn), with no three.js and no page state.
// - A piece with a left and a right (a level piece, a prop, a destructible, a fracturing wall, a car's parts) is
//   mirrored as the game's own mirrored pieces are: a pose and one axis of its size negated. With F the reflection, A its
//   pose, D the flip of one of its own axes and K its size, F·A·K = (F·A·D)·(D·K): F·A·D is a rotation, and the axis
//   flipped is the piece's own nearest the plane's normal (nearestAxis), so its rotation changes least, not at all when
//   the plane is square to it (mirroredSize).
// - A thing with a direction but no left and right (a light, an effect, a sound) keeps its forward axis mirrored: the
//   axis flipped is its own Y or Z, whichever is nearer the normal (nearestAxis with [1, 2]).
// - A thing the game keeps per tile (a spawn point, a mission object, a landing zone, a diagonal cover mark) and a
//   building's floor box are mirrored across one of the world's upright planes through the tile line or tile middle
//   nearest the pivot (tilePlane), so tiles land on tiles and a box stays a box: a point (mirroredPoint), a facing
//   (mirroredYaw), a box (mirroredBox) and a mark's diagonal (mirroredToward).
// mirror.js does the command with these.

/** The world's axis a normal is: 0 for x, 1 for y, 2 for z. */
export const AXES = ['X', 'Y', 'Z'];

/** The one of a thing's own axes (`axes`: its x, y and z as game-space unit vectors, a rotation's columns) nearest the
 *  plane's normal `normal` (a unit vector), among `among` (default all three): its index. Ties go to the first. */
export function nearestAxis(axes, normal, among = [0, 1, 2]) {
  let best = among[0], most = -1;
  for (const i of among) {
    const along = Math.abs(axes[i][0] * normal[0] + axes[i][1] * normal[1] + axes[i][2] * normal[2]);
    if (along > most + 1e-9) { most = along; best = i; }
  }
  return best;
}

/** A size (sizeBy or null: 1 on each axis) with its axis `axis` negated: the size a piece mirrored on that axis has. */
export function mirroredSize(sizeBy, axis) {
  const size = sizeBy ? [...sizeBy] : [1, 1, 1];
  size[axis] = -size[axis];
  return size.every(v => v === 1) ? null : size;
}

/** The plane a selection with per-tile things or a floor box is mirrored across: the world's axis `axis` (0 or 1) at
 *  the tile line or tile middle nearest the pivot's coordinate `at`, the tiles counted from `origin` (the tile grid's
 *  corner on that axis). Tile lines and middles alike map the grid onto itself. */
export function tilePlane(at, origin, tile = 96) {
  const half = tile / 2;
  return origin + Math.round((at - origin) / half) * half;
}

/** A point mirrored across the world plane `axis` = `at` (game space). */
export function mirroredPoint(point, axis, at) {
  const out = [...point];
  out[axis] = 2 * at - point[axis];
  return out;
}

/** A yaw (rotator units) mirrored across an upright world plane square to `axis` (0: x, 1: y): the facing's direction
 *  reflected. A plane square to x turns a facing at φ to half a turn less φ; one square to y, to −φ. Whole turns are
 *  kept in [0, 65536). */
export function mirroredYaw(yaw, axis, turn = 65536) {
  const out = axis === 0 ? turn / 2 - yaw : -yaw;
  return ((out % turn) + turn) % turn;
}

/** A box [x0, y0, z0, x1, y1, z1] mirrored across the world plane `axis` = `at`: the same box, its sides on that axis
 *  reflected and in order again. */
export function mirroredBox(box, axis, at) {
  const out = [...box], a = 2 * at - box[axis], b = 2 * at - box[axis + 3];
  out[axis] = Math.min(a, b); out[axis + 3] = Math.max(a, b);
  return out;
}

/** A diagonal cover mark's directions ([[dx, dy], ...], each of ±1) mirrored across an upright world plane square to
 *  `axis` (0 or 1): each diagonal the other one. */
export const mirroredToward = (toward, axis) => toward.map(([dx, dy]) => (axis === 0 ? [-dx, dy] : [dx, -dy]));

/** The reflection across the plane through `point` square to the unit vector `normal`, as a 4 × 4 matrix in rows
 *  (game space): x ↦ x − 2 ((x − point) · n) n. */
export function reflection(normal, point) {
  const [a, b, c] = normal, d = 2 * (a * point[0] + b * point[1] + c * point[2]);
  return [[1 - 2 * a * a, -2 * a * b, -2 * a * c, d * a],
          [-2 * b * a, 1 - 2 * b * b, -2 * b * c, d * b],
          [-2 * c * a, -2 * c * b, 1 - 2 * c * c, d * c],
          [0, 0, 0, 1]];
}
