// Import notes arrive with the scene. Project and prefab messages can arrive later.
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';

const stubs = new Map([
  ['./storage.js', 'export const viewDefault = () => null'],
  ['./document_session.js', 'export const projectsAvailable = () => true'],
  ['./editor_state.js', 'export const data = {}, builderMode = false; export let loadErrorCount = 0; export const fail = n => loadErrorCount = n'],
]);
registerHooks({ resolve: (name, context, next) => stubs.has(name)
  ? { url: 'data:text/javascript,' + encodeURIComponent(stubs.get(name)), shortCircuit: true } : next(name, context) });
const { showImportNotes, addProjectNote } = await import('../web/scene_start.js');
const { data, fail } = await import('./editor_state.js');

class Element {
  constructor(tag) {
    this.tag = tag;
    this.children = [];
    this.textContent = this.className = '';
    this.classList = { toggle: (_, active) => { this.warning = active; } };
  }
  append(child) { this.children.push(child); }
  querySelector(tag) { return this.children.find(el => el.tag === tag); }
  querySelectorAll(selector) { return this.children.filter(el => el.className.split(' ').includes(selector.slice(1))); }
}
const panel = () => {
  const elements = { diagnostics: new Element('div'), issueCount: new Element('span'), copyNotes: new Element('button') };
  return id => elements[id];
};
globalThis.document = { createElement: tag => new Element(tag) };
let copied;
Object.defineProperty(globalThis, 'navigator', { value: { clipboard: { writeText: async value => { copied = value; } } } });
globalThis.setTimeout = fn => fn();

const $ = panel();
data.diagnostics = [{ source: 'Map.A', message: 'one' }, { source: 'Map.A', message: 'two' },
                    { source: 'Map.B', message: 'three' }];
showImportNotes($);
const heading = $('diagnostics').querySelector('p');
assert.equal(heading.textContent, '3 notes across 2 items');
addProjectNote($, 'First project message');
addProjectNote($, 'Second project message');
assert.equal(String($('issueCount').textContent), '5');
assert.equal(heading.textContent, '5 notes');
assert.equal($('copyNotes').hidden, false);
await $('copyNotes').onclick();
assert.equal(copied, 'Map.A\none\ntwo\n\nMap.B\nthree\n\nFirst project message\n\nSecond project message');

const empty = panel();
data.diagnostics = [];
showImportNotes(empty);
assert.equal(empty('copyNotes').hidden, true);
addProjectNote(empty, 'Unmatched edit');
assert.equal(empty('copyNotes').hidden, false);
assert.equal(String(empty('issueCount').textContent), '1');
await empty('copyNotes').onclick();
assert.equal(copied, 'Unmatched edit');

const errors = panel();
data.preview = { notes: [{ source: 'Map.C', message: 'preview' }] };
data.diagnostics = [...data.preview.notes, { source: 'Map.D', message: 'other' }];
fail(2);
showImportNotes(errors);
addProjectNote(errors, 'Saved project record');
assert.equal(errors('issueCount').warning, true);
assert.equal(String(errors('issueCount').textContent), '5');
assert.equal(errors('diagnostics').querySelector('p').textContent, '5 notes');
await errors('copyNotes').onclick();
assert.equal(copied, 'Map.C\npreview\n\nMap.D\nother\n\n2 pieces could not be displayed.\n\nSaved project record');

const prefab = panel();
addProjectNote(prefab, 'Prefab message');
await prefab('copyNotes').onclick();
assert.equal(copied, 'Prefab message');
console.log('scene notes: ok');
