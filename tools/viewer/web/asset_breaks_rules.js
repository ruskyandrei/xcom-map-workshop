// The asset view's Breaking fold and Wreck view, pure (the asset library plan, 32.1 and 32.8; mock design 7A; stage B2;
// contracts 27h): what the edit's `breaks` becomes for each choice (what is left, a wreck, hit points, a preset, burns
// first, the baked shadow, the wreck's offset), the fold's line, the presets as the fold lists them (only those the
// server says are offered: tools/bake/break_presets.py OFFERED; no other is listed or named, but one the record already
// names, in its own row), a blast's warning and its rings, the
// tiles a ring reaches (on the stage or the map's grid), where the wreck stands against the model (tools/bake/model_wrecks.py, one rule for both: the
// shared cases tests/break_cases.json), what the break adds to a map's weight and the placements that use a model,
// through the wrecks they leave too (usesOf, on the same cases as the server's count of saved work). The record's own rules (which model
// may be a wreck, what a save refuses) are the server's (asset_breaks.py, asked through asset_break_page.py): none is
// kept here. The wiring is asset_breaking.js and asset_wreck_view.js; the node tests read this
// (tests/asset_breaks_rules_test.mjs).

export const TILE = 96;
export const MOST_HIT_POINTS = 2147483647;
export const SIZE_LOW = 0.01, SIZE_HIGH = 100;       // a wreck's size factor: the store's range (asset_refs.SCALE_LOW/HIGH)
export const LEFT = ['whole', 'nothing', 'wreck'];
export const LEFT_WORDS = { whole: 'Stays whole', nothing: 'Breaks, leaves nothing', wreck: 'Breaks, leaves a wreck' };
export const LEFT_TIPS = {
  whole: 'It stays whole in battle, as every model does until it is set to break: no hit points',
  nothing: 'Explosives and stray fire break it, and it is gone: its tiles are freed',
  wreck: 'Explosives and stray fire break it, and another model of your library stands in its place: Choose… picks it',
};
export const SHADOW_CHOICES = [['kept', 'Kept (as the game\'s props)'], ['none', 'None']];
export const SHADOW_TIPS = {
  kept: 'Its baked shadow is on the ground before it breaks and stays there after, as the game\'s own props\' do',
  none: 'It casts no baked shadow: none on the ground before it breaks or after. It is still lit itself',
};
export const HIT_POINTS_TIP = 'The hit points a placement starts with. Explosives and stray fire break a model (soldiers\' '
  + 'shots aim at units, not at it); a placement\'s Durability goes over them';

const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
const clone = b => (b ? structuredClone(b) : null);
const n = v => Number(v).toLocaleString('en-GB');

/** What is left of it: 'whole' (no breaks), 'nothing' or 'wreck'. */
export const leftOf = breaks => (!breaks ? 'whole' : breaks.wreck ? 'wreck' : 'nothing');

/** How many of the placements `placed` (each its asset's id) use the model `aid`: each placing it, or placing a model
 *  whose record (`recordOf(id)`: its page record or its stored one; null where none is read) leaves it as its wreck. The
 *  server counts saved work by the same rule (asset_exchange.users_among; the shared cases' `uses`). */
export const usesOf = (placed, aid, recordOf) => placed.filter(id => id === aid || recordOf(id)?.breaks?.wreck?.asset === aid).length;

/** The edit's breaks with what is left chosen: null (it stays whole), or the break without a wreck (nothing; a new one
 *  starts at `hitPoints`). A wreck is chosen in the pop-over: withWreck. */
export function withLeft(breaks, left, hitPoints) {
  if (left === 'whole') return null;
  const b = clone(breaks) ?? { hitPoints };
  if (left === 'nothing') { delete b.wreck; delete b.wreckOffset; }
  return b;
}
/** The breaks with `wreck` ({ asset, revision }) as its wreck: another wreck starts pivot on pivot (its offset was
 *  another's), the same one keeps it. */
