// Switching the views (refactor stage P9): the views (Buildings, Lights, Landing zones, Effects, Spawns, EXALT, Diagonal
// cover, Patches) are on one at
// a time, or none (the normal view: setNormalView). After a view or one of the Normal view's switches changed:
// whether lights are drawn, what stays selected and the panel for it (syncLights), and the views' list, the Normal
// view's switches and the Lights view's Area lights and reach outlines as they now are (lightButton). Each view's own
// switch (setLightsShown, setVolumesShown and the others) is its module's.
//
// The views' place (chosen 23 November 2026, design A with design C's switches; UI-GUIDELINES.md section
// 2): one Views button on the rail, showing the icon of the view that is on, and its list, a row for each view with its
// key and, under the row of the view that is on, that view's switches. VIEWS is the one table of them: the list's on
// marks, the button's icon and words and the views' keys (viewByKey, navigation.js) come from it. A view with a `shown`
// test (the EXALT view: while the project serves a data recovery or a covert extraction; the Patches view: while the
// header's mission streams a Long War patch level) has its row and its key only while that holds. While the asset view
// is open (asset_view.js) the map's views stand aside: the list shows Normal and the model's Collision view (Shift+O),
// Tiles view (Shift+I: asset_tiles_view.js), Lightmap view (Shift+M: asset_lightmap_view.js) and, while the model leaves
// a wreck, its Wreck view (Shift+K: asset_wreck_view.js) alone, which show at no other time (`asset`).
//
// createViews takes what it needs of app.js as one argument object, when app.js makes it, after the selection: the
// gizmo, the views' switches and refreshes, the Spawns view's layer and its panel (made before it: follow-up 3.24), and
// whether a landing zone can be picked in the view that is on. It keeps no state: which view is on and the switches are editor_state.js's.
import { areaShown, assetCollision, assetLightmap, assetOpen, assetTiles, assetWreck, materialOpen, boxesShown, data, diagonalOn, effectsOn, lightRoots, lightsOn, lightsShown, normalEffects, normalLights,
         normalSpawns, normalZones, ownSet, patchesOn, pickBox, pickedZone, reachShown, setBoxesShownValue, setLightsShownValue,
         setNormalEffectsValue, setNormalLightsValue, setOwnPickedValue, spawnsMode, tacticalOn, spawnsOn, volumeRoots,
         volumesOn, zonesOn } from './editor_state.js';
import { rememberView, viewDefault } from './storage.js';

// The Normal switches that follow Settings' Remember option. Spawns and landing zones keep their own preferences.
const NORMAL_SWITCHES = { normalLights: setNormalLightsValue, boxesToggle: setBoxesShownValue, normalEffects: setNormalEffectsValue };
const normalSwitchesAvailable = () => data?.scope === 'map' && !data.preview;

// Restore before building the layers so their first drawing and picking agree, in maps and the prefab editor alike.
export function restoreNormalSwitches() {
  for (const [id, set] of Object.entries(NORMAL_SWITCHES)) set(normalSwitchesAvailable() && viewDefault(id) === '1');
  setLightsShownValue(normalLights);
}

