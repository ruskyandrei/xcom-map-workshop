### The EXALT view's small words: an array's panel title without a count, the Size button's tip on a view's things

- A radar array's panel title no longer counts it in the level's order ("Radar array 3 of 4" beside its "Array 2"):
  it reads "Radar array, <mission>", its number being the panel's
  ([spawns_view.js](../../tools/viewer/web/spawns_view.js) `titleOf`).
- The dimmed Size button's tip, with a thing of a view picked (a hold area, a landing zone), says what H says: what is
  picked in this view keeps its own handles, where it said it isn't sized
  ([navigation.js](../../tools/viewer/web/navigation.js)).

Checked with the node suite (a case for an array's title in
[spawns_view_test.mjs](../../tools/viewer/tests/spawns_view_test.mjs)) and the repo suite.
