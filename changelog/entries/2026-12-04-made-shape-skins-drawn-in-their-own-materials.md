### The page draws a made shape's skins in their own materials, whether or not a piece of their map is placed

The page bound each skin of a made shape to a material of the scene by the material's path. The scene only held the
materials of the pieces it had read: the open map's export, and the records of the other maps' pieces placed. A skin
of another map's look (`look.map`, as the made shells' hull sheets are) found its material only where some piece of
that map was placed. Otherwise it was drawn in the donor's fallback. Listing the map among the prefab's donors did not
help. A prefab made only of made shapes showed every skin in its donor's material in the Game look: the UFO mock B
(crescent claw) drew all seven of its shapes in the blank stage's grass, an olive smear. Placing one hidden piece of
each look's map was the workaround.

- The server reads a map's materials by their paths:
  - `POST /library/materials.json {package, names}` ([viewer.py](../../tools/viewer/viewer.py)), answered by
    [library.py](../../tools/viewer/library.py) `materials`;
  - each material is exported on first request beside the map's pieces, with its textures, under the keys a piece of
    that map gives them (`lib-<map>-<number>`, so the page keeps one of each), and kept by its path in the map's
    pieces folder (`materials-m1/`);
  - the answer says which paths the map has no material of (`missing`); one the map only imports can't be read there.
- The page reads what the skins name before it draws the shapes:
  - [made_shells.js](../../tools/viewer/web/made_shells.js) `skinsWanted` lists, a map at a time, each skin's material
    the scene has no material of. It asks the look's map, or the open map for a look that names none, and asks for
    each material once.
  - [library_templates.js](../../tools/viewer/web/library_templates.js) `loadSkinMaterials` reads them into the
    page's tables. It runs as a project or a prefab opens (with the other maps' pieces and the wall faces' looks,
    [app.js](../../tools/viewer/web/app.js)) and as a prefab is read for placing or a copy brought from another map
    or prefab ([prefab_place.js](../../tools/viewer/web/prefab_place.js) `prefabClip`).
  - The meshes then bind their skins by path as before (`skinMaterials`). A material that can't be had leaves its skin
    in the donor's material, and says so.
- The [contract](../../research/editor-contracts.md) names the route beside the made shape's mesh.
- Checked:
  - `made_shells_test.mjs`: what a made-only prefab's skins ask of which map, nothing for a material the scene has,
    and each skin bound to its own material once read;
  - `test_library.GameTests.test_a_maps_materials_by_their_paths`: the lamp post's material read from
    URB_PoliceStation under the key its piece gives it, its textures written, kept and read back without writing,
    a path the map lacks listed missing, refusals, and the route;
  - in the page on a test server (scratch cache, prefab store and logs; headless):
    - mock B opened in the prefab builder asks LSmallScout_River and LAbductor_FarmOutskirts for its six materials,
      and every skin of its seven shapes is drawn in its own material. The code before drew every one in the stage's
      grass.
    - Read into a clip on CB2_MP_Blank, as placing it does, all six materials are in the page before its shapes are
      drawn.
  - The node, editor, viewer and repo suites.
- Found making the made shells mocks (the crescent UFO plan's stage U0).
