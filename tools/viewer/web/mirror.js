// The Mirror command (the size tool plan, stage M): what is picked reflected across the plane through the gizmo's
// pivot square to one of the gizmo's axes as shown (the world's, or the active piece's own), as one undo step labelled
// Mirror; with Shift, a mirrored copy, the original staying (the clipboard's records, mirrored before they are placed).
// Each kind in its own way (mirror_rules.js has the rules):
// - a piece with a left and a right: its pose and one axis of its size (gizmo.js `sizeBy`), so it is drawn and built
//   mirrored as the game's own mirrored pieces are;
// - a door, a ladder or a physics asset: its place and facing only (a door keeps its hinge side; a ladder turns to face
//   the mirrored wall); an invisible ladder alike, its height kept (it is never sized);
// - a light, an effect or a sound: its place and its direction;
// - a cover block: the box at the mirrored place;
// - a piece made from numbers (a wall, floor, roof, ground shape or rock): in its numbers (made_mirror.js), at scale 1,
//   where those can't hold that mirror (a wall upside down) left as it is, the hint saying why;
// - a building's floor box: the box at the mirrored place, the plane then one of the world's planes through the tile
//   line or tile middle nearest the pivot (mirror_rules.js tilePlane), so it stays a box on the grid; across X or Y
//   only, in place and in a copy (a selection with a box is left as it is by Mirror Z, the hint saying why).
// The things the game keeps per tile, picked in their own views (a spawn point, a mission object, a landing zone, a
// diagonal cover mark), are mirrored by their areas' own `mirror` (perTile), across such a plane too.
//
// createMirror takes what it needs of app.js as one argument object, when app.js makes it. It keeps no state.
import * as THREE from 'three';
import { TILE } from './constants.js';
import { coverBox } from './cover.js';
import { placedPose, sizedMatrix, unsizedActor } from './gizmo.js';
import { AXES, mirroredBox, mirroredSize, nearestAxis, reflection, tilePlane } from './mirror_rules.js';
import { MADE_KINDS } from './piece_records.js';
import { mirroredMade } from './made_mirror.js';
import { transformedPaint } from './surface_paint.js';
import { plural } from './dom_words.js';

// The game's axes on the viewer's (x, y up, z): game x, y, z are the viewer's x, z, y.
const VIEW = [0, 2, 1];
const BASIS = new THREE.Matrix4().set(1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1);
const toGame = v => [v.x, v.z, v.y];
// The actor classes mirrored by place and facing only (the game never mirrors them: the plan's section 8).
const PLACE_ONLY = new Set(['XComInteractiveLevelActor', 'XComLadder', 'KAsset']);
// The hint when Mirror Z meets a building's floor boxes (review finding 9).
const BOXES_UPRIGHT = 'Not mirrored: a building\'s floor boxes are mirrored across X or Y only, so each storey stays above the one under it';

/** What kind of thing a source is, for the Mirror command. */
export function mirrorKind(o) {
  if (o.isVolume) return 'box';
  if (o.isLight) return 'light';
  if (o.isEffect) return 'effect';
  if (o.cover) return 'cover';
  if (o.ladder) return 'ladder';
  if (MADE_KINDS.has(o.added?.generated?.kind)) return 'made';
  return PLACE_ONLY.has(o.actorClass) ? 'placed' : 'piece';
}

