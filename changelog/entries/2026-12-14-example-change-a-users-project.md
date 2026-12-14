### Map maker: a second worked example, a change to a project the user already has

- [examples/depot-gate](../../tools/mapmaking/examples/depot-gate/README.md): a project the user made and saved in
  their editor (never generated in the workspace), holding edits of their own (a crate moved off the grid with Snap
  off, a Terror mission added, the map picture set), and a request in the plan's spirit: the middle of a fence made a
  gate, a lamp each side, the user's crate, missions and picture left as they are, the changes shown first. The
  walk-through gives every command in order with what it answers: `projects` and `fetch <id>` by id, `inspect` for the
  targets, the change list itself ([changes.json](../../tools/mapmaking/examples/depot-gate/changes.json): a replace,
  the cover block paired with the gate and the section beside it, two recipe lights), `patch apply`, `review`, the
  whole `mapmaker diff` and the put's preview as the commands print them; then a save of the user's during the review
  that stops the put (nothing written), `fetch --from-key`, `patch carry-edits` and the preview again; then a put
  whose answer is lost (its outcome unknown) settled by `recover` without a second write; the report and the short list
  for the game. Listed in [EXAMPLES.txt](../../tools/mapmaking/examples/EXAMPLES.txt) with a word on each example, so
  `mapmaker init` copies it into a workspace's `examples` folder and the release ships it.
- [SKILL.md](../../tools/mapmaking/skill/SKILL.md) (its part on a map the user already has) and
  [editing-a-project.md](../../tools/mapmaking/skill/references/editing-a-project.md) point to it. editing-a-project.md's
  return step no longer says to fetch a fetched map by a project and `--key`, nor to write the list again "against the
  new copy" (a fetch after a change here keeps the changed copy): it says to fetch by the key, carry the user's edits
  with `patch carry-edits`, and review and preview again, as the commands' own next steps do.
- [test_skill_texts.py](../../tools/mapmaking/tests/test_skill_texts.py): a change list an example ships as a JSON file
  (its `format` mapmaker-changes) is held to `mapmaker patch apply`'s own parser, as a marked sample in a text is.

Checked: [test_example_existing_project.py](../../tools/mapmaking/tests/test_example_existing_project.py) runs the
example as its README writes it, through `mapmaker.main` in a fresh workspace: each `mapmaker` line taken from the
README (in the README's order, placeholders filled, every editor named by its address), the example's own
changes.json with the project's id and the copy's hash filled in, against two stand-in editors (a real editor server
standing for the user's, on this suite's test ports, behind a proxy that loses the put's answer and the read after it,
and a stand-in for the workspace's server with its piece library). It asserts the fetch's baseline and picture; the
inspect lines the README shows; the working copy after the list, field by field; review with no new error; the diff and
the put preview equal to the README's blocks (the address, the map, times and a picture's short hash said as
placeholders); the put stopped by the user's save with every file of the editor's store as it was; the fetch that
keeps the changed copy, the carry of the user's move, the same changes against revision 4; the lost put's unknown
outcome, a second put refused as pending, recover's preview and its apply with exactly one write reaching the editor
in all; and the editor's final save field by field: the user's revision 4 (both crates where they put them, both
missions, the picture by its bytes and every picture file of the store unchanged) plus the asked changes and nothing
else. A second test holds the README's shown list to changes.json and the examples list. The `mapmaking` and `repo`
suites pass.

Agent use: a workspace's `examples/depot-gate` (made by `mapmaker init`, updated by `mapmaker skill update`), named
by the skill where it speaks of a map the user already has and by editing-a-project.md; every line in it is held to the
parser by the skill-text test and run by the test above.

Known gaps: the example's project stands on a made-up map in the test, so its review compiles an export the compiler
only notes as old on both sides, and the pictures, builds and checks of its review step are not run (they need the game
and a browser; the real compile of a fence replaced by a gate is test_project_edit_missions.py's RealGame, with
`XCOM_INSTALL_TESTS`). Not seen in the game. Found on the way and left, as
[KNOWN-BUGS.md](../../KNOWN-BUGS.md) KB-89: `patch apply`'s and `review`'s next steps name the put's editor as
`--editor` alone, the main editor, even for a map tied to another address; the example names the editor's address in
every line.
