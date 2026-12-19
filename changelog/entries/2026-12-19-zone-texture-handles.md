### A band's texture handles stand on the band

With a wall's Band row (or a face's surface) picked and the Texture mapping fold open, the blue dot, the ring and the
white dot stood where the pattern would be on the whole face, so for a band fitted up its height they were above it and
a size drag up the wall went by the face's height. They now stand on the zone's own heights, the ones the Build maps it
over: the zones answer ([zone_edits.py](../../tools/editor/zone_edits.py) `page_answer`, `POST /materials/zones.json`)
gives a wall's mapped face zones their `zoneHeights` from `frac_wall.zone_heights`, and
[made_mapping_wiring.js](../../tools/viewer/web/made_mapping_wiring.js) stands the handles on that extent
([zone_rows.js](../../tools/viewer/web/zone_rows.js) `zoneHeights`).

KB-142 is fixed and taken out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md); F-760 in the
[findings register](../../research/findings-register.md) says how.

Checked with the editor suite's `test_compiler_zones` (the answer's heights are the Build's), the node suite's
`material_side_test` (`zoneHeights`), and on a test server headless: the Bar's band named Brick_Brown along and fitted
once, its dot at the band's top (192) where it stood at the face's (384) before.

Agent use: `POST /materials/zones.json` answers carry `zoneHeights` for a wall's mapped face zones; nothing else an
agent calls changed.
