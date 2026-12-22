// Build and Play share a package measurement, asset breakdown and current-document forecast.
import { boxWords, mb } from './asset_words.js';
import { plural } from './dom_words.js';

const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };

// Whole builds use the same decimal MB as the package report. Never sum per-asset estimates.
const diskMB = bytes => (bytes / 1e6).toFixed(2) + ' MB';

/** An actual result, or a past measurement for the chosen settings. No projection from partial asset data. */
export function diskSummary(pkg, choices = null) {
  if (!pkg?.folderBytes) return null;
  const current = { ...pkg, compact: !!pkg.packageOptions?.compact, paint256: !!pkg.packageOptions?.paint256 };
  const match = r => r.quick === choices.quick && r.compact === choices.compact && r.paint256 === choices.paint256;
  const row = choices && !match(current) ? (pkg.previousSizes ?? []).find(match) ?? current : current;
  const label = choices ? match(row) ? 'Last build folder with these settings' : 'Last build folder · different settings' : 'Build folder on disk';
  const parts = [];
  if (choices) {
    parts.push(`Revision ${row.revision}`, row.quick ? 'Quick' : 'Baked', row.compact ? 'Compact' : 'Standard',
               row.paint256 ? '256 px paint' : '512 px paint');
  } else {
    if (row.mainBytes != null) parts.push(`Map ${diskMB(row.mainBytes)}`);
    if (row.packageCount > 1) parts.push(`Other packages ${diskMB(row.packageBytes - row.mainBytes)}`);
    if (row.metadataBytes != null) parts.push(`Build records ${diskMB(row.metadataBytes)}`);
  }
  return { label, different: Boolean(choices && !match(row)), total: diskMB(row.folderBytes), installed: diskMB(row.packageBytes),
           detail: parts.join(' · '), extras: choices ? '' : parts.slice(1).join(' · '),
           exact: `${row.folderBytes.toLocaleString()} bytes in the build folder, ${row.packageBytes.toLocaleString()} bytes to install` };
}

const mib = (bytes, digits = 2) => (bytes / 1048576).toFixed(digits) + ' MiB';
const rate = (bytes, total) => total > 0 ? (100 * bytes / total) : null;
const amount = (label, value) => el('div', {}, el('small', { textContent: label }), el('strong', { textContent: value }));

// History stores folder and install totals only. Never pair an older total with this package's map or assets.
export function measurement(pkg, choices = null) {
  if (!pkg?.folderBytes) return null;
  const current = { ...pkg, previousSizes: [] };
  const selected = diskSummary(current, choices);
  const matching = choices && diskSummary(pkg, choices);
  const changed = pkg.assetsChanged?.length;
  return { ...selected, map: pkg.mainBytes ? diskMB(pkg.mainBytes) : null,
    warning: changed ? `${plural(changed, 'asset')} changed in the library. The last build keeps its original assets.` : '',
    settings: [pkg.quick ? 'Quick' : 'Baked', pkg.packageOptions?.paint256 ? '256 px paint' : '512 px paint'].join(' · '),
    older: matching && selected.different && !matching.different ? matching : null };
}

export function drawDiskSize(root, pkg, choices = null, { onOpen, ready, stale } = {}) {
  const info = measurement(pkg, choices);
  const previous = root.querySelector('.weightranks .on')?.dataset.rank;
  const expanded = root.querySelector('details')?.open;
  root.replaceChildren();
  root.hidden = false;
  if (!info) {
    root.textContent = choices ? 'Build once to measure the complete folder and install size.' : 'Complete build size unavailable.';
    return;
  }
  const head = el('div', { className: 'weighthead' }, el('b', { textContent: `Last build · r${pkg.revision}` }),
                  el('small', { textContent: info.settings, title: pkg.packageOptions?.compact ? 'Compact compression' : 'Standard compression' }));
  const message = [stale && 'Older build', info.different && 'Different settings', ready && !info.warning && 'Ready'].filter(Boolean);
  if (message.length) head.append(el('span', { className: 'chip' + (ready ? '' : ' warn'), textContent: message.join(' · ') }));
  const totals = el('section', { className: 'buildtotals', title: info.exact, tabIndex: 0 },
    amount('Build folder', info.total), amount('Install size', info.installed));
  if (info.map) totals.append(amount('Map file', info.map));
  root.append(head, totals);
  if (info.warning) root.append(el('p', { className: 'optionsnote warn', tabIndex: 0, textContent: info.warning,
    title: pkg.assetsChanged.map(c => `${c.id} · ${c.words}`).join('\n') }));
  if (info.older) root.append(el('small', { title: info.older.exact,
    textContent: `With these settings · ${info.older.detail} · ${info.older.total} folder · ${info.older.installed} to install` }));
  const assets = onOpen && pkg.assetWeight;
  if (assets) {
    const box = el('section');
    drawWeightBox(box, assets, { onOpen, measured: true, mapBytes: pkg.mainBytes, rank: previous, expanded });
    root.append(box);
  }
  const extras = diskSummary(pkg).extras;
  if (extras) (root.querySelector('details') ?? root).append(el('small', { textContent: extras }));
}

