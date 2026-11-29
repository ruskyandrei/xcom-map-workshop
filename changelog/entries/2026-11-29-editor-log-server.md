### The editor log, the server's side, and the bug report's zip

The editor server now keeps a log for bug reports: one file per start, `editor-<date>-<time>.jsonl` in
`Documents\XCOM Map Workshop\logs` beside the settings file (the last 20, at most 30 days and 200 MB; a file stops at
50 MB but for errors, jobs and marks). [editor_log.py](../../tools/viewer/editor_log.py) writes it behind one lock,
every text through the folder scrubber, so no folder of the computer is in it. The server writes:

- its requests ([viewer.py](../../tools/viewer/viewer.py) `Handler.answer` times each one): one that changed
  something, failed (with the refusal's words) or took half a second or more is written, the quick reads are counted
  by route in a line a minute, with the server's memory and CPU time;
- its jobs, started and ended with their time and result: map exports ([exports.py](../../tools/viewer/exports.py)),
  the library scan ([library.py](../../tools/viewer/library.py)), Cache everything
  ([precache.py](../../tools/viewer/precache.py)), builds with their stages ([builds.py](../../tools/viewer/builds.py)),
  Play in game ([play.py](../../tools/viewer/play.py)) and a change of the game install;
- a route's or a thread's failure with its traceback (still shown in the server's window), and every line the server
  prints;
- the page's own events, posted to `POST /log` (at most 500 events and 1 MB a post, known kinds only).

`GET /log.json` and `POST /log/detail {on}` give and switch Record in detail (every request written), until the
server stops. `serve --logs <folder>` and `--no-log` for test servers; a test server given a scratch settings file
writes beside it. `python tools/viewer/editor_log.py read <log or report>` prints the system, the user's words, each
error with the events before it, the slowest steps and the minute lines.

Save a bug report ([bug_report.py](../../tools/viewer/bug_report.py), `GET /bug-report.json`, `POST /bug-report`,
`POST /bug-report/reveal`) zips the user's words, this session's log and the one before, the settings with the Game
install and checks results, the open project as saved with its newest draft, and its last build's files, into
`Documents\XCOM Map Workshop\bug reports\bug-report-<date>-<time>.zip`, every text scrubbed and the zip under 9.5 MB
(a long log keeps its first line and its newest part; the largest build files are left out first, and said). The
build window's Save a bug report makes that zip now: its builds-folder zip (`<variant>-report.zip`,
`POST /projects/<id>/report`) is gone, and `BuildRunner.report` became `report_files`, the build's files the report
takes. The log's form is [research/editor-contracts.md](../../research/editor-contracts.md) section 18; ARCHITECTURE
has the two modules' rows.

- Checked: `test_editor_log.py` (lines from eight threads whole, the tidy by count, age and size, the cap, the request
  rules, the page's posts, the copy of what is printed, start and stop putting the streams back, a thread's failure,
  the routes, a failing route's traceback written once, the reader on a log and a zip), `test_bug_report.py` (the
  parts, every file of the zip with no folder of the test computer in it, the budget, a log cut to fit, bad requests,
  Explorer only for a report), `test_builds.py` and `test_server_guard.py`.
- Gaps: the page's side (its events, the Save a bug report window) comes next; the guide, README and getting-started
  still describe the builds-folder zip until then.
