// A copied piece's record (review finding 6): one conversion between a piece as the page holds it and the record a
// project, a prefab and the clipboard keep of it, so a piece is the same piece after a copy and paste, a project saved
// and opened, a prefab saved from a selection, the prefab builder's document and a prefab placed (stamped).
//
// The whole record (refactor stage P2): this module is the one writer and the one reader of an added thing's record,
// whatever it is: a copy of a piece (of this map or another, a made wall, floor or ground piece, a broken copy), a
// cover block, an invisible ladder, a light (a copy of a map's light, or the editor's own recipe light), an effect, a sound or a lens flare.
// - recordOf(unit, path): what the page knows of one added thing (a unit, gathered from its roots or a clip's entry)
//   as its record, in the fields and the order a project, a prefab and the builder's document have always written.
// - optionsOf(record, form, state): a record as what makes its root again (addedObject's options for a piece or a cover
//   block; for a light and an effect, what addedLight and addedEffect are given, which the page completes with the
//   template it finds).
//
// A piece's state is what it is beyond its names and place: { tinted, flags, generated, blasts, breaksFurther }.
// - tinted: a copy of a spawned preview piece keeps its tint.
// - flags: its piece flags (piece_flags.js).
// - durability: custom HP or 'indestructible'. Omitted to keep the donor's behaviour.
// - generated: a piece made from numbers (a drawn wall, floor or roof, or ground shape: custom geometry plan); a made
//   piece's own blasts are inside it (generated.blasts, generated.breaksFurther).
// - surfacePaint: editable strokes local to this placement. The donor and copies own no part of them.
// - blasts, breaksFurther: a copy of one of the map's fracturing pieces, broken (custom geometry editing plan, E6).
// - hidesWithFloor: listed with its building's floor though it collides with nothing (F-148); a key of the state only
//   when set, so the state of a piece without it reads as it always has.
// - state: a prop built already broken, 'damaged' or 'destroyed' (the broken props plan, S21; a root's propState); a key
//   of the state only when set, as hidesWithFloor, and never on a piece made from numbers but a placed model built
//   broken ('destroyed' alone: its asset's wreck, or nothing, stage B3).
// - sizeBy: a piece sized or mirrored (the size tool plan; schema 14): [x, y, z] over its actor's own scale in its own
//   axes, a negative axis mirroring (a root's userData.sizeBy, gizmo.js); a key of the state only where it is not 1 on
//   each axis (project.js sizeOrNull), and never on a piece made from numbers.
// A piece as the page holds it (its source: the export's record of a map's piece, or an added piece's) and the original
// it stands for, plain exports at the top: whether it is a streamed piece (isStream), the original it is or was
// copied from (fromOf) and a map's own piece's key in a project (sourceKey: its overrides').
//
// Nothing here knows three.js or the page: the page's modules (clipboard.js, document_state.js, prefab_place.js,
// made_looks_wiring.js) read a state from a root (stateOfRoot), write it into a record (recordFields, through
// recordOf) and make a piece of a record's (stateOf, through optionsOf).
import { keptValues } from './effects_rules.js';
import { PROP_STATES, sizeOrNull, targetKey } from './project.js';

// Pieces of the packages a mission streams into the map (LWR's patches, mission objects): shown for reference, never
// edited (a project edits the map's own pieces; the Build makes nothing of theirs).
export const isStream = o => o?.layer === 'stream';
// The original a piece is, or was copied from: package, level and actor (a project's key for it).
export const fromOf = o => (o.added ? o.added.from : { package: o.sourcePackage, level: o.layer, actor: o.actor });
// A map's own piece's key in a project (an override's target): its package, level and actor.
export const sourceKey = o => targetKey({ package: o.sourcePackage, level: o.layer, actor: o.actor });

/** The fields of a copied piece's record (a project's added record, a prefab's piece) this editor reads and writes;
 * any other is a newer editor's, carried as the file has it (the builder's document, prefabs.py `carried`). */
export const PIECE_FIELDS = new Set(['actor', 'from', 'components', 'location', 'rotation', 'prefab', 'partner', 'tinted',
  'recipe', 'template', 'light', 'cover', 'ladder', 'id', 'flags', 'kind', 'effect', 'sound', 'generated', 'blasts', 'breaksFurther',
  'hidesWithFloor', 'state', 'sizeBy', 'durability', 'surfacePaint']);
