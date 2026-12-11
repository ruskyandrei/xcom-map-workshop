### The patch levels plan's closing game run (EXP-137): the editor's own Build of a patch level's edits played

What the Patches view's edits make in the game, on builds the editor made itself, written up.

- **The run's script:** [exp137_project.py](../../tools/editor/examples/exp137_project.py) saves three projects that
  hold only what the editor saves (a change switched off, a part deleted that a change names, an area sized, a
  script off; a change before a fork off, a level off; a cover block deleted), compiles them, makes quick Builds
  from the install named on its command line and reads each back.
- **The note:** [EXP-137](../../research/experiments/EXP-137-patch-levels-editor-builds.md): played on the LWR v3
  lab copy in hidden sessions, each check with what was read.
- **The findings** ([the register](../../research/findings-register.md)): F-375 (the Build's script edits play as
  the editor says; F-374, read offline before, is marked played), F-376 (a change cut with one part it names no
  longer runs for the parts kept: the other dumpster's block stays when its dumpster is destroyed), F-377 (a low
  cover block adds its cover at its base storey; the view's count and the Build's start tiles round the flipped
  sedan), F-378 (what `patch_hide_randomized_objects` does, and a map without it), T-57 (URB_PoliceStation's
  abduction record does not end its intro under a hidden run), a line more in T-56.
- **The known bug register:** [KB-71](../../KNOWN-BUGS.md) added: the built map's tiles round a deleted patch block
  over the police station's flipped sedan have no cover until the battle works them out.

**Checked:** the game agent's reports against the game's logs (the streams, the fences' and posts' sight flags, the
ladders' scales, the area's place and scale, the cover flags read, the volumes' and points' places, the control's);
the `repo` suite.

**Known gaps:** rule 1 stays as built (F-376 says what it costs and what was not built); the Build's start tiles
there are not fixed (KB-71); T-57's cause is not traced.
