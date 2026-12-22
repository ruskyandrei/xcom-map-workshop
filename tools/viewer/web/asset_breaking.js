// The asset view's Breaking fold (the asset library plan, 32.1 and 32.8; mock design 7A, with section 40's answers;
// stage B2; contracts 27h): a model's own break, set on its asset and saved with its Save as the other folds' edits are,
// each change one undo step of the asset's edit.
// - What is left: Stays whole, Breaks and leaves nothing, Breaks and leaves a wreck. The wreck is picked from a
//   pop-over of the user's models beside the panel (a search, cards as the Assets side draws them); a model that can't
//   be its wreck (this model, one that breaks itself) is dimmed with the store's reason and is not picked. Every rule
//   is the server's (asset_breaks.py, asked through asset_break_page.py): what it would refuse at a save is said before
//   it, with the remedy, and a model that is another's wreck says so before it is set to break.
// - Hit points a placement starts with; the Effect (a list of the presets this editor offers, each with what it adds to
//   a map, and no row while it offers none: break_presets.py OFFERED, so a preset switched on there is listed here with
//   no change to the page; no other preset is named, but one the record already names, kept in its own row with what the
//   Build does with it, to be changed); the Blast (its offered presets with reach in tiles and damage, the
//   burns-first tick, a warning that never refuses, and its ring on the stage's tiles while the fold is open: blast_ring.js
//   in the stylesheet's ember); the baked shadow (Kept, as the game's props, or None). The blast rows are this model's
//   (the server's, on its collision box: the small blast counted from its sides stands at the box's middle with its
//   radius, stage B3), the draft's collision asked for with each check, so no rule of the Build's is kept here.
// - Play (Space): the break as the game plays it, on the stage: the model gone, its wreck in its place, the effect's and
//   the blast's particle systems drawn where the open map's export has them (effects_wiring.js ghostLikeness), the ring
//   spreading; what the page can't draw is said in words.
// - The Wreck view (asset_wreck_view.js, Shift+K) lines the wreck up; the Weight section gains the wreck's and the
//   presets' share of a map.
// The rules are asset_breaks_rules.js's. createAssetBreaking takes what it needs of asset_view.js as one argument object.
import * as THREE from 'three';
import { call } from './api.js';
import { listModels, modelWeight } from './asset_api.js';
import { HIT_POINTS_TIP, LEFT, LEFT_TIPS, LEFT_WORDS, SHADOW_CHOICES, SHADOW_TIPS, blastWarning, burnsOf, foldValue, hitPointsTyped,
         leftOf, leftOutWords, presetLists, presetRowShown, presetsWeight, ringsOf, shadowOf, tilesReached, tilesWords, withBlast, withBurns, withEffect, withHitPoints, withLeft,
         withShadow, withWreck } from './asset_breaks_rules.js';
import { makeBlastRing } from './blast_ring.js';
import { createWreckView } from './asset_wreck_view.js';
import { mb } from './asset_words.js';
import { modelLine } from './models_tab.js';
import { assetWreck, data, setAssetBreaking } from './editor_state.js';

const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };
const P = (x, y, z) => new THREE.Vector3(x, z, y);
const PLAY_MS = 3600, BURN_MS = 1400;

