// The inspector's Align to, the tool strip's actor search and the header's menus: the Project, Map and Game menus, Settings, the import notes, View options and
// the help, each opened by its button (data-pop), one at a time, a press elsewhere (or Escape, the keys) closing it
// (showPop). Opening the Project menu draws it afresh (project_menu.js renderProjectMenu), the menu of the map or
// prefab that is open its head and counts (map_menu.js renderMapMenu), the Game menu the test squad's line and the
// installs (build_play.js).
//
// createPopups takes what it needs of app.js as one argument object, when app.js makes it, before the first area that
// is given showPop: its buttons' handlers and the press that closes a menu are set then; it keeps no state.

export function createPopups({ $, refreshInstalls, refreshSquadLine, renderActorSearch, renderMapMenu, renderProjectMenu, viewport }) {
  // One popup at a time. A press elsewhere or Escape closes it.
  function showPop(id) {
    const searching = !$('actorSearch').hidden;
    for (const button of document.querySelectorAll('[data-pop]')) {
      const on = button.dataset.pop === id, pop = $(button.dataset.pop);
      pop.hidden = !on;
      button.setAttribute('aria-expanded', on);
      if (on && pop.classList.contains('left')) pop.style.left = `${button.getBoundingClientRect().left - viewport.getBoundingClientRect().left}px`;
    }
    if (searching || id === 'actorSearch') renderActorSearch();
    if (id === 'actorSearch') {
      $('actorQuery').focus({ preventScroll: true });
      $('actorQuery').select();
    }
    if (id === 'projectMenu') renderProjectMenu();
    if (id === 'mapMenu') renderMapMenu();
    if (id === 'playMenu') { refreshSquadLine(); refreshInstalls(); }
    if (id === 'alignMenu') {
      // The button can be at either end of a short inspector. Open on the side with room.
      const menu = $(id), rect = $('alignSurface').getBoundingClientRect(), view = viewport.getBoundingClientRect();
      const below = rect.bottom + 4;
      const top = below + menu.offsetHeight <= view.bottom ? below : rect.top - 4 - menu.offsetHeight;
      menu.style.top = `${Math.max(0, top - view.top)}px`;
      menu.style.left = `${Math.min(rect.left, view.right - menu.offsetWidth - 4) - view.left}px`;
    }
  }
  for (const button of document.querySelectorAll('[data-pop]')) {
    const pop = $(button.dataset.pop);
    const controls = () => [...pop.querySelectorAll('button, a[href], input, select, summary, [tabindex="0"]')]
      .filter(el => !el.disabled && el.getClientRects().length && el.tabIndex >= 0);
    const close = () => { showPop(null); button.focus({ preventScroll: true }); };
    if (pop.id === 'alignMenu') {
      const dismiss = () => { if (!pop.hidden) close(); };
      $('inspector').addEventListener('scroll', dismiss);
      window.addEventListener('resize', dismiss);
      const step = e => {
        if (e.key === 'Tab' && e.shiftKey && e.target === button) dismiss();
        if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
        e.preventDefault(); e.stopPropagation();
        if (pop.hidden) showPop(pop.id);
        const items = controls(), at = items.indexOf(document.activeElement);
        const next = e.key === 'ArrowDown' ? at + 1 : (at < 0 ? -1 : at - 1);
        items[(next + items.length) % items.length].focus();
      };
      button.addEventListener('keydown', step);
      pop.addEventListener('keydown', step);
    }
    function enter() {
      const first = controls()[0];
      if (!first) pop.tabIndex = -1;
      (first ?? pop).focus();
    }
    button.onclick = e => {
      const opening = pop.hidden;
      showPop(opening ? pop.id : null);
      if (opening && !e.detail && pop.id !== 'actorSearch') enter();
    };
    // A pointer-opened menu can also be entered by Tab without crossing the rest of the toolbar.
    button.addEventListener('keydown', e => {
      if (pop.hidden || e.key !== 'Tab' || e.shiftKey) return;
      e.preventDefault(); enter();
    });
    pop.addEventListener('keydown', e => {
      if (e.key === 'Escape') {
        e.preventDefault(); e.stopPropagation(); close();
      } else if (e.key === 'Tab') {
        const items = controls(), at = items.indexOf(document.activeElement);
        if (e.shiftKey && at <= 0) { e.preventDefault(); close(); }
        else if (!e.shiftKey && at === items.length - 1) close();
      }
    });
  }
  document.addEventListener('pointerdown', e => { if (!e.target.closest('.pop, [data-pop]')) showPop(null); });


  return { showPop };
}
