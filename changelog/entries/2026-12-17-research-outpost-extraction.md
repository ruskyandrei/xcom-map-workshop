### Trace the missing Research Outpost Covert Extraction level

[EXP-168](../../research/experiments/EXP-168-research-outpost-extraction.md) compares
the campaign's command, the pack and two fresh exports. Quoting the intro and mission
names restored 41 objects, five wave sets and one landing. Build and Play also need
to recognise both names when substituting copies. Recorded
[F-415](../../research/findings-register.md#toolchain) and [KB-102](../../KNOWN-BUGS.md).
Two lab crashes with autosave enabled traced to stale fast-rope events in wave setup.
Changing just the intro restored player control twice. Omitting that pack record
also worked. All three checks kept the stock extraction level. The repository
suite passed. The older pack and later turns remain untested.

This investigation changes no editor or agent behaviour. When verifying a fix, check
the selected record's streams in the exported scene. The donor catalogue used by
[mapmaker features](../../tools/mapmaking/map_features.py) can list the extraction
objects even when the mission itself has no exported level.
