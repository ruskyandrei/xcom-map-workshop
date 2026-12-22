// The menu of the map or the prefab that is open, and the way to another (refactor stage P9; the prefab menus plan,
// stage M2). The header's second button names what is open: Map and the map's name, or Prefab and the prefab's (a map
// and a prefab are never open together). Its menu, drawn afresh as it opens (renderMapMenu), holds:
// - what is open: the map's name and its own items (Map settings, Missions, Map picture, Map grid, Clear map: their
//   handlers are their areas', scene_start.js shows them as the scene allows), or the prefab's name, revision and its
//   items (Save, Save as, Export to a file, Find missing pieces);
// - Open: Maps…, Prefabs… and Assets…, each with how many there are, each opening its side of the
//   Open window (showOpen; M and, in the builder, Ctrl+O call it too);
// - New map, New prefab and the map's own Clear map command.
// The Open window is three dialogs that read as one, titled Open, each head carrying the same switch, Maps, Prefabs and
// Assets with their counts (prefab_browser.js openSwitch): the map browser (map_browser.js) is its Maps side, the
// prefab cards (prefab_browser.js) its Prefabs side, the user's models (asset_library.js, with the Import a model
// window, asset_import.js) its Assets side. A click on the switch shuts one and shows the other in its place.
// Here too: the server's list of maps and the map browser made from it as the page opens (map_browser.js is the
// dialog itself), a map's name in the lists (mapLabel), the list brought up to the server's after maps were prepared
// elsewhere (refreshMapList), and choosing a map opening it (makeMapBrowser, from app.js's open). The map list and the
// browser (mapCatalogue, mapBrowser) are editor_state.js's: app.js's open sets the list and shows the browser on a map
// not prepared yet. The Maps side's Import… opens the import step (map_import.js), made here with the browser: a map
// imported joins the list and the browser at once, and one removed leaves both.
//
// createMapMenu takes what it needs of app.js as one argument object, when app.js makes it, where mapLabel was (the
// build window, the file dialog and the project manager are given it after): the menu's handlers are set then.
import { ask } from './api.js';
import { plural, text } from './dom_words.js';
import { activeMapId, builder, builderMode, mapBrowser, mapCatalogue, placing, prefabLibrary, setLeaving,
         setMapBrowser } from './editor_state.js';
import { createMapBrowser } from './map_browser.js';
import { connectNewMap } from './new_map.js';
import { createMapImport, importedWords } from './map_import.js';
import { createPrefabBrowserWindow, openSwitch } from './prefab_browser.js';
import { createAssetLibraryWindow } from './asset_library.js';
import { createAssetImport } from './asset_import.js';
import { modalOpen } from './modal.js';
import { importedWords as bundleWords } from './asset_exchange_words.js';