/** The kinds of piece made from numbers (one piece each). */
export const MADE_KINDS = new Set(['fracWall', 'fracSlab', 'ground', 'shell', 'model']);

export const cloneBlasts = blasts => blasts.map(b => ({ at: [...b.at], radius: b.radius }));
const objectOrNull = v => (v && typeof v === 'object' && !Array.isArray(v) ? v : null);

/** A piece's state, every key given and none shared with what it was made from. A made piece's blasts are its
 * generated's, so `blasts` and `breaksFurther` stay off it; breaksFurther goes with blasts only. */
/** Whether a made floor's or roof's request `g` breaks in battle (the holding floors plan, C1): its breaksInBattle,
 * or an older request's breaksFurther with its blasts (D5); breaksFurther alone the compiler drops
 * (made_edits.py battle_breaks), so that slab holds. */
export const slabBreaks = (g, durability = null) => durability != null ? durability !== 'indestructible'
  : g?.breaksInBattle === true || (g?.breaksFurther === true && Boolean(g?.blasts?.length));

export function pieceState({ tinted = false, flags = null, generated = null, blasts = null, breaksFurther = false,
                             hidesWithFloor = false, state = null, sizeBy = null, durability = null, surfacePaint = null } = {}) {
  const made = objectOrNull(generated), broken = !made && Array.isArray(blasts) && blasts.length > 0, size = made ? null : sizeOrNull(sizeBy);
  return { tinted: tinted === true, flags: objectOrNull(flags) ? { ...flags } : null, generated: made ? structuredClone(made) : null,
           ...(surfacePaint ? { surfacePaint: structuredClone(surfacePaint) } : {}),
           blasts: broken ? cloneBlasts(blasts) : null, breaksFurther: broken && breaksFurther === true,
           ...(hidesWithFloor === true ? { hidesWithFloor: true } : {}),
           ...(durability != null ? { durability } : {}),
           // (a placed model built broken, stage B3: destroyed alone; a made piece of numbers has no state)
           ...((!made && PROP_STATES.includes(state)) || (made?.kind === 'model' && state === 'destroyed') ? { state } : {}),
           ...(size ? { sizeBy: size } : {}) };
}

/** The state of a piece the page draws, from its root's userData ({ source, flags, blasts, breaksFurther,
 * hidesWithFloor, propState, sizeBy }): a map's own piece is tinted where it is a spawned preview piece, a copy where it
 * was made tinted. Where userData has no size of its own (a source as the Add panel holds it), its source's. */
// This intermediate borrows the root's arrays. Only pieceState and recordFields consume it, each making one copy.
const rootValues = ({ source, flags = null, blasts = null, breaksFurther = false, hidesWithFloor = false, propState = null,
                      sizeBy = source?.sizeBy ?? null, durability = null }) => ({
  tinted: Boolean(source?.added?.tinted || source?.provenance?.type === 'spawn'), flags,
  generated: source?.added?.generated ?? null, surfacePaint: source?.added?.surfacePaint,
  blasts, breaksFurther, hidesWithFloor, state: propState, sizeBy, durability });
export const stateOfRoot = data => pieceState(rootValues(data));

/** A record's state: what a piece made from it holds (addedObject's options). A field it lacks gives the piece none. */
export const stateOf = record => pieceState({ tinted: record?.tinted === true, flags: record?.flags ?? null,
  generated: record?.generated ?? null, blasts: record?.blasts ?? null, breaksFurther: record?.breaksFurther === true,
  hidesWithFloor: record?.hidesWithFloor === true, state: record?.state ?? null, sizeBy: record?.sizeBy ?? null,
  durability: record?.durability ?? null, surfacePaint: record?.surfacePaint });

/** A state as a record's fields: only those it has, in one spelling (and in the order a project has always written
 * them, so a state keyed before reads the same). */
export function recordFields(state) {
  const s = pieceState(state ?? {});
  return { ...(s.tinted ? { tinted: true } : {}), ...(s.generated ? { generated: s.generated } : {}), ...(s.flags ? { flags: s.flags } : {}),
           ...(s.surfacePaint ? { surfacePaint: s.surfacePaint } : {}),
           ...(s.blasts ? { blasts: s.blasts } : {}), ...(s.breaksFurther ? { breaksFurther: true } : {}),
           ...(s.hidesWithFloor ? { hidesWithFloor: true } : {}), ...(s.state ? { state: s.state } : {}),
           ...(s.durability != null ? { durability: s.durability } : {}),
           ...(s.sizeBy ? { sizeBy: s.sizeBy } : {}) };
}

