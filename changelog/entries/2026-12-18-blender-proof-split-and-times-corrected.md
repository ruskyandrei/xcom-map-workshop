### The Blender proof's record corrected: why its model split, and its steps timed again

[EXP-146](../../research/experiments/EXP-146-a-blender-model-in-the-game.md) said its model became two meshes
because three vertices a triangle passed one mesh's 65,535. They do not (62,966 vertices in all). Read in the code
and on the model again: the part takes a cut every 2,500 triangles (`made_shell_mesh.CUT_TRIANGLES`) and
`made_shell._extent` budgets each face's corners and one more against `CUT_VERTICES` 60,000, so six cuts filled the
first mesh. The note now says so, dated. The proof's steps timed again on the asset library branch, offline: the
shape 3.2 s, the pictures 0.43 s, their mips 2.25 s as the proof encodes them and 1.08 s through main's threaded
`dxt1.encode_mips` (the same bytes), and the baked test's light stage 14.6 to 14.9 s against 18.0 s on 13 December.
Finding F-437 in the [register](../../research/findings-register.md).

- Checked by running the proof's own code on its private model (its triangle and texture counts only are written
  down) and its baked test's light stage again on its staged inputs, into a scratch folder.
- Known gaps: one PC; the light stage's 18.0 s comes from the server's log of that run, not from a record.
- Agent use: no agent behaviour changes; a record corrected.
