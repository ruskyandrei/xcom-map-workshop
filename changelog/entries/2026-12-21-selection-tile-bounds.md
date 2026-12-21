### Bound the tile checks for a large selection

[Tile coverage](../../tools/viewer/web/view_layout.js) tests each projected outline inside
its own tile bounds. A filled tile takes priority over an edge from another piece. The full
range limit, tile order, floor height and continuous positions are unchanged. This is a
view-only calculation, so the installed mapmaker commands and document format stay the same.

[Node cases](../../tools/viewer/tests/view_layout_test.mjs) cover exact and fractional
boundaries, overlapping and widely separated pieces, negative prefab positions, hidden
children and transforms. The [browser grid checks](../../tools/viewer/tests/browser_view.py),
page names and repository checks passed. On scratch copies of Bar and Slaughterhouse,
432 comparisons with the previous function matched, including order. In one headless run
with 31 samples per map after warm-up, 500 requested pieces took a median 67 and 33 ms
through the next draw respectively, with 95th percentiles of 77 and 34 ms. These figures
depend on the view and machine. No game run.