export function withWreck(breaks, wreck, hitPoints) {
  const b = clone(breaks) ?? { hitPoints };
  if (b.wreck?.asset !== wreck.asset) delete b.wreckOffset;
  b.wreck = { asset: wreck.asset, revision: wreck.revision };
  return b;
}
export const withHitPoints = (breaks, hitPoints) => ({ ...clone(breaks), hitPoints });
export function withEffect(breaks, name) {
  const b = clone(breaks);
  if (name) b.effect = name; else delete b.effect;
  return b;
}
/** The breaks with the blast `name` (null: none); burns first goes back to the new preset's own. */
export function withBlast(breaks, name) {
  const b = clone(breaks);
  if (name !== b.blast) delete b.burnsFirst;
  if (name) b.blast = name; else delete b.blast;
  return b;
}
/** Whether its blast burns a turn first: the record's burnsFirst, else the preset's own (`row`: its preset's row). */
export const burnsOf = (breaks, row) => (breaks?.blast ? breaks.burnsFirst ?? Boolean(row?.burns) : false);
/** The breaks with burns first set: the field kept only where it differs from the preset's own. */
export function withBurns(breaks, on, row) {
  const b = clone(breaks);
  if (Boolean(on) === Boolean(row?.burns)) delete b.burnsFirst; else b.burnsFirst = Boolean(on);
  return b;
}
export const shadowOf = breaks => (breaks?.bakedShadow === 'none' ? 'none' : 'kept');
/** The breaks with its baked shadow: 'none' kept, 'kept' the default (no field). */
export function withShadow(breaks, shadow) {
  const b = clone(breaks);
  if (shadow === 'none') b.bakedShadow = 'none'; else delete b.bakedShadow;
  return b;
}

/** Hit points from what was typed: a whole number from 1 to MOST_HIT_POINTS, else null (asset_breaks.check's rule,
 *  held to it by tests/break_cases.json). */
export function hitPointsTyped(text, most = MOST_HIT_POINTS) {
  const t = String(text ?? '').trim();
  if (!/^\d+$/.test(t)) return null;
  const v = Number(t);
  return Number.isSafeInteger(v) && v >= 1 && v <= most ? v : null;
}

// ---- the wreck's offset: where it stands against the model (model_wrecks.py: p' = R(turn) (p size) + move, the turn
// about the game's up, pivot on pivot, before a placement's signed scale)
/** The offset of the breaks, each part filled in: { move: [x, y, z], turn: degrees, size: factor }. */
export function offsetOf(breaks) {
  const o = breaks?.wreckOffset ?? {};
  return { move: [...(o.move ?? [0, 0, 0])], turn: o.turn ?? 0, size: o.size ?? 1 };
}
/** The record's wreckOffset for `o`: only its parts that differ from none, or undefined (pivot on pivot). Never
 *  rounded. */
export function offsetRecord(o) {
  const out = {};
  if (o.move.some(v => v !== 0)) out.move = [...o.move];
  if (o.turn !== 0) out.turn = o.turn;
  if (o.size !== 1) out.size = o.size;
  return Object.keys(out).length ? out : undefined;
}
export function withOffset(breaks, o) {
  const b = clone(breaks), r = offsetRecord(o);
  if (r) b.wreckOffset = r; else delete b.wreckOffset;
  return b;
}
/** The offset moved by `d` (game units on the stage, the model's frame at a placement's scale one). */
export const movedOffset = (o, d) => ({ ...o, move: o.move.map((v, i) => v + d[i]) });
/** The offset turned by `degrees` about the game's up: kept from -180 up to 180. */
export function turnedOffset(o, degrees) {
  let t = (o.turn + degrees) % 360;
  if (t >= 180) t -= 360; else if (t < -180) t += 360;
  return { ...o, turn: Math.abs(t) < 1e-9 ? 0 : t };
}
/** The offset at the size factor `size`, kept in the store's range. */
export const sizedOffset = (o, size) => ({ ...o, size: Math.min(SIZE_HIGH, Math.max(SIZE_LOW, size)) });
/** A point of the wreck (game axes, its own frame at its own size) where it stands against the model. */
export function wreckPoint(o, p) {
  const a = o.turn * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
  const x = p[0] * o.size, y = p[1] * o.size, z = p[2] * o.size;
  return [c * x - s * y + o.move[0], s * x + c * y + o.move[1], z + o.move[2]];
}
/** The page's transform of the wreck (three.js: game x, y, z are the page's x, z, y): its place, a turn about the
 *  page's up (a game turn the other way round) and one scale. */
