### Audit A5: what a fracturing piece draws once broken, and what a made piece keeps of it

The asset library plan's audit A5, before stage M2 gives made pieces any game material by name. A research tool reads
every Firaxis map of the install for the fracturing components' `DestroyedMaterials`, and the game's executable was
read for who uses the list.

- [audit_destroyed.py](../../tools/upk/audit_destroyed.py) (not shipped): which exports save the list, the components'
  flags and their class defaults, each slot's destroyed material against its intact one (a `_Destroyed` twin, the
  same object, another, none), the list's length against the mesh's elements.
- [The evidence](../../research/evidence/asset-library-a5-destroyed-materials-2026-12-18.md) and
  [its numbers](../../research/evidence/asset-library-a5-destroyed-materials-2026-12-18.json); findings F-590 to F-593
  in [the register](../../research/findings-register.md). The rule: at a piece's first break `GetMaterial` swaps every
  slot to its list's entry where `bUsesDestroyedMaterials` is on and the entry is set, else keeps the intact material.
  The editor makes the list (`<material>_Destroyed`, `Damaged` on); the battle never does.
- A made piece keeps its donor's list, so a slot given a material by name must have its entry written too (the
  material's own twin, else empty), or a grenade shows the donor's look on it (F-592). The rule is for stage M2's
  Build; nothing the Build writes changes here.
- [The support table](../../research/evidence/asset-library-support.md) has a section "Materials on made pieces".

Checked: the tool run over the install (152 maps, 10 s); `run_tests.py repo`.

Known gaps: plain Enemy Within was not read (no install on this computer); whether the game's painted vertex colours
confine a twin's damage to the break was not read.

Agent use: none changes. The tool is a research tool; what an agent will use is the Build's rule in stage M2.
