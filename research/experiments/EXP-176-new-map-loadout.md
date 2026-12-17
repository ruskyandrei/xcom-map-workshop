# EXP-176 · Mission names and the squad loadout on a New map

17 December 2026 · [F-420](../findings-register.md)

## Which text does the game show?

In the installed LWR strategy package, `XGChooseSquadUI.UpdateObjective` takes a single
digit from the end of the mission's map display name. It selects a shared
`m_strLabelSimMission` entry for the Area of Operations shown by `UISquadSelect`.
Both LWR installations checked had the same choices in the English strategy text.
The entries above 9 cannot be selected with this digit. A map title does not supply
free text here. Changing a localized string would affect other maps using that number.

In order from zero, the choices were Commercial District, Compound, Construction Site,
Waterfront, Roadway, Wilderness, Rural, Water Channel, Railway and Cemetery. The
[reader](../../tools/viewer/loadout_areas.py) looks up the wording on the user's computer.
Only the number goes into a project. Leaving it out preserves each existing record.

## Campaign check

1. Copy the 63 × 63 × 12 project from [EXP-174](EXP-174-relay-yard-campaign.md) to a disposable
   project folder. Keep the family, layout and mission. Set `loadoutArea` to 8 and Quick Build.
   Check that the map record ends in `(Abduction) |8`. The previous build ended in `|0` and
   its squad screen showed Commercial District.
2. Install the copy as Additional in an isolated LWR 3 lab and load a copy of a strategy save.
   Use the lab's mission generator to request abductions. The map selection log assigned the
   new record to a swarming abduction. Reduce the pending set to three alerts including that
   mission so it can be selected from the list. Keep its assigned map and name unchanged.
3. Select it through the briefing. The squad screen showed Railway with the rail yard description
   under Area of Operations. No localization file or HQ add-on was needed. Stop before launch,
   remove the temporary packages and restore the lab profile, saves and configuration.

## Mixed mission checks

Two disposable 43 × 52 × 13 Quick Builds exercised a UFO building and the bomb mission.
The first selected Abduction, Council bomb, a crashed Small Scout and a landed Supply Ship
with area 7. The other omitted Abduction, keeping Council bomb and the crashed Small Scout
with an explicit area 0. Check the manifest, package hashes, map lines, Additional plan and
pack round trip. The ship words and types survived, only the bomb record carried `_Bomb`
and its objective stream, and the eleven linked actors in the moved groups matched their
placements to within 0.1 game unit. The intro remained bound to the map.

For a combined check, select all seven kinds on another disposable copy of the campaign
project. Add a UFO building volume, leaving EXALT unplaced. Compile correctly refused the
missing landings, hold areas, operatives, arrays and reinforcement points. Assign the two
EXALT levels to a normal zone and place their objectives and wave points with the generator
API. Quick Build then produced seven records with `|8` and the map's rope intro on each.
Only Data recovery and Covert extraction referenced their respective edited levels.
Only Council bomb referenced the unedited bomb level. The volume tests the UFO mission
requirement. A playable ship layout and crash damage still need to be authored.

The squad screen check covers the selected Abduction. The mixed builds establish record
and package behaviour. They do not establish campaign selection or battle completion for
the other mission types. In particular LWR has no stock landed Overseer encounter.
