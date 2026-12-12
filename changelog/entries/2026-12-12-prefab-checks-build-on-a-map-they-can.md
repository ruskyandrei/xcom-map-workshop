### The prefab checks place and build in a map a Build can use

The browser check `prefab-effects` (the `whole` run of `browser_smoke.py --all`) builds its prefab in "another
map", the first ready map but its own on `/maps.json`. On a cache that an earlier `--all`'s `imports` run had written
into, that was `Bar_Import_<run>`: the map `import-map` imported, opened (exported into the shared cache) and took
out again. Taking a map out keeps its exports (`map_import.remove`), and a server whose imported maps are another
folder (each run's are a scratch folder of its own) lists the export as ready though neither the install nor its
imported maps have the map, so the Build stopped with "the game install has no … and the imported maps have none
either". The editor is right; the check picked a map nothing can build. Met since `import-map` (the import a map
plan, 8 December) on any cache an `imports` run had used before.

Now both prefab checks (`prefabs`, `prefab-effects`;
[browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)) take another map only among those a Build can use
(`buildable`): ready and current, and the install's (each of its maps has a mission) or an imported one.

Checked: `--all --runs whole` on a cache holding such an export (a scratch cache that an `imports` run had used)
failed at `prefab-effects` as above before and passes after.
