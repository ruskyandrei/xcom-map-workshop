### Reviewed editor recovery, code reuse and repeated work

Prepared a private cleanup plan for the editor, the build tools and the installed map maker.
[EXP-228](../../research/experiments/EXP-228-editor-review.md) records the offline reproductions,
read counts and timings. [F-1023 through F-1030](../../research/findings-register.md#toolchain)
and [KB-213 through KB-220](../../KNOWN-BUGS.md) cover queue recovery, damaged projects, stale
map and asset results, preview listeners, material requests and package allocation order.

Checked the [release inventory](../../tools/release/make_release.py), the structure report, page
names, repository and ledger checks, and focused viewer, package, compiler, map maker and Node
tests. A pre-release quick Build case skipped. Live browser, full Build and game checks remain
outside this review.

The review changes no installed behaviour or agent discovery. The plan identifies checks through
the existing [map maker](../../tools/mapmaking/mapmaker.py) commands, including a queued build
and project listing, for the corresponding fixes.
