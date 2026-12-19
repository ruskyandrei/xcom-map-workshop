// The editor log's rules on the page (web/log_rules.js) and its queue (web/editor_log.js): the kinds match the server's,
// the minute's frame statistics, the queue kept to its size with errors kept longest, the files an open fetched summed,
// a slow edit hub run, what a freeze happened during, a busy step written only when slow, an open's line with its
// steps; and every undo step the page records has a name, which the log writes.
// Run: node tools/viewer/tests/log_rules_test.mjs
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { changed, consoleWords, cut, during, errorWords, filesSummary, hubSlow, keepQueue, kindCounts, PAGE_KINDS, reportRows, routeOf,
         stats, TEXT_MAX } from '../web/log_rules.js';

// ---- Save a bug report's rows: a project's with its name, the models' original files named with their sizes and off
{
  const rows = reportRows([{ key: 'project', available: true, bytes: 2048, name: 'Bar remix' },
                           { key: 'originals', available: true, checked: false, bytes: 3 << 20,
                             files: [{ name: 'crate: model.glb', bytes: 2 << 20 }, { name: 'post: model.glb', bytes: 1 << 20 }] }]);
  assert.deepEqual(rows.map(r => [r.words, r.checked, r.size]), [['The open project: Bar remix', true, '2 KB'],
    ["Its models' original files: crate: model.glb (2.0 MB), post: model.glb (1.0 MB)", false, '3.0 MB']]);
}

const here = path.dirname(fileURLToPath(import.meta.url)), web = path.join(here, '..', 'web');

// the kinds the page may send are the server's (editor_log.py PAGE_KINDS)
const server = fs.readFileSync(path.join(here, '..', 'editor_log.py'), 'utf8');
const listed = new Set(server.match(/^PAGE_KINDS = \{([^}]*)\}/m)[1].match(/'(\w+)'/g).map(s => s.slice(1, -1)));
assert.deepEqual([...PAGE_KINDS].sort(), [...listed].sort());

// the minute's frame times: mean, 95th percentile and worst, to a tenth
assert.equal(stats([]), null);
assert.deepEqual(stats([16, 17, 15, 100]), { mean: 37, p95: 100, worst: 100 });
const many = Array.from({ length: 100 }, (_, k) => k + 1);
assert.deepEqual(stats(Float32Array.from(many)), { mean: 50.5, p95: 96, worst: 100 });

// the queue kept to its size: the oldest that are not errors go first, then errors if it must
const queue = [{ kind: 'error', n: 0 }, { kind: 'edit', n: 1 }, { kind: 'edit', n: 2 }, { kind: 'error', n: 3 }, { kind: 'edit', n: 4 }];
assert.equal(keepQueue(queue, 3), 2);
assert.deepEqual(queue.map(e => e.n), [0, 3, 4]);
assert.equal(keepQueue(queue, 1), 2);
assert.deepEqual(queue.map(e => e.n), [3]);

// the files an open fetched: their count, bytes, summed time and the five slowest, by their path
const files = filesSummary([
  { name: 'http://127.0.0.1:8768/cache/URB_Bar/scene.json?x=1', duration: 900.4, transferSize: 1000 },
  ...Array.from({ length: 6 }, (_, k) => ({ name: `http://127.0.0.1:8768/cache/URB_Bar/mesh-${k}.glb`, duration: k * 10, transferSize: 0, encodedBodySize: 100 })),
]);
assert.equal(files.n, 7);
assert.equal(files.bytes, 1600);
assert.equal(files.took, 1050);
assert.deepEqual(files.slowest.map(f => f.route), ['/cache/URB_Bar/scene.json', '/cache/URB_Bar/mesh-5.glb', '/cache/URB_Bar/mesh-4.glb',
                                                   '/cache/URB_Bar/mesh-3.glb', '/cache/URB_Bar/mesh-2.glb']);
assert.equal(routeOf('/maps.json?q=1'), '/maps.json');

// a slow edit hub run names its slow refreshes; a quick one is not written
assert.equal(hubSlow('edit', 20, [['marks', 15]]), null);
assert.deepEqual(hubSlow('edit', 80.4, [['marks', 4], ['lights', 60.2], ['project', 12]]),
                 { step: 'edit hub: edit', took: 80, parts: [{ name: 'lights', took: 60 }, { name: 'project', took: 12 }] });
assert.notEqual(hubSlow('edit', 20, [], 16), null);         // (Record in detail's lower mark)

// what a freeze happened during: the newest busy step, else the last event
assert.equal(during([{ words: 'Pasting' }, { words: 'Building the pieces' }], null), 'Building the pieces');
assert.equal(during([], { kind: 'edit', step: 'Paste' }), 'edit: Paste');
assert.equal(during([], { kind: 'frames' }), 'frames');
assert.equal(during([], null), 'idle');

