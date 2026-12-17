# EXP-173 · A direct LWR battle on a New map

17 December 2026 · [F-416 and F-418](../findings-register.md) · LWR 3 lab copy

[EXP-172](EXP-172-independent-starter.md) stopped before a battle. This trial starts from a new
63 × 63 × 12 flat project with one Abduction mission. It uses the existing test squad, 24 stock
box stacks and eight dumpsters from Bar. The initial zone faces north at (912, −720, 64). The second
faces east at (3024, 1680, 64). Both have normal evacuation areas. Only the first has the plain
Enemy Within assignment.

## Reproduce

1. Use a disposable LWR install. In the map browser choose **New map** and select 63 tiles on both
   sides. Keep the first zone. Add a second one at the east position above. Put cover between
   the zones and leave space around all six soldier positions in each. A separate version with no
   added pieces was prepared during development. The battles reported here include cover.
2. Choose **Map default** under **Intro (all zones)**, bake, and use **Land here** on the first
   zone. Repeat with **Rope** on the east zone. Leave aliens enabled. In this trial the lab runner
   used the same Play names, built mission record, single selected landing line and Play squad
   commands in a private desktop session. It ran the game with its own settings and saves.
3. Observe the approach and deployment. Compare the first six soldier positions from
   `getall XGUnit Location` with [the zone layout](../../tools/viewer/spawns.py). Check the evac
   volume against the selected line. Select another soldier, move to open ground, end the turn
   and wait for XCOM to regain control. Restore the temporary Play files and compare both INIs.

## What happened

* **Skyranger.** The first mission stream loaded the private dropship intro. The camera showed the
  gear, opening ramp and soldiers leaving the ship. The intro unloaded, the blue evacuation area
  was visible and six soldiers were individually selectable. The first trial moved one soldier and
  passed through alien activity. On the final daylight build the greatest horizontal coordinate
  difference from the expected six starts was 0.038 game units or less. Turn two began.
* **Rope.** The separate private fast-rope intro showed the squad leaving the open ship on ropes.
  With the second landing forced, the cinematic actors were over the east landing during the intro.
  The evacuation volume was at (3071, 1680, 96.5), inside the generated branch's box. The six
  soldiers were at the second zone's positions. In one east-zone run the log reported three active
  enemies and Sectoid contact. The final daylight build placed each soldier within 0.063 units of
  the expected horizontal coordinates. One soldier walked four tiles, from about (2544, 1680) to
  (2159, 1679). Alien activity ran and turn two returned control.
* **Lighting.** The initial camera shots showed a black horizon. Adding the upper and lower sky
  domes, a sky light and the noon setting made the sky visible in both intros. Dark rectangles
  repeated on empty ground in an early bake. The corrected 49-plane build used separate lighting
  rectangles for the 33 duplicate readers. The repeated marks were absent in the final shots.
* **Verification.** Both final builds used the same baked level. The regular editor's saved Rope
  project reopened with 32 placed pieces, two zones and noon selected. The map and cinematic
  digests matched the tested Rope package. Both configuration files matched their pre-test bytes
  after the trials, no test Play packages remained and the lab save checks passed on the final runs.
  Some early attempts to capture a shot timed out during the intro. Retrying with the console enabled
  after the map loaded produced the pictures used for these checks.

The test covers direct battle deployment, the first turn and return to player control. It does not
establish campaign selection, mission completion, evacuation, saving or loading, or plain Enemy Within
behaviour. No campaign was started. The evacuation area check concerns the visible frame and volume only.
