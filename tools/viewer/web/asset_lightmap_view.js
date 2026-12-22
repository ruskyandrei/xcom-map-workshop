// The asset view's Lightmap view (the asset library plan, 9.4; stage L3b): a row of the Views list (Shift+M) while a
// model is open, as its Collision and Tiles views are. It draws on the model the Build's own lightmap layout of it at
// the light density chosen in the panel (saved or not): each mesh's texels as a checker (a cell a texel; a mesh of its
// own a tint of its own) and the edges where a chart ends as lines over it. The layout is the server's
// (model_light.py: the Build's made_model.layout and cut_light, ?density= for one not saved yet), read as the placed
// models' light reads it (model_light.js layoutFile); the rules are asset_lightmap_rules.js.
//
// createLightmapView takes the drawn model's group (the holder) and gives show(aid, scale, density), hide(), and what
// the test hooks read.
import * as THREE from 'three';
import { lightLayout } from './asset_api.js';
import { layoutFile } from './model_light.js';
import { chartEdges, lightmapWords, texelArrays } from './asset_lightmap_rules.js';

const VERTEX = `attribute vec2 lmUv;
attribute vec2 lmSize;
varying vec2 vUv;
varying vec2 vSize;
varying vec3 vNormal;
void main() {
  vUv = lmUv; vSize = lmSize;
  vNormal = normalize( normalMatrix * normal );
  gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
}`;
const FRAGMENT = `varying vec2 vUv;
varying vec2 vSize;
varying vec3 vNormal;
void main() {
  if ( vSize.x < 0.5 ) { gl_FragColor = vec4( 0.55, 0.15, 0.6, 1.0 ); return; }
  vec2 cell = floor( vUv * vSize );
  float odd = mod( cell.x + cell.y, 2.0 );
  // (a mesh's tint: its texels' count, so two meshes of the Build's read apart)
  float hue = fract( ( vSize.x * 7.0 + vSize.y * 13.0 ) / 97.0 );
  vec3 tint = 0.5 + 0.5 * cos( 6.28318 * ( hue + vec3( 0.0, 0.33, 0.67 ) ) );
  vec3 base = mix( vec3( 0.86 ), tint, 0.35 ) * ( odd > 0.5 ? 1.0 : 0.62 );
  float shade = 0.55 + 0.45 * abs( vNormal.z ) * 0.3 + 0.45 * max( 0.0, vNormal.y );
  gl_FragColor = vec4( base * shade, 1.0 );
}`;

