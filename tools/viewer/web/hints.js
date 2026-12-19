// The hint line under the view (refactor stage P9): one short line of what is going on, in one place. While a gizmo
// handle is held, what is moving and how to back out (dragHint, which the gizmo's dragging-changed calls); a short
// notice that goes after a moment (flashHint: copied, deleted, nothing to paste); and, with nothing else to say, how to
// place the piece being placed or box select's drag, or the asset view's Collision view and how to leave it
// (restingHint).
//
// A place mode (a piece, a spawn point or an EXALT part, a landing zone) shows as a banner: larger, its kind's icon,
// what a click places and how to stop, for as long as the mode lasts. A notice meanwhile shows under it and goes, the
// banner staying (editor_state.js placeBanner holds a spawn point's or a zone's words; a piece's come from `placing`).
//
// createHints takes `$` and the gizmo when app.js makes it (before the factories that are given the hints; nothing of
// it runs as the page loads). The notice's timer (hintTimer) is editor_state.js's: the keys and the areas' tools clear
// it too.
import { plural, text } from './dom_words.js';
import { logEvent } from './editor_log.js';
import { assetBoxes, assetBreaking, assetCollision, assetLightmap, assetOpen, assetTiles, assetTurn, assetWreck, tacticalOn, hintTimer, ownSet, pickTool, placeBanner, placing, setHintTimer, spawnPlacing, zonePlacing } from './editor_state.js';

const SVG = 'http://www.w3.org/2000/svg';

