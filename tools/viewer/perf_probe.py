"""Times the editor's page on a map and a prefab, by hand, before and after a change that should make it faster
(private/plans/done/sturdier-prefabs-faster-editor-plan.md, P6 and L4). Not a test: times differ by computer, and
nothing here has a pass mark. The numbers go into the change's ledger entry.

  python -B tools/viewer/perf_probe.py --map <map id> [--prefab <prefab file.json>] [--port 8796] [--pieces 500]
      [--headed] [--cache <cache>] [--flag <name=value> ...] [--camera <x,y,z,tx,ty,tz,fov>]
      [--frames 5] [--report <scratch file.json>] [--cpu 4] [--project <saved file.json> --repeat]

It starts a viewer on a test port (8790 to 8799) with scratch folders for projects, prefabs and builds, opens the
page in Edge (Playwright), and prints:

- the map: how long it takes to open, a frame with and without the sun's shadow pass (the effects' likenesses stepped
  three seconds first, their particles counted), the draw calls, the Game look's
  frame with its chain and without (and, where the page has the baked light's spike, ?baked=on, both again with the
  baked light: the bar of the game-likeness plan's B0), the shader programs, the textures and their memory on the
  GPU (worked out from what they hold), a pick under the cursor, selecting --pieces pieces, a refresh with them
  selected, pasting them, undoing the paste;
- the prefab (copied into the scratch prefab folder): how long the builder takes to open it, an edit event, and the
  Problems check;
- every stretch over 300 ms in which the page's thread was held with no busy mark and no loading overlay up
  (PerformanceObserver "longtask"): the steps that still freeze without saying so.

--project copies a saved document byte for byte into the isolated store. It measures the first usable scene,
including the project read, and checks the saved state and source again on --repeat. Use an already prepared
scratch cache. Time generation of that cache separately. A first open can still populate donor caches.
The live camera and target are sampled two animation ticks after the first draw, allowing 1e-9 game units
of roundoff per coordinate. The saved file, edits and visible placements must match exactly.

Live samples measure delivered callbacks separately from direct renders with gl.finish. --control omits the
callback wrapper. --memory collects garbage in a separate retention run. --repeat reopens the same map. --headed shows the window. --camera times every frame from one camera of its own (its place and target in game
units, its field of view up the picture), so that looks timed in one run or in several can be set against each other;
without it the frames are timed from the view the map opens with. --frames: how many frames each frame time is the
mean of (5 by default).
"""
import argparse
import hashlib
import json
import math
import socket
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen
from urllib.parse import urlencode

HERE = Path(__file__).resolve().parent

WATCH = (HERE / 'tests/perf_watch.js').read_text(encoding='utf-8')


def attribute(tasks, phases, overlays):
    result = []
    for task in tasks:
        def overlaps(interval):
            return interval['start'] < task['end'] and task['start'] < interval.get('end', math.inf)
        result.append(dict(ms=round(task['end'] - task['start']),
                           during=[p['label'] for p in phases if overlaps(p)], overlay=any(map(overlaps, overlays))))
    return result


def summary(sample):
    frames = sample['frames']

    def pair(values):
        ordered = sorted(values)
        if ordered:
            return [round(ordered[math.ceil(len(ordered) * q) - 1], 2) for q in (0.5, 0.95)]

    return dict(samples=len(frames), complete=len(frames) == sample['wanted'], visibility=sample['visibility'],
                gap=pair(b['start'] - a['start'] for a, b in zip(frames, frames[1:])),
                callback=pair(f['end'] - f['start'] for f in frames), before=pair(f['before'] for f in frames),
                shadows=sum(f['shadow'] for f in frames), worlds=pair(f['worlds'] for f in frames),
                calls=pair(f['calls'] for f in frames))


