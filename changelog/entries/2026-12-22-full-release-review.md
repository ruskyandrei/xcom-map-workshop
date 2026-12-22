### Draft the first full release notes and recheck open bugs

The [1.0.0 draft](../../tools/release/notes/1.0.0.md) covers the changes since
[0.11.1](../../tools/release/notes/0.11.1.md) and the project, prefab and prepared map
format changes. The version is unchanged. The download checksums await packaging.

Reviewed all 32 [open bugs](../../KNOWN-BUGS.md). Clarified the scope of the starter
ground correction and the fire replay on imported models. Updated
[F-314, F-1007 and F-1008](../../research/findings-register.md) with the limits of the
EXALT check, two new Quick builds and the difference between original and assigned
starter ground. No entry was closed.

The installed [mission guidance](../../tools/mapmaking/skill/references/missions.md)
now calls for checking a route onto the built floor. A copied bush suppressed the
compiler's missing-floor warning in a Data Recovery fixture. The panel can miss
a valid added floor. The commands and editor behaviour are unchanged.

Checked older project and prefab saves, asset upgrades, weather, imports, lighting
dependencies, model cards, the skill texts, release tooling and repository.
On unedited LWR maps, `mapmaker check build <key> --only start` found 18 fewer stops
over saved links than after the predicted rebuild on both grids. The 128 × 128 × 9
creation preview still gave no startup warning. This was an offline review.
No new battles, full pre-release run, installer, package smoke test or publication.
