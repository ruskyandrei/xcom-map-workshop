### The Patches view switches a Long War patch level's script, and each change of it, off for a map

Part E of the patch levels plan. In the Patches view (Shift+P) the picked Long War level's script and each change it
makes can be switched off for this map, each switch one undo step; the Build cuts what is off out of the variant's
own copy of the level (`<level>_<variant>.upk`), so the game's file and the other maps that stream it are never
changed.

- **Each change's tick** in its row, **the script's tick** on the head of its changes ("What its script does"; a dash
  while some of its changes are off), **On and Off** in the picked change's panel, and **Delete** on a picked change
  switch it off or on ("Long War change off", "Long War script off" and their "on"); Ctrl+Z brings it back. A script
  read as one (its why in the list) has the one tick (rule 4).
- **A change off** is dimmed in the list, outlines nothing and draws no ghost (what it would take stands in its own
  look), and its panel says in one sentence what the game then does ("Off: the metal fence pieces block sight as
  Firaxis built them."); the level's line counts what runs ("25 parts · 2 of 3 changes", "script off").
- **A change that goes with a part or area the project deletes** (rules 1 and 2) shows off, its tick dimmed with the
  reason and Reset on the part bringing both back. Under a level off, or a map whose pieces or patch levels part are
  cleared, every tick is dimmed with that reason; the view's hint for a cleared map gives Clear map's reason.
- **The compiler** ([patch_edits.py](../../tools/editor/patch_edits.py) `script_mark`, `fold`) writes the native edit's
  `streamScripts` from the project's `script` and `skip` and rules 1 and 2: a script off as its events, a change cut
  as its ways in and out from the export, two cut changes in a row folded into one edit. Notes `patch-script-off`,
  `patch-change-off`, `patch-whole` (a skip on a script read as one, left out) and `patch-unknown` (a change or script
  the export lacks); a loop of folded changes is an error (`patch-script`).
- **The copy tool** cuts them ([kismet_skip.py](../../tools/bake/kismet_skip.py), run by
  [stream_copy.py](../../tools/bake/stream_copy.py) `--script`, one copy with the level's moves, hides and areas): each
  link into a change led to where it leads out (written None where it ends its branch, pointed on in place, a link more
  on the output for each other next of a fork), a script off as its events switched off, never an op `bDisabled`, then
  read back (what the events reach, every other op and property as it was). The Build hands the lane on
  ([build.py](../../tools/editor/build.py)); its stage and the manifest's `streamCopies` row say `script: "off"` or the
  ids `skipped`. Part D's gap, the steps of a change that goes with a deleted part left in the copy, is closed: they
  are cut out.
- **Readers take a None link as no link:** [kismet_links.py](../../tools/upk/kismet_links.py) (as
  `kismet_talk.read_level` and `patch_script` already did).
- **The census** ([audit_patches.py](../../tools/upk/audit_patches.py) `--cut <scratch>`) cuts every change of an
  install's patch levels that comes apart alone and switches every script off, each copy read back: on the LWR v3 lab
  copy's 90 levels, 80 scripts off and 206 changes cut (169 ending their branch, 21 with one next, 16 before a fork),
  every one read back (F-374).
- **The piece panel's Long War patch section** is shorter: what the part is and adds, its edit's line and its script's
  sentence; that it is edited in this map's copy, never the game's file, is the section's how-to note behind its info
  button.

Where: the page in [patches_wiring.js](../../tools/viewer/web/patches_wiring.js) (`switchOf`, `switchChange`,
`deleteChange`, `changeTick`, `levelLine`, `switchPanel`, the hint) and
[patch_rules.js](../../tools/viewer/web/patch_rules.js) (`changeSwitch`, `switchedPatches`, `offWords`, `OFF_WORDS`,
`needWords`), the edit count in [document_state.js](../../tools/viewer/web/document_state.js),
[index.html](../../tools/viewer/web/index.html) (`patchSwitchRow`, `patchBoxHow`) and
[style.css](../../tools/viewer/web/style.css); the compiler's family
[patch_edits.py](../../tools/editor/patch_edits.py); the copy tool [kismet_skip.py](../../tools/bake/kismet_skip.py)
and [stream_copy.py](../../tools/bake/stream_copy.py); the Build's lane in [build.py](../../tools/editor/build.py);
[kismet_links.py](../../tools/upk/kismet_links.py) and [audit_patches.py](../../tools/upk/audit_patches.py). The
contract's sections 4, 21 and 22 ([editor-contracts.md](../../research/editor-contracts.md)),
[ARCHITECTURE.md](../../ARCHITECTURE.md)'s rows (a new one for kismet_skip.py), the findings register's F-374
([findings-register.md](../../research/findings-register.md)).

Also: [test_editor_log.py](../../tools/viewer/tests/test_editor_log.py)'s `test_a_failing_route_writes_its_traceback`
now waits (up to 5 s) for the server's request line, which its thread writes after the answer has gone, instead of
reading the log at once; it failed now and then for that.

Checked by [test_kismet_skip.py](../../tools/bake/tests/test_kismet_skip.py) on made-up levels (a change in the middle,
at the end, the first after the event, two in a row folded, a fork, a whole script off with two events, the refusals)
and on copies of the LWR v3 lab copy's `patch_bar` (the fences off; the dumpster blocks off, leading on to the fences) and
`patch_trainyard` (a fork with three next), [test_stream_copy.py](../../tools/bake/tests/test_stream_copy.py) (the
cut in one copy with the helpers hidden and an area placed),
[test_compiler_patches.py](../../tools/editor/tests/test_compiler_patches.py) (the script off, a change off, two in a
row folded, chains, forks and branches folded, the notes), [test_build.py](../../tools/editor/tests/test_build.py) (a
quick Build with a change off alone ships the level's copy cut, the helper hidden beside it, read back; the script
off), [patch_rules_test.mjs](../../tools/viewer/tests/patch_rules_test.mjs) (the off sentences for every words key,
the switches and their reasons, the project's patches), the census above, the browser check `patches` grown
([browser_patches.py](../../tools/viewer/tests/browser_patches.py): a change off by its tick, picked, On, Delete and
Ctrl+Z; a deleted block's change off with its reason; the whole script off; the ticks under a level off and a cleared
map; a script read as one off; saved and reopened, the same state), the browser checks `diagonal`, `step-views`,
`same-controls` and `exalt`, and the node, viewer, editor, bake, upk and repo suites.

Known gaps:

- The helpers the compiler takes out by itself (a hidden ladder beside a moved map ladder, a cover block whose map
  pieces are gone) do not take the changes that name them off with them, as a deleted part does: such a change stays
  in the copy, finds nothing and the game logs a script warning as the level loads.
- A fork's other next ops are added after the output's own links, so they may run in another order than the source's
  within the frame; the census found no change whose choosers stand in another's run, and whether the order matters
  in the game is Part F's to see.
- An export older than the install's level is still not found out as the page opens: the Build warns when the file it
  copies is not the one the export read.
- The build outputs' record ([build_outputs.py](../../tools/editor/tests/build_outputs.py)) has no input that makes
  `streamScripts`, as for Part D's lanes.
- No game run in this part: a level with its script off, a change before a fork cut, and a deleted block's change
  cut are Part F's to play.
