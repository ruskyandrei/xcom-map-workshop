### Warn when resized cover may lose collision in battle

The [cover check](../../tools/mapmaking/cover_checks.py) now reports `cover-scale` for copies
that the [builder](../../tools/editor/build.py) flags for uneven scaling. The game can
discard a simple shape even though the stored tiles show cover. The warning includes the
actor, size and meshes. Copies with cover switched off are excluded. No sizes, tiles or
build outputs change.

Agents can find the check in `mapmaker check cover --help` and the
[cover audit](../../tools/mapmaking/skill/references/cover-audit.md). The
[command tests](../../tools/mapmaking/tests/test_cover_checks.py) cover a warning with
four passing sides and exclusions for decoration and unrelated stage pieces.
In a test battle a narrow tool chest lost its blocking tile and two adjacent shields.
Restoring stock sizes and adjusting the layout cleared the two warnings for the chests.
The next battle retained the expected occupancy and shields. A mixed mesh can retain
convex collision, so the check reports a risk.

An independent review of the command help, text and JSON output verified both
affected copies against the earlier manifest, no warnings on the corrected maps
and one named warning in a prefab fixture. The map and prefab checks share
the same rule. The editor page and the package writer are unchanged.

The [building guide](../../tools/mapmaking/skill/references/buildings.md) also covers
crossing a change of height with the cursor. After extending the four shared levels,
a high landing stayed visible with the cursor over a shorter wing. Selecting a lower
level still revealed the room. Both views were checked in battle. The
[mission guide](../../tools/mapmaking/skill/references/missions.md) now includes
vertical clearance after a battle revealed an antenna through an upper deck
and five missing diagonal crossings.
