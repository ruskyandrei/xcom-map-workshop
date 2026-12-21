### Distinguish the intro's continuous rain from placed water effects

The [weather guide](../../tools/mapmaking/skill/references/light-weather.md#weather) now explains why
the placeable effects list misses the intro's weather and what to check under a roof. Agents find the
guide through the shipped map-making skill. Existing library commands still find wet surface pieces.
This corrects guidance only. There is no new command or change to map output.

Checked the active intro controller, volume, storm setting and opacity in the local game package
and the rain and splash references in the controller defaults. The skill text tests and repository
checks passed. No live battle was run.
