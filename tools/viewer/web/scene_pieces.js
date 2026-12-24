// The scene's pieces (refactor stage P8): what the view draws of a piece and how it is found again. Here:
// - picking: the mouse's ray (rayAt) and the first visible, unclipped piece under a screen point (pick), or every one
//   of them, nearest first (pickAll: Ctrl and the wheel step through them, pick_step.js);
// - textures and materials: a texture read (texture), a material made from the export's record (material; a made
//   piece's plain one, plainMaterial, PLAIN_MATERIAL) and the materials' cache by key (materialKey, materialCache); a
//   material drawn by its program, its compiled shaders' slice (withProgram, material_program.js: the colour and the
//   highlight; export 43), with the white vertex colours a mesh without any reads and a placed piece's own painted
//   colours (programColours), and the mesh's bounds a program reads of its piece (programBounds);
// - the meshes' and materials' loads, each once, shared by every piece that uses it (track, loaded) and the box round
//   some pieces' meshes (boundsOf);
// - a piece's root built from its mesh file (buildRoot), added to the scene and taken away (addRoots, removeRoots), its
//   unedited matrix (baseMatrix) and every root put where its edit has it (placeObjects);
// - an original actor's own components in the export (partsOf), the original a copy was copied from (originalOf), an
//   original's box of its meshes' vertices (vertexBox) carried to a new pose (movedBox), and a piece's world box
//   for game rules (sourceBounds in view axes, boxOf in game axes);
// - an added piece made from its template (addedObject: its own id, newId; a made piece's mesh and materials from its
//   numbers, madeShape and madeShapeOf, standing at scale 1, unscaled);
// - the template a record's piece is copied from (templateFor: the map's own original, else another map's piece read)
//   and the exported pose of the original whose pose rule a piece keeps under tile snap (recipeOf).
// An actor's pose at a render matrix, and the matrix of a pose (actorPose, movedMatrix), are plain exports at the top,
// before the factory: they read only their arguments.
//
// createScenePieces takes what it needs of app.js as one argument object, when app.js makes it: the renderer, the
// camera and the scene's content, the pickables, the texture and mesh loaders and the textures' loads, the grid's
// origin, whether a piece is made, an asset's url, a cover piece's template version, a broken piece drawn, the
// selection and the hints. Its own state is inside it (the loads settled, the materials' cache, the originals' parts
// and vertex boxes, the originals by key for templates and recipes); the meshes loaded are editor_state.js's
// (geometryCache).
import * as THREE from 'three';
import { sendJson } from './api.js';
import { paintPicture } from './storage.js';
import { clone as cloneSkeleton } from 'three/addons/utils/SkeletonUtils.js';
import { TILE } from './constants.js';
import { COVER_KIND } from './cover.js';
import { LADDER_KIND, LADDER_VERSION } from './ladder_path.js';
import { builderMode, data, faceTemplates, foreignTemplates, geometryCache, loadErrorCount, roots, selected, setLiveCache,
         setLoadErrorCount, zoneAnswers } from './editor_state.js';
import { actorMatrix, movedMatrix, placedPose, sizeMatrix, unsizedActor } from './gizmo.js';
import { madeGroundShape } from './ground.js';
import { freeShape, isFree, zoneKey } from './made_free.js';
import { madeShellShape } from './made_shells.js';
import { createPaintMaterials } from './paint_materials.js';
import { faceLooks } from './wall_faces.js';
import { withBasicFog, withLocalLights } from './lighting.js';
import { isPlain } from './made_requests.js';
import { cloneBlasts, fromOf, isStream, sourceKey } from './piece_records.js';
import { pieceGrid } from './pieces.js';
import { memberLook, offered } from './prop_breaking.js';
import { warmShapes } from './project_open.js';
import { targetKey, tidyLocation, tidyRotator } from './project.js';
import { canTake, compressedViews, isDds, missingByAddress, readDds } from './texture_file.js';
import { OBJECT_BOUNDS, constantAt, inputsRead, programGlsl } from './material_program.js';
import { madeSlabShape, madeWallShape } from './walls.js';

// An actor's pose at a render matrix and a size (sizeBy: the root's own, by default its source's; gizmo.js
// unsizedActor): game location and rotator. A piece that was only moved or sized keeps its source's own rotator
// exactly, so untouched native values stay as they were.
export function actorPose(source, matrix, sizeBy = source.sizeBy ?? null) {
  const pose = placedPose(source, matrix, sizeBy);
  const turned = unsizedActor(source, matrix, sizeBy).elements, own = actorMatrix(source.location, source.rotation).elements;
  const same = [0, 1, 2, 4, 5, 6, 8, 9, 10].every(i => Math.abs(turned[i] - own[i]) < 1e-7);
  return { location: pose.location.map(tidyLocation), rotation: same ? [...source.rotation] : pose.rotation.map(tidyRotator) };
}
// The render matrix that puts a source piece's actor at a game pose and a size (the inverse of actorPose): gizmo.js's.
export { movedMatrix };

// A skeletal mesh's reference frame inside its component. The skin and the bones share that frame in the GLB.
// Keep the cached reference vertices as read for vertexBox (the compiler's floor listing).
function skeletalFrame(mesh) {
  return mesh.kind === 'skeletal' && (mesh.rotOrigin?.some(Boolean) || mesh.origin?.some(Boolean))
    ? actorMatrix(mesh.origin ?? [0, 0, 0], mesh.rotOrigin ?? [0, 0, 0]) : null;
}

/** A placed piece or its preview. The root stays free for the actor and component matrix, including later edits. */
export function clonePiece(scene, mesh) {
  if (mesh.kind !== 'skeletal') return scene.clone(true);
  const root = cloneSkeleton(scene), frame = skeletalFrame(mesh);
  if (frame) for (const child of root.children) child.applyMatrix4(frame);
  return root;
}

// The crown is cut out of broad triangles. Clicking or dropping onto a gap between leaves
// must still reach the ground. Both static LODs share the component's coordinate system.
function useTrunkForContact(part, original) {
  const trunk = [];
  original.scene.traverse(child => {
    if (!child.isMesh) return;
    const surface = new THREE.Mesh(child.geometry, child.material);
    surface.matrixWorld = part.matrixWorld;
    trunk.push(surface);
  });
  Object.defineProperty(part.userData, 'trunk', { value: trunk });
  part.raycast = (ray, hits) => {
    const start = hits.length;
    for (const surface of trunk) surface.raycast(ray, hits);
    for (let i = start; i < hits.length; ++i) hits[i].object = part;
  };
}

