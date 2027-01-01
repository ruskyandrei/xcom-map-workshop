// Shared panel interactions. Switching between Add and a selection leaves both owners and their edits intact.
export function wirePanels($) {
  compactWorkspace($);
  drawMenu($);
  controlTips($);
}

function compactWorkspace($) {
  const media = matchMedia('(max-width: 1099px)');
  const view = $('viewport'), list = $('library'), button = $('panelSwitch');
  const panels = [...view.querySelectorAll(':scope > [data-inspector]')];
  let inspecting = false;
  function update() {
    const picked = panels.find(panel => !panel.hidden);
    const compact = media.matches && picked && !list.hidden && !list.classList.contains('large');
    if (!picked || list.hidden) inspecting = false;
    button.hidden = !compact;
    view.classList.toggle('browsing', Boolean(compact && !inspecting));
    view.classList.toggle('inspecting', Boolean(compact && inspecting));
    if (!compact) return;
    const title = picked.querySelector('h2, .headname, #effectTitle')?.textContent.trim();
    const label = inspecting ? 'Back to Add' : title || picked.getAttribute('aria-label');
    button.querySelector('span').textContent = label;
    button.title = inspecting ? 'Show Add with the current search' : 'Inspect ' + label;
    button.setAttribute('aria-controls', inspecting ? list.id : picked.id);
  }
  button.onclick = () => { inspecting = !inspecting; update(); };
  // Watch only panel visibility and the selection heading, never the scene or its per-frame fields.
  const change = new MutationObserver(update);
  for (const panel of panels) change.observe(panel, { attributes: true, attributeFilter: ['hidden'] });
  change.observe(list, { attributes: true, attributeFilter: ['hidden', 'class'] });
  for (const id of ['details', 'spawnTitle', 'effectTitle', 'landingTitle', 'patchTitle']) {
    change.observe($(id), { childList: true });
  }
  media.addEventListener('change', update);
  update();
}

// The same menu is reachable from Add by click or keyboard, and on hover from the rail.
function drawMenu($) {
  const button = $('libraryDraw'), menu = $('buildFlyout');
  const recipes = () => [...menu.querySelectorAll('[data-build]:not(:disabled)')].filter(el => el.getClientRects().length);
  function toggle(open) {
    menu.classList.toggle('from-library', open);
    button.setAttribute('aria-expanded', String(open));
    if (open) recipes()[0]?.focus();
  }
  button.onclick = () => toggle(!menu.classList.contains('from-library'));
  menu.addEventListener('click', e => { if (e.target.closest('[data-build]')) toggle(false); });
  document.addEventListener('pointerdown', e => {
    if (menu.classList.contains('from-library') && !button.contains(e.target) && !menu.contains(e.target)) toggle(false);
  });
  document.addEventListener('keydown', e => {
    if (!menu.classList.contains('from-library')) return;
    if (!['Escape', 'Tab', 'ArrowUp', 'ArrowDown', 'Home', 'End'].includes(e.key)) return;
    const items = recipes(), index = items.indexOf(document.activeElement);
    const next = index + (e.shiftKey || e.key === 'ArrowUp' ? -1 : 1);
    if (e.key === 'Tab' && !items[next]) {
      toggle(false); button.focus();
      return; // Continue from Draw to the adjacent control in the natural tab order.
    }
    e.preventDefault(); e.stopImmediatePropagation();
    if (e.key === 'Escape' || !items.length) { toggle(false); button.focus(); return; }
    const to = e.key === 'Home' ? 0 : e.key === 'End' ? items.length - 1 : (next + items.length) % items.length;
    items[to].focus();
  }, true);
  new MutationObserver(() => {
    if ($('library').hidden) toggle(false);
  }).observe($('library'), { attributes: true, attributeFilter: ['hidden'] });
}

// Keep native mouse titles (including live restrictions and shortcut text). Keyboard users get the same tip
// at the focused control. data-tip is for short visual controls that don't already have a native title.
function controlTips($) {
  const tip = $('controlTip');
  let anchor, tabbing = false;
  document.addEventListener('keydown', event => { tabbing = event.key === 'Tab'; }, true);
  document.addEventListener('keyup', () => { tabbing = false; }, true);
  document.addEventListener('pointerdown', () => { tabbing = false; }, true);
  function hide() {
    if (!anchor) return;
    if (anchor.getAttribute('aria-describedby') === tip.id) anchor.removeAttribute('aria-describedby');
    anchor = null;
    tip.hidden = true;
  }
  function show(event) {
    const target = event.target.closest(event.type === 'focusin' ? '[data-tip], [title]' : '[data-tip]');
    if (!target || (event.type === 'focusin' && (!tabbing || !event.target.matches(':focus-visible')))) return;
    const words = target.dataset.tip || target.title;
    if (!words || target === anchor) return;
    hide();
    anchor = target;
    if (!target.hasAttribute('aria-describedby')) target.setAttribute('aria-describedby', tip.id);
    tip.textContent = words;
    tip.hidden = false;
    // Keep both choices visible as focus moves from Floor to Ceiling.
    const box = (target.closest('#alignMenu') ?? target).getBoundingClientRect();
    const x = box.left + (box.width - tip.offsetWidth) / 2;
    const y = box.top - tip.offsetHeight - 7;
    tip.style.left = Math.max(6, Math.min(x, window.innerWidth - tip.offsetWidth - 6)) + 'px';
    tip.style.top = (y >= 6 ? y : Math.min(box.bottom + 7, window.innerHeight - tip.offsetHeight - 6)) + 'px';
  }
  document.addEventListener('focusin', show);
  document.addEventListener('mouseover', show);
  document.addEventListener('mouseout', e => { if (anchor?.contains(e.target) && !(e.relatedTarget instanceof Node && anchor.contains(e.relatedTarget))) hide(); });
  for (const type of ['focusout', 'pointerdown', 'scroll', 'input']) document.addEventListener(type, hide, true);
  window.addEventListener('resize', hide);
  document.addEventListener('keydown', e => { if (e.key === 'Escape') hide(); }, true);
}
