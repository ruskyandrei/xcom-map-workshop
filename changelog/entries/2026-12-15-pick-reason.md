### Distinguish plain piece picks from edits

[Selection](../../tools/viewer/web/selection.js) marks plain picks and deselection for the
[edit hub](../../tools/viewer/web/edit_hub.js). [Nested refreshes](../../tools/viewer/web/app.js),
active drags and command reselections keep full edit behaviour. The hub skips world texture,
cutaway and prefab list reconstruction on a pick. [Hub tests](../../tools/viewer/tests/edit_hub_test.mjs)
check the ordered listeners, STOP and the next full edit. Page name checking reports the seven
existing findings outside these files. Interactive picking has no installed command or data change.