export function createMapMenu({ $, assets, dirty, flashHint, goTo, recoverPrefabSources, saveProject, showPop,
                                showPrefabDialog, stopPlacing }) {
  // the Open window's Prefabs side and the switch in each side's head, made with the map browser (makeMapBrowser)
  let prefabWindow = null, mapSwitch = null, prefabSwitch = null, assetSwitch = null;
  // its Assets side and the Import a model window, made now (they need no map): `assets` gives a model's picture, the
  // open document's placements of it, the open project and the asset view's opening (app.js, called through)
  const assetImport = createAssetImport({
    els: { root: $('assetImportDialog'), form: $('assetImportForm'), title: $('assetImportTitle'), close: $('assetImportClose'), file: $('assetImportFile'),
           size: $('assetImportSize'), format: $('assetImportFormat'), progress: $('assetImportProgress'),
           progressText: $('assetImportProgressText'), stop: $('assetImportStop'), bar: $('assetImportBar'), refused: $('assetImportRefused'),
           grid: $('assetImportGrid'), name: $('assetImportName'), tags: $('assetImportTags'), foundLabel: $('assetImportFoundLabel'),
           found: $('assetImportFound'), note: $('assetImportNote'), message: $('assetImportMessage'), picker: $('assetImportPicker'),
           ok: $('assetImportOk'), cancel: $('assetImportCancel') },
    onImported: saved => {
      flashHint(`Imported ${saved.name}: open it to set its size and pivot, or place it from the Add panel's Models`);
      // The imported id can already stand in the open document as a missing box.
      assets.changed('model', saved.id);
      if (saved.pair?.wreck) assets.changed('model', saved.pair.wreck.id);
      assets.imported(saved.id);
      if (!assetWindow.open) assetWindow.show(saved.id); else assetWindow.changed(saved.id);
    },
    // (a bundle's models and its prefab: the Assets side, the Models scope and the prefab library read again)
    onBundle: answer => {
      flashHint(bundleWords(answer));
      // Refresh what the user just agreed to change, including placements bound through slots.
      for (const r of answer.imported) if (['add', 'replaced', 'kept both'].includes(r.action)) assets.changed(r.kind, r.id);
      assets.imported(null);
      prefabLibrary?.refresh();
      if (answer.selected) {
        if (prefabWindow?.open) prefabWindow.close();
        assetWindow.showPack(answer);
        return;
      }
      // (a model chosen first, else a saved look: its card's key, stage M6)
      const look = answer.imported.find(r => r.kind === 'look')?.id;
      const first = answer.imported.find(r => r.kind === 'model')?.id ?? (look ? `look:${look}` : null);
      if (!assetWindow.open && !prefabWindow?.open) assetWindow.show(first); else assetWindow.changed(first);
    },
    // (a model reimported: its card, the Models scope and the asset view where it is open read it again)
    onReimported: saved => {
      flashHint(`Reimported ${saved.id} as revision ${saved.revision}: its placements follow it`);
      assets.imported(saved.id);
      assets.reimported(saved.id);
      assetWindow.changed(saved.id);
    },
    // (a replace's words count the placements using a model, through the wrecks they leave: KB-195)
    placements: id => assets.usesHere(id), materialUses: assets.materialsHere });
  const assetWindow = createAssetLibraryWindow({
    els: { root: $('openAssetDialog'), form: $('openAssetForm'), filter: $('openAssetFilter'), order: $('openAssetOrder'),
           chips: $('openAssetChips'), note: $('openAssetNote'), place: $('openAssetPlace'), cards: $('openAssetCards'), drop: $('openAssetDrop'),
           acts: $('openAssetActs'), importButton: $('openAssetImport'), file: $('openAssetFile'), count: $('openAssetCount'),
           ok: $('openAssetOk'), cancel: $('openAssetCancel'), close: $('openAssetClose'), reimportFile: $('assetReimportFile') },
    importer: assetImport, pictureOf: m => assets.pictureOf(m), placements: id => assets.placements(id),
    projectId: () => assets.projectId(), onOpen: id => assets.open(id), hint: flashHint, onCounts: () => counts(),
    onChanged: (kind, id) => assets.changed(kind, id), opensWhy: () => assets.opensWhy(),
    // (the materials made from pictures: their cards' samples, opening one, pictures made into a draft, a made piece
    // naming one: app.js, called through)
    materials: { pictureOf: row => assets.materialPicture(row), open: id => assets.openMaterial(id), pictures: files => assets.pictures(files),
                 here: id => assets.materialsHere(id) },
    // (the saved looks, stage M6: their cards' samples, one opened read-only, the walls showing one, the page's own
    // listing read again after a change: app.js, called through)
    looks: { pictureOf: row => assets.lookPicture(row), open: id => assets.openLook(id),
             changed: id => assets.looksChanged(id) } });
  assetSwitch = openSwitch($('openAssetForm').querySelector('.dialoghead'), 'assets', switchTo);
  const mapLabel = id => mapCatalogue?.maps.find(m => m.id === id)?.label ?? id ?? '';
  // Maps were prepared outside the map browser: the list it shows is brought up to the server's, entry by entry (the
  // browser keeps the array it was given).
  async function refreshMapList() {
    if (!mapCatalogue) return;
    try {
      const fresh = await ask('/maps.json');
      if (!fresh) return;
      for (const map of fresh.maps) {
        const mine = mapCatalogue.maps.find(m => m.id === map.id);
        if (mine) { delete mine.outdated; Object.assign(mine, map); } else mapCatalogue.maps.push(map);
      }
    } catch { /* the list stays as it was; a reload brings it */ }
  }
  // The Open window, made as the page opens (app.js's open, given the map the address asks for and the address's
  // parameters): the map browser, the prefab cards, the switch in both heads.
  function makeMapBrowser(activeMap, parameters) {
      connectNewMap({ $, goTo });
      // (the map the address asks for, when it isn't prepared yet: kept now, as the browser marks its entry ready)
      const askedUnprepared = !builderMode && activeMap && !activeMap.ready ? activeMapId : null;
      // On a patch preview the open map counts as not open: choosing it opens its original layout.
      const current = activeMap?.ready && !parameters.get('scene') ? activeMapId : null;
      // the import step (map_import.js): what the server read of the file, then the map in the list and the browser
      const importer = createMapImport({
        els: { root: $('importDialog'), form: $('importForm'), title: $('importTitle'), close: $('importClose'), file: $('importFile'), size: $('importSize'),
               format: $('importFormat'), name: $('importName'), nameNote: $('importNameNote'), label: $('importLabel'),
               missions: $('importMissions'), missionsNote: $('importMissionsNote'), found: $('importFound'), notes: $('importNotes'),
               where: $('importWhere'), message: $('importMessage'), bar: $('importBar'), ok: $('importOk'), cancel: $('importCancel') },
        say: (words, warn) => mapBrowser.say(words, warn),
        onImported: (entry, read, done) => {
          const at = mapCatalogue.maps.findIndex(m => m.id === entry.id);
          if (at >= 0) mapCatalogue.maps.splice(at, 1, entry); else mapCatalogue.maps.push(entry);
          mapBrowser.add({ ...entry }, importedWords(entry, done));
          prefabLibrary.mapsChanged();
          counts();
        } });
      setMapBrowser(createMapBrowser({ els: { root: $('mapDialog'), form: $('mapForm'), search: $('mapSearch'), prepared: $('mapPrepared'),
        groups: $('mapGroups'), list: $('mapList'), count: $('mapCount'), selection: $('mapSelection'), message: $('mapMessage'), bar: $('mapBar'), ok: $('mapOk'),
        cancel: $('mapCancel'), close: $('mapClose'), importButton: $('mapImport'), removeButton: $('mapRemove'), confirm: $('mapConfirm') },
        maps: mapCatalogue.maps.filter(m => !m.blankBase), current, onImport: () => importer.start(),
        onRemoved: id => {
          const at = mapCatalogue.maps.findIndex(m => m.id === id);
          if (at >= 0) mapCatalogue.maps.splice(at, 1);
          prefabLibrary.mapsChanged();
          counts();
        },
        // The map asked for but not prepared yet opens as asked once it is ready: the address as it was, its project,
        // mission and layout too (review finding 7; nothing is open meanwhile). The open map, re-exported in the
        // browser, opens again as it is, as Prepare's re-export does (prepare.js). Any other map chosen is a switch of
        // map, which opens it alone.
        onOpen: id => {
          mapBrowser.close();
          if (id === askedUnprepared) { setLeaving(true); location.reload(); return; }
          if (id === current) { location.reload(); return; }
          goTo({ map: id, scene: null, project: null, mission: null });
        } }));
      prefabWindow = createPrefabBrowserWindow({
        els: { root: $('openPrefabDialog'), form: $('openPrefabForm'), filter: $('openPrefabFilter'), order: $('openPrefabOrder'),
               place: $('openPrefabPlace'), note: $('openPrefabNote'), cards: $('openPrefabCards'), acts: $('openPrefabActs'),
               importButton: $('openPrefabImport'), file: $('openPrefabFile'), count: $('openPrefabCount'), ok: $('openPrefabOk'),
               cancel: $('openPrefabCancel'), close: $('openPrefabClose') },
        hint: flashHint, onOpen: id => goTo({ prefab: id }), onNew: () => goTo({ prefab: 'new' }), importer: assetImport });
      mapSwitch = openSwitch($('mapForm').querySelector('.dialoghead'), 'maps', switchTo);
      prefabSwitch = openSwitch($('openPrefabForm').querySelector('.dialoghead'), 'prefabs', switchTo);
      prefabLibrary.onChange(counts);
      counts();
      prefabLibrary.refresh();
  }
  // The switch clicked: the side shown shuts (giving the focus back where the window found it) and the other shows in
  // its place, the focus on the switch's lit half.
  function switchTo(side) {
    mapBrowser?.close(); prefabWindow?.close(); assetWindow.close(false);
    if (side === 'prefabs') { prefabWindow.show(); prefabSwitch.focus(); }
    else if (side === 'assets') { assetWindow.show(); assetSwitch.focus(); }
    else { mapBrowser.show(); mapSwitch.focus(); }
  }
  /** The Open window on a side, 'maps', 'prefabs' or 'assets' (`pick`: the asset to choose there): after closing the
   *  menu and stopping a placing. The Assets side opens without a map too (the asset library needs none). */
  function showOpen(side = 'maps', pick = null) {
    if (modalOpen()) return;
    if (side === 'assets') {
      if ($('mapMenu').contains(document.activeElement)) $('mapButton').focus({ preventScroll: true });
      showPop(null);
      if (placing) stopPlacing();
      assetWindow.show(pick);
      return;
    }
    if (!mapBrowser || !prefabWindow) return;
    // (from the menu, the window gives the focus back to the menu's button as it closes, not to a button now hidden)
    if ($('mapMenu').contains(document.activeElement)) $('mapButton').focus({ preventScroll: true });
    showPop(null);
    if (placing) stopPlacing();
    if (side === 'prefabs') prefabWindow.show();
    else mapBrowser.show();
  }

  // The counts, in the menu's Open and on the window's switch: the maps the install plays, the prefabs the library holds
  // (once it has answered).
  function counts() {
    const maps = mapCatalogue?.maps.filter(m => !m.blankBase).length ?? null, prefabs = prefabLibrary?.loaded ? prefabLibrary.usable().length : null;
    const models = assetWindow.count;
    $('openMapsCount').textContent = plural(maps ?? 0, 'map');
    $('openPrefabsCount').textContent = prefabs != null ? plural(prefabs, 'prefab') : prefabLibrary?.error ? 'no library' : 'Prefabs';
    $('openAssetsCount').textContent = models != null ? plural(models, 'asset') : 'Your models';
    for (const s of [mapSwitch, prefabSwitch, assetSwitch]) s?.paint({ maps, prefabs, assets: models });
  }
  // The menu drawn as it opens (popups.js showPop): what is open, its items, the counts.
  function renderMapMenu() {
    const info = $('docInfo');
    info.replaceChildren();
    if (builderMode) {
      $('docHead').textContent = 'This prefab';
      const doc = builder.doc, saved = Boolean(doc?.revision);
      text(info, 'strong', doc?.name ?? 'New prefab');
      text(info, 'div', saved ? `Revision ${doc.revision}${dirty() ? ' · unsaved changes' : ''}` : 'Save to add this prefab to the library.');
      const exportButton = $('docPrefabExport');
      exportButton.disabled = !saved;
      exportButton.title = !saved ? 'Save the prefab first: the file is its saved revision'
        : dirty() ? `Save the prefab as a file to pass on: its revision ${doc.revision} as saved, without the changes not saved yet`
        : 'Save the prefab as JSON with references only. To include models and materials, export it from Open → Prefabs.';
    } else {
      $('docHead').textContent = 'This map';
      text(info, 'strong', mapLabel(activeMapId) || 'No map open');
    }
    // (a patch preview's map has no items of its own: its menu is Open alone)
    $('mapItems').hidden = builderMode || ![...$('mapItems').querySelectorAll('button')].some(b => !b.hidden);
    $('prefabItems').hidden = !builderMode;
    $('docNewMap').hidden = builderMode || !mapBrowser;
    $('projectClear').parentElement.hidden = builderMode || $('projectClear').hidden;
    $('openPrefabsKey').textContent = builderMode ? 'Ctrl+O' : '';
    $('openPrefabs').title = `Open a prefab in the builder: your prefabs, with their pictures${builderMode ? ' (Ctrl+O)' : ''}`;
    counts();
    prefabLibrary?.refresh();
    if (assetWindow.count == null) void assetWindow.refresh();      // (the Assets button's count, read once)
  }

  $('openMaps').onclick = () => showOpen('maps');
  $('openPrefabs').onclick = () => showOpen('prefabs');
  $('openAssets').onclick = () => showOpen('assets');
  $('docNewMap').onclick = () => { showOpen('maps'); if (mapBrowser?.open) $('mapNew').click(); };
  $('docNewPrefab').onclick = () => { showPop(null); goTo({ prefab: 'new' }); };
  $('docPrefabSave').onclick = () => { showPop(null); saveProject(); };
  $('docPrefabSaveAs').onclick = () => { showPop(null); showPrefabDialog(true); };
  $('docPrefabExport').onclick = async () => {
    showPop(null);
    const doc = builder.doc;
    if (!doc?.revision) return;
    try {
      await prefabLibrary.exportFile({ id: doc.id, name: doc.name, file: prefabLibrary.byId(doc.id)?.file });
      flashHint(`Exported ${doc.name} as JSON. To include models and materials, export from Open → Prefabs.`);
    } catch (error) { flashHint(`Not exported: ${error.message}`); }
  };
  $('prefabRecover').onclick = () => { showPop(null); recoverPrefabSources(); };

  return { assetImport, assetWindow, makeMapBrowser, mapLabel, refreshMapList, renderMapMenu, showOpen };
}
