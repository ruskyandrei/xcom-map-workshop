// The editor log on the page (editor log plan; the log's form is research/editor-contracts.md section 18). Any module
// writes an event with logEvent(kind, fields); a busy step is timed with beginStep and endStep (busy.js), an open with
// openTimer, a frame with frameDrawn (app.js's draw loop). The events wait here and createEditorLog, made as the page
// starts, posts them to the server (POST /log) every few seconds and as the tab closes, and listens for what no module
// says: the page's errors, the console's errors and warnings, the browser's long tasks, the files an open fetched, the
// lost WebGL context, and what changed in the view and the selection. The server writes them into the session's file,
// every folder scrubbed (editor_log.py); nothing is sent anywhere else.
//
// The top level only declares (node imports the modules that import this): its state is the queue, the busy steps
// under way, the frame times and the made log (`made`), which createEditorLog sets.
import { ask, call } from './api.js';
import { changed, consoleWords, cut, during, errorWords, filesSummary, FRAMES_DETAILED, FRAMES_EVERY, FRAMES_KEPT, FREEZE,
         GAP_FREEZE, hubSlow, keepQueue, KEEP, POST_MAX, SELECT_JOIN, SEND_AT, SEND_EVERY, SLOW_HUB,
         SLOW_STEP, stats } from './log_rules.js';

const queue = [];             // the events not sent yet
const steps = [];             // the busy steps under way: { words, t0 }
const files = [];             // the resource timings not yet summed by an open: { name, startTime, duration, ... }
let lost = 0;                 // events dropped while the server could not be reached (sent with the next post)
let last = null;              // the newest event (what a freeze happened during)
let made = null;              // createEditorLog's: { soon, detailed, frameLine } once the page has started
// the frame times since the last frames line (frameDrawn)
const cpuTimes = new Float32Array(FRAMES_KEPT), gapTimes = new Float32Array(FRAMES_KEPT);
let frames = 0, lastBegan = 0, lastLine = 0;
/** The events waiting sent now (a browser check; a bug report's window before it asks for the zip). */
export const flushLog = () => made?.flush();
/** The page's tab, as the server's lines name it. */
export const TAB = Math.random().toString(16).slice(2, 10);

/** An event for the log (a kind of log_rules.js PAGE_KINDS, its fields as the contract says). */
export function logEvent(kind, fields = {}) {
  const event = { kind, at: Date.now(), ...fields };
  queue.push(event);
  if (kind !== 'freeze' && kind !== 'frames') last = event;      // (what the user did, for a freeze's `during`)
  lost += keepQueue(queue, KEEP);
  if (kind === 'error' || queue.length >= SEND_AT) made?.soon();
}

/** A busy step begun (busy.js): what endStep is given back. */
export function beginStep(words) {
  const step = { words: cut(words, 200), t0: performance.now() };
  steps.push(step);
  return step;
}
/** A busy step ended: written when it took SLOW_STEP or longer, with `fields` (its count). */
export function endStep(step, fields = {}) {
  const at = steps.indexOf(step);
  if (at >= 0) steps.splice(at, 1);
  const took = performance.now() - step.t0;
  if (took >= SLOW_STEP) logEvent('slow', { step: step.words, took: Math.round(took), ...fields });
}

/** An edit hub run timed (edit_hub.js): `parts` [[name, ms]]; written when slow (with Record in detail, from 16 ms). */
export function hubRun(run, took, parts) {
  const line = hubSlow(run, took, parts, made?.detailed() ? 16 : SLOW_HUB);
  if (line) logEvent('slow', line);
}

/** An open timed from now (or from `from`, a performance.now() time: 0 for the page's own start): step(name) marks
 *  the end of a step, done(fields) writes the `open` line with the files fetched since it began. */
