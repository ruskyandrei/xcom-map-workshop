// Props built already broken (the broken props plan, S21, D4): the pure rules of the Damage section on a destructible
// prop. A prop's looks come from the export (52: `destruction.states`, tools/viewer/prop_looks.py), each state's look a
// mesh, materials, gone (the piece taken away) or none (a car's damaged state burns: a behaviour, not a look).
// - offered(source): the states Break steps through, in order: those whose look the Build makes and the view draws
//   (a mesh it has, or materials). A state whose look is gone is never offered: Delete does that (goneStates says so).
// - nextState(now, states): the state Break gives after `now` (null: whole), undefined at the last.
// - assemblyState(states): a car's or van's state from its members' own (the highest), which every member takes by its
//   own events (the compiler's state_edits.py does the same).
// - memberLook(source, state): how a piece is drawn in `state`: whole (no such look), the state's look, or gone (its
//   look is gone, or a car's glass once the car is destroyed: the Build takes it out).
// - the Damage row: stateWords (the note beside Repair), stateHint (when it disappears), propControls (buttons and help).
// Nothing here knows three.js or the page: made_breaking.js wires it, scene_pieces.js draws a look.
import { PROP_STATES } from './project.js';

export { PROP_STATES };
const BUILT = new Set(['mesh', 'material']);
const GLASS_CLASSES = new Set(['XComFracLevelActor', 'XComDecoFracLevelActor']);
const VEHICLES = new Set(['car', 'van']);

export const propLooks = source => (source && !source.cover && !source.added?.generated ? source.destruction?.states ?? null : null);

/** The states Break steps a piece through, in order (none for a piece with no look the Build makes). */
export function offered(source) {
  const states = propLooks(source);
  if (!states) return [];
  return PROP_STATES.filter(s => BUILT.has(states[s]?.look) && (states[s].look !== 'mesh' || Boolean(states[s].mesh)));
}

/** The states whose look is gone (the piece taken away), in order. */
export const goneStates = source => PROP_STATES.filter(s => propLooks(source)?.[s]?.look === 'gone');

/** The state Break gives after `now` (null: whole) among `states` (offered's), or undefined when there is none. */
export function nextState(now, states) {
  const at = now ? PROP_STATES.indexOf(now) : -1;
  return states.find(s => PROP_STATES.indexOf(s) > at);
}

/** A car's or van's state from its members' own states (null where none has one): the highest. */
export function assemblyState(states) {
  return [...PROP_STATES].reverse().find(s => states.includes(s)) ?? null;
}

/** Whether a piece's assembly takes one state on every member (a car or a van; the plan's decision 6). */
export const sharesState = assembly => VEHICLES.has(assembly?.family);

/** How a piece is drawn in `state` (null: whole): { draw: 'whole' } where it has no look then, { draw: 'look', look }
 * (its mesh or materials), { draw: 'gone' } where its look is gone; `glassGoes`, a car's or van's glass once the vehicle
 * is destroyed, which the Build takes out. */
export function memberLook(source, state, glassGoes = false) {
  if (!state) return { draw: 'whole' };
  if (glassGoes && state === 'destroyed' && GLASS_CLASSES.has(source?.actorClass)) return { draw: 'gone' };
  const look = propLooks(source)?.[state];
  if (look?.look === 'gone') return { draw: 'gone' };
  if (BUILT.has(look?.look) && (look.look !== 'mesh' || look.mesh)) return { draw: 'look', look };
  return { draw: 'whole' };
}

/** The note beside Repair for a prop built broken. */
export const stateWords = state => (state ? `Starts ${state}` : '');

/** What happens in battle, shared by the Destructible tooltip and the Damage section. */
export function stateHint(source) {
  const gone = goneStates(source);
  return gone.length ? `This piece disappears when ${gone.join(' or ')}.` : '';
}

/** The selected prop's Damage row. A prop that only disappears needs an explanation even with both buttons off. */
export function propControls(source, state, assembly) {
  const states = offered(source), next = nextState(state, states), gone = stateHint(source);
  if (!states.length && !gone) return null;
  const remove = sharesState(assembly)
    ? 'To remove just this part, turn off Linked pieces, select it alone and press Delete.'
    : 'Select it alone and press Delete to leave it out.';
  const hint = gone ? `${gone} ${remove}` : '';
  if (!states.length) {
    const body = assembly?.family === 'van' ? 'cab' : 'body';
    return { canBreak: false, canRepair: false, note: hint, break: `${gone} There is no broken version to place.`,
      repair: 'Repair reverses Break. Use Ctrl+Z to undo a deletion.',
      how: sharesState(assembly) ? `To wreck the whole ${assembly.family}, select the ${body} with Linked pieces on and press Break (B).`
        : 'Break needs a damaged or destroyed version of the piece. Delete removes everything selected. Ctrl+Z undoes it.' };
  }
  const how = 'Break sets the starting appearance and collision without playing sounds or triggering a blast. '
    + 'A damaged piece can still take damage. A destroyed piece will never burn or explode.';
  return { canBreak: Boolean(next), canRepair: Boolean(state), note: stateWords(state),
    break: next ? `This piece will start the battle ${next} (B). Each selected prop advances to its next available state. Ctrl+Z undoes the change.`
      : hint || 'This is the last available state. Use Repair to start whole again.',
    repair: state ? 'Restore the selected props to their original condition. Ctrl+Z undoes the change.' : 'This piece is already whole.',
    how: hint ? `${how} ${hint}` : how };
}
