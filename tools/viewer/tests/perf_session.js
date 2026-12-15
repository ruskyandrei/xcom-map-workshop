// Executed only by the scratch probe on Bar. Return numbers, never mesh or material references.
async () => {
  const v = viewer, T = await import('three'), report = {}, sleep = ms => new Promise(r => setTimeout(r, ms));
  const wait = async ready => {
    const end = performance.now() + 60000;
    while (!ready() && performance.now() < end) await sleep(30);
    if (!ready()) throw Error('Session step timed out');
  };
  const start = performance.now(), stop = __probe.begin('Add panel');
  v.setLibraryScope('map'); v.showPieces(true);
  const list = document.getElementById('libList'), filter = document.getElementById('libFilter');
  // A pre-drawn icon below the fold is not a usable piece preview.
  const icons = new Set(v.pieces.entries().filter(e => e.light || e.spawnAdd || e.diagonal || e.zone).map(e => String(e.id)));
  await wait(() => {
    const bounds = list.getBoundingClientRect();
    return [...list.querySelectorAll('canvas[data-drawn]')].some(canvas => {
      const r = canvas.getBoundingClientRect();
      return r.bottom > bounds.top && r.top < bounds.bottom && !icons.has(canvas.parentElement.dataset.id);
    });
  });
  report.firstPreview = performance.now() - start;
  const rows = () => [list.children.length, list.querySelectorAll('canvas').length];
  report.previews = [rows()];
  for (const at of [1, 0.3, 0.8, 0]) {
    list.scrollTop = at * list.scrollHeight;
    await sleep(180);
    report.previews.push(rows());
  }
  const filtering = performance.now();
  filter.value = 'wall'; filter.dispatchEvent(new Event('input'));
  report.filter = performance.now() - filtering;
  filter.value = ''; filter.dispatchEvent(new Event('input'));
  v.showPieces(false); stop();
  const name = 'Session check', names = await fetch('/projects/output-names', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({ name, map:v.mapId, target:null })
  }).then(r => r.json());
  if (!await v.saveProject({ name, output:names.output })) throw Error('Initial save failed');
  const key = v.projectState();
  const ids = [...v.roots].filter(([,r]) => r.visible && !r.userData.source.hidden).slice(0,250).map(([id]) => id);
  v.gizmo.setSelection(ids, ids[0]); v.select(ids[0],false,true);
  const clip = v.snapshot(), move = new T.Matrix4().makeTranslation(200,0,200);
  report.batches = [];
  for (const look of ['neutral','game','game','neutral','game','neutral']) {
    v.setLook(look);
    if (look === 'game') await wait(() => v.post.ready());
    const done = __probe.begin(look + ' paste and undo');
    const n = (await v.pasteSnapshot(clip, move)).length;
    await sleep(360);
    v.gizmo.undo(); v.select(null); await sleep(360);
    if (v.projectState() !== key) throw Error('Undo no longer matches the saved project');
    report.batches.push({ look, n, ...v.renderer.info.memory, jsHeapEstimate: performance.memory?.usedJSHeapSize ?? null });
    done();
  }
  v.setLightsShown(true);
  const light = v.lightRoots.get('light:6779');
  v.select(light.userData.source.id);
  const matrix = light.matrix.clone(); matrix.elements[13] += 24;
  v.gizmo.transform([light],[matrix],[null],'Move light');
  v.setLightsShown(false);
  for (const floor of ['1','all']) {
    document.querySelector('#floor button[data-value="'+floor+'"]').click();
    await sleep(300);
  }
  await sleep(1000);
  if (key === v.projectState() || !v.dirty() || !await v.saveProject() || v.dirty()) throw Error('Light save failed');
  report.revision = v.project().revision;
  report.frames = { frames:__probe.frames, wanted:__probe.frames.length, visibility:document.visibilityState };
  return report;
}