export const wreckPose = o => ({ position: [o.move[0], o.move[2], o.move[1]], turnY: -o.turn * Math.PI / 180, scale: o.size });
/** The offset in words, for the hint and the fold. */
export function offsetWords(o) {
  if (!offsetRecord(o)) return 'pivot on pivot';
  const parts = [];
  if (o.move.some(v => v !== 0)) parts.push(`moved ${o.move.map(v => Math.round(v * 10) / 10).join(', ')}`);
  if (o.turn !== 0) parts.push(`turned ${Math.round(o.turn * 10) / 10}°`);
  if (o.size !== 1) parts.push(`sized × ${Math.round(o.size * 1000) / 1000}`);
  return parts.join(', ');
}

// ---- the presets as the fold lists them
/** A preset's reach in tiles, in words: "1 tile", "1.7 tiles". */
export function tilesWords(units) {
  const t = Math.round((units / TILE) * 10) / 10;
  return `${t} ${t === 1 ? 'tile' : 'tiles'}`;
}
/** The presets of a kind (the server's rows) as the fold lists them: those it offers, the only ones listed, and the
 *  row of the one the record names (`chosen`, or null). A name the record holds that this editor does not offer (set by
 *  a newer editor or a trial) is kept in its row, said with what the Build does (`leftOutWords`): `offered` false, and
 *  `unknown` where no row has it. */
export function presetLists(rows, chosen) {
  const offered = (rows ?? []).filter(r => r.offered);
  const row = (rows ?? []).find(r => r.name === chosen) ?? (chosen ? { name: chosen, label: cap(chosen), offered: false, unknown: true } : null);
  return { offered, chosen: row };
}
/** Whether the fold shows a kind's row at all: when this editor offers one of its presets, or the record names one. */
export const presetRowShown = lists => lists.offered.length > 0 || Boolean(lists.chosen);
/** What the Build does with a preset the record names and this editor does not offer, in words, and the way out. */
export function leftOutWords(kind, chosen, others) {
  return `${chosen.label} is not ${kind === 'blast' ? 'a blast' : 'an effect'} this editor offers: the Build leaves it out, and the `
    + `model breaks without it. Change it to ${others ? 'one of the list or None' : 'None'}.`;
}
/** A blast's warning, in words (it never refuses: a blast is the user's to keep). A row on a model (the server's,
 *  `onModel`: the Build's blasts there by the compiler's own rule, tools/bake/break_presets.py placed_blasts) says its
 *  reach in the words the compile's warning says it in (its `words`); a preset's own row in its radius. */
export function blastWarning(row, burns) {
  if (!row?.blasts) return '';
  const replay = burns ? ' Loading a save after the blast can restart the fire and sound and replay damage. Turn off Burns first to avoid the fire.' : '';
  if (row.onModel && row.words) return `It blasts when it breaks${burns && !row.burns ? ', burning a turn first' : ''}: ${row.words}. It hurts the squad as much as the aliens.${replay}`;
  const several = row.blasts.length > 1, radius = tilesWords(row.radius);
  const where = several ? `within ${radius} of each of its ${row.blasts.length} blasts take ${row.damage} damage, as far as ${tilesWords(row.reach)} from its middle`
    : `within ${radius} take ${row.damage} damage`;
  return `It blasts when it breaks${burns ? ', burning a turn first' : ''}: soldiers and pieces ${where}. It hurts the squad as much as the aliens.${replay}`;
}
/** A blast's rings in the actor's frame from its pivot (game axes): [{ at: [x, y], radius }]. */
export const ringsOf = row => (row?.blasts ?? []).map(b => ({ at: [b.offset[0], b.offset[1]], radius: b.radius }));
/** The tiles whose middles a ring reaches: [[i, j]], each tile's middle at (origin + (i + 0.5) tile, origin +
 *  (j + 0.5) tile), each once, in order. On the stage the pivot stands on a tile's corner (`origin` [0, 0]); round a
 *  placement in the map the rings are in the map's frame and `origin` is the grid's (map_grid.js gridOrigin). */
