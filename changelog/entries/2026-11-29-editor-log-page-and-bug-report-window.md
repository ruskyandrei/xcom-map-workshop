### The editor log from the page, and the Save a bug report window

The page now writes its own events into the editor log ([editor_log.js](../../tools/viewer/web/editor_log.js), its
rules in [log_rules.js](../../tools/viewer/web/log_rules.js)), posted to the server every five seconds, at once for an
error, and as the tab closes (a beacon, as plain text, which `POST /log` takes too); kept while the server restarts.
It records:

- the page (browser, graphics card, WebGL limits, screen, memory);
- each open with its steps' times and the files it fetched: a map from the page's start (layout, pieces, lights and
  effects, shaders, look), a project ([document_session.js](../../tools/viewer/web/document_session.js)), the prefab
  builder and a prefab ([builder_session.js](../../tools/viewer/web/builder_session.js)); each save with its time;
- each undo step by its name, and its undo and redo ([gizmo.js](../../tools/viewer/web/gizmo.js)): every place that
  records a step now names it (`gizmo.record({ label: ... })`, about 40 of them), and the gizmo's own are Move,
  Rotate, Scale, Align and Reset pose;
- the selection (joined over half a second), the view, the look, the tool and the floors, the dialogs opened and
  closed ([modal.js](../../tools/viewer/web/modal.js)), the hint line's notices and the banners;
- what took long: a busy step of 100 ms or more ([busy.js](../../tools/viewer/web/busy.js)), an edit hub run of 50 ms
  or more with its slow refreshes ([edit_hub.js](../../tools/viewer/web/edit_hub.js)), the browser's long tasks of
  200 ms or more with what was under way, and a frames line a minute (frame times' mean, 95th percentile and worst,
  draw calls, triangles, programs, textures, memory, the canvas, the look and the camera);
- the page's errors, unhandled promises, `console.error` and `console.warn`, and a lost WebGL context.

**Save a bug report…** (design A of the plan) is at the bottom of the **?** menu: a box for what happened, the zip's
parts ticked with their sizes, Save the zip, then Show in folder and Copy the path
([bug_report.js](../../tools/viewer/web/bug_report.js), [index.html](../../tools/viewer/web/index.html),
[style.css](../../tools/viewer/web/style.css)). The build window's **Save a bug report…** opens the same window with its
build's project ([build_play.js](../../tools/viewer/web/build_play.js)). The Settings menu's **Record in detail**
switches the log's detail until the editor restarts. perf_probe and likeness.py keep their servers' logs in their
scratch folders; take_shots.py's usage line says the same. README, GETTING-STARTED and the guide's Reporting a problem,
Settings and build window words describe the new window; ARCHITECTURE has the page modules' rows and their place in
app.js's order; the contract's section 18 has the fields as built.

- Checked: `log_rules_test.mjs` (the kinds the server's, the statistics, the queue's keeping, the files' sum, a slow
  hub run, a freeze's `during`, a busy step and an open written through the module, every undo step named), the node
  suite, `test_editor_log.py`, `test_guide.py`, and the browser check `browser_editor_log.py`
  (`browser_smoke.py --only editor-log`, headless on a test server with a scratch settings file): the page line, the
  Bar's open with its five steps and its files, a selection, Delete and its undo by name, a dialog, the error, a frames
  line with Record in detail on and off from the Settings menu, Save a bug report with the words and the log in the
  zip, Esc closing it; no folder of the test computer in the log or the zip.
- Measured (perf_probe on the Bar, 500 pieces, before and after): a frame 7.5 and 7.6 ms (shadow pass 9.1 both), a
  Game look frame 10.3 and 10.6 ms, select 29.3 and 29.1 ms, an edit event 11.4 and 11.5 ms, paste 56.9 and 57.3 ms,
  undo 28.5 and 28.9 ms, open 5.1 and 4.6 s: no change past the run's own noise.
- Fixed with it: the play's end line the server's side added ([play.py](../../tools/viewer/play.py)) named a value its
  watcher does not have, so the watcher stopped before it put the install back; `test_prefab_tests.py` found it.
- Gaps: the guide's picture of the window is not taken (update-guide); the build window's way in is not driven by a
  browser check (no build runs there), only its one line.
