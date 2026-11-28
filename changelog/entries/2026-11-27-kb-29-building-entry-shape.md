### KB-29: a Build stops when an edited map building has no floor entry of the shape a piece needs

Two build reports on Act1_IntroLevel (0.7.2) stopped in `native_copy.py` with `no floor entry of the right shape to
list <n> with`. The cause is registered, not fixed: to list a piece by the rule in an edited map building, the Build
copies a floor entry of the map's, from a template building that passes over every building saving mesh groups, and
failing that only from the edited building's own entries. On Act1_IntroLevel neither has one, and a civilian body
stands in the small building the projects moved. The finding counts the maps that can stop the same way (22 of the
install's 95 with buildings) and names what a fix needs.

- Where: [KNOWN-BUGS.md](../../KNOWN-BUGS.md) (KB-29 added) and
  [findings-register.md](../../research/findings-register.md) (F-234).
- Checked: both reported projects built again on main with `build.py --quick` stop the same way; the map step run
  again with `rule_entry` logged named the piece and the building; both projects build with the pieces moved out of
  the building's floor boxes (the editor's Build, no bake); every installed map's buildings surveyed for the template
  and the entry shapes.
- Known gaps: no fix; the walls made from numbers that go through the same fallback (`list_made_walls`) are read from
  the code, not run.