/** Shares use the reported custom total, never the whole package or the largest asset. */
export function rankedAssets(box, key) {
  const format = key === 'disk' ? diskMB : mib;
  const rows = boxWords(box).rows;
  return box.assets.map((asset, i) => ({ ...rows[i], bytes: asset[key], value: format(asset[key]),
    share: rate(asset[key], box[key]), disk: diskMB(asset.disk), memory: mib(asset.memory) }))
    .sort((a, b) => b.bytes - a.bytes);
}

function track(share, kind) {
  return el('div', { className: 'weighttrack ' + kind, ariaHidden: 'true' },
    el('span', { style: `width:${Math.max(0, Math.min(100, share))}%` }));
}

function meter(label, kind, value, total, reference, tip) {
  const share = rate(value, total);
  const words = (kind === 'disk' ? diskMB : mib)(value);
  const row = el('div', { className: 'weightmeter ' + kind, tabIndex: 0, title: tip },
    el('b', { textContent: label }), el('strong', { textContent: '≈' + words }));
  if (share != null) row.append(el('small', { textContent: `${Math.round(share)}% of ${reference}` }), track(share, kind));
  return row;
}

function breakdown(box, onOpen, rank = 'memory', expanded = false) {
  const n = box.assets.length;
  const fold = el('details', { className: 'fold', open: expanded },
    el('summary', {}, 'Size breakdown', el('span', { className: 'foldval', textContent: plural(n, 'asset') })));
  const control = el('div', { className: 'seg weightranks' });
  const list = el('div', { className: 'weightlist', ariaLive: 'polite' });
  const by = key => {
    for (const b of control.children) {
      b.classList.toggle('on', b.dataset.rank === key);
      b.setAttribute('aria-pressed', String(b.dataset.rank === key));
    }
    const total = (key === 'disk' ? diskMB : mib)(box[key]);
    list.replaceChildren(el('small', { textContent: `Share of ${total} · custom assets ${key === 'disk' ? 'on disk' : 'in memory'}` }));
    for (const r of rankedAssets(box, key)) {
      const canOpen = onOpen && (r.kind === 'model' || r.kind === 'material');
      const info = [r.name, r.disk + ' on disk', r.memory + ' in memory'];
      if (canOpen) info.push('Open this ' + r.kind);
      const row = el(canOpen ? 'button' : 'div', { className: 'weightrank', title: info.join(' · '), tabIndex: 0 },
        el('span', { textContent: r.name }), el('b', { textContent: r.value }));
      if (canOpen) { row.type = 'button'; row.onclick = () => onOpen(r.id, r.kind); }
      if (r.placed !== '–') row.append(el('small', { textContent: r.kind === 'material' ? r.placed : `Placed ${r.placed} · Meshes ${r.meshes}` }));
      if (r.share != null) row.append(track(r.share, key));
      list.append(row);
    }
    list.scrollTop = 0;
  };
  for (const [key, label] of [['memory', 'Memory'], ['disk', 'On disk']]) {
    const b = el('button', { type: 'button', textContent: label, onclick: () => by(key) });
    b.dataset.rank = key; control.append(b);
  }
  by(rank);
  fold.append(control, list);
  const p = box.parts ?? {};
  const parts = [['Textures', p.texture], ['Meshes and materials', (p.mesh ?? 0) + (p.material ?? 0)],
                 ['Lighting', p.light], ['Effects', p.effect]].filter(([, value]) => value > 0);
  if (parts.length && box.memory > 0) {
    const chart = el('div', { className: 'weighttrack weightparts', ariaHidden: 'true' });
    fold.append(el('b', { textContent: 'Custom asset memory' }), chart);
    parts.forEach(([name, bytes], i) => {
      chart.append(el('span', { className: 'wpart' + i, style: `width:${rate(bytes, box.memory)}%` }));
      fold.append(el('div', { className: 'weightpart' }, el('i', { className: 'wpart' + i }), name, el('b', { textContent: mib(bytes) })));
    });
    fold.append(el('small', { textContent: 'The guide is advisory. Total game memory is unmeasured.' }));
  }
  return fold;
}