export function createHints({ $, gizmo }) {
  // While a gizmo handle is held: one short line on what is moving and how to back out.
  function dragHint(dragging) {
    const hint = $('dragHint');
    clearTimeout(hintTimer);
    if (!dragging) { restingHint(); return; }
    hint.hidden = false; hint.classList.remove('place');
    hint.replaceChildren(`${gizmo.mode === 'rotate' ? 'Rotating' : 'Moving'} ${plural(gizmo.selection().length, 'piece')} · `
      + `${ownSet.size ? 'the map\'s own building stays where it is (copy it instead) · ' : ''}`);
    text(hint, 'kbd', 'Esc'); hint.append(' cancels the drag');
  }
  // A short notice in the same place (copied, deleted, nothing to paste); it goes after a moment.
  // (its timer, hintTimer: editor_state.js)
  function flashHint(message) {
    logEvent('notice', { words: typeof message === 'string' ? message : message?.textContent ?? '' });
    if (gizmo.controls.dragging) return;
    const hint = $('dragHint'), mode = bannerNow();
    if (mode) banner(hint, mode, message);
    else { hint.classList.remove('place'); hint.replaceChildren(message); hint.hidden = false; }
    clearTimeout(hintTimer);
    setHintTimer(setTimeout(restingHint, 2500));
  }
  // The place mode on, {icon, words}, or null, in the order a click in the view takes them (app.js's pointerup): the
  // piece being placed, else a zone's or a spawn point's (placeBanner)
  function placeNow() {
    if (!placing) return placeBanner && (spawnPlacing || zonePlacing) ? placeBanner : null;
    const turned = placing.turns ? ` (turned ${placing.turns * 90}°)` : '';
    const floor = placing.clip.floor != null ? ' · a floor piece: Align to level (the piece panel) puts it on its levels' : '';
    return { icon: 'i-add', words: `Placing ${placing.clip.name}${turned}${floor} · click to place · R turns · Shift+click places more` };
  }
  // The banner to show, or null: the place mode on, but box select's drag before a spawn point's or a zone's mode,
  // notice or none (its own line says what a drag does)
  function bannerNow() {
    const mode = placeNow();
    return mode && (placing || !pickTool) ? mode : null;
  }
  // A place mode's banner: its icon, its words, Esc, and a notice under it while one shows
  function banner(hint, { icon, words }, note = null) {
    hint.hidden = false; hint.classList.add('place');
    hint.replaceChildren();
    const line = text(hint, 'div', '', 'placeline');
    const svg = document.createElementNS(SVG, 'svg'), use = document.createElementNS(SVG, 'use');
    svg.setAttribute('class', 'i'); svg.setAttribute('aria-hidden', 'true'); use.setAttribute('href', `#${icon}`); svg.append(use);
    line.append(svg);
    const say = text(line, 'span', `${words} · `);
    text(say, 'kbd', 'Esc'); say.append(' stops');
    if (note) text(hint, 'div', '', 'placenote').append(note);
  }
  // With nothing else to say: the place mode's banner, box select's drag, or nothing.
  function restingHint() {
    const hint = $('dragHint'), mode = bannerNow();
    if (mode) { banner(hint, mode); return; }
    hint.classList.remove('place');
    if (tacticalOn) { hint.hidden = false; hint.replaceChildren($('tacRoute').hidden ? 'Ctrl+wheel for floors · Alt+wheel on a marker for height · Esc backs out'
      : 'Pick a start and destination · Blue for move, yellow for dash · Esc backs out'); return; }
    if (assetOpen && assetCollision) {
      hint.hidden = false; hint.replaceChildren('Collision view · what the game collides with · ');
      // (its own boxes: picked by a click, the picked one's controls: asset_boxes.js)
      if (assetBoxes?.picked != null) {
        hint.append(`box ${assetBoxes.picked + 1}: `); text(hint, 'kbd', 'G'); hint.append(' moves, '); text(hint, 'kbd', 'R');
        hint.append(' turns, '); text(hint, 'kbd', 'H'); hint.append(' sizes it, '); text(hint, 'kbd', 'Delete'); hint.append(' · ');
        text(hint, 'kbd', 'Esc'); hint.append(' lets it go · ');
      } else if (assetBoxes?.count) hint.append('click a box to pick it · ');
      text(hint, 'kbd', 'Shift+N'); hint.append(' back to Normal');
      return;
    }
    // (the Tiles view: a forecast, at the turn R steps: asset_tiles_view.js)
    if (assetOpen && assetTiles) {
      hint.hidden = false; hint.replaceChildren(`Tiles view · a forecast of one placement, turned ${['0°', '90°', '180°', '270°'][assetTurn]} · `);
      text(hint, 'kbd', 'R'); hint.append(' turns it · ');
      text(hint, 'kbd', 'Shift+N'); hint.append(' back to Normal');
      return;
    }
    // (the Lightmap view: the Build's chart layout at the density chosen: asset_lightmap_view.js)
    if (assetOpen && assetLightmap) {
      hint.hidden = false; hint.replaceChildren('Lightmap view · a checker cell a texel, red lines where a chart ends · ');
      text(hint, 'kbd', 'Shift+N'); hint.append(' back to Normal');
      return;
    }
    // (the Wreck view: the model's own offset to its wreck, moved, turned and sized with the view's gizmo: asset_wreck_view.js)
    if (assetOpen && assetWreck) {
      hint.hidden = false; hint.replaceChildren('Wreck view · the wreck over the whole model, pivot on pivot · ');
      text(hint, 'kbd', 'G'); hint.append(' moves, '); text(hint, 'kbd', 'R'); hint.append(' turns, '); text(hint, 'kbd', 'H');
      hint.append(' sizes it against this model only · '); text(hint, 'kbd', 'Shift+N'); hint.append(' back to Normal');
      return;
    }
    // (the Breaking fold open on a model that breaks: its blast's ring, and Play: asset_breaking.js)
    if (assetOpen && assetBreaking) {
      hint.hidden = false; hint.replaceChildren(`Breaking${assetBreaking.ring ? ': the blast\'s reach is the ring on the tiles' : ''} · `);
      text(hint, 'kbd', 'Space'); hint.append(' plays the break');
      return;
    }
    if (pickTool) {
      hint.hidden = false; hint.replaceChildren('Box select: drag over the ground, around the pieces to take · ');
      text(hint, 'kbd', 'Esc'); hint.append(' cancels');
      return;
    }
    hint.hidden = true;
  }

  return { dragHint, flashHint, restingHint };
}
