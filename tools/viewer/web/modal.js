// Every dialog of the page (a `.modal`) holds the keyboard while it is open (review finding 11): Tab and Shift+Tab go
// round its own controls, from the last back to the first; a dialog that opens without taking the focus is given it;
// and when it closes the focus goes back to where it was. Each dialog keeps its own keys. The Open window's two
// card grids share theirs here. A dialog with its own Tab order gives it here (tabOrder). The editor's shortcuts
// ask modalOpen() (a dialog open, or the made pieces' look picker) and take no keys while one is.
import { lookPicker } from './editor_state.js';
import { logEvent } from './editor_log.js';

const orders = new WeakMap();      // a dialog's root -> (event, stops) => the control Tab goes to (undefined: round)

/** The controls Tab stops at in `root`, in order: drawn, enabled and not taken out of the order. */
export function tabStops(root) {
  return [...root.querySelectorAll('a[href], button, input, select, textarea, summary, [tabindex]')]
    .filter(el => !el.disabled && el.tabIndex >= 0 && !el.closest('[hidden], details:not([open]) > :not(summary)')
      && el.getClientRects().length > 0);
}
/** The control after (Shift: before) the one with the focus among `stops`, round from the last to the first; the
 * first (Shift: the last) when the focus is on none of them. */
export function nextStop(e, stops) {
  if (!stops.length) return null;
  const at = stops.indexOf(document.activeElement), step = e.shiftKey ? -1 : 1;
  return at < 0 ? stops[e.shiftKey ? stops.length - 1 : 0] : stops[(at + step + stops.length) % stops.length];
}
/** A dialog's own Tab order: `next(event, stops)` gives the control Tab goes to, or undefined for the usual round. */
export function tabOrder(root, next) { orders.set(root, next); }
/** The dialog on top: the last `.modal` shown in the page, or null. */
function topModal(doc = document) {
  const open = doc.querySelectorAll('.modal:not([hidden])');
  return open[open.length - 1] ?? null;
}
/** Whether a dialog is open. */
export const anyModal = (doc = document) => topModal(doc) !== null;
// Whether a dialog (or the look picker) is open: the editor's shortcuts take no keys then, and no other window opens.
export function modalOpen() { return anyModal() || Boolean(lookPicker?.isOpen); }

/** Ask once for the current document's decision. Its owner supplies the words and handles saving or discarding. */
export function askLeave($, message) {
  return new Promise(resolve => {
    const modal = $('leaveDialog'); modal.hidden = false;
    $('leaveName').textContent = message;
    const done = value => { modal.hidden = true; resolve(value); };
    $('leaveSave').onclick = () => done('save'); $('leaveDiscard').onclick = () => done('discard'); $('leaveCancel').onclick = () => done('cancel');
    modal.onkeydown = e => { e.stopPropagation(); if (e.key === 'Escape') done('cancel'); };
    $('leaveCancel').focus();
  });
}

/** The Assets and Prefabs sides of Open. Each side owns its current choice and the actions below its cards.
 *  The arrows move the choice from the search field and the focus from a card. Tab skips the grid
 *  except in multiple selection, where the current card is a stop and the ticks own aria-selected. */
export function createCardDialog(els, { selected, choose, clearAction, render, submit }) {
  let lastFocus = null;
  const cards = () => [...els.cards.querySelectorAll('.card')];
  const multiple = () => els.cards.getAttribute?.('aria-multiselectable') === 'true';
  function markCard(focus) {
    const chosen = selected(), multi = multiple();
    for (const c of cards()) {
      const on = c.dataset.id === chosen;
      if (multi) { c.tabIndex = on ? 0 : -1; c.classList.toggle('current', on); }
      else { c.classList.toggle('on', on); c.setAttribute('aria-selected', on); }
    }
    const at = cards().find(c => c.dataset.id === chosen);
    at?.scrollIntoView({ block: 'nearest' });
    if (focus) at?.focus();
  }
  function move(key) {
    const chosen = selected();
    const all = cards();
    if (!all.length) return;
    const across = Math.max(1, Math.round(els.cards.clientWidth / (all[0].getBoundingClientRect().width || 1)));
    const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -across, ArrowDown: across }[key];
    const at = all.findIndex(c => c.dataset.id === chosen);
    const next = all[Math.max(0, Math.min(all.length - 1, (at < 0 ? 0 : at) + step))];
    choose(next.dataset.id, Boolean(document.activeElement?.closest?.('.card')));
  }
  function enter() {
    lastFocus = document.activeElement;
    els.root.hidden = false;
    clearAction();
  }
  function close(restore = true) {
    if (els.root.hidden) return;
    els.root.hidden = true;
    clearAction();
    if (!restore) return;
    if (lastFocus?.isConnected && lastFocus !== document.body) lastFocus.focus({ preventScroll: true });
    else document.activeElement?.blur?.();
  }
  els.cancel.onclick = () => close();
  els.close.onclick = () => close();
  els.root.addEventListener('keydown', e => {
    const key = e.key, inText = e.target.matches?.('input[type=text]');
    if ((e.ctrlKey || e.metaKey) && ['s', 'o', 'f', 'b'].includes(key.toLowerCase())) { e.preventDefault(); if (key.toLowerCase() === 'f') els.filter.focus(); }
    else if (key === 'Escape') {
      e.preventDefault();
      if (e.target === els.filter && els.filter.value) { els.filter.value = ''; render(); } else close();
    } else if (['ArrowDown', 'ArrowUp'].includes(key) && !inText) { e.preventDefault(); move(key); }
    else if (['ArrowLeft', 'ArrowRight'].includes(key) && e.target.closest('.card')) { e.preventDefault(); move(key); }
    else if (key === 'Enter' && e.target.closest('.card')) { e.preventDefault(); submit(); }
    e.stopPropagation();
  });
  tabOrder(els.root, (e, stops) => nextStop(e, multiple() ? stops : stops.filter(c => !c.classList.contains('card'))));
  return { cards, markCard, enter, close };
}

