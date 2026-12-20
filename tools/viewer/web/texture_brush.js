// The material for the next stroke belongs to the brush. Only a successful stroke changes
// the piece. The material picker is shared with the top row, with its own offer and action.
import { lookPicker, snapMode } from './editor_state.js';
import { mineRows } from './material_side.js';
import { allowedRepeat } from './paint_palette.js';
import { repeatOf, sameBrush, texturePaint } from './texture_paint.js';
import { stepped, stepsOf } from './snap_steps.js';

const pathOf = ref => ref?.game ?? (ref?.asset ? 'asset:' + ref.asset : null);
const refOf = row => row.mine ? { asset: row.asset, revision: row.revision } : { game: row.path };
const measure = m => m.u + ' × ' + m.v + (m.turn ? ' · ' + m.turn + '°' : '');
const opaque = 'Paint uses opaque textures. Glow, transparency and animation are omitted.';

export function textureBrush({ $, zoneRows }, changed) {
  const pane = $('paintBrush'), choose = $('paintBrushChoose'), select = $('paintBrushLayer');
  const sample = $('paintBrushSample'), name = $('paintBrushName'), help = $('paintBrushHelp');
  const fields = { u: $('paintBrushU'), v: $('paintBrushV'), turn: $('paintBrushTurn') };
  let owner = null, picture = null, layers = [], palette, rows, request;
  const info = ref => rows?.get(pathOf(ref));
  const title = ref => info(ref)?.name ?? ref.asset ?? ref.game.split('.').at(-1);
  sample.onerror = () => { sample.hidden = true; };
  function draw() {
    if (!owner) return;
    const ref = picture?.source, row = info(ref);
    const src = row?.sample ?? (row?.swatch && '/materials/swatches/' + row.swatch + '.png');
    sample.hidden = !src;
    if (src && sample.getAttribute('src') !== src) sample.src = src;
    const active = Boolean(picture);
    name.textContent = active ? title(ref) : 'Brush material';
    name.title = select.title = pathOf(ref) ?? 'Choose a material from Game or Mine';
    layers = texturePaint(palette) ? palette.layers.slice(1) : [];
    let index = active ? layers.findIndex(l => sameBrush(l, picture)) : -1;
    if (active && index === -1) index = layers.push(picture) - 1;
    name.hidden = layers.length > 1;
    select.hidden = !name.hidden;
    if (name.hidden) {
      const names = layers.map(l => title(l.source)), repeated = new Set(), seen = new Set();
      for (const label of names) { if (seen.has(label)) repeated.add(label); seen.add(label); }
      select.replaceChildren(...layers.map((l, i) =>
        new Option(names[i] + (repeated.has(names[i]) ? ' · ' + measure(repeatOf(l)) : ''), i)));
      select.value = String(index);
    }
    $('paintBrushRepeat').hidden = !active;
    const plain = owner.userData.source.added.generated.ground.plain;
    help.textContent = active && palette && !texturePaint(palette)
      ? 'Your next stroke converts the existing blend to opaque textures. Undo restores it.'
      : (plain ? 'Plain uses asphalt under the paint. ' : '') + (active ? opaque : 'Choose from Game or Mine to paint over the current top.');
    if (!active) return;
    const m = repeatOf(picture);
    $('paintBrushScale').textContent = measure(m);
    for (const [k, input] of Object.entries(fields)) if (input !== document.activeElement) input.value = m[k];
  }
  function list() {
    const answer = zoneRows.offerList('paint');
    if (answer !== request) {
      request = answer;
      answer.then(a => {
        if (answer !== request) return;
        rows = new Map([...a.rows, ...mineRows(a)].map(row => [row.path, row]));
        draw();
      }, () => { if (request === answer) request = null; });
    }
    return answer;
  }
  function use(next) {
    picture = next;
    changed();
  }
  choose.onclick = () => {
    if (!owner) return;
    const root = owner;
    const top = zoneRows.materialsFor(root, 'top');
    for (const layer of layers) top.project.add(pathOf(layer.source));
    lookPicker.open({ kind: 'ground', materials: {
      ...top, title: 'Choose a brush material', on: 'paint', list, chip: 'all', current: pathOf(picture?.source),
      zoneWords: 'the brush', does: opaque, noun: 'the brush', onPick: null,
      onChoose: row => {
        if (root !== owner) return;
        const [u, v] = row.repeat ?? [];
        const mapping = { mode: 'size', u, v, turn: 0 };
        use({ source: refOf(row), mapping: allowedRepeat(mapping) ? mapping : repeatOf() });
      },
    } });
  };
  select.onchange = () => use(layers[select.value]);
  for (const [key, input] of Object.entries(fields)) {
    input.onchange = () => {
      if (!picture) return;
      const m = repeatOf(picture), old = m[key];
      m[key] += stepped(input.valueAsNumber - old, stepsOf(snapMode)[key === 'turn' ? 'turn' : 'across']);
      if (allowedRepeat(m)) picture = { source: picture.source, mapping: m };
      input.value = repeatOf(picture)[key];
      draw();
    };
    input.onkeydown = e => { if (e.key === 'Enter') input.blur(); };
  }
  function sync(root, existing) {
    pane.hidden = !root;
    if (root !== owner) picture = null;
    owner = root;
    palette = existing;
    if (!root) return;
    if (!picture && texturePaint(existing)) {
      const last = root.userData.source.added.surfacePaint.surfaces[0].strokes.findLast(s => s.layer);
      picture = existing.layers.find(l => l.id === last?.layer) ?? existing.layers.at(-1);
      if ($('paintFold').open) list();
    }
    draw();
  }
  $('paintFold').addEventListener('toggle', () => { if ($('paintFold').open && owner && picture) list(); });
  const preview = () => picture && !sample.hidden && sample.complete && sample.naturalWidth
    ? { image: sample, ...repeatOf(picture) } : null;
  return { sync, picture: () => picture, preview, clear: () => { picture = null; draw(); }, choose: () => choose.click() };
}
