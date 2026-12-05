// Invisible ladders on the page (the invisible ladder plan, stage L3): a climb with no ladder to see, made by the Build
// from a recipe as a cover block is. tools/editor/ladder_edits.py checks its record and tools/bake/hidden_ladders.py
// makes it: a hidden ladder actor with its collision off, climbed between a floor at its foot and one at its top. Its
// record is an added piece's: `template` { kind: 'ladder', version }, `ladder` { type, height }, its `location` (the
// point on its foot floor the climb's ends are counted from) and its `rotation` (its yaw: the way the soldier faces
// while climbing, toward the top). Here, with no three.js and no page state:
// - the record: its kinds and limits (LADDER_*), a new one (ladderStart), whether a record is one (validLadder), where
//   one placed from the Add panel stands in its tile (tileMiddle);
// - its height moved by its top handle or typed, in the snap setting's steps (resizedHeight, typedHeight);
// - its ends against the floors (pathEnds: ladders.js ladderEnds at the height the game reads, pathHeight) and the
//   storeys it climbs (climbStoreys); its loops are the Build's (the parapet at its top among what they count);
// - its words (ladderName, storeyWords, heightWords, heightHint, ladderGameWords);
// - its marker in its own frame (markerBox, markerLines), which cover_wiring.js draws.
import { LEVEL, TILE } from './constants.js';
import { plural } from './dom_words.js';
import { ladderEnds, pathHeight } from './ladders.js';
import { stepped, stepsOf, stepWords } from './snap_steps.js';

export const LADDER_KIND = 'ladder';
/** The recipe versions the compiler makes (ladder_edits.py LADDER_RECIPES), the one a new ladder is saved with last. */
export const LADDER_VERSIONS = Object.freeze([1]);
export const LADDER_VERSION = LADDER_VERSIONS.at(-1);
/** The climb's animations (ladder_edits.py LADDER_TYPES: XComLadder's eType), with their names on the panel's buttons
 *  and in a sentence. */
export const LADDER_TYPES = Object.freeze(['ladder', 'pipe', 'lift']);
export const TYPE_NAMES = Object.freeze({ ladder: 'Ladder', pipe: 'Drain pipe', lift: 'Alien lift' });
const TYPE_WORDS = { ladder: 'ladder', pipe: 'drain pipe', lift: 'alien lift' };
/** The least height the handle and the field offer (one storey: under it the compiler warns, ladder-short) and the
 *  most a record holds (ladder_edits.py LADDER_MAX). */
export const LADDER_LEAST = LEVEL, LADDER_MAX = 32 * LEVEL;

/** What the Add panel places: a ladder three storeys tall. */
export const ladderStart = () => ({ type: 'ladder', height: 3 * LEVEL });
/** Whether `l` is a ladder record the compiler takes: { type, height }, a known type and a height over 0 and up to
 *  LADDER_MAX, and nothing else. */
export const validLadder = l => Boolean(l) && typeof l === 'object' && !Array.isArray(l) && Object.keys(l).length === 2
  && LADDER_TYPES.includes(l.type) && typeof l.height === 'number' && Number.isFinite(l.height) && l.height > 0 && l.height <= LADDER_MAX;
/** A height as a record keeps it: to a thousandth of a unit, as the compiler tidies it. */
const tidy = v => Number(v.toFixed(3)) + 0;
/** The middle of the tile under the point [x, y] (game units), the tiles counted from the grid's corner `corner`
 *  ([x, y]): where a ladder placed from the Add panel stands, as the game's own stand at their foot tile's middle. */
export const tileMiddle = ([x, y], corner) => [0, 1].map(k => corner[k] + TILE * (Math.floor(([x, y][k] - corner[k]) / TILE) + 0.5));

/** The height after its top handle moved `delta` units up (down: below 0) from `height`, the move in the snap setting's
 *  steps up (`snap`: 'off', 'fine' or 'tile'; snap_steps.js), counted from where the drag started so a height off the
 *  steps keeps its offset: { height, held }. Never under LADDER_LEAST nor over LADDER_MAX: the nearest step that stays
 *  inside (`held`: 'least' or 'most' where the move stopped there, else null). */
export function resizedHeight(height, delta, snap) {
  const step = stepsOf(snap).up;
  let moved = stepped(delta, step), held = null;
  if (height + moved < LADDER_LEAST - 1e-9) {
    moved = step ? Math.ceil((LADDER_LEAST - height) / step - 1e-9) * step : LADDER_LEAST - height;
    held = 'least';
  }
  if (height + moved > LADDER_MAX + 1e-9) {
    moved = step ? Math.floor((LADDER_MAX - height) / step + 1e-9) * step : LADDER_MAX - height;
    held = 'most';
  }
  return { height: tidy(height + moved), held };
}
/** A height typed into the panel: as a typed place is taken (snap_steps.js typedStep), a change from `current` in the
 *  snap setting's steps up, kept inside as a drag keeps it (resizedHeight), so typing and dragging leave the same
 *  heights. */
