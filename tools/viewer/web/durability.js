// Durability belongs to a placed actor. A generated wall uses the original placement's toughness
// even when other materials are painted on its faces. The shared cases live in editor/tests/durability_cases.json.
import { slabBreaks } from './piece_records.js';
import { validDurability } from './project.js';

const classes = { XComDestructibleActor: 'prop', XComInteractiveLevelActor: 'prop',
                  XComFracLevelActor: 'fracture', XComDecoFracLevelActor: 'fracture' };

/** A placed model's break: its asset's record's `breaks` (model_wiring's source.model, asset_breaks.py), or null where
 *  its asset stays whole. */
export const modelBreaks = piece => piece?.model?.breaks ?? null;

// Only these pieces can be parents in native_copy.link_children. A made wall can damage a prop,
// but a block ignores that damage. A nested group's props have their own links.
export function breakParent({ source, durability, propState }) {
  if (durability === 'indestructible' || propState === 'destroyed') return false;
  if (source.added?.generated?.kind === 'model') return Boolean(modelBreaks(source));
  return ['XComDestructibleActor', 'XComCollectible'].includes(source.actorClass);
}

export function durabilityKind(piece, generated = piece?.added?.generated) {
  const kind = classes[piece?.actorClass];
  // (a placed model whose asset breaks is built as a prop: its hit points the asset's, a placement's over them)
  if (generated?.kind === 'model') return modelBreaks(piece) ? 'prop' : null;
  if (generated) return ['fracWall', 'fracSlab'].includes(generated.kind)
    && (!piece?.actorClass || kind === 'fracture') ? 'fracture' : null;
  return kind && piece.destruction?.kind === kind ? kind : null;
}

// The game's ResetHealth gives an unassigned or fragile fragment 1 HP. Only props respect bInvincible.
export function defaultDurability(piece, generated = piece?.added?.generated) {
  const kind = durabilityKind(piece, generated), d = piece?.destruction;
  if (!kind) return null;
  if (generated?.kind === 'model') return modelBreaks(piece).hitPoints ?? null;
  if (generated?.kind === 'fracSlab' && !slabBreaks(generated)) return 'indestructible';
  if (!d) return null;
  const flags = d.flags ?? [];
  if (kind === 'fracture' && ((!d.toughness && d.health == null) || flags.includes('bFragile'))) return 1;
  if (kind === 'prop' && flags.includes('bInvincible') && !flags.includes('bSuccumbsToDamage')) return 'indestructible';
  return d.health ?? null;
}

function editable({ source: o }) {
  return !o.hidden && !o.environment && !o.cover && !o.ladder && (o.added || o.layer === 'base') && durabilityKind(o);
}

/** Why a placed model has no durability, for its row: its asset stays whole (one that breaks has its words; design 7A's
 *  words: wholeModelWords names the asset). */
export const MODEL_DURABILITY = 'Stays whole: its asset does not break, so it has no hit points.';
/** A placed model whose asset stays whole, in its Durability row's words (design 7A): "Stays whole: its asset, <name>,
 *  does not break, so it has no hit points." */
export const wholeModelWords = piece => (piece?.model?.name ? `Stays whole: its asset, ${piece.model.name}, does not break, so it has no hit points.` : MODEL_DURABILITY);
/** A breaking model's Durability row: what its three choices mean (design 7A). */
export const MODEL_CHOICES = 'Default is the asset\'s hit points; Custom sets this one\'s; Indestructible: no battle damage breaks it.';
/** What a placed model does in battle, in words: its asset's break (asset_breaks.describe's lines), or wholeModelWords. */
export const modelBreakWords = piece => modelBreaks(piece) ? (piece.model.breaksWords ?? []).join(' ') || 'It breaks in battle.' : wholeModelWords(piece);
const common = values => values.every(v => v === values[0]) ? values[0] : 'mixed';
const defaultWords = value => value === 'mixed' ? 'varies' : value == null ? 'HP unknown'
  : value === 'indestructible' ? 'indestructible' : `${value} HP`;

