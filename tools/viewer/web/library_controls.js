// Shared by the Add scopes and the two Open browsers. File actions stay with the selected
// item. A disclosure uses real buttons and returns focus on Escape, like the other menus.
import { outcomeLabel } from './piece_categories.js';

const el = (tag, props, ...children) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
};

// Put the class on its own line even on narrow cards. Keep the outcome ahead of long donor names.
export function actorLine(entry) {
  return el('small', { className: 'actorclass', textContent: entry.actorClass, title: `Main actor: ${entry.actorClass}` });
}

const OUTCOME_TIPS = {
  mesh: 'When destroyed, the main prop changes to a wreck. This does not tell you whether it gives cover.',
  gone: 'When destroyed, the main prop disappears. It may still play an effect.',
  unknown: 'There is no clear record of what remains after destruction.',
};
export function outcomeLine(entry, where = '') {
  const look = entry.destroyedLook;
  if (!look) return el('small', { textContent: where });
  return el('small', {}, el('span', { className: 'outcome', title: OUTCOME_TIPS[look], textContent: outcomeLabel(look) }),
    where ? ` · ${where}` : '');
}

export function fileActions(name, ...buttons) {
  const summary = el('summary', { title: `File actions for ${name}`, textContent: '•••' });
  summary.setAttribute('aria-label', summary.title);
  return wireFileActions(el('details', { className: 'fileactions' }, summary, el('div', { className: 'panel' }, ...buttons)));
}

export function wireFileActions(menu) {
  menu.onkeydown = event => {
    if (event.key === 'Escape' && menu.open) {
      event.preventDefault();
      event.stopPropagation();
      menu.open = false;
      menu.querySelector('summary').focus();
    }
  };
  menu.addEventListener('focusout', event => { if (!menu.contains(event.relatedTarget)) menu.open = false; });
  menu.onclick = event => { if (event.target.closest('button')) menu.open = false; };
  return menu;
}

// Current details in the existing disclosure, preserving open state when moving among cards.
export function libraryDetails(details, name, value, ...lines) {
  details.hidden = !name;
  if (!name) return;
  const summary = el('summary', { title: [name, value].filter(Boolean).join(' · ') },
    el('strong', { className: 'headname', textContent: name }), el('span', { className: 'foldval', textContent: value }));
  details.replaceChildren(summary, ...lines.filter(Boolean).map(line => typeof line === 'string'
    ? el('div', { className: 'lightnote', textContent: line }) : line));
}

// Keep search and results in view while filters are closed. Use the actual controls for
// each active chip so removing one takes exactly the same path as changing the filter.
export function filterSummary(scope) {
  const fold = scope.querySelector('.libfilters');
  const active = scope.querySelector('.activefilters');
  const chips = [];
  const selected = [];
  for (const control of fold.querySelectorAll('select, input')) {
    const check = control.type === 'checkbox';
    if (check ? !control.checked : control.hidden || control.selectedIndex <= 0) continue;
    const label = check ? control.parentElement.textContent.trim() : control.selectedOptions[0].textContent;
    if (control.id.endsWith('Sort') || !active) { selected.push(label); continue; }
    const button = el('button', { type: 'button', title: `Remove filter · ${label}`, ariaLabel: `Remove filter · ${label}` },
      el('span', { textContent: label }), ' ×');
    button.onclick = () => {
      if (check) control.checked = false;
      else control.selectedIndex = 0;
      control.dispatchEvent(new Event('change', { bubbles: true }));
      scope.querySelector('input[type=search]').focus();
    };
    chips.push(button);
  }
  active?.replaceChildren(...chips);
  const sort = fold.querySelector('select[id$=Sort]');
  if (sort.selectedIndex === 0) selected.push(sort.selectedOptions[0].textContent);
  const summary = fold.querySelector('.foldval');
  summary.title = selected.join(' · ');
  summary.textContent = scope.id === 'libMap' && selected.length > 2 && !scope.closest('.large')
    ? `${selected.length - 1} filters · ${selected.at(-1)}` : summary.title;
}

// A favourite is a separate action on a picker card. Space and Enter never choose the finish.
export function pickerStar(name, on, change) {
  const star = el('span', { className: 'lookstar', role: 'button', tabIndex: 0, title: `Favourite ${name}` });
  star.setAttribute('aria-label', star.title);
  const paint = active => {
    star.classList.toggle('on', active);
    star.setAttribute('aria-pressed', String(active));
    star.textContent = active ? '★' : '☆';
  };
  paint(on);
  star.onkeydown = event => {
    if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); event.stopPropagation(); star.click(); }
  };
  star.onclick = async event => {
    event.stopPropagation();
    if (star.ariaBusy === 'true') return;
    star.ariaBusy = 'true';
    const active = !star.classList.contains('on');
    try { if (await change(active) !== false) paint(active); }
    finally { star.ariaBusy = 'false'; }
  };
  return star;
}

// Human-readable mesh labels. Retain every variant token and keep raw identifiers searchable.
export function pieceLabel(name) {
  return name.replace(/_/g, ' ').replace(/([a-z])([A-Z])/g, '$1 $2')
    .replace(/([A-Z])([A-Z][a-z])/g, '$1 $2').trim() || name;
}
