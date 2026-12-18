### The material index's audits over the whole install: shaders (A1) and world repeats (A2)

The asset library plan's audits A1 (each material's shader coverage) and A2 (each material's world repeat and
whether it tiles) taken over every material of the install, from the index of the game's materials (stage M1) rather
than a second reader: [the evidence note](../../research/evidence/asset-library-m1-index-2026-12-18.md) and findings
F-460 to F-463 in the [register](../../research/findings-register.md). The
[support table](../../research/evidence/asset-library-support.md) says how the index takes its played and failed rows.

- F-460: the scan's time and size (156 maps in 34 s cold with ten workers, 5 to 8 s warm, 55 MB) and its counts
  against L0's (5,025 materials, 782 roots, 4,256 instances: the same).
- F-461: every material whose root a map holds has a shader map with FLocalVertexFactory on this install; the 165
  under roots no map holds are unknown, never incompatible.
- F-462: 1,333 of the 5,025 are maps' own instances under their levels, no material to copy (restriction `level`).
- F-463: 1,000 materials tile, 943 lie within one repeat, 319 are ambiguous; a repeat strays between pieces, so the
  index's repeat is a default and a filter.

Checked by reading the index the real scan wrote into a scratch cache (read-only on the install); the measures that
were there already (`bands.json`, the ground, wall and slab looks) are compared, not measured again. No game run.
Known gap: no plain Enemy Within install was there to read.

For agents: `python -B tools/viewer/viewer.py materials scan --cache <scratch cache>` makes the same index;
`materials status` gives its counts; `mapmaker looks material --tiles` lists what tiles.
