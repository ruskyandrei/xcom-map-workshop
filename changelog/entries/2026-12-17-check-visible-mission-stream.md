### Check streamed pieces even when the first mission has none

The [mission browser check](../../tools/viewer/tests/browser_mission.py) now remembers the first
mission with a visible streamed object. It checks that object and returns to the default mission.
This lets it exercise the group move and undo on maps that show only patch helpers at first.

Ran the targeted streams check on a freshly exported Office Paper. The original check skipped
the piece inspection. The revised check exercised the second mission, including the objective
group move and undo, with no skips or page errors. The repository checks passed. A map with
no visible streamed object still needs a different fixture for this check. Only test selection
changed, so installed editor and agent behaviour and discovery are unchanged.