// The views, in the list's order: the row's id, its name, its icon, its key (with Shift), whether it is on, and the
// name of its switch among createViews' arguments (the normal view's: setNormalView).
export const VIEWS = [
  { id: 'editNormal', name: 'Normal', icon: 'i-normal', key: 'n',
    on: () => (assetOpen ? !assetCollision && !assetTiles && !assetLightmap && !assetWreck : !volumesOn && !lightsOn && !zonesOn && !effectsOn && !spawnsOn && !diagonalOn && !patchesOn && !tacticalOn),
    switch: null },
  // (the asset view's: a model's collision solids over it; O, the free letter of its look)
  { id: 'editCollision', name: 'Collision', icon: 'i-collision', key: 'o', on: () => assetCollision, switch: 'setCollisionShown', asset: true },
  // (and its forecast of the tiles round a placement, drawn: I, a letter no view has)
  { id: 'editTiles', name: 'Tiles', icon: 'i-tiles', key: 'i', on: () => assetTiles, switch: 'setTilesShown', asset: true },
  // (and the Build's lightmap layout of it at the density chosen: M, a letter no view has)
  { id: 'editLightmap', name: 'Lightmap', icon: 'i-lightmap', key: 'm', on: () => assetLightmap, switch: 'setLightmapShown', asset: true },
  // (and its wreck lined up against it, while it leaves one: K, the mock's key, free in this table and the hints)
  { id: 'editWreck', name: 'Wreck', icon: 'i-wreck', key: 'k', on: () => assetWreck, switch: 'setWreckShown', asset: true, shown: 'wreckServed' },
  { id: 'editBuildings', name: 'Buildings', icon: 'i-building', key: 'b', on: () => volumesOn, switch: 'setVolumesShown' },
  { id: 'editLights', name: 'Lights', icon: 'i-light', key: 'l', on: () => lightsOn, switch: 'setLightsShown' },
  { id: 'editZones', name: 'Landing zones', icon: 'i-zone', key: 'z', on: () => zonesOn, switch: 'setZonesShown' },
  { id: 'editEffects', name: 'Effects', icon: 'i-effect', key: 'x', on: () => effectsOn, switch: 'setEffectsShown' },
  { id: 'editSpawns', name: 'Spawns', icon: 'i-spawn', key: 'u', on: () => spawnsOn && spawnsMode !== 'exalt', switch: 'setSpawnsShown' },
  // (T: the free letter of its name; shown while the project serves a data recovery or covert extraction: exalt_wiring.js)
  { id: 'editExalt', name: 'EXALT', icon: 'i-exalt', key: 't', on: () => spawnsOn && spawnsMode === 'exalt', switch: 'setExaltShown',
    shown: 'exaltServed' },
  // (C for cover: Shift+D is the camera's fast pan right)
  { id: 'editDiagonal', name: 'Diagonal cover', icon: 'i-diag', key: 'c', on: () => diagonalOn, switch: 'setDiagonalShown' },
  { id: 'editTactical', name: 'Tactical Preview', icon: 'i-tactical', key: 'v', on: () => tacticalOn, switch: 'setTacticalShown' },
  // (shown while the header's mission streams a Long War patch level: patches_wiring.js)
  { id: 'editPatches', name: 'Patches', icon: 'i-patch', key: 'p', on: () => patchesOn, switch: 'setPatchesShown', shown: 'patchesServed' },
];

/** The words of the Views button's tooltip: the view that is on and the keys (`views`: those shown). */
export function viewsTitle(view, views = VIEWS) {
  const keys = views.map(v => v.key.toUpperCase());
  return `Views: the ${view.name} view is on. Shift+${keys.slice(0, -1).join(', ')} and ${keys.at(-1)} switch them`;
}

