### The All maps check reads the Invisible kind as This map has it, the invisible ladder in it

The browser check `library-all` ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) `check_library_all`)
asserts that All maps lists the made pieces of This map's kinds alike, and stopped at the Invisible kind: it asked for
This map's cover pieces (`e.cover`: Cover block and Invisible floor), and All maps lists Cover block, Invisible floor
and Invisible ladder. The invisible ladders plan's L3 (12d40333, 5 December) put the Invisible ladder in the Add
panel's Invisible kind, and brought the cover check's list up to it, not this one. The editor is right.

Now the check asks This map's entries of the kind itself (`e.kind === 'Invisible'`; the lights as before) and that
there are some, so All maps must still list exactly the kind's pieces.

Checked on a test server with a scratch cache exported today: All maps' Invisible rows read Cover block, Invisible
floor and Invisible ladder against the check's two before; `library-all` passes after (its build of a piece from
another map included).
