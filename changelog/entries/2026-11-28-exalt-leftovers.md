### An added kind on a map without an abduction takes none of its template's name; what makes EXALT HQ EXALT, read

The rest of the fixes batch plan's Part C (stage C4), after the added kinds' talk level (C1) and the clear's talk
(C2, C3).

- **Display names.** An added kind made from a record of another mission (on the eight maps with no abduction record:
  EXALT HQ, the Temple Ship, base defence, the Research Outpost, Commercial Alley, the tutorial maps) took that record's
  words into its display name: "<variant> (Exalt Headquarters Assault, Abduction)", in which Long War reads "Exalt
  Headquarters Assault" to give EXALT's leaders the raid's levels. It now takes none: "<variant> (Abduction) |0"
  ([build.py](../../tools/editor/build.py) `config_lines`). An added kind on a map with an abduction record, and every
  kept record, keep their words.
- **The note of a map known by its name** ([missions.py](../../tools/viewer/missions.py) `NAMED_MAPS`): EXALT HQ's
  says what was read (its buildings kept revealed by its record's whole display name in a campaign; Long War's leader
  levels by the words in it, which a kept raid record keeps and an added kind's does not).
- **Findings register F-247:** Long War tells an EXALT battle by its mission type, never by its map; its start-up save
  and reload is gone since LWR 3 beta 18; the fast-rope intro is the map's landing and `CIN_Exalt` the EXALT units'
  cameras. The "Enable saving: always on" of EXALT kinds is left as it is. A reported save that never ends on a cleared
  EXALT HQ is not explained (Long War's reset of a hung alien turn saves on any map): it is
  [KNOWN-BUGS.md](../../KNOWN-BUGS.md) KB-36, with its workaround (tick Enable saving).
- **The guide** ([guide.html](../../tools/release/guide/guide.html)): Clear map's Triggers and scripts item says the
  map's voice lines go, a spot whose sighting starts the mission stays, and in a kept mission's level what only speaks
  goes and its script stays; Missions says what an added kind is made from on a map without an abduction. Its pictures
  are not taken again.
- **Checked:** `editor`: [test_build.py](../../tools/editor/tests/test_build.py) (the display names of an added
  abduction, bomb and UFO on EXALT HQ's raid record, and the kept raid's); the suites `editor`, `viewer -k missions`.
