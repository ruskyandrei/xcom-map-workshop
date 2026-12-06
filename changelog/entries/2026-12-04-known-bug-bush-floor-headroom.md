### Known bug: a copied bush under another copy is warned of as a floor without standing room

The made shells S8 high ground's dressing raised 40 floor-headroom warnings. Each was about a thin bush, fern or
rubble pile at a foot with a crest bush's box hanging over its tile middle. The compiler takes every copy 40 or less
high as a floor unless a flag edit turns its floor off, and never reads the donor's flags. The game gives these
pieces no floor: `bPathColliding` is off, and their Floor role is off.

- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-55, with the workaround (read it as a note for such pieces, or keep the
  higher piece's box off the lower one's tile middles).
- [findings-register.md](../../research/findings-register.md): F-314, with the cause in
  `floor_edits.added_floors` and the page's `selection.js`, and the fix to make: read the donor's floor role for a copy
  with no flag edit, in both.

Checked: the compile reports of the high ground's second version, the donors' piece flags in the map's export, and
the tile build's floor line (`tile_build.find_floor`). Not fixed; the high ground's generator keeps its dressing clear
of the rule.
