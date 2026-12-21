### Size the lighting pool after preparing the scene

[Relighting](../../tools/bake/relight.py) now samples available memory before starting workers.
The [pool calculation](../../tools/bake/worker_memory.py) reserves a quarter of available physical
memory and Windows commit headroom, allowing 3 GiB per worker from the remainder. It falls back to
at most two workers without readings. This is an estimate. The parent can still run short of memory.
The existing `--jobs` overrides the automatic limit, with one running in the parent process.

The existing editor and mapmaker Build use this automatically, with unchanged controls and package
format. [profile_build.py](../../tools/bake/profile_build.py) shows the limit, available memory,
parent and worker peaks, and the largest increases in each receiver group's process peak.
[Architecture](../../ARCHITECTURE.md) links the calculation.

The [job tests](../../tools/bake/tests/test_faster_bake.py) check limits and sampling. The
[relight tests](../../tools/bake/tests/test_relight.py) compare the UPK and TFC of a real floor
under simulated low headroom and two explicit workers. Ran the repository checks. No game run.
