### Route the fast-rope scene to the squad's Long War landing

The [fast-rope writer](../../tools/editor/rope_intro.py) now resolves each identifiable
zone's squad frame against the installed cinematic. The [intro chain](../../tools/bake/intro_chain.py)
checks the evacuation volume, moves the rig and plays the same fast-rope event there.
Without a matching volume the original moved case still plays at the first landing.

For the installed [mapmaker intro change](../../tools/mapmaking/skill/references/missions.md),
check the compile report's `skyranger.chain` and the built manifest's `intro` stage.
The [package tests](../../tools/editor/tests/test_rope_intro.py) read both branches back,
including different heights and directions, the event and the fallback. Also checked
the mapmaker round trip and a three-zone compile through to package readback with one
alternate start. These checks cover the saved script. The game chooses a zone at run time.
