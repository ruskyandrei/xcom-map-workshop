### Verify compact full maps in tactical play

[EXP-233](../../research/experiments/EXP-233-compact-map-game-check.md) and
[F-1038](../../research/findings-register.md#toolchain) record the controlled
package comparison, two tactical saves and reloads, and the optional paint comparison.
Checked all block and package digests, game logs, screenshots and lab restoration.
A full build with no compression flags reproduced the tested compact files.
Repository checks passed. Campaign and cross-build saves were outside this test.
This evidence changes no agent interface. The installed build command documents
the default and the standard compression override.
