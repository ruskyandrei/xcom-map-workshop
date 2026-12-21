### Check saved queue records before recovery

[Queue loading](../../tools/viewer/buildqueue.py) checks the records used by startup, pruning,
status and request replay in both copies. A damaged backup alone now also requires review.
Kept the compatibility path for queues without an assets setting. Removed KB-214
([F-1024](../../research/findings-register.md#toolchain)).

[`mapmaker build`](../../tools/mapmaking/map_runs.py) reports an unreadable queue before submission.
Its help and the [checklist](../../tools/mapmaking/skill/references/checklist.md) explain recovery.
Checked invalid nested data, backup recovery and the no-submit case in the
[queue](../../tools/viewer/tests/test_buildqueue.py) and
[command tests](../../tools/mapmaking/tests/test_map_runs.py), plus atomic writes and skill text.
The checks use temporary stores and stand-in builds.
