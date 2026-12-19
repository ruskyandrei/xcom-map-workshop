// What is pure about a model's own collision boxes in the asset view (asset_boxes.js; the asset library's stage C1):
// where a box stands on the stage for the size and pivot being edited, a move, a turn, a size along one of its faces
// and a typed number made into the box the record keeps, a new box and a copy, and the boxes in words; held by
// tests/asset_boxes_rules_test.mjs. Game axes (x, y across, z up) and game units throughout.
//
// The record keeps each box in the model's own frame (asset_store.py own_boxes: game units at size 1 from the file's
// origin, a turn in degrees about the up axis through its centre, +X toward +Y as a placement's yaw), so the boxes stay
// on the mesh when the size or pivot changes. The stage's origin is the pivot and the model is drawn at the edit's
// size: a box's centre on the stage is (centre − pivot) · size and its sides size · its own (model_collision.own_boxes,
// the Build's rule). Nothing here rounds what a drag or a typed number gives: Snap's steps are taken before (the
// gizmo's, draggedLength's, typedStep's), and the store takes any number in its range.

export const MOST = 256;                  // asset_store.OWN_BOXES
export const LEAST_SIDE = 0.1, MOST_SIDE = 100000;   // asset_store.OWN_SIDE, units at size 1
export const TILE = 96;
const sideOf = v => Math.min(MOST_SIDE, Math.max(LEAST_SIDE, v));

/** A turn kept within (−180, 180] degrees, as typed or turned (the store takes −360 to 360). */
export function turnWithin(turn) {
  let t = Number(turn);
  if (t > -180 && t <= 180) return t === 0 ? 0 : t;      // (as it is: nothing worked on a turn already within)
  t = ((t % 360) + 360) % 360;
  if (t > 180) t -= 360;
  return t === 0 ? 0 : t;
}
/** A box of the record ({centre, size, turn?}) with its turn left out where it is none. */
export function tidyBox(box) {
  const t = turnWithin(box.turn ?? 0);
  return { centre: [...box.centre], size: [...box.size], ...(t ? { turn: t } : {}) };
}
/** Where a box stands on the stage at the edit's size and pivot: { centre, size, turn }. */
export function onStage(box, edit) {
  const s = edit.size ?? 1, p = edit.pivot ?? [0, 0, 0];
  return { centre: [0, 1, 2].map(i => (box.centre[i] - p[i]) * s), size: box.size.map(v => v * s), turn: box.turn ?? 0 };
}
/** The box moved on the stage by `move` (game units, the gizmo's, already stepped). */
export const movedBox = (box, move, edit) => tidyBox({ ...box, centre: box.centre.map((v, i) => v + move[i] / (edit.size ?? 1)) });
/** The box turned by `degrees` about the up axis through its centre. */
export const turnedBox = (box, degrees) => tidyBox({ ...box, turn: (box.turn ?? 0) + degrees });
/** The box's own axis `axis` (0 x, 1 y, 2 up) as a direction in the model's frame, its turn taken. */
export function axisOf(box, axis) {
  if (axis === 2) return [0, 0, 1];
  const t = box.turn ?? 0, a = t * Math.PI / 180;
  // (a whole quarter's sines exact, so a box squared to the axes stays square)
  const c = t % 90 === 0 ? Math.round(Math.cos(a)) + 0 : Math.cos(a), s = t % 90 === 0 ? Math.round(Math.sin(a)) + 0 : Math.sin(a);
  return axis === 0 ? [c, s, 0] : [-s + 0, c, 0];
}
/** The box with its side `side` (−1 or +1) on its own axis `axis` dragged to make that side's length `length` on the
 *  stage (units at the edit's size), the opposite face staying where it is. */
