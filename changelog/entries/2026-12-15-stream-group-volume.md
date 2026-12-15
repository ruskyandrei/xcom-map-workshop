### Pick the hold area for the whole-group movement check

[Streams](../../tools/viewer/tests/browser_mission.py) now picks the hold volume when checking
that every group member moves. A capture point moves only with its camera inside that volume,
as the [EXALT check](../../tools/viewer/tests/browser_exalt.py) verifies separately.

With the streamed mission first in a disposable Police Station export, both the original runner
and the split case expected three overrides from the point and received two. The volume produced
all three and one undo restored the group. Repo and the isolated streams check passed. Only the
test target changed. Editor and installed agent controls are unchanged.
