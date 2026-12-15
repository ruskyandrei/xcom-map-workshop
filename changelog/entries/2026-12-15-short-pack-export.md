### Keep pack export accessible with expanded notes in short windows

[Short-window spacing](../../tools/viewer/web/style.css) gives the selected projects a scrollable
share of the remaining height. With a queue the dialog can scroll as a unit.
[Pack checks](../../tools/viewer/tests/browser_documents.py) reproduced KB-101 at 800 × 600 on the previous
layout and now require the whole button, both lists, keyboard access, the last long note, skipped map
and a fresh result. The isolated check passed for new and saved packs at three sizes with normal and
enlarged text. The folder browser test and documents run passed. Retire KB-101 and update F-411 at merge.
This changes the dialog alone. Pack responses, permissions and installed inspection commands are unchanged.