export function openTimer(what, name, from = performance.now()) {
  const marks = [], under = { words: `Opening the ${what}${name ? ` ${name}` : ''}`, t0: from };
  steps.push(under);              // (a freeze while it opens happened during the open)
  let at = from;
  return {
    step(step) { const now = performance.now(); marks.push({ step, took: Math.round(now - at) }); at = now; },
    done(fields = {}) {
      const ended = performance.now(), fetched = files.filter(e => e.startTime >= from);
      if (steps.includes(under)) steps.splice(steps.indexOf(under), 1);
      files.length = 0;         // (summed once: the next open sums what is fetched after it)
      logEvent('open', { what, name, took: Math.round(ended - from), steps: marks, files: filesSummary(fetched), ...fields });
    },
  };
}

/** A frame drawn (app.js's draw loop): `began` and `ended`, performance.now() times. The minute's line is written
 *  from them; a gap of GAP_FREEZE between frames is a freeze where the browser has no long tasks. */
export function frameDrawn(began, ended) {
  if (lastBegan && document.visibilityState === 'visible') {
    const gap = began - lastBegan;
    if (!made?.longTasks && gap >= GAP_FREEZE) logEvent('freeze', { took: Math.round(gap), during: during(steps, last), by: 'frames' });
    if (frames < FRAMES_KEPT) { cpuTimes[frames] = ended - began; gapTimes[frames] = gap; frames++; }
  }
  lastBegan = began;
  if (!lastLine) lastLine = ended;
  if (made && ended - lastLine >= (made.detailed() ? FRAMES_DETAILED : FRAMES_EVERY)) made.frameLine();
}

/**
 * The log started: `renderer`, `camera` and `controls` are the page's; `view()` gives what is on screen now ({look,
 * view, tool, floors, shadows}) and `selection()` the things picked ({count, kinds}). Returns { flush, detailed,
 * setDetailed }.
 */
