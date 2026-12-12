### The likeness check counts the effects the Build keeps, not the leaving Skyranger's

The browser check `likeness` ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) `check_likeness`) asked
for a likeness of every effect of the map it can draw, and on the Bar found 68 for 70. The two left were the
Skyranger's idle emitters (`P_Skyranger_Ground_Periphery` and `P_Skyranger_Idle`): since the Skyranger branch's Codex
review (b01761f4, 6 December) the map's Skyranger leaves after the landing by default and the Build takes its emitters
out with it, so the page draws them as gone and makes no likeness of them, as meant. That change brought the effects
and clear-map checks up to the new default and left this one counting the old way.

Now the check leaves out the effects whose actors the Build takes out with their landing or Skyranger
(`viewer.movedLandingActors()`, as the effects check counts them), and asserts none of those has a likeness, so the
check still fails if a likeness of any kept effect is missing or if a taken-out one is drawn.

Checked on a test server with a scratch cache exported today: `likeness` alone and after `effects` and `flares`
failed with 68 for 70 before, and passes after (68 effects drawn).
