# EXP-177 · Council missions on a second layout

17 December 2026 · [F-422](../findings-register.md#toolchain)

## Which layouts match

Compare the active records of LWR 3.00.00 and plain Enemy Within, including bare
package names. The two lists have 187 and 134 records. Matching package names
without regard to case gives 97 maps between them. Command1 has no tactical grid.
Compare all 4,560 pairs of the remaining 96. For the screening pass count common
level actor classes at the same rounded world locations and compare the floor and
occupancy masks at world tile coordinates. A shared grid size alone proves little.

For each plausible Council layout read the mission level's actors and points,
including landing prefabs, waves, markers and removal tags. Check their tile flags
at their original locations in both maps. Check that the intended start and
flight agree and that any extra start or pod can be taken out in that mission
alone. The choice is directional. Keep the existing Bomb and EXALT mechanisms
separate. Tutorial and story scripts require their own campaign setup.

| Original layout | Edited layout | Council missions | What the build uses |
| --- | --- | --- | --- |
| URB_ResearchOutpost | URB_ResearchOutpost_EWI | Assault, Rescue | Both scripts remove the original start. Assault gets the regular Outpost flight. |
| URB_PierA | URB_PierA_Asian | Assault, Rescue | Remove the Asian layout's start in the two mission levels. Use the Pier flight for Assault. |
| URB_CommercialAlley | URB_CommercialAlley_Terror | Rescue | Remove the original start and unedited Terror pods in the rescue level. |
| URB_Truckstop | URB_TruckStop_EWI | Assault | Protect the west start from the assault's removal and keep the west fast-rope intro. Data recovery still removes it. |
| URB_StreetHurricane_Terror | URB_StreetHurricane | Extraction | Use the regular street's flight and remove its unedited base pods in the mission level. |

The two Outposts have equal grids and 13 matching Assault points. Of 66 Rescue
points, one unused alien drop-in changes partial occupancy and keeps a floor.
Both Pier missions and the Alley rescue match all checked tile masks. Truck Stop
extends five columns to the west. Its six checked positions still match in world
space. Street Hurricane changes partial occupancy at one wave destination with
a floor and clears space at the VIP. Check that wave in a battle before relying
on it. The layouts have differences beyond their decoration.

Commercial Alley Redux puts a squad start on an occupied tile with no floor.
The Terror Pier is reversed and the Redux Overpass changes the layout under the
mission. Stonewall has separate ship records and no Council mission to borrow.

## Check a replacement

Prepare the edited layout. Keep the ordinary missions and add each offered
Council mission. Build and export as Replace. Read back the ZIP with
[pack_lines](../../tools/upk/pack_lines.py). Check each source display name,
ship type, mission type, Council type and level, and check every package exists.
The original mission name must select the new map package. The paired records
must leave other original missions alone. On the built packages compare
[landing groups](../../tools/upk/audit_missions.py) after the level's
[removal chain](../../tools/bake/landing_removals.py). All seven records in the
combined five-map pack left one squad start group and no surviving original map
pods. The Truck Stop Data recovery level also retained one group.

Rescue prefabs mix the escort start with a distant exit. Reassign the landing
to a zone and inspect the stream moves. Only the squad's six starts and their
point should move. The volume and marker stay at the scripted exit. On Assault,
moving the landing moves its separate flight. A project can therefore retain
the unmodified flight of its other missions. Truck Stop uses a separate fast-rope
scene for custom starts so that it leaves the original Data recovery branch alone.

## LWR campaign checks

Use a disposable profile on an isolated LWR 3.00.00 installation. At HQ request
`ForceFCMission ResearchRescue` and `ForceFCMission ResearchAssault` in separate
runs. Accept each request from Mission Control, take three soldiers and compare
the travel destination with the original mission. The control used the regular
Outpost. For the test use a fresh Workshop variant of Redux with its three
original missions and both Council choices. Raise the tops of building 4's
floor volumes 32 and 44 to 600.5 and 456.5. The package readback kept the
other eight boxes and the floor memberships. Use the default hidden Skyranger.

- **Target Escort.** The game selected the variant, the Rescue level and the
  Outpost patch. The three soldiers and Dr. Marazuki stood at the same places
  as in the control. The tactical autosave decoded. Scrolling up revealed the
  observatory dome and scrolling down exposed the squad again. The east exit
  showed the objective arrow and blue rectangle. In a second launch select
  Marazuki, use invincibility and teleport him into that rectangle. The game
  marked him aboard and checked off the escort. Clearing enemies by console
  reached Mission Completed with no losses.
- **Asset Recovery.** The campaign loaded the variant, Assault level, separate
  dropship intro and patch. The intro finished and the tactical autosave
  contained `eFCM_ResearchAssault`. Three troops started by the evacuation
  area. Switching soldiers worked. Clearing the enemies by console reached
  Mission Completed with five enemies defeated and no losses.

A final rebuild of the same test variant matched the played map and Assault
intro byte for byte and produced identical Council records.

These runs check campaign selection, deployment, the exit and victory conditions.
They do not establish normal traversal, combat balance or return to HQ. The
other four layouts and plain EW were checked offline. The original report's
authored roof and any extra overlapping boxes were outside the test project.
