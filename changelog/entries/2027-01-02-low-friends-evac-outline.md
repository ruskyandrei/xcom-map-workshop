### Traced the missing EVAC outline in Friends in Low Places

Recorded [KB-238](../../KNOWN-BUGS.md#open) and
[F-1091](../../research/findings-register.md#map-making). Compared the original
and built map, checked the battle log and story script, and reproduced the
frame tag change in the [compiler](../../tools/editor/stream_edits.py) by
adding Data Recovery. Checked the documentation with the repo suite.
The fix and a battle check of a corrected build remain open. This diagnosis
changes no editor or agent behaviour, commands or help.
