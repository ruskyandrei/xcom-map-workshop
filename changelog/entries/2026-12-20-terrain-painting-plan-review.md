### Reviewed terrain painting against the current editor

Updated the private plan to use the existing [material zones](../../tools/bake/made_zones.py)
and [picture materials](../../tools/bake/material_pictures.py). It now checks a New map whose
only edit is paint, shared floor slots, recovery, and brush wear after the
[wood cleanup](../../tools/bake/frac_walls.py).

[EXP-214](../../research/experiments/EXP-214-ground-paint-control.md) and
[F-1005](../../research/findings-register.md) record the offline mesh and preview readback.
Checked the example, links and size estimates, the ground, catalogue and preview tests, and the
repository and ledger checks. The brush, package tests and battle checks remain future work.
This review changes no installed behaviour or agent discovery. The plan pairs future edits with
[mapmaker](../../tools/mapmaking/mapmaker.py) help, workspace operations and readback tests.
