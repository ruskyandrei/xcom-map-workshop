### Use the catalogue's generation pattern when pruning cached maps

[Pruning](../../tools/viewer/prune.py) now imports the [catalogue's](../../tools/viewer/catalogue.py)
generation pattern alongside its check for usable scenes. Piece folders retain their own
pattern. The previous and current generation patterns match exactly. All nine pruning
functions matched in the [move checker](../../tools/repo/moved_code.py) after accounting for
the relocated import.

Passed 28 [pruning](../../tools/viewer/tests/test_prune.py), [catalogue](../../tools/viewer/tests/test_catalogue.py)
and [export](../../tools/viewer/tests/test_export_freshness.py) tests. The dry run and actual
prune reported the same folders and bytes in a scratch cache. A separate direct CLI dry run
from outside the repository left both generations intact. Selection rules and the agent's
existing map preparation commands are unchanged.
