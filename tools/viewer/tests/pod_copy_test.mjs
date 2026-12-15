// Pod templates must have the same eligibility and explanation on the page and in change lists.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { copyTemplateWhy } from '../web/spawns_view.js';

const url = new URL('../../mapmaking/tests/pod_copy_cases.json', import.meta.url);
for (const [pod, reason] of JSON.parse(readFileSync(url, 'utf8'))) {
  assert.equal(copyTemplateWhy(pod), reason);
}
