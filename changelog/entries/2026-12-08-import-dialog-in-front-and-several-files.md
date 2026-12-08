### The import's file dialog opens in front and takes several files

- **In front.** The file dialog of Import… (and the game folder's Browse…) could open behind the browser: its owner
  window was made topmost but never shown, and the program that opens it is not the one in front. The owner
  ([gamesetup.py](../../tools/viewer/gamesetup.py), `FRONT`) is now a window that is shown (unseen: no border, no
  size, clear) and topmost, and is made the foreground window before the dialog opens, so the dialog is above the
  browser and has the keyboard. Windows lets a program take the foreground only if it sent the last input, so one
  unassigned key is pressed and let go first. Both dialogs' scripts start with it and close it when done.
- **Several files.** The file dialog ([map_import.py](../../tools/viewer/map_import.py)) lets several `.upk` files
  be picked; `POST /maps/import/browse` answers `{files, file}` (`file` the first, as before).
- **The page** ([map_import.js](../../tools/viewer/web/map_import.js)) takes the files one after another. Of several
  picked together, a file the import step would ask nothing of (its name free, its records beside it) is imported
  without the step; one that needs a name or its missions shows the step, headed "(2 of 4)", and closing it leaves
  that file out. One closing line names the maps imported, each map's notes, the files that failed and the ones
  left out (`severalWords`). One file picked alone shows the step as before.
- The guide's line on Import… says several files can be picked.
- Checked: [test_map_import.py](../../tools/viewer/tests/test_map_import.py) (the picks a dialog can give, the
  route's answer, both scripts owned by the window brought to the front),
  [map_import_test.mjs](../../tools/viewer/tests/map_import_test.mjs) (`asks`, `severalWords`); both scripts parsed
  by PowerShell's own parser and the helper's two calls compiled; on a test server, headless, the browse route
  answered with a map pack's four maps: all four imported with no step shown and one closing line, and the
  single-file check (`browser_smoke.py --only import-map`) passes as before.
- Known gaps: the dialog itself was not opened in a check (a check opens no window on the desktop), so "in front"
  rests on the script as written, not on a look.
