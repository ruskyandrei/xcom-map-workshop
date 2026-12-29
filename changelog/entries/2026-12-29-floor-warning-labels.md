### Recorded ambiguous source names in floor warnings

[KB-230](../../KNOWN-BUGS.md#open) and
[F-1070](../../research/findings-register.md#toolchain) document a case
where [the build check](../../tools/mapmaking/build_checks.py) labels
several pieces at one pivot with the same source name. Compared all 13
warnings with the built floor members and copy records in a lit and a
quick build. Eight labels disagreed in each. Use the JSON actor identifier
and the lit manifest to identify the copy. The labeling issue remains open.
This documentation change leaves editor behavior, agent commands and
discovery unchanged. Checked with the repository suite.