// The Flags panel supplies the explicitly picked actors with all their components, excluding implicit partners.
// Stage Custom until the number is confirmed, so changing a mode and typing HP is one undo step.
export function createDurability({ $, flashHint, gizmo, refresh, openAsset = null }) {
  const box = $('durabilityBox'), mode = $('durabilityMode'), input = $('durabilityHP');
  // A readout for a mixed selection, never an available setting.
  const mixed = new Option('Mixed values', 'mixed');
  mixed.disabled = mixed.hidden = true;
  let targets = [], initial = null;
  const held = t => t.roots[0].userData.durability ?? null;

  function render(all) {
    targets = all.filter(editable);
    // (a placed model whose asset stays whole has none, its row saying so; one whose asset breaks is a target)
    const models = all.filter(t => t.source.added?.generated?.kind === 'model' && !modelBreaks(t.source));
    // A single intact model has its break state and source action beside its model facts.
    // Keep the fallback for a mixed pick with no model section.
    const one = !targets.length && models.length === 1 ? models[0].source : null;
    box.hidden = !targets.length && (!models.length || (one && !$('modelBox').hidden));
    mode.parentElement.hidden = !targets.length;
    $('durabilityOpenRow').hidden = !one || !openAsset;
    $('durabilityOpen').onclick = () => { if (one) openAsset?.(one.added.generated.model.asset); };
    const summary = $('damageSummary');
    summary.textContent = '';
    if (box.hidden) return;
    if (!targets.length) {
      summary.textContent = 'Stays whole';
      input.hidden = true;
      $('durabilityUnits').textContent = '';
      $('durabilityNote').textContent = one ? wholeModelWords(one) : `Stays whole: their assets do not break, so they have no hit points.`;
      return;
    }
    const n = targets.length, kind = common(targets.map(t => durabilityKind(t.source)));
    initial = common(targets.map(t => defaultDurability(t.source)));
    const current = common(targets.map(held));
    mode.options[0].textContent = `Default (${defaultWords(initial)})`;
    if (current === 'mixed' && !mixed.parentNode) mode.add(mixed);
    if (current !== 'mixed') mixed.remove();
    mode.value = current === null ? 'default' : typeof current === 'number' ? 'custom' : current;
    $('durabilityUnits').textContent = kind === 'fracture' ? 'HP per fragment' : kind === 'prop' ? 'HP per object' : 'HP';
    input.hidden = mode.value !== 'custom';
    input.value = input.hidden ? '' : String(current);
    summary.textContent = current === null ? defaultWords(initial) : current === 'mixed' ? 'Mixed'
      : current === 'indestructible' ? 'Indestructible' : `${current} HP`;
    const note = [];
    if (all.length > 1) note.push(n === all.length ? `${n} selected pieces` : `Applies to ${n} of ${all.length} selected pieces`);
    if (kind === 'mixed') note.push('Walls and floors use HP per fragment');
    if (current == null && targets.some(t => t.source.destruction?.flags?.includes('bSuccumbsToDamage'))) {
      note.push('Only one damage type can break it');
    }
    // (breaking models: what the three choices mean for them, design 7A; what each leaves and its blast are its Model
    // section's; the hit points set here go over its asset's)
    const breaking = targets.filter(t => modelBreaks(t.source));
    if (breaking.length === targets.length) note.push(MODEL_CHOICES);
    else if (breaking.length) note.push(`${breaking.length} placed ${breaking.length === 1 ? 'model breaks' : 'models break'} as ${breaking.length === 1 ? 'its asset says' : 'their assets say'}`);
    $('durabilityNote').textContent = note.join(' · ');
  }

  function commit(value) {
    const changes = targets.filter(t => held(t) !== value).map(t => [t.roots, held(t)]);
    if (!changes.length) { refresh(); return; }
    const set = undo => {
      for (const [parts, before] of changes) for (const r of parts) r.userData.durability = undo ? before : value;
      refresh();
    };
    gizmo.record({ label: 'Change durability', redo: () => set(false), undo: () => set(true) });
  }

  mode.onchange = () => {
    if (mode.value !== 'custom') { commit(mode.value === 'default' ? null : 'indestructible'); return; }
    input.hidden = false;
    input.value = typeof initial === 'number' ? String(initial) : '';
    input.focus();
    input.select();
  };
  input.onkeydown = e => {
    if (e.key === 'Escape') { e.stopPropagation(); e.preventDefault(); refresh(); input.blur(); }
    if ((e.ctrlKey || e.metaKey) && ['s', 'b'].includes(e.key.toLowerCase())) input.blur();
    if (e.key === 'Enter') { e.preventDefault(); input.blur(); }
  };
  input.onblur = () => {
    if (box.hidden || input.hidden || mode.value !== 'custom') return;
    if (validDurability(input.valueAsNumber)) commit(input.valueAsNumber);
    else {
      refresh();
      flashHint('Enter whole HP from 1 to 2,147,483,647. The previous durability is unchanged.');
    }
  };
  return render;
}