MAP = """async ([pieces, camera, frames, verify]) => {
  const v = window.viewer, THREE = await import('three'), out = {}, gl = v.renderer.getContext();
  if (camera) {
    const [x, y, z, tx, ty, tz, fov] = camera;
    v.select(null);
    v.controls.target.set(tx, tz, ty); v.camera.position.set(x, z, y);
    v.camera.fov = fov; v.camera.updateProjectionMatrix(); v.controls.update(); v.camera.updateMatrixWorld(true);
  }
  const timed = async (name, work, times = 1) => {
    const close = window.__probe?.begin(name);
    const started = performance.now();
    for (let k = 0; k < times; k++) await work();
    out[name] = +((performance.now() - started) / times).toFixed(1);
    close?.();
  };
  const frame = shadow => () => { v.renderer.shadowMap.needsUpdate = shadow; v.renderer.render(v.world, v.camera); gl.finish(); };
  // the effects' likenesses stepped as frames would step them, so that a
  // frame draws their particles
  if (v.stepLikenesses) { for (let k = 0; k < 90; k++) v.stepLikenesses(1 / 30); out['effect particles drawn'] = v.likenessState().particles; }
  frame(true)();
  await timed('a frame with the shadow pass (ms)', frame(true), frames);
  await timed('a frame without it (ms)', frame(false), frames);
  v.renderer.info.reset(); frame(false)();
  out['draw calls'] = v.renderer.info.render.calls;
  // the Game look (game-likeness plan, C3): its frame through the chain (bloom, grade, the helpers after), and the
  // same light drawn plainly, which tells the chain's own cost
  if (v.post && v.setLook('game')) {
    const start = performance.now();
    while (!v.post.ready() && performance.now() - start < 60000) await new Promise(r => setTimeout(r, 50));
    if (!v.post.ready()) return { ...out, game: 'readiness timed out' };
    out['Game ready (ms)'] = performance.now() - start;
    if (window.__probe) out.game = await __probe.sample('Game', frames);
    if (verify) {
      // Within one callback, animation time and camera are fixed. Force the usual auto-update
      // on every pass for the control, then compare RGBA including helpers and without.
      const w = v.world, r = v.renderer, render = r.render, values = [];
      const clock = performance.now, fixed = clock.call(performance);
      performance.now = () => fixed;
      const capture = helpers => {
        v.post.draw(helpers);
        const pixels = new Uint8Array(gl.drawingBufferWidth * gl.drawingBufferHeight * 4);
        gl.readPixels(0, 0, gl.drawingBufferWidth, gl.drawingBufferHeight, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
        return pixels;
      };
      for (const helpers of [false, true]) {
        let first, control;
        try {
          r.render = function(scene, ...args) {
            if (scene === w) w.updateMatrixWorld();
            return render.call(this, scene, ...args);
          };
          capture(helpers);
          first = capture(helpers); control = capture(helpers);
        } finally { r.render = render; }
        const candidate = capture(helpers), repeat = capture(helpers);
        let noise = 0, changed = 0, repeatNoise = 0, max = 0;
        for (let i=0; i<control.length; i++) {
          if (control[i] !== first[i]) noise++;
          if (candidate[i] !== control[i]) { changed++; max = Math.max(max, Math.abs(candidate[i]-control[i])); }
          if (repeat[i] !== candidate[i]) repeatNoise++;
        }
        values.push({ helpers, noise, changed, repeatNoise, max });
      }
      performance.now = clock;
      out.pixels = values;
      const flags = w.children.map(c=>c.visible), auto = w.matrixWorldAutoUpdate;
      const bg = w.background, clear = r.autoClear, target = r.getRenderTarget();
      for (const fail of [1,2]) {
        let passes = 0;
        try {
          r.render = function(scene,...args) {
            if (scene === w && ++passes === fail) throw Error('probe interruption');
            return render.call(this,scene,...args);
          };
          v.post.draw(true);
        } catch (e) { if (e.message !== 'probe interruption') throw e; }
        finally { r.render = render; }
        if (w.matrixWorldAutoUpdate !== auto || bg !== w.background || r.autoClear !== clear ||
            target !== r.getRenderTarget() || flags.length !== w.children.length ||
            flags.some((f,i)=>w.children[i].visible !== f)) throw Error('Game pass leaked state');
      }
    }
    const game = shadow => () => { v.renderer.shadowMap.needsUpdate = shadow; v.post.draw(true); gl.finish(); };
    // the map's baked light (game-likeness plan, B2), where the export has lightmaps: the map's lights live first, then
    // the baked light, from the same camera (only its uniform changes between the two)
    const baked = v.post.baked?.()?.on ? v.post.baked() : null;
    if (baked) v.post.setBaked(false);
    game(true)(); frame(false)();      // (each way's shaders compiled before it is timed)
    await timed('a Game look frame (ms)', game(false), frames);
    await timed('a Game look frame without the chain (ms)', frame(false), frames);
    if (baked) {
      v.post.setBaked(true);
      game(true)(); frame(false)();
      await timed('a Game look frame with the baked light (ms)', game(false), frames);
      await timed('a Game look frame with the baked light, without the chain (ms)', frame(false), frames);
      v.renderer.info.reset(); game(false)();
      out['the baked light: parts, draw calls'] = `${baked.parts}, ${v.renderer.info.render.calls}`;
    }
    out["the Game look's frame buffers (MB)"] = +(v.post.chain.memory() / 1048576).toFixed(1);
    v.setLook('neutral');
  } else out.game = 'unsupported';
  out['pieces drawn'] = v.roots.size;
  out['shader programs'] = v.renderer.info.programs?.length ?? null;
  // texture memory on the GPU: a compressed texture's levels as stored, a picture's 4 bytes a pixel and a third more
  // for the mips the GPU makes
  const seen = new Set(), buffers = new Set();
  let bytes = 0;
  v.world.traverse(o => {
    for (const m of [o.material].flat()) {
      if (!m) continue;
      for (const value of [...Object.values(m), ...(m.userData?.programTextures ?? [])]) {
        if (!value?.isTexture || seen.has(value)) continue;
        seen.add(value);
        if (value.isCompressedTexture) for (const m of value.mipmaps) buffers.add(m.data.buffer);
        if (value.isCompressedTexture) bytes += value.mipmaps.reduce((sum, level) => sum + level.data.byteLength, 0);
        else if (value.image?.width) bytes += value.image.width * value.image.height * 4 * 4 / 3;
      }
    }
  });
  out['compressed buffers'] = buffers.size;
  out['textures'] = seen.size;
  out['texture memory (MB)'] = +(bytes / 1048576).toFixed(1);
  v.frame('playable'); v.camera.updateMatrixWorld(true);
  const rect = v.renderer.domElement.getBoundingClientRect(), points = [];
  for (let i = 1; i < 6; i++) for (let j = 1; j < 6; j++) points.push([rect.left + rect.width * i / 6, rect.top + rect.height * j / 6]);
  v.pick(...points[0]);
  await timed('a pick (ms)', () => { for (const p of points) v.pick(...p); });
  out['a pick (ms)'] = +(out['a pick (ms)'] / points.length).toFixed(2);
  const ids = [...v.roots.values()].filter(r => r.visible && !r.userData.source.hidden).slice(0, pieces).map(r => r.userData.source.id);
  out.picks = [];
  const baseline = v.projectState();
  const root = [...v.roots.values()].find(r => r.visible && !r.userData.source.hidden && !r.userData.source.environment);
  if (!root) throw Error('No movable piece');
  const move = () => v.gizmo.transform([root], [root.matrix.clone().premultiply(new THREE.Matrix4().makeTranslation(96,0,0))],
                                      [root.userData.sizeBy ?? null], 'Probe');
  v.select(root.userData.source.id);
  await timed('move', move);
  if (baseline === v.projectState()) throw Error('Move did not change the project');
  await timed('undo move', () => v.gizmo.undo());
  if (baseline !== v.projectState()) throw Error('Undo changed the project');
  for (const n of new Set([0, 1, Math.min(100,ids.length), ids.length])) {
    const start = performance.now();
    if (n < 2) v.select(n ? ids[0] : null);
    else { v.gizmo.setSelection(ids.slice(0,n),ids[0]); v.select(ids[0],false,true); }
    const sync = performance.now() - start, sample = await window.__probe?.sample('pick '+n, 1);
    out.picks.push({ n, actual: v.gizmo.selection().length, sync, drawn: sample?.frames.length ? sample.frames[0].end - start : null });
  }
  await timed('select them (ms)', () => { v.gizmo.setSelection(ids, ids[0]); v.select(ids[0], false, true); });
  await timed('a refresh with them selected (ms)', () => v.select(ids[0], false, true), 5);
  out['pieces selected'] = v.gizmo.selection().length;
  if (window.__probe) out.selected = await __probe.sample('selected', frames);
  const clip = v.snapshot();
  await timed('paste them (ms)', () => v.pasteSnapshot(clip, new THREE.Matrix4().makeTranslation(960, 0, 960)));
  for (let i=0; i<8; i++) await timed('ordinary pick '+i, () => v.select(ids[i%ids.length]));
  await timed('undo the paste (ms)', () => { v.gizmo.undo(); });
  await timed('redo', () => v.gizmo.redo());
  v.gizmo.undo();
  await timed('branch after undo', move);
  v.gizmo.undo();
  if (baseline !== v.projectState()) throw Error('History did not restore the project');
  return out;
}"""

