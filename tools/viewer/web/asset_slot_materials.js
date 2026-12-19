// A model's slot bound to one of the user's materials made from pictures (the asset library plan, 8.5; stage L4b): the
// asset view's Materials fold gives each slot Choose… (the look picker's Materials side, the user's materials alone:
// the record takes a game material for a slot, `{game}`, but the Build makes a slot only in the file's own material or
// one of the user's, so only those are offered) and Reset (the file's own again). The record keeps it as
// `slots[k].material` ({asset, revision}); the stage draws it at once, the slot's parts in that material's page
// material (material_page.py), as the Build writes it.
//
// createSlotMaterials takes what it needs of the asset view and app.js as one argument object; asset_view.js calls
// rows(slot) as it draws the fold and draw(state) after each edit.
import { call } from './api.js';
import { readMaterial } from './asset_api.js';
import { data, lookPicker } from './editor_state.js';

const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };

export function createSlotMaterials({ holder, material, materialCache, materialKey, track, prepare, flashHint, onBind }) {
  const names = new Map();      // material id -> its name, from the offer's rows and the pages read
  const pages = new Map();      // id|revision -> a promise of its page material's id (its tables registered)
  function pageOf(ref) {
    const key = `${ref.asset}|${ref.revision}`;
    if (!pages.has(key)) {
      pages.set(key, readMaterial(ref.asset).then(page => {
        names.set(ref.asset, page.name);
        for (const [k, t] of Object.entries(page.textures ?? {})) data.textures[k] ??= { ...t };
        for (const [k, m] of Object.entries(page.materials ?? {})) data.materials[k] ??= m;
        return page.material;
      }).catch(() => { pages.delete(key); return null; }));
    }
    return pages.get(key);
  }
  /** The slot's row in the Materials fold: what it is drawn in, Choose… and Reset (`state`: the asset view's model
   *  open; `slot`: the page record's slot). */
  function rows(state, slot, readOnly) {
    const bound = state.edit.slots?.find(s => s.name === slot.name)?.material ?? null;
    const words = bound ? `Yours: ${names.get(bound.asset) ?? bound.asset} (revision ${bound.revision})` : "the file's own";
    const choose = el('button', { type: 'button', textContent: 'Choose…', disabled: readOnly,
                                  title: `One of your materials made from pictures for the slot "${slot.name}", in place of the file's own` });
    choose.onclick = () => openPicker(state, slot.name, bound);
    const reset = el('button', { type: 'button', textContent: 'Reset', hidden: !bound, disabled: readOnly,
                                 title: `The file's own material again on "${slot.name}" (one undo step; drawn once it is saved)` });
    reset.onclick = () => onBind(slot.name, null);
    const row = el('div', { className: 'row slotbind' }, el('span', { className: 'lightnote', textContent: `Drawn in ${words}` }), choose, reset);
    row.dataset.slot = slot.name;
    return [row];
  }
  function openPicker(state, name, bound) {
    lookPicker.open({ kind: 'slot', side: 'materials', materials: {
      title: `A material for the slot "${name}"`, on: 'slot', chip: 'mine',
      list: () => call('POST', '/materials/offer.json', { on: 'slot' }).then(a => {
        for (const r of a.mine ?? []) names.set(r.asset, r.name);
        return { ...a, offered: (a.mine ?? []).filter(r => r.status === 'offered').length };
      }),
      prepare: row => prepare('slot', row), project: new Set(), current: bound ? `asset:${bound.asset}` : null, here: '',
      zoneWords: `the slot "${name}"`, noun: "a model's slot",
      does: "A material from your pictures in place of the file's own; Reset gives the file's own back",
      onChoose: row => onBind(name, { asset: row.asset, revision: row.revision }),
    } });
  }
  /** The stage's parts drawn in the materials the edit binds their slots to (`record` the page record: a part's slot
   *  is its mesh section's). A slot bound in the record and reset in the edit keeps the bound one until it is saved. */
  async function draw(state) {
    const sections = state.record.mesh?.sections ?? [];
    const want = new Map();
    for (const s of state.edit.slots ?? []) if (s.material) want.set(s.name, s.material);
    let i = 0;
    const parts = [];
    holder.traverse(o => { if (o.isMesh && !o.userData.lightmapLine) parts.push([o, sections[i++]]); });
    for (const [part, slotIndex] of parts) {
      const slot = state.record.slots?.[slotIndex];
      const ref = slot ? want.get(slot.name) : null;
      if (!ref) { if (part.userData.boundDrawn) { part.material = part.userData.boundDrawn; delete part.userData.boundDrawn; } continue; }
      if (slot.binding && slot.binding.asset === ref.asset && slot.binding.revision === ref.revision) continue;     // (as saved)
      const id = await pageOf(ref);
      if (!id) { flashHint(`${ref.asset} can't be drawn: it can't be read from your library`); continue; }
      const [key, tint] = materialKey({}, id);
      track(materialCache, key, () => material(id, tint));
      const mat = await materialCache.get(key).catch(() => null);
      if (!mat) continue;
      part.userData.boundDrawn ??= part.material;
      part.material = mat;
    }
  }
  return { rows, draw, nameOf: id => names.get(id) ?? null };
}