export function tilesReached(rings, tile = TILE, origin = [0, 0]) {
  const out = new Map();
  for (const r of rings) {
    const at = [r.at[0] - origin[0], r.at[1] - origin[1]];
    const lo = [0, 1].map(k => Math.floor((at[k] - r.radius) / tile) - 1), hi = [0, 1].map(k => Math.ceil((at[k] + r.radius) / tile) + 1);
    for (let i = lo[0]; i <= hi[0]; i++) for (let j = lo[1]; j <= hi[1]; j++) {
      if (Math.hypot((i + 0.5) * tile - at[0], (j + 0.5) * tile - at[1]) <= r.radius) out.set(`${i},${j}`, [i, j]);
    }
  }
  return [...out.values()].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
}
/** A blast's rings in the map's frame (game axes) round a placement: each ring's middle `at` put through `place(x, y)`
 *  (the placement's pose: its turn and pivot, as the page draws its root), its radius kept. */
export const placedRings = (rings, place) => rings.map(r => ({ at: place(r.at[0], r.at[1]), radius: r.radius }));

// ---- the fold's line and what the break adds to a map
/** The fold's value on its head: "stays whole", "leaves nothing · 90 HP", "a wreck · 40 HP · sparks · car blast";
 *  `offered(kind, name)` says whether this editor offers a preset (one it does not is named only in its own row). */
export function foldValue(breaks, offered = () => true) {
  if (!breaks) return 'stays whole';
  const parts = [breaks.wreck ? 'a wreck' : 'leaves nothing', `${n(breaks.hitPoints)} HP`];
  if (breaks.effect && offered('effect', breaks.effect)) parts.push(breaks.effect);
  if (breaks.blast && offered('blast', breaks.blast)) parts.push(`${breaks.blast} blast`);
  return parts.join(' · ');
}
/** What the presets chosen bring into a map that lacks them: { disk, bytes, paths } (each effect or sound counted once:
 *  `bring` the server's table of each one's bytes). */
export function presetsWeight(breaks, effects, blasts, bring) {
  if (!breaks) return { disk: 0, bytes: 0, paths: [] };
  const e = effects?.find(r => r.name === breaks.effect && r.offered), b = blasts?.find(r => r.name === breaks.blast && r.offered);
  const paths = new Set([...(e?.plays ?? []), ...(b?.plays ?? []), ...(b && burnsOf(breaks, b) ? b.burnPlays ?? [] : [])]);
  let disk = 0, bytes = 0;
  for (const p of paths) { disk += bring?.[p]?.disk ?? 0; bytes += bring?.[p]?.bytes ?? 0; }
  return { disk, bytes, paths: [...paths] };
}
/** The Wreck view's words of the cover each gives: [{ head, text }] from the two forecasts (tileLines' kind of answer). */
export function coverWords(whole, wreck) {
  const one = f => {
    if (!f) return 'working it out…';
    if (f.none) return f.words ? `${cap(f.words)}.` : 'Nothing: soldiers walk and see through it.';
    const c = f.counts, k = (v, w) => `${v} ${w}${v === 1 ? '' : 's'}`;
    const cover = c.covered ? `cover to ${k(c.covered, 'tile')} round it (${c.high} high, ${c.low} low)` : 'no cover round it';
    return `fills ${k(c.filled, 'tile')}${c.partly ? `, ${c.partly} in part` : ''}; ${cover}${c.floors ? `; ${k(c.floors, 'tile')} on it to stand on` : ''}.`;
  };
  return [{ head: 'Whole', text: cap(one(whole)) }, { head: 'Wreck', text: cap(one(wreck)) }];
}
/** A placed model's break in its Model section's words, its presets by name (model_wreck.js): `blast`, `effect` the
 *  presets' rows where they are read (their reach and damage, whether they are offered). It says what the Build makes:
 *  a preset this editor does not offer, which the Build leaves out, is not named here (its asset's row says it). */