export function createLightmapView({ holder }) {
  const material = new THREE.ShaderMaterial({ vertexShader: VERTEX, fragmentShader: FRAGMENT });
  const edgeMaterial = new THREE.LineBasicMaterial({ color: 0xff5a36, transparent: true, opacity: 0.95, depthTest: true });
  let shown = null, token = 0, kept = [], lines = null, words = 'Lightmap: off';
  const meshes = () => { const out = []; holder.traverse(o => { if (o.isMesh && !o.userData.lightmapLine) out.push(o); }); return out; };

  function putBack() {
    for (const { mesh, geometry, material: m, copy } of kept) {
      if (mesh.geometry === copy) mesh.geometry = geometry;
      mesh.material = m;
      copy.setIndex(null);
      for (const name of Object.keys(copy.attributes)) if (name !== 'lmUv' && name !== 'lmSize') copy.deleteAttribute(name);
      copy.dispose();
    }
    kept = [];
    if (lines) { lines.parent?.remove(lines); lines.geometry.dispose(); lines = null; }
  }
  /** The layout of the model `aid` at `scale` (its edit's size over its saved one) and `density` drawn on it. */
  async function show(aid, scale, density) {
    const mine = ++token, ask = `${aid}|${scale}|${density}`;
    if (shown?.ask === ask) return true;
    words = 'Lightmap: working out the Build\'s layout…';
    let record, file;
    try {
      record = await lightLayout(aid, [scale, scale, scale], density);
      file = await layoutFile(record);
    } catch (e) {
      if (mine === token) { words = `Lightmap: not worked out (${e.message})`; shown = { ask, error: e.message }; }
      return false;
    }
    if (mine !== token) return false;
    putBack();
    const rects = record.cuts.map(c => c.rect);
    const parts = meshes(), source = parts[0]?.geometry.attributes.position;
    if (!source || source.count !== 3 * file.triangles) {
      words = 'Lightmap: the drawn mesh is not the layout\'s (read it again)';
      shown = { ask, error: 'mesh' };
      return false;
    }
    const { uv, size } = texelArrays(file, rects);
    const lmUv = new THREE.BufferAttribute(uv, 2), lmSize = new THREE.BufferAttribute(size, 2);
    for (const mesh of parts) {
      // (the part's geometry as drawn, its baked attributes left out: a Bake preview's light is off the parts meanwhile)
      const g = mesh.geometry, copy = new THREE.BufferGeometry();
      for (const [name, a] of Object.entries(g.attributes)) if (!name.startsWith('baked')) copy.setAttribute(name, a);
      copy.setIndex(g.index);
      for (const grp of g.groups) copy.addGroup(grp.start, grp.count, grp.materialIndex);
      copy.boundingBox = g.boundingBox; copy.boundingSphere = g.boundingSphere;
      copy.setAttribute('lmUv', lmUv); copy.setAttribute('lmSize', lmSize);
      kept.push({ mesh, geometry: mesh.geometry, material: mesh.material, copy });
      mesh.geometry = copy; mesh.material = material;
    }
    const positions = source.array instanceof Float32Array && !source.isInterleavedBufferAttribute ? source.array
      : Float32Array.from({ length: source.count * 3 }, (_, i) => source.getComponent((i / 3) | 0, i % 3));
    const edges = chartEdges(positions, file, rects);
    lines = new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(edges.segments, 3)), edgeMaterial);
    lines.userData.lightmapLine = true; lines.renderOrder = 4; lines.raycast = () => {};
    parts[0].parent.add(lines);
    words = lightmapWords(record, edges);
    shown = { ask, record, edges: { boundary: edges.boundary, inner: edges.inner } };
    return true;
  }
  function hide() { token++; putBack(); shown = null; words = 'Lightmap: off'; }
  function summary(el) {
    if (!shown?.record || words.includes('working out')) return [el('p', { className: 'lightnote', textContent: words })];
    const { cuts, counts } = shown.record;
    const total = cuts.reduce((n, { rect: [w, h] }) => n + w * h, 0);
    const plots = cuts.map(({ rect: [w, h] }) => {
      const scale = Math.min(108 / w, 80 / h);
      const plot = el('div', { className: 'lightrect', title: `${w} × ${h} texels` });
      plot.style.width = `${scale * w}px`;
      plot.style.height = `${scale * h}px`;
      return el('div', {}, plot, el('span', { textContent: `${w} × ${h}` }));
    });
    return [el('div', { className: 'lightplots', title: words }, el('div', {}, ...plots),
      el('div', {}, el('strong', { textContent: `${total.toLocaleString()} texels` }),
        el('span', { className: 'chip', textContent: `${counts?.charts ?? '—'} charts` }))),
      el('small', { textContent: `${cuts.length} mesh${cuts.length === 1 ? '' : 'es'} · ${shown.edges.boundary} chart edges` })];
  }
  return {
    show, hide, summary,
    get words() { return words; },
    get on() { return Boolean(shown && !shown.error); },
    info: () => (shown ? { ask: shown.ask, error: shown.error ?? null, density: shown.record?.density ?? null, cuts: shown.record?.cuts.length ?? null,
                           charts: shown.record?.counts?.charts ?? null, edges: shown.edges ?? null, drawn: kept.length } : null),
  };
}
