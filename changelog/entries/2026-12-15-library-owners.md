### Separate library donor access, indexing, exports and workers

[Library](../../tools/viewer/library.py) retains the service, saved state and public imports.
[Donors](../../tools/viewer/library_donors.py) and [descriptions](../../tools/viewer/library_records.py)
serve [index rules](../../tools/viewer/library_index.py), [scanning](../../tools/viewer/library_scan.py)
and [asset reads](../../tools/viewer/library_assets.py). [Pre-cache](../../tools/viewer/library_precache.py)
owns its worker queue. Index version 11 and piece version 15 stay in force.

Against fc440d56 the move checker matched all 75 moved functions without substitutions.
Two spawned workers scanning Bar and Police Station produced identical donor order and all 553
entries after excluding elapsed time and scan date. The 92 focused viewer checks, including
piece fingerprints, plus repo and release passed. Agent piece sources and prefab transfers
still enter through the same public names. No new cache preparation or command is required.