export function createAssetBreaking({ $, alongLine, camera, controls, edit, fade, flashHint, fold, ghostLikeness, holder, leaveOthers, lightButton,
                                      models, now, parent, picked, pictureOf, previewGroup, projector, render, renderer, restingHint, segOf, stage,
                                      viewport, world }) {
  let choices = null, choicesOf = null, check = null, checkKey = null, checkTimer = null, open = false;
  let ring = null, ringKey = '', play = null, pop = null, wreckWeight = null, wreckWeightOf = null;
  const wreck = createWreckView({ $, alongLine, camera, controls, edit, fade, flashHint, holder, leaveOthers, lightButton, models, now, parent, picked,
                                  previewGroup, projector, render, renderer, restingHint, stage, viewport, world,
                                  // (on, its ring and Play stand aside; off, the ring comes back while the fold is open)
                                  changed: () => { if (play) stopPlay(); drawRing(); } });
  const breaksNow = () => now()?.edit.breaks ?? null;
  // (a blast's row on this model: on the draft's collision where its check answered with one, else on the saved one)
  const rowsOf = kind => (kind === 'blast' && check?.blasts ? check.blasts : choices?.[kind === 'effect' ? 'effects' : 'blasts']) ?? [];
  const rowOf = (kind, name) => rowsOf(kind).find(r => r.name === name) ?? null;
  // (a preset this editor offers, or null: one it does not offer the Build leaves out, so no ring or Play shows it)
  const offeredRow = (kind, name) => { const r = name ? rowOf(kind, name) : null; return r?.offered ? r : null; };
  const said = (label, words) => flashHint(words ? `${label}: ${words}` : label);

  // ---- what the server says: the choices for this model, and the draft's check
  async function ask() {
    const s = now();
    if (!s) return;
    const aid = s.aid, token = choicesOf = {};
    try { choices = await call('GET', `/assets/models/${encodeURIComponent(aid)}/breaks.json`, undefined, { init: { cache: 'no-store' } }); }
    catch (e) { choices = { error: e.message }; }
    if (choicesOf !== token || now()?.aid !== aid) return;
    drawRing(); render();
  }
  // (the draft's breaks checked as a save would check them: what it would refuse, said before the save)
  function checkDraft() {
    const s = now();
    if (!s) return;
    const key = `${s.aid}|${JSON.stringify(s.edit.breaks ?? null)}|${JSON.stringify(s.edit.collision ?? null)}`;
    if (key === checkKey) return;
    clearTimeout(checkTimer);
    checkTimer = setTimeout(async () => {
      checkKey = key;
      let answer;
      // (with the draft's collision: its blasts where the Build would put them on it)
      try { answer = await call('POST', `/assets/models/${encodeURIComponent(s.aid)}/breaks.json`, { breaks: s.edit.breaks ?? null, ...(s.edit.collision ? { collision: s.edit.collision } : {}) }); }
      catch (e) { answer = { ok: false, problem: { code: 'unanswered', words: `It could not be checked: ${e.message}` }, notes: [] }; }
      if (checkKey !== key) return;
      check = answer;
      drawRing(false);            // (its rows' ring; the hint line said again only if a ring came or went)
      render();
    }, 120);
  }
  function wreckWeightFor() {
    const b = breaksNow(), wid = leftOf(b) === 'wreck' ? b.wreck.asset : null;
    if (wid === wreckWeightOf) return;
    wreckWeightOf = wid; wreckWeight = null;
    if (wid) modelWeight(wid).then(w => { if (wreckWeightOf === wid) { wreckWeight = w; render(); } }, () => null);
  }

  // ---- the ring on the stage's tiles, while the fold is open (and while Play plays)
  function drawRing(rest = true) {
    const b = breaksNow(), row = offeredRow('blast', b?.blast), had = Boolean(ring);
    const shown = Boolean(row?.blasts) && (open || Boolean(play)) && !assetWreck;
    const key = shown ? `${b.blast}|${open}|${JSON.stringify(row.blasts)}` : '';
    if (key !== ringKey) {
      if (ring) { ring.removeFromParent(); ring.dispose(); ring = null; }
      ringKey = key;
      if (shown) { const rings = ringsOf(row); ring = makeBlastRing(rings, { tiles: tilesReached(rings) }); parent.add(ring); }
    }
    setAssetBreaking(open && b && now() ? { ring: Boolean(ring) } : null);
    if (rest || had !== Boolean(ring)) restingHint();
  }

  // ---- Play: the break on the stage
  function canPlay() { return Boolean(now()) && Boolean(breaksNow()) && !assetWreck; }
  const systemKey = path => Object.keys(data?.effectSystems ?? {}).find(k => k.endsWith(`|${path}`)) ?? null;
  function likeness(path, at) {
    const key = systemKey(path);
    if (!key || !ghostLikeness) return false;
    const h = new THREE.Group(); h.position.copy(at); stage.add(h); h.updateMatrixWorld(true);
    ghostLikeness(h, { kind: 'effect', system: key, scale: [1, 1, 1] });
    if (!h.children.length) { stage.remove(h); return false; }
    play.holders.push(h);
    return true;
  }
  function startPlay() {
    if (!canPlay()) { flashHint(now() ? 'Play: the model stays whole, so nothing happens when it is hit. Pick what is left of it first' : 'Open a model first'); return; }
    stopPlay();
    const b = breaksNow(), effect = offeredRow('effect', b.effect), blast = offeredRow('blast', b.blast);
    const burns = burnsOf(b, blast), box = now().record.facts.box;
    const foot = P((box[0] + box[3]) / 2, (box[1] + box[4]) / 2, box[2]), middle = P((box[0] + box[3]) / 2, (box[1] + box[4]) / 2, (box[2] + box[5]) / 2);
    play = { started: performance.now(), burns, broke: false, holders: [], effect, blast, foot, middle, drawn: [], words: [] };
    if (burns && blast?.burnSystem) { if (likeness(blast.burnSystem, middle)) play.drawn.push('its fire'); else play.words.push('its fire'); }
    if (!burns) breakNow();
    else flashHint(`Play: it burns a turn first${play.drawn.length ? '' : ' (its fire is not drawn here: the open map has no picture of it)'}, then it breaks`);
    drawRing();
    const parts = [b.wreck ? 'the model goes and its wreck stands in its place' : 'the model goes and leaves nothing'];
    setTimeout(() => {
      if (!play) return;
      const drawnWords = play.drawn.length ? `; drawn: ${play.drawn.join(' and ')}` : '';
      const notDrawn = play.words.length ? `; not drawn here (the open map has no picture of it): ${play.words.join(' and ')}` : '';
      flashHint(`Play: ${burns ? 'it burns a turn, then ' : ''}${parts[0]}${drawnWords}${notDrawn}`);
    }, burns ? BURN_MS + 20 : 20);
  }
  function breakNow() {
    if (!play || play.broke) return;
    play.broke = true; play.brokeAt = performance.now();
    for (const h of play.holders) stage.remove(h);
    play.holders = [];
    holder.visible = false;
    wreck.playing(true);
    for (const system of play.effect?.systems ?? []) {
      if (likeness(system, play.foot)) play.drawn.push(play.effect.label.toLowerCase()); else play.words.push(play.effect.label.toLowerCase());
    }
    if (play.blast?.system) { if (likeness(play.blast.system, play.middle)) play.drawn.push(`the ${play.blast.name} blast`); else play.words.push(`the ${play.blast.name} blast`); }
    play.drawn = [...new Set(play.drawn)]; play.words = [...new Set(play.words)].filter(w => !play.drawn.includes(w));
  }
  function stopPlay() {
    if (!play) return;
    for (const h of play.holders) stage.remove(h);
    play = null;
    holder.visible = true;
    wreck.playing(false);
    if (ring) ring.scale.setScalar(1);
    drawRing();
  }
  function stepPlay() {
    if (!play) return;
    const t = performance.now() - play.started;
    if (play.burns && !play.broke && t >= BURN_MS) breakNow();
    if (ring && play.broke) { const k = Math.min(1, (performance.now() - play.brokeAt) / 600); ring.scale.setScalar(0.15 + 0.85 * k); }
    if (t >= PLAY_MS + (play.burns ? BURN_MS : 0)) stopPlay();
  }

  // ---- the wreck's pop-over: the user's models as cards, those that can't be its wreck dimmed with the reason
  function closePop() { if (pop) { pop.remove(); pop = null; document.removeEventListener('pointerdown', outside, true); } }
  const outside = e => { if (pop && !pop.contains(e.target) && !e.target.closest?.('.wreckrow, .breakleft')) closePop(); };
  async function openPop(anchor) {
    const s = now();
    if (!s || s.readOnly) return;
    closePop();
    pop = el('div', { className: 'panel popover wreckpop', role: 'dialog' });
    pop.setAttribute('aria-label', `A wreck for ${s.edit.name}`);
    const search = el('input', { type: 'search', className: 'taginput wrecksearch', placeholder: 'Search your models' });
    search.setAttribute('aria-label', 'Search your models');
    const cards = el('div', { className: 'minicards' }, el('p', { className: 'lightnote', textContent: 'Reading your models…' }));
    const close = el('button', { type: 'button', className: 'icon chipx', textContent: '×', title: 'Close (Esc)' });
    close.onclick = closePop;
    pop.append(el('h4', {}, `A wreck for ${s.edit.name}`, el('small', { textContent: 'models of yours' }), close), search, cards,
      el('p', { className: 'lightnote', textContent: 'A wreck is a model that stays whole; one wreck can serve several models. Import a new one on the Open window\'s Assets side.' }));
    pop.onkeydown = e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closePop(); } e.stopPropagation(); };
    document.body.append(pop);
    place(anchor);
    document.addEventListener('pointerdown', outside, true);
    search.focus();
    let listing = [];
    try { listing = (await listModels()).models ?? []; } catch (e) { cards.replaceChildren(el('p', { className: 'lightnote warn', textContent: `Your models could not be read: ${e.message}` })); return; }
    if (!choices || choices.error) await ask();
    const draw = () => {
      if (!pop) return;
      const words = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      const shown = listing.filter(m => words.every(w => `${m.name ?? ''} ${(m.tags ?? []).join(' ')} ${m.id}`.toLowerCase().includes(w)));
      const current = breaksNow()?.wreck?.asset ?? null;
      cards.replaceChildren(...shown.map(m => card(m, current)));
      if (!shown.length) cards.append(el('p', { className: 'lightnote', textContent: listing.length ? 'No model of yours has those words' : 'You have no other model yet' }));
    };
    search.oninput = draw;
    draw();
    place(anchor);
  }
  function card(m, current) {
    const verdict = choices?.wrecks?.[m.id] ?? (m.state === 'ok' ? { ok: true } : { ok: false, short: 'can\'t be read', words: m.error });
    const item = el('button', { type: 'button', className: `minicard${m.id === current ? ' on' : ''}${verdict.ok ? '' : ' off'}`, disabled: !verdict.ok });
    const picture = m.state === 'ok' ? pictureOf(m) : el('span', { className: 'newart' });
    picture.classList.add('thumb');
    item.append(picture, el('strong', { textContent: m.name ?? m.id }), el('small', { textContent: verdict.ok ? (m.state === 'ok' ? modelLine(m).split(' · ')[0] : '') : verdict.short }));
    item.title = verdict.ok ? `${m.name}: ${modelLine(m)}` : `${m.name}: ${verdict.words}`;
    item.dataset.id = m.id;
    item.onclick = () => {
      if (!verdict.ok) return;
      const hp = choices?.hitPoints?.default ?? 90;
      edit(x => ({ ...x, breaks: withWreck(x.breaks, { asset: m.id, revision: m.revision ?? 1 }, hp) }), null);
      said('Its wreck', `${m.name}, standing in its place pivot on pivot (the Wreck view, Shift+K, lines it up)`);
      closePop();
    };
    return item;
  }
  // (beside the panel, level with what opened it, kept inside the window as its cards come)
  function place(anchor) {
    if (!pop) return;
    const panel = $('assetPanel').getBoundingClientRect(), a = anchor?.getBoundingClientRect?.() ?? panel;
    const width = Math.min(300, Math.max(220, panel.left - 24));
    pop.style.position = 'fixed'; pop.style.width = `${width}px`;
    pop.style.left = `${Math.max(8, panel.left - width - 10)}px`;
    pop.style.maxHeight = `${window.innerHeight - 72}px`;
    const height = pop.getBoundingClientRect().height;
    pop.style.top = `${Math.max(56, Math.min(a.top - 40, window.innerHeight - height - 12))}px`;
  }

  // ---- the fold
  function wreckCounts({ whole, wreck: broken }) {
    if (!whole || !broken) return [el('dl', { className: 'coverwords' },
      ...wreck.cover().flatMap(c => [el('dt', { textContent: c.head }), el('dd', { textContent: c.text })]))];
    const stats = [['Full', 'filled'], ['Partial', 'partly'], ['Cover', 'covered'], ['High sides', 'high'], ['Low sides', 'low'], ['Standable', 'floors']];
    const row = (...values) => el('tr', {}, ...values.map(textContent => el('td', { textContent })));
    return [el('table', { className: 'wreckcounts' }, row('Tiles', 'Intact', 'Wreck'),
      ...stats.map(([name, key]) => row(name, whole[key] ?? 0, broken[key] ?? 0)))];
  }

  function foldOf(e, readOnly) {
    const b = e.breaks ?? null, left = leftOf(b), refusal = choices?.refusal ?? null;
    const hp = choices?.hitPoints?.default ?? 90;
    const body = [];
    // what is left, and Play (as mock 7A: one list; a wreck is chosen from the pop-over, so the list says it only once
    // one is picked)
    const leftList = el('select', { className: 'breakselect breakleft', disabled: readOnly, title: LEFT_TIPS[left] });
    for (const v of LEFT) {
      const blocked = v !== 'whole' && left === 'whole' && Boolean(refusal);
      leftList.append(el('option', { value: v, textContent: LEFT_WORDS[v], disabled: blocked, title: blocked ? refusal.words : LEFT_TIPS[v] }));
    }
    leftList.value = left;
    leftList.onchange = () => {
      const v = leftList.value;
      if (v === 'wreck') { leftList.value = left; void openPop(leftList); return; }
      edit(x => ({ ...x, breaks: withLeft(x.breaks, v, hp) }), null);
      said(LEFT_WORDS[v], v === 'whole' ? 'no hit points, nothing happens when it is hit' : 'it is gone when it breaks, its tiles freed');
    };
    const playButton = el('button', { type: 'button', className: 'labelled playbreak', innerHTML: '<svg class="i"><use href="#i-play"/></svg><span>Preview break</span>',
                                      title: assetWreck ? 'Return to Normal for a local break preview' : 'Preview the break on this stage (Space)',
                                      disabled: left === 'whole' || assetWreck });
    playButton.onclick = () => startPlay();
    if (!assetWreck) body.push(el('div', { className: 'row breakrow' }, leftList));
    if (refusal && left === 'whole') body.push(el('div', { className: 'flagsask', textContent: refusal.words }));
    if (choices?.error) body.push(el('p', { className: 'lightnote warn', textContent: `What it can break into could not be read: ${choices.error}` }));
    if (left !== 'whole') {
      // its wreck
      if (left === 'wreck') {
        const w = b.wreck.asset, users = check?.wreck?.id === w ? check.wreck.users.length : null;
        const sw = el('span', { className: 'sw' });
        const listed = { id: w, digest: null, state: 'ok' };
        const entry = models.recordOf?.(w);
        if (entry) { listed.digest = entry.digest; sw.append(pictureOf({ ...listed, name: entry.name })); }
        const choose = el('button', { type: 'button', textContent: 'Choose…', disabled: readOnly, title: 'Pick another of your models as its wreck' });
        choose.onclick = () => void openPop(choose);
        body.push(el('div', { className: 'wreckrow' }, sw,
          el('span', {}, el('strong', { textContent: entry?.name ?? check?.wreck?.name ?? w }),
             el('small', { textContent: users > 1 ? `the wreck of ${users} models` : 'its wreck, standing pivot on pivot' })), choose));
        // (the Wreck view's way in from here, beside its row of the Views list)
        if (assetWreck) {
          const view = wreck.info();
          const outline = el('input', { type: 'checkbox', checked: view.outlineOn });
          outline.onchange = () => $('wreckOutline').click();
          const tiles = segOf([['none', 'Neither'], ['whole', 'Intact'], ['wreck', 'Wreck']], view.tilesOf,
            option => $('wreckTilesOf').querySelector(`[data-of="${option}"]`).click());
          const tools = [['translate', 'Move', 'G'], ['rotate', 'Rotate', 'R'], ['size', 'Size', 'H']];
          body.push(el('label', { className: 'check' }, outline, 'Outline intact model'),
            el('div', { className: 'lightnote', textContent: 'Show tiles for' }), tiles,
            el('div', { className: 'row' }, ...tools.map(([mode, label, key]) => el('button', {
              type: 'button', textContent: label, title: `${label} wreck (${key})`, disabled: readOnly,
              onclick: () => wreck.setMode(mode) }, el('kbd', { textContent: key })))),
            el('strong', { textContent: 'Tile forecast' }), ...wreckCounts(view.forecasts),
            el('p', { className: 'lightnote', textContent: 'Uses saved collision. Build checks the game’s own collision.' }));
        } else body.push(el('div', { className: 'row breakplay' },
          el('button', { type: 'button', textContent: 'Line up wreck', title: 'Move, turn or size the wreck against the intact model (Shift+K)', onclick: () => wreck.setOn(true) })));
      }
      if (check && !check.ok && check.problem) body.push(el('div', { className: 'flagsask', textContent: check.problem.words }));
      for (const note of check?.notes ?? []) body.push(el('p', { className: 'lightnote warn', textContent: `${note.words[0].toUpperCase()}${note.words.slice(1)}.` }));
      if (assetWreck) {
        body.push(el('div', { className: 'row' }, playButton, el('span', { textContent: `${b.hitPoints} HP` })));
        return fold('Wreck', '', false, ...body);
      }
      // hit points
      const input = el('input', { type: 'number', min: 1, max: choices?.hitPoints?.most ?? 2147483647, step: 1, value: String(b.hitPoints), className: 'glowinput hpinput',
                                  disabled: readOnly, title: HIT_POINTS_TIP });
      input.setAttribute('aria-label', 'Hit points a placement starts with');
      input.onchange = () => {
        const v = hitPointsTyped(input.value, choices?.hitPoints?.most);
        if (v == null) { flashHint(`Hit points are a whole number from 1 to ${(choices?.hitPoints?.most ?? 2147483647).toLocaleString('en-GB')}: ${b.hitPoints} kept`); render(); return; }
        if (v === b.hitPoints) return;
        edit(x => ({ ...x, breaks: withHitPoints(x.breaks, v) }), null);
        said('Hit points', `${v.toLocaleString('en-GB')}: a placement starts with them, unless its own Durability says otherwise`);
      };
      input.onkeydown = ev => { if (ev.key === 'Enter') { ev.preventDefault(); input.blur(); } };
      body.push(el('div', { className: 'row hprow', title: HIT_POINTS_TIP },
                   el('span', { className: 'hplabel', textContent: 'Hit points' }), input));
      // the effect: a list of the presets this editor offers (no row while it offers none and the record names none);
      // one the record names that it does not offer is kept in the list, said with what the Build does with it
      const effects = presetLists(choices?.effects, b.effect ?? null);
      if (presetRowShown(effects)) {
        const select = el('select', { className: 'breakselect breakeffect', disabled: readOnly });
        select.setAttribute('aria-label', 'Effect');
        select.append(new Option('None', ''));
        for (const r of effects.offered) {
          const o = new Option(`${r.label} · +${mb(r.disk)} a map`, r.name); o.title = r.words; select.append(o);
        }
        if (effects.chosen && !effects.chosen.offered) {
          const o = new Option(`${effects.chosen.label} (left out by the Build)`, effects.chosen.name); o.disabled = true; select.append(o);
        }
        select.value = b.effect ?? '';
        select.onchange = () => {
          const name = select.value || null;
          edit(x => ({ ...x, breaks: withEffect(x.breaks, name) }), null);
          said('Effect', name ? rowOf('effect', name)?.words : 'none');
          select.blur();
        };
        body.push(el('div', { className: 'row glowrow' }, el('span', { className: 'lightnote', textContent: 'Effect' }), select));
        if (effects.chosen) {
          body.push(el('p', { className: `lightnote${effects.chosen.offered ? '' : ' warn'}`, textContent: effects.chosen.offered
            ? `${effects.chosen.words[0].toUpperCase()}${effects.chosen.words.slice(1)}: about ${mb(effects.chosen.disk)} more on a map's disk where the map lacks it.`
            : leftOutWords('effect', effects.chosen, effects.offered.length > 0) }));
        }
      }
      // the blast: the presets offered with reach and damage, burns first, its warning and its ring (no row while none
      // is offered and the record names none)
      const blasts = presetLists(rowsOf('blast'), b.blast ?? null);
      if (presetRowShown(blasts)) {
        const shown = [{ name: null, label: 'None' }, ...blasts.offered, ...(blasts.chosen && !blasts.chosen.offered ? [blasts.chosen] : [])];
        const blastSeg = el('div', { className: 'seg blastseg' }, ...shown.map(r => {
          const on = (b.blast ?? null) === r.name, leftOut = Boolean(r.name) && !r.offered;
          const button = el('button', { type: 'button', className: on ? 'on' : '', disabled: readOnly || leftOut,
                                        title: leftOut ? 'Left out by the Build: this editor does not offer it' : r.words ?? 'No blast when it breaks' },
            el('span', { textContent: r.label }));
          button.dataset.blast = r.name ?? '';
          button.setAttribute('aria-pressed', String(on));
          button.onclick = () => {
            if (on) return;
            edit(x => ({ ...x, breaks: withBlast(x.breaks, r.name) }), null);
            said('Blast', r.name ? `${r.label}: ${tilesWords(r.radius)}, ${r.damage} damage` : 'none');
          };
          return button;
        }));
        body.push(el('div', { className: 'blasthead', textContent: 'Blast' }), blastSeg);
        if (blasts.chosen && !blasts.chosen.offered) {
          body.push(el('p', { className: 'lightnote warn', textContent: leftOutWords('blast', blasts.chosen, blasts.offered.length > 0) }));
        }
      }
      const row = blasts.chosen?.offered ? blasts.chosen : null;
      if (row) {
        const burns = burnsOf(b, row);
        const tick = el('input', { type: 'checkbox', checked: burns, disabled: readOnly });
        tick.onchange = () => {
          edit(x => ({ ...x, breaks: withBurns(x.breaks, tick.checked, row) }), null);
          said('Burns first', tick.checked ? 'it catches fire and explodes a turn later, as a car does' : 'it explodes as soon as it breaks');
        };
        body.push(el('p', { className: 'lightnote', textContent: `Radius · ${tilesWords(row.radius)} · ${row.damage} HP damage` }),
                  el('label', { className: 'check', title: 'As the game\'s cars: on fire for a turn, then the blast' }, tick, ' Burns first, then explodes a turn later'),
                  el('div', { className: 'flagsask blast', textContent: blastWarning(row, burns) }),
                  el('div', { className: 'blastkey' }, el('i'), 'the blast\'s reach: its ring, and the tiles whose middles it reaches'));
      }
      // the baked shadow
      const shadow = shadowOf(b);
      body.push(el('div', { className: 'blasthead' }, el('span', { textContent: 'Baked shadow' })),
        segOf(SHADOW_CHOICES.map(([v, label]) => [v, label, SHADOW_TIPS[v]]), shadow, v => {
          edit(x => ({ ...x, breaks: withShadow(x.breaks, v) }), null);
          said('Baked shadow', v === 'none' ? choices?.shadows?.none : choices?.shadows?.kept);
        }, readOnly),
        el('p', { className: 'lightnote', textContent: shadow === 'none'
          ? 'No baked shadow before or after breaking.' : 'The baked shadow remains after breaking.' }));
    }
    body.push(el('div', { className: 'row breakplay' }, playButton));
    const d = fold('Breaking', foldValue(b, (kind, name) => Boolean(offeredRow(kind, name))), open, ...body);
    d.classList.add('breakfold');
    d.title = (check?.ok && check.words?.length ? check.words : now()?.record.breaksWords ?? []).join(' ');
    d.addEventListener('toggle', () => { if (open !== d.open) { open = d.open; drawRing(); } });
    return d;
  }
  /** The Weight section's rows of the break: the wreck's, and the presets' (once a map, where the map lacks them). */
  function weightPart() {
    const b = breaksNow();
    if (!b) return [];
    const rows = [];
    if (leftOf(b) === 'wreck') {
      const name = models.recordOf?.(b.wreck.asset)?.name ?? b.wreck.asset;
      rows.push(wreckWeight ? `Its wreck, ${name}: ${mb(wreckWeight.disk)} on disk, about ${mb(wreckWeight.memory)} of memory, once a map (and a mesh at each size it is placed at)`
        : `Its wreck, ${name}: working out what it adds…`);
    }
    const presets = presetsWeight(b, choices?.effects, choices?.blasts, choices?.bring);
    if (presets.paths.length) rows.push(`Its effect and blast: up to ${mb(presets.disk)} on disk and ${mb(presets.bytes)} of memory, once a map, where the map does not hold them already`);
    return rows.map(t => el('p', { className: 'lightnote breakweight', textContent: t }));
  }

  return {
    wreck,
    fold: foldOf, weightPart,
    /** A model opened or read again: what the server says of it asked, the wreck drawn. */
    loaded() { stopPlay(); closePop(); open = Boolean(now()?.open?.Breaking); choices = null; check = null; checkKey = null; wreckWeightOf = undefined; ask(); checkDraft(); wreckWeightFor(); wreck.reloaded(); void wreck.sync(); drawRing(); },
    /** The edit changed (an edit, undo or redo): checked again, the ring and the wreck drawn again. */
    changed() { if (play) stopPlay(); checkDraft(); wreckWeightFor(); void wreck.sync(); drawRing(); },
    closed() { stopPlay(); closePop(); wreck.closed(); if (ring) { ring.removeFromParent(); ring.dispose(); ring = null; } ringKey = ''; open = false; choices = null; check = null; setAssetBreaking(null); },
    tick() { stepPlay(); wreck.tick(); },
    play: startPlay, canPlay,
    get playing() { return Boolean(play); },
    get open() { return open; },
    cancel() { if (pop) { closePop(); return true; } if (play) { stopPlay(); return true; } return wreck.cancel(); },
    info: () => {
      const b = breaksNow();
      return { left: leftOf(b), breaks: b ? structuredClone(b) : null, open, choices: choices ? { refusal: choices.refusal, error: choices.error ?? null,
               effects: (choices.effects ?? []).map(r => ({ name: r.name, offered: r.offered })), blasts: (choices.blasts ?? []).map(r => ({ name: r.name, offered: r.offered })),
               wrecks: choices.wrecks ?? {} } : null,
               check: check ? { ok: check.ok, problem: check.problem, notes: check.notes } : null,
               ring: ring ? { rings: ring.userData.rings, tiles: ring.userData.tiles, tileList: ring.userData.tileList } : null,
               footprint: check?.footprint ?? choices?.footprint ?? null,
               popover: pop ? { open: true, cards: [...pop.querySelectorAll('.minicard')].map(c => ({ id: c.dataset.id, off: c.disabled, on: c.classList.contains('on'), small: c.querySelector('small')?.textContent ?? '' })) } : null,
               play: play ? { broke: play.broke, drawn: play.drawn, words: play.words } : null,
               weight: wreckWeight ? { disk: wreckWeight.disk, memory: wreckWeight.memory } : null,
               wreckView: wreck.info() };
    },
  };
}
