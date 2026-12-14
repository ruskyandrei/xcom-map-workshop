### Clear mission script links when the build removes actors

Fixed KB-90 and removed it from [the bug register](../../KNOWN-BUGS.md).
The [native build](../../tools/bake/native_copy.py) and [grid preparation](../../tools/bake/shell.py)
use the level actor lists to find removals, including actors taken out by Clear map.
[Kismet cleanup](../../tools/bake/kismet_cut.py) runs after removals and before landing scripts
share a Skyranger. The [reader](../../tools/viewer/scene_metadata.py) checks individual targets
in mixed object lists. The build checks the written references even when the native edit reported no cuts.

The [piece](../../tools/editor/compiler.py) and [building](../../tools/editor/building_edits.py)
warnings, [inspector](../../tools/viewer/web/selection.js) and [guide](../../tools/release/guide/guide.html)
explain which links are lost. Agents find the automatic check in
[`mapmaker build --help`](../../tools/mapmaking/map_runs.py) and the
[skill](../../tools/mapmaking/skill/SKILL.md), including its [base map advice](../../tools/mapmaking/skill/references/base-map.md)
and [checklist](../../tools/mapmaking/skill/references/checklist.md).

Checked the [in-memory level](../../tools/bake/tests/test_kismet_cut.py) and
[compiler warning](../../tools/editor/tests/test_compiler.py). In an isolated workspace,
`mapmaker build audit --quick` cleared eight references on a base with triggers and effects removed.
[EXP-156](../../research/experiments/EXP-156-cleared-actor-audit.md) records the audit and successful
save reload on both Quick Build and fully baked maps for [F-399](../../research/findings-register.md).
Existing affected packages need rebuilding.
Only Frostbite Cove was checked in the game.
