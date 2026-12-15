### Profiled the editor and reviewed its frame, selection and memory costs

[EXP-164](../../research/experiments/EXP-164-editor-performance.md) records the
[three-map probe](../../tools/viewer/perf_probe.py), live frame and selection profiles, a prefab
sample, browser-only comparisons and the code review checks. Sharing DDS data saved 24.0–82.5 MiB
of browser backing storage in the trial. One selection serialized 535 additions four times.
Drawing transparent surfaces in one pass changed the picture on all three maps.

Added [F-408 to F-411](../../research/findings-register.md#rendering) and
[KB-98 to KB-101](../../KNOWN-BUGS.md) for discarded copies retained after Game, light guide
resources, stale guide heights and the clipped pack button in a short window.

The viewer and Node suites passed with two install-wide skips. Eleven selected browser checks
passed. The documents check failed at 800 × 600 on pack notes, reproduced separately. The page
name check reported seven existing findings. Ran the repository suite. Physical low-end graphics
and builds were outside these checks. This review changes no installed editor or agent behaviour,
so the commands, API, help and skill stay the same.
