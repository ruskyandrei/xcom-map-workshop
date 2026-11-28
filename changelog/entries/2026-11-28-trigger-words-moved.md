### The Clear map window's triggers row: its words move to the pure module

A move with no change of behaviour, before the row says more (the fixes batch plan, C2): the words of the Triggers and
scripts row, made from the export's `triggerCounts`, move from the window's wiring
([clear_map.js](../../tools/viewer/web/clear_map.js)) into [clear_parts.js](../../tools/viewer/web/clear_parts.js)
(`triggerWords`), which takes the counts as its argument.

- **Checked:** `node`: [clear_parts_test.mjs](../../tools/viewer/tests/clear_parts_test.mjs) holds the words for touch
  triggers, water volumes and sight points, and none.