export function createViews({ $, setTacticalShown, exaltServed, gizmo, patchesServed, pickZone, refreshLightShapes, refreshLightVisibility, refreshPickBox,
                              refreshVolumes, select, setCollisionShown, setDiagonalShown, setEffectsShown, setExaltShown, setLightmapShown,
                              setLightsShown, setPatchesShown, setSpawnsShown, setTilesShown, setVolumesShown, setWreckShown = () => {},
                              setZonesShown, spawnLayer, spawnPanel, spawnsShown, wreckServed = () => false, zonesPickedHere }) {
  const switches = { setTacticalShown, setCollisionShown, setDiagonalShown, setEffectsShown, setExaltShown, setLightmapShown, setLightsShown,
                     setPatchesShown, setSpawnsShown, setTilesShown, setVolumesShown, setWreckShown, setZonesShown };
  const tests = { exaltServed, patchesServed, wreckServed };
  // (a material open in the asset view's frame: Normal alone, its switch the repeat boxes: material_view.js)
  const viewShown = v => (assetOpen ? (Boolean(v.asset) && !materialOpen) || !v.switch : !v.asset) && (!v.shown || Boolean(tests[v.shown]()));
  // Capture all three when opting in, then only the switch the user changed. Pasting can show lights temporarily.
  function rememberNormalSwitches(ids = Object.keys(NORMAL_SWITCHES)) {
    if (normalSwitchesAvailable()) for (const id of ids) rememberView(id, $(id).checked ? '1' : '0');
  }
  for (const id of Object.keys(NORMAL_SWITCHES)) $(id).addEventListener('change', () => rememberNormalSwitches([id]));
  // The normal view: out of the Buildings view, the Lights view, the Landing zones view and the Effects view.
  function setNormalView() {
    for (const v of VIEWS) if (v.switch && v.on() && viewShown(v)) switches[v.switch](false);
  }
  /** A view's key (with Shift) switched: the view on, or off again where it is on (the normal view's key: the normal
   *  view); false for a key no view has. */
  function viewByKey(key) {
    const v = VIEWS.find(x => x.key === key);
    if (!v || !viewShown(v)) return false;
    if (data) { if (!v.switch) setNormalView(); else switches[v.switch](!v.on()); }
    return true;
  }
  // After a view or a switch changed: whether lights are drawn, what stays selected, the buttons.
  function syncLights() {
    setLightsShownValue(lightsOn || (normalLights && !volumesOn));
    if (volumesOn || lightsOn || !boxesShown) { ownSet.clear(); if (!volumesOn) setOwnPickedValue(null); }
    const picks = gizmo.picks();
    const keep = picks.ids.filter(id => (lightRoots.has(id) ? lightsShown : volumeRoots.has(id) ? volumesOn || (boxesShown && !lightsOn) : !lightsOn));
    if (keep.length !== picks.ids.length) gizmo.setSelection(keep, picks.active); else gizmo.regroup();
    refreshLightVisibility(); lightButton(); refreshLightShapes(); refreshVolumes();
    if (pickBox) refreshPickBox(true);
    if (data) select(gizmo.active, false, true);
  }
  function lightButton() {
    // (a landing zone picked in the normal view goes with it: another view picks other things)
    if (pickedZone && !zonesPickedHere()) pickZone(null);
    // (the Diagonal cover view steps aside for another view turned on, which comes here once it is: its switch turns
    // the others off itself)
    if (diagonalOn && (volumesOn || lightsOn || zonesOn || effectsOn || spawnsOn)) { setDiagonalShown(false); return; }
    // (and so does the Patches view)
    if (patchesOn && (volumesOn || lightsOn || zonesOn || effectsOn || spawnsOn || diagonalOn)) { setPatchesShown(false); return; }
    if (tacticalOn && VIEWS.some(v => v.id !== 'editTactical' && v.on())) { setTacticalShown(false); return; }
    for (const v of VIEWS) {
      const on = v.on();
      $(v.id).classList.toggle('on', on); $(v.id).setAttribute('aria-pressed', on);
      $(v.id).hidden = !viewShown(v);
    }
    // the Views button: the icon of the view that is on, marked on while a view other than the normal one is
    const view = VIEWS.find(v => v.on() && viewShown(v)) ?? VIEWS[0];
    $('viewsIcon').setAttribute('href', `#${view.icon}`);
    $('viewsButton').classList.toggle('on', view !== VIEWS[0]);
    $('viewsButton').title = viewsTitle(view, VIEWS.filter(viewShown));
    $('normalLights').checked = normalLights; $('boxesToggle').checked = boxesShown; $('normalEffects').checked = normalEffects;
    $('normalSpawns').checked = normalSpawns; $('normalZones').checked = normalZones;
    // (the spawn markers show with the view, or with the switch in the normal view)
    if (tacticalOn) placeList();
    spawnLayer.visible = spawnsShown(); spawnPanel();
    $('areaToggle').checked = areaShown; $('reachToggle').checked = reachShown;
    $('areaToggle').disabled = $('reachToggle').disabled = !lightsShown;
  }
  // The Views button: a click keeps its list open (pinned) until a click elsewhere, for a hand that would rather not
  // hover; the list shows while the pointer is over the button or the list as the rail's other lists do
  const fly = $('viewsFly');
  function pin(on) { fly.classList.toggle('pinned', on); $('viewsButton').setAttribute('aria-expanded', String(on)); if (on) placeList(); }
  $('viewsButton').onclick = () => pin(!fly.classList.contains('pinned'));
  // The list stands beside its button, as the Build menu stands beside Add (24 November 2026); where it would
  // run past the window's foot it is lifted, as far as the window's top. Measured as it shows (hidden, it has no size).
  function placeList() {
    const list = $('viewsFlyout');
    requestAnimationFrame(() => {
      const b = $('viewsButton').getBoundingClientRect(), h = list.getBoundingClientRect().height;
      const over = b.top - 5 + h - (window.innerHeight - 12);
      list.style.top = `${-5 - (over > 0 ? Math.min(over, Math.max(0, b.top - 17)) : 0)}px`;
    });
  }
  fly.addEventListener('pointerenter', placeList);
  window.addEventListener('resize', () => { if (fly.classList.contains('pinned')) placeList(); });
  document.addEventListener('pointerdown', e => { if (fly.classList.contains('pinned') && !fly.contains(e.target)) pin(false); });

  return { lightButton, rememberNormalSwitches, setNormalView, syncLights, viewByKey };
}
