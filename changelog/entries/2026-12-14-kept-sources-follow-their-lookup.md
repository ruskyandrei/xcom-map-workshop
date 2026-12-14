### A kept piece source is looked up again when its preferred map is prepared or exported again (KB-85)

- [piece_sources.py](../../tools/mapmaking/piece_sources.py): a source found by its library name
  (`ctx.sources.name(name, prefer=<map>)`, `mapmaker sources resolve --prefer`) keeps in sources.json what its lookup
  read: the name, the preferred map, that map's prepared scene (map, package SHA-256, exporter version, or none when it
  was not prepared here; not read when the library has an entry of that map, which is taken) and a digest of the
  library's entries of that name, with the donor it chose. A kept source stands only while these do; otherwise it is
  looked up again. The same donor with its package unchanged keeps its parts and box (nothing asked or measured);
  another donor is read and measured anew, and a lighter placing kept for the old donor is dropped unless another
  kept source still copies it (said as a `lighter-dropped` warning, with `mapmaker sources lightest <key>` to weigh
  again). The "places none" or "not prepared here" warning comes from what the lookup read. A source kept before
  this is looked up once with a server (no new measure for the same donor); `get` asks a name's source as `name`
  does. `mapmaker sources resolve <key>` with no piece lists a source whose lookup no longer stands as `stale`.
- [map_generator.py](../../tools/mapmaking/map_generator.py): the generate answer carries the `lighter-dropped`
  warnings.
- [SKILL.md](../../tools/mapmaking/skill/SKILL.md) says a later prepare or export is seen by the next generation.
- KB-85 is out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md).

Checked: [test_piece_sources.py](../../tools/mapmaking/tests/test_piece_sources.py) `KeptAgainstFresh` holds each
kept answer, saved and read again, to a lookup with nothing kept, in donor, box and warning. Before the fix, a piece
resolved before its preferred map was prepared stayed URB_Other's XComLevelActor_7 after preparing, where a fresh
lookup gave the preferred map's own XComDestructibleActor_3; after a new export without that placing the kept source
stayed on it where a fresh lookup took XComDestructibleActor_1; and the old donor's lighter placing stayed. Now: the
unprepared-then-prepared case changes donor and box and loses the warning; prepared without a match keeps the donor
without measuring and says "places none"; another export is looked up again; a stable cache asks and measures
nothing; a lighter placing goes with its donor unless another source copies it; a source kept before this is looked
up once without a measure. `ResolveCommand` lists the looked-up source as stale after its map is prepared. The
`mapmaking` and `repo` suites pass.

Agent use: the generate answer's `lighter-dropped` warning and `mapmaker sources resolve <key>`'s `stale` warning say
what changed and the command to run; SKILL.md says when a piece is looked up again. Exercised through the `Sources`
class and `mapmaker.main` against a stand-in library and scene exports in a scratch workspace.

Known gaps: `ctx.sources.mesh(<map>, <mesh>)` keeps its source while the map's package is unchanged; a newer export of
the same package that would choose another placing is not seen (its lookup is not kept). sources.json's version is
unchanged, so lighter placings already kept are not lost.
