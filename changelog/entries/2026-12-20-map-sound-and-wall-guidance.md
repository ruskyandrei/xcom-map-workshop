### Explain when a map can take a background sound and how coping breaks

Corrected the cause of KB-156 in [Known bugs](../../KNOWN-BUGS.md) against the
[level sound reader](../../tools/viewer/background_sound.py) and F-160. The
[missions guide](../../tools/mapmaking/skill/references/missions.md) now checks for an existing
level sound before recommending a new one. Use `mapmaker settings sound <key> <words>` on a map
with a bed. Local sounds remain an option on a New map. The
[lighting guide](../../tools/mapmaking/skill/references/light-weather.md) explains why a
separate coping can stay up after a break and recommends the wall's own trims for KB-161.

These are corrections to the installed guidance. Neither the Build nor game behaviour changed.
The background sound, settings, mission edit and skill text tests passed. The optional pre-release
mission run was skipped during this check.
