// The tool strip's actor search and the header's menus (refactor stage P9): the Project, Map and Game menus, Settings, the import notes, View options and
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
  }
  for (const button of document.querySelectorAll('[data-pop]')) {
    const pop = $(button.dataset.pop);
    const controls = () => [...pop.querySelectorAll('button, a[href], input, select, summary, [tabindex="0"]')]
      .filter(el => !el.disabled && el.getClientRects().length && el.tabIndex >= 0);
    const close = () => { showPop(null); button.focus({ preventScroll: true }); };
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
