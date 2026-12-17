### Added independent mission names and experimental New map to mapmaker

Agents can find both workflows in the [installed skill](../../tools/mapmaking/skill/SKILL.md)
and its [base map guide](../../tools/mapmaking/skill/references/base-map.md).
Use [settings identity](../../tools/mapmaking/identity_settings.py) with `--preview` to review the
game family, names, linked missions and blockers. [Settings show](../../tools/mapmaking/map_settings.py)
and [the project inspection and review commands](../../tools/mapmaking/project_edits.py) expose
the same rules. The [diff](../../tools/mapmaking/patch_ops.py) and
[compile and build results](../../tools/mapmaking/map_runs.py) identify the policy.
A workspace edit keeps the generator's starter in step. Fetched maps keep changes in their working
copy. [Generators](../../tools/mapmaking/map_generator.py) can inherit the policy or supply a complete
one through [mapmaker api d.set](../../tools/mapmaking/map_doc.py).

[mapmaker blank](../../tools/mapmaking/blank_maps.py) uses the editor's experimental flat Abduction
starter. Preview checks names and inputs without saving. Creation can resume after a lost reply or
interrupted workspace write. [mapmaker new](../../tools/mapmaking/page_steps.py) keeps its existing
source choices. [Needs](../../tools/mapmaking/project_needs.py) and
[fetch](../../tools/mapmaking/editor_reads.py) check the recipe and local game files.
[mapmaker prepare --blank](../../tools/mapmaking/game_scene.py) restores the starting package and
export. [Transfers](../../tools/mapmaking/project_patch.py) check the receiving editor's projected
records before a confirmed write. Upgrade saves an older generator starter through the editor page
separately so generated pieces never become base pieces.

Checked [identity and retry behaviour](../../tools/mapmaking/tests/test_identity_settings.py),
[the generator API](../../tools/mapmaking/tests/test_map_doc.py), targeted mapmaking, release and
repository checks, and [the real two-editor trial](../../tools/mapmaking/tests/test_blank_workspace.py)
with `python -B tools/run_tests.py mapmaking --pre-release -k test_blank_workspace`. Disposable
workspaces exercised a schema 20 upgrade, generation, a Quick Build, interrupted creation, rejected
and confirmed transfers, and a cold reconstruction with the same source digest. A separate
`mapmaker shots top` check returned five views. Tested on a local Long War Rebalance install.
No game launch, campaign play, save compatibility or plain Enemy Within trial.
