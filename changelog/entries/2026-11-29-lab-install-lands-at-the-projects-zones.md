### The lab's test install lands at the project's own landing zones

`lab_install.py install` (the lab's own install of a Build, for game checks) always copied the base map's landing
zones under the variant's name, so a project that sets its own (`landingZones`) landed at one of the base map's.
The package's manifest carries the project's lines (`config.landingZones`, `landingZonesFromProject`), which the
editor's own install writes; the lab's install passed over them.

- [deploy_fixture.py](../../tools/bake/deploy_fixture.py) `deploy`: given the variant package's manifest
  (`package`), its landing lines are planned by the editor's install's rule (`installs.plan_variant_lz`: the
  project's own where it set them, else a copy of the base map's); a lighting fixture still gets the copy.
- [lab_install.py](../../tools/lab/lab_install.py) passes the package's manifest.
- Checked: a test in [test_lab_install.py](../../tools/bake/tests/test_lab_install.py) (the project's line written,
  not the base map's, and taken out by the restore), which failed before; the lab install and deploy tests.
