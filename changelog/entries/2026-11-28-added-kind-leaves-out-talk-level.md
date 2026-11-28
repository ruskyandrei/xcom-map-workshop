### An abduction added on EXALT HQ no longer streams the raid's voice lines

An abduction (or any added mission kind) made on a map with no abduction record is made from the map's first record,
and streamed that record's mission level too. On EXALT HQ that level, `EWI_ExaltHQAssault_Stream`, is nothing but the
EXALT raid's talk, so a cleared EXALT HQ's abduction played the raid's opening line as the battle started, its
hologlobe line and the robot voice at the turns' ends (findings register F-245). The fixes batch plan's stage C1.

- **The talk rule**, a new reader: [kismet_talk.py](../../tools/viewer/kismet_talk.py). It follows each event of a
  level's script through everything it can set going (flow, sub-sequences, the remote events it fires, what reads a
  variable it writes) across every level loaded with the map, and tells an event that only speaks from one that does
  more; `talk_only_level` says whether a level holds nothing but talk. Over the install's 47 missions' levels it finds
  two: EXALT HQ's and the Temple Ship's empty one. The rule reads the level, not the map's name.
- **The records.** An added kind's record leaves out a level of its template that holds nothing but talk:
  [build.py](../../tools/editor/build.py) `talk_plan` (the rule over the install's base map, every level its records
  stream and the bomb's donor stream, read once), `talk_left_out` and `config_lines`' `leave_out`;
  [mapsini.py](../../tools/viewer/mapsini.py) `drop_streams`, the general form of `drop_patches`, takes streams out by
  name and closes the slots up. A kept raid record still streams its level, and an added bomb's own stream stays. The
  manifest's `config.leftOutStreams`, the Build's log and the package's README name what was left out. Where the
  levels can't be read the Build says so and leaves every record as before.
- **Checked:** `viewer`: [test_mapsini.py](../../tools/viewer/tests/test_mapsini.py) (EXALT HQ's raid level out of
  slot 0, the rest closed up, any case); [test_kismet_talk.py](../../tools/viewer/tests/test_kismet_talk.py) (made-up
  levels: each kind of chain, an event heard across levels, a level of talk alone, a level that can't be read whole;
  on the install, EXALT HQ's level: six events, nine lines, four sight points; with `--install`, every base map: of the
  47 missions' levels exactly the two, and none unread). `editor`: [test_build.py](../../tools/editor/tests/test_build.py)
  (`config_lines` with an added abduction and an added bomb on EXALT HQ's record and a kept raid; a Build that leaves a
  level out, its manifest, log and README, and one whose levels can't be read).
- [run_tests.py](../../tools/run_tests.py) names the new check over every map among those `--install` runs.
- **Known gaps:** not seen in the game yet (a hidden run on the LWR 3 lab copy is prepared). The rule is read from
  the install's scripts; a modded level whose script holds a class the rule does not know counts as doing more and is
  left whole.