// errors and console lines as words with their stack; texts cut
const error = new Error('x is undefined');
assert.equal(errorWords(error).words, 'x is undefined');
assert.ok(errorWords(error).stack.includes('log_rules_test'));
assert.deepEqual(errorWords('plain'), { words: 'plain' });
assert.deepEqual(errorWords({ code: 3 }), { words: '{"code":3}' });
assert.equal(consoleWords(['a piece not drawn:', error]).words, 'a piece not drawn: x is undefined');
assert.ok(consoleWords(['a', error]).stack);
assert.equal(cut('x'.repeat(TEXT_MAX + 5)).length, TEXT_MAX + 1);

// a selection's kinds, and what changed in the view
assert.deepEqual(kindCounts(['a', 'b', 'c'], id => (id === 'c' ? 'light' : 'piece')), { piece: 2, light: 1 });
assert.equal(changed({ look: 'game', view: 'Normal' }, { look: 'game', view: 'Normal' }), null);
assert.deepEqual(changed({ look: 'game', view: 'Normal' }, { look: 'neutral', view: 'Normal' }), { look: 'neutral' });
assert.deepEqual(changed(null, { look: 'game' }), { look: 'game' });

// every undo step an area records has a name (the edit line's step)
for (const file of fs.readdirSync(web).filter(f => f.endsWith('.js'))) {
  const code = fs.readFileSync(path.join(web, file), 'utf8');
  for (const m of code.matchAll(/gizmo\.record\(([^\n]{0,40})/g))
    assert.match(m[1], /^\{ label: '[^']+',/, `${file}: an undo step with no name (gizmo.record({ label: '…', … }))`);
}

// the queue: a busy step written only when slow, an open with its steps (performance.now stubbed)
let clock = 1000;
const realNow = performance.now.bind(performance);
performance.now = () => clock;
const log = await import('../web/editor_log.js');
const quick = log.beginStep('Selecting'); clock += 40; log.endStep(quick);
const slow = log.beginStep('Pasting'); clock += 450; log.endStep(slow, { done: 12, total: 12 });
const opening = log.openTimer('project', 'Bar remix');
clock += 300; opening.step('edits');
clock += 50; opening.done({ revision: 3 });
log.hubRun('edit', 70, [['lights', 65]]);
performance.now = realNow;
// (the module's queue, read through what it would send: logEvent's events are kept in order)
const sent = [];
globalThis.fetch = async (url, init) => { sent.push(JSON.parse(init.body)); return { ok: true, json: async () => ({}) }; };
const shown = { visibilityState: 'visible', addEventListener() {} };
globalThis.document = shown;
globalThis.window = { addEventListener() {}, screen: { width: 1200, height: 900 }, innerWidth: 800, innerHeight: 600 };
Object.defineProperty(globalThis, 'navigator', { value: { userAgent: 'node' }, configurable: true });
Object.assign(globalThis, { devicePixelRatio: 1, location: { search: '', origin: '' } });
const gl = { getExtension: () => null, getParameter: () => 'a graphics card', RENDERER: 1, VENDOR: 2 };
const made = log.createEditorLog({
  renderer: { getContext: () => gl, capabilities: { isWebGL2: true, maxTextureSize: 16384 }, extensions: { has: () => true },
              domElement: { addEventListener() {}, width: 1, height: 1 }, info: { render: {}, memory: {} }, getPixelRatio: () => 1 },
  camera: { position: { x: 0, y: 0, z: 0 } }, controls: { target: { x: 0, y: 0, z: 0 } },
  view: () => ({ look: 'game' }), selection: () => ({ count: 0, kinds: {} }) });
await made.flush();
const events = sent.flatMap(b => b.events);
const kinds = events.map(e => e.kind);
assert.deepEqual(kinds.filter(k => k !== 'page'), ['slow', 'open', 'slow']);
assert.deepEqual(events.find(e => e.kind === 'slow'), { kind: 'slow', at: events[0].at, step: 'Pasting', took: 450, done: 12, total: 12 });
const open = events.find(e => e.kind === 'open');
assert.deepEqual([open.what, open.name, open.took, open.revision], ['project', 'Bar remix', 350, 3]);
assert.deepEqual(open.steps, [{ step: 'edits', took: 300 }]);
assert.equal(events.find(e => e.kind === 'page').gpu, 'a graphics card');
assert.equal(events.find(e => e.kind === 'page').screen, '1200x900');
assert.equal(events.find(e => e.kind === 'page').window, '800x600');
assert.equal(sent[0].tab, log.TAB);
process.exit(0);      // (the log's timers would keep node waiting)
