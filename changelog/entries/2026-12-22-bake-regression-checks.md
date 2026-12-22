### Check lighting cache inputs and imported package identity

The [lighting cache test](../../tools/bake/tests/test_faster_bake.py) accounts for the
[worker scheduler](../../tools/bake/worker_memory.py). It chooses the worker count and reports
memory use, so edits to that module alone do not change a baked image. The check still flags
any unclassified import.

The [imported lamp test](../../tools/bake/tests/test_transplant.py) checks that the exact library
file supplied the piece, even when a case-insensitive filesystem retains the caller's spelling of
the folder. It checks the map and package names exactly and still reads the staged lamp's mesh.

The pre-merge suite exposed both assumptions. All 13 targeted bake tests and 11 map source
tests passed on rerun. Only tests changed. Editor controls, installed agent commands and
discovery are unchanged.
