### Run several copies of Enemy Within on one PC

- The [guide](../../tools/lab/MULTIPLE-COPIES.md), linked from the [README](../../README.md#the-guide),
  explains how to give each version its own saves, check a test save, and run a second copy with
  [XComSideBySide](../../tools/lab/XComSideBySide.cs). It also covers the lab's optional
  [Steam wrapper](../../tools/lab/XComLabWrapper.cs) and [folder switcher](../../tools/lab/switch_install.ps1).
- Checked both compiler commands, the batch file against a stand-in game, both shortcut targets
  with a copy of the helper stopped before process creation, the wrapper in dry-run mode and
  switch status on four temporary folders. Checked the live pair's different executable paths
  and launch logs against the [baseline](../../research/experiments/EXP-00-baseline.md) and
  [finding T-52](../../research/findings-register.md#t-52-the-game-allows-one-instance-per-windows-session-a-second-copys-game-quits-at-once).
  The repo suite and targeted viewer, lab and ledger tests passed.
- The simultaneous games observed were a visible campaign and a hidden lab game. No new games,
  folder switches or saves were made for the guide. Two visible campaigns remain untested.
- This documents manual launches outside the editor. The installed editor, its controls and
  agent commands, help and skill are unchanged.