/** An added thing's record from what the page knows of it (a unit), in the one shape a project, a prefab and the
 * builder's document keep. The unit's `form` says what it is:
 * - 'piece' (the default): a copy of a piece { id, actor, from, components (each of its components once, in any
 *   order: the record lists them sorted), location, rotation, prefab, partner (its link tag and its partner's name;
 *   none: null), state (pieceState's) or rootData (a live root's userData), recipe (the library's { key, name }, or none) };
 * - 'cover': a cover block { id, actor, template (its recipe, { kind, version }), cover, location, rotation };
 * - 'ladder': an invisible ladder { id, actor, template (its recipe, { kind, version }), ladder ({ type, height }),
 *   location, rotation };
 * - 'light': a recipe light { id, actor, template, light (every value), location, rotation }, or a copy of a map's
 *   light { id, actor, from, component, location, rotation, light (only the values changed from its original's) };
 * - 'effect': an effect, a sound or a lens flare { id, actor, kind, from, location, rotation, values (as saved:
 *   effects_rules.js savedValues; none: null) }.
 * `id` (the project's entity id) is written only when the unit has one: a prefab's records have none. `path` is the
 * writer's: 'project' (a project, and the builder's document) or 'prefab' (a prefab saved from a selection), which has
 * always put a recipe light's values before its pose. The writer copies the state, `cover`, `ladder` and components.
 * The unit's other values go into the record as they are. */
export function recordOf(unit, path = 'project') {
  const { form = 'piece', actor, location, rotation } = unit, id = 'id' in unit ? { id: unit.id } : {};
  if (form === 'cover') return { ...id, actor, template: unit.template, cover: { ...unit.cover }, location, rotation };
  if (form === 'ladder') return { ...id, actor, template: unit.template, ladder: { ...unit.ladder }, location, rotation };
  if (form === 'effect') return { ...id, actor, kind: unit.kind, from: unit.from, location, rotation, ...(unit.values ? { [unit.kind]: unit.values } : {}) };
  if (form === 'light') {
    if (unit.template) return path === 'prefab' ? { ...id, actor, template: unit.template, light: unit.light, location, rotation }
      : { ...id, actor, template: unit.template, location, rotation, light: unit.light };
    return { ...id, actor, from: unit.from, components: [unit.component], location, rotation,
             ...(unit.light && Object.keys(unit.light).length ? { light: unit.light } : {}) };
  }
  return { ...id, actor, from: unit.from, components: [...unit.components].sort(), location, rotation, prefab: unit.prefab ?? null,
           partner: unit.partner ?? null, ...recordFields(unit.rootData ? rootValues(unit.rootData) : unit.state),
           ...(unit.recipe ? { recipe: unit.recipe } : {}) };
}

/** A record as what makes its root again, by its `form` (recordOf's; the page tells a copy of a map's light from a copy
 * of a piece by the light it names):
 * - 'piece': addedObject's options { actor, entity (the record's id), prefab, partner, location, rotation, and the
 *   piece's state: `state` when given (a paste's clip entry carries its own), else the record's (stateOf) };
 * - 'cover' and 'ladder': addedObject's options for a cover block or an invisible ladder, which takes no link, tint,
 *   flags or blasts from its record;
 * - 'light': what addedLight is made from { actor, entity, location, rotation, recipe (a recipe light's template, else
 *   none), light (its values as saved), from, component (the map light's it copies) }: the page finds its source;
 * - 'effect': what addedEffect is given { actor, entity, kind, from, location, rotation, values (as the page keeps them:
 *   effects_rules.js keptValues) }.
 * The record's own arrays and objects are handed on as they are (a state is the copy stateOf makes). */
export function optionsOf(record, form = 'piece', state = null) {
  const { actor, id: entity, location, rotation } = record;
  if (form === 'cover' || form === 'ladder') return { actor, entity, prefab: null, partner: null, location, rotation, tinted: false };
  if (form === 'light') return { actor, entity, location, rotation, recipe: record.template, light: record.light, from: record.from,
                                 component: record.components?.[0] };
  if (form === 'effect') return { actor, entity, kind: record.kind, from: record.from, location, rotation, values: keptValues(record[record.kind]) };
  return { actor, entity, prefab: record.prefab ?? null, partner: record.partner ?? null, location, rotation, ...(state ?? stateOf(record)) };
}
