### Shape checks: T3 reads the band catalogue; quick builds skip the lightmap checks

- T3 now reads stage S4's band catalogue ([bands.json](../../tools/bake/looks/bands.json)) by default, or the file
  given with `--bands`. Each material is checked across the coordinate its bands lie across (u or v), as the
  catalogue says ([texture_checks.py](../../tools/shapes/texture_checks.py) `catalogue`, `t3_bands`). On the S3b
  specimens it names the flat-mapped deck and probe plates, which run over the band sheet's lines; the roof's band
  passes.
- L1 and L2 are skipped on a quick build, as L3 already was. A quick build lights made pieces evenly with no
  lightmap of their own, so there is nothing there for the checks to read.
- L3's numbers count the seams too dark on both sides to compare.

Checked by a new test (a catalogue file with bands across u, a crossing triangle found, one inside a band passing, a
missing file read as none) and a run on the S3b specimens' quick prefab test. Shapes and repo suites.
