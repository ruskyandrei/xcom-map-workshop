// An original and a generated slab can have the same vertex count but different vertex order.
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';

globalThis.location = { search: '' };
registerHooks({ resolve(name, context, next) {
  if (name !== 'three' && !name.startsWith('three/addons/')) return next(name, context);
  return { url: new URL('../web/vendor/' + (name === 'three' ? 'three/three.module.js' : name), import.meta.url).href, shortCircuit: true };
} });
const T = await import('three');
const { createScenePieces } = await import('../web/scene_pieces.js');
const { setData } = await import('../web/editor_state.js');

const meshes = { donor: { kind: 'static', url: 'original' }, slab: { kind: 'static', made: true, url: 'made' } };
setData({ meshes, materials: {} });
const source = { id: 'original', mesh: 'donor', materials: ['wood'], matrix: new T.Matrix4().toArray(),
                 paint: 'data:application/octet-stream;base64,' + Buffer.alloc(16, 0).toString('base64') };
const pieces = createScenePieces({ assetUrl: url => url, gltfLoader: { async loadAsync() {
  const geometry = new T.PlaneGeometry();
  geometry.setAttribute('color', new T.Uint8BufferAttribute(new Uint8Array(16).fill(255), 4, true));
  return { scene: new T.Group().add(new T.Mesh(geometry)) };
} } });
const material = new T.MeshBasicMaterial();
material.userData.programReads = { color: true };
pieces.materialCache.set(pieces.materialKey(source, 'wood')[0], Promise.resolve(material));
const red = async object => (await pieces.buildRoot(object)).userData.parts[0].geometry.attributes.color.getX(0);
assert.equal(await red(source), 0);
assert.equal(await red({ ...source, id: 'made', mesh: 'slab', added: { generated: { kind: 'fracSlab' } } }), 1);
assert.equal(await red({ ...source, id: 'copy', added: {} }), 0);
