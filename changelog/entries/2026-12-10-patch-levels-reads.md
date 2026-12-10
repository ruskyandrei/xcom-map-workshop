### Long War's patch levels read: an action table, a census tool, the engine's link handling, and a played experiment

Groundwork for editing the patch levels Long War streams into its maps. Nothing in the editor changes: no reader,
export, view, compiler or Build code is touched.

- **The action table.** [patch_actions.json](../../tools/viewer/patch_actions.json): the 66 Kismet classes the
  install's 90 `patch_*` levels use (the patch author's 50 sources, the game's Remove Actor and Wait For Battle
  Running, 14 engine classes), each with its role (event, flow, chooser, action, latent, condition), the members
  that matter with their defaults and enum names, what it acts on, whether what it leaves can be told without
  playing, and a key for its wording. Nothing reads it yet but the census tool.
- **The census tool.** [audit_patches.py](../../tools/upk/audit_patches.py) (research, read only): for every
  `patch_*.upk` of a folder, the level's actors by class, its events, and its script taken apart into changes (an
  action, or a loop over one, with the choosers that feed it; where it is entered and what follows it), with the
  totals; `--level` prints one level's changes, `--proposed` applies the amended rule (a change may be followed by
  a fork, like branches of a fork are one change), `--json` writes it all.
- **The engine's link handling.** [kismet-links.md](../../research/native/kismet-links.md): how the game's exe
  passes an output's impulse to the linked ops, and what a removed link, a link with no target, a disabled output
  and an input out of range do.
- **The experiment.** [exp136_project.py](../../tools/editor/examples/exp136_project.py) builds two variants of
  URB_Bar whose copies of `patch_bar` have parts moved and deleted, two rework areas changed and a script link
  re-pointed or cut, through the Build's own stream stages; it takes the install from `--game` and never from
  the settings. Played: [EXP-136](../../research/experiments/EXP-136-patch-level-edits.md).
- **Findings.** F-366 to F-372, T-55 and T-56 in the [findings register](../../research/findings-register.md).

Checked: the census tool run over an LWR install (90 levels, 80 scripts; 59 come apart by the first rule, 75 by
the amended one; `patch_bar` gives its three changes); the `repo` suite; the experiment's offline read-backs and
its hidden sessions on the LWR v3 lab copy (every check passed; the patch level's light turned out to light
nothing at either place, F-372).

Known gaps: the table and the census are not covered by a test (the reader that will use them is not built); the
natives of the volume tests (`IsOverlapping`, `Encompasses`) were not read; one patch light was looked at, the
other levels' are told from their files; the earlier experiment scripts still take the install from the
settings (T-55).