PICKS = """async pieces => {
  const v = viewer, THREE = await import('three'), delay = ms => new Promise(r => setTimeout(r, ms));
  const name = 'Performance check';
  const names = await fetch('/projects/output-names', {method: 'POST', headers: {'Content-Type':'application/json'},
    body:JSON.stringify({name, map:v.mapId,target:null})}).then(r => r.json());
  if (!await v.saveProject({name,output:names.output})) throw Error('Could not save scratch project');
  const ids = [...v.roots].filter(([,r]) => r.visible && !r.userData.source.hidden).slice(0,pieces).map(([id])=>id);
  v.gizmo.setSelection(ids,ids[0]); v.select(ids[0],false,true);
  const clip = v.snapshot(), baseline = v.projectState();
  v.setLook('game');
  const until = performance.now()+60000;
  while (!v.post.ready() && performance.now()<until) await delay(50);
  if (!v.post.ready()) throw Error('Game unavailable');
  await delay(500);
  const before = __probe.drafts;
  const copies = await v.pasteSnapshot(clip, new THREE.Matrix4().makeTranslation(960,0,960));
  const changed = v.projectState();
  if (changed === baseline || !v.dirty()) throw Error('Paste did not change the project');
  await delay(450);
  const setLights = v.lighting.setLights, stringify = JSON.stringify;
  const report = {added:copies.length, lights:0, keys:[], times:[]};
  v.lighting.setLights = function(...args) { report.lights++; return setLights.apply(this,args); };
  const first = __probe.frames.length;
  try {
    for (let i=0; i<8; i++) {
      let count = 0;
      JSON.stringify = function(value,...args) {
        if (Array.isArray(value) && value.length===19 && Array.isArray(value[0]) && Array.isArray(value[1])) count++;
        return stringify(value,...args);
      };
      const start = performance.now();
      v.select(ids[i%ids.length]);
      report.times.push(performance.now()-start);
      report.keys.push(count);
      JSON.stringify = stringify;
      await delay(280);
    }
    report.shadows = __probe.frames.slice(first).filter(f=>f.shadow).length;
    report.during = __probe.drafts-before;
    await delay(1200);
    const acknowledged = __probe.drafts;
    for (let i=0; i<3; i++) { v.select(ids[i%ids.length]); await delay(1300); }
    report.repeated = __probe.drafts-acknowledged;
  } finally { v.lighting.setLights = setLights; JSON.stringify = stringify; }
  if (changed !== v.projectState()) throw Error('Picking changed content');
  v.gizmo.undo();
  if (baseline !== v.projectState() || v.dirty()) throw Error('Undo did not restore saved project');
  return report;
}"""


