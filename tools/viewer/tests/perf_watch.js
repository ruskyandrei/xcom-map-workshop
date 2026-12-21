// Injected by perf_probe before navigation. Keep only numbers and names, never scene objects.
(() => {
  const now = () => performance.now(), phases = [], tasks = [], overlays = [], frames = [];
  const begin = label => {
    const interval = { label, start: now() };
    phases.push(interval);
    return () => { interval.end = now(); };
  };
  const opened = begin('open');
  const watch = window.__probe = { begin, opened, frames, tasks, phases, overlays, drafts: 0 };
  performance.setResourceTimingBufferSize(30000);
  const fetch = window.fetch, meshes = [];
  watch.meshPosts = async () => ({ count: meshes.length, distinct: new Set(await Promise.all(meshes)).size });
  window.fetch = function(url, options) {
    if (options?.method === 'PUT' && String(url).includes('recovery.json')) watch.drafts++;
    // The same mesh POST URL can carry hundreds of different pieces. Keep only a digest.
    if (options?.method === 'POST' && typeof options.body === 'string' && !phases[0].end) {
      const path = new URL(url, location.href).pathname;
      if (path.startsWith('/generated/') && path.endsWith('.glb')) {
        const bytes = new TextEncoder().encode(options.body);
        meshes.push(crypto.subtle.digest('SHA-256', bytes).then(hash => path + ':' + new Uint8Array(hash).join(',')));
      }
    }
    return fetch.call(this, url, options);
  };
  const observer = new PerformanceObserver(list => tasks.push(...list.getEntries().map(t =>
    ({ start: t.startTime, end: t.startTime + t.duration }))));
  observer.observe({ entryTypes: ['longtask'] });
  let overlay = null;
  new MutationObserver(() => {
    const shown = ['loading', 'busyMark'].some(id => document.getElementById(id)?.hidden === false);
    if (shown && !overlay) { overlay = { start: now() }; overlays.push(overlay); }
    if (!shown && overlay) { overlay.end = now(); overlay = null; }
  }).observe(document, { attributes: true, attributeFilter: ['hidden'], childList: true, subtree: true });

  const request = window.requestAnimationFrame.bind(window);
  let current, installed = false;
  window.requestAnimationFrame = callback => request(time => {
    const v = window.viewer;
    if (v && !installed) {
      installed = true;
      const info = v.renderer.info, reset = info.reset, update = v.world.updateMatrixWorld;
      info.reset = function() {
        if (current) {
          current.before = now() - current.start;
          current.shadow = v.renderer.shadowMap.needsUpdate;
        }
        return reset.call(this);
      };
      v.world.updateMatrixWorld = function(...args) {
        if (current) current.worlds++;
        return update.apply(this, args);
      };
    }
    current = { start: now(), worlds: 0 };
    try { callback(time); }
    finally {
      if (current.before !== undefined && current.worlds) {
        frames.push({ ...current, end: now(), calls: v.renderer.info.render.calls });
        // Capture the restored camera two animation ticks after the first draw, even if the scene goes idle.
        if (frames.length === 1 && v.project?.()) watch.settledView = new Promise(resolve =>
          request(() => request(() => resolve([v.camera.position.toArray(), v.controls.target.toArray()]))));
      }
      current = null;
    }
  });
  watch.sample = async (label, count, limit = 10000) => {
    const done = begin(label), first = frames.length, end = now() + limit;
    while (frames.length - first < count && now() < end) await new Promise(r => setTimeout(r, 16));
    done();
    return { visibility: document.visibilityState, wanted: count, frames: frames.slice(first, first + count) };
  };
  watch.resources = () => performance.getEntriesByType('resource').map(r =>
    [new URL(r.name).pathname, r.transferSize, r.duration, r.responseStatus]);
})();
