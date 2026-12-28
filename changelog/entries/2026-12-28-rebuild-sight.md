### Tested native terrain callbacks against cover, visibility and fog

[EXP-256](../../research/experiments/EXP-256-rebuild-sight.md) and
[F-1069](../../research/findings-register.md#f-1069--terrain-rebuilds-can-refresh-sight-before-the-viewer-queue)
record the in-game comparisons. Checked stationary destruction, occupied
cover, the team fog buffer, reaction fire, matched viewer costs and lab
restoration. The callback leaves earlier actor notifications and busy
jobs as integration risks. Research only. Installed editor commands,
map builds and agent discovery are unchanged.
