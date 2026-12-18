### One rule for where a game material named by its path comes from

The asset library plan's 11.2, the first half of stage M2: [material_source.py](../../tools/bake/material_source.py)
says, for a list of material paths and the map being built, where each comes from, and brings them.

- **The rule:** the destination's own (an export, an always-loaded import, or what an earlier bring of the Build
  brought), then an always-loaded package's export (imported), then the holder whose copy adds the fewest bytes to the
  destination, then the fewest objects, then a stable order (game maps first, the bytes and objects a copy brings into
  an empty map, the name); a pinned map where a look names one. Before a holder counts as the same material it is
  compared with the index's entry: parent, static switches as drawn, bound textures with their formats and sizes, each
  chain instance's values, physical material. The index's other versions and any opened holder that differs are
  rejected with what differs; a destination's other version is drawn and named.
- **Bringing:** each map's paths in one closure, each dependency once; the map and its SHA-256 recorded with the
  source, and a map whose file changed since refused (`source-changed`; `changed` lists them to choose again).
- **No index:** `lookup` reads the holders cold and says so, naming Cache everything and `mapmaker looks material
  --scan`; a stale index is named too.
- `wall_faces.stage` now finds and brings a face look's and a made shape's skin's materials through the module's
  `find`, `missing` and `bring_roots`: the same calls as before (the finder moved in the previous commit), so the same
  bytes. The resolver's `choose` and `bring` are not called by the Build yet: the second half of M2 does that.
- The made-up map with a material (`material_map`, `material_schema`) moved from the viewer suite's fixtures to the
  shared ones ([shared_fixtures.py](../../tools/tests/shared_fixtures.py)), unchanged, with one option added: `desc`,
  the same material in a heavier map. The viewer suite names it from there.
- [ARCHITECTURE.md](../../ARCHITECTURE.md) has its row; [the contracts](../../research/editor-contracts.md) section 25
  a subsection.

Checked: [test_material_source.py](../../tools/bake/tests/test_material_source.py) (15 tests on made-up maps: each
preference, the index's other version, a holder found another version when opened, every holder another version, the
comparison's fields, the tie-break in either order, a changed install, a cache with no index, bringing once, the startup
import, `missing`); `run_tests.py bake -k test_material_source -k test_wall_faces -k test_shell_build`, `viewer -k
material`; the move with `tools/repo/moved_code.py`; and a native edit of three made walls with face looks of
EWI_MeldTutorial and URB_Bar and a made shape with a skin of LSmallScout_River staged on URB_Bar by the tools of the
commit before and of this one: the staged map (17,917,133 bytes), the edit and the report the same, byte for byte.

Known gaps: `choose` weighs at most four holders' closures against the destination; a holder of the same weight as
one already weighed is not opened.

Agent use: nothing an agent calls changes yet. The second half of stage M2 gives the Build and `mapmaker` the
material by name, through this rule.
