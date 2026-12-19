### The asset view no longer throws when a fold's toggle comes after it closed

A fold of the asset view's panel made open queues its toggle event, and one that came after the view had closed read
the closed view's state: "Cannot read properties of null (reading 'open')" in the page's console, which failed the
browser check `asset-boxes` (the `models` run) now and then, after a model's save closed the view. The toggle now
keeps the fold's state only while the view is open ([asset_view.js](../../tools/viewer/web/asset_view.js)).

Checked with the node suite's `-k asset_view` and the browser `models` run on test servers. Nothing an agent does
changes: the page's console alone said it. Known gap: in one of the `models` runs before the fix, a box turn typed
in the Collision section was not taken within the check's ten seconds; it was not seen again, and its cause is not
known.
