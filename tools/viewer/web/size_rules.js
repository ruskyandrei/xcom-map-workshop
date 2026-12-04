// The Size tool's rules (the size tool plan, stage Z2), with no three.js and no page state: a face drag's new length in
// the Snap setting's steps (draggedLength), a typed length (typedLength), the least size a drag stops at (LEAST_SIZE),
// an axis too thin to size (FLAT), whether pieces turned in a frame can be sized along its axes without shear and by
// what on their own axes (ownFactors), and a dimension and a factor in words (lengthText, factorText). size_tool.js
// does the drags, the handles and the panel with these; a piece's size is gizmo.js's `sizeBy`.
import { stepped } from './snap_steps.js';

/** The least length a drag or a typed size leaves along an axis, in units: a size never passes through zero (mirroring
 *  is the Mirror command's). */
export const LEAST_SIZE = 1;
/** A piece thinner than this along an axis (a flat mesh) has no size there to drag or type. */
export const FLAT = 0.5;

/** A face dragged out by `delta` units (in by a negative one) from a length `length`: the new length, the move in
 *  steps of `step` (0: smoothly) counted from where the drag started, and never below LEAST_SIZE (at the nearest step
 *  that keeps it). */
export function draggedLength(length, delta, step = 0) {
  let moved = stepped(delta, step);
  if (length + moved < LEAST_SIZE) moved = step ? Math.ceil((LEAST_SIZE - length) / step) * step + 0 : LEAST_SIZE - length;
  return length + moved;
}

/** A length typed into the panel: as a typed place is taken (snap_steps.js typedStep), a change from `current` in steps
 *  of `step` (0: as typed); never below LEAST_SIZE. */
export function typedLength(typed, current, step = 0) {
  return Math.max(LEAST_SIZE, step ? current + stepped(typed - current, step) : typed);
}

/** The factors on a piece's own axes that size it by `factors` along a frame's three axes, where its own axes are
 *  `axes` (each a unit vector in the frame's coordinates, its x, y and z in order); null where that needs shear. Each of
 *  its own axes takes the factor of the frame's axes it lies along, which must agree: a piece square to the frame takes
 *  any factors, one turned about an axis takes equal factors across that turn, and a factor alike on all three takes any
 *  piece. */
export function ownFactors(axes, factors, tolerance = 1e-6) {
  const out = [];
  for (const a of axes) {
    const along = [0, 1, 2].filter(j => Math.abs(a[j]) > tolerance);
    const f = factors[along[0]];
    if (along.some(j => Math.abs(factors[j] - f) > 1e-9)) return null;
    out.push(f);
  }
  return out;
}

/** A dimension as the panel shows it: units to 1/100, whole where it is whole. */
export const lengthText = v => String(Math.round(v * 100) / 100);
/** A size's factor as the panel shows it (its sign aside: a mirror is the Mirror command's): "×1.000". */
export const factorText = k => `×${Math.abs(k).toFixed(3)}`;
