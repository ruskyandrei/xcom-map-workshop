# EXP-155 · Frostbite Cove tactical reload

14 December 2026 · [F-399](../findings-register.md) · [KB-90](../../KNOWN-BUGS.md)

## Reproduction

Use copies of the same Ironman turn-seven abduction checkpoint in an isolated LWR 3.00.00
installation. Keep the save, logs and dumps private. All 72 compressed chunks ended exactly
at the file boundary and decoded to 9,395,113 bytes. The saved grid was 74 × 46 × 18.

Run the [hidden game](../../tools/lab/hidden_game.py) with crash logging, LWRExtended v4
as the only map pack and no loose duplicates. Load through the main menu. Repeat with
`-SCRIPTSTACKONWARNINGS`. Do both runs again after changing only the map package.

| Map | Normal logging | With script stacks |
| --- | --- | --- |
| Original v4 | Crashed | Crashed at the same instruction |
| Removed decal references cleared | Squad selection changed on each of two Tab presses | Reached the tactical HUD |

The game found the abduction entry, read the Kismet variables and processed the turn.
Both crashes read address `0x2b2` in `XComEW.exe+0x91a784`. Both dumps showed a null
world pointer at actor offset `0xe0` in `AActor::SetForcedInitialReplicatedProperty`.
The actor's instance suffix was 3. Its location at offset `0x54`, approximately
(-5433.30, 5420.90, 169.19), matched the stored vector byte for byte on just one actor,
`DecalActorMovable_3` (export 243). The same vector also occurs on its component.
The LWR warning in `GiveSensorRigs` → `UnitOwnsSpecOps` persisted on successful loads.

## Map-only check

Compare [Kismet references](../../tools/viewer/scene_metadata.py) from `kismet_walk` with
[level_actors](../../tools/bake/native_copy.py). Two variables, `SeqVar_Object_39` and
`SeqVar_Object_96`, target export 243 for `SeqAct_ToggleHidden_6` and `SeqAct_ToggleHidden_18`.
The actor is absent from the level list. Find all variables targeting absent movable decals
and set just their `ObjValue` object references to zero with
[write_edited](../../tools/upk/package_edit.py). This changed 26 logical bytes in one block
for 12 decals. Read back the package and check the references are gone and the actor list
is unchanged. Leave the 23 absent emitters and nine absent triggers alone for this comparison.

Both corrected loads passed `XGBattle_SP.PostLoadSaveGame`. The screenshot request timed out
on the traced run. The normal run logged two different selection changes and exited on command.
The save copies matched the original after both runs. No other mission, pack version or later
turn was checked. The trial package was kept outside Git. The editor and released pack are unchanged.
