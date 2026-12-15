### Clarify scaling, prefab height and Edge requirements in the 0.10.0 notes

The [release notes](../../tools/release/notes/0.10.0.md) list editable scale factors in the existing
Size panel and the prefab ground option under Changes. They distinguish editing a saved project from
steps that open the [editor page](../../tools/mapmaking/page_runner.py) in Edge.

Ran the [existing-project smoke checks](../../tools/release/smoke_release.py) against a temporary
extraction of the release with Playwright omitted. The probe reported `no-driver`. All 11 steps passed,
including fetch, inspect, applying a lamp edit, previewing the save, putting it in a scratch editor and
checking the previous fields and picture. This checked the browser-free path on Windows. No native
Linux or macOS run. The [bundled README](../../tools/release/GETTING-STARTED.md) already covers the
browser requirement. Agent commands, skill, downloads and hashes are unchanged. Checked repo and release.
