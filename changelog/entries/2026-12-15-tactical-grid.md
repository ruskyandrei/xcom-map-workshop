### Read the current build for Tactical Preview

The [preview service](../../tools/viewer/tactical_preview.py) verifies a saved revision and published
files, reads a private copy, and releases per-tab snapshots on cancellation or expiry.
The [shared grid](../../tools/shapes/tactical_grid.py) reads floors, stopping rules, links and shields.
Collision and link prediction load on request. In [mapmaker](../../tools/mapmaking/tactical_commands.py)
use tactical summary or tactical tile with --explain, as described in the [skill](../../tools/mapmaking/skill/SKILL.md).
Checked with worker, command and repo tests and a local quick package. Mission scripts and
in-battle changes remain outside the base-package result.
