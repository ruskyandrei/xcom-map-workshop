# EXP-174 · Relay Yard in an LWR 3 campaign

17 December 2026 · [F-416](../findings-register.md) · LWR 3.00.00

[EXP-173](EXP-173-new-map-battle.md) checked direct battles. This check used the same baked
63 × 63 × 12 Abduction project with 32 pieces, two landing zones and Rope. Its independent
family and file are both `RelayYard`. The build included `CIN_FastropeIntros_RelayYard`.
It had no assigned or borrowed map picture. The site screen showed “No satellite imagery”.

## Rotation and deployment

1. Use a disposable LWR 3 install with saving enabled and copy a non-Ironman campaign already
   at HQ into its isolated save folder. The opening mission has a fixed map. Use the normal
   Additional plan for the build and its two landing zone records. Keep the other packs and
   map weights. The new record had initial chance 20, gain 1.04 and rotation enabled.
2. At HQ issue `Mutate LWRPack Sectoid` three times to generate the three abduction sites.
   This chooses the encounter type and creates opportunities immediately. The game still
   chooses the maps. Do not use a map override. The draw is random.
3. Check the selected mission's battle description as well as the log. For San Antonio, the
   initial Truckstop Redux assignment was reconsidered for a swarming mission. The map
   manager logged `PickedMap` and `IncrementHistory` for Relay Yard. Mission 30 then named
   `RelayYard (Abduction) |0`. The other choices were Yekaterinburg and Jaipur.
4. Select San Antonio through Mission Control, assign six soldiers in squad select and accept
   the assault when the Skyranger arrives. The fresh mission reported the expected map file,
   type 2 and private cinematic stream. The game activated that stream and handed control to
   the squad at the first zone. The objective was to neutralize all hostile targets.

An earlier trial also drew Relay Yard for Ottawa. That run generated too many simultaneous
sites for the three-button menu, so its pending list was shortened after the draw. The game
became unresponsive during a shortcut experiment after deployment. The San Antonio run
started again from the original strategy save with three sites and no changes to their list.
All remaining observations concern San Antonio.

## Save and resume

Move the squad into cover, end turn one and advance the scout into contact. At turn two
quicksave with F10. Preserve a copy of that slot. Its load command named Relay Yard and
the private Rope stream. Choose Load Game in the pause menu and select the turn-two save.

The log marked the mission as loaded from a save. The objective, turn, selected sniper,
all six soldiers' positions, hit points, cover and remaining actions agreed. The scout still
had one action and the same seven visible targets. The HUD counted 13 active enemies.
Play continued through turn nine with movement, gunfire, alien reactions, Mind Merge,
Mind Fray and casualties. We stopped that run during alien activity with one soldier left.

## Victory and return to strategy

Start a new process with a byte-identical copy of the turn-two slot. The game again opened
the battle with 13 active enemies. In this run only, use the lab command `killaliens`.
Let the game handle the objective, end of battle and all strategy screens. This checks the
victory path after loading. It does not establish a win through ordinary combat or individual
soldier kill credit.

- The summary reported Mission Completed, 13 dead aliens, zero operatives lost and both
  Meld canisters collected. Soldier progression and mission statistics appeared. The
  statistics recorded no soldier shots or kills in this copy.
- The Council awarded 146 credits. The returning squad debrief listed all six soldiers.
  The recovery screen listed 13 Sectoid corpses, 33 elerium, 16 weapon fragments and 91 Meld.
- The Council confirmed four scientists and displayed the regional panic changes. At HQ
  the scientist count had risen from 37 to 41, credits from 187 to 333, elerium from 51
  to 84, fragments from 121 to 137 and Meld from 6 to 97. Only the pre-existing covert
  extraction remained in the mission list. A new Geoscape quicksave named the HQ level.

The [lab runner](../../tools/lab/hidden_game.py) used separate saves and a private desktop.
After each run the original configuration, profile and saves matched their starting hashes
and both temporary packages were gone. This campaign check covers one LWR 3 Abduction
layout with Rope. Other sizes, the standard Skyranger intro in a campaign, a completed
evacuation and unmodified Enemy Within were outside this trial.
