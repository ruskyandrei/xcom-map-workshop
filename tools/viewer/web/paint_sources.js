// Edit one named layer at a time. The picture choice is local until the first
// stroke, or an undoable change to the complete binding on an already painted top.
import { listMaterials } from './asset_api.js';
import { snapMode } from './editor_state.js';
import { stepsOf, stepped } from './snap_steps.js';
import { nativePalette } from './surface_paint.js';
import { FOREST, ROCK, layerSlots, pagesFor, picturePalette } from './paint_palette.js';

export function paintSources($, flashHint, changed) {
  const details = $('paintSources'), type = $('paintMethod'), choices = $('paintPicture'), layerName = $('paintSourceLayer');
  let root, previous, palette, material, rows = [], ready = false, size;
  const layer = () => palette?.layers.find(l => l.id === layerName.value);
  function swatches() {
    for (const b of $('paintLayers').children) {
      if (!palette) { b.title = ''; continue; }
      const l = (previous ?? palette).layers.find(r => r.id === b.dataset.layer);
      const ref = l?.source;
      const row = ref && rows.find(r => r.id === ref.asset && r.revision === ref.revision);
      b.title = ref ? (row?.name ?? ref.asset) + ' · revision ' + ref.revision : '';
      if (ref) {
        const img = b.querySelector('img');
        img.hidden = !row?.sample;
        const src = row?.sample && row.sample + '?revision=' + ref.revision;
        if (src && img.getAttribute('src') !== src) img.src = src;
      }
    }
  }
  function fields() {
    if (!palette) return;
    swatches();
    type.value = palette.mode;
    const baked = palette.mode === 'baked', native = palette.mode === 'native';
    $('paintSourceInputs').hidden = native;
    $('paintRepeat').hidden = !baked;
    $('paintMethodRow').hidden = material === ROCK;
    $('paintSourceState').textContent = native ? 'Game' : baked ? size + (size === 1 ? ' page' : ' pages') : 'Tiled';
    $('paintSourceHelp').textContent = native ? (size > 16
      ? 'Choose a brush material above. Only the three preset layers have a 16-page limit.'
      : 'Baked pictures replaces preset layers across the whole top. Choose a brush material above to paint one stroke at a time.')
      : (baked ? 'Each page uses 512 × 512 pixels. Erase reveals the grass layer.'
        : 'Replaces this layer across the top. Erase restores the original weights.') +
        (previous ? '' : ' The first stroke applies these settings.');
    if (native) return;
    const l = layer(), ref = l?.source;
    choices.replaceChildren(new Option('Original game texture', ''));
    for (const r of rows) choices.add(new Option(r.name, r.id + '@' + r.revision));
    if (ref) {
      const key = ref.asset + '@' + ref.revision;
      if (![...choices.options].some(o => o.value === key)) choices.add(new Option(ref.asset + ' · revision ' + ref.revision, key));
      choices.value = key;
    }
    for (const k of ['u', 'v', 'turn']) $('paintMap' + k).value = l?.mapping?.[k] ?? (k === 'turn' ? 0 : 192);
    $('paintSourceApply').hidden = !previous;
    $('paintSourceApply').title = 'Apply changed layer textures to the whole top';
    $('paintSourceApply').disabled = !previous || JSON.stringify(previous) === JSON.stringify(palette);
  }
  async function load() {
    try {
      const answer = await listMaterials();
      rows = answer.materials.filter(m => !m.broken);
      ready = true;
      fields();
    } catch (e) { flashHint(e.message); }
  }
  details.ontoggle = () => { if (details.open && !details.hidden) load(); };
  layerName.onchange = fields;
  choices.onchange = () => {
    const l = layer();
    if (choices.value) {
      const r = rows.find(row => row.id + '@' + row.revision === choices.value);
      if (r) l.source = { asset: r.id, revision: r.revision };
    } else delete l.source;
    fields();
  };
  type.onchange = () => {
    if (!palette) return;
    const native = type.value === 'native';
    palette = native ? nativePalette(material, previous?.layers.length === 3) : picturePalette(type.value);
    if (native && previous) changed(root, palette);
    fields();
  };
  for (const key of ['u', 'v', 'turn']) {
    const input = $('paintMap' + key);
    input.onchange = () => {
      const l = layer(), v = input.valueAsNumber;
      if (!l || !Number.isFinite(v)) { fields(); return; }
      const m = l.mapping ?? { mode: 'size', u: 192, v: 192, turn: 0 };
      const old = m[key] ?? 0;
      const value = old + stepped(v - old, stepsOf(snapMode)[key === 'turn' ? 'turn' : 'across']);
      if (Math.abs(value) <= 1e6 && (key === 'turn' || Math.abs(value) >= .01)) l.mapping = { ...m, [key]: value };
      fields();
    };
    input.onkeydown = e => { if (e.key === 'Enter') input.blur(); };
  }
  $('paintSourceApply').onclick = () => { if (previous && palette) changed(root, structuredClone(palette)); };

  function sync(owner, ground, existing) {
    const game = ground?.look?.material;
    const can = game === ROCK || (game === FOREST && ground.shape === 'patch');
    details.hidden = !can;
    if (!can) { root = previous = palette = null; return; }
    size = pagesFor(ground);
    const detail = owner.userData.source.added.surfacePaint?.surfaces[0].detail;
    type.querySelector('[value=baked]').disabled = size > 16;
    type.title = detail && detail !== 'standard' ? 'Choose Standard detail to use baked pictures.' : '';
    if (root !== owner || material !== game || previous !== existing) {
      root = owner;
      material = game;
      previous = existing;
      palette = structuredClone(existing ?? nativePalette(game));
      if (palette.mode === 'baked' && palette.layers.length === 2)
        palette.layers.push({ id: 'leaves', slot: layerSlots.leaves });
      if (!ready && (details.open || palette.layers.some(l => l.source))) load();
      fields();
    }
  }
  function forStroke(owner, stroke) {
    if (!palette || owner !== root) return null;
    if (previous && previous.mode === 'native') return null;
    if (!previous && palette.mode === 'native') return null;
    const p = structuredClone(previous ?? palette);
    if (p.mode === 'baked' && p.layers.length === 2 && stroke.layer === 'leaves')
      p.layers.push({ id: 'leaves', slot: layerSlots.leaves });
    return p;
  }
  return { sync, forStroke, swatches };
}
