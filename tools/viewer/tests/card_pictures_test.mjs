// A model's card picture (web/models_tab.js pictureOf) is kept by what it shows, the listing's `drawn` (asset_page.py
// drawn_of: its content and each material its slots are bound to): the same `drawn` reuses the picture drawn, another
// draws it anew; a listing from before `drawn` keeps it by the digest (stage M5). On a stand-in document.
// Run: node tools/viewer/tests/card_pictures_test.mjs
import assert from 'node:assert/strict';

class Element {
  constructor(tag) { this.tagName = tag; this.children = []; this.dataset = {}; this.listeners = {}; }
  append(...c) { this.children.push(...c); }
  querySelector(selector) { return this.children.find(c => c.className?.split(' ').some(name => '.' + name === selector)) ?? null; }
  getContext() { return { drawImage: () => {} }; }
  addEventListener(type, f) { (this.listeners[type] ??= []).push(f); }
}
globalThis.document = { createElement: tag => new Element(tag) };
const { createModelsTab } = await import('../web/models_tab.js');

const asked = [];
const els = { box: new Element('div'), list: new Element('div'), note: new Element('p'), foot: new Element('p'), tag: new Element('select'),
              sort: new Element('select'), favourites: new Element('input'), inMap: new Element('input'), all: new Element('button'),
              filter: new Element('input') };
els.box.append(Object.assign(new Element('details'), { id: 'modelDetails', className: 'fold librarydetails', hidden: true }));
const tab = createModelsTab({ els, listing: async () => ({ models: [] }), onChoose: () => {}, prepare: async id => { asked.push(id); return null; },
                              paint: () => true, release: { holding: false, snapshot: () => ({}), releaseWhenIdle: async () => {} },
                              placements: () => 0, onAll: () => {} });
// every waiting picture asked for and settled, a frame at a time
async function settle() {
  for (let k = 0; k < 20; k++) { tab.drawThumbs(); await new Promise(r => setTimeout(r, 0)); }
}
const kiosk = { id: 'kiosk', state: 'ok', digest: 'd1', drawn: 'w1' };
tab.pictureOf(kiosk);
await settle();
assert.deepEqual(asked, ['kiosk'], 'drawn once');
tab.pictureOf({ ...kiosk });
await settle();
assert.deepEqual(asked, ['kiosk'], 'the same drawn: the picture kept');
tab.pictureOf({ ...kiosk, drawn: 'w2' });       // (a material its slot is bound to saved since: the model's digest the same)
await settle();
assert.deepEqual(asked, ['kiosk', 'kiosk'], 'another drawn: drawn anew');
const older = { id: 'crate', state: 'ok', digest: 'c1' };
tab.pictureOf(older); tab.pictureOf({ ...older });
await settle();
assert.deepEqual(asked, ['kiosk', 'kiosk', 'crate'], 'no drawn: kept by its digest');

console.log('card_pictures: ok');