export function createMirror({ gizmo, gridOrigin, coverRecipe, wallState, applyWall, seedPointsOf, snapshot,
                               pasteSnapshot, flashHint, perTile = () => null }) {
  // The flip of a thing's own axis `i` (game) as a viewer-space matrix in its own frame.
  const flipOf = i => { const s = [1, 1, 1]; s[VIEW[i]] = -1; return new THREE.Matrix4().makeScale(...s); };
  // A box's matrix (a unit cube to the box, game [x0, y0, z0, x1, y1, z1]), as a floor box's root has it.
  const boxMatrix = b => new THREE.Matrix4().makeScale(b[3] - b[0], b[5] - b[2], b[4] - b[1])
    .setPosition((b[0] + b[3]) / 2, (b[2] + b[5]) / 2, (b[1] + b[4]) / 2);
  // The game box a unit-cube matrix covers.
  const matrixBox = m => {
    const b = new THREE.Box3(new THREE.Vector3(-0.5, -0.5, -0.5), new THREE.Vector3(0.5, 0.5, 0.5)).applyMatrix4(m);
    return [b.min.x, b.min.z, b.min.y, b.max.x, b.max.z, b.max.y];
  };

  // The plane: its normal (game), a point on it (game), and with a box in the selection the world's axis and where.
  function planeOf(axis, boxed) {
    const frame = gizmo.pivotFrame();
    if (!frame) return null;
    const pivot = toGame(frame.position), origin = gridOrigin();
    if (boxed || gizmo.space !== 'local') {
      // (a box is mirrored across X or Y only: mirror() refuses Z first)
      const at = boxed && origin ? tilePlane(pivot[axis], origin[axis], TILE) : pivot[axis];
      const normal = [0, 0, 0], point = [...pivot];
      normal[axis] = 1; point[axis] = at;
      return { normal, point, world: axis, at };
    }
    const v = new THREE.Vector3(...[0, 1, 2].map(k => (k === VIEW[axis] ? 1 : 0))).applyQuaternion(frame.quaternion);
    return { normal: toGame(v), point: pivot, world: null, at: null };
  }
  // The reflection as a viewer-space matrix.
  function viewReflection(plane) {
    const rows = reflection(plane.normal, plane.point);
    return BASIS.clone().multiply(new THREE.Matrix4().set(...rows.flat())).multiply(BASIS);
  }

  // One thing mirrored: { matrix, sizeBy, generated } for its source drawn at `matrix` at size `sizeBy`, or { refused }.
  function mirrorPlace(source, matrix, sizeBy, generated, F, plane) {
    const kind = mirrorKind(source);
    if (kind === 'box') {
      if (plane.world === null) return { refused: 'a floor box is mirrored across the world\'s axes only' };
      return { matrix: boxMatrix(mirroredBox(matrixBox(matrix), plane.world, plane.at)) };
    }
    const actor = unsizedActor(source, matrix, sizeBy);
    const axes = [0, 1, 2].map(i => toGame(new THREE.Vector3().setFromMatrixColumn(actor, VIEW[i])));
    // (a light's or effect's forward axis keeps pointing the mirrored way: its own Y or Z is flipped; so does a ladder's,
    // which stands ahead of its pivot against the wall it climbs, so that mirrored it faces the mirrored wall)
    const i = nearestAxis(axes, plane.normal, kind === 'light' || kind === 'effect' || kind === 'ladder' || source.actorClass === 'XComLadder' ? [1, 2] : [0, 1, 2]);
    const turned = F.clone().multiply(actor).multiply(flipOf(i));
    if (kind === 'piece') return { matrix: sizedMatrix(source, turned, mirroredSize(sizeBy, i)), sizeBy: mirroredSize(sizeBy, i), axis: i };
    if (kind === 'placed' || kind === 'light' || kind === 'effect') return { matrix: sizedMatrix(source, turned, sizeBy), sizeBy, axis: i, placed: kind === 'placed' };
    if (kind === 'ladder') return { matrix: sizedMatrix(source, turned, null), sizeBy: null, axis: i, placed: true };
    // a box from its corner, or numbers that hold the mirror image at another pivot: moved by `shift` on its own axes
    let shift = [0, 0, 0], numbers = generated, half = false;
    if (kind === 'cover') {
      const [[x0, y0, z0], [x1, y1, z1]] = coverBox(source.cover, coverRecipe());
      shift[i] = -([x0 + x1, y0 + y1, z0 + z1][i]);
    } else {
      // (made_mirror.js: its numbers mirrored on its own axis, moved by `shift` and, where only that holds the mirror
      // image exactly, turned a half turn about its own Z; a rock not yet moved by its corners takes its seed's points)
      const made = mirroredMade(generated, i, { halfTurn: true, seedPoints: seedPointsOf(generated) });
      if (made.refused) return { refused: made.refused };
      ({ generated: numbers, shift } = made);
      if (made.halfTurn) half = true;
    }
    const at = turned.multiply(new THREE.Matrix4().makeTranslation(shift[0], shift[2], shift[1]));
    if (half) at.multiply(new THREE.Matrix4().makeRotationY(Math.PI));
    return { matrix: sizedMatrix(source, at, null), generated: numbers, axis: i };
  }

  // A hint's words for what was mirrored and what was not.
  function said(count, plane, axis, placed, refused, copy) {
    const where = plane.world !== null ? `the world's ${AXES[axis]}${plane.at !== null ? ` at ${Math.round(plane.at * 100) / 100}` : ''}` : `its own ${AXES[axis]}`;
    const parts = [`${copy ? 'A mirrored copy of' : 'Mirrored'} ${plural(count, 'thing')} across ${where}`];
    if (placed) parts.push(`${plural(placed, 'door, ladder or physics piece')} moved to the mirrored place and facing, ${placed === 1 ? 'its' : 'their'} hinge side kept`);
    if (refused.length) parts.push(`${plural(refused.length, 'thing')} not mirrored: ${refused[0]}`);
    return parts.join(' · ');
  }

  /** Mirror what is picked across the gizmo's axis `axis` (0, 1, 2: X, Y, Z); `copy`: a mirrored copy instead. */
  async function mirror(axis, { copy = false } = {}) {
    const own = perTile(axis, copy);
    if (own) return own;
    const roots = gizmo.selection().filter(r => !r.userData.deleted);
    if (!roots.length) { flashHint('Pick something to mirror first'); return false; }
    const clip = copy ? snapshot(roots) : null;
    if (copy && !clip) { flashHint('Nothing of what is picked can be copied'); return false; }
    // (a building's floor boxes, its own or the map's a copy takes along, are mirrored across X or Y only, as their
    // panel's row offers: across Z a storey would land under the one it stands on, nothing of it mirrored)
    const boxed = roots.some(r => r.userData.source.isVolume) || Boolean(clip?.volumes?.length);
    if (boxed && axis > 1) { flashHint(BOXES_UPRIGHT); return false; }
    const plane = planeOf(axis, boxed);
    if (!plane) return false;
    const F = viewReflection(plane), refused = [];
    let placed = 0;
    if (copy) {
      const entries = [];
      for (const e of clip.entries) {
        // (a piece's state is what it holds now, its size too: none there is 1 on each axis, as a paste reads it, never
        // the size its source was made at; a light or effect has no state)
        const state = e.state ?? null, sizeBy = state ? state.sizeBy ?? null : e.source.sizeBy ?? null;
        const r = mirrorPlace(e.source, e.matrix, sizeBy, state?.generated ?? null, F, plane);
        if (r.refused) { refused.push(r.refused); continue; }
        if (r.placed) placed++;
        const next = state ? { ...state, ...(r.generated ? { generated: r.generated } : {}) } : state;
        if (state?.surfacePaint) next.surfacePaint = transformedPaint(state.surfacePaint, { axis: r.axis });
        if (next) { if (r.sizeBy) next.sizeBy = r.sizeBy; else delete next.sizeBy; }
        entries.push({ ...e, matrix: r.matrix, ...(next ? { state: next } : {}) });
      }
      const volumes = (clip.volumes ?? []).flatMap(v => {
        if (plane.world === null) { refused.push('a floor box is mirrored across the world\'s axes only'); return []; }
        return [{ ...v, matrix: boxMatrix(mirroredBox(matrixBox(v.matrix), plane.world, plane.at)) }];
      });
      if (!entries.length && !volumes.length) { flashHint(said(0, plane, axis, 0, refused, true)); return false; }
      const pasted = await pasteSnapshot({ ...clip, entries, volumes }, new THREE.Matrix4());
      if (pasted?.paintLimit) return false;
      flashHint(said(entries.length + volumes.length, plane, axis, placed, refused, true));
      return true;
    }
    const moved = [], matrices = [], sizes = [], made = [];
    for (const root of roots) {
      const o = root.userData.source, generated = o.added?.generated ?? null;
      const r = mirrorPlace(o, root.matrix, root.userData.sizeBy ?? null, generated, F, plane);
      if (r.refused) { refused.push(r.refused); continue; }
      if (r.placed) placed++;
      if (r.generated) {
        const pose = placedPose(o, r.matrix, null);
        const before = wallState(root), after = { generated: r.generated, location: pose.location, rotation: pose.rotation };
        if (before.surfacePaint) after.surfacePaint = transformedPaint(before.surfacePaint, { axis: r.axis });
        made.push({ root, before, after });
      } else { moved.push(root); matrices.push(r.matrix); sizes.push(r.sizeBy ?? null); }
    }
    const count = moved.length + made.length;
    if (!count) { flashHint(said(0, plane, axis, 0, refused, false)); return false; }
    const before = moved.map(r => r.matrix.clone()), sizesBefore = moved.map(r => r.userData.sizeBy ?? null);
    gizmo.record({ label: 'Mirror', size: count,
      redo: () => { gizmo.applyMatrices(moved, matrices, sizes); for (const m of made) applyWall(m.root, m.after); },
      undo: () => { gizmo.applyMatrices(moved, before, sizesBefore); for (const m of made) applyWall(m.root, m.before); } });
    flashHint(said(count, plane, axis, placed, refused, false));
    return true;
  }

  return { mirror, mirrorPlace };
}

