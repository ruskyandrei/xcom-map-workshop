// What the user's assets add to a map, drawn (the asset library plan, 10.8; design 4B of its mock designs): the box of
// asset_weight.py's record, in asset_words.js boxWords' words, the same wherever it shows. In the Build options window
// a forecast above the window's foot: both figures large, the bar of what they are made of (pictures, meshes, light),
// the three heaviest assets and "All N…" for the rest; in the Build window's result the measured box: both figures, the
// map's share, the change since the last build and every asset (placed, meshes, on disk, memory), heaviest first. Past
// the limit it is the warning box: the heaviest asset and its cheapest remedy. Each library entry opens in its own
// view. It never blocks a Build. And one asset's table (the asset view's Weight): its pictures, meshes and collision,
// and a placement's light where a last build gives it.
import { boxWords, mb } from './asset_words.js';

const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };
const LEGEND = { texture: 'pictures', mesh: 'meshes', light: 'light' };

/** The box drawn into `root` (emptied first; hidden for none). `top`: rows shown before "All N…" (null: every one);
 *  `names` {id: name}; `onOpen(id, kind)`: the row's inspector. */
export function drawWeightBox(root, box, { top = 3, names = {}, onOpen = null, measured = false } = {}) {
  const w = boxWords(box, { names, top });
  root.replaceChildren();
  root.hidden = !w && !box?.surfacePaint;
  if (box?.surfacePaint) {
    const p = box.surfacePaint;
    root.className = 'wbox';
    const count = p.placements === 1 ? 'piece' : 'pieces';
    root.append(el('div', { className: 'wnote', textContent:
      `${p.pages ? 'Before texture reuse, paint' : 'Paint'} adds ${p.starter ? 'up to ' : ''}${p.extraVertices.toLocaleString()} vertices and ${p.extraTriangles.toLocaleString()} triangles across ${p.placements} ${count}.` }));
    if (p.starter) root.append(el('div', { className: 'wnote', textContent:
      `Includes ${p.starter.blocks} starter blocks. Their colour data adds up to ${p.starter.overrideBytes.toLocaleString()} bytes.` }));
    if (p.pages) root.append(el('div', { className: 'wnote', textContent:
      `${p.pages} paint ${p.pages === 1 ? 'page' : 'pages'} before reuse and compression, up to ${mb(p.pageBytes)} at full detail` +
      (p.pageBytes256 != null ? ` or ${mb(p.pageBytes256)} at 256 px` : '') + '. Build to measure the actual size.' }));
    if (p.tiledInstances) {
      const instances = p.tiledInstances === 1 ? 'material instance' : 'material instances';
      root.append(el('div', { className: 'wnote', textContent:
        `Tiled paint adds ${p.tiledInstanceBytes.toLocaleString()} bytes for ${p.tiledInstances} ${instances} beyond the picture estimate.` }));
    }
    if (!box.assets?.length && !box.missing?.length) return;
  }
  if (!w) return;
  root.className = `wbox${w.warn ? ' warn' : ''}`;
  root.append(el('div', { className: 'wboxhead' }, el('strong', { textContent: w.head }), el('span', { className: 'muted', textContent: w.sub }),
                 el('small', { className: w.since ? 'since' : '', textContent: w.tag })));
  root.append(el('div', { className: 'wfigs' }, ...w.figures.map(f => el('div', { className: `wfig${f.hot ? ' hot' : ''}` },
    el('b', { textContent: f.big }), el('small', { textContent: f.small })))));
  if (w.bar.length) {
    root.append(el('div', { className: 'wbar', role: 'img', ariaLabel: 'What it is made of' },
      ...w.bar.map(b => el('span', { className: `w${b.kind}`, style: `width:${Math.max(1, Math.round(b.share * 100))}%`, title: `${LEGEND[b.kind]}: ${Math.round(b.share * 100)}%` }))));
    root.append(el('div', { className: 'wkey', title: 'What the memory in the game is made of' },
                   ...w.bar.map(b => el('span', {}, el('i', { className: `w${b.kind}` }), `${LEGEND[b.kind]} ${b.size}`))));
  }
  // The warning points to the first row. Generated paint has no asset to open.
  if (w.warn) root.append(el('p', { className: 'wnote', textContent: w.warn.words }));
  const table = el('table', { className: 'weighttable' });
  if (measured) table.append(el('thead', {}, el('tr', {}, ...['Asset', 'Placed', 'Meshes', 'On disk', 'Memory'].map(h => el('th', { textContent: h })))));
  const body = el('tbody');
  // (a forecast's row: the name and how it is placed, small beside it; a measured one's: a column each)
  const rows = list => list.map(r => {
    const cell = el('td');
    if (onOpen && (r.kind === 'model' || r.kind === 'material')) {
      cell.append(el('button', { type: 'button', textContent: r.name, title: `Open this ${r.kind}`, onclick: () => onOpen(r.id, r.kind) }));
    } else cell.textContent = r.name;
    if (!measured) cell.append(el('small', { className: 'muted', textContent: ` ${r.placed}` }));
    return el('tr', {}, cell, ...(measured ? [el('td', { textContent: r.placed }), el('td', { textContent: r.meshes })] : []),
              el('td', { textContent: r.disk }), el('td', { textContent: r.memory }));
  });
  body.append(...rows(w.rows));
  table.append(body);
  root.append(table);
  const actions = el('div', { className: 'row wboxacts' });
  if (w.more) {
    const all = el('button', { type: 'button', textContent: `All ${w.all}…`, title: 'Every asset, heaviest first' });
    all.onclick = () => { body.replaceChildren(...rows(boxWords(box, { names, top: null }).rows)); all.remove(); };
    actions.append(all);
  }
  if (actions.childElementCount) root.append(actions);
  if (w.note) root.append(el('p', { className: 'wnote muted', textContent: w.note }));
}

/** One asset's weight (asset_weight.asset_box) as the asset view's Weight shows it: the line and its table. */
export function drawAssetWeight(root, w) {
  root.replaceChildren();
  if (!w) { root.append(el('p', { className: 'lightnote', textContent: 'Working out what it adds to a map…' })); return; }
  const light = w.light ? `, and about ${mb(w.light.memory)} more a placement for its light (going by this map's last build${w.light.quick ? ', a quick one: a baked Build\'s is larger' : ''})` : '';
  root.append(el('p', { className: 'lightnote', textContent: `In a map: ${mb(w.disk)} on disk, about ${mb(w.memory)} of memory in the game${light}.` }));
  const d = w.disks ?? {}, b = w.bytes ?? {};
  const rows = [[`${w.textures} ${w.textures === 1 ? 'picture' : 'pictures'}`, d.texture, b.texture],
                [`${w.meshes} ${w.meshes === 1 ? 'mesh' : 'meshes'} with collision`, d.mesh, b.mesh]];
  if (w.light) rows.push(['Light, a placement', w.light.disk, w.light.memory]);
  root.append(el('table', { className: 'weighttable' },
    el('thead', {}, el('tr', {}, el('th', { textContent: '' }), el('th', { textContent: 'On disk' }), el('th', { textContent: 'Memory' }))),
    el('tbody', {}, ...rows.map(([what, disk, memory]) => el('tr', {}, el('td', { textContent: what }), el('td', { textContent: mb(disk ?? 0) }),
                                                             el('td', { textContent: `about ${mb(memory ?? 0)}` }))))));
  if (!w.light) root.append(el('p', { className: 'lightnote', textContent: 'Each placement adds its own light: this map\'s next Build shows how much.' }));
}
