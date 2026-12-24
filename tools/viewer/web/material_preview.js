// Direct material choices share the zone picker and its cards. Keep the scope and the
// temporary drawing local to this dialog. Only Apply changes the document.
import { isPlain, plainLook } from './made_requests.js';
import { freeRequest } from './made_free.js';

const el = (tag, props, ...children) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
};

// Shift the projection into the uncovered part of the view. Moving the camera itself
// would change both the user's saved view and the angle from which the material is seen.
function framePreview(camera, viewport, centre, wakeView) {
  const original = camera.view ? { ...camera.view } : null;
  const restore = () => {
    camera.view = original ? { ...original } : null;
    camera.updateProjectionMatrix();
    wakeView();
  };
  return panel => {
    restore();
    if (!panel) return;
    const rect = viewport.getBoundingClientRect(), dock = panel.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    camera.aspect = rect.width / rect.height;
    camera.updateProjectionMatrix();
    const hit = centre.clone().project(camera);
    if (Math.abs(hit.z) > 1) return;
    const middle = dock.left < rect.width / 2 - 10 ? (dock.right + rect.right) / 2 : (rect.left + dock.left) / 2;
    const x = rect.left + (hit.x + 1) * rect.width / 2;
    camera.setViewOffset(rect.width, rect.height, x - middle, -hit.y * rect.height / 2, rect.width, rect.height);
  };
}

export function createMaterialAction({ zoneRows, getPicker, showFace, sourceBounds, projector, wakeView, camera, viewport }) {
  return (root, { room = null, face = null, mine = false, search = '' } = {}) => {
    const g = root.userData.source.added.generated;
    const kind = g.wall ? 'wall' : g.slab ? 'slab' : 'ground';
    const start = g.wall ? (face ? `${face}.surface` : 'both') : 'top';
    const forZone = zone => zoneRows.directMaterials(root, zone, room);
    const first = forZone(start);
    const choices = g.wall ? [['both', 'Both faces'], ['A.surface', room ? 'Inside' : 'Face 1'],
                              ['B.surface', room ? 'Outside' : 'Face 2']] : [];
    const types = new Set(first.targets.map(r => g.wall ? 'wall' : g.ground ? 'ground shape'
      : plainLook(kind, r.userData.source.added.generated.slab).role));
    const count = `${first.count} ${types.size > 1 ? 'floors and roofs' : [...types][0] + (first.count === 1 ? '' : 's')}`;
    const plain = first.targets.some(r => isPlain(r.userData.source.added.generated));
    const base = plainLook(kind, g[kind]);
    const note = g.wall ? (plain ? `Trims and body on plain walls use ${base.name}.` : 'Trims and body stay as they are.')
      : g.slab ? 'Top and edges · Underside unchanged' : 'Top and sides';
    const highlight = (targets, zone, previewing) => {
      showFace(targets, zone?.split('.')[0], { material: true, previewing });
      wakeView();
    };
    const bounds = sourceBounds(root);
    for (const target of first.targets) if (target !== root) bounds.union(sourceBounds(target));
    const centre = bounds.getCenter(root.position.clone());
    if (g.wall && first.count === 1 && !room) {
      const wall = freeRequest(g).wall;
      const front = root.worldToLocal(camera.position.clone()).z >= (wall.y0 + wall.y1) / 2;
      choices[front ? 1 : 2][1] += ' · near';
      choices[front ? 2 : 1][1] += ' · far';
    }
    const frame = framePreview(camera, viewport, centre, wakeView);
    const left = (projector()(centre)?.[0] ?? 0) > innerWidth / 2 + 20;
    getPicker().open({ kind, search, materials: { ...first, title: 'Choose a material', chip: mine ? 'mine' : 'all',
      direct: { forZone, choices, count, note, highlight, left, frame } } });
  };
}

// A new preview supersedes an outstanding request, even when the user picks the same card again.
export function createMaterialPreview({ panel, box, heading, scope, footText, cancel, pickButton, close }) {
  const buttons = el('div', { className: 'seg' });
  buttons.setAttribute('role', 'group');
  buttons.setAttribute('aria-label', 'Apply to');
  const target = el('div', { className: 'materialtarget' }, buttons, el('span', { className: 'chip' }));
  const apply = el('button', { type: 'button', className: 'primary', textContent: 'Apply' });
  const swap = el('button', { type: 'button', className: 'textbutton', textContent: 'Move panel',
    title: 'Move to the other side of the view', onclick: () => {
      box.classList.toggle('dockleft');
      direct.frame(panel);
    } });
  heading.after(target);
  heading.lastElementChild.before(swap);
  cancel.after(apply);
  footText.setAttribute('role', 'status');
  let direct = null, active = null, row = null, serial = 0;
  const resize = new ResizeObserver(() => direct?.frame(panel));
  function message(text, error = false) {
    footText.textContent = text;
    footText.title = text;
    footText.classList.toggle('problem', error);
  }
  function mark() {
    for (const b of panel.querySelectorAll('.matcard')) {
      const selected = b.dataset.path === row?.path;
      b.setAttribute('aria-selected', selected);
      b.classList.toggle('pendingmaterial', selected);
      b.classList.toggle('current', !row && b.dataset.path === active?.current);
    }
  }
  async function preview(next) {
    const ticket = ++serial;
    active.clearPreview();
    row = next;
    mark();
    apply.disabled = true;
    direct.highlight(active.targets, active.scope, false);
    if (!row) { message('Select a material to preview it.'); return; }
    message(`Previewing ${row.name}…`);
    let problem;
    try { problem = await active.onPreview(row); }
    catch (e) { problem = e.message || 'Could not preview this material.'; }
    if (ticket !== serial) return;
    if (problem) { active.clearPreview(); message(problem, true); return; }
    direct.highlight(active.targets, active.scope, true);
    const far = direct.choices.some(([zone, name]) => zone === active.scope && name.endsWith(' · far'));
    message(`Preview · ${row.name}${far ? ' · Facing away from view' : ''}`);
    apply.disabled = false;
  }
  function chooseScope(next) {
    if (active !== next) active?.clearPreview();
    active = next;
    pickButton.hidden = !active.onPick;
    for (const b of buttons.children) {
      b.classList.toggle('on', b.dataset.zone === active.scope);
      b.setAttribute('aria-pressed', b.dataset.zone === active.scope);
    }
    void preview(row);
  }
  apply.onclick = () => {
    if (!row || !active || apply.disabled) return;
    const chosen = row, action = active.onChoose;
    close();
    action(chosen);
  };
  function start(spec) {
    direct = spec?.direct ?? null;
    target.hidden = apply.hidden = swap.hidden = !direct;
    box.classList.toggle('directmaterial', Boolean(direct));
    box.classList.toggle('dockleft', Boolean(direct?.left));
    if (!direct) { message('Select to apply'); return; }
    scope.textContent = direct.note;
    target.lastElementChild.textContent = direct.count;
    buttons.replaceChildren();
    for (const [zone, textContent] of direct.choices) {
      const b = el('button', { type: 'button', textContent });
      b.dataset.zone = zone;
      b.onclick = () => chooseScope(direct.forZone(zone));
      buttons.append(b);
    }
    chooseScope(spec);
    resize.observe(panel);
    resize.observe(box);
  }
  function stop() {
    serial++;
    resize.disconnect();
    direct?.frame(null);
    active?.clearPreview();
    direct?.highlight([], null, false);
    direct = active = row = null;
  }
  return { start, stop, preview, mark, onPick: () => active?.onPick };
}