BUILDER = """async () => {
  const v = window.viewer, out = {}, ids = [...v.roots.keys()];
  out['pieces'] = ids.length;
  const close = window.__probe?.begin('a pick in the builder');
  const started = performance.now();
  for (let k = 0; k < 10; k++) v.select(ids[(k * 7) % ids.length]);
  out['a pick in the builder (ms)'] = +((performance.now() - started) / 10).toFixed(1);
  close?.();
  const chip = document.getElementById('problemsChip'), began = performance.now();
  while (['Checking…', 'Check for problems', ''].includes(chip.textContent) && performance.now() - began < 60000) await new Promise(r => setTimeout(r, 50));
  out['the Problems chip'] = chip.textContent;
  return out;
}"""


def click_latency(page):
    """Send actual pointer events to two distinct ray hits. Count time to the next completed draw."""
    candidates = """() => {
      const v = viewer, canvas = v.renderer.domElement, r = canvas.getBoundingClientRect(), hits = new Map();
      for (let i = 2; i < 9; i++) for (let j = 2; j < 9; j++) {
        const x = r.left + i*r.width/10, y = r.top + j*r.height/10;
        if (document.elementFromPoint(x, y) !== canvas) continue;
        const id = v.pick(x,y)?.object.userData.objectId;
        if (id && id !== v.gizmo.active) hits.set(id, [x,y]);
      }
      return [...hits.values()];
    }"""
    result = []
    # Opening the inspector changes the viewport. Raycast again after the first click.
    for attempt in range(5):
        points = page.evaluate(candidates)
        if not points:
            break
        x, y = points[attempt % len(points)] if attempt % 2 == 0 else points[-1]
        page.evaluate("""() => {
          window.probeClick = null;
          viewer.renderer.domElement.addEventListener('pointerup', () => {
            window.probeClick = performance.now();
          }, { capture: true, once: true });
        }""")
        page.mouse.click(x, y)
        page.wait_for_function('probeClick !== null && __probe.frames.at(-1)?.start > probeClick', timeout=10000)
        pick = page.evaluate("""() => ({ id: viewer.gizmo.active,
            ms: __probe.frames.find(f => f.start > probeClick).end - probeClick })""")
        if pick['id'] and not any(p['id'] == pick['id'] for p in result):
            result.append(pick)
        if len(result) == 2:
            break
    if len(result) != 2:
        raise AssertionError('Could not click two distinct Bar pieces')
    page.evaluate('viewer.select(null)')
    return result


def mixed_copies(page):
    """The mixed Bar batch, separate from the static weak reference control."""
    page.evaluate("viewer.setLook('game')")
    page.wait_for_function('viewer.post.ready()', timeout=60000)
    page.wait_for_timeout(500)
    return page.evaluate("""async () => {
      const v = viewer, T = await import('three'), wait = () => new Promise(r => setTimeout(r, 350));
      const ids = [...v.roots].filter(([,r]) => r.visible && !r.userData.source.hidden).slice(0,250).map(([id]) => id);
      v.gizmo.setSelection(ids, ids[0]); v.select(ids[0], false, true);
      const clip = v.snapshot(), rows = [], original = new Set();
      v.world.traverse(o => { if (o.isSkinnedMesh) original.add(o.skeleton); });
      for (let k = 0; k < 5; k++) {
        const made = await v.pasteSnapshot(clip, new T.Matrix4().makeTranslation(200,0,200));
        await wait();
        const skins = new Set(made.flatMap(r => r.userData.parts).filter(p => p.isSkinnedMesh).map(p => p.skeleton));
        const live = () => [...skins].filter(s => s.boneTexture).length;
        if ([...skins].some(s => original.has(s))) throw Error('Copy shares a skeleton');
        const drawn = live();
        v.gizmo.undo(); v.select(null); await wait();
        if (!drawn || live()) throw Error('Missing skin or retained bone texture');
        if (!k) {
          v.gizmo.redo(); await wait();
          if (live() !== drawn) throw Error('Missing bone texture after redo');
          v.gizmo.undo(); v.select(null);
        }
        v.gizmo.clearHistory(); await wait();
        rows.push({ copies: made.length, drawn, live: live(), ...v.renderer.info.memory });
      }
      return rows;
    }""")