export function createScenePieces({ assetUrl, builtModel, camera, content, coverVersion, drawBroken, flashHint, gltfLoader,
                                    gridOrigin, isMade, loadingState, modelShape, pickables, renderer, select, textureLoader,
                                    texturePromises, lookChanged, wantFaceTemplate, wantZones = null }) {
  // Picking: the first visible, unclipped piece under a screen point, or null.
  function rayAt(clientX, clientY) {
    const rect = renderer.domElement.getBoundingClientRect(), ray = new THREE.Raycaster();
    ray.setFromCamera(new THREE.Vector2((clientX-rect.left)/rect.width*2-1, -(clientY-rect.top)/rect.height*2+1), camera);
    return ray;
  }
  // (a hit on a piece drawn and not cut away where it falls)
  const shownHit = h => {
    const root = roots.get(h.object.userData.objectId);
    return root?.visible && !root.userData.source.environment
      && (root.userData.clippingPlanes || []).every(plane => plane.distanceToPoint(h.point) >= -0.01);
  };
  const pick = (clientX, clientY) => rayAt(clientX, clientY).intersectObjects(pickables).find(shownHit) ?? null;
  const pickAll = (clientX, clientY) => rayAt(clientX, clientY).intersectObjects(pickables).filter(shownHit);
  // Test against the real visible scene up to a known point on a paintable plane. The selected
  // patch needs no triangle walk: its subdivision changes only the colours on that plane.
  function paintVisible(ray, root, point) {
    if (!shownHit({ object: root.userData.parts[0], point })) return false;
    ray.far = point.distanceTo(ray.ray.origin) - 0.01;
    const hits = [];
    for (const part of pickables) {
      if (part.userData.objectId === root.userData.source.id) continue;
      hits.length = 0;
      ray.intersectObject(part, false, hits);
      if (hits.some(shownHit)) return false;
    }
    return true;
  }
  // A texture the export wrote as the game stores it (a DDS file of DXT or BC5 blocks with its mips) goes to the GPU
  // as it is, where the GPU has the extension its format needs (texture_file.js); elsewhere, and for the extensions
  // the address names as missing (?texfallback=, for the checks), the server's PNG of it (<file>.png).
  const missing = missingByAddress(globalThis.location?.search);
  const hasExtension = name => !missing.has(name) && Boolean(renderer.extensions.has(name));
  const BLOCKS = { PF_DXT1: 'DXT1', PF_DXT3: 'DXT3', PF_DXT5: 'DXT5', PF_BC5: 'BC5' };
  const GPU_FORMATS = { DXT1: THREE.RGBA_S3TC_DXT1_Format, DXT3: THREE.RGBA_S3TC_DXT3_Format,
                        DXT5: THREE.RGBA_S3TC_DXT5_Format, BC5: THREE.RED_GREEN_RGTC2_Format };
  // a file of the export's read as bytes: a texture's DDS, a piece's painted colours (the one plain fetch here)
  async function bytesOf(url) {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`${url}: ${response.status}`);
    return response.arrayBuffer();
  }
  const compressed = compressedViews(async url => {
    const file = readDds(await bytesOf(url));
    const tex = new THREE.CompressedTexture(file.mipmaps, file.width, file.height, GPU_FORMATS[file.format]);
    tex.minFilter = file.mipmaps.length > 1 ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter;
    tex.generateMipmaps = false;
    tex.needsUpdate = true;
    return tex;
  });
  // Decode immutable paint pictures asynchronously, before the first visible frame.
  async function pageTexture(url, signal) {
    const blob = await paintPicture(url, async () => {
      const response = await sendJson('GET', url, undefined, { signal });
      if (!response.ok) throw Object.assign(new Error('Could not read a paint preview.'), { paintExpired: response.status === 404 });
      return response.blob();
    });
    signal.throwIfAborted();
    if (!globalThis.createImageBitmap) {
      const object = URL.createObjectURL(blob);
      try { return await textureLoader.loadAsync(object); }
      finally { URL.revokeObjectURL(object); }
    }
    const bitmap = await createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
    if (signal.aborted) { bitmap.close(); signal.throwIfAborted(); }
    const tex = new THREE.Texture(bitmap);
    tex.needsUpdate = true;
    return tex;
  }
  async function texture(id, color = true, sampling = {channel:0,scale:[1,1]}) {
    if (!id || !data.textures[id]) return null;
    const record = data.textures[id], srgb = Boolean(color && record.srgb);
    const page = record.url.startsWith('/generated/baked-pages/');
    const url = page ? record.url : assetUrl(record.url);
    const key = JSON.stringify(page ? [id, srgb, sampling.channel, sampling.scale] : [url, id, color, sampling]);
    const request = page && !texturePromises.has(key) ? new AbortController() : null;
    if (request) {
      const prior = record.release;
      record.release = () => {
        prior?.();
        request.abort();
        texturePromises.get(key)?.then(tex => { tex.dispose(); tex.image?.close?.(); }, () => {});
        texturePromises.delete(key);
      };
    }
    // (a texture that failed to load is asked for again by the next material that needs it: track)
    track(texturePromises, key, async () => {
      const blocks = record.container === 'dds' && isDds(record.url) ? BLOCKS[record.format] : null;
      const tex = page ? await pageTexture(url, request.signal) : !blocks ? await textureLoader.loadAsync(url)
        : canTake(blocks, srgb, hasExtension) ? await compressed(url) : await textureLoader.loadAsync(`${url}.png`);
      tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
      // UE UVs and extracted PNGs both use a top-left origin. Preserve that
      // convention, as glTF does; flipping the upload mirrors every atlas in V.
      tex.flipY = false;
      tex.channel = sampling.channel;
      tex.repeat.set(...sampling.scale);
      tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
      tex.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
      if (page && tex.image?.close) renderer.initTexture?.(tex);
      return tex;
    });
    return texturePromises.get(key);
  }
  // The plain material of a made piece with no look (B2): light grey, shaded by the lights, the floor's tile lines
  // drawn on it (every 96 units from the tile grid's corner, both ways across the ground).
  const PLAIN_MATERIAL = 'plain:made';
  function plainMaterial() {
    const mat = withLocalLights(new THREE.MeshPhongMaterial({ color: 0xc3cbd0, specular: 0x161616, shininess: 8 }));
    const local = mat.onBeforeCompile, origin = gridOrigin() ?? [0, 0];
    mat.onBeforeCompile = (shader, r) => {
      local?.(shader, r);
      shader.uniforms.plainTileOrigin = { value: new THREE.Vector2(origin[0], origin[1]) };
      shader.fragmentShader = `uniform vec2 plainTileOrigin;\n${shader.fragmentShader}`.replace('#include <dithering_fragment>', `#include <dithering_fragment>
      vec2 plainTile = (vLocalWorld.xz - plainTileOrigin) / ${TILE.toFixed(1)};
      vec2 plainDist = abs(fract(plainTile + 0.5) - 0.5) * ${TILE.toFixed(1)};
      float plainWidth = max(0.6, length(fwidth(vLocalWorld.xz)) * 0.8);
      gl_FragColor.rgb *= 1.0 - 0.45 * (1.0 - smoothstep(0.0, plainWidth, min(plainDist.x, plainDist.y)));`);
    };
    mat.customProgramCacheKey = () => 'plain-made';
    return mat;
  }
  // A material drawn by its program (the export's `program`, export 43): its colour and highlight worked out in the
  // shader from its textures, the mesh's UV channels and vertex colours, as the game's compiled shader does, in place
  // of the one texture picked by name; everything else of the material (its cut-out, glow, glass) as before. Programs
  // whose text is the same share one compiled shader (customProgramCacheKey); their values are uniforms. The page's
  // address turns them off with ?programs=off (for the probes' before and after).
  const programsAsked = new URLSearchParams(globalThis.location?.search ?? '').get('programs');
  const programsOn = programsAsked !== 'off';
  const programCamera = { value: new THREE.Vector4(0, 0, 0, 1) };      // the camera in the game's axes, each frame
  const PROGRAM_OUTPUTS = ['diffuse', 'specular', 'power', 'normal', 'glow'];
  // the programs' uniforms that move with time (A8): worked out each frame in the Game look, still in the Neutral one
  // The scene keeps the animated values. A preview ending does not end the shared material's lifetime.
  const movingUniforms = [];
  const SEE_THROUGH = ['BLEND_Translucent', 'BLEND_Additive', 'BLEND_Modulate'];
  /** Whether a program draws its material: a colour, or an unlit material's glow (which may fold to black). */
  const programDraws = program => Boolean(program?.outputs?.diffuse || (program?.unlit && !program.refused?.glow));
  async function withProgram(mat, program, info, sky = false, masked = false) {
    if (!programsOn || !programDraws(program)) return mat;
    let glsl;
    const blend = info?.blend ?? 'BLEND_Opaque', see = SEE_THROUGH.includes(blend);
    // a cut-out by the program's own mask where it has one (else the alpha the export picked), see-through by its
    // opacity (A7); glow and unlit materials by its glow (A6)
    // Some foliage masters store a zero clip value but their shader computes a signed mask of its own.
    const zeroClip = masked && blend === 'BLEND_Masked' && info.alphaTest === 0;
    const extra = [...(mat.alphaTest || zeroClip ? ['mask'] : []), ...(blend === 'BLEND_Translucent' ? ['opacity'] : [])];
    const outputs = programsAsked === 'colour' ? ['diffuse'] : [...PROGRAM_OUTPUTS, ...extra].filter(o => program.outputs[o]);
    // (the piece's bounds, which the material is shared across, made in the vertex shader: programBounds)
    try { glsl = programGlsl(program, outputs, { objectBounds: true }); }
    catch (error) { console.warn(`a program not drawn: ${error.message}`); return mat; }
    const maps = await Promise.all(glsl.samplers.map(s => texture(s.record.texture, Boolean(s.record.srgb))));
    if (maps.some(m => !m)) return mat;                // a texture that failed to load: drawn as before
    // Enable Three's test on the program's binary result and keep the alpha texture for the sun's shadow.
    if (zeroClip && glsl.outputs.includes('mask')) mat.alphaTest = 1 / 255;
    const uniforms = {};
    for (const u of glsl.uniforms) {
      const record = program.constants[u.constant];
      uniforms[u.name] = record.engine === 'cameraWorldPos' ? programCamera : { value: new THREE.Vector4(...record.value) };
      if (record.vector || record.scalars) {
        const values = { vectors: info?.vectors, scalars: info?.scalars };
        if (!info?.diffuse?.startsWith('paint:baked:')) movingUniforms.push({ uniform: uniforms[u.name], record, values });
        // (worked out from the material's own values from its first frame: a model's slot drawn at its glow strength in
        // the Neutral look too, whose uniforms stand still once worked out)
        try { uniforms[u.name].value.fromArray(constantAt(record, values, 0)); } catch { /* a kind not worked out: its value */ }
      }
    }
    const lit = glsl.outputs.includes('diffuse');
    glsl.samplers.forEach((s, k) => { uniforms[s.name] = { value: maps[k] }; });
    const local = mat.onBeforeCompile;
    mat.onBeforeCompile = (shader, r) => {
      local?.call(mat, shader, r);
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = shader.vertexShader.replace('#include <common>', `#include <common>\n${glsl.vertexDeclarations}`)
        .replace('#include <worldpos_vertex>', `#include <worldpos_vertex>\n${glsl.vertexBody}`);
      let fragment = shader.fragmentShader.replace('#include <common>', `#include <common>\n${glsl.fragmentDeclarations}`)
        .replace('#include <color_fragment>', `#include <color_fragment>\n${glsl.fragmentBody}\ndiffuseColor.rgb = ${lit ? 'progOut_diffuse.rgb' : 'vec3( 0.0 )'};`);
      // the cut-out: a pixel goes where any of the mask's components is below zero (the game's texkill); the opacity of a
      // see-through material; an additive one adds its whole colour
      const alpha = [glsl.outputs.includes('mask') ? 'diffuseColor.a = any( lessThan( progOut_mask, vec4( 0.0 ) ) ) ? 0.0 : 1.0;' : '',
                     glsl.outputs.includes('opacity') ? 'diffuseColor.a = clamp( progOut_opacity.x, 0.0, 1.0 );' : '',
                     blend === 'BLEND_Additive' || blend === 'BLEND_Modulate' ? 'diffuseColor.a = 1.0;' : ''].join('\n');
      if (alpha.trim()) fragment = fragment.replace('#include <alphatest_fragment>', `${alpha}\n#include <alphatest_fragment>`);
      // what the material gives off by itself (a lit sign, a screen), and an unlit material's whole colour
      if (glsl.outputs.includes('glow')) fragment = fragment.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
totalEmissiveRadiance += progOut_glow.rgb;`);
      // the game's highlight is Phong's (a reflection's power, unnormalised), three's Blinn's: a power four times as
      // large is near it, and three's normalisation ((s / 2 + 1) / 4, the light's pi cancelling its 1 / pi) taken back
      if (glsl.outputs.includes('specular')) fragment = fragment.replace('#include <lights_phong_fragment>', `#include <lights_phong_fragment>
${glsl.outputs.includes('power') ? 'material.specularShininess = max(1.0, progOut_power.x * 4.0);' : ''}
material.specularColor = progOut_specular.rgb / max(1.0, 0.25 * (0.5 * material.specularShininess + 1.0));`);
      // the normal the game's shader works out (its normal maps, mixed as its colour is), in the mesh's tangent frame
      // (UE3's: tangent, binormal, normal), for the lights; a mesh without tangents keeps its own normal
      if (glsl.outputs.includes('normal')) fragment = fragment.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
if ( dot( vProgViewT, vProgViewT ) > 1e-8 && dot( vProgViewB, vProgViewB ) > 1e-8 ) {
	vec3 progNormal = normalize( mat3( normalize( vProgViewT ) * faceDirection, normalize( vProgViewB ) * faceDirection, normal ) * progOut_normal.xyz );
	if ( all( equal( progNormal, progNormal ) ) ) normal = progNormal;
}`);
      shader.fragmentShader = fragment;
      // a sky dome (A6): drawn first, at the far plane's depth whatever its size, so nothing of the map is behind it
      if (sky) shader.vertexShader = shader.vertexShader.replace('#include <project_vertex>', `#include <project_vertex>
gl_Position.z = gl_Position.w * 0.999999;`);
    };
    // the texture picked by name stays only for a cut-out's alpha (alphaTest: the sun's shadow still cuts by it);
    // otherwise it would be read for nothing; the guessed glow goes where the program gives one
    if (!mat.alphaTest) mat.map = null;
    if (glsl.outputs.includes('glow') || !lit) { mat.emissive.setRGB(0, 0, 0); mat.emissiveMap = null; }
    if (!lit) mat.specular.setRGB(0, 0, 0);
    if (see) {
      mat.transparent = true; mat.depthWrite = false;
      // A shader can supply colour but still need a screen depth we lack for opacity (snow, water).
      if (blend !== 'BLEND_Translucent' || glsl.outputs.includes('opacity')) mat.opacity = 1;
      mat.alphaMap = null;
      if (blend === 'BLEND_Additive') mat.blending = THREE.AdditiveBlending;
      if (blend === 'BLEND_Modulate') { mat.blending = THREE.MultiplyBlending; mat.premultipliedAlpha = true; }
      // (the map's fog dims what it adds, and fades what it multiplies toward white: atmosphere_shader.js)
      if (blend === 'BLEND_Additive') mat.defines = { ...(mat.defines ?? {}), FOG_ADDITIVE: '' };
      if (blend === 'BLEND_Modulate') mat.defines = { ...(mat.defines ?? {}), FOG_MULTIPLY: '' };
    }
    if (sky) mat.depthWrite = false;
    const cacheKey = `program-${glsl.key}${mat.map ? '-map' : ''}${sky ? '-sky' : ''}`;
    mat.customProgramCacheKey = () => cacheKey;
    // (lighting.js: no highlight from baked lights; PROGRAM_NORMAL: the baked light reads the program's normal)
    mat.defines = { ...(mat.defines ?? {}), USE_PROGRAM: '', ...(glsl.outputs.includes('normal') ? { PROGRAM_NORMAL: '' } : {}) };
    mat.color.setRGB(1, 1, 1);
    const reads = inputsRead(program);
    // what is the program's and not the material's own: kept out of userData's JSON copy (three's clone copies it so)
    const own = target => {
      target.userData.program = glsl.key;
      Object.defineProperty(target.userData, 'programTextures', { value: maps, enumerable: false, configurable: true });
      Object.defineProperty(target.userData, 'programReads', { value: reads, enumerable: false, configurable: true });
      Object.defineProperty(target.userData, 'programObject', { value: glsl.object, enumerable: false, configurable: true });
    };
    own(mat);
    // a clone (the floors' and Interior mode's cut, a highlight) keeps the program's patch, which three's copy drops
    const patchNow = mat.onBeforeCompile, defines = { ...mat.defines };
    mat.clone = function clone() {
      const copy = new this.constructor().copy(this);
      copy.onBeforeCompile = patchNow; copy.customProgramCacheKey = () => cacheKey; copy.defines = { ...defines };
      own(copy);
      copy.clone = clone;
      return copy;
    };
    mat.needsUpdate = true;
    return mat;
  }
  // The vertex colours a program reads: a placed piece's own painted ones (its `paint` file, export 43) on a geometry
  // of its own that shares every other buffer, else the mesh's own, else white, as the game gives a mesh with none.
  const paintBytes = new Map();             // paint file -> Promise<Uint8Array>
  // These scene-wide views own only colour. Their other attributes and index belong to the source.
  const paintedGeometries = new Map();      // paint file + geometry -> geometry
  async function programColours(obj, part) {
    if (!part.material?.userData?.programReads?.color) return;
    const geometry = part.geometry;
    // Generated meshes carry their own colours. The donor's paint indexes its original
    // vertices, even when the two meshes happen to have the same vertex count.
    if (obj.paint && !data.meshes[obj.mesh]?.made) {
      track(paintBytes, obj.paint, async () => new Uint8Array(await bytesOf(assetUrl(obj.paint))));
      let bytes = null;
      try { bytes = await paintBytes.get(obj.paint); } catch { bytes = null; }
      if (bytes && bytes.length === 4 * geometry.attributes.position.count) {
        const key = `${obj.paint}:${geometry.uuid}`;
        if (!paintedGeometries.has(key)) {
          const painted = new THREE.BufferGeometry();
          for (const [name, attribute] of Object.entries(geometry.attributes)) painted.setAttribute(name, attribute);
          painted.setIndex(geometry.index);
          for (const g of geometry.groups) painted.addGroup(g.start, g.count, g.materialIndex);
          painted.boundingBox = geometry.boundingBox; painted.boundingSphere = geometry.boundingSphere;
          painted.setAttribute('color', new THREE.BufferAttribute(bytes, 4, true));
          paintedGeometries.set(key, painted);
        }
        part.geometry = paintedGeometries.get(key);
        return;
      }
    }
    if (!geometry.attributes.color) {
      const white = new Uint8Array(4 * geometry.attributes.position.count).fill(255);
      geometry.setAttribute('color', new THREE.BufferAttribute(white, 4, true));
    }
  }
  // The mesh's own bounds, for a program that reads its object's (UE3's ObjectWorldPositionAndRadius: the puddles'
  // ripples are tiled by their piece's radius, the midground buildings' windows offset by its place): the sphere about
  // its vertices' box (the box's centre, the farthest vertex's distance, as UE3 makes a mesh's bounds), on every vertex
  // of the geometry, which every piece of that mesh shares; the vertex shader carries it to the piece's place and scale.
  // (Not the geometry's boundingSphere: the glTF loader makes that the sphere round the box. A geometry drawn without
  // it, a picture's, reads WebGL's default, a radius of 1.)
  const boundsPoint = new THREE.Vector3();
  function programBounds(part) {
    const geometry = part.geometry;
    if (!part.material?.userData?.programObject || geometry.getAttribute(OBJECT_BOUNDS)) return;
    if (!geometry.boundingBox) geometry.computeBoundingBox();
    const center = geometry.boundingBox.getCenter(new THREE.Vector3()), positions = geometry.attributes.position;
    const n = positions.count;
    let far = 0;
    for (let i = 0; i < n; i++) far = Math.max(far, center.distanceToSquared(boundsPoint.fromBufferAttribute(positions, i)));
    const radius = Math.sqrt(far), values = new Float32Array(4 * n);
    for (let i = 0; i < n; i++) values.set([center.x, center.y, center.z, radius], 4 * i);
    geometry.setAttribute(OBJECT_BOUNDS, new THREE.BufferAttribute(values, 4));
  }
  // Each frame (the draw loop): the camera's place in the game's axes, for the programs that read it, and the uniforms
  // that move with time, at the page's time in the Game look and still at nought in the Neutral one (decision G6).
  function programFrame(moving = false) {
    programCamera.value.set(camera.position.x, camera.position.z, camera.position.y, 1);
    if (!movingUniforms.length) return;
    const time = moving ? performance.now() / 1000 : 0;
    if (!moving && programFrame.still) return;
    programFrame.still = !moving;
    for (const m of movingUniforms) {
      try { m.uniform.value.fromArray(constantAt(m.record, m.values, time)); } catch { /* a kind not worked out: kept */ }
    }
  }
  async function material(id,overrideTint=null,sky=false) {
    if (id === PLAIN_MATERIAL) return plainMaterial();
    const info = data.materials[id];
    if (!info) return withLocalLights(new THREE.MeshPhongMaterial({color: 0xbc628f, side: THREE.DoubleSide}));
    // A fractured mesh's inside faces, which the game draws only where a fragment has broken off (export 14)
    if (info.render?.family === 'hidden') return new THREE.MeshBasicMaterial({visible: false});
    if (info.render?.constantColor) {
      const Type=info.render.unlit || info.render.family === 'fogged-civilian' ? THREE.MeshBasicMaterial : THREE.MeshPhongMaterial;
      const made = new Type({
        color:new THREE.Color(...info.render.constantColor),side:info.twoSided ? THREE.DoubleSide : THREE.FrontSide,
        transparent:info.blend === 'BLEND_Translucent',depthWrite:info.blend !== 'BLEND_Translucent',
      });
      if (made.isMeshBasicMaterial) return withBasicFog(made);
      withLocalLights(made);
      // The pier's water has no diffuse texture. Its unlit program draws the moving reflections in glow.
      if (info.name?.startsWith('FX_Water.') && info.render.family === 'approximate' && info.blend === 'BLEND_Opaque'
          && programsAsked !== 'colour' && info.program?.unlit && info.program.outputs?.glow) {
        return withProgram(made, info.program, info, sky);
      }
      return made;
    }
    // a see-through material the game draws in its distortion pass (it bends what is behind): not drawn (A7)
    if (programsOn && info.program?.distortion && SEE_THROUGH.includes(info.blend)) return new THREE.MeshBasicMaterial({ visible: false });
    if (info.blend === 'BLEND_Modulate' && !(programsOn && programDraws(info.program))) return withBasicFog(new THREE.MeshBasicMaterial({
      color:0xa8b9c2,transparent:true,opacity:0.35,depthWrite:false,blending:THREE.MultiplyBlending,premultipliedAlpha:true,
      side: info.twoSided ? THREE.DoubleSide : THREE.FrontSide,
    }), 'FOG_MULTIPLY');
    const glass = ['BLEND_Translucent', 'BLEND_Additive'].includes(info.blend);
    // A model's glass has its own tint and fixed opacity. Backs, where requested, are actual reversed faces.
    const pane = info.render?.glassOpacity != null;
    const masked = ['diffuse-alpha','packed-alpha'].includes(info.render?.opacitySource);
    const diffuse = await texture(info.diffuse,true,info.render?.uv);
    const alpha = await texture(info.opacity,false,info.render?.opacityUv);
    const emission = await texture(info.emissive,false,info.render?.emissiveUv);
    const energy = info.render?.family === 'alien-energy';
    const glow = energy ? (info.vectors.DoorColor || [0.4,0.8,3,1]) : (info.vectors.EmsColor_EmsValue || [0,0,0,0]);
    const tint = overrideTint || info.vectors.TintColor || [1, 1, 1];
    const spec = info.vectors.SpcColor_SpcGloss || [0.2, 0.2, 0.2, 12];
    const mat = new THREE.MeshPhongMaterial({
      color: energy ? new THREE.Color(...glow.slice(0,3)) : glass && !pane ? 0x7597a2 : diffuse ? new THREE.Color(...tint.slice(0,3)) : 0x9c6b93,
      map: energy ? emission : diffuse, alphaMap:alpha,
      emissive: new THREE.Color(...(emission || energy ? glow.slice(0,3) : [0,0,0])),
      emissiveMap: emission, emissiveIntensity: energy ? 1 : Math.max(0,glow[3] || 0),
      specular: new THREE.Color(...spec.slice(0,3).map(v => Math.min(0.45,Math.max(0,v*0.1)))), shininess: Math.max(1, spec[3] || 12),
      transparent: glass, opacity: info.render?.glassOpacity ?? (glass ? 0.32 : 1), depthWrite: !glass,
      alphaTest: masked ? (info.alphaTest ?? 0.4) : 0, side: info.twoSided || (glass && !pane) ? THREE.DoubleSide : THREE.FrontSide,
    });
    // Packed UE normals need family-specific decoding. Retain them in the manifest
    // rather than silently treating the DXT alpha channel as an ordinary RGB map.
    withLocalLights(mat);
    // (after the local lights' patch: the program's chains onto it)
    if (info.program) await withProgram(mat, info.program, info, sky, masked);
    return mat;
  }
  // Meshes and materials load once and are shared by every piece that uses them, copies included.
  const materialCache = new Map();     // (the meshes, geometryCache: editor_state.js)
  // Spawned preview pieces (and copies of them) carry their own tint.
  function materialKey(obj, id) {
    const tint = obj.provenance?.type === 'spawn' || obj.added?.tinted ? obj.tint : null;
    return [`${id}:${JSON.stringify(tint)}`, tint];
  }
  // The catch stops an early failure being reported as unhandled before its piece is reached, and drops the failed load,
  // so the next piece that needs it asks again rather than failing for the page's life (review finding 29).
  // Once loaded, a value can also be had at once with loaded(), for drawing in the middle of a frame.
  const settled = new WeakMap();
  function track(map, key, start) {
    if (map.has(key)) return;
    const promise = start();
    promise.then(v => settled.set(promise, v), () => { if (map.get(key) === promise) map.delete(key); });
    map.set(key, promise);
  }
  const loaded = (map, key) => settled.get(map.get(key));
  const { prepare: preparePaintMaterials, release: releasePaintMaterials } = createPaintMaterials({
    scene: () => data, material, materialCache, materialKey, track
  });
  // Measure a cached, unplaced mesh at a given transform, without moving the shared scene.
  function expandMeshBox(box, gltf, placed, precise = false) {
    const part = new THREE.Box3(), m = new THREE.Matrix4();
    gltf.scene.updateMatrixWorld(true);
    gltf.scene.traverse(mesh => {
      if (!mesh.isMesh) return;
      m.multiplyMatrices(placed, mesh.matrixWorld);
      if (precise) {
        const position = mesh.geometry.attributes.position;
        for (let i = 0; i < position.count; i++) box.expandByPoint(vertex.fromBufferAttribute(position, i).applyMatrix4(m));
      } else {
        if (!mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox();
        box.union(part.copy(mesh.geometry.boundingBox).applyMatrix4(m));
      }
    });
  }
  // The box round some pieces' meshes, in `frame` (for a piece-list entry: its pivot actor's own frame).
  function boundsOf(sources, frame, picture = true) {
    const box = new THREE.Box3();
    for (const source of sources) {
      const gltf = loaded(geometryCache, picture && source.tree ? source.tree.mesh : source.mesh);
      if (!gltf) continue;
      const placed = frame.clone().multiply(new THREE.Matrix4().fromArray(source.matrix));
      const reference = skeletalFrame(data.meshes[source.mesh]);
      if (reference) placed.multiply(reference);
      expandMeshBox(box, gltf, placed);
    }
    return box;
  }
  // One piece's render root, built from its mesh file. Copies are built this way too: cloning a placed root
  // would also deep-copy its userData through JSON, materials and textures included.
  const privateSkins = new WeakSet();
  function releaseSkins(parts) {
    // A cloned skeleton owns its bone texture. Three allocates another on the first draw
    // after redo. Leave shared skeletons, bone matrices and the source GLTF intact.
    for (const part of parts) if (privateSkins.has(part.skeleton)) part.skeleton.dispose();
  }
  function geometryOf({ mesh }) {
    track(geometryCache, mesh, () => gltfLoader.loadAsync(assetUrl(data.meshes[mesh].url)));
    return geometryCache.get(mesh);
  }
  // Keep the close-up trunk for vertexBox (the Build's floor listings). Only the view and its
  // pictures use the full tree, which has its own UVs, vertex colours and material slots.
  function viewGeometry(obj) {
    const original = geometryOf(obj);
    return obj.tree ? Promise.all([original, geometryOf(obj.tree)]).then(([, tree]) => tree) : original;
  }
  const prepareShapes = objects => warmShapes(objects, data.meshes, geometryCache, geometryOf);
  async function buildRoot(obj) {
    let base;
    try { base = await viewGeometry(obj); }
    catch (error) {
      // a made piece the server can't draw (a look it can't make here): its donor's own mesh, as numbers this page
      // doesn't draw are; the Build makes it all the same
      const made = data.meshes[obj.mesh];
      if (!made?.made || !made.fallback) throw error;
      // (a placed model whose mesh can't be read: its box, model_wiring.js)
      if (!made.warned) { made.warned = true; flashHint(made.model ? `${made.name}: its mesh could not be read here (${error?.message ?? error}), so the view draws its box; the Build makes it from your library`
        : `${made.name}: the editor can't draw it in its look here, so it shows its donor; the Build makes it`); }
      obj.mesh = made.fallback.mesh; obj.materials = [...made.fallback.materials];
      base = await geometryOf(obj);
    }
    const view = obj.tree ?? obj;
    const root = clonePiece(base.scene, data.meshes[view.mesh]);
    root.userData.source = obj; root.visible = !obj.hidden && !obj.environment;
    root.userData.flags = obj.initialFlags ? { ...obj.initialFlags } : null;     // its piece flags as the project sets them
    const parts = []; root.traverse(child => { if (child.isMesh) parts.push(child); });
    if (obj.added?.surfacePaint && obj.added.generated?.kind === 'ground' && data.meshes[obj.mesh]?.made) {
      try {
        const ground = data.meshes[obj.mesh].post?.ground ?? obj.added.generated.ground;
        obj.materials = await preparePaintMaterials(obj, ground, obj.added.surfacePaint, obj.materials);
      } catch (error) {
        obj.materials = parts.map(() => obj.materials[0]);
        flashHint('Showing the original ground material. ' + error.message);
      }
      obj.paintBindings = obj.materials.length > 1;
    }
    if (obj.tree) useTrunkForContact(parts[0], loaded(geometryCache, obj.mesh));
    for (const part of parts) if (part.isSkinnedMesh) privateSkins.add(part.skeleton);
    for (let i=0; i<parts.length; ++i) {
      const [plainKey, tint] = materialKey(obj, view.materials[i]);
      // a sky dome's material is drawn at the far plane (withProgram's sky), and never picked or shadowed
      const key = obj.environment ? `${plainKey}:sky` : plainKey;
      track(materialCache, key, () => material(view.materials[i], tint, Boolean(obj.environment)));
      parts[i].material = await materialCache.get(key);
      await programColours(view, parts[i]);
      programBounds(parts[i]);
      parts[i].userData.baseMaterial = parts[i].material;
      parts[i].castShadow = !parts[i].material.transparent && !obj.environment;
      parts[i].receiveShadow = !obj.environment;
      if (obj.environment) { parts[i].renderOrder = -1000; parts[i].frustumCulled = false; }
      parts[i].userData.objectId = obj.id;
    }
    root.userData.parts = parts;
    root.userData.blasts = obj.initialBlasts ? cloneBlasts(obj.initialBlasts) : null;     // (E6) drawn without what they knock out
    root.userData.breaksFurther = Boolean(obj.initialBreaksFurther);
    root.userData.hidesWithFloor = Boolean(obj.initialHidesWithFloor);     // listed with its building's floor (F-148)
    // its size now (the size tool plan): the size its matrix was made at, a copy's from its record (gizmo.js sizeMatrix)
    root.userData.sizeBy = obj.sizeBy ? [...obj.sizeBy] : null;
    if (root.userData.blasts) drawBroken(root);
    // a prop built broken (the broken props plan): a copy's own state, drawn in its look (an original's is set by
    // applyState, with its car's or van's)
    root.userData.propState = obj.initialState ?? null;
    root.userData.durability = obj.initialDurability ?? null;
    if (root.userData.propState) await drawLook(root, memberLook(obj, root.userData.propState));
    root.matrix.fromArray(obj.matrix); root.matrixAutoUpdate = false; root.matrixWorldNeedsUpdate = true;
    // (a placed model drawn as its box while its mesh comes: drawn in it when it does, model_wiring.js)
    if (obj.added?.generated?.kind === 'model') builtModel(root);
    return root;
  }
  // A piece drawn in a look of its own (a prop built broken: prop_breaking.js memberLook's): its state's mesh with that
  // state's materials ('look', a mesh), its own mesh with other materials ('look', materials), nothing ('gone': the
  // Build takes it out), or as it is ('whole'). Its own parts are kept aside and put back as they were (the baked light
  // and the cutaway keep their marks on them). Drawn later than asked (a mesh to load), the last asked wins.
  async function drawLook(root, draw, quiet = false) {
    const o = root.userData.source, look = draw.draw === 'look' ? draw.look : null;
    const key = look ? `${look.look}|${look.mesh ?? ''}|${(look.materials ?? []).join(',')}` : draw.draw;
    const token = root.userData.lookToken = (root.userData.lookToken ?? 0) + 1;
    if ((root.userData.drawnLook ?? 'whole') === key) return;
    const parts = [], children = [];
    if (look) {
      const meshKey = look.look === 'mesh' ? look.mesh : o.mesh;
      if (!look.preview) track(geometryCache, meshKey, () => gltfLoader.loadAsync(assetUrl(data.meshes[meshKey].url)));
      const fresh = (look.preview ?? await geometryCache.get(meshKey)).scene.clone(true);
      fresh.traverse(child => { if (child.isMesh) parts.push(child); });
      for (let i = 0; i < parts.length; ++i) {
        const id = look.materials?.[i] ?? look.materials?.[0] ?? o.materials[i];
        const [materialAt, tint] = materialKey(o, id);
        track(materialCache, materialAt, () => material(id, tint));
        parts[i].material = await materialCache.get(materialAt);
        programBounds(parts[i]);
        Object.assign(parts[i].userData, { baseMaterial: parts[i].material, objectId: o.id });
        parts[i].castShadow = !parts[i].material.transparent; parts[i].receiveShadow = true;
      }
      children.push(...fresh.children);
    }
    if (root.userData.lookToken !== token) return;
    const whole = root.userData.wholeLook ??= { children: [...root.children], parts: root.userData.parts };
    const next = draw.draw === 'whole' ? whole : { children, parts };
    const old = new Set(root.userData.parts);
    releaseSkins(old);
    root.clear();
    for (const child of next.children) root.add(child);
    root.userData.parts = next.parts;
    if (draw.draw === 'whole') delete root.userData.wholeLook;
    root.userData.drawnLook = key;
    if (roots.get(o.id) === root) {
      pickables.splice(0, pickables.length, ...pickables.filter(p => !old.has(p)), ...next.parts);
      setLiveCache(null);
      if (!quiet) lookChanged();
    }
    root.updateMatrixWorld(true);
    if (!quiet && selected === o.id) select(o.id, false, true);
  }
  function addRoots(list) {
    setLiveCache(null);
    for (const root of list) {
      roots.set(root.userData.source.id, root); content.add(root); pickables.push(...root.userData.parts);
    }
  }
  // Removed roots keep their geometry: an undo puts the same objects back.
  function removeRoots(list) {
    const parts = new Set(list.flatMap(root => root.userData.parts));
    releaseSkins(parts);
    setLiveCache(null);
    for (const root of list) { roots.delete(root.userData.source.id); content.remove(root); }
    pickables.splice(0, pickables.length, ...pickables.filter(p => !parts.has(p)));
  }
  // The piece's unedited matrix: as exported (for a copy, where it was placed).
  function baseMatrix(root) {
    return new THREE.Matrix4().fromArray(root.userData.source.matrix);
  }
  function placeObjects() {
    for (const root of roots.values()) {
      root.matrix.copy(baseMatrix(root)); root.matrixAutoUpdate = false;
      if (root.userData.edit) root.matrix.premultiply(root.userData.edit);
      root.matrixWorldNeedsUpdate = true;
    }
    content.updateMatrixWorld(true);
    if (selected) select(selected, false, true);
  }
  // A deleted original still supplies a template, exact vertex boxes and a stable root for its
  // actor. Keep the shared GLTF but skip its private clone, paint, materials and pick targets.
  const deferred = new Map();
  async function deletedRoot(obj) {
    await viewGeometry(obj);
    const box = boundsOf([obj], new THREE.Matrix4());
    const root = new THREE.Group();
    root.matrix.fromArray(obj.matrix); root.matrixAutoUpdate = false; root.matrixWorldNeedsUpdate = true;
    root.userData = { source: obj, parts: [], pendingGraphics: box };
    deferred.set(obj.id, root);
    return root;
  }
  // Add → This map draws pictures of the original layout. Prime only the requested rows and
  // keep their materials in the same cache used by a placed copy and Reset all.
  function previewMaterials(sources) {
    const waits = [];
    for (const o of sources) if (deferred.has(o.id)) for (const id of (o.tree ?? o).materials) {
      const [key, tint] = materialKey(o, id);
      if (loaded(materialCache, key)) continue;
      track(materialCache, key, () => material(id, tint));
      waits.push(materialCache.get(key));
    }
    return waits.length ? Promise.all(waits) : null;
  }
  let preparing = null;
  function restoreGraphics(build, wire) {
    if (!deferred.size) return null;
    return preparing ??= restore().finally(() => { preparing = null; });

    async function restore() {
      const pending = [...deferred.values()], objects = pending.map(r => r.userData.source);
      // Finish every load before mutating any existing root or creating a history entry. A failed
      // request leaves the saved scene intact. track() drops the failed cache entry for retry.
      const built = await build(objects);
      if (pending.some((r, i) => roots.get(objects[i].id) !== r)) throw Error('The scene changed during loading.');
      const wireframe = wire();
      for (let i = 0; i < pending.length; i++) {
        const r = pending[i], fresh = built[i];
        for (const child of [...fresh.children]) r.add(child);
        r.userData.parts = fresh.userData.parts;
        for (const part of r.userData.parts) part.userData.baseMaterial.wireframe = wireframe;
        delete r.userData.pendingGraphics;
        r.updateMatrixWorld(true);
      }
      deferred.clear();
      pickables.length = 0;
      for (const r of roots.values()) pickables.push(...r.userData.parts);
      setLiveCache(null);
    }
  }

  // The scene's pieces built as a map or a prefab's scene opens (app.js's startScene): the map's own and the streamed
  // missions' objects, counted on the loading overlay.
  async function buildPieces(streamObjects, mapName, skip = new Set()) {
    // Request every mesh and the needed materials up front so downloads overlap. Pieces are
    // still assembled in scene order below.
    const everything = [...data.objects, ...streamObjects];
    for (const obj of everything) {
      geometryOf(obj);
      if (obj.tree) geometryOf(obj.tree);
      if (skip.has(obj.id)) continue;
      for (const id of (obj.tree ?? obj).materials) { const [key, tint] = materialKey(obj, id); track(materialCache, key, () => material(id, tint)); }
    }
    let built = 0;
    for (const obj of everything) {
      try { addRoots([await (skip.has(obj.id) ? deletedRoot(obj) : buildRoot(obj))]); }
      catch (e) { console.error(obj.actor, e); setLoadErrorCount(loadErrorCount + 1); }
      built++;
      if (built % 8 === 0 || built === everything.length)
        loadingState(`Opening ${mapName}: building its pieces…`, 0.1 + 0.9 * built / everything.length,
                     `${built} of ${everything.length} pieces · meshes and textures load as they are needed`);
    }
    // A cleared layout can legitimately have no eager pieces. Its additions still follow.
    if (!roots.size && !builderMode) throw Error('No meshes could be displayed. See import notes and browser console.');
  }
  // Building-floor listings as the Build gives them (floors.js copyFloors, the Build's native_copy.copy_floors, which
  // pass the same cases): an original where the map has it keeps its own; a copy, or an original moved, joins the floor
  // it now stands in, by the box of its original's mesh vertices carried to where it stands (floorAt). Exports before
  // 15 have no floor volumes: their copies are listed nowhere, as before.
  let originalParts = null;
  const vertexBoxes = new Map(), vertex = new THREE.Vector3();
  // The export's own components of an original actor, by its key (package|level|actor).
  function partsOf(key) {
    if (!originalParts) {
      originalParts = new Map();
      for (const x of data.objects) { const k = targetKey(fromOf(x)); if (!originalParts.has(k)) originalParts.set(k, []); originalParts.get(k).push(x); }
    }
    return originalParts.get(key) ?? [];
  }
  // The export's own piece an added piece was copied from (one of its components), or the piece itself.
  const originalOf = o => (o.added ? partsOf(targetKey(o.added.from))[0] ?? null : o);
  const gameBox = box => [box.min.x, box.max.x, box.min.z, box.max.z, box.min.y, box.max.y];
  // An original actor's box [x0, x1, y0, y1, z0, z1] of its meshes' vertices where the map has it (the Build's piece_box).
  function vertexBox(original) {
    const key = targetKey(fromOf(original));
    if (vertexBoxes.has(key)) return vertexBoxes.get(key);
    const box = new THREE.Box3(), m = new THREE.Matrix4();
    for (const part of partsOf(key).length ? partsOf(key) : [original]) {
      const gltf = loaded(geometryCache, part.mesh);
      if (!gltf) return null;
      expandMeshBox(box, gltf, m.fromArray(part.matrix), true);
    }
    const result = gameBox(box);
    vertexBoxes.set(key, result);
    return result;
  }
  // A box carried as a piece is carried from one actor pose to another (the Build's moved_box): its turned corners' box.
  // `sizeBy`: the piece's size where it stands now, over its original's (the size tool plan), carried with the pose.
  function movedBox(box, before, after, sizeBy = null) {
    const m = actorMatrix(after.location, after.rotation).multiply(sizeMatrix(sizeBy)).multiply(actorMatrix(before.location, before.rotation).invert());
    const out = [Infinity, -Infinity, Infinity, -Infinity, Infinity, -Infinity];
    for (const x of box.slice(0, 2)) for (const y of box.slice(2, 4)) for (const z of box.slice(4, 6)) {
      vertex.set(x, z, y).applyMatrix4(m);
      const g = [vertex.x, vertex.z, vertex.y];
      for (let k = 0; k < 3; k++) { out[2 * k] = Math.min(out[2 * k], g[k]); out[2 * k + 1] = Math.max(out[2 * k + 1], g[k]); }
    }
    return out;
  }
  // Edits and floor listings use the trunk at the current pose, even when a crown overhangs a building.
  // A broken tree uses its actual replacement parts like any other broken prop.
  function sourceBounds(root, precise = false, box = new THREE.Box3()) {
    root.updateMatrixWorld(true);
    const { source, wholeLook } = root.userData;
    const trunk = source?.tree && !wholeLook && loaded(geometryCache, source.mesh);
    if (trunk) expandMeshBox(box.makeEmpty(), trunk, root.matrixWorld, precise);
    else box.setFromObject(root, precise);
    return box;
  }
  const drawnBox = new THREE.Box3();
  function boxOf(root, precise = false) {
    sourceBounds(root, precise, drawnBox);
    return drawnBox.isEmpty() ? null : gameBox(drawnBox);
  }
  // Adding and deleting pieces. Like moves, these are edits a project keeps and the Build makes.
  // A copy is a new piece built from its source's mesh and materials, with its own id, actor name and pivot.
  // (the clipboard, clipboard, and the copies' serial: editor_state.js)
  const newId = () => `added:${globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random()}`}`;
  // A made piece's mesh and materials; a plain one's (B2) on the plain material, but for the hidden inside faces. `pose`
  // where it stands, when known ({ location, rotation }: a free-form piece's surface aligned to the world is drawn from
  // there; without it, made_handles.js asks for it again once the piece stands in the scene).
  function madeShape(template, generated, pose = null, surfacePaint = null) {
    // A copied made piece already has materials by slot. Keep the donor's materials apart
    // from the grey preview and named overrides so a later change can restore those slots.
    const source = template.lookMaterials ? { ...template, materials: template.lookMaterials } : template;
    const shape = madeShapeOf(source, generated, pose, surfacePaint);
    if (!isPlain(generated) || !shape.materials) return shape;
    const materials = shape.materials.map(m => (data.materials[m]?.render?.family === 'hidden' ? m : PLAIN_MATERIAL));
    return { ...shape, materials, plainMaterials: materials, lookMaterials: shape.lookMaterials ?? shape.materials };
  }
  // A made piece's mesh and materials from its numbers (walls.js madeWallShape and madeSlabShape, ground.js
  // madeGroundShape: the mesh record goes into the scene's meshes), or {} when the server can't draw them.
  function madeShapeOf(template, generated, pose, surfacePaint) {
    if (isFree(generated)) {
      // (a wall's face of another look whose donor isn't read yet: asked for, the walls drawn in it again once it is)
      if (generated.kind === 'fracWall')
        for (const f of faceLooks(generated.wall)) if (!faceTemplates.has(f.look.mesh)) wantFaceTemplate(f.look);
      // (game materials named on its zones: drawn from the server's lowering once it answers, made_zone_wiring.js; its
      // look's own until then)
      const key = zoneKey(generated);
      if (key && !zoneAnswers.has(key)) wantZones?.(generated);
      return freeShape(template, generated, data.meshes, pose, faceTemplates, key ? zoneAnswers.get(key) ?? null : null, surfacePaint);
    }
    if (generated?.kind === 'fracSlab') return madeSlabShape(template, generated.slab, generated.blasts, data.meshes);
    if (generated?.kind === 'ground') return madeGroundShape(template, generated.ground, data.meshes);
    // (a made shape: its mesh asked for by POST with its numbers, its skins' materials the map's own of their paths)
    if (generated?.kind === 'shell') return madeShellShape(template, surfacePaint ? { ...generated.shell, surfacePaint } : generated.shell, data.meshes, data.materials);
    // (a placed model of the user's assets: its asset's mesh at its scale, or its box while that comes: model_wiring.js)
    if (generated?.kind === 'model') return modelShape(template, generated);
    return generated?.kind === 'fracWall' ? madeWallShape(template, generated.wall, generated.blasts, data.meshes) : {};
  }
  // An added piece: a copy of one source component, as its own actor (output name, entity id, prefab and partner).
  // A made piece stands at scale 1 whatever its donor's (custom geometry plan, M4b: the Build sets its DrawScale and
  // DrawScale3D to 1; a ground donor placed at 4 gives a look like any other): its matrix without the donor's scale.
  function unscaled(matrix) {
    const p = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3();
    matrix.decompose(p, q, s);
    return new THREE.Matrix4().compose(p, q, new THREE.Vector3(1, 1, 1));
  }
  // `placed` is the copy's matrix at its size (`sizeBy`, the size tool plan): what its root is drawn at, and its source's
  // own size from then on (a made piece has none).
  function addedObject(template, placed, { actor, entity, prefab, partner, location, rotation, tinted, flags = null, generated = null, blasts = null, breaksFurther = false,
                                          hidesWithFloor = false, state = null, sizeBy = null, durability = null, surfacePaint = null }) {
    if (generated && ['fracWall', 'fracSlab', 'ground', 'shell', 'model'].includes(generated.kind)) placed = unscaled(placed);
    const shape = madeShape(template, generated, location && rotation ? { location, rotation } : null, surfacePaint);
    return { ...template, ...shape, id: newId(), actor, layer: 'added', hidden: false, environment: false, hiddenBy: null, provenance: null,
      // its piece flags as made (piece flags plan): a paste's are its original's request, a project's its record's; the
      // template's settings (pieceFlags) stay its baseline
      initialFlags: flags ? { ...flags } : null,
      // a copy of one of the map's fracturing pieces broken (E6): its blasts, a paste's its original's
      initialBlasts: blasts?.length && !generated ? cloneBlasts(blasts) : null,
      // (and, a roof or floor the game keeps whole, asked to break further in battle: F-139)
      initialBreaksFurther: Boolean(blasts?.length && !generated && breaksFurther),
      // (listed with its building's floor though it collides with nothing, F-148: a paste's its original's)
      initialHidesWithFloor: hidesWithFloor === true,
      initialDurability: durability,
      // (a copy of a prop built broken, the broken props plan: its state, a paste's its original's; a made piece's never
      // but a placed model's, destroyed: built broken, stage B3)
      initialState: generated?.kind === 'model' ? (state === 'destroyed' ? state : null)
        : !generated && offered(template).includes(state) ? state : null,
      // `floors` stays its original's listings (its template's, a copy's included) and `cutout` its original's: the
      // copy's own listings follow where it stands (listingsNow), as the Build lists it.
      floors: originalOf(template)?.floors ?? template.floors ?? [], prefab, partner, matrix: placed.toArray(), location, rotation,
      sizeBy: !generated && sizeBy ? [...sizeBy] : null,
      // `generated`: a fracturing wall the Build makes from numbers on this piece's materials (custom geometry plan,
      // section 0), kept as the project has it; the view draws the mesh made from its numbers (madeShapeOf)
      added: { from: fromOf(template), entity, tinted, ...(generated ? { generated } : {}),
               ...(surfacePaint ? { surfacePaint: structuredClone(surfacePaint) } : {}),
               ...(template.cover ? { template: { kind: COVER_KIND, version: coverVersion(template.added?.template?.version, template.cover.type) } } : {}),
               // (an invisible ladder: the recipe version it was made by, else the latest)
               ...(template.ladder ? { template: { kind: LADDER_KIND, version: template.added?.template?.version ?? LADDER_VERSION } } : {}) } };
  }
  // The originals by key (recipeOf) and by key and component (templateFor), made at their first use.
  let originalIndex = null;
  // The exported pose of the original whose pose rule a piece has (a ladder, door, car, van or fracturing piece: Align
  // to game pose keeps it), or null.
  function recipeOf(o) {
    if (!o || o.isLight || o.isEffect || isStream(o) || !pieceGrid(o)) return null;
    // (a placed model stands anywhere: its donor's pose rule is not its own)
    if (o.added?.generated?.kind === 'model') return null;
    if (!o.added) return { location: o.location, rotation: o.rotation };
    if (!originalIndex) {
      originalIndex = new Map();
      for (const r of roots.values()) if (!r.userData.source.added) originalIndex.set(targetKey(fromOf(r.userData.source)), r.userData.source);
    }
    const original = originalIndex.get(targetKey(o.added.from)) ?? foreignTemplates.get(`${targetKey(o.added.from)}|${o.component}`);
    if (!original) return null;
    // a made wall's height is free (its columns are made for where it stands): it moves by storeys from its own
    return isMade(o) ? { location: [original.location[0], original.location[1], o.location[2]], rotation: original.rotation }
      : { location: original.location, rotation: original.rotation };
  }
  let templates = null;
  function templateFor(from, component) {
    if (!templates) {
      templates = new Map();
      for (const r of roots.values()) if (!r.userData.source.added) templates.set(`${sourceKey(r.userData.source)}|${r.userData.source.component}`, r.userData.source);
    }
    return templates.get(`${targetKey(from)}|${component}`) ?? foreignTemplates.get(`${targetKey(from)}|${component}`);
  }

  return { addedObject, addRoots, baseMatrix, boundsOf, boxOf, buildPieces, buildRoot, drawLook, loaded, madeShape, material, programFrame,
           materialCache, materialKey, movedBox, originalOf, paintVisible, partsOf, pick, pickAll, placeObjects, PLAIN_MATERIAL, rayAt,
           preparePaintMaterials, releasePaintMaterials, prepareShapes, previewMaterials, recipeOf, removeRoots, restoreGraphics, sourceBounds, templateFor,
           texture, track, unscaled, vertexBox };
}
