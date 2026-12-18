### Placed models documented: contracts, the trial's finding, two known bugs

- [research/editor-contracts.md](../../research/editor-contracts.md) sections 26.1 and 26.2: how a placed model is
  compiled (its donor, the codes it is left out with, the report's `models` and `assets` rows, the Build's request and
  its `build`), what the Build writes and names, a build's capture of the assets (`pins.json`), the manifest's
  `assets`, `models` and `assetWeight` tables and the staleness check.
- [research/findings-register.md](../../research/findings-register.md) F-480: the private trial of a real model built
  offline, quick and baked, on URB_Bar and the blank stage, with its meshes, textures, weight and times; F-433 marked
  fixed in the writer.
- [KNOWN-BUGS.md](../../KNOWN-BUGS.md) KB-105 (the editor draws a placed model as its hint piece until the next stage
  draws it) and KB-106 (an older build queue stops once after the upgrade).

Checked: `run_tests.py repo`.

Agent use: the contracts' sections are what an agent reads for the record, the report rows and the manifest tables.