def retention(page, session):
    """Track only weak references to copies. Run outside the latency comparison."""
    def collect():
        session.send('HeapProfiler.collectGarbage')
        return {**session.send('Runtime.getHeapUsage'), **page.evaluate("""() => ({
          ...viewer.renderer.info.memory, roots: viewer.roots.size,
          surviving: weak.filter(ref => ref.deref()).length })""")}

    page.evaluate("""async () => {
      const v = viewer, ids = [];
      v.gizmo.setLinked(false);
      for (const [id, r] of v.roots) {
        if (!r.visible || r.userData.source.hidden || r.userData.source.environment ||
            r.userData.parts.length !== 1 || r.userData.parts[0].isSkinnedMesh) continue;
        v.gizmo.setSelection([id]);
        if (v.gizmo.selection().length === 1) ids.push(id);
        if (ids.length === 100) break;
      }
      v.gizmo.setSelection(ids);
      window.clip = v.snapshot();
      window.weak = [];
      v.select(null);
    }""")
    readings = {'initial': collect()}
    for label, look in [('fresh', 'neutral'), ('game', 'game'), ('back', 'neutral')]:
        page.evaluate('look => viewer.setLook(look)', look)
        if look == 'game':
            page.wait_for_function('viewer.post.ready()', timeout=60000)
        readings[label] = []
        for _ in range(4):
            page.evaluate("""async () => {
              const THREE = await import('three');
              const copies = await viewer.pasteSnapshot(clip, new THREE.Matrix4().makeTranslation(200,0,200));
              for (const root of copies) weak.push(new WeakRef(root));
            }""")
            page.wait_for_timeout(350)
            page.evaluate('viewer.gizmo.undo(); viewer.gizmo.clearHistory(); viewer.select(null)')
            page.wait_for_timeout(350)
            readings[label].append(collect())
    if page.evaluate('viewer.mapId === "URB_Bar"'):
        readings['lights'] = page.evaluate("""async () => {
          const v = viewer, result = { guides: [], floors: [] };
          const frame = () => new Promise(requestAnimationFrame);
          v.setLightsShown(true);
          v.frame();
          for (let batch=0; batch<4; batch++) {
            for (let i=0; i<20; i++) { v.select('light:' + (6779+i%2)); await frame(); }
            v.select(null); await frame();
            result.guides.push(v.renderer.info.memory.geometries);
          }
          for (const [id, piece] of [[6779,'13889:10285'],[6781,'13764:10160'],[6782,'13873:10269']]) {
            const r = v.roots.get(piece), key = v.projectState(), m = r.matrix.clone();
            const tip = async () => {
              v.select('light:'+id); await frame();
              return v.lightShapes.children[0]?.children[1]?.geometry.attributes.position.getY(1) ?? null;
            };
            const before = await tip();
            m.elements[13] -= 96;
            v.gizmo.transform([r],[m],[null],'Lower');
            await frame();
            const after = await tip();
            v.gizmo.undo(); await frame();
            result.floors.push([before, after, await tip()]);
            if (v.projectState() !== key) throw Error('Floor undo changed the project');
          }
          return result;
        }""")
    return readings


def wait_for(url, server, seconds=60):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if server.poll() is not None:
            raise SystemExit('test server stopped during startup')
        try:
            with urlopen(url, timeout=2):
                return
        except OSError:
            time.sleep(0.3)
    raise SystemExit('the test server did not answer at %s' % url)


def table(title, rows):
    print('\n' + title)
    width = max(len(k) for k in rows) if rows else 0
    for key, value in rows.items():
        print('  %-*s  %s' % (width, key, value))


def project_fixture(source, folder, name):
    """Keep the old format, revision and exact bytes. The filename in the scratch store is ours."""
    raw = source.read_bytes()
    doc = json.loads(raw)
    if doc['source']['map'] != name:
        raise ValueError('The saved project uses a different --map')
    target = folder / 'Sample.json'
    with target.open('xb') as out:
        out.write(raw)
    return target, dict(id=doc['id'], revision=doc['revision'], schema=doc['schemaVersion'],
                        source=doc['source']['sha256'], file=hashlib.sha256(raw).hexdigest())


def project_sample(page, fixture, identities=None):
    """Read only. The browser reports serialised edits and visible placements as digests."""
    path, expected = fixture
    sample = page.evaluate((HERE / 'tests/perf_project.js').read_text(encoding='utf-8'))
    # Keep the per-placement digests out of the report. Use them to localise a mismatch only.
    rows = sample.pop('identities')
    if identities is not None:
        identities.extend(rows)
    sample['file'] = hashlib.sha256(path.read_bytes()).hexdigest()
    for key, value in expected.items():
        if sample[key] != value:
            raise AssertionError(f'Unexpected project {key}: {sample[key]} instead of {value}')
    if sample['reads'] != 1 or sample['drafts']:
        raise AssertionError(f"Project reads: {sample['reads']}, draft writes: {sample['drafts']}")
    return sample


def compare_project_samples(first, other, before, after):
    def view(sample):
        vectors = sample['view']
        if not (isinstance(vectors, list) and len(vectors) == 2
                and all(isinstance(v, list) and len(v) == 3 for v in vectors)
                and all(type(x) in (int, float) and math.isfinite(x) for v in vectors for x in v)):
            raise AssertionError('Expected a finite camera position and target')
        return vectors

    def diff(left, right):
        changes = [i for i, (a, b) in enumerate(zip(left, right)) if a != b]
        count = len(changes) + abs(len(left) - len(right))
        if not count:
            return 'equal'
        i = changes[0] if changes else min(len(left), len(right))
        return f'{count} changed, first at {i} ({left[i:i+1]} vs {right[i:i+1]})'

    delta = other['view delta'] = [[b - a for a, b in zip(v, w)] for v, w in zip(view(first), view(other))]
    changed = [k for k in ('state', 'visible', 'roots', 'shown', 'deleted', 'dirty', 'carried') if first[k] != other[k]]
    if any(abs(x) > 1e-9 for v in delta for x in v):
        changed.append('view')
    if changed:
        raise AssertionError(f'Project {", ".join(changed)} differs on repeat. View delta {delta}. '
                             f'Ordered {diff(before, after)}. Sorted {diff(sorted(before), sorted(after))}.')


