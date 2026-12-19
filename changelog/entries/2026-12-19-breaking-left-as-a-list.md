### The Breaking section's "what is left" is one list beside Play, as the mock draws it

The asset view's Breaking section ([asset_breaking.js](../../tools/viewer/web/asset_breaking.js)) chose what a
breaking model leaves with three buttons on a row of their own; it is now one list (Stays whole, Breaks and leaves
nothing, Breaks and leaves a wreck) with Play beside it, as mock design 7A has it, which keeps the section a row
shorter at 800 pixels. Choosing "leaves a wreck" opens the pop-over of models, and the list says it once one is
picked; a model that is another's wreck has its two breaking choices greyed with the reason as their tip. "Line it
up (Shift+K)", the Wreck view's way in from the section, moved under the wreck's row. The stylesheet's rules for the
three buttons went ([style.css](../../tools/viewer/web/style.css)).

Checked: the browser check [browser_breaking.py](../../tools/viewer/tests/browser_breaking.py) follows (the list's
choice opening the pop-over, its value once a wreck is picked, its options greyed on a model that is a wreck), run
again with `browser_smoke.py --only breaking`.

Agent use: none changes; the hooks (`viewer.assetView.info().breaking.left`) and `mapmaker shots asset <id>` read the
same.
