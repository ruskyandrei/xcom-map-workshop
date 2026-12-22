// The Flags group of the piece panel and its chip (refactor stage P8; piece_flags.js holds the flags' rules: a piece's
// roles, what a request does and its normalized form). Five settings of a piece decide how the game's tiles and mouse
// use it (Blocks walking, Gives cover, Blocks sight, Floor, Mouse picks it); they are edited actor by actor for the
// pieces explicitly picked, an actor's components sharing one setting. Here:
// - why a piece takes no flags (flagBlock), the actors the group edits (flagTargets), what a piece's flags are planned
//   on (flagSource) and one actor's flags as the project has them (flagView), on what the Build leaves of it (its
//   floor for low scenery, where it reaches the piece: sceneryReached);
// - the Flags chip (flagChip) and the Flags group (flagsPanel): a row per role over the picked actors, what limits
//   each, why a row is greyed;
// - a row clicked (flagClick) and the change made as one undo step (applyFlags, commitFlags), after asking where a
//   prop's pathing gate would change a half-on role (askFlags); Reset (resetFlags);
// - under the five rows, Hides with its building's floor (listingRow, listingClick; F-148): a piece a floor can list
//   that collides with nothing is on no floor's list, so it never hides with its floor; ticked, the Build lists it with
//   the floor it stands in (root.userData.hidesWithFloor, the project's hidesWithFloor).
//
// createFlagsPanel takes what it needs of app.js as one argument object, when app.js makes it: the gizmo, the pieces'
// boxes, the tile grid's corner, the selection and the panel's helpers. Its own state is inside it (the question open
// about a prop's pathing gate).
import { LEVEL, TILE } from './constants.js';
import { isFloor } from './cover.js';
import { createDurability } from './durability.js';
import { plural, sentence, text } from './dom_words.js';
import { floorCandidate, listCollides, touchedFloors } from './floors.js';
import { onHub } from './edit_hub.js';
import { cleared, data, families, lightsOn, roots, selected, stage, volumesOn, zonesOn } from './editor_state.js';
import { lowPiece, lowScenery, made as madeFlags, normalize as normalizeFlags, plan as planFlags, rawOf as flagRaw,
         ROLES as FLAG_ROLES, roles as flagRoles, sceneryFloor } from './piece_flags.js';
import { isStream, sourceKey } from './piece_records.js';

