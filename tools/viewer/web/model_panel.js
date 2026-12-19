// A placed model's section of the piece panel (the asset library plan, 10.2 and section 5; design 3A of its mock
// designs): one Model section of a few lines under the actions row, before the usual folds. Its facts (size in tiles
// and storeys at its scale, triangles, collision, light), whether its asset changed in the library since this map's
// last Build, the line that a size or a mirror of its own adds a mesh to the built map, and a missing asset's box
// (what the view draws and what the Build does until it is back), with Restore where the library keeps its deleted
// copy and Import… (the Open window's Assets side, asset_library.js). Its heading and source fields are selection.js's;
// its Flags, Durability, Size and Place folds are those of any piece.
//
// createModelPanel takes what it needs as one argument object: the page's element lookup, the model wiring
// (model_wiring.js: entryOf, recordOf), the scene's roots and the last Build's status (lastBuildOf(): editor_state.js
// lastBuild, for the open project, or null), and a missing model's two ways back (restore(entry, aid): the deleted copy
// restored and drawn again; importer(): the Assets side's import). Registered with the edit hub's select runs
// (edit_hub.js); no state.
import { onHub } from './edit_hub.js';
import { extraMeshWords, isModel, missingWords, modelWords, scaleOf } from './made_models.js';

/** Whether the last Build of this project made the asset `aid` at another revision than the library's now (builds.py
 *  assets_changed's `assetsChanged`): the words for its line, or ''. */
export function changedWords(aid, build) {
  const found = (build?.package?.assetsChanged ?? []).find(c => c.kind === 'model' && c.id === aid);
  return found ? `Changed in your library since this map's last Build (${found.words}): build again to bring it in.` : '';
}

export function createModelPanel({ $, models, roots, lastBuildOf, lightOf, restore = null, importer = null, wreck = null }) {
  onHub('select-sections', 'model', root => { $('modelBox').hidden = !isModel(root?.userData.source); });
  onHub('select-piece', 'model', (root, obj) => { if (isModel(obj)) panel(obj); });
  onHub('select-chips', 'model', (chips, root) => {
    const obj = root.userData.source;
    if (!isModel(obj) || !models.entryOf(obj.added.generated.model.asset)?.missing) return;
    const chip = document.createElement('span');
    chip.className = 'chip warn'; chip.textContent = 'Missing';
    chip.title = 'Its asset is not in your library: the view draws its box and the Build leaves it out until it is back';
    chips.prepend(chip);
  });

  function panel(obj) {
    const g = obj.added.generated, aid = g.model.asset, entry = models.entryOf(aid), record = entry?.record ?? null;
    const scale = scaleOf(g);
    // (a missing one's heading names it: its box says the rest)
    $('modelFacts').hidden = Boolean(entry?.missing);
    $('modelFacts').textContent = entry?.missing ? '' : modelWords(record, g).state;
    // (its light: the last baked Build's part by part, or live and why: model_light.js)
    const light = !entry?.missing && lightOf ? lightOf(obj) : null;
    $('modelLight').hidden = !light; $('modelLight').textContent = light?.text ?? ''; $('modelLight').title = light?.title ?? '';
    const changed = record ? changedWords(aid, lastBuildOf()) : '';
    $('modelChanged').hidden = !changed;
    $('modelChanged').textContent = changed;
    // (the other placements of the same asset, in this map or prefab, whose scales make the meshes it shares)
    const others = [...roots.values()].filter(r => r.userData.source !== obj && !r.userData.deleted && isModel(r.userData.source)
      && r.userData.source.added.generated.model.asset === aid).map(r => scaleOf(r.userData.source.added.generated));
    const extra = record ? extraMeshWords(scale, others) : '';
    $('modelExtra').hidden = !extra;
    $('modelExtra').textContent = extra;
    const missing = entry?.missing ? missingWords(aid, entry.said) : null;
    $('modelMissing').hidden = !missing;
    if (missing) {
      $('modelMissingHead').textContent = missing.head;
      $('modelMissingText').textContent = missing.state;
      const kept = entry.said?.deleted?.entry ?? null;
      $('modelRestore').hidden = !kept || !restore;
      $('modelRestore').onclick = () => restore?.(kept, aid);
      $('modelImport').hidden = !importer;
      $('modelImport').onclick = () => importer?.();
    }
    // (how it breaks, its presets by name, Open the asset and Show the wreck: model_wreck.js)
    wreck?.panel(obj);
    $('modelHow').textContent = missing
      ? 'A missing model still picks, moves, turns, copies and deletes as any piece; its place, turn and size are kept in the project.'
      : 'A model of your library, drawn in its own mesh and textures. Size and Mirror change this placement only, never the model; '
        + 'the Build makes it on a copy of a plain piece of this map, chosen again at each Build.';
  }
}
