### Run unattended Workshop battles from Codex

[Repository guidance](../../AGENTS.md) now directs battle checks to the shared
[game-test skill](../../tools/skills/game-test/SKILL.md). Its [setup guide](../../tools/skills/game-test/SETUP.md)
covers background sessions, continuing with the same runner and checking restoration.
Codex uses one Sol 6.2 runner at high effort. Claude Code retains its own runner.
A local skill can point to this checkout so the procedure has one maintained source.

Both skill entries passed validation. All three launch examples parsed with the real driver
and a mocked game, and 34 hidden-game tests passed. An independent runner deployed and
walked soldiers on the marked LWR 3 copy, saved private evidence and restored the test files
while a different copy remained open. No LWR 2 run was needed. This is a developer procedure.
The installed mapmaker gains no commands or permission to launch a game.
