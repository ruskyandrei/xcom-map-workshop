# EXP-168 · Research Outpost Covert Extraction

17 December 2026 · [F-415](../findings-register.md#toolchain) · formerly KB-102

## What the game opens

The report starts at HQ and ends before deployment. Decode its companion strategy save with
[the save reader](../../tools/lab/save_tiles.py). Both copies of the travel command name
the pack variant, `RadarArrays=1` and three levels, in order. The display name still says
`URB_ResearchOutpost_EWI (Covert Extraction) |1`. The variant replaces that mission in
the pack. The separate council missions use `URB_ResearchOutpost`.

The installed community pack v12, built with Workshop 0.9.3, has the same three names
as the saved command. The reported trials used v9. Matching the record does not establish
that the two releases have identical packages.

## What the editor reads

Compare the live records of LWR 3.00.00 with [the pack reader](../../tools/upk/pack_lines.py)
and [the editor reader](../../tools/viewer/mapsini.py). Of 187 live records, eight are
Covert Extraction. Only Research Outpost uses unquoted stream names. Liquor Store quotes all
three. [EXP-10](EXP-10-variant-stream-slot.md) identified this syntax in the older tooling.

| Slot | Original field | Editor sees the name |
| --- | --- | --- |
| 0 | `MapName=CIN_FastropeIntros` | No |
| 1 | `MapName=URB_ResearchOutpost_CovExt` | No |
| 2 | `MapName="patch_researchoutpost"` | Yes |

Run [export_map](../../tools/viewer/export.py) twice on the original map with separate empty
caches. For the second run pass the same base records with quotes around only the two bare
names. Both exports use version 59 and finish without a diagnostic about the extraction level.

| Record | Extraction objects | Wave sets | Mission landings |
| --- | ---: | ---: | ---: |
| Original | 0 | 0 | 0 |
| Quotes added | 41 | 5 | 1 |

The objects include four radar arrays, the operative's start and 19 reinforcement points.
Count the level in the mission's own streams. A copy in the donor catalogue for adding a
mission is available in both cases. Without the mission stream, [the EXALT panel](../../tools/viewer/web/exalt_wiring.js)
cannot find a level and [the compiler](../../tools/editor/mission_edits.py) skips its objects.

## What Build and Play write

Give [config_lines](../../tools/editor/build.py) replacement names for both the intro and the
extraction stream. Read the result back with the pack reader. On the original record both
names stay stock. On the quoted control both change, with slot 2 untouched. With byte records
[plan_record](../../tools/viewer/installs.py) refuses the original because it finds neither
replacement and accepts the control. On the original, `drop_streams` misses the extraction
level and `add_stream` accepts a duplicate.

The stock fast-rope intro and the pack's shared fast-rope intro both have the original
map's switch case and lack the variant's. [The intro writer](../../tools/bake/intro_copy.py)
produced the variant case when given the original map and the variant name. With only
that replacement, the quoted control still uses the stock extraction level. A retained
mission can share that level until edits require a copy.

## Checks on the installed variant

Use a separate LWR 3.00.00 lab copy. The base and variant both have a 62 × 44 × 12 grid.
The six squad starts, four arrays and evac marker have the same stored tile flags in
both maps. The operative's tile has different flags but retains a floor at level 6.
The variant's own rebuild volumes queue 8,679 tiles before counting any streamed levels.
The base map has none. Neither package's tile data refers to removed actors.

Compare the [level actor lists](../../tools/bake/native_copy.py) and walk the variant's
Kismet. Of 12 removed actors, two emitters still have references. The level-loaded event
starts a delay with a random duration up to four seconds, then a wind sequence whose
`Wind_Particles` group still references `Emitter_1` and `Emitter_7`. Applying the current
[cleanup](../../tools/bake/kismet_cut.py) to a test copy emptied just those two references.
Four logical bytes changed. Readback verified the same actor list and no remaining
Kismet references to removed actors. [F-399](../findings-register.md#rendering) involved
the same class of stale reference on another map, in a decal visibility action.

For a direct battle use only the variant's extraction record, the standard test squad
and the editor's Covert Extraction setup. The log confirmed all three levels loaded.
The first turn showed seven unit icons, including the operative, and an objective to
retrieve two sets of data from three active arrays. The game listed all four array
actors in the stock stream. Tab changed the active unit. A direct launch bypasses
the campaign's mission-start checkpoint.

## Campaign launches

Load the report save at HQ with the full v12 pack in the isolated game. Use
`Y_Key_Press` and `Y_Key_Release` to reach Mission Control. Select the extraction and
fill all three slots. For a keyboard-only test the squad screen accepts the controller
Y command while the movie's mouse flag is off. Restore that flag in the same command.
Confirm the destination **and** all three streamed packages in the travel log.

Two launches reached turn one on the variant. The first showed the three soldiers
and the operative with the array objective. The log recorded a change of soldier
in both runs. The executable, LWR package, base map, variant and three streamed
packages matched the installed files. The game's log reported that loading a bug
report copy disabled Ironman. The lab profile also had autosave off. Both runs
wrote strategy and transport data before travel, with no tactical save on entry.

Turn on autosave in the isolated profile at HQ and check the value before launch.
Use the same squad and keep the stock extraction stream and patch throughout.
Measure the interval from the log's mission start to the fast-rope level's unload.

| Run | Change from the original pack | Intro interval | Result |
| --- | --- | ---: | --- |
| G | None | 0.25 s | Fatal error during wave setup |
| H | Clear the two wind references only | 0.27 s | Saved and reached turn one |
| E | Comment out this one pack record | 6.08 s | Stock map saved and reached turn one |
| I | None | 0.26 s | Same fault as G |
| J | Substitute the variant's fast-rope intro only | 6.06 s | Variant saved and reached turn one |
| K | Repeat J | 6.13 s | Variant saved and reached turn one |

In E the game resolved the saved display name to the original Research Outpost.
In J and K the [intro writer](../../tools/bake/intro_copy.py) gave the variant the base map's
case in a new intro package and updated the package's own level actions. Only slot 0
of this record changed. The log confirmed the new intro alongside the stock extraction
and patch levels. The initial tactical save finished, Tab changed the active soldier
and the screen showed the three soldiers, operative and two-of-three objective.
These two runs used the lab's stand-in mouse and allowed six more seconds before
testing Tab. Both original failures preceded that input.

## Where both crashes occurred

Both dumps show a game-thread access violation at `XComEW.exe+0x1c00a9`, walking
the class hierarchy during an UnrealScript cast. Match the five innermost script frames
by their bytecode lengths, call sites and the cast operand in the installed game package.
From the caller inward they are `XGOvermind.Init`, `InitWaveSystem`, `XComWaveSystem.Init`,
`IsValid` and `UpdateSetEventLinks`. In each dump the script cursor in that last function
is at `0x18e` after the cast of an array element to `SeqAct_ActivateRemoteEvent`.

The event array has 34 entries. Reading the sequence objects in package order gives
one from the variant, 26 from the intro, seven from the extraction and none from the
patch. The surviving names in the dump follow that order. In G the current element at
index 1 is the intro's `SeqAct_ActivateRemoteEvent_124` (`CIN_IntroFinished`). In I it
is index 6, the intro's `SeqAct_ActivateRemoteEvent_6` (`CIN_Play_FastropeIntro`).
Both entries still have the expected instance name but an invalid class pointer.

The original name matches switch entry 11, which sets the landing location and plays
the intro. The variant falls through to `CIN_DS_Stop`. The intro unloads almost
immediately, leaving stale entries for the reinforcement script to visit. That
explains why removing the extraction level avoids the fault at the cost of the
mission. The crash precedes any logged tactical checkpoint in both runs. Autosave
affected reproduction here. What reuses the memory and when remains unproved.
The one success in H leaves the early unload in place. Neither fault involved a
wind emitter. The tests ended on turn one. The older pack remains untested here.

## Run L · Pack built by the corrected editor

Read the original records again with export 60. Research Outpost's extraction level
has 41 objects, five wave sets and one landing with the original INI unchanged.
In a separate project, keep just the extraction and move radar 0 one tile east.
Quick Build and export a replacement pack. Read the ZIP back. The shared fast-rope
intro has the variant's switch case. The edited extraction level has the moved radar.
The last slot still names the original patch.

Install only this pack in the isolated game and repeat J with autosave enabled.
The campaign loaded the variant, the shared intro, the edited level and the patch.
The intro ended 6.25 seconds after the world opened. The tactical save finished and
decoded successfully. Tab changed the selected soldier on turn one. The objective
asked for two sets of data from three arrays. The game listed four array actors in the
edited level. Radar 0 moved from X −241 to −145 with the same Y and Z.

## Record coverage

Compare the live map lines with [the pack parser](../../tools/upk/pack_lines.py).
Check the names, rewrite the streams through import, Build and Play, and remove each
named stream in turn. In both game configurations also check the mission indices of
affected maps through export, Build and replacement pack planning.

| Source | Live map lines | With bare stream names |
| --- | ---: | ---: |
| LWR 3.00.00 | 187 | 1 |
| Original Enemy Within configuration | 134 | 15 |
| Four installed packs | 193 | 1 |

All 514 records agreed on stream names. Nine EW extraction records also leave the
map name bare. Give those records indices after the previously visible records so
old projects keep their mission selections. The two spellings of Trainyard differing
only in case share a map. In both game configurations a Meld Tutorial record ends
before another quoted stream on the same line. Read only the slots inside the
record and leave the suffix intact. The checks outside Research Outpost were offline.

## Follow-up on 20 December 2026 · A second campaign

A second strategy save contains the same travel command twice. Its launch log
on LWR 3.00.00 with the community pack v9 shows the stock fast-rope intro
unloading 0.72 seconds after mission start, then a fatal error after squad
selection. The log gives no module base or call stack for the fault.

Replay that save from HQ on LWR 3.00.01 with the full v14 pack built by
Workshop 0.10.0. Turn autosave on in the lab profile. Use the first three
available soldiers and the same inputs in both runs. The original profile
setting and squad loadouts were not reproduced.

With the unmodified pack, the variant loaded the same three streams as v9.
The intro unloaded after 0.24 seconds. The HUD selected a soldier, then the
game thread hit an access violation at `XComEW.exe+0x1c00a9`, the same offset
as G and I. Neither the stock intro nor the pack's shared fast-rope intro
has a case for this variant.

For the second run, prefix just the pack's `+Maps=` line for
`URB_ResearchOutpost_EWI (Covert Extraction) |1` with a semicolon in
`XComLWRMapPacks.ini`. Verify the two configurations differ by that one byte.
Restart the game and load the same strategy save. Mission Control now resolves
the display name to the stock map. The intro lasts 5.94 seconds, the tactical
checkpoint finishes and Tab selects another soldier on turn one. The objective
still requires two sets of data from three arrays. Both tests ended before
any combat. The v9 package itself was unavailable for replay.
