// Scratch opening probe only. Keep comparisons small, without putting a user's scene into a report.
async () => {
  const v = viewer, p = v.project();
  if (!p) throw Error('The map opened without the project');
  const look = document.getElementById('lighting').value;
  if (look === 'game' && !v.post.ready()) throw Error('The Game look is still loading');
  // perf_watch attaches to the first frame with viewer available. An idle scene might skip a draw.
  const end = performance.now() + 10000;
  while (!__probe.frames.length && performance.now() < end) await new Promise(requestAnimationFrame);
  if (!__probe.frames.length) throw Error('No frame of the restored scene was drawn');
  const view = await __probe.settledView;
  if (!view) throw Error('No settled view of the project');
  const entries = performance.getEntriesByType('resource');
  const reads = entries.filter(e => new URL(e.name).pathname === '/projects/' + encodeURIComponent(p.id) + '/project.json');
  const pieces = [...v.roots.values()], shown = pieces.filter(r => r.visible);
  // Include the first actual frame and interaction in the timing, before traversing the scene to hash it.
  const rect = v.renderer.domElement.getBoundingClientRect();
  const began = performance.now();
  v.pick(rect.left + rect.width / 2, rect.top + rect.height / 2);
  const pick = performance.now() - began;
  const digest = async value => {
    const bytes = new TextEncoder().encode(JSON.stringify(value));
    const hash = await crypto.subtle.digest('SHA-256', bytes);
    return [...new Uint8Array(hash)].map(n => n.toString(16).padStart(2, '0')).join('');
  };
  const files = entries.filter(e => /\.(glb|dds|bin|png|jpg|webp)(?:\?|$)/i.test(e.name));
  const pictures = entries.filter(e => new URL(e.name).pathname.startsWith('/generated/baked-pages'));
  const placements = shown.map(r => {
    const o = r.userData.source;
    return [o.sourcePackage, o.layer, o.actor, o.component, r.matrix.toArray(), r.userData.parts.length];
  });
  return {
    id: p.id, revision: p.revision, schema: p.doc.schemaVersion, source: v.data.source.sha256, export: v.data.exporterVersion,
    ready: Math.round(__probe.phases[0].end), frame: Math.round(__probe.frames[0].end), pick, look,
    readAt: Math.round(reads[0]?.startTime ?? -1), reads: reads.length, drafts: __probe.drafts,
    files: files.length, urls: new Set(files.map(e => e.name)).size,
    meshPosts: await __probe.meshPosts(),
    paint: pictures.length ? {
      requests: pictures.length, transferred: pictures.reduce((total, e) => total + e.transferSize, 0),
      first: Math.round(Math.min(...pictures.map(e => e.startTime))),
      last: Math.round(Math.max(...pictures.map(e => e.responseEnd))),
    } : null,
    transferred: files.reduce((n, e) => n + e.transferSize, 0), failures: entries.filter(e => e.responseStatus >= 400).length,
    heap: performance.memory?.usedJSHeapSize ?? null, ...v.renderer.info.memory,
    roots: pieces.length, shown: shown.length, deleted: pieces.filter(r => r.userData.deleted).length,
    dirty: p.dirty, view,
    carried: Object.fromEntries(Object.entries(p.carried).map(([key, list]) => [key, list.length])),
    state: await digest(v.projectState()),
    visible: await digest(placements),
    identities: await Promise.all(placements.map(digest)),
  };
}
