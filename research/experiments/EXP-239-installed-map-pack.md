# EXP-239 · From the installed editor to an LWR battle

22 December 2026. Exercise the 1.0.0 ZIP as shipped, through a disposable map maker
workspace and the [lab game procedure](../../tools/skills/game-test/SKILL.md).
The editor, workspace and battle all use separate test folders. The lab game reads
only the exported drop-in pack.

## Installed editor

Unpack the release, take development Python off the path and use the bundled
`mapmaker` launcher. Check `api model` and `api paint`. Import a box from the smoke
test's small static GLB and run `asset check`. Preview and export that model as an
asset pack. Reimporting in the original workspace recognized identical content.
In a second workspace the preview proposed an addition. Importing there preserved
the model digest and every byte of the GLB.

A preview of a 128 × 128 × 9 site warned about startup memory without creating the
project. Make a separate flat 26 × 34 × 8 Abduction named WorkshopYard with six
soldiers. Place two copies of the box at tiles (10, 10) and (10, 11). Assign the
dirt material to the starter and paint a single 190-unit earth stroke across tile
row 9 from column 5 to 13. Turn on continuous rain. Compile, inspect the paint,
compare the size forecast with the built package and run the start and ladder
checks after both builds.

| Build | Paint page limit | Compressed install bytes | Starts | Reachable destinations |
| --- | ---: | ---: | ---: | ---: |
| Quick | 512 px | 12,828,358 | 6 | 884 of 884 |
| Baked | 256 px | 13,037,650 | 6 | 884 of 884 |

The stored and rebuilt links both reached all destinations. Neither build had a
cut-off starter tile. The site has no ladders. The baked build reported no failed
or excluded lighting receivers. The installed Project Manager exported the baked
build as an additional map with its own intro and map records. The ZIP passed
its integrity check.

## Battle

Stage only the pack's four files in the isolated LWR 3.00.01 copy. Confirm the
archive and both game packages by digest. The game read one map record and one
landing zone from the folder, chose that zone and streamed the matching dropship
intro. The fresh Abduction reached turn one. Six soldiers deployed together.
Both emissive boxes and the earth strip were visible in the rain. The game listed
the rain sound as active. We did not force a lightning strike or judge the sound by ear.

A soldier walked three tiles onto the earth stroke, ending near (-913, -433, 67).
Save that position in a fresh tactical slot. Loading it brought back WorkshopYard
on turn one. The unit's location and the active rain sound matched.
The paint and both cubes were still visible. End the turn. After the alien
turn, control returned to the squad on turn two.

This was a direct tactical launch. The map appeared in the campaign rotation
list. We did not wait for a campaign to draw it. The game quit normally and
the original settings, saves, engine and packs matched their starting hashes
after removing the temporary pack.
