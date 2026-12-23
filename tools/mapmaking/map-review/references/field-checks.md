# Field checks for a map review

Use the relevant sections for the requested scope. Work in the map's workspace. If starting from an
installed editor, follow its `AGENTS.md` to locate the workspace. Run `mapmaker` as
`.\mapmaker.cmd` in PowerShell or `bash ./mapmaker.sh` in Git Bash. Use `mapmaker <command> --help` for
options. The companion `map-making` skill in the workspace has the full placement, mission, transfer and
cover rules. Keep reports and evidence separate from the map. If asked to use only supplied files, skip
these commands and identify the limits of that evidence.

## Match the evidence to the map

- Read `mapmaker doctor`, `mapmaker runs <key> --json` and `mapmaker inspect <key> --json`. For an editor
  map check the exact ID and revision with `mapmaker projects --editor --json`. Preserve pending changes.
  If a fresh workspace copy is needed, follow `map-making/references/published-projects.md`. Use
  `mapmaker fetch --from-key <key> --editor` for a bound map or `mapmaker fetch <id> --editor --key <key>`
  for a new copy. Use `mapmaker needs <key>` to identify missing sources and follow its preparation steps.
  On conflict, keep both versions. Never overwrite a draft to obtain a baseline.
- Check `mapmaker tactical summary <key> --json`. Match `data.current`, `data.source.buildId`, mode and
  omissions to the save. Use `mapmaker validate <key> --existing --json` for a current build. This records
  checks without rebuilding. When a new offline attempt is appropriate, use `mapmaker validate <key> --quick`
  or `mapmaker validate <key> --baked --shapes`. Inspect warnings, `data.steps`, `complete` and skipped
  assertions. A new build needs its own checks. Keep a separate result for each actual variant.
- Look at the images from `mapmaker shots top <key>`, `mapmaker shots floors <key>`, `mapmaker shots sides <key>`
  and `mapmaker shots eye <key>` as useful. Match the floor, rotation, camera and lighting before and after.
  Compare suspect pieces with `mapmaker shots map <map>` for a prepared donor. Use
  `mapmaker settings show <key>` to check background light, fog and sound settings against the intended mood.

## Test every lane, including the next step

Use zero-based build tiles `[i, j, level]`. Plot actual starts, thresholds, landings and hazards. Read
`mapmaker check play --help`. Here a loading door at the boundary of rows 7 and 8 should be two tiles wide.
The route through lane A can succeed even when lane B has been walled up or a case occupies the next step.

```json
{
  "start": [9, 4, 0],
  "rooms": [{"name": "shop", "tiles": [8, 8, 11, 11, 0]}],
  "doors": [
    {"name": "A", "a": [9, 7, 0], "b": [9, 8, 0]},
    {"name": "B", "a": [10, 7, 0], "b": [10, 8, 0]}
  ],
  "clearances": [
    {"name": "A approach", "tiles": [[9, 6, 0], [9, 7, 0], [9, 8, 0], [9, 9, 0]]},
    {"name": "B approach", "tiles": [[10, 6, 0], [10, 7, 0], [10, 8, 0], [10, 9, 0]]}
  ],
  "routes": [{"name": "delivery", "from": [9, 4, 0], "via": [[9, 7, 0], [9, 8, 0]], "to": [10, 10, 0]}],
  "sight": [
    {"name": "open lane", "from": [9, 5, 0], "to": [9, 10, 0], "sees": true},
    {"name": "wall", "from": [11, 5, 0], "to": [11, 10, 0], "sees": false}
  ]
}
```

Adapt the example. Keep the map's original assertions in a separate merged review file because `--intent`
replaces the generated intent. Use `"landing"` for each zone, named `via` points to distinguish alternative
routes and `oneWay` only for deliberate one-way travel. Run `mapmaker check play <key> --intent <file> --json`
before and after a change. Use `mapmaker validate <key> --existing --intent <file> --json` for the combined
checks on that attempt. Report the number of lanes tested and where the first failure occurs.

- Doors test direct links both ways. Clearances also require every listed tile to be a legal stop. Inspect
  drawn obstructions separately. A tight mesh can clip a unit even when movement passes. Read
  `data.coverage.routes.ways[].links` for unexpected climbs, vaults and drops.
- Use `mapmaker tactical tile <key> 9 8 0 --explain --json` on both sides. Compare stored links with
  `predictedLinks` after the tile rebuild. Check `mapmaker check build <key> --json` for ladder foot and
  top, ascent and descent. Test approach and exit steps separately at both ends.
- Inspect `mapmaker tactical ramps <key> --json` for one-way shots and unsampled tiles. Check landings and
  the space beside and below them. A transit-only tread need not be a legal stop.

## Stress the routes and cover

- For each approach use `mapmaker tactical scan <key> --from 9 4 0 --only bottlenecks --basis walking --json`.
  Walking uses reciprocal links and can include climbs. Repeat with `--basis predicted`. Rank by stops lost
  from that start and what they serve. The scan samples candidates. Verify a suspect tile by comparing
  `mapmaker tactical route <key> --from 9 4 0 --to 10 10 0 --basis predicted --json` with the same command
  plus `--occupied 9 7 0`. Reverse endpoints. Record detours, actions and unavailable alternatives.
- Run `mapmaker check cover <key> --json`. Investigate missing or false shields, `cover-scale` and corner
  leans with `mapmaker cover why <key> 9 8 0 --hits --json`. Check nearby tiles, collision, facing and
  what should break together. Follow the companion cover audit for changes needing specific approval.
- Use `mapmaker cover map <key> --level 0 --json` to find gaps. Its distance ignores movement and facing.
  Get the squad's reachable stops with
  `mapmaker tactical range <key> --landing 1 1 --mobility-tiles 8.0 --basis predicted --json`.
  Substitute the real zone, soldier (both one-based) and Mobility. Band 1 is one move. Band 2 includes a dash.
  From a plausible **enemy** firing tile run `mapmaker tactical scan <key> --from 9 10 0 --only exposure --json`.
  Intersect the returned tiles with the squad's first move. Which stops have cover facing the threat?
  Check the angle with a pair. Keep the threat, landing, Mobility and scan scope fixed across versions.
- `sight` tests a fixed ray. For shots use `mapmaker tactical pair <key> --from 9 5 0 --to 9 10 0 --both-directions --json`.
  Compare standing sight, lean, firing tile, chosen face and effective cover. Occupy a required lean tile
  and retest. Keep known clear and blocked pairs, including through real windows and across levels.

## Separate predictions from play

Check `mapmaker features <key> --json` and relevant mission warnings. For EXALT inspect
`mapmaker features <key> exalt --json`. Confirm floor support, approach and an actual usable interaction
position for each objective. A tactical `--mission` label still predicts the intact base package.
For a fetched project, `mapmaker review <key>` compares versions. It needs play checks on both builds
for measured deltas. `--no-pictures` also omits those comparisons.

For each unresolved battle question specify the build, mission, landing, floor, start, action and expected
result. Verify the actual endpoint, shield or shot after the action. For cutaways move
the cursor across upper and lower surfaces at two rotations. Check darkness before scouting, while visible
and after moving away. Listen through a full weather cycle. Record what was actually seen or heard, including
the conditions and any remaining uncertainty.

For authorised developer lab checks use the separate `game-test` instructions. Give the single runner
the exact package and test cases. For a disputed path compare the built link, predicted action and actual
movement after deployment. Recheck with the mission's occupants present. Inspect the current run's logs,
captures and any relevant save evidence. Verify shutdown and restoration before claiming a pass.