export function createFlagsPanel({ $, allBuildings, boxOf, flashHint, gizmo, listingsNow, openAsset = null, ownSize, select, tileCorner }) {
  const durability = createDurability({ $, flashHint, gizmo, refresh: flagsChanged, openAsset });
  // Piece flags (piece flags plan; piece_flags.js): the five settings of a piece that decide how the game's tiles and
  // mouse use it (Blocks walking, Gives cover, Blocks sight, Floor, Mouse picks it), edited actor by actor for the
  // pieces explicitly picked (gizmo.picks, not the linked pieces the selection moves with); one actor's components
  // share one setting. root.userData.flags is the request the project saves, normalized (piece_flags.normalize: only
  // what the map doesn't have already, and what keeps a prop's other roles as they were); the export's pieceFlags
  // (export 27) are the map's own settings, an added piece's its template's. These are the settings the game's filters
  // read, not a prediction of the finished tiles.
  // ('closed' is the Floor's alone: no floor, and the tile whose middle is under the piece has none either; F-363)
  const FLAG_WORDS = { on: 'on', off: 'off', partial: 'partly on', closed: 'off, closes its tile', unknown: 'unknown', 'n/a': '' };
  const flagContract = () => families?.pieceFlags ?? null;
  const flagKey = o => (o.added ? `added|${o.actor}` : `orig|${sourceKey(o)}`);
  const flagSentences = list => list.filter(Boolean).map(s => sentence(s).replace(/\.?$/, '.')).join(' ');
  // Why a piece takes no flags at all, or null.
  function flagBlock(o) {
    const c = flagContract();
    if (!c) return 'the editor\'s server is older than its page: restart it (xcom_editor.cmd restart) to set flags';
    if (o.cover) return isFloor(o.cover) ? 'an invisible floor\'s cover is its own' : 'a cover block\'s cover is its own (its Cover setting)';
    if (o.ladder) return 'an invisible ladder is hidden and collides with nothing: it has no flags';
    if (isStream(o)) return 'it is a piece of a streamed level, which the editor doesn\'t edit';
    if (o.hidden || o.environment) return 'it is hidden in the game';
    if (!o.pieceFlags) return c.classes[o.actorClass] ? 'its map was exported before flags: open the map again to prepare it' : `the flags are not a setting of a ${o.actorClass}`;
    return null;
  }
  // The actors the Flags group edits, each once with all its components: [{ key, source, roots }].
  function flagTargets(ids = gizmo.picks().ids) {
    const out = new Map();
    for (const id of ids) {
      const r = roots.get(id);
      if (!r || r.userData.deleted) continue;
      const key = flagKey(r.userData.source);
      if (!out.has(key)) out.set(key, { key, source: r.userData.source, roots: [] });
    }
    if (out.size) for (const r of roots.values()) out.get(flagKey(r.userData.source))?.roots.push(r);
    return [...out.values()];
  }
  // [class, flags record] a piece's flags are planned on: its own, or for a wall, floor or ground made from numbers what
  // the Build makes of its donor's (piece_flags.js made: collision of its own; a ground shape on a static mesh actor is
  // made a level piece that collides, 19 November 2026: flags on made pieces).
  // (a placed model: its roles and collision are its asset's, the template's `model`: model_wiring.js modelSource)
  function flagSource(o) {
    const kind = o.added?.generated?.kind;
    return kind && o.pieceFlags ? madeFlags(flagContract(), o.actorClass, o.pieceFlags, kind, kind === 'model' ? o.model : o.added?.generated?.shell)
      : [o.actorClass, o.pieceFlags];
  }
  // Whether the Build's floor for low scenery reaches a piece where it stands (F-100; piece_flags.js lowScenery says
  // which pieces it gives collision): a copy or a moved piece in the tile grid as the project has it
  // (native_copy.build); the map's own piece past the map's own far X or Y side on a grid the project sets, within its
  // levels, on a map not cleared (shell.py scenery_to_walk, the compiler's scenery_floor). (A wall or floor made from
  // numbers is a fracturing piece, and a ground shape collides: flagSource's class and record leave them out.)
  function sceneryReached(t, box) {
    const o = t.source, grid = data?.tileGrid;
    if (!box || !grid?.origin || !grid.dimensions) return false;
    const [ox, oy, oz] = grid.origin, [nx, ny, nz] = grid.dimensions, [sx, sy, sz] = grid.size ?? [TILE, TILE, LEVEL];
    const inGrid = box[1] > ox && box[0] < ox + nx * sx && box[3] > oy && box[2] < oy + ny * sy;
    if (o.added || t.roots.some(r => r.userData.edit)) return inGrid;
    const own = ownSize()?.dims;
    return Boolean(inGrid && stage?.grid && !cleared && own && box[4] >= oz - sz / 4 && box[5] <= oz + nz * sz
                   && (box[1] > ox + own[0] * sx || box[3] > oy + own[1] * sy));
  }
  // One actor's flags as the project has them (or with `request`, as they would be with it): its settings, its request,
  // what the request does, and each role after it with its limits (a low piece's from what is drawn of it where it
  // stands: piece_flags.js lowPiece). A piece the Build's floor for low scenery gives collision is planned on what the
  // Build leaves of it (piece_flags.js sceneryFloor): its Floor on, its other settings taking effect, until its Floor is
  // turned off (F-289: the Floor row said off, and units stood on it).
  function flagView(t, request = t.roots[0]?.userData.flags ?? {}) {
    const c = flagContract(), [cls, pf] = flagSource(t.source), { raw: own, assumed } = flagRaw(pf);
    const boxes = t.roots.map(r => boxOf(r)).filter(Boolean);
    const box = boxes.length ? boxes.reduce((a, b) => a.map((v, k) => (k % 2 ? Math.max(v, b[k]) : Math.min(v, b[k])))) : null;
    // (a made shape or a placed model is never low scenery: the Build's floor for it passes them by; review finding 6c)
    const scenery = !['shell', 'model'].includes(t.source.added?.generated?.kind) && lowScenery(c, cls, pf.collides, box) && sceneryReached(t, box)
      ? sceneryFloor(own, request) : null;
    const raw = scenery?.raw ?? own, collides = scenery ? scenery.collides : pf.collides;
    const plan = planFlags(c, cls, raw, request, assumed);
    const written = new Set(plan.writes.map(([k]) => k));
    const roles = flagRoles(c, cls, { ...raw, ...Object.fromEntries(plan.writes) },
                            { collides, bodySetup: pf.bodySetup, assumed: assumed.filter(k => !written.has(k)),
                              low: lowPiece(c, box, tileCorner()?.[2]), sceneryFloor: scenery?.state });
    return { cls, collides, raw, assumed, request, plan, roles };
  }
  // The Flags chip: a piece with a setting off (or half on), or whose flags the project changes.
  function flagChip(chips, root) {
    const o = root.userData.source;
    $('flagsCount').removeAttribute('title');
    if (flagBlock(o)) return;
    const v = flagView({ key: flagKey(o), source: o, roots: [root] }), c = flagContract();
    const off = FLAG_ROLES.filter(r => ['off', 'partial', 'closed'].includes(v.plan.after[r]));
    const changed = Object.keys(v.request).length > 0;
    if (!off.length && !changed) return;
    const chip = changed ? text(chips, 'span', 'Flags · changed', 'chip') : $('flagsCount');
    chip.title = [...FLAG_ROLES.filter(r => v.plan.after[r] !== 'n/a').map(r => `${c.labels[r]}: ${FLAG_WORDS[v.plan.after[r]]}`
      + `${r in v.request ? ' (changed)' : ''}${(v.roles[r].limits ?? []).includes('assumed') ? ' (assumed)' : ''}`),
      'How the game\'s tiles and mouse use it; set in the Flags group below'].join('\n');
  }
  // The Flags group: a row per role over the picked actors (mixed where they differ), what limits each, why a row is
  // greyed, and how many of the pieces take it.
  let flagAsk = null;      // the question open about a prop's pathing gate: { key } (the picks it was asked for)
  const flagSelectionKey = () => gizmo.picks().ids.join('|');
  function closeFlagAsk() { flagAsk = null; $('flagsAsk').hidden = true; $('flagsAsk').replaceChildren(); }
  // Use the planned role for each actor, including the collision a Build gives low scenery.
  function coverWarning(views) {
    const mark = $('flagsCoverWarning');
    const count = [...views.values()].filter(({ roles: { cover } }) =>
      cover.state === 'on' && cover.limits?.includes('no-collision')).length;
    mark.hidden = !count;
    if (!count) return '';
    mark.querySelector('b').textContent = views.size === 1 ? 'No cover' : `${count} without cover`;
    const who = views.size === 1 ? 'this piece' : plural(count, 'selected piece');
    mark.title = `Collision is off on ${who}. Use a copy with collision or fit a cover block.`;
    return mark.title;
  }
  function flagsPanel() {
    const box = $('flagsBox');
    const all = !data || volumesOn || lightsOn || zonesOn ? [] : flagTargets();
    durability(all);
    if (flagAsk && flagAsk.key !== flagSelectionKey()) closeFlagAsk();
    if (!all.length || all.every(t => t.source.cover || t.source.ladder)) { box.hidden = true; return; }
    box.hidden = false;
    const c = flagContract(), usable = [], blocked = new Map();
    for (const t of all) {
      const why = flagBlock(t.source);
      if (why) blocked.set(why, (blocked.get(why) ?? 0) + 1); else usable.push(t);
    }
    const views = new Map(usable.map(t => [t.key, flagView(t)]));
    const warning = coverWarning(views);
    const rows = $('flagsRows'), whyLine = $('flagsWhy');
    rows.replaceChildren();
    const showWhy = label => { whyLine.textContent = label?.dataset.why ? `${label.dataset.name}: ${label.dataset.why}` : whyLine.dataset.rest; };
    rows.onmouseleave = () => showWhy(null);
    // a limit that holds for several rows of one piece (a prop's gate) is said once, under the rows
    const one = usable.length === 1 ? views.get(usable[0].key) : null, seen = new Map();
    for (const role of FLAG_ROLES) for (const k of one?.roles[role].limits ?? []) seen.set(k, (seen.get(k) ?? 0) + 1);
    const shared = [...seen].filter(([k, n]) => n > 1 && !(warning && k === 'no-collision')).map(([k]) => k);
    for (const role of FLAG_ROLES) {
      const eligible = usable.filter(t => views.get(t.key).plan.after[role] !== 'n/a');
      const states = eligible.map(t => views.get(t.key).plan.after[role]);
      const label = document.createElement('label');
      label.className = 'flagrow';
      const input = document.createElement('input');
      input.type = 'checkbox';
      label.append(input);
      const name = text(label, 'span', c?.labels[role] ?? role, 'flagname');
      const state = text(name, 'span', '', 'flagstate');
      const why = { textContent: '' };
      const same = states.length > 0 && states.every(x => x === states[0]);
      input.checked = states.length > 0 && states.every(x => x === 'on');
      input.indeterminate = states.length > 0 && (!same || states.some(x => x === 'partial' || x === 'closed' || x === 'unknown'));
      input.disabled = !eligible.length;
      label.classList.toggle('off', !eligible.length);
      label.classList.toggle('changed', eligible.some(t => role in views.get(t.key).request));
      state.textContent = !eligible.length ? '' : same ? FLAG_WORDS[states[0]] : 'mixed';
      const warn = role === 'cover' && warning;
      if (!eligible.length) {
        why.textContent = flagSentences([usable.length ? views.get(usable[0].key).roles[role].why : [...blocked.keys()][0]]);
      } else {
        const limits = eligible.length === 1 ? views.get(eligible[0].key).roles[role].limits ?? [] : [];
        const notes = limits.filter(k => !shared.includes(k) && !(warn && k === 'no-collision')).map(k => c.limits[k]);
        if (warn) notes.unshift(warning);
        const without = usable.length - eligible.length;
        if (without) notes.push(`${eligible.length} of ${usable.length} pieces: ${plural(without, 'piece')} ${without === 1 ? 'has' : 'have'} no such setting (${[...new Set(usable.filter(t => !eligible.includes(t)).map(t => views.get(t.key).cls))].join(', ')})`);
        if (eligible.length > 1 && states.includes('partial')) notes.push('partly on: a prop\'s pathing gate passes it by in the sweeps, not in the occupancy step');
        why.textContent = flagSentences(notes);
      }
      if (warn) label.classList.add('warn');
      input.title = `${c?.labels[role] ?? role}: click to turn it ${flagWant(states) ? 'on' : 'off'} for ${eligible.length === 1 ? 'this piece' : `these ${eligible.length} pieces`}`;
      input.onchange = () => flagClick(role);
      // what limits the row, or why it is greyed: said in the one line under the rows while the pointer or the focus is on it
      label.dataset.role = role;
      label.dataset.name = c?.labels[role] ?? role;
      label.dataset.why = why.textContent;
      if (why.textContent) {
        label.classList.add('haswhy');
        label.title = why.textContent;
        label.insertAdjacentHTML('beforeend', `<svg class="i whymark" aria-hidden="true"><use href="#i-${warn ? 'warn' : 'info'}"/></svg>`);
      }
      label.onmouseenter = () => showWhy(label);
      input.onfocus = () => showWhy(label);
      rows.append(label);
    }
    listingRow(rows, usable, showWhy);
    whyLine.dataset.rest = warning || (rows.querySelector('.haswhy') ? 'Point at a marked flag for what limits it.' : '');
    showWhy(null);
    const changedRoles = rows.querySelectorAll('.changed').length;
    // (a placed model's are its asset's roles: piece_flags.js modelRoles)
    const own = usable.length && usable.every(t => t.source.added?.generated?.kind === 'model') ? 'as the model has them' : 'as the map has them';
    $('flagsCount').textContent = [changedRoles ? `${changedRoles} changed` : warning ? '' : usable.length ? own : 'not available',
      all.length > 1 ? plural(usable.length, 'piece') : ''].filter(Boolean).join(' · ');
    $('flagsCount').classList.toggle('changed', changedRoles > 0);
    const lines = [...shared.map(k => c.limits[k]), ...[...blocked].map(([why, n]) => `${all.length > 1 ? `${plural(n, 'piece')}: ` : ''}${why}`)];
    if (usable.some(t => t.roots.length > 1)) lines.push('a piece of several parts (a mesh and its glass) has one setting for all of them');
    const targeted = new Set(all.flatMap(t => t.roots));
    const carried = new Set(gizmo.selection().filter(r => !r.userData.light && !r.userData.volume && !r.userData.effect && !targeted.has(r)).map(r => flagKey(r.userData.source))).size;
    if (carried) lines.push(`${plural(carried, 'piece')} that ${carried === 1 ? 'moves' : 'move'} with the selection ${carried === 1 ? 'keeps its' : 'keep their'} own flags: pick ${carried === 1 ? 'it' : 'them'} too (or Select all) to set ${carried === 1 ? 'it' : 'them'}`);
    $('flagsTargets').textContent = flagSentences(lines);
    $('flagsReset').disabled = !usable.some(t => t.roots[0]?.userData.flags);
  }
  // A floor may omit a colliding piece in the source map. Offer the tick when a listing
  // is missing, and always allow an explicit request to be cleared after a move.
  const LISTING_WORDS = "Hides with its building's floor";
  function listingTargets(usable) {
    const out = [];
    for (const t of usable) {
      const o = t.source;
      if (!floorCandidate(o)) continue;
      const forced = Boolean(t.roots[0]?.userData.hidesWithFloor);
      if (!forced && listCollides(o.added?.generated, o.collides)
          && (o.added?.generated || t.roots.some(r => listingsNow(r).length))) {
        out.push({ t, why: 'the piece is already listed with its floor', anyway: true });
        continue;
      }
      const boxes = t.roots.map(r => boxOf(r)).filter(Boolean);
      const inside = boxes.some(b => allBuildings().some(bd => touchedFloors(b, bd.floors).length));
      out.push({ t, why: inside ? '' : 'it stands in no building floor', settable: inside || forced });
    }
    return out;
  }
  function listingRow(rows, usable, showWhy) {
    const all = listingTargets(usable);
    if (!all.length) return;
    const eligible = all.filter(x => x.settable), ticked = eligible.filter(x => x.t.roots[0]?.userData.hidesWithFloor);
    const label = document.createElement('label');
    label.className = 'flagrow flaglisting';
    const input = document.createElement('input');
    input.type = 'checkbox';
    label.append(input);
    const name = text(label, 'span', LISTING_WORDS, 'flagname');
    text(name, 'span', '', 'flagstate');
    const anyway = !eligible.length && all.every(x => x.anyway);
    input.checked = anyway || (eligible.length > 0 && ticked.length === eligible.length);
    input.indeterminate = ticked.length > 0 && ticked.length < eligible.length;
    input.disabled = !eligible.length;
    label.classList.toggle('off', !eligible.length);
    label.classList.toggle('changed', ticked.length > 0);
    const whys = [...new Set(all.filter(x => x.why).map(x => x.why))].join('; ');
    const notes = !whys ? [] : eligible.length && eligible.length < all.length ? [`${eligible.length} of ${all.length} pieces: ${whys}`] : [whys];
    const why = flagSentences(notes);
    input.title = 'Include this piece in the cutaway if its building floor leaves it out, even when the piece has collision.';
    input.onchange = () => listingClick();
    label.dataset.name = LISTING_WORDS;
    label.dataset.why = why;
    if (why) {
      label.classList.add('haswhy');
      label.title = why;
      label.insertAdjacentHTML('beforeend', '<svg class="i whymark" aria-hidden="true"><use href="#i-info"/></svg>');
    }
    label.onmouseenter = () => showWhy(label);
    input.onfocus = () => showWhy(label);
    rows.append(label);
  }
  // The tick clicked: every picked piece it is set for ticked, or unticked when all of them are, as one undo step.
  function listingClick() {
    const eligible = listingTargets(flagTargets().filter(t => !flagBlock(t.source))).filter(x => x.settable).map(x => x.t);
    if (!eligible.length) { flagsPanel(); return; }
    const on = !eligible.every(t => t.roots[0]?.userData.hidesWithFloor);
    const before = new Map(eligible.map(t => [t.key, Boolean(t.roots[0]?.userData.hidesWithFloor)]));
    const set = value => { for (const t of eligible) for (const r of t.roots) r.userData.hidesWithFloor = value(t); };
    gizmo.record({ label: 'Change flags', redo: () => { set(() => on); flagsChanged(); }, undo: () => { set(t => before.get(t.key)); flagsChanged(); } });
  }
  // What a click on a row asks for, from the picked pieces' states: on, or off when all of them have it on; and off
  // when all of them close their tile (a Floor that is off already and takes the tile's floor too: the click opens the
  // tile, the next one makes the piece a floor).
  const flagWant = states => !(states.length > 0 && (states.every(x => x === 'on') || states.every(x => x === 'closed')));
  // A click on a row: every picked piece that has the role set to what the click asks for (flagWant).
  function flagClick(role) {
    const usable = flagTargets().filter(t => !flagBlock(t.source));
    const views = new Map(usable.map(t => [t.key, flagView(t)]));
    const eligible = usable.filter(t => views.get(t.key).plan.after[role] !== 'n/a');
    if (!eligible.length) { flagsPanel(); return; }
    applyFlags(eligible, { [role]: flagWant(eligible.map(t => views.get(t.key).plan.after[role])) });
  }
  // A change ({role: on}) made to these actors as one undo step, after asking where a prop's pathing gate would change a
  // half-on role (`resolve`: the answer, {actor key: {role: on}}).
  function applyFlags(targets, change, resolve = new Map()) {
    const c = flagContract(), next = new Map(), conflicts = new Map();
    for (const t of targets) {
      const request = { ...(t.roots[0]?.userData.flags ?? {}), ...change, ...(resolve.get(t.key) ?? {}) };
      // (planned on what the Build leaves of the piece with this request: its floor for low scenery gives way to Floor off)
      const v = flagView(t, request), p = v.plan;
      const open = Object.keys(p.conflicts);
      if (open.length) { conflicts.set(t.key, open); continue; }
      const n = normalizeFlags(c, v.cls, v.raw, request, v.assumed, v.collides);
      next.set(t.key, Object.keys(n).length ? n : null);
    }
    if (conflicts.size) { askFlags(targets, change, resolve, conflicts); return; }
    closeFlagAsk();
    commitFlags(targets, next);
  }
  function askFlags(targets, change, resolve, conflicts) {
    const c = flagContract(), roles = [...new Set([...conflicts.values()].flat())];
    const names = roles.map(r => c.labels[r]);
    const asked = Object.entries(change).map(([r, on]) => `${c.labels[r]} ${on ? 'on' : 'off'}`).join(' and ');
    flagAsk = { key: flagSelectionKey() };
    flagsPanel();
    const box = $('flagsAsk');
    box.replaceChildren();
    text(box, 'div', `${asked} opens the pathing gate (bIgnoreForPathing) of ${conflicts.size === 1 ? 'this prop' : plural(conflicts.size, 'prop')}. `
      + `${names.join(' and ')} ${roles.length === 1 ? 'is' : 'are'} partly on there and can't stay so: set ${roles.length === 1 ? 'it' : 'them'} too.`);
    const row = text(box, 'div', '', 'row');
    for (const on of [true, false]) {
      const b = text(row, 'button', `${roles.length === 1 ? names[0] : 'Them'} ${on ? 'on' : 'off'}`);
      b.type = 'button';
      b.onclick = () => {
        const more = new Map(resolve);
        for (const [key, open] of conflicts) more.set(key, { ...(more.get(key) ?? {}), ...Object.fromEntries(open.map(r => [r, on])) });
        applyFlags(targets, change, more);
      };
    }
    const cancel = text(row, 'button', 'Cancel');
    cancel.type = 'button';
    cancel.onclick = () => { closeFlagAsk(); flagsPanel(); };
    box.hidden = false;
    $('flagsBox').open = true;
    row.querySelector('button')?.focus();
  }
  // The actors' new requests (null: none) as one undo step; nothing when none changes.
  function commitFlags(targets, next) {
    const before = new Map(targets.map(t => [t.key, t.roots[0]?.userData.flags ?? null]));
    const changed = targets.filter(t => JSON.stringify(before.get(t.key)) !== JSON.stringify(next.get(t.key) ?? null));
    if (!changed.length) { flagsPanel(); return; }
    const set = values => { for (const t of changed) for (const r of t.roots) r.userData.flags = values.get(t.key) ? { ...values.get(t.key) } : null; };
    gizmo.record({ label: 'Change flags', redo: () => { set(next); flagsChanged(); }, undo: () => { set(before); flagsChanged(); } });
  }
  function flagsChanged() { if (selected && roots.get(selected)) select(selected, false, true); }
  function resetFlags() {
    const targets = flagTargets().filter(t => !flagBlock(t.source) && t.roots[0]?.userData.flags);
    closeFlagAsk();
    if (targets.length) commitFlags(targets, new Map());
  }

  // After an edit (the edit hub, edit_hub.js).
  onHub('edit', 'flags', () => { flagsPanel(); });
  // As a piece is picked (the edit hub's select runs): its flags chip among its chips.
  onHub('select-chips', 'flags', (chips, root) => { flagChip(chips, root); });

  return { flagContract, flagKey, flagSource, flagView, resetFlags };
}
