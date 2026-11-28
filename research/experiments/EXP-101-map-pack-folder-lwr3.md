# EXP-101: a map pack as a folder for LWR 3, in the game

Date: 28 November 2026. Status: **played: five checks passed** ([F-172](../findings-register.md), verified). Played
unattended in the LWR v3 lab copy (LW Rebalance 3.00.00 beta 19) by the game-test skill, while the user's own LWR v3
copy, the folder Steam ran, had its game open and was never touched.

## The questions

The fixes batch plan's game check B5, only for what is new:

1. Does beta 19 read the `XComLWRMapPacks.ini` the export now writes, and find both of its maps?
2. Does Install.cmd's folder route work on a real install, taking out the same pack's old hand-copied form first?
3. Do two packs side by side, each with a `README.txt`, load together?
4. Does a battle on a pack map start from the new place, and does a save made there load?

## The pack

`B5_check v1` (pack number 0256), exported by the new `manager.pack` from copies of two projects and their last
builds, its lines read from the lab copy: `URB_Bar_X59` (EXP-59's small cover blocks, baked) as a **Replace** on
URB_Bar, `Crashed_ufo_farm` (a quick build) as an **Additional** crashed UFO on LAbductor_FarmOutskirts, one shared
landing intro `CIN_DropshipIntros_B5_check_0256` and the crash map's patch level; the ini with 2 map, 2 picture, 8
landing and 0 map info lines. The lab copy already held another pack, `Billys_Fix_Pack_V2` (90, 43, 206, 0), with a
README of its own.

## Runs

1. **Install.** The pack's old form put where 0.6.0 to 0.7.2 left it (`CookedPCConsole\B5_check`, 6 files with a
   stand-in named as its card) with `pack_test.py put --old-place`, then the zip's `Install.cmd` on the lab copy: it
   said the old copy was taken out (6 files) and installed 2 maps as `LWRMapPacks\B5_check`; the old folder was gone,
   the new one held the ini, the README and the four packages. Passed.
2. **Start-up.** `Launch.log`: `DevDlc: Found DLC dir` for both folders; B5_check's README cached, its ini merged,
   then the other pack's README and ini, and nothing going wrong after; `2 pack folder(s), 2 ini(s) read`, `looked for
   92 map file(s), 0 missing`, `merged - class defaults 4 added, 88 replaced`, `88 replaced or out-voted line(s) kept
   out of rotation`; both of B5_check's lines `the game finds it` (types 2 and 3, in rotation). No `Removing :`, no
   `does NOT find`, no `is in several packs`. Passed: two READMEs in the game's file cache are harmless.
3. **`Mutate LWRMapTest Packs`** in the battle: `Packs: 2 pack(s)`, `folder 'B5_check': 2 map line(s), 2 picture
   line(s), 8 LZ line(s), 0 map info line(s)`, both lines `used`; `Mutate LWRMapTest Info URB_Bar_X59`: a pack map that
   replaces URB_Bar, its alien density read from URB_Bar's line. Passed.
4. **The battle** started straight on `URB_Bar_X59`: `mission start (from a save False)` on URB_Bar's line with file
   `URB_Bar_X59`, then the engine streamed `CIN_DropshipIntros_B5_check_0256` (the mission-start line is written
   before the streaming, so its level list is empty on a fresh start); `214 LZ line(s) from map packs added`; no
   `Can't find file` for a file of the pack. The shot showed the Bar's car park at night with its lights, nothing black
   or pink, the squad of six. Passed.
5. **Save and load.** A soldier walked 4 tiles, quicksaved, and the save loaded: `mission start (from a save True)`
   on the same line, every unit read back, the walked soldier on his tile. `pack_test.py read` on the log with the
   pack's `pack.json`: exit 0, the folder's counts the pack's, both lines used and a mission started under the
   Replace line, fresh and from the save. Passed.

## What it settles

- F-172's fix holds in the game: the export's folder and ini, Install.cmd's folder route and its clean-up of the old
  form, two packs with READMEs side by side, and a pack map's save.
- Not reachable in a direct start, as in EXP-85: the pictures on Mission Control and squad select.
