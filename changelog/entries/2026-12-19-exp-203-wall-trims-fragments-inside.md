### EXP-203: a made wall's trims, fragments and inside, and a band's end returns, by day

Stage M3b's trial (one baked URB_TruckStop_EWI map by day, built by the editor's Build: made crown walls whose faces
take another look's trims or none, a mirrored one, a doorway and a window, trims in another material, a checker band
fitted once with free ends, the Fragments presets, the inside zone in a material from pictures and in grass, a mitred
corner, each beside a twin) played in one hidden run on the LWR v3 lab copy with saving:
[EXP-203](../../research/experiments/EXP-203-wall-trims-fragments-and-inside-by-day.md), findings F-852 to F-862 in
the [register](../../research/findings-register.md).

- Per-face trims draw on the named face only, in the other look's trim material, cut cleanly at a window, mirrored onto
  the other face by Mirror and mitred at a corner (F-853, F-858); Trims None draws a flat face to the cap with the
  look's cover and a walkable doorway (F-852); trims in another material draw as named (F-854).
- The Fragments presets break into smaller and larger pieces than the look's, and the game holds the Build's counts,
  24, 50 and 10 (F-856).
- A material on a wall's inside in its own mapping reads as itself, the checker's squares even with its arrows and
  grass a mottle (F-857): KB-153's fix seen in the game. A fitted band's end returns carry the picture on round the
  corner at the face's heights (F-855): KB-149's fix seen.
- A made wall breaks with no loose brick chunks or piles, and the game makes none at run time (F-859, answering
  F-851): [KNOWN-BUGS.md](../../KNOWN-BUGS.md) KB-154 added.
- Everything as before after a quicksave and load (F-860).
- Updated: F-803, F-811, F-839, F-843, F-851 and the register's "Open now".
- [game-test skill](../../.claude/skills/game-test/SKILL.md): slowed time slows a look-at's glide and only `aim`'s own
  frame is still; reading a wall's fragments by `obj dump` and its chunks by `getall XComFracDecoComponent`; a made
  wall beside a look-at on its line can be left undrawn; the steep camera at yaw 115 (F-818, F-859, F-861, F-862).

Checked: the run's report, shots and logs, read in the lab folder (nothing from the run committed);
`run_tests.py repo`. Gaps: an upright jamb of a named inside close up, a made wall's own break in a slowed picture,
the skirtings of the cream crown and of the corner, why a made wall was left undrawn beside a look-at (F-861), the
quick build, plain Enemy Within. No editor command or agent behaviour changed: this records a game check and research
notes; an agent finds the results through the register, the known bug list and the skill's new lines.
