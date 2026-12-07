### The game-test skill: a burst's cursor and aim's reach

- [The game-test skill](../../.claude/skills/game-test/SKILL.md), under "A blast with no soldier", says two things
  four hidden runs met: the cursor moves with the camera, so a burst sent after a camera change goes off elsewhere
  (the burst and the look-at go in one console line inside `aim`'s steps); and `aim` refuses a tile more than about
  20 tiles from the active soldier (teleport him partway first).
- Checked: by the runs that met them (two bursts that went off away from their targets, and one aim refused at about
  25 tiles); the `repo` suite.
