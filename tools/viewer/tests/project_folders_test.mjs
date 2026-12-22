// What is visible, what a folder tick acts on, and which revision Save as offers to replace.
import assert from 'node:assert/strict';
import { replacement, sections } from '../web/project_folder_rules.js';

const root = { id: 1, name: 'Yard', folder: '' };
const city = { id: 2, name: 'Yard', folder: 'City' };
const night = { id: 3, name: 'Yard', folder: 'City/Night' };
const folders = ['City', 'City/Night', 'Empty'], rows = [root, city, night], folded = new Set(['City']);
const displayed = parts => parts.flatMap(g => g.rows.map(p => p.id));
assert.deepEqual(displayed(sections([], [root], folded)), [1]);
const groups = sections(folders, rows, folded);
assert.deepEqual(groups.map(g => g.folder), [...folders, '']);
assert.deepEqual(groups[0].items, [city]);
assert.deepEqual(displayed(groups), [3, 1]);
assert.deepEqual(displayed(sections(folders, [city], folded, { search: true })), [2]);
assert.ok(folded.has('City'));
const all = [...rows, { id: 4, folder: 'City' }, { id: 5, folder: 'City', error: 'Unreadable file' }];
const [filtered] = sections(folders, [city], folded, { filtered: true, all });
assert.deepEqual(filtered.items, [city]);
assert.deepEqual(filtered.rows, []);
assert.deepEqual(filtered.whole, [2, 4]);
assert.deepEqual(sections(folders, [night], folded, { filtered: true }).map(g => g.folder), ['City/Night']);
assert.equal(replacement(rows, 'City', ' yard ', root), city);
assert.equal(replacement(rows, '', 'Yard', city), root);
assert.equal(replacement(rows, 'Empty', 'Yard', city), null);
assert.equal(replacement([{ ...night, error: 'bad file' }], 'City/Night', 'Yard'), null);
assert.equal(replacement(rows, 'City/Night', 'Yard', city), night);