export function sizedBox(box, axis, side, length, edit) {
  const s = edit.size ?? 1, next = sideOf(length / s), grow = next - box.size[axis], d = axisOf(box, axis);
  const size = [...box.size]; size[axis] = next;
  return tidyBox({ ...box, size, centre: box.centre.map((v, i) => v + side * d[i] * grow / 2) });
}
/** The six face handles of a box on the stage: [{ key, axis, side, at (the face's middle), dir (outwards), length }]. */
export function faces(box, edit) {
  const b = onStage(box, edit), out = [];
  for (const axis of [0, 1, 2]) {
    const d = axisOf(box, axis);
    for (const side of [-1, 1]) {
      out.push({ key: `${'xyz'[axis]}${side > 0 ? '+' : '-'}`, axis, side, length: b.size[axis],
                 at: b.centre.map((v, i) => v + side * d[i] * b.size[axis] / 2), dir: d.map(v => side * v + 0) });
    }
  }
  return out;
}
/** A number typed into the picked box's fields (`field` 'x', 'y', 'z' of its centre on the stage, 'w', 'd', 'h' its
 *  sides on the stage, 'turn' degrees), made into the box. Snap's step is the caller's (typedStep, typedLength). */
export function typedBox(box, field, value, edit) {
  const s = edit.size ?? 1, p = edit.pivot ?? [0, 0, 0];
  if (['x', 'y', 'z'].includes(field)) {
    const i = 'xyz'.indexOf(field), centre = [...box.centre];
    centre[i] = value / s + p[i];
    return tidyBox({ ...box, centre });
  }
  if (['w', 'd', 'h'].includes(field)) {
    const i = 'wdh'.indexOf(field), size = [...box.size];
    size[i] = sideOf(value / s);
    return tidyBox({ ...box, size });
  }
  if (field === 'turn') return tidyBox({ ...box, turn: value });
  return box;
}
/** The picked box's numbers as the fields show them: its centre from the pivot and its sides, on the stage, and its turn. */
export function fieldsOf(box, edit) {
  const b = onStage(box, edit);
  return { x: b.centre[0], y: b.centre[1], z: b.centre[2], w: b.size[0], d: b.size[1], h: b.size[2], turn: turnWithin(b.turn) };
}
/** A new box: a tile across each way on the stage, at the middle of the model's box (`fileBox`, at size one about the
 *  file's origin: asset_view_rules.js fileBox). */
export function newBox(fileBoxNow, edit) {
  const f = fileBoxNow, side = TILE / (edit.size ?? 1);
  return { centre: [(f[0] + f[3]) / 2, (f[1] + f[4]) / 2, (f[2] + f[5]) / 2], size: [side, side, side] };
}
/** A copy of a box beside it: moved along its own x by its own width. */
export function besideBox(box) {
  const d = axisOf(box, 0);
  return tidyBox({ ...box, centre: box.centre.map((v, i) => v + d[i] * box.size[0]) });
}
/** The boxes in a line for the Collision fold ("3 boxes of your own, one turned"). */
export function boxesLine(boxes) {
  const n = boxes?.length ?? 0;
  if (!n) return 'No boxes yet: Add box puts one at its middle, or Start from… begins from what the editor makes';
  const turned = boxes.filter(b => b.turn && b.turn % 90).length;
  return `${n} ${n === 1 ? 'box' : 'boxes'} of your own${turned ? `, ${turned} turned off its axes (built as ${turned === 1 ? 'a hull' : 'hulls'})` : ''}`;
}
/** A box in words for the hint (its number from 1, its sides on the stage and its turn). */
export function boxWords(box, k, edit) {
  const b = onStage(box, edit), f = v => (Math.round(v * 10) / 10).toString();
  return `Box ${k + 1}: ${b.size.map(f).join(' × ')}${b.turn ? `, turned ${f(turnWithin(b.turn))}°` : ''}`;
}
/** The edit's collision with its boxes `boxes`, mode own. */
export const withBoxes = (edit, boxes) => ({ ...edit, collision: { ...edit.collision, mode: 'own', boxes: boxes.map(tidyBox) } });
