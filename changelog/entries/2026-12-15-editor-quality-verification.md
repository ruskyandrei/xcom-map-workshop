### Verify editor interactions, release contents and installed workflows

Updated [architecture and sizes](../../ARCHITECTURE.md). [Picture checks](../../tools/viewer/tests/browser_map_picture.py)
now interrupt a capture and verify that helpers return. [Server checks](../../tools/viewer/tests/test_server_guard.py)
send a valid read on the same socket after a refused POST. Both passed.

All 15 [browser runs](../../tools/viewer/tests/browser_smoke.py) passed. Separate runs with two patch
previews, a visible streamed mission and a distinct imported donor covered the fixture skips.
All 117 checks ran. A Bar comparison with 6bbd7299 matched the listener order, 308 hub callbacks,
selection, inspector, camera, undo, restoration including cyclic and missing members, look transitions
and capture recovery. All 158 page modules passed the name check. Two fresh pre-cache workers
exported two pieces and the next run kept both.

Viewer, Node, editor, mapmaking, repo and release passed. Both install-wide viewer checks also passed
separately. Five optional pre-release checks were skipped. Used the [release stager](../../tools/release/make_release.py)
with the existing bundled Python runtime and a fresh workspace. The [shipped skill](../../tools/mapmaking/skill/SKILL.md)
and launcher led to inspect, patch apply, review, sources resolve, shots and prefab check. Verified
1,444 items, a fractional edit, refusal of the stale revision, a missing piece followed by a valid
lookup, five Neutral plans, four Game sides and five prefab views at 1600 × 954. Review marked one
change with no new compiler issues. Tile comparison lacked play evidence. No game launch or project
publication. The public interfaces and permissions are unchanged. KB-101 and F-411 await merge.
