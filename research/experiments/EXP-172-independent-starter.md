# EXP-172 · Independent mission records on a local starter

17 December 2026 · [F-416](../findings-register.md) · Offline with Long War Rebalance

[EXP-170](EXP-170-reusable-stage.md) tested a smaller live actor list on the multiplayer blank stage.
This trial checked whether that stage could be the source of a normal editable project and keep its own
mission identity after a build. The game install supplied inputs. The projects, caches and output were
disposable.

## Source and copy

[The generator](../../tools/viewer/blank_source.py) begins with the local blank stage and uses the
existing stage builder for ground and deployment. It removes the known surplus actors from the live list
and checks every floor reference. It keeps the package tables and export indices. The saved project
describes how to reproduce its source and records the resulting package SHA-256.

All combinations of 45, 54 and 63 tiles on each horizontal axis passed creation and catalogue registration
at 12 levels. Each starter had six distinct soldier starts, four cursor volumes, one directional light and
one floor tile per horizontal cell at level zero. Repeating the 63 × 63 recipe in a fresh workspace gave
the same package digest. A missing package with a matching sidecar could be regenerated. A changed input
or conflicting package was refused.

## Build and readback

* On a 45 × 45 starter, add the Research Outpost crate `XComDestructibleActor_162`. The baked Build
  lit three components and skipped none. Two textures held 43,008 bytes of lighting. The output package
  was 6,225,394 bytes. A new export showed 27 objects instead of 26, including the destructible, plus
  one light and a single Abduction mission.
* Both the campaign and pack planners emitted one active record with family `BakedPier` and display
  `BakedPier (East Quay, Abduction) |0`. Both refused Replace. A separate renamed independent import
  kept one suffix and changed the family to its allocated name.
* For a control with landing data, compare Quick Builds of Office Paper with identical Abduction and
  Terror selections. Switching from Variant to Independent kept the map and both intro packages
  byte-identical. The generated family and display names changed. Five landing lines remained and
  the optional MiniMods suggestions were absent by default.

## Repeatable checks and limits

Run `python -B tools/run_tests.py --pre-release viewer mapmaking -k test_new_map -k test_blank_workspace`
on an editor setup with the local game. The [source tests](../../tools/viewer/tests/test_new_map.py)
verify generation, failure and readback. The [workspace tests](../../tools/mapmaking/tests/test_blank_workspace.py)
check the received recipe and digest. [The browser check](../../tools/viewer/tests/browser_new_map.py)
covers creating a project, Reset, Undo and saving another copy. Use disposable projects for the
browser check. The crate and Office Paper comparisons above were separate manual offline checks.

The starter has no landing intro. No battle or campaign was launched. This establishes package,
editor and record behaviour only. F-416 remains open for deployment, enemy placement, campaign
selection, mission completion and save recovery. The plain Enemy Within record check used fixtures.
