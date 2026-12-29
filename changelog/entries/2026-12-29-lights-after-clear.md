### Keep lights edited in place when clearing a map

The [native build](../../tools/bake/native_copy.py) now keeps a glowing piece's moved area light
through a Pieces clear and a changed placed light through a Lights clear. Previously the clear
removed the edited actor from the level and the build stopped during verification. Unedited
lights still follow the clear rules. The verifier still checks the saved actors and their values.

Agents use the existing [map-making skill](../../tools/mapmaking/skill/SKILL.md),
`mapmaker api d.move_base` and `mapmaker build <key> --quick`. No new setting or editor
control is needed. A quick build with a Pieces clear and moved glowing pieces succeeded.
The saved package contained each moved light once at its requested position.

Both cases in the [regression test](../../tools/bake/tests/test_native_lights.py) reproduced
the failure before the fix and passed afterwards. Checked the light, clear and related compiler
tests and the repository suite. The [output comparison](../../tools/editor/tests/build_outputs.py)
matched for `bar-pieces` and `bar-clear` in both build modes, with relighting recorded only.
No in-game lighting check.