const shown = el => Boolean(el?.isConnected) && el.getClientRects().length > 0 && !el.closest('[hidden]');

/** The behaviour for every `.modal` of the page, put in once (before any listener that stops keys at the window, so
 * Tab is kept in a dialog that takes every key, such as the build window). */
export function holdModals(win = window) {
  const doc = win.document, openers = new WeakMap();
  let last = null;
  // the control a dialog was opened from: the one with the focus before the focus first went into it
  doc.addEventListener('focusin', e => {
    const m = e.target.closest?.('.modal');
    if (m && !openers.has(m) && last && !m.contains(last)) openers.set(m, last);
    last = e.target;
  });
  win.addEventListener('keydown', e => {
    if (e.key !== 'Tab' || e.ctrlKey || e.altKey || e.metaKey) return;
    const m = topModal(doc);
    if (!m) return;
    e.preventDefault();
    const stops = tabStops(m), next = orders.get(m)?.(e, stops) ?? nextStop(e, stops);
    // Follow keyboard navigation into a scrolled list or an expanded section.
    (next ?? (m.hasAttribute('tabindex') ? m : null))?.focus();
  }, true);
  new MutationObserver(records => {
    for (const { target: m, oldValue } of records) {
      if (!m.classList?.contains('modal')) continue;
      if ((oldValue !== null) !== m.hidden) logEvent('window', { name: m.id || m.getAttribute('aria-label') || 'dialog', open: !m.hidden });
      if (!m.hidden) {
        // opened: one that didn't take the focus (its OK disabled, say) gets it on its first control
        if (m.contains(doc.activeElement)) continue;
        if (!openers.has(m) && doc.activeElement && doc.activeElement !== doc.body) openers.set(m, doc.activeElement);
        (tabStops(m)[0] ?? (m.hasAttribute('tabindex') ? m : null))?.focus({ preventScroll: true });
        continue;
      }
      // closed: the focus, if it went with the dialog, goes back to where the dialog was opened from (the dialog
      // still open under it, else nowhere)
      const opener = openers.get(m), focus = doc.activeElement;
      openers.delete(m);
      if (focus && focus !== doc.body && !m.contains(focus)) continue;
      const under = topModal(doc), back = shown(opener) && (!under || under.contains(opener)) ? opener
        : under ? tabStops(under)[0] ?? null : null;
      if (back) back.focus({ preventScroll: true }); else focus?.blur?.();
    }
  }).observe(doc.body, { subtree: true, attributes: true, attributeFilter: ['hidden'], attributeOldValue: true });
}

// Outside a dialog, a select, tick box, radio button or slider gives the focus up once it has changed (review finding
// 33): the editor's shortcuts ignore keys typed in a field, so with the focus left there Up and Down would go on
// changing a select, and Delete, Ctrl+Z or B would do nothing until the view was clicked. A dialog keeps its focus
// (its Tab ring, above).
const LET_GO = 'select, input[type=checkbox], input[type=radio], input[type=range]';
/** Put in once: the focus leaves such a control, outside a dialog, after its change (its own listeners first). */
export function releaseAfterChange(doc = document) {
  doc.addEventListener('change', e => {
    const t = e.target;
    if (t?.matches?.(LET_GO) && !t.closest('.modal, dialog') && t === doc.activeElement) t.blur();
  });
}