def paint_sample(page, session, repetitions):
    """Measure real mouse input on a disposable copy of a project with a visible painted patch."""
    page.evaluate("""() => {
      const v = viewer, root = [...v.roots.values()].find(r => {
        const p = r.userData.source.added;
        return r.visible && p?.generated?.ground?.shape === 'patch' && p.surfacePaint;
      });
      if (!root) throw Error('Supply a project with a visible painted patch.');
      v.select(root.userData.source.id);
      v.setSnapMode('off');
      const g = root.userData.source.added.generated.ground, w = g.x1 - g.x0, h = g.y1 - g.y0;
      const at = (x,y,z) => root.position.clone().set(g.x0 + x*w,g.z1 + z,g.y0 + y*h).applyMatrix4(root.matrixWorld);
      v.controls.target.copy(at(.65,.5,0));
      v.camera.position.copy(at(.65,.4,1.55 * Math.max(w,h)));
      v.controls.update(); v.camera.updateMatrixWorld(true);
      const stroke = () => root.userData.source.added.surfacePaint.surfaces[0].strokes;
      const xy = (x,y) => {
        const p = at(x,y,0).project(v.camera), b = v.renderer.domElement.getBoundingClientRect();
        return [b.left + (1+p.x)*b.width/2, b.top + (1-p.y)*b.height/2];
      };
      const tasks = [], observer = new PerformanceObserver(list => tasks.push(...list.getEntries().map(t => t.duration)));
      observer.observe({type:'longtask'});
      window.paintBench = {xy, stroke, tasks, observer, frames:[], baseline: JSON.stringify(stroke())};
      let last = performance.now();
      function frame() {
        const now = performance.now();
        paintBench.frames.push(now - last); last = now;
        if (!paintBench.finished) requestAnimationFrame(frame);
      }
      requestAnimationFrame(frame);
    }""")
    page.locator('#paintFold > summary').click()
    for key, value in [('Size', '451.996'), ('Strength', '61.2'), ('Hardness', '72.4')]:
        field = page.locator('#paint' + key)
        field.fill(value)
        field.press('Enter')
    initial = page.evaluate('paintBench.stroke().length')
    page.evaluate('paintBench.frames.length = 0')
    results = []
    for i in range(repetitions):
        a, b = page.evaluate('i => [paintBench.xy(.14,.18+.09*i),paintBench.xy(.84,.45+.09*i)]', i % 5)
        page.mouse.move(*a)
        page.mouse.down()
        page.mouse.move(*b, steps=60)
        t = time.perf_counter()
        page.mouse.up()
        dispatched = time.perf_counter()
        page.wait_for_function("""n => paintBench.stroke().length === n &&
          !document.querySelector('#paintCost').textContent.includes('Checking')""", arg=initial + i + 1, timeout=30000)
        results.append(dict(releaseMs=round((dispatched-t)*1000, 2), acceptedMs=round((time.perf_counter()-t)*1000, 2)))
    data = page.evaluate("""() => {
      const b = paintBench, r = viewer.renderer.info;
      b.finished = true; b.observer.disconnect();
      const gaps = b.frames.sort((a,b)=>a-b);
      return {frames:gaps.length, p50:gaps[Math.floor(gaps.length*.5)], p95:gaps[Math.floor(gaps.length*.95)],
        maximum:gaps.at(-1), tasks:b.tasks, memory:r.memory, draws:r.render.calls, triangles:r.render.triangles,
        points:b.stroke().reduce((n,s)=>n+(s.paths??[]).reduce((n,p)=>n+p.length,0),0)};
    }""")
    data.update(strokes=results, initial=initial, heap=session.send('Runtime.getHeapUsage'))
    for _ in results:
        page.keyboard.press('Control+z')
    page.wait_for_function('JSON.stringify(paintBench.stroke()) === paintBench.baseline')
    return data


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--map', required=True, help='the map to open (its id in the map browser, such as URB_Bar)')
    ap.add_argument('--prefab', type=Path, help='a prefab file to open in the builder (copied to a scratch folder)')
    ap.add_argument('--port', type=int, default=8796)
    ap.add_argument('--pieces', type=int, default=500)
    ap.add_argument('--cache', help='the cache folder (default: the cache setting)')
    ap.add_argument('--headed', action='store_true', help='show the browser window')
    ap.add_argument('--flag', action='append', default=[], help='a page address flag (name=value), as texfallback=all')
    ap.add_argument('--frames', type=int, default=5, help='the frames each frame time is the mean of')
    ap.add_argument('--camera', help='x,y,z,tx,ty,tz,fov: the camera every frame is timed from (game units, degrees)')
    ap.add_argument('--report', type=Path, help='save JSON measurements in scratch')
    ap.add_argument('--cpu', type=int, choices=(1, 4), default=1)
    ap.add_argument('--control', action='store_true')
    ap.add_argument('--repeat', action='store_true')
    ap.add_argument('--project', type=Path, help='measure opening a copy of an existing project on --map')
    ap.add_argument('--paint-strokes', type=int, help='draw and undo this many strokes on a painted patch in the --project copy')
    ap.add_argument('--imported', help='local source folder for the scratch server')
    ap.add_argument('--scale', type=float, default=1, help='emulated device pixel ratio')
    ap.add_argument('--check-display', action='store_true', help='toggle the drawing limit in Game and check the canvas')
    ap.add_argument('--verify-game', action='store_true', help='compare same-frame pixels and interrupt passes')
    ap.add_argument('--session', action='store_true', help='browse, switch looks, paste, move a light, save and reload on Bar')
    ap.add_argument('--idle', action='store_true', help='count static Neutral draws over two seconds and test wake')
    ap.add_argument('--memory', action='store_true', help='track discarded copies in a separate collection run')
    ap.add_argument('--check-picks', action='store_true', help='require light, serialization and draft counts on Bar')
    ap.add_argument('--picks', action='store_true', help='time ordinary picks in a saved scratch project')
    ap.add_argument('--check-skins', action='store_true', help='verify mixed Bar paste bone textures and redo')
    ap.add_argument('--check-copies', action='store_true', help='require discarded Bar batches to plateau')
    args = ap.parse_args(argv)
    if args.paint_strokes is not None and (not args.project or not 1 <= args.paint_strokes <= 100):
        ap.error('--paint-strokes needs --project and a count from 1 to 100')
    args.picks |= args.check_picks
    if sum((bool(args.project), args.session, args.check_skins, args.idle, args.check_display, args.picks, args.memory or args.check_copies)) > 1:
        ap.error('run one workload at a time')
    if args.project and (args.control or args.prefab or args.verify_game or args.camera):
        ap.error('--project needs the observer and uses the saved view alone')
    if (args.check_copies or args.check_skins) and args.map != 'URB_Bar':
        ap.error('the retention checks require URB_Bar')
    if args.session and (args.map != 'URB_Bar' or args.control):
        ap.error('session needs URB_Bar and the observer')
    if (args.idle or args.picks) and args.control:
        ap.error('idle and picks require the observer')
    if not math.isfinite(args.scale) or args.scale <= 0:
        ap.error('scale must be positive')
    if args.frames < 1 or args.pieces < 1:
        ap.error('frames and pieces must be positive')
    if not 8790 <= args.port <= 8799:
        raise SystemExit('use a test port, 8790 to 8799')
    camera = [float(v) for v in args.camera.split(',')] if args.camera else None
    if camera is not None and len(camera) != 7:
        raise SystemExit('--camera takes seven numbers: x,y,z,tx,ty,tz,fov')
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory(prefix='perf-probe-') as scratch:
        scratch = Path(scratch)
        for name in ('projects', 'prefabs', 'builds'):
            (scratch / name).mkdir()
        fixture = project_fixture(args.project, scratch / 'projects', args.map) if args.project else None
        prefab_id = None
        if args.prefab:
            document = json.loads(args.prefab.read_text(encoding='utf-8'))
            prefab_id = document['id']
            shutil.copyfile(args.prefab, scratch / 'prefabs' / args.prefab.name)
        command = [sys.executable, '-B', str(HERE / 'viewer.py'), 'serve', *([args.cache] if args.cache else []),
                   '--port', str(args.port), '--no-open', '--projects', str(scratch / 'projects'),
                   '--prefabs', str(scratch / 'prefabs'), '--builds', str(scratch / 'builds'), '--dry-play',
                   '--logs', str(scratch / 'logs')]      # (the editor log kept, in the scratch folder)
        if args.imported:
            command += ['--imported', args.imported]
        with socket.socket() as check:
            check.bind(('127.0.0.1', args.port))
        started = time.monotonic()
        server = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            base = 'http://127.0.0.1:%d/' % args.port
            wait_for(base + 'prefabs.json', server)
            report = dict(server=round(time.monotonic() - started, 3), cpu=args.cpu, map=args.map, flags=args.flag)
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel='msedge', headless=not args.headed)
                page = browser.new_page(viewport=dict(width=1600, height=1000), device_scale_factor=args.scale)
                if not args.control:
                    page.add_init_script(WATCH)
                errors = report['errors'] = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
                session = page.context.new_cdp_session(page)
                session.send('Emulation.setCPUThrottlingRate', {'rate': args.cpu})
                report['browser'] = browser.version

                def opened(query):
                    began = time.monotonic()
                    page.goto(base + query)
                    page.wait_for_function('window.viewer && document.querySelector("#loading").hidden && window.viewer.roots.size > 0',
                                           timeout=600000)
                    page.evaluate('window.__probe?.opened()')
                    return round(time.monotonic() - began, 3)

                query = '?map=' + args.map + ''.join('&' + f for f in args.flag)
                if fixture:
                    query += '&' + urlencode({'project': fixture[1]['id']})
                report['open'] = opened(query)
                if fixture:
                    before = []
                    report['project'] = project_sample(page, fixture, before)
                if args.repeat:
                    report['repeat'] = opened(query)
                    if fixture:
                        after = []
                        other = report['project repeat'] = project_sample(page, fixture, after)
                        compare_project_samples(report['project'], other, before, after)
                page.wait_for_timeout(1500)
                report['view'] = page.evaluate("""() => ({ size:viewer.renderer.getDrawingBufferSize(viewer.camera.position.clone()).toArray().slice(0,2),
                    ratio: viewer.renderer.getPixelRatio(), camera:viewer.camera.position.toArray(), target:viewer.controls.target.toArray() })""")
                if not args.control:
                    report['neutral'] = summary(page.evaluate('n => __probe.sample("Neutral", n)', args.frames))
                    report['loads'] = page.evaluate('__probe.resources()')
                    urls = [url for url, *_ in report['loads'] if url.lower().endswith('.dds')]
                    report['dds'] = [len(urls), len(set(urls))]
                if args.paint_strokes:
                    report['paint'] = paint_sample(page, session, args.paint_strokes)
                elif args.session:
                    report['open heap'] = session.send('Runtime.getHeapUsage')
                    report['clicks'] = click_latency(page)
                    scenario = (Path(__file__).parent / 'tests/perf_session.js').read_text(encoding='utf-8')
                    run = page.evaluate('''() => Promise.race([(%s)(), new Promise((_, fail) =>
                        setTimeout(() => fail(Error("Bar session timed out")), 120000))])''' % scenario)
                    report['edited heap'] = session.send('Runtime.getHeapUsage')
                    run['frames'] = summary(run['frames'])
                    report['session'] = run
                elif args.check_skins:
                    report['mixed'] = mixed = mixed_copies(page)
                    assert mixed[-1]['textures'] <= mixed[0]['textures'], mixed
                elif args.check_display:
                    page.evaluate("viewer.setLook('game')")
                    page.wait_for_function('viewer.post.ready()', timeout=60000)
                    report['display'] = page.evaluate('''() => {
                      const v = viewer, toggle = document.getElementById('limitResolution'), key = v.projectState();
                      const measure = () => {
                        v.post.draw(true);
                        const canvas = v.renderer.domElement, rect = canvas.getBoundingClientRect();
                        return { ratio:v.renderer.getPixelRatio(), css:[rect.width,rect.height],
                                 width:canvas.width, height:canvas.height, bytes:v.post.chain.memory() };
                      };
                      const before=measure(); toggle.click(); const limited=measure(); toggle.click();
                      const back=measure();
                      if (key !== v.projectState() || JSON.stringify(before)!==JSON.stringify(back) ||
                          JSON.stringify(limited.css)!==JSON.stringify(before.css) ||
                          limited.ratio!==Math.min(devicePixelRatio,1) || before.ratio!==Math.min(devicePixelRatio,2) ||
                          (before.ratio>1 && limited.bytes>=before.bytes)) throw Error('Incorrect display scale');
                      return {before,limited,back};
                    }''')
                elif args.idle:
                    report['idle'] = page.evaluate("""async () => {
                      viewer.setLikeness(false);
                      await new Promise(r => setTimeout(r, 800));
                      const before = __probe.frames.length;
                      await new Promise(r => setTimeout(r, 2000));
                      const after = __probe.frames.length;
                      document.dispatchEvent(new Event('pointermove'));
                      await new Promise(requestAnimationFrame);
                      return { draws: after-before, woke: __probe.frames.length > after };
                    }""")
                elif args.picks:
                    report['picking'] = picks = page.evaluate(PICKS, args.pieces)
                    if args.check_picks:
                        assert picks['lights'] == 0 and max(picks['keys']) <= 1, picks
                        assert picks['during'] == 1 and picks['repeated'] == 0, picks
                elif args.memory or args.check_copies:
                    report['retained'] = retention(page, session)
                    if args.check_copies:
                        after = report['retained']['game'] + report['retained']['back']
                        assert all(r['surviving'] <= 100 for r in after), after
                        assert after[-1]['geometries'] <= after[0]['geometries'], after
                        guides = report['retained']['lights']['guides']
                        assert len(set(guides)) == 1, guides
                        floors = report['retained']['lights']['floors']
                        assert [[round(y) for y in row] for row in floors] == [[18, 0, 18], [16, 0, 16], [0, -96, 0]], floors
                elif not fixture:
                    rows = page.evaluate(MAP, [args.pieces, camera, args.frames, args.verify_game])
                    for name in ('selected', 'game'):
                        if isinstance(rows.get(name), dict):
                            rows[name] = summary(rows[name])
                    report.update(rows)
                if not args.control:
                    page.wait_for_timeout(150)
                    report['tasks'] = attribute(*page.evaluate('[__probe.tasks, __probe.phases, __probe.overlays]'))
                    report['drafts'] = page.evaluate('__probe.drafts')
                if args.session:
                    saved = page.evaluate('viewer.projectState()')
                    report['reopen'] = opened('?' + page.url.split('?', 1)[1])
                    if page.evaluate('viewer.projectState()') != saved or page.evaluate('viewer.dirty()'):
                        raise AssertionError('Saved state differs after reopen')
                    session.send('HeapProfiler.collectGarbage')
                    report['reopened heap'] = session.send('Runtime.getHeapUsage')
                if prefab_id:
                    report['builder open'] = opened('?prefab=' + prefab_id)
                    report['prefab'] = page.evaluate(BUILDER)
                    if args.session:
                        report['prefab pan'] = page.evaluate('''async () => {
                          const v = viewer, records = () => {
                            const {pieces, buildings, groups, size} = v.builderRecords();
                            return JSON.stringify({pieces, buildings, groups, size});
                          };
                          const before = records();
                          for (let i=0; i<5; i++) {
                            v.controls.target.x += 200;
                            await new Promise(r => setTimeout(r, 1000));
                          }
                          const root = [...v.roots.values()][0], m = root.matrix.clone();
                          m.elements[12] += 96;
                          v.gizmo.transform([root], [m], [root.userData.sizeBy ?? null], 'Move');
                          if (before === records()) throw Error('No prefab edit');
                          v.gizmo.undo();
                          if (before !== records()) throw Error('Prefab records changed');
                          return { records: v.builderRecords().pieces.length, ...v.renderer.info.memory };
                        }''')
                table('Map %s' % args.map, {k: v for k, v in report.items() if k not in ('loads', 'tasks')})
                for task in report.get('tasks', []):
                    if task['ms'] > 300 and not task['overlay']:
                        print('  %(ms)d ms during %(during)s' % task)
                if args.report:
                    args.report.parent.mkdir(parents=True, exist_ok=True)
                    args.report.write_text(json.dumps(report, indent=2), encoding='utf-8', newline='\n')
                browser.close()
        finally:
            server.terminate()
            try:
                server.wait(10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


if __name__ == '__main__':
    main()
