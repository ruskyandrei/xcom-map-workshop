# EXP-267 · Grenade range from high ground

30 December 2026 · Enemy Within with LWR 3.00.02 · F-1081

**Long downhill throws are feasible.** From six storeys up, a soldier
with an eight-tile HE range hit a test unit ten tiles away on the street
when the lab temporarily relaxed aiming and skipped confirmation. A drop
beside the platform had a second problem. The path from the middle of
the tile caught the platform. Starting closer to the edge let the preview
reach the intended spot. Both checks used the existing game scripts.

## What limits a throw

The script analysis used [UeDecompile](../../tools/upk/UeDecompile.cs) on
copies of `XComGame.upk` and `LWRebalance.u`. The [native function index](../../tools/re/natives.py)
and [PE reader](../../tools/re/pe.py) identified the corresponding code
in the EW executable. The two packages and executable matched the lab by
digest. The addresses below identify this build only.

1. **Soldier and item.** `XGAction_Targeting.SetChainedDistance` maps the
   ability to a weapon. For HE, ability 16 selects item 81.
   `XGUnit.GetMoveModifierCost` starts with `64 × iRange` from the weapon
   record. `RebalanceMutator.ModifyThrowRange` calls `ThrowRangeOf`.
   For an unaugmented human with a thrown item the base HP factor is
   `(14 + base HP) / 20`. The game applies other bonuses and penalties
   to the integer range, including perks, quirks, suppression and Red Fog.
   With six base HP and no other modifiers, the HE, AP, concussion and
   smoke records in `DefaultGameCore.ini` have `iRange` values of 12, 15,
   18 and 21 respectively. At 96 world units per tile these are **8, 10, 12
   and 14 tiles**. See also the [LWR equipment tables](https://www.ufopaedia.org/Equipment_%28LWR%29#Explosives).
   Changing a record changes the range in every direction.
2. **Aiming.** The firing input hands the requested point to
   `XCom3DCursor.CursorSetLocation`. Before checking for a valid map
   location, it calls native `ProcessChainedDistance` (body `0x005EF970`).
   This compares the sum of squared X, Y and Z differences from the
   chained pawn with `m_fMaxChainedDistance` squared. Beyond it, the
   cursor moves back along the **whole 3D line**, lifting the aim as
   well as shortening it. The same distance applies above and below.
3. **Landing.** The player preview in `XComPrecomputedPath.CalculateTrajectoryToTarget`
   (`0x008862B0`) can trace down from the cursor through the map's height
   and use a lower surface at that XY. It then searches for a flight path.
   The native call defaults to 1–2.5 seconds. LWR's `NadeArcRetry` tries
   shorter flight times on a miss. `NadeArcBlocked` checks whether a missed
   throw ends near the thrower's feet in both height and horizontal distance.
   A blocked throw gets a red preview and can be refused by `NadeArcRefuse`.
4. **Confirmation.** The normal HE dialog calls
   `RebalanceMutator.DetermineTargets`, which recomputes the original
   range and compares the 3D distance from the active unit to the **aim**
   with that range plus 96 world units. Beyond that one-tile tolerance
   `UITacticalHUD_AbilityContainer.HitFriendlyObjectDialogue` omits the
   accept option. An extended preview alone cannot authorize the throw.
5. **Impact and damage.** `XGAction_Fire.InitFromTargeting` takes the
   preview endpoint for the human-targeted location. `XComProjectile_FragGrenade.Tick`
   follows the computed path. For falloff, `NadeBlastFrom` uses the aim
   when the endpoint is less than 16 units away horizontally and lower
   than aim Z plus 32. A landing far **below** the aim still qualifies.
   Compare the requested point, cursor feet, arc end and falloff origin
   separately. The TILES display can include the drop.

## Platform test

Use a quick build of `URB_Bar` with a 52 × 39 × 24 grid. Add two 192 × 192
invisible floors on the street at world minima (96, −1152, 384) and
(96, −1536, 1152). One standard building storey is 192 units, or three
vertical levels. The grid warning about height remained. Both runs reached
turn one. Use the [hidden lab procedure](../../tools/skills/game-test/SKILL.md)
with the [default test squad](../../tools/viewer/tests/squad_default_lwr.txt),
no aliens and no saving. Stage the build under its own map name.

In `grenade-elevation-1230`, put the first soldier on the eastern edge at
tile (31, 8, 6) or (31, 4, 18), then select HE. Use LWR's `Throw` test
with a held point relative to that soldier's feet and read `Throw state`.
The soldier stood at X 239 and aimed east. Y stayed at −1105 or −1489.
Target Z was 3.15. All distances below are world units. The first three
rows use the measured default cursor cap. The others temporarily set the
in-memory cap to 1920 to isolate the trajectory solver.

| Storeys down | Requested X offset | Cap | Aim X, Z | Preview end X, Z | Result |
| ---: | ---: | ---: | --- | --- | --- |
| 2 | 768 | 768 | 902.38, 64.18 | 902.38, 3.00 | 6.91 tiles across |
| 6 | 96 | 768 | 299.44, 453.53 | 264.70, 1123.50 | Blocked near the thrower |
| 6 | 960 | 768 | 714.89, 616.36 | 714.89, 3.00 | 4.96 tiles across |
| 6 | 960 | 1920 | 1199, 3.15 | 1199, 3.00 | Normal confirmation refused |
| 6 | 96 | 1920 | 335, 3.15 | 279.82, 1123.50 | Still blocked at the platform |
| 6 | 192 | 1920 | 431, 3.15 | 413.16, −19.61 | Cleared the platform, missed the exact point |

The soldier's centre was 64 units above the feet. For horizontal request
`d`, floor drop `h` and cap `R`, let `s = min(1, R / sqrt(d² + (h + 64)²))`.
The predictions `X = 239 + d × s` and `Z = 3.15 + (h + 64) × (1 − s)`
matched all six logged aims within 0.01 units. The farthest direct
ground aim satisfies `d² + (h + 64)² = R²`. For the lower platform that
is 6.50 tiles. Aiming beyond this can produce a farther ground impact
because the engine traces down from the raised cursor. In row three the
preview ended at street level while the preview's falloff calculation
used a point 613.36 units above it.

In row four the HUD showed a clear arc. Normal confirmation showed
**Out of Range** with only **Cancel**. The preview reverted to the shorter
throw behind the dialog. The runner restored the cap and verified 768.

## Release and detonation

In `grenade-release-1230` use the higher platform and temporary cap.
Keep the one-tile destination (335, −1489, 3.15). Shift the test pawn
40 units east with the lab's `CoverSpot` command. The first keyframe
moved from X 239 to 279 at Z 1266.55. The resulting 33-keyframe arc
ended at (335, −1489, 3.00). This was a preview with the whole pawn
shifted, a proxy for leaning over an edge. A hand-only offset and a
perfectly vertical release remain untested.

Restore the original position. Place another test soldier on tile (41, 4, 0)
under the ten-tile aim. LWR's diagnostic `Throw go` skips the usual
confirmation. The combat log recorded HE use. The 62-keyframe preview
ended at (1199, −1489, 3.00), the hit log placed the projectile at
(1199, −1489, 13.00) and the test unit lost 3 HP. The throw is possible
with the existing flight code. The normal range checks still apply in play.
Both sessions ended normally. The lab's before and after file manifests
matched in each run, including configs, saves, the existing map pack,
the executable and the absence of the temporary packages and DLLs.

## Proposed rule for a gameplay mod

Keep the modified range `R` from LWR. Leave level and uphill targeting
alone. For a lower destination measure the positive drop `h` between
surfaces in the same units as `R`. Limit horizontal distance to
**√(R² + 2Rh)**. This is the [ideal projectile envelope](https://en.wikipedia.org/wiki/Parabola_of_safety#Equations)
with constant gravity, no drag and a launch speed chosen to give level
range `R`. It sets eligibility. The game still computes the actual arc.
An eight-tile HE throw gets 9.8 tiles from one storey, 11.3 from two and
16 from six. A vertical drop never fails this distance test. These are
proposed limits, separate from the measured throws above.

- In `XComGame.upk`, branch before the native cursor limit for downhill
  hand throws. The UnrealScript caller has the original point, so this
  approach can leave the shared native routine alone. Preserve target
  height and shorten only XY. Recheck the resulting surface, particularly
  across stacked roofs. Retain the
  original validity checks and the unmodified range for the next aim.
- In `LWRebalance.u`, apply the same rule to confirmation, keeping
  any tolerance explicit. Use consistent heights for the cursor, actual
  impact and damage preview. Keep the F1 range as the level reference
  and distinguish it from distance to the landing point and blast radius.
- If the normal arcs catch the edge, test a short, collision-checked
  release over the lip followed by a clear downward path. Keep the soldier
  on its tile. Respect parapets, balconies and intervening floors. The
  existing retry runs before drawing the path and the script exposes
  the keyframes. Whether this can cover every ledge without native changes
  needs a prototype. Never force the endpoint through geometry.
- Start with player hand grenades. LWR's `IsGrenade` includes MEC mines
  and launchers. Scanners, rockets and other abilities share cursor code.
  Enemy parity needs separate checks in `XGAIBehavior`, `LWRGrenadeSearch`
  and `LWR_AlienMoves.BreakGrenade`. Test modifiers, level and uphill
  controls, roofs with cover, normal confirmation and damage before release.

The test covered HE on open platforms in LWR 3.00.02. It did not exercise
plain Enemy Within, a modified confirmation dialog or arbitrary heights.
