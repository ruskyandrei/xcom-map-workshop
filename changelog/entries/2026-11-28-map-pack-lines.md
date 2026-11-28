### A map pack's lines as text: the pack's XComLWRMapPacks.ini written and read

Stage B1 of the fixes batch plan (map packs for LWR 3.00.00 beta 18 and later, which read a pack from a folder in
`CookedPCConsole\LWRMapPacks` with its lines in `XComLWRMapPacks.ini`, no longer from a card). Nothing a user sees
changes yet: the export still writes the card until stage B2.

- **One home for a pack's lines**, [pack_lines.py](../../tools/upk/pack_lines.py) (the text side of the old
  `pack_card.py`, renamed): the line parser and the typed check as they were, with the card's wording taken out of
  their messages (`LineError` in place of `CardError`), and new:
  - `check_lines(lines)`: the typed check without making card bytes, so a line the game could not read still leaves
    its project out of a pack with why (review finding 44);
  - `ini_text(groups, title, notes)`: the pack's ini as bytes: the section line, a comment naming the pack, then each
    map's lines together under a comment naming the map (its Maps lines, then Pictures, LZArray, MapInfo, the order of
    LWR's guide), each with its `+` and its spacing as given; CRLF, Latin-1 lines and ASCII comments, no byte order
    mark, a final line end; a line or comment with a line break, or a line of no kind LWR reads, refused;
  - `read_ini(data)`: the lines back, with the problems that make the game read none or lose some (a byte order mark,
    a first line other than `[XComMutator.LWRMapPacks]`, a line with no `+`, a line that can't be read, another
    section);
  - `map_text(fields)`: a map line's text from its fields (for the lab's first-mission pack, stage B4).
- **The card's writer and reader** stay, on these lines, in a shortened [pack_card.py](../../tools/upk/pack_card.py)
  until stage B2 takes the card out of the export; [manager.py](../../tools/viewer/manager.py) takes its lines'
  parse and check from `pack_lines`.
- **A tiny package for two tests**: `tiny_package` in [viewer_fixtures.py](../../tools/viewer/tests/viewer_fixtures.py)
  stands in for the card that [test_damaged_inputs.py](../../tools/viewer/tests/test_damaged_inputs.py) and
  [test_package_lifetime.py](../../tools/viewer/tests/test_package_lifetime.py) used as a small valid package.
- [ARCHITECTURE.md](../../ARCHITECTURE.md): a row for map packs in section 2's table.
- **Checked:** [test_pack_lines.py](../../tools/upk/tests/test_pack_lines.py) (the `upk` suite): the parser and the
  typed check (their tests moved from the card's), `map_text` read back, `ini_text` byte for byte, a line's spacing
  and `+` kept, what the ini can't hold refused, `read_ini` and each of its problems, LWR's guide's full example
  read, checked and written again with the same lines; with an LWR install, every map and landing line through the
  check. Behind `XCOM_MAP_PACKS` (a game's `LWRMapPacks` folder, else the configured install's; listed in
  [run_tests.py](../../tools/run_tests.py)'s environment): each installed pack's
  ini with no problem, its lines through `ini_text` byte for byte its `+` lines. Run on the LWR v3 lab copy's pack,
  the one the game read in the first beta 18 run (90 map, 43 picture, 206 landing lines): every line the same.
  `viewer` (the pack tests, the twin constants, the two tests on the tiny package) and `editor -k told`.
