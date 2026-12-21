### Compare build logs across runs with different timings

The [Build recorder](../../tools/editor/tests/build_outputs.py) now masks the numeric stage
durations and each tool's and phase's elapsed and CPU times under `phaseTimes` in
`build-log.json`. The log hash still covers names, counts, completion, exit codes and every
attempt. The [recorder tests](../../tools/editor/tests/test_record_tools.py) also check that
identical field names outside the log remain visible. The regression failed before the fix
and all 13 recorder tests passed afterward.

Across the 16 named inputs the original comparison found matching bytes for all 110 package
files and matching decoded content for 78 game packages. Only the 32 private log hashes
differed. Separate retained runs of `bar-groups` showed just timing differences. Rechecking
those logs with the new masks gave identical quick and simulated baked records. Earlier
recordings store only hashes of these logs, so a new comparison needs fresh recordings.
This changes a repository test tool. Installed commands and agent discovery are unchanged.