/** The forecast belongs to the open document. A measured box always belongs to a single build. */
export function drawWeightBox(root, box, { onOpen = null, measured = false, mapBytes, rank, expanded, forecastFold = false } = {}) {
  const w = boxWords(box, { memory: mib });
  root.replaceChildren();
  root.hidden = !w;
  if (!w) return;
  if (forecastFold && !w.warn && !box.missing?.length) {
    root.className = 'forecast';
    const details = el('details', { className: 'fold' }, el('summary', {}, 'Current asset forecast',
      el('span', { className: 'foldval', textContent: box.surfacePaint ? 'Paint counted separately' : w.sub })));
    root.append(details);
    root = el('div');
    details.append(root);
  }
  root.className = `wbox${w.warn ? ' warn' : ''}`;
  const n = box.assets?.length ?? 0;
  const heading = measured ? 'Custom assets' : 'Current edits · a forecast';
  root.append(el('div', { className: 'weighthead' }, el('b', { textContent: heading }), el('small', { textContent: measured ? 'Estimated' : w.sub })));
  if (n || box.disk || box.memory) {
    root.append(meter('On disk', 'disk', box.disk, measured ? mapBytes ?? box.map?.disk : null, 'map file',
      'Assets use separate compression estimates. Their disk cost is already included in measured package totals.'),
      meter('In memory', 'memory', box.memory, box.limit, (box.limit / 1048576) + ' MiB guide',
      'Estimated custom asset memory held throughout the battle. The guide is advisory.'));
  }
  if (w.warn) root.append(el('p', { className: 'wnote', textContent: w.warn.words }));
  const fold = n && breakdown(box, onOpen, rank, expanded);
  if (fold) root.append(fold);
  if (box.since && measured && fold) {
    const delta = box.since.disk;
    fold.append(el('small', { textContent: `${delta < 0 ? '−' : '+'}${diskMB(Math.abs(delta))} on disk since the last build` }));
  }
  if (w.note) (measured && fold || root).append(el('p', { className: 'wnote muted', textContent: w.note }));
  if (box.surfacePaint) paintNotes(root, box.surfacePaint);
}

function paintNotes(root, p) {
  const count = p.placements === 1 ? 'piece' : 'pieces';
  root.append(el('div', { className: 'wnote', textContent:
    `${p.pages ? 'Before texture reuse, paint' : 'Paint'} adds ${p.starter ? 'up to ' : ''}${p.extraVertices.toLocaleString()} vertices and ${p.extraTriangles.toLocaleString()} triangles across ${p.placements} ${count}.` }));
  if (p.starter) root.append(el('div', { className: 'wnote', textContent:
    `Includes ${p.starter.blocks} starter blocks. Their colour data adds up to ${p.starter.overrideBytes.toLocaleString()} bytes.` }));
  if (p.pages) root.append(el('div', { className: 'wnote', textContent:
    `${p.pages} paint ${p.pages === 1 ? 'page' : 'pages'} before reuse and compression, up to ${mib(p.pageBytes)} at full detail` +
    (p.pageBytes256 != null ? ` or ${mib(p.pageBytes256)} at 256 px` : '') + '. Build to measure the actual size.' }));
  if (p.tiledInstances) {
    const instances = p.tiledInstances === 1 ? 'material instance' : 'material instances';
    root.append(el('div', { className: 'wnote', textContent:
      `Tiled paint adds ${p.tiledInstanceBytes.toLocaleString()} bytes for ${p.tiledInstances} ${instances} beyond the picture estimate.` }));
  }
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