export function createEditorLog({ renderer, camera, controls, view, selection }) {
  let on = true, detailed = false, sending = false, timer = null, longTasks = false;
  let seen = null, picked = '';

  // the minute's frames line, and a new minute begun
  function frameLine() {
    if (frames && document.visibilityState === 'visible') {
      const info = renderer.info, t = controls.target, p = camera.position;
      logEvent('frames', {
        seconds: Math.round((performance.now() - lastLine) / 1000), frames, cpu: stats(cpuTimes.subarray(0, frames)),
        gap: stats(gapTimes.subarray(0, frames)), calls: info.render.calls, triangles: info.render.triangles,
        programs: info.programs?.length ?? null, textures: info.memory.textures, geometries: info.memory.geometries,
        heapMb: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) : null,
        canvas: `${renderer.domElement.width}x${renderer.domElement.height}`, pixelRatio: renderer.getPixelRatio(),
        // (game units: the page's y is up)
        camera: [p.x, p.z, p.y, t.x, t.z, t.y].map(v => Math.round(v)), ...safe(view) });
    }
    frames = 0; lastLine = performance.now();
  }
  const safe = read => { try { return read() ?? {}; } catch { return {}; } };

  async function send(beacon = false) {
    if (!on || (sending && !beacon) || !queue.length) return;
    const batch = queue.splice(0, POST_MAX), body = JSON.stringify({ tab: TAB, events: batch, ...(lost ? { lost } : {}) });
    const was = lost;
    lost = 0;
    if (beacon) {
      // (as plain text: a beacon of another type is refused by some browsers; the server reads it as JSON)
      if (!navigator.sendBeacon?.('/log', new Blob([body], { type: 'text/plain' }))) { queue.unshift(...batch); lost = was; }
      return;
    }
    sending = true;
    try {
      const response = await fetch('/log', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body });
      if (!response.ok && response.status >= 500) throw new Error(String(response.status));
      const answer = await response.json().catch(() => ({}));
      if (answer.on === false) { on = false; queue.length = 0; }
    } catch {
      // the server restarting: kept for the next one, the oldest dropped past KEEP
      queue.unshift(...batch);
      lost = was + keepQueue(queue, KEEP);
    } finally { sending = false; }
    if (queue.length >= SEND_AT) soon();
  }
  function soon() { clearTimeout(timer); timer = setTimeout(() => void send(), 1000); }

  // what changed in the view and the selection, looked at twice a second (a selection's changes joined)
  function watch() {
    const now = safe(view), { shadows, ...shown } = now, diff = changed(seen, shown);
    if (seen && diff) {
      if ('look' in diff) frameLine();
      logEvent('view', diff);
    }
    seen = shown;
    const sel = safe(selection), key = `${sel.count ?? 0}|${JSON.stringify(sel.kinds ?? {})}`;
    if (key !== picked) { picked = key; logEvent('select', { count: sel.count ?? 0, kinds: sel.kinds ?? {} }); }
  }

  function pageLine() {
    const gl = renderer.getContext(), debug = gl.getExtension('WEBGL_debug_renderer_info');
    logEvent('page', {
      browser: navigator.userAgent,
      gpu: debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
      gpuVendor: debug ? gl.getParameter(debug.UNMASKED_VENDOR_WEBGL) : gl.getParameter(gl.VENDOR),
      webgl2: renderer.capabilities.isWebGL2, maxTexture: renderer.capabilities.maxTextureSize,
      compressedTextures: renderer.extensions.has('WEBGL_compressed_texture_s3tc'),
      screen: `${window.screen.width}x${window.screen.height}`, window: `${window.innerWidth}x${window.innerHeight}`, pixelRatio: devicePixelRatio,
      memoryGb: navigator.deviceMemory ?? null, cpus: navigator.hardwareConcurrency ?? null, address: location.search });
  }

  // the page's errors, the console's, the WebGL context lost
  window.addEventListener('error', e => {
    if (!(e instanceof ErrorEvent)) return;
    logEvent('error', { where: 'page', ...errorWords(e.error ?? e.message), ...(e.filename ? { source: `${e.filename.replace(location.origin, '')}:${e.lineno}:${e.colno}` } : {}) });
  });
  window.addEventListener('unhandledrejection', e => logEvent('error', { where: 'promise', ...errorWords(e.reason) }));
  for (const level of ['error', 'warn']) {
    const original = console[level].bind(console);
    console[level] = (...args) => {
      try { logEvent('error', { where: 'console', level, ...consoleWords(args) }); } catch { /* the log never stops the page */ }
      original(...args);
    };
  }
  renderer.domElement.addEventListener('webglcontextlost', () => logEvent('error', { where: 'webgl', words: 'The WebGL context was lost: the page draws nothing until it is reloaded.' }));
  // the browser's long tasks (Chromium's), and the files fetched (each open sums its own)
  try {
    if (PerformanceObserver.supportedEntryTypes?.includes('longtask')) {
      new PerformanceObserver(list => {
        for (const e of list.getEntries()) if (e.duration >= FREEZE) logEvent('freeze', { took: Math.round(e.duration), during: during(steps, last) });
      }).observe({ type: 'longtask' });
      longTasks = true;
    }
    new PerformanceObserver(list => {
      for (const e of list.getEntries()) files.push({ name: e.name, startTime: e.startTime, duration: e.duration, transferSize: e.transferSize, encodedBodySize: e.encodedBodySize });
      if (files.length > 50000) files.splice(0, files.length - 50000);
    }).observe({ type: 'resource', buffered: true });
  } catch { /* a browser without them: the frame gaps stand in for long tasks */ }
  document.addEventListener('visibilitychange', () => {
    lastBegan = 0;                // (no frames drawn while hidden: no gap counted across it)
    if (document.visibilityState === 'hidden') void send(true);
  });
  window.addEventListener('pagehide', () => void send(true));

  made = { soon, detailed: () => detailed, frameLine, longTasks, flush: () => send() };
  pageLine();
  setInterval(() => void send(), SEND_EVERY);
  setInterval(watch, SELECT_JOIN);
  ask('/log.json').then(status => {
    if (!status) return;
    on = status.on !== false;
    detailed = Boolean(status.detailed);
    if (!on) queue.length = 0;
  });

  return {
    flush: () => send(),
    detailed: () => detailed,
    /** Record in detail on or off (until the server stops): every request written, a frames line every 5 s. */
    async setDetailed(value) {
      detailed = Boolean((await call('POST', '/log/detail', { on: Boolean(value) })).detailed);
      return detailed;
    },
  };
}
