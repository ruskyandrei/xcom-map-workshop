### Placed models hide with their building's floor

Fixes KB-170. A placed model is listed with the building floors it stands in as a made shape of the structure role
is: by its own box and its asset's collision, never its donor's box, collision or saved listing
([F-940](../../research/findings-register.md)).

- **The Build.** [native_copy.py](../../tools/bake/native_copy.py) `list_made_walls` lists models in the map's
  buildings the project leaves as they are. `models` gives a model's candidate in a building made from nothing or
  edited in place, and its forced listing, the model's own box and collision, `made` and its retyped class.
  [buildings.py](../../tools/bake/buildings.py) `edit` carries no saved listing to a `made` candidate, and
  `listed_class` holds a candidate to the listed classes by its own class.
- **The compiler.** [compiler.py](../../tools/editor/compiler.py) `model_floors` carries `hidesWithFloor` to every
  copy of a model, a cut one's too, and checks the request once for all its meshes. It warns `building-floor` only of a
  model that collides with nothing, stands in a floor of the map and is not asked to hide. It no longer says that a
  model has no floor component.
- **Agents.** A generator asks with `d.model(..., hides=True)` ([map_doc.py](../../tools/mapmaking/map_doc.py)), as
  `p.model` already did. The [models reference](../../tools/mapmaking/skill/references/models.md) says how a model
  hides and that `mapmaker check build <key> --only floors` reads the built lists.
  [The contracts](../../research/editor-contracts.md) (26.1, 26.1a) say the same.

Checked by [test_model_floors.py](../../tools/bake/tests/test_model_floors.py) on the install's URB_Bar, read back
with `buildings.survey`. Before the fix, 5 of its 5 tests failed: the omitted model, the donor's box and collision in a
new shed and an edited building, the donor's floor 2 for a model on floor 1, and a model outside a building hiding with
it. The compiler's [InTheCutaway](../../tools/editor/tests/test_compiler_model.py) tests failed 3 of 3: the request
reaching the copy and the native edit, a cut model's every mesh, and the notes. The generator's request is held by
[test_model_cutaway.py](../../tools/mapmaking/tests/test_model_cutaway.py). A project without models builds the same:
two builds of URB_Bar with made shapes, a building made, two edited and listed copies were byte for byte the same at
the base and the fix. `compile_record.py` found every one of the editor suite's 2,150 recordable compiles unchanged.

Found and left: made shapes keep the donor's saved listing in an edited building and the donor's box when asked to hide
(KB-201), and the page's preview of a model in an edited building follows its hint's saved listing (KB-202). The
game's cutaway of a model was not looked at.
