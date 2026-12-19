### Tactical Preview keeps cover shields visible over scenery

The [tactical overlay](../../tools/viewer/web/tactical_overlay.js) draws the shield's backing, outline and fill
over nearby objects. The strip along the tile edge, floor shading and sight lines still pass behind scenery.
This also applies to captures from `mapmaker tactical tile` and `mapmaker tactical pair` with `--overlay`.
The commands, cover calculations and returned data are unchanged.

The [browser check](../../tools/viewer/tests/browser_tactical.py) reproduced the obstruction with a crate.
It now sees a half-filled low shield and a full highlighted high shield, with the ground strip hidden and
no shield when the target is raised. The Tactical Preview browser check on URB_Bar and the focused viewer,
Node and mapmaker tactical tests passed.
