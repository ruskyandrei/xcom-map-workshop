### Work passed whole between two clean libraries, through the page's routes and through mapmaker

Two new test files hold what passing assets on must keep, from one library to an empty second one, each side a clean
scratch library: [test_exchange_two_libraries.py](../../tools/viewer/tests/test_exchange_two_libraries.py) on two real
servers, through the page's own routes (export, upload, check, import, the look, model, material and tiles reads), and
[test_exchange_two_workspaces.py](../../tools/mapmaking/tests/test_exchange_two_workspaces.py) through `mapmaker asset
export|import|show|check` and `prefab export --with-assets` between two workspaces.

Each passes a model alone, a model and its wreck imported as a pair, a material made from pictures alone, a saved
look with the material it names, and a prefab holding a placed model whose slot is bound to a library material and a
made wall whose face names the same material and whose trims are another look's side. In the second library each is
read back, placed or given, and compiled and built (the compile and the Build's generators:
`shared_fixtures.built_offline`) to the same meshes, mips and slot bindings as in the first; the prefab's references
point at the second library's own revisions, the material once for the slot and the face.

Then the conflicts, none leaving anything partial: the same id holding other content refused unanswered (the upload
kept for the window's choice), cancelled (the upload let go, a later import of it answered 404), kept both and
replaced; a bundle whose path leaves it, and one cut short, refused whole with the upload let go; an import of a
prefab with two models and their material stopped at each step of its swap, settled whole when the library is opened
again, then taken again through the routes to the same contents as a library never stopped; and a material replaced by
a bundle's import while a build of a project whose model's slot is bound to it waits in the build queue: replaced
before the build's turn, its capture takes the new revision whole; replaced after its capture, the build keeps the
revision it captured, every file checked, and is stale after, naming the material.

Checked with the viewer suite's `-k TwoLibraries` and `-k QueuedBuild` and the mapmaking suite's `-k TwoWorkspaces`.
No defect was found and nothing an agent does changes: the tests run the commands an agent runs.
