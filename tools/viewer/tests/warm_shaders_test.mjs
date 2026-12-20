// Opening a saved project can replace a material between polls. No real GPU or page is required.
import assert from 'node:assert/strict';
import { warmShaders } from '../web/warm_shaders.js';

function renderer(parallel, properties) {
  return {
    compile: () => new Set(properties.keys()),
    properties,
    extensions: { has: name => name === 'KHR_parallel_shader_compile' && parallel },
  };
}

for (const parallel of [true, false]) {
  const scene = {}, discarded = {}, replaced = {}, retained = {};
  const properties = new Map();
  let polls = 0;
  properties.set(discarded, {currentProgram: {isReady: () => false}});
  properties.set(replaced, {currentProgram: {isReady: () => false}});
  properties.set(retained, {currentProgram: {isReady() {
    properties.delete(discarded);
    properties.set(replaced, {});
    return ++polls === 2;
  }}});
  assert.equal(await warmShaders(renderer(parallel, properties), scene, {}), scene);
  assert.equal(polls, 2);
  assert.equal(properties.has(discarded), false);
}

// An error occurring after the first asynchronous poll must reach the caller's fallback.
let polls = 0;
const program = {isReady() {
  if (polls++) throw new Error('poll failed');
  return false;
}};
const gpu = renderer(true, new Map([[{}, {currentProgram: program}]]));
await assert.rejects(warmShaders(gpu, {}, {}), /poll failed/);
gpu.compile = () => { throw new Error('compile failed'); };
await assert.rejects(warmShaders(gpu, {}, {}), /compile failed/);
