// The asset view's Source look (the asset library plan, 9.2; stage L3b): the model's own file as a glTF viewer draws it,
// three.js's glTF loader and its standard materials with the file's pictures untouched, under an even studio light,
// beside the Game look's drawing of it. It is the Look control's third choice while a model is open; Compare puts a
// divider in the view, the Source look on its left and the look chosen (Game or Neutral) on its right, and the
// divider is dragged in the view. The file is the asset's as saved (asset_page.py's `source`: its address by its
// SHA-256, and the page's frame of it at the saved size and pivot), held in a group that follows the drawn model's
// (the view's unsaved size and pivot, its turn). Not drawn: the game's materials, its baked or live light, its fog
// and grade, and reflections of any surroundings (no environment map).
//
// createSourceLook takes the renderer, the camera, the view's element and the drawn model's group.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

export const SOURCE_WORDS = 'Source look: the file as a glTF viewer draws it, in its own materials and pictures under even studio light: '
  + 'no game shader, baked light, fog or grade';

export function createSourceLook({ renderer, camera, viewport, follow, box = () => null }) {
  const scene = new THREE.Scene(); scene.name = 'source look';
  const hemi = new THREE.HemisphereLight(0xe8eef2, 0x3b4046, 1.3 * Math.PI / 2);
  const key = new THREE.DirectionalLight(0xffffff, 1.6 * Math.PI / 2); key.position.set(1, 1.6, 0.8);
  const fill = new THREE.DirectionalLight(0xdfe7ff, 0.5 * Math.PI / 2); fill.position.set(-1, 0.6, -1.2);
  const holder = new THREE.Group();
  scene.add(hemi, key, fill, holder);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x3e4a44, roughness: 1 }));
  floor.position.y = -0.5; scene.add(floor);
  const loader = new GLTFLoader();
  let model = null, loadedFor = null, status = 'none', error = null, token = 0;
  // the divider: its place across the view (0 to 1) and its handle, dragged
  let split = 0.5, comparing = false;
  const bar = document.createElement('div');
  bar.className = 'lookdivider'; bar.hidden = true; bar.title = 'Drag: the Source look on the left, the look chosen on the right';
  bar.setAttribute('role', 'separator'); bar.setAttribute('aria-label', 'Source look divider');
  bar.append(Object.assign(document.createElement('span'), { className: 'lookdividergrip' }));
  viewport.append(bar);
  let dragging = null;
  bar.addEventListener('pointerdown', e => { if (e.button !== 0) return; e.preventDefault(); e.stopPropagation(); bar.setPointerCapture(e.pointerId); dragging = e.pointerId; });
  bar.addEventListener('pointermove', e => {
    if (dragging !== e.pointerId) return;
    const r = viewport.getBoundingClientRect();
    split = Math.min(0.95, Math.max(0.05, (e.clientX - r.left) / r.width));
    placeBar();
  });
  const end = e => { if (dragging === e.pointerId) { dragging = null; bar.releasePointerCapture?.(e.pointerId); } };
  bar.addEventListener('pointerup', end); bar.addEventListener('pointercancel', end);
  function placeBar() { bar.style.left = `${(split * 100).toFixed(2)}%`; }

  function dropModel() {
    if (!model) return;
    holder.remove(model);
    model.traverse(o => {
      if (!o.isMesh) return;
      o.geometry.dispose();
      for (const m of [].concat(o.material)) { for (const v of Object.values(m)) if (v?.isTexture) v.dispose(); m.dispose(); }
    });
    model = null;
  }
  /** The open model's file read (once for its address); its frame from the record. A promise of whether it came. */
  function load(record) {
    const source = record?.source;
    if (!source?.url) { dropModel(); loadedFor = null; status = 'none'; error = 'this model names no file'; return Promise.resolve(false); }
    if (loadedFor === source.url && status === 'ready') return Promise.resolve(true);
    const mine = ++token;
    dropModel(); loadedFor = source.url; status = 'loading'; error = null;
    return loader.loadAsync(source.url).then(gltf => {
      if (mine !== token) return false;
      model = new THREE.Group();
      model.scale.setScalar(source.scale); model.position.fromArray(source.offset);
      model.add(gltf.scene);
      holder.add(model);
      status = 'ready';
      return true;
    }).catch(e => { if (mine === token) { status = 'failed'; error = e.message ?? String(e); } return false; });
  }
  function clear() { token++; dropModel(); loadedFor = null; status = 'none'; error = null; setCompare(false); }
  // the group follows the drawn model's (its size, pivot and turn as the view has them now)
  function sync(box) {
    const m = follow();
    if (m) { m.updateWorldMatrix(true, false); holder.matrix.copy(m.matrixWorld); holder.matrixAutoUpdate = false; holder.matrixWorldNeedsUpdate = true; }
    if (box) {
      const span = Math.max(6, Math.ceil(Math.max(box[3] - box[0], box[4] - box[1]) / 96) + 6) * 96;
      floor.scale.set(span, 1, span);
    }
  }
  /** Draw the Source look over the whole view, or (Compare) over the part left of the divider after `drawRest` drew
   *  the look chosen; `background` the scene's own. */
  function draw(drawRest, { full, background }) {
    if (full || comparing) sync(box());
    if (!full && !comparing) return drawRest();
    scene.background = background ?? null;
    if (comparing && !full) {
      const ok = drawRest();
      const size = renderer.getSize(new THREE.Vector2()), w = Math.round(size.x * split);
      renderer.setScissorTest(true);
      renderer.setScissor(0, 0, w, size.y); renderer.setViewport(0, 0, size.x, size.y);
      renderer.clear();
      renderer.render(scene, camera);
      renderer.setScissorTest(false);
      return ok;
    }
    renderer.render(scene, camera);
    return true;
  }
  function setCompare(on) {
    comparing = Boolean(on);
    bar.hidden = !comparing;
    if (comparing) placeBar();
  }
  return {
    load, clear, sync, draw, setCompare,
    get comparing() { return comparing; },
    get status() { return status; },
    get error() { return error; },
    set split(v) { split = Math.min(0.95, Math.max(0.05, v)); placeBar(); },
    get split() { return split; },
    /** The test hooks' look at it. */
    info: () => ({ status, error, comparing, split, meshes: (() => { let n = 0; model?.traverse(o => { if (o.isMesh) n++; }); return n; })(),
                   standard: (() => { let n = 0; model?.traverse(o => { if (o.isMesh && [].concat(o.material).every(m => m.isMeshStandardMaterial)) n++; }); return n; })() }),
  };
}
