### Map pack export notes stay clear of the Project manager controls

The [Project manager](../../tools/viewer/web/manager.js) shows the export totals and a Show in folder button.
Export details counts skipped maps and notes, with the reasons, conflicting files and zip location in a
[scrollable list](../../tools/viewer/web/style.css). The [guide](../../tools/release/guide/guide.html#map-packs)
shows where to look. Only the presentation of the existing export result changed. The server still returns every
note and skipped map, and no mapmaker operation or discovery changed.

The [pack-notes browser check](../../tools/viewer/tests/browser_documents.py) reproduced the issue with a simulated
59-map export and one skipped map. It checks expansion by keyboard, access to the last note, the controls at
1280, 1024 and 800 pixels wide and a second export with no notes. Also checked the manager, pack export, guide and
repo tests. No game install was changed.
