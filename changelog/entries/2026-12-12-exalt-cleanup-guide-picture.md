### A picture for the guide's EXALT cleanup

The [guide](../../tools/release/guide/guide.html)'s *What disappears in EXALT missions* had no picture. It has one now,
[exalt-cleanup.webp](../../tools/release/guide/shots/exalt-cleanup.webp), with its legend: the EXALT view on the Liquor
Store's covert extraction, the Views list kept open on its EXALT cleanup (the header's mission, Game rules, Show removed
objects ticked, the count of what the mission removes), and one of the map's fog pods with its alien vapour, which the
mission takes out, drawn for editing.

[take_shots.py](../../tools/release/guide/take_shots.py) takes it (`exalt_cleanup`, last in `ORDER` as it opens the
Liquor Store, its camera `CLEANUP_VIEW` on `CLEANUP_POD`), and puts the view, the tick and the landing zones back
after. Only this picture was taken; the guide's others are as they were.

Checked: taken by `take_shots.py --only exalt-cleanup` on a test server over scratch folders and looked at (the marks on
the mission picker, the setting, the tick, the count and the pod; nothing of this computer in it); the page
photographed there by `guide_tools.py look`; the viewer suite's guide tests, the release and repo suites. The last
release's zip still has the earlier guide.