export function placedWords(breaks, { wreckName = null, blast = null, effect = null } = {}) {
  if (!breaks) return '';
  const out = [`Breaks at ${n(breaks.hitPoints)} HP and leaves ${breaks.wreck ? `its wreck, ${wreckName ?? breaks.wreck.asset}` : 'nothing'}.`];
  if (breaks.effect && effect?.offered) out.push(`Effect: ${breaks.effect}.`);
  if (breaks.blast && blast?.offered) {
    const burns = burnsOf(breaks, blast);
    out.push(blast.blasts ? `Blast: ${breaks.blast}, ${tilesWords(blast.radius)} and ${blast.damage} damage${blast.blasts.length > 1 ? ` from each of ${blast.blasts.length}` : ''}${burns ? ', burning a turn first' : ''}: it hurts soldiers and breaks what stands in reach.`
      : `Blast: ${breaks.blast}${burns ? ', burning a turn first' : ''}.`);
  }
  return out.join(' ');
}

// ---- a placement built broken (stage B3, D30): its record's `state` 'destroyed', built as its asset's wreck alone, or
// as nothing where its asset leaves nothing (tools/editor/model_breaking.py built_broken); a model whose asset stays
// whole has no broken state to start in.
const BROKEN_HOW = 'Break builds a placed model as its asset leaves it once broken: its wreck alone, giving the wreck\'s tiles and '
  + 'cover and lit as any model, with no blast, effect or sound and nothing to break further; or nothing, where its asset leaves '
  + 'nothing. Repair builds it whole again.';

/** The state Break puts a placed model in ('destroyed'), or null: it is broken already, or its asset stays whole. */
export const brokenNext = (breaks, state) => (breaks && !state ? 'destroyed' : null);

/** Why Break does nothing on a placed model, or null where it breaks it. */
export function brokenWhy(breaks, state, name = 'its model') {
  if (!breaks) return `${name} stays whole in battle, so it has no broken state to start in: Open the asset to make it break first`;
  return state ? 'It starts broken already: Repair builds it whole again' : null;
}

/** The Damage section's controls of a placed model (as prop_breaking.js propControls gives a prop's): Break, Repair,
 *  the note and the words; `wreckName` its asset's wreck's name. */
export function brokenControls(breaks, state, { wreckName = null, name = 'its model' } = {}) {
  const leaves = breaks?.wreck ? `its wreck, ${wreckName ?? breaks.wreck.asset}, alone` : 'nothing';
  const note = !state ? '' : !breaks ? `Starts broken, but ${name} stays whole: the Build leaves it out. Repair it, or make its model break`
    : breaks.wreck ? `Starts broken: built as ${leaves}` : 'Starts broken: its model leaves nothing, so nothing is built here';
  return {
    canBreak: Boolean(brokenNext(breaks, state)), canRepair: Boolean(state), note,
    break: !breaks ? `${brokenWhy(breaks, state, name)}.`
      : state ? 'It starts the battle broken already. Repair builds it whole again.'
      : `This model will start the battle broken (B): built as ${leaves}${breaks.wreck ? ', where it is left once it breaks' : ''}. Ctrl+Z undoes the change.`,
    repair: state ? 'Build it whole again, as it breaks in battle. Ctrl+Z undoes the change.' : 'It is whole already.',
    how: BROKEN_HOW,
  };
}
