### The export carries a prop's damaged and destroyed looks (export 52)

The broken props plan's stage D1 (S21: a prop built already broken): what each destructible prop looks like damaged
and destroyed is in the map's export, so the editor can offer, draw and build it.

- **The reader**, new: [prop_looks.py](../../tools/viewer/prop_looks.py) `states` reads a prop's `DamagedEvents` and
  `DestroyedEvents` from the actor itself (its archetype's where it saves none) and gives each state's look (a mesh,
  a material, gone, or no change), its swap mesh (the one the component's mesh-swap record names, else the cue's
  first), whether the swap turns collision off, keeps the component's materials and has its own light, and whether
  the state blasts, burns or fires a remote event. `swap_records` reads the component's two mesh-swap records
  (findings register F-261) and `patch_archetypes` the archetypes a Long War patch level adds destruction events to.
  Doors and collectibles are left out (the plan's decision 8). One reader for the export and, from D3, the Build.
- **The export** ([export.py](../../tools/viewer/export.py), version 52): a prop's `destruction` gains `states`, each
  with its look, its mesh's key and path, its materials (the component's overrides where the swap keeps them), its
  collision and its blast, burn and remote events; the swap meshes are written with the map's others
  (`Exporter.static_mesh`). Each Long War patch level's record gains `destructionArchetypes`. An export older than 52
  is prepared again when the map opens, as for other export steps. The contract:
  [editor-contracts.md](../../research/editor-contracts.md), section 16; the module's row in
  [ARCHITECTURE.md](../../ARCHITECTURE.md).
- **The library of other maps' pieces** carries them too ([library.py](../../tools/viewer/library.py)
  `PIECE_VERSION` 14), so a car brought from another map knows its wreck.
- **Checked:** `viewer`: [test_destruction.py](../../tools/viewer/tests/test_destruction.py) (the look rules on a
  made-up package: an archetype's lists, a hide winning over a swap, a disabled swap, a cue with no mesh, a material
  swap, doors left out; on the install, URB_Bar's window, sedan, moving van's cab, delivery van's wall and trash can,
  the window's swap record, DLC2_1_Portent's skylight corner, the export's record of the window with its broken glass
  written, and patch_farm's pickup trucks), [test_library.py](../../tools/viewer/tests/test_library.py) (a car's
  wreck in its library record), [test_piece_version.py](../../tools/viewer/tests/test_piece_version.py) (the
  fingerprints written again for version 14).
- **Known gaps:** a swap mesh in another package than the map (none on the install's maps) has no drawn mesh in the
  export; the Build still writes it.
