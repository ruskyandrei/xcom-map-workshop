### Remember the Normal view switches across maps and prefabs

[Remember Snap and view settings](../../tools/viewer/web/index.html) now captures Lights,
Floor boxes and Effects and sounds when ticked and saves later switch changes.
[Opening a scene](../../tools/viewer/web/app.js) restores the [switches](../../tools/viewer/web/views.js)
before drawing the layers. Automatic reveals leave the preference alone. Spawn points and
Landing zones still save independently. See [Settings](../../tools/release/guide/guide.html#settings).

The [browser regression](../../tools/viewer/tests/browser_documents.py) failed before the
change and passed on URB_Bar and in the prefab editor. It checks marker visibility, opt-in,
individual changes and opt-out. Also checked a second map, unsupported scenes, blocked
storage, menu widths from 800 to 1280 pixels, page names, guide, skill texts and repo.
These choices belong to the user's browser. The [shipped skill](../../tools/mapmaking/skill/references/in-the-game.md)
explains why they leave projects and [mapmaker pictures](../../tools/mapmaking/map_pictures.py)
unchanged. Agents still use the picture command's own options.
