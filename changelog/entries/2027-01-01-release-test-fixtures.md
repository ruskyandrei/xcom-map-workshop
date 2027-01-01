### Stabilise the queue options test and match the Meld warning

The [package options test](../../tools/viewer/tests/test_buildqueue.py) waits for the first
build to start before adding a duplicate. This keeps the queue revision stable while the
stand-in waits. The conflict must specifically report `queue-options`. Previously a stale
revision could interrupt the duplicate request or satisfy the status check for the wrong reason.

Updated one [recorded warning](../../tools/editor/tests/spawn_edit_cases.json) to match the
[Meld check](../../tools/editor/mission_edits.py) for solid pieces. Comparing the recorded
case against the compiler confirmed the message was the only difference.

The pre-release run exposed both failures. All 33 queue tests and the editor and repository
checks passed after the corrections. These changes affect test code and expected text only.
The installed editor and agent interfaces are unchanged.
