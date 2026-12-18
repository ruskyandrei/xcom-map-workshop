# Research evidence

Collected on 3 November 2026. Start with the [consolidated research](<../mission-editor-research.md>); the [verification report](<../mission-editor-feasibility-update.md>) retains the detailed source discussion and experiment matrix.

- `installed-game-audit.json`: local EW package headers, map configuration, selected properties, class/export counts, relevant file hashes and custom-material executable signature counts. These are static observations, not gameplay tests.
- `executable-pattern-audit.json`: an additional read-only check of all four patterns in LWCE's executable patch notes, including offsets. No patch was applied.
- `upstream/source-manifest.json`: exact public source URLs, repository revisions and local SHA-256 values. The adjacent source files are retained unmodified for research; their original attribution remains intact.
- `upstream/*-tree.json`: GitHub repository tree snapshots used to locate relevant source files. These are file listings, not complete repository downloads.
- `forum-and-wiki-notes-2026-11-03.md`: notes from reading the Nexus "R&D XCOM Map Alterations" thread (pages 7–48) and five Nexus wiki pages. These are claims made by the original authors in 2013–2015, not reproduced. The file also covers the August 2026 Reddit thread, read from a paste.
- `experiment-downloads-2026-11-03.json`: public release metadata checked for the investigation plan, including exact filenames, download sizes, URLs and publisher digests where available. Only metadata was retrieved; the installers/archives were not downloaded or run.
- `exalt-missions-census.json` and `exalt-missions-census-intro.json`: the EXALT missions plan's census (A-R6): every data recovery and covert extraction record and level of the LWR v3 lab copy (beta 22), each level's hold areas, arrays and their events, operative's points, wave sets, drop-in points, pods, trigger volumes (size, whether its box holds the floor marker), evac helpers, rebuild volumes and landing, what a clear of the triggers takes, each covert array's distance to its reinforcement set, the graphs compared; and every base map's own Kismet round the intro, by group (`--intro`). Written by `tools/upk/audit_missions.py --exalt` and `--intro`; static reads of the packages, not gameplay tests. Answers in `research/exalt-missions-reads.md`.
- `ladder-census-2026-12-05.json` and `ladder-census-2026-12-05.md`: every ladder of the game's maps (151 packages, 453 ladders: type, loops, mesh, height, scale, flags, archetype, where its point stands in its foot tile, its yaw; the loop rule checked on each; its climb's get-off, the parapet check of the native `DoClimbOverCheck`, with n, the two lines' hits and the loops it predicts), written by `tools/upk/audit_ladders.py`. The note adds Long War's hidden ladders read property by property, the Long War patch scripts that act on ladders and where the aliens' lift effect is cooked. Static reads of the packages, not gameplay tests.
- `asset-library-bases-2026-12-18.json`, `asset-library-meshes-2026-12-18.json` and `asset-library-l0-audits-2026-12-18.md`: the asset library plan's L0 audits over the install's 152 Firaxis packages (the candidate base materials, their compiled shader maps and vertex factories, their instances and uses on plain and fracturing pieces, instances to copy, recipes, textures by role, what each master's program reads; every distinct mesh and every base map's placed meshes), written by `tools/upk/audit_bases.py`; the note has the tables. Names, counts and sizes only. Static reads of the packages, not gameplay tests (F-430 to F-435).
- `asset-library-support.md`: which base works on which install, permutation and kind of mesh (played, failed, measured, untested), and what the editor's page draws of each; brought up to date by each asset library run.

Reproduce the main audit in PowerShell from the project directory:

```powershell
& 'python' -I `
  '<repo>\tools\upk\audit_install.py' `
  '<Steam common>\XCom-Enemy-Unknown' `
  '<repo>\research\evidence\installed-game-audit.json'
```

Another Python 3.11+ interpreter can be substituted. The Windows Store `python.exe` alias did not run in this session, so the installed uv-managed interpreter was used. The audit refuses an output path inside the game directory. It reads game packages and the executable, writes only its requested JSON output, and uses the project's existing experimental v845 parsers. Twelve packages need outer-LZO header decoding, which the audit handles separately; the older general-purpose readers were not changed.

The audit's native-tail byte counts describe how much data remains after tagged properties. They do not decode world-data-container semantics. Export counts include default objects and duplicated assets; absence/presence in these tables does not by itself demonstrate correct runtime behavior.
