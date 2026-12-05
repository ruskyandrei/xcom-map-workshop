### An added data recovery's or covert extraction's parts placed, counted on the Missions window and the EXALT view

The EXALT missions plan's E4 and E5, the page's side:

- The Missions window's row of an added data recovery or covert extraction is short (where its parts come from and
  where they are placed) with a chip, "n of m placed": m counts the donor's objectives (its hold areas and radar
  arrays), the operative's point and its landing; n those the project moves off where the donor's map has them (a
  stream override on the donor's level) and its landing once a zone names the donor's level.
- The EXALT view's flyout says the same count for the added mission, with a row for its landing beside the rows by
  kind and the command Points onto the map.

Where: [stream_records.js](../../tools/viewer/web/stream_records.js) `donorPlaced`,
[clear_map.js](../../tools/viewer/web/clear_map.js) (the row), [missions_panel.js](../../tools/viewer/web/missions_panel.js)
(a row's chip), [exalt_wiring.js](../../tools/viewer/web/exalt_wiring.js) (the flyout); the guide's Missions and
EXALT view sections.

Checked: [stream_records_test.mjs](../../tools/viewer/tests/stream_records_test.mjs) (the count); the node, viewer and
repo suites; the headless `exalt` check's added kind part ([browser_exalt.py](../../tools/viewer/tests/browser_exalt.py):
a covert extraction added to Bar from the Missions window, its chip at 0, the flyout's count, Points onto the map
moving the reinforcement points that stand off Bar's floor by whole tiles in one undo step, the landing and an array
placed counting 2 on the flyout and the chip).
