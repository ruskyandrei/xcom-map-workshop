### Map packs identify the build of each map for bug reports

- [Export pack](../../tools/viewer/manager.py) adds four diagnostic
  [MapInfo keys](../../tools/upk/pack_lines.py) to the folder INI, once per map file. Pack name and
  version follow the export. Revision and Workshop version come from each build's manifest, even if
  the project has since changed. Older builds can lack these fields. Existing packs need a new export.
  The [format notes](../../tools/viewer/README.md) explain how a report reader can match the source.
- Use [mapmaker pack-info](../../tools/mapmaking/editor_reads.py) on the ZIP, folder or INI to check the
  result offline. See [installed help](../../tools/release/GETTING-STARTED.md), the
  [skill](../../tools/mapmaking/skill/references/published-projects.md) and
  [result fields](../../research/editor-contracts.md#23-what-the-map-maker-holds-the-editor-to-server-stop-route-map-maker-results-version-1).
- [Pack export tests](../../tools/viewer/tests/test_pack_export.py) checked mixed builds, privacy,
  skipped projects and gameplay settings. The [route test](../../tools/viewer/tests/test_manager.py)
  exported twice and read both ZIPs through the command. Independent review exercised export and
  inspection, including a legacy pack. Two malformed inputs now give actionable errors, covered by the
  [command tests](../../tools/mapmaking/tests/test_pack_info.py). The editor's controls are unchanged.
- Targeted viewer, pack format, mission identity, lab, map maker, release and repository checks passed.
  In an isolated LWR 3.01.00 battle, the existing map info command reported all four test values with
  the correct source folder alongside alien density. The lab was restored. Automatic bug report output
  and retention of the versions at mission start still require LWR changes.
