// EXALT view preferences and the selected piece or effect's exception. Showing removed things is
// temporary, so authors can leave the EXALT view and pick them in Normal or Effects.
import { partCleared } from './clear_parts.js';
import { survivesClear } from './effects_rules.js';
import { builderMode, clearedParts, data, effectRoots, projectCleanup, revealCleanup, roots, setProjectCleanup,
         setRevealCleanup } from './editor_state.js';
import { onHub } from './edit_hub.js';
import { exaltKind, kindKey, servesExalt } from './missions.js';
import { canTag, cleanupTags, isPod, removedActors, tidyCleanup, vapour, withChoice } from './exalt_cleanup.js';
import { plural, text } from './dom_words.js';

export function createCleanupWiring({ $, actorPose, flashHint, gizmo, headerMission, headerMissions, isLanding, pointOutside, sceneChanged }) {
  function editable(o) {
    return canTag(o) && (o.added || o.kind === 'effect' || !isLanding(o));
  }

  function placed() {
    const actors = new Map();
    for (const group of [roots, effectRoots]) {
      for (const r of group.values()) {
        const o = r.userData.source;
        if (r.userData.deleted || actors.has(o.actor) || !editable(o)) continue;
        if (r.userData.effect && !o.added && (r.userData.derivedGone || !survivesClear(o, {
          cleared: partCleared(clearedParts, 'effects'), outside: (x, y) => pointOutside(x, y, 'effects'),
          carrierMoved: r.userData.carrierMoved, moved: Boolean(r.userData.edit),
        }))) continue;
        const location = isPod(o) || vapour(o) ? actorPose(o, r.matrix, r.userData.sizeBy).location : null;
        actors.set(o.actor, { actor: o.actor, actorClass: o.actorClass, tag: o.tag, template: o.template, system: o.system, location });
      }
    }
    return [...actors.values()];
  }

  function cleanupHidden() {
    if (!data || builderMode || revealCleanup || !exaltKind(kindKey(headerMission()))) return null;
    return removedActors(placed(), projectCleanup, cleanupTags(headerMission()?.streams));
  }

  function save(next) {
    const before = projectCleanup;
    const set = value => { setProjectCleanup(value); sceneChanged(); };
    gizmo.record({ label: 'EXALT cleanup', redo: () => set(next), undo: () => set(before) });
  }

  function menu(parent, label, values, chosen, run) {
    const line = text(parent, 'label', label, 'cleanupChoice');
    const select = text(line, 'select', '');
    for (const [value, words] of values) text(select, 'option', words).value = value;
    select.value = chosen;
    select.onchange = () => run(select.value);
    return select;
  }

  function cleanupFlyout(box) {
    const mode = projectCleanup?.mode ?? 'game';
    const section = text(box, 'div', '', 'cleanupSettings');
    menu(section, 'EXALT cleanup', [['game', 'Game rules'], ['keep', 'Keep dressing']], mode,
         value => save(tidyCleanup({ ...projectCleanup, mode: value }))).title =
      'Use the game’s cleanup tags and remove nearby alien vapour, or keep the dressing. Individual choices take priority. Both EXALT missions share these settings. The landing is separate.';
    const line = text(section, 'label', '', 'check');
    const tick = text(line, 'input', '');
    tick.type = 'checkbox'; tick.checked = revealCleanup;
    line.append('Show removed objects');
    tick.onchange = () => {
      setRevealCleanup(tick.checked); sceneChanged();
      if (revealCleanup) flashHint('Removed objects shown for editing · Pick a piece in Normal or an emitter in Effects to change its EXALT setting');
    };
    const rows = placed(), gone = removedActors(rows, projectCleanup, cleanupTags(headerMission()?.streams));
    const count = test => rows.filter(row => gone.has(row.actor) && test(row)).length;
    const pods = count(isPod), effects = count(o => o.actorClass === 'Emitter');
    text(section, 'div', 'Removed · ' + [plural(pods, 'pod'), plural(effects, 'effect'),
      plural(gone.size - pods - effects, 'other piece')].join(' · '), 'lightnote');
  }

  function inspector(root) {
    const piece = $('cleanupPiece'), effect = $('cleanupEffect');
    piece.hidden = effect.hidden = true;
    const o = root?.userData.source;
    if (!o || builderMode || !data || !editable(o) || !servesExalt(headerMissions())) return;
    const parent = root.userData.effect ? effect : piece;
    const record = exaltKind(kindKey(headerMission())) ? headerMission()
      : headerMissions().find(m => exaltKind(kindKey(m.mission)))?.mission;
    const auto = removedActors(placed(), projectCleanup, cleanupTags(record?.streams), o.actor).has(o.actor);
    parent.replaceChildren(); parent.hidden = false;
    menu(parent, 'In EXALT missions', [['auto', auto ? 'Auto · Remove' : 'Auto · Keep'], ['keep', 'Keep'], ['remove', 'Remove']],
      projectCleanup?.actors?.[o.actor] ?? 'auto', choice => save(withChoice(projectCleanup, o.actor, choice)));
    const hint = isPod(o) ? 'Nearby alien vapour follows this pod unless edited separately.'
      : vapour(o) ? 'Auto follows the nearest fog pod within two tiles.'
      : 'Applies to this actor in both EXALT missions. Other missions keep it.';
    text(parent, 'div', hint, 'lightnote');
  }

  // (the piece panel's In EXALT missions row, for what is picked: edit_hub.js)
  onHub('select-sections', 'cleanup', root => inspector(root));
  return { cleanupFlyout, cleanupHidden };
}
