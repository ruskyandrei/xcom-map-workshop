### The map-making skill requires the corner-lean check before a handoff

The shipped skill now asks for the cover audit's corner leans whenever geometry changes. [SKILL.md](../../tools/mapmaking/skill/SKILL.md)
says to run `mapmaker check cover <key>` after the last change to geometry, on every variant, and to read its corner
leans before the map is handed over, and, for a project the user already has, to build and check it whenever the
fetched project changes, a corner being fixed only on the user's word. [cover-audit.md](../../tools/mapmaking/skill/references/cover-audit.md)
has a "Corner leans" section: when to run it (every variant and prefab test), how to read a row (its kind, confidence,
clearance, lane and sight, what is left out and why, the stored-differs items), `mapmaker cover why` for both sides,
never moving a hull, shortening a wall, forcing a lean or removing a blocker without the user's authority, and for a
fix the user agrees to: a copy, the joint brought back the least that clears, doors and adjoining walls kept aligned,
the build's cover compared with the build before (`cover-lost`, such as a low prop's tile turning from full to low
when its wall goes too far), movement and the joins checked, rebuilt and audited again, and what was saved, built and
played reported apart. [checklist.md](../../tools/mapmaking/skill/references/checklist.md) has the line for it.

Checked: [test_skill_texts.py](../../tools/mapmaking/tests/test_skill_texts.py) holds every `mapmaker` line the texts
show to the command's parser (`check cover --prefab`, `cover why --prefab <prefab> <i> <j> <level>` among them), and
the `Skill` test of [test_corner_leans.py](../../tools/mapmaking/tests/test_corner_leans.py) finds the section and the
step in a new workspace's two skill copies, and in a workspace made from an editor without them once the managed
update (`mapmaker skill update`) has run. The mapmaking and repo suites passed.

Agent use: a workspace's `.agents/skills/map-making` and `.claude/skills/map-making` get it from `mapmaker init` or
`mapmaker skill update`; the skill's order of work and its handoff for a fetched project point to the section, which
names the commands and the fields of `data.leans`.
