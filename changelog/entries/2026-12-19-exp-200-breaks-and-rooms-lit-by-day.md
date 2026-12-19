### EXP-200: a made wall's break lit as the game's, a wall's inside material, made rooms with a light inside

Stage M3a's trial (a baked URB_TruckStop_M3aTrial built by the editor's own Build: EXP-195's walls and rooms again on
the same day map, the walls' inside faces lit by the Build's new rule, grass named on one wall's `inside` zone, and a
point light in each storey of the two made rooms) played in one hidden run on the LWR v3 lab copy with saving:
[EXP-200](../../research/experiments/EXP-200-breaks-and-rooms-lit-by-day.md), findings F-836 to F-844 in the
[register](../../research/findings-register.md).

- The map loaded clean and the walls' faces draw as EXP-195's (F-836).
- A made wall's break by day: the inside faces turned to the sun draw lit and textured on all three walls (luma 36 to
  56 where EXP-195's were 22 to 27), those turned away dark (F-837); the game's own garage wall's cut faces in the sun
  read 35 to 46 in the same hue, its store wall's in shade 21 (F-838). F-831's fix is played.
- A material named on a wall's inside draws, stretched in the look's own mapping: grass reads as an olive-brown smear
  (F-839): [KNOWN-BUGS.md](../../KNOWN-BUGS.md) KB-153.
- Made rooms with a light inside draw their floors' tops lit from above, between the game's store floor and garage
  deck (F-840), and the drain pipe's sheet on a room side is seen (F-841); one blast took a whole floor, so a named
  top round a hole is still not seen (F-842). All of it survives a save and a reload (F-843).
- Updated: F-781, F-783, F-830 to F-835 (their open lines), the register's "Open now", and the made pieces' zones table
  of [asset-library-support.md](../../research/evidence/asset-library-support.md).
- [game-test skill](../../.claude/skills/game-test/SKILL.md): a look-at on a building's wall cuts that building away,
  and the post-load `key ESCAPE` opens the pause menu when the console already works (F-844).

Checked: the run's report, its shots and its log, read in the lab folder; the brightness of the inside faces and the
floors measured there by scripts kept with the run (nothing from the run committed); `run_tests.py repo`. Gaps: a
floor's named top round a hole, the roofs whole, the quick build, plain Enemy Within. No editor command or agent
behaviour changed: this records a game check and research notes only; an agent finds the results through the support
table, the register and KB-153.
