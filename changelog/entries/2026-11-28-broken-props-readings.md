### What a prop's broken looks are, and what the game keeps to draw them

The readings the broken props plan (S21: a prop built already broken) needed before its Build, stage D0. No tool of
the editor changes.

- **The survey**, kept: [prop-states-survey.py](../../research/evidence/prop-states-survey.py) reads every placed
  destructible of the install's 355 packages with a level (the configured install's CookedPCConsole, or the one
  `XCOM_COOKED` names): each state's look (a mesh, a material, gone, the same), its mesh swap's settings, the mesh
  component's two mesh-swap records and their lightmaps, the swap mesh's lightmap channel, resolution and vertices
  against the whole mesh's, the pieces the maps place broken, and the script actions that set or add destruction. Its
  output for this install: [prop-states-survey-2026-11-28.json](../../research/evidence/prop-states-survey-2026-11-28.json).
- **The findings** ([register](../../research/findings-register.md)): F-260, a prop's broken looks are events on the
  actor and the maps place pieces broken by their mesh; F-261, each destructible's mesh component keeps the lighting of
  each of its swap meshes (slot 0 the damaged mesh, slot 1 the destroyed one), which the game copies into the
  component when it swaps, so a piece built broken takes that record rather than the whole mesh's lightmap, which does
  not fit a swap mesh; F-262, the game's `DisableCollision` sets the actor's collision type to none, which turns its
  `bCollideActors` off, and a save keeps a destroyed prop's script record but no collision setting.
- **What changed in the plan:** its lighting decision keeps the lightmap the game keeps, which is the swap mesh's own
  record (F-261), not the whole mesh's.
- **Checked:** the survey run over the install (2 minutes, 6 jobs); the executable's functions read with `tools/re`;
  the lab's saves read for destroyed props (one, from EXP-73).
- **Known gaps:** what the battle's tile rebuild makes of a swap mesh's collision is for the plan's game run (D5).
