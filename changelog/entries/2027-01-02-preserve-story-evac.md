### Kept the Friends in Low Places EVAC outline when adding EXALT

The [mission compiler](../../tools/editor/stream_edits.py) now keeps a stock
removal tag confined to the landing parts that already carried it. Added
missions can remove the remaining parts in their own levels. This also
protects grounded Skyranger parts on five layouts. Removed KB-238 from
[known bugs](../../KNOWN-BUGS.md). Rebuild the variant and re-export its pack
to update existing files.

[Compiler tests](../../tools/editor/tests/test_stream_edits.py) cover older
and current projects and ship effects. The [mission guide](../../tools/mapmaking/skill/references/missions.md)
explains the existing `mapmaker compile` report. The
[command test](../../tools/mapmaking/tests/test_map_runs.py) checks the tag
and unchanged save. No editor controls or command options changed.

[EXP-279](../../research/experiments/EXP-279-landing-removal-tags.md) covers
a Quick Build, comparison across stock and installed maps, and three lab
battles. The story regained the blue frame and Data Recovery kept only its
own landing. Covert Extraction and the other layouts were checked offline.
