### EXP-196: cut-outs, glass, backs, recipes and a material from pictures, played in the game

One hidden run, with saving, of the asset library's stage L1d trial on the LWR v3 lab copy: a baked
URB_CommercialStreet with 29 cases of a model's slots on more bases and a material made from two pictures on made
walls, floors and ground. Recorded in
[EXP-196](../../research/experiments/EXP-196-cut-outs-glass-and-recipes-in-the-game.md).

- Drawn as meant: the recipe's instance as the copy (glow 1 and 3), the copy also right on a map other than URB_Bar;
  cut-outs on `PROP_DifOpc_Nrm` and on `PROP_Objects` by its packed mask, near and far; two slots on two bases on one
  model; backs; `PROP_DifEms_Nrm`'s glow; the material from pictures on `PROP_Objects` and `BLDG_Enterable`, broken
  walls going to the donor's destroyed materials; all of it after a save and a load; no default material in any
  picture or log line. Memory: the models' textures and meshes within 1.5 % of the manifest's weight.
- Not settled: glass is see-through and tinted from its lit side but draws almost nothing from its shaded side.
- Failed: a model on its own second unwrap shows dark smudges at its edges in the baked light (KB-139).
- No base is switched on by this entry (`material_bases.OFFERED` unchanged); KB-108 is unchanged.
- [Findings](../../research/findings-register.md) F-740 to F-749 new; F-692 and F-697 to F-701 updated with what the
  run showed. [Known bugs](../../KNOWN-BUGS.md) KB-139. The [game-test skill](../../.claude/skills/game-test/SKILL.md)
  gains two traps of `aim` (a look-at left up; a near target's close camera).

How a user or an agent finds it: the experiment note and F-740 to F-749 in the findings register; KB-139 in the known
bugs; the game-test skill's notes on `aim`. No editor command, help or shipped skill text changes: this records a game
run.

Checked: the run's log and pictures (kept in the lab folder, none in the repository); `run_tests.py repo`.
