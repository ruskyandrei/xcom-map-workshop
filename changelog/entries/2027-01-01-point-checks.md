### Keep collision-free backdrops out of placement warnings

[Mission checks](../../tools/editor/mission_edits.py) now share the
obstruction test for pod, Meld, mission and soldier points. Models and
generated shapes set to collision None no longer block them. Stock
walking flags, missing floors and unknown older records retain their
checks. Removed KB-232 from [known bugs](../../KNOWN-BUGS.md).

See [compile help](../../tools/mapmaking/map_runs.py) and
[mission guidance](../../tools/mapmaking/skill/references/missions.md).
The [command regression](../../tools/mapmaking/tests/test_compile_points.py),
[model](../../tools/editor/tests/test_compiler_model.py) and
[shell cases](../../tools/editor/tests/test_compiler.py) compare solid and
decorative placements. Three Alien Base projects no longer report losing
13 pod points and all four Meld points. Removing the backdrop gives the
same result. This checks estimates only.

Independent review tried both settings on Bar. Show selected the right pod.
The landing warning now gives a remedy. The revised wording was rechecked
on a short window along with pod and Meld messages. Targeted compiler,
mapmaking and skill tests passed.
