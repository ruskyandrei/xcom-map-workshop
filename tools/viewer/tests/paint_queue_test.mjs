// Paint input remains live while a mesh is being checked.
import assert from 'node:assert/strict';
import { paintQueue } from '../web/paint_queue.js';

const committed = [], errors = [], sizes = [];
const wait = () => new Promise(resolve => setTimeout(resolve, 1));
const queue = paintQueue(async (job, valid) => {
  await job.pause;
  if (job.fail) throw Error('budget');
  if (valid()) committed.push(job.id);
}, n => sizes.push(n), error => errors.push(error.message));

let release;
const pause = new Promise(resolve => { release = resolve; });
queue.push({ id: 1, pause });
queue.push({ id: 2, fail: true });
queue.push({ id: 3 });
queue.push({ id: 4 });
queue.cancel(false);
assert.equal(queue.size(), 3);
const saved = queue.wait();
await wait();
assert.deepEqual(committed, []);
release();
assert.equal(await saved, false);
assert.deepEqual(committed, [1, 3]);
assert.deepEqual(errors, ['budget']);
assert.equal(sizes.at(-1), 0);

let resume;
queue.push({ id: 5, pause: new Promise(resolve => { resume = resolve; }) });
await wait();
queue.push({ id: 6 });
queue.onSaved(() => assert.fail('cancelled save'));
const interrupted = queue.wait();
queue.cancel();
assert.equal(await interrupted, false);
queue.push({ id: 7 });
resume();
const ready = queue.wait();
await new Promise(resolve => queue.onSaved(resolve));
assert.equal(await ready, true);
assert.equal(queue.wait(), null);
assert.deepEqual(committed, [1, 3, 7]);
assert.equal(queue.size(), 0);
