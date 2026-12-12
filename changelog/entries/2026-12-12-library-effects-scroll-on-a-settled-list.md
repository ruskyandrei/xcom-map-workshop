### The All maps scroll check waits for the list to settle before it watches the rows

The browser check `library-effects` ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)
`check_library_effects`) scrolls All maps' list by 8 pixels and asserts that no row is taken out and put back (the
fix of 29 November that keeps rows in view where they are, so a row under the pointer keeps its hover). On a scratch
cache whose server keeps no pictures yet, it found one row taken out. The row was the farthest of the rows the list
keeps past its foot, and the scroll did not take it out: a picture still being read from the check's scroll to 400
just before put the busy row ("Reading pieces from …") up under the list, the list grew 28 pixels shorter, and
drawn again for its new height it dropped that row until the read was done ([library.js](../../tools/viewer/web/library.js)
draw, readingFrom). The editor is right (no row in view leaves); whether a read is going on at that moment depends on
the cache and the timing.

Now the check waits until no picture is being read or waits to be painted (`viewer.library.busy()`), the busy row is
down and every picture in the list's window is drawn, before it watches the rows and scrolls; its failure says
whether the list resized meanwhile or the scroll took the rows out.

Checked on a test server with a scratch cache exported today: before, the row watch saw the busy row come up 160 ms
after the scroll, the list go from 627 to 599 pixels and the row leave, then come back as the read ended; after, no
row leaves.
