### The Open window no longer calls a map Ready when opening it re-exports it

- A map whose export is older than the editor's exporter (`/maps.json`'s `outdated`: the editor was updated since the
  map was prepared) read **Ready** in the Open window's Maps side, yet opening it re-exported it first (about half a
  minute). It now reads **Re-export ≈ 30 s**, ahead of Checked in game too, as a map never exported reads First open:
  [map_browser.js](../../tools/viewer/web/map_browser.js).
- Prepared only and the footer's prepared count take only the maps that open at once; the footer adds how many are
  left to re-export (`… · 4 prepared · 36 to re-export`). The checkbox's tip says so:
  [index.html](../../tools/viewer/web/index.html).
- Open on such a map says **Re-export and open** and exports it again in the window, with its progress
  (`POST /maps/<id>/export` with `{"prepare": true}`), then opens it, instead of loading the older export and
  re-exporting it from the Prepare dialog. The open map, re-exported this way, opens again as it is (address, project
  and mission kept), as the Prepare dialog's re-export does: [map_menu.js](../../tools/viewer/web/map_menu.js).
- A re-export that fails says why, and Open then opens the older export; the page's Prepare dialog then waits for a
  click rather than trying again at once (the tab's mark that [prepare.js](../../tools/viewer/web/prepare.js) reads).
- The guide's Open window legend and the viewer README say the new state:
  [guide.html](../../tools/release/guide/guide.html), [README](../../tools/viewer/README.md).
- Checked: [browser_maps_smoke.py](../../tools/viewer/tests/browser_maps_smoke.py)'s new outdated check (Temple Ship
  marked outdated by a stood-in map list: its state, the count, Prepared only, the re-export posted with prepare and
  the map opened with no Prepare dialog; and a failed re-export opening the older export with Prepare waiting) passes
  on a test server serving a scratch cache of the Bar and Temple Ship; the `repo` and `node` suites pass. The main
  server's list read in a browser: 36 of its 40 exported maps read Re-export, 4 Ready.
