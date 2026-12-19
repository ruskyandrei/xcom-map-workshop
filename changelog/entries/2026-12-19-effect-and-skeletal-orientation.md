### Construction beams and fogged civilians face the right way in the editor

[Map export 64](../../tools/viewer/export.py) and [particle draw version 9](../../tools/viewer/effects_draw.py)
keep the game's sprite axis locks. [Both sprite drawing paths](../../tools/viewer/web/effects_preview.js)
now use the locked axis in local or world space. A construction beam swivels towards the camera around
the lamp's axis and stays aimed down the trench.

[Skeletal pieces](../../tools/viewer/web/scene_pieces.js) and their [placement previews](../../tools/viewer/web/clipboard.js)
apply the [mesh's reference transform](../../tools/viewer/skeletal.py) to the skin and bones together. This
puts fogged civilians back under their webbing. [Library pictures](../../tools/viewer/web/library.js) refresh
for effects, physics props and doors. Saved poses, build output and floor listings are unchanged.

Checked the [exported lock](../../tools/viewer/tests/test_effects_draw.py), [rendered beam after a quarter turn](../../tools/viewer/tests/browser_effects.py)
and [skeletal copies, previews and bounds](../../tools/viewer/tests/skeletal_pose_test.mjs). The Bar browser
checks for skins and effects passed. On Street Construction the lamps point inwards from opposite ends
and the bodies follow their webbing in the editor. Agents get the same view through the existing
`mapmaker shots map URB_HighwayConstruction --look game --at 13,32,2 12,33,0` command, checked in a fresh
workspace. No new controls or commands. No in-game run.
