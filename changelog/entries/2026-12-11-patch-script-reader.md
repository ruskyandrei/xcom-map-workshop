### Long War's patch levels' scripts read into the changes they make, and export 59 with what the Patches view needs

Part B of the patch levels plan: the reader of a patch level's script and the export's fields that the Patches view
(Part C) and the switches of a level, a script or a change (Parts D and E) will read. No page code yet.

- **The reader.** A new module takes a patch level's script apart into changes by the rule Part A's census proposed
  (F-366 to F-368): the walk of the level's Main_Sequence only, each output's and each link's index kept, a link
  with no LinkedOp no link; a change's `entry` a list of links and its `next` a list of ops (a fork after it), like
  branches of one fork one change, a loop's change taking the actions on its way back. An op that doesn't read, a
  second event, an op class the action table lacks, a latent op, a condition, or flow the rule can't cut (now also a
  link to no op of the sequence, or to an input its op lacks) leaves the script whole, with its reason. Each select
  says how much of what it finds the change acts on (`pick`: all, one, or one actor of the list, read at first, last,
  random or a fixed index), so the view can say "one of N" for `patch_bar`'s dumpsters
  ([patch_script.py](../../tools/viewer/patch_script.py), on the action table
  [patch_actions.json](../../tools/viewer/patch_actions.json)).
- **The census tool takes its walk and rule from the reader** in place of its own; its command line is kept and
  `--proposed` is taken and does nothing, the rule as first written being gone
  ([audit_patches.py](../../tools/upk/audit_patches.py)).
- **Export 59.** Each stream's file's `sha256`; each patch level's `script` (null for a level with none) and its
  `classParents`, the export's actor classes each class its choosers name takes, from the install's script packages'
  class tree (tools/upk/schema.py, read once an export where some level chooses by class); each rebuild volume's
  brush `box` beside its cube; and on every actor's record what a chooser takes it by: `tag` where it is not the
  class's name, and a light's, effect's, sound's, flare's or decal's `archetype` and `editorLayers`
  ([export.py](../../tools/viewer/export.py) `stream_layers`, `class_parents`, `parents_of`, `chooser_fields`,
  `layer_names`; [scene_metadata.py](../../tools/viewer/scene_metadata.py) `rebuild_spheres`). Every cached export is
  made again when its map is next opened.
- **The release ships the action table** ([make_release.py](../../tools/release/make_release.py) `EXTRAS`).
- **The contract**: section 7 says what a stream's entry holds, a new section 21 the script record, the action table,
  the rule and the fields a chooser matches by ([editor-contracts.md](../../research/editor-contracts.md));
  [ARCHITECTURE.md](../../ARCHITECTURE.md) has the reader's row.

Checked: the new viewer tests, on made-up levels (a line; `patch_bar`'s tree; a loop at a branch's end; two choosers
into one list; a fork after an action; like branches of a fork; a loop whose body runs another action before it leads
back; a change entered by the event's three outputs; a latent op; an op class the table lacks; an op that doesn't
read; two events; a link to no op or to a missing input; a link with no LinkedOp) and on the install's `patch_bar`,
`patch_farm`, `patch_truckstop_door`, `patch_clean_overseer_barrens` and `patch_hide_randomized_objects`
([test_patch_script.py](../../tools/viewer/tests/test_patch_script.py)); the export's new fields on made-up actors and
class tree and on URB_PoliceStation's streams ([test_streams.py](../../tools/viewer/tests/test_streams.py)). The
census over the LWR v3 lab copy's 93 patch files gave the same printout and, change by change, the same records
(entry and next in their new form) as its own walk did with `--proposed`; Long War's 90 give 80 scripts, 75 taken
apart into 227 changes (189 ending their branch, 38 with a next) and 5 whole (latent 4, events 1), as in Part A (the
other three files are a Build's copies of `patch_bar` in that copy). URB_Bar and URB_Trainyard exported into a
scratch cache: URB_Bar's scene.json grew from 5,194,818 to 5,222,038 bytes (27 KB, 0.5%: 9 KB of tags, 12 KB of its
two levels' scripts), every record of export 58 the same but for the fields added; `tag` on every piece would have
been 27 KB where the pieces' tags that are not their class's name take 9 KB. The actors' Layer names of the lab
copy's 209 maps are all given back whole by joining `editorLayers` with commas. The viewer, upk and repo suites
pass, and the release's tests of what ships.

Gaps: the page reads none of it yet (Part C). An export is kept by its map's digest alone, so a patch file changed
under the same map still leaves its old script in the export; `sha256` lets the Build say so (Part D), and making the
export again on a mismatch is not built. A patch level's own volumes and sight points (`patch_hide_randomized_objects`'
26 and 26) are in no exported list, so its by-class choosers take nothing on the page; its script is whole anyway.
An added EXALT kind's donor level's records (`donors`) carry no new field. A class the seven script packages the
schema reads don't declare is only itself.
