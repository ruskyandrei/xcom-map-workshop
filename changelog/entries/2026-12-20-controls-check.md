### Pick a visible diagonal cover mark while the ground is loading

On the farm, before the collision data arrived, the ship's roof intercepted a click on a visible
diagonal cover mark three levels below. [Diagonal cover](../../tools/viewer/web/diagonal_wiring.js)
now checks the squares it actually drew when the surface under the pointer has no mark. The nearest
square wins. A new mark still goes on the surface under the pointer.

The [same-controls browser check](../../tools/viewer/tests/browser_controls.py) uses the
[page helper](../../tools/viewer/tests/browser_common.py) to hold back the collision response
until the first click has picked the mark. It releases the response and checks the Snap badge,
copy, undo and paste on the same map.

The same check now compares all six bounds of the original building box before and after Shift-drag.
An unconditional pass had hidden that assertion. The copy must move along X on the same floor of the
same building, and one undo must restore the original set of boxes.

The `controls` run and `diagonal` check of [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)
exercise the real pointer gestures. This changes picking in the view only. Agents already address
marks by tile as described in the [shipped skill](../../tools/mapmaking/skill/references/features.md).
The map format, commands and API are unchanged.