export const typedHeight = (typed, current, snap) => resizedHeight(current, typed - current, snap);

/** Its ends at `location` turned `rotation` against `floors` (a Set of 'x,y,z' tiles with floor), counted from the grid's
 *  corner `origin`: ladders.js ladderEnds at the height the game reads (its record's + PATH_OVER), as the compiler
 *  counts them (floor_edits.py ladder_ends). */
export const pathEnds = (location, rotation, height, origin, floors) => ladderEnds(location, rotation, pathHeight(height), origin, floors);
/** The storeys it climbs: from its foot tile to its linked top tile, or null where it doesn't climb (the climb the
 *  Build counts its loops by). */
export const climbStoreys = ends => (ends?.climbs ? ends.linkedTop[2] - ends.footTile[2] : null);

const round2 = v => Math.round(v * 100) / 100;
/** A height in storeys: "3 storeys", "1 storey", "3.13 storeys". */
export const storeyWords = height => { const n = round2(height / LEVEL); return `${n} storey${n === 1 ? '' : 's'}`; };
/** A height in words: "192 units (3 storeys)". */
export const heightWords = height => `${round2(height)} units (${storeyWords(height)})`;
/** The name its mesh record has (the piece panel's lists, a hint): "Invisible ladder, 3 storeys". */
export const ladderName = l => `Invisible ladder, ${storeyWords(l.height)}`;
/** The hint while its top handle is held: its height and storeys, how it steps, and where it stopped. */
export function heightHint(height, held, snap) {
  const stop = held === 'least' ? ': one storey (64) is the least it climbs'
    : held === 'most' ? `: ${LADDER_MAX} units is the most it climbs` : '';
  return `Height: ${heightWords(height)}, ${stepWords(snap, { up: true })} as the snap setting${stop}`;
}
/** What the game does with it, in one sentence (the panel's In the game): its climb from foot to top in storeys, or why
 *  there is none. `ends`: pathEnds' answer with selection.js's `newFloor` (an end has floor only by a piece of this
 *  project), or null where the floors aren't known (the prefab builder). */
export function ladderGameWords(l, ends) {
  const how = l.type === 'lift' ? 'Soldiers ride the alien lift\'s beam' : l.type === 'pipe' ? 'Soldiers climb it as a drain pipe'
    : 'Soldiers climb';
  if (!ends) return `${how} where there is a floor at its foot and at its top.`;
  if (!ends.climbs) return `No climb: there is no floor at ${ends.why.map(w => `its ${w}`).join(' or ')}.`;
  const n = climbStoreys(ends);
  if (n < 1) return 'Its top is on the level of its foot: soldiers climb it in place of walking that step.';
  return `${how} from its foot to the floor at its top here, ${plural(n, 'storey')}${ends.newFloor ? ', by a floor this project adds' : ''}.`;
}
/** Its kind in words, for the panel's line under its name: "ladder", "drain pipe", "alien lift". */
export const typeWords = type => TYPE_WORDS[type] ?? type;

// ---- its marker (the mock sheet's design B): a thin column over the box the Build makes (hidden_ladders.py BOX: x 16
// to 48 ahead of its place, y -16 to 16), a spine up its middle, a chevron pointing up under each storey's line (two,
// crossed, so it reads from any side), a bar at its top and an arrow at its foot along its facing, toward the top tile.
const SPINE = 32, HALF = 16, CHEVRON = 14;
/** Its box in its own frame, game axes: [lo, hi], the foot's arrow inside it. */
export const markerBox = l => [[-16, -HALF, 0], [48, HALF, l.height]];
/** Its lines in its own frame, game axes: [[x, y, z], [x, y, z]] each. */
export function markerLines(l) {
  const h = l.height, out = [[[SPINE, 0, 0], [SPINE, 0, h]], [[SPINE, -12, h], [SPINE, 12, h]], [[SPINE - 10, 0, h], [SPINE + 10, 0, h]]];
  for (let z = LEVEL - HALF; z <= h - HALF + 1e-9; z += LEVEL) {
    out.push([[SPINE, -CHEVRON, z - CHEVRON], [SPINE, 0, z]], [[SPINE, 0, z], [SPINE, CHEVRON, z - CHEVRON]],
             [[SPINE - CHEVRON, 0, z - CHEVRON], [SPINE, 0, z]], [[SPINE, 0, z], [SPINE + CHEVRON, 0, z - CHEVRON]]);
  }
  out.push([[-16, 0, 2], [40, 0, 2]], [[40, 0, 2], [26, -10, 2]], [[40, 0, 2], [26, 10, 2]]);
  return out;
}
