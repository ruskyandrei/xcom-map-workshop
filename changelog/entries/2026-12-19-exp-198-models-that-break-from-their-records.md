### EXP-198: models that break from their records, played by day

Stage B1's trial (two baked URB_CommercialStreet maps by day, built by the Build from a scratch library's records:
wrecks moved, turned, sized and mirrored, hit points, groups, cut models, every effect preset, three blast sizes and
burning first) played in three hidden runs on the LWR v3 lab copy with saving:
[EXP-198](../../research/experiments/EXP-198-models-that-break-from-their-records.md), findings F-720 to F-728 in the
[register](../../research/findings-register.md), one known bug in [KNOWN-BUGS.md](../../KNOWN-BUGS.md) (KB-136).

- The models break as recorded: gone, the wreck at its offset, turn and size, mirrored, groups, two- and three-mesh
  models, indestructible, and a save keeps it all (F-720). The wreck's tiles are its forecast, its top a floor, and a
  whole breaking model's top is a floor too (F-721, F-722). A wreck lit by one texel reads as an unlit one: 'none'
  stays the default (F-723).
- Effects: every action runs; dust, metal, splinters and glass show their pieces in the blast's frame (dust without its
  cloud); rubble, metal and both of the sparks' sounds are heard; the wood and glass waves were not caught; the sparks
  were not seen (F-724). The fire burns on across turns and a load, one fire (F-725).
- Blasts: the car and the large one are what they say; the small one is seen and heard but reaches nothing beyond a
  model of this size (F-726). Burning first works in play; after a load the broken model burns again (F-727, KB-136).
- Updated: F-625 (the cut model's second mesh, still not read before the break), the register's "Open now".
- [game-test skill](../../.claude/skills/game-test/SKILL.md): the early frame is the only one, framing a case from aim's
  corner camera, asking the game which break actions ran, keeping the last pod away from cars (F-728).

Checked: the runs' reports, shots and logs, read in the lab folder (nothing from the runs committed);
`run_tests.py repo`. Gaps: the sparks' look, the wood and glass waves, the small blast's reach, a second mesh's
collision, whether the game's own cars relight after a load, the quick build, plain Enemy Within. No editor command or
agent behaviour changed: this records a game check and research notes; an agent finds the results through the
register and the known bug list, and the skill's new lines.
