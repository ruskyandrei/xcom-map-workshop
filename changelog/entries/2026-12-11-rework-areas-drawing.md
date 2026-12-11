### The rework areas' dashed lines and label moved into a module of their own

A move, nothing else changed: the Diagonal cover view's dashed lines of the battle's rework areas and the texture of
a level's label for them now come from a small module, so the Patches view (Part C of the patch levels plan) can draw
its areas the same way ([rework_draw.js](../../tools/viewer/web/rework_draw.js) `reworkLines` and `labelTexture`,
used by [diagonal_wiring.js](../../tools/viewer/web/diagonal_wiring.js)); [ARCHITECTURE.md](../../ARCHITECTURE.md)
names it in the Diagonal cover view's row.

Checked with the `viewer` and `repo` suites and the `diagonal` browser check.
