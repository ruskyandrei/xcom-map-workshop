### The map maker's edit flow: the put a change names asks the map's own editor, a patch keeps the creation time (KB-89)

Three small fixes where the change lists, the transfers and the second worked example meet, and the skill's section on
a map the user already has written anew around them.

- **KB-89 fixed.** `mapmaker patch apply` and `mapmaker review` ended with `mapmaker put <key> --editor`, the main
  editor, for a map fetched from another address. They now name the editor the map is tied to
  ([project_edits.py](../../tools/mapmaking/project_edits.py) `editor_of`), as the other commands do. Before the fix
  the next step of a change list on a map fetched from a test address named no address. KB-89 is out of
  [KNOWN-BUGS.md](../../KNOWN-BUGS.md).
- **A focused patch keeps the day the project was made.** `mapmaker patch move`, `carry-edits` and the other focused
  commands saved the working copy without `created`, so the workspace's server dated the project's making from that
  save (a put sent the editor's own back, so the user's project was right). The save now sends it
  ([project_patch.py](../../tools/mapmaking/project_patch.py) `run_patch`), as a change list's does.
- **A preview says nothing of a side that is not saved.** A put's preview and its summary listed the server's keys of
  the candidate as `revision 3 -> None`. Only keys both sides hold are said now
  ([patch_ops.py](../../tools/mapmaking/patch_ops.py) `server_keys`). The worked example's preview
  ([depot-gate](../../tools/mapmaking/examples/depot-gate/README.md)) is as the command answers.
- **The skill** ([SKILL.md](../../tools/mapmaking/skill/SKILL.md), "Working on a map the user already has") gives the
  flow as four steps: fetch, change by a change list, review with the cover audit, put back on the user's word, with
  the carry after a save in between and the recovery of a put cut short.

Checked: [test_project_edits.py](../../tools/mapmaking/tests/test_project_edits.py) (the next step of a change list
and of a review names the address the map was fetched from),
[test_project_patch.py](../../tools/mapmaking/tests/test_project_patch.py) (a patch's save keeps `created`),
[test_example_existing_project.py](../../tools/mapmaking/tests/test_example_existing_project.py) (the example's blocks
equal the answers; the carried copy is field for field the user's save with the change, its creation time too) and
the skill text test.

Agent use: the corrected next steps are what `mapmaker patch apply` and `mapmaker review` answer; the flow is the
skill's section named above and the workspace's `examples/depot-gate`.
