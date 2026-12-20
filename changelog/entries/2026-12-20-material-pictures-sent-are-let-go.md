### Pictures sent for a material are let go when nothing keeps them, and the limits are said

Fixes KB-191. More pictures dropped together than the server reads at once (12) were all sent, then refused, and
left waiting on the server; so was a batch whose reading failed. They filled the server's 24 places for pictures
waiting, and every later picture was refused with words about files to import, with no draft open to cancel.

- [material_view.js](../../tools/viewer/web/material_view.js): more pictures than the server reads together are
  refused before any is sent, the limit said (`batchRefusal` in
  [material_view_rules.js](../../tools/viewer/web/material_view_rules.js), its `PICTURES_AT_ONCE`); one `letGo` lets
  go what was sent on every way out: a batch that fails to send or to be read, a picture no role takes (at once, its
  reading still shown), a picture refused or failing on its slot, a document replaced by its saved revision or by
  another material (after a save, the pictures the save did not send, such as one replaced since), Close, and the
  page going (`pagehide`, sent with `keepalive`: [asset_api.js](../../tools/viewer/web/asset_api.js) `dropPicture`;
  not when the page only goes into the back-forward cache, from which it can come back with the material open).
- [material_writes.py](../../tools/viewer/material_writes.py): the most read together is `READING_MOST`; more is a
  400 `limit-pictures` with `limit`, `found` and a remedy. [asset_writes.py](../../tools/viewer/asset_writes.py)
  `receive`: a full pile of pictures says so in a picture's words, with its `limit` and what to do (save or close the
  material open; a picture left six hours is let go). The contracts' section 27i and ARCHITECTURE.md's material view
  row say what is let go when.

Checked first in a headless browser on the unfixed page (a scratch server on a test port): 13 pictures dropped
together were all sent and left waiting, the banner quoting the request's own words; a failed reading of two left
both waiting; nine more filled the pile, and the next was refused with "24 files are waiting to be imported already".
The `material-view` browser check's new part does the same on the page (sending nothing for 13, the limit said; a
reading refused by the check's route letting go both pictures; a draft's left-out picture let go at once and its
colour on Discard). The findings register's F-951 lists every way out that left pictures waiting. The viewer suite's `test_material_writes`
`test_the_limits_on_pictures_are_the_pages_and_said` holds the page's number equal to the server's and within the
pile, and the refusals' codes and words; `material_view_test.mjs` the page's words. Both failed before the fix.

Agent use: no `mapmaker` command sends pictures through these routes (`mapmaker asset new material` reads the files
itself), so no agent behaviour changes; the limit and its refusal are in the contracts for any client.
