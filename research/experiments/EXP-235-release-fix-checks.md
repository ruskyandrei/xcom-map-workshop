# EXP-235 · Release corrections on disposable maps

22 December 2026 · [EXP-234 baseline](EXP-234-release-rechecks.md) ·
[Findings F-1040 through F-1046](../findings-register.md#toolchain)

These checks used the editor, a scratch workspace, local packages and predictions. No game session,
campaign or active map was changed. The [open register](../../KNOWN-BUGS.md) keeps the remaining risks.

## Starter ground and spawn routes

Use the flat LWR starter at 45 × 54 × 12. Leave the material unassigned, then try a midday
full bake at 13:00. Run `mapmaker paint inspect <key> starter:ground --json` and
`mapmaker check build <key> --only start`. Read the original plane and private mesh with
[gen_mesh](../../tools/bake/gen_mesh.py) and sample both lightmap textures as in
[EXP-216](EXP-216-starter-ground-colours.md). Values below are bilinear RGB means for
the two channels on a 0–255 scale, before any shader scaling.

| Sample | Before, one side / other side | Quick, both sides | Full, both sides |
| --- | --- | --- | --- |
| X 480, Y 64 and −930 | 248.22, 237.00 / 169.20, 161.55 | 248.22, 237.00 | 217, 255 |
| X 660, Y −480 and X 290, Y 384 | 248.22, 237.00 / 248.25, 236.71 | 248.22, 237.00 | 217, 255 |
| X 480, Y −480, four corners | 169.20 to 248.25, 161.35 to 237.00 | 248.22, 237.00 | 217, 255 |

The signed two-texel inset alone fixed the original joins but left a fresh bake at
217 / 212.12 on one perpendicular sample. The thin side chart contributed to the gap
next to the top. Giving its sampled border the nearest top texel resolved this.
The Game view initially kept using the original four corners. With the actual baked
UV1 pairs, adjacent nine-pixel strips at (480, 1248) measured 95.4 and 95.7 instead of
77.8 and 95.7. Changing the grid switched the planes to live lighting and restoring
it restored the bake. Assigning the palette and undoing it left the original surface intact.

Only four UV1 pairs changed in the stock drawing mesh. The body, collision tree, positions,
UV0, normals, colours and sections survived readback. The complete world container matched
the one after route repair. The Quick and full 45 × 54 packages had 18,770 stored links,
up 214 in 52 floor records. Repeating the repair added none. Each of six starts independently
reached every destination on 45 × 54, 54 × 54, 37 × 41 and 26 × 34. The 18 × 19 crop, with
its landing inside the smaller grid, needed 40 additional steps for its four isolated stops.
The 26 × 34 starter grown to 37 × 41, assigned and painted controls also had no cut-off stops.

Place the Bar dumpster at (528, 336, 2) for the junction shadow control. Confirm it appears
in the compile report before measuring. Its full build had 2,427 reachable destinations.
At (290, 384) the channels differed by 2.72 and 4.69 near the caster. This is not the
unshadowed comparison. Check the actual shadow and its position in a battle. No plain EW
lighting change was enabled.

## Other release checks

- The unchanged large map, new grid, rejected resize and prefab controls are recorded in F-1042.
  The warning is advisory. No new failure height was measured.
- Follow [the Wildfire setup](EXP-234-release-rechecks.md#ladders). The original had all 19
  climbs. Reopen the three edited variants in both modes. All six kept the predicted descents.
  Each retained two stored-link and three startup warnings. See F-1041 for the queue sizes.
- In Bar, both packages of the isolated helper trial preserved one hidden non-colliding parent
  and its one-way link. No ordinary shot, column damage, reload or tactical cover change was
  observed in battle. No automatic helper ships. See F-1043.
- On Police Station, a decorative cross-map copy failed to supply the raised hold and ladder.
  An invisible floor supplied both. The reachable control, deck flags and floor-list checks
  are in F-1044 and F-1045. The five [cutaway cases](../../tools/viewer/tests/generated_listing_cases.json)
  match the reopened Bar lists. The stock sign spans two floors in the original as well.
