### New map starts with an editable landing and a Skyranger intro

[New map](../../tools/viewer/new_map.py) now creates a version 2 starter with one landing
zone. The [source generator](../../tools/viewer/blank_source.py) adds the complete landing
assembly and sky. It carries the Bar's Skyranger flight to the new frame. The Abduction record uses the
first stream slot, including when the multiplayer record left an empty slot there.
[Export](../../tools/viewer/export.py) and [Build](../../tools/editor/build.py) equip older
starters in temporary copies. Their saved source, fingerprints and authored edits stay intact.
[Compile](../../tools/editor/compiler.py) requires a fresh landing export, and the
[record lookup](../../tools/viewer/map_sources.py) includes the intro for both versions.
Build names the selected dropship or fast-rope stream for the output map.

Agents can find the starter in [blank help](../../tools/mapmaking/blank_maps.py) and the
[base map guide](../../tools/mapmaking/skill/references/base-map.md). The
[workspace check](../../tools/mapmaking/tests/test_blank_workspace.py) exercised
`mapmaker blank`, `mapmaker settings show`, compile, Quick Build and transfer to a cold
workspace. [Source checks](../../tools/viewer/tests/test_new_map.py) covered the new
landing, both sky domes, the first stream slot and reopening an old export. Six offline Quick Builds on
45 by 54 tiles verified both starter versions with the default flight, fast-rope and a
moved landing with flight 04. Each built intro was read back at the expected position.
The targeted viewer, editor, mapmaking and repository checks passed. Campaign selection
and saves remain unverified.
