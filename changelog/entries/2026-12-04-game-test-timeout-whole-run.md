### The game-test skill's start command gives a whole run's time

- What changed: the skill's start command now gives `--timeout 7000`, and a note says that `--timeout` counts the whole
  run, start to quit, so a full map's checks need about that much, and a longer run is better split into sessions
  ([SKILL.md](../../.claude/skills/game-test/SKILL.md)).
- Why: EXP-114's first session, started with the old 3400, ended by itself partway through its last check, and the
  check was played again in a session of 7000.
- How checked: the repo suite.
- Known gaps: none.
