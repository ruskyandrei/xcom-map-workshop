### EXP-199: materials made from pictures, a kit of five, played by day

Stage L4a's trial (a baked URB_TruckStop_L4aTrial built by the editor's own Build, five materials made from a kit's
colour pictures and DirectX normal maps named on made walls, ground tops, a room, a model and a prefab, each beside a
twin) played in one hidden run on the LWR v3 lab copy with saving:
[EXP-199](../../research/experiments/EXP-199-materials-made-from-pictures-by-day.md), findings F-810 to F-818 in the
[register](../../research/findings-register.md).

- The map loaded clean; a wall's faces, a band fitted once, a trim, a roof's top, ground tops, a model's slot and a
  prefab's two placements drew and lit as their twins by day (F-810), kept their material round holes and after a
  reload (F-814), and gave cover as the twins (F-816).
- The dado reads as one band at the wall's foot (F-811); its 16-unit end returns sit a few units off:
  [KNOWN-BUGS.md](../../KNOWN-BUGS.md) KB-149.
- The game's colours against the kit's previews, measured: the differences are the map's warm, dimmer light, the hues
  the colour pictures' once it is taken out; the teal greys most (F-812). The dune sand's DirectX normal map is lit
  from the sun's side (F-813).
- The room's floor top was seen only cut away and dark, a closed room with no light (F-815); the game's own window glass
  from its shaded side shows a grey veil and little else (F-817, answering F-742's question).
- Updated: F-742, F-800, F-801, F-803, F-804, F-806 (their open lines), the register's "Open now", and the materials
  from pictures table of [asset-library-support.md](../../research/evidence/asset-library-support.md).
- [game-test skill](../../.claude/skills/game-test/SKILL.md): a console still off after a load is turned on by
  `key ESCAPE` and `key 0x91` again (F-818).

Checked: the run's report, its shots and its log, read in the lab folder; the colours and the normal map's light
measured there by scripts kept with the run (nothing from the run committed); `run_tests.py repo`. Gaps: the dado's
diamonds on a shaded face, the walls' relief measured, a floor's top in a lit room, footsteps on PM_Dirt, bullet
marks, the quick build, plain Enemy Within. No editor command or agent behaviour changed: this records a game check
and research notes only; an agent finds the results through the support table, the register and KB-149.
