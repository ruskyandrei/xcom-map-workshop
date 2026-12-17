### Open the saved project alongside its map

[Scene startup](../../tools/viewer/web/app.js) now starts [one project read](../../tools/viewer/web/project_open.js)
with the layout. A matching saved document can begin loading other maps' templates while base pieces
load. [Restoring edits](../../tools/viewer/web/document_state.js) uses that work once. The
[document session](../../tools/viewer/web/document_session.js) retains the revision, notices and
recovery checks. The loading overlay and input guard stay in place until the saved view is drawn.
[Game lighting](../../tools/viewer/web/game_look.js) still samples the original parts first.
A saved open now has one log event with the combined time and requests, plus the project read time.

Checked all readable version numbers, failed and delayed reads, malformed edits and changed sources
in [the opening tests](../../tools/viewer/tests/project_open_test.mjs). Compared an existing partial
clear and a smaller earlier-schema document with the previous page in isolated stores. The saved
state, placements, camera and carried records agreed. Checked browser project recovery and the editor
log. The existing [mapmaker page](../../tools/mapmaking/page_runner.py) uses the same readiness
signal. `mapmaker shots top` returned all five views of a reopened imported project without changing
the saved document. No new controls, command options or save format. First-time package and donor
preparation can still be expensive. No game test.
