### Checked landing alignment, mission patch selection and Normal view preferences

Recorded KB-103 and KB-104 in [Known bugs](../../KNOWN-BUGS.md) and
[F-421](../../research/findings-register.md#tiles-cover-and-placement). On URB_Bar the browser
check measured all six dots after Add, switching to Inside, Paste and Ctrl+D. The existing
[spawn tests](../../tools/viewer/tests/test_spawns.py) and
[placement test](../../tools/viewer/tests/clear_map_test.mjs) passed. The latter expects
corner placement. [EXP-161](../../research/experiments/EXP-161-landing-frame.md) covers the
evacuation volume. No new battle was run.

The [Nuked City check](../../tools/viewer/tests/browser_patches.py) restored all four Terror
areas after switching missions. With Remember enabled, the browser kept the Normal switches
when changing views. Reopening the map reset Lights, Floor boxes and Effects and sounds as
[documented](../../tools/release/guide/guide.html#normal-view). Checked browser storage and
the repo suite. These records change no editor or mapmaker behaviour or discovery.
