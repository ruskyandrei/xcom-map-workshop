### The game material a model's material is copied from, found on an install

The asset library plan's first gate, on its branch: [material_control.py](../../tools/bake/material_control.py)
finds, on a game install, the instance the Build copies for a model's material (URB_Bar's
`ArcadeMachine.Materials.ArcadeMachine`, as EXP-146 played it), its parent `PROP_Objects`, its three textures and
their texture cache, its EmsValue, its physical material in a package the game always loads and, asked to, its
compiled shaders in the install's shader cache. The map is found as the editor finds a donor (`library_donors`). A
missing or changed part raises `Missing`, with a code (`map-missing`, `base-changed`, `texture-missing`,
`startup-missing`, `shaders-missing` and the rest) and what to do about it. Nothing calls it yet: the model's Build
(L1b) is to, until a material index replaces it.

- Checked by [test_material_control.py](../../tools/bake/tests/test_material_control.py): a made-up install whose
  URB_Bar holds the instance, its parent and textures, each part taken away in turn, and the configured install with
  its shaders. Run on the four game copies of one computer (all Long War Rebalance, the same packages and shader
  cache): found on each. Finding F-436 in the [register](../../research/findings-register.md).
- [ARCHITECTURE.md](../../ARCHITECTURE.md) has its row.
- Known gaps: plain Enemy Within was not read (no such install was there); its `XComGame.upk` is to be checked for
  the physical material.
- Agent use: no agent behaviour changes. The module is a step of the Build the model work will add; an agent in a
  checkout can run `python -B tools/bake/material_control.py --shaders` (JSON out), and the installed editor will
  reach it through the model's Build and its report.
