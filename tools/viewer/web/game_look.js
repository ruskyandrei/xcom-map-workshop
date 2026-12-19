// One renderer's Game look. The page schedules frames and supplies the late effects layer and sun controls.
import { setSceneDepth } from './effects_preview.js';
import { data, lighting, projectAtmosphere, roots } from './editor_state.js';
import { onHub } from './edit_hub.js';
import { fogShared } from './atmosphere_shader.js';
import { createPostChain } from './post_chain.js';
import { postSettings, postUniforms } from './post_grade.js';
import { atmosphereWith } from './atmosphere_rules.js';
import { sunTurned } from './sun_rules.js';
import { createBakedLight } from './baked_light.js';
import { createBuildLight } from './build_light.js';
import { missingByAddress } from './texture_file.js';
import { COVER_KIND } from './cover.js';
import { LADDER_KIND } from './ladder_path.js';

export function createGameLook({ $, assetUrl, camera, content, controls, editState, hemisphere, likenessLayer, modelLight,
                                 reachedPieces, relitPieces, renderer, restoreOriginals, sun, viewSun, world, atmosphereFor = () => undefined }) {
  // Take from the view (LWR map packs plan, 4.5): the 3D view as it is now, on a canvas of its own. The renderer keeps no
  // drawing buffer, so a frame is drawn here and copied at once (as pieces.paintThumbs copies its pictures), with the
  // editor's helpers hidden for that frame: everything in the world but the map's pieces, its lights and its effects'
  // likenesses (the grids, the gizmos, the handles, the markers, the play area, the selection's outline), and the pieces
  // the game never draws (cover blocks, invisible floors and invisible ladders). The next frame draws them again. (Clear map's module,
  // which makes the Map picture dialog, is given it: it reads the Effects view's likeness layer, made further down.)
  // The Game look's frame (game-likeness plan, C3: post_chain.js): the map's parts (grabView's: the pieces, the lights
  // and the effects' likenesses) drawn to a floating-point target, then bloomed, put in the game's gamma and graded by the
  // map's settings at the camera's target (a post-process volume's there), and the helpers drawn after, ungraded. A look
  // switched to Game compiles the pieces' shaders for the target first, the last frame staying meanwhile.
  const postChain = createPostChain(renderer);
  let postParts = null, postReady = false, postWarming = null, postKey = '', postValues = null;
  const gameLook = () => $('lighting').value === 'game';
  // The map's baked light (B2: baked_light.js), made as a map opens and loaded when the Game look is first on
  let bakedLight = null;
  // The project's last baked Build's own light (B4: build_light.js): the pieces as built lit by its lightmaps, a placed
  // model part by part (model_light.js)
  const { plan: buildLightPlan, show: showBuildLight, state: buildLightState } = createBuildLight({
    $, editState, modelLight, reachedPieces, relitPieces, bakedLight: () => bakedLight,
    // (made just below: called through)
    refresh: () => refreshBaked() });
  // (B4: the map's pieces moved, deleted or relit, and the added ones, lit live after each edit, and once it loads; the
  // pieces as the project's last baked Build built them by its lightmaps)
  const refreshBaked = () => { bakedLight?.refresh(buildLightPlan()); };
  onHub('edit', 'baked-light', refreshBaked);
  onHub('scene', 'baked-light', refreshBaked);
  const missingExtensions = missingByAddress(globalThis.location?.search);
  const hasExtension = name => !missingExtensions.has(name) && Boolean(renderer.extensions.has(name));
  let releaseTargets = null;
  // Game at startup samples the original lightmapped parts before the project's moves and
  // broken states. Loading the atlases does not require drawing or compiling the original scene.
  async function loadBaked() {
    // The light calibration samples even deleted original meshes. Have their actual parts ready
    // before the first atlas load. On failure leave lighting live and let a later switch retry.
    if (bakedLight && !bakedLight.asked() && !await restoreOriginals()) return;
    await bakedLight?.load();
    refreshBaked();
  }
  function warmLook() {
    clearTimeout(releaseTargets);
    postReady = false;
    if (!gameLook() || !data) {
      // Preserve quick toggles. Wait for any compile using the target, including one begun
      // immediately before switching away. Captures and resize are synchronous.
      const pending = postWarming;
      releaseTargets = setTimeout(async () => {
        await pending;
        if (!gameLook() && pending === postWarming) postChain.release();
      }, 30000);
      return Promise.resolve();
    }
    const warming = postWarming = loadBaked().then(() => postChain.warm(world, camera))
      .catch(error => console.warn(`Game look shaders not compiled ahead: ${error.message}`))
      .then(() => { if (postWarming === warming && gameLook()) postReady = true; });
    return warming;
  }
  // The map's atmosphere as the view draws it: the project's fog and colour over the map's own (C5b), one object while
  // neither changes (the frame works its values out again only for a new one)
  let viewAtmosphereKey = null, viewAtmosphereValue = null, fogDrawn = null;
  function viewAtmosphere() {
    // (the asset view's stage light, Stage: the stage's own atmosphere, none; undefined: the map's)
    const own = atmosphereFor();
    if (own !== undefined) return own;
    if (!viewAtmosphereKey || viewAtmosphereKey[0] !== data?.atmosphere || viewAtmosphereKey[1] !== projectAtmosphere) {
      viewAtmosphereKey = [data?.atmosphere, projectAtmosphere];
      viewAtmosphereValue = atmosphereWith(data?.atmosphere ?? null, projectAtmosphere);
    }
    return viewAtmosphereValue;
  }
  /** The map's grade and bloom in effect now: { settings, values } (the camera's target's volume, the Brightness). */
  function postNow() {
    const atmosphere = viewAtmosphere();
    const t = controls.target, settings = postSettings(atmosphere ?? null, [t.x, t.z, t.y]);
    const key = `${settings.volume}|${renderer.toneMappingExposure}`;
    if (key !== postKey || !postValues || postValues.atmosphere !== atmosphere) {
      postKey = key;
      postValues = { atmosphere, settings, uniforms: postUniforms(settings, renderer.toneMappingExposure) };
    }
    return postValues;
  }
  /** Draw the view: in the Game look through the chain (false while its shaders compile: nothing drawn), else as it
   *  is. `helpers` false leaves the gizmo, handles and markers out of the Game look's frame (grabView hides them). */
  function drawFrame(helpers = true) {
    renderer.info.reset();
    if (!gameLook() || !data) { renderer.render(world, camera); return true; }
    if (!postReady) return false;
    postParts ??= new Set([content, hemisphere, sun, sun.target, likenessLayer()]);
    // (the effects' likenesses after the pieces, with their depth: a soft particle's edge, E3)
    postChain.render(world, camera, postParts, postNow().uniforms, helpers, { object: likenessLayer(), depth: texture => setSceneDepth(texture, camera) });
    return true;
  }

  function grabView() {
    const keep = new Set([content, hemisphere, sun, sun.target, likenessLayer()]), hidden = [];
    const hide = object => { if (object.visible) { object.visible = false; hidden.push(object); } };
    for (const child of world.children) if (!keep.has(child) && !child.isLight) hide(child);
    for (const root of roots.values()) if ([COVER_KIND, LADDER_KIND].includes(root.userData.source.added?.template?.kind)) hide(root);
    try {
      if (!drawFrame(false)) renderer.render(world, camera);
      const source = renderer.domElement;
      if (!source.width || !source.height) return null;
      const canvas = document.createElement('canvas');
      canvas.width = source.width; canvas.height = source.height;
      canvas.getContext('2d').drawImage(source, 0, 0);
      return canvas;
    } catch { return null; }
    finally { for (const object of hidden) object.visible = true; }
  }

  function startBaked() {
    bakedLight?.reset();
    bakedLight = data.scope === 'map' && !data.preview ? createBakedLight({ data, roots, assetUrl, hasExtension }) : null;
  }

  function updateFog() {
    if (lighting && viewAtmosphere() !== fogDrawn) { fogDrawn = viewAtmosphere(); lighting.fog?.(); }
  }

  function updateSunShadows() {
    bakedLight?.setSunShadows(!sunTurned(viewSun(), data));
  }

  function postHooks() {
    return { now: () => postNow(), ready: () => postReady, chain: postChain, fog: fogShared, draw: helpers => drawFrame(helpers),
            baked: () => bakedLight?.state() ?? null, setBaked: on => bakedLight?.set(on), buildLight: () => buildLightState() };
  }

  return { drawFrame, gameLook, grabView, hasExtension, loadBaked, postHooks, refreshBaked, startBaked, showBuildLight, updateFog,
           updateSunShadows, viewAtmosphere, warmLook };
}
