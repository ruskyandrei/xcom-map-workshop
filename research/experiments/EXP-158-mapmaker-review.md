# EXP-158 · Reviewing an agent's edits and play checks

14 December 2026, `0bc491aa`. The project trials used the
[transfer fixtures](../../tools/mapmaking/tests/patch_fixtures.py) with two real editor servers
on test ports, temporary stores and a stand-in game folder. All transfer commands named the
stand-in editor explicitly. The movement trials used synthetic geometry and the offline link
calculation. No game session or personal project was involved.

## F-401 · Carrying changes across two copies of revision 2

1. Publish the fixture project with its picture. The editor and workspace now share revision 2.
   In the workspace move the second crate by 96 along Y with `patch move`.
2. In the test editor substitute a different copy of the same project file with the same ID and
   revision. Move the first crate from X 96 to 109.37 and add a Terror mission beside Abduction.
   This simulates replacing a file with a shared copy. A normal save in the editor advances
   the revision.
3. Preview `put`. It correctly stops on the difference and shows revision 2 on both sides.
   Run `fetch --from-key` as directed. It reports a changed working copy and suggests
   `patch carry-edits`. That command succeeds with “no edit to carry”.
4. Preview `put` again. It now offers two moves and a removed mission. Applying that proposal to
   the test editor leaves the first crate at X 96 and only Abduction at revision 3.

A regression should require a conflict or a merge keeping the first crate at 109.37 and both
missions. Only the second crate should differ in the final preview. The comparison needs the
identity of the original baseline even when two saves have the same revision.

## F-402 · A save between preview and approval

Preview `publish` with the second crate at Y 288. Move it by 96 in the workspace and apply the
original command with `--apply`. The new editor project has Y 384. Move it by another 24,
preview `put` at 408, then move it by 96 more before applying. The editor receives Y 504.
In both cases the destination stayed unchanged between preview and apply. Repeat with a changed
workspace after review to check that approval expires when the proposed content changes.

## F-403 · A draft in the workspace page

Keep a draft based on revision 2 in the workspace. Move `CoverBlock_copy4` by 96 along Y using
a change list tied to the saved copy. `patch apply` stops with exit 3 and code `draft`.
On the same project, `patch move <key> CoverBlock_copy4=0,96,0` succeeds and saves revision 3.
The recovery record still exists at base revision 2. The put preview offers the move. A regression
should check both commands against the same draft and ensure they leave the revision alone.

## F-404 · Two landings on opposite sides of a wall

Use the [play fixtures](../../tools/mapmaking/tests/test_play_checks_map.py) with a 16 × 16 grid
two levels high, a ground floor and a continuous wall at X 768 from Y 0 to 1536. Place two
east-facing zones at (720, 624, 64) and (1440, 624, 64). Declare the room `exit` at
`[12, 10, 13, 11, 0]` and a route from `landing` to `room:exit` and back.

| Zones checked | Spots on floor | Destinations reached both ways | Route to exit |
| --- | ---: | ---: | --- |
| First alone | 6 | 128 of 256 | Fails both ways |
| Second alone | 6 | 128 of 256 | Passes |
| Both together | 12 | 256 of 256 | Passes |

The combined result matches the command's definition of `landing` as a set. A squad uses one
zone in a battle. Check each zone separately when any zone may be chosen for the same mission.

## F-405 · Skipped checks in a later session

Run the same two-zone check without an intent. It reports `no-intent` and `no-rooms`. Store
the result with `Run.note_check` on a scratch quick attempt from the
[build evidence fixtures](../../tools/mapmaking/tests/test_build_evidence.py).
The run record has status `ok`, `complete` false and two skips. The `runs` summary shows
`play: ok`, and its JSON row gives only `"play": "ok"`. A later session should be able to
distinguish those skips from full coverage in both forms of the listing.
