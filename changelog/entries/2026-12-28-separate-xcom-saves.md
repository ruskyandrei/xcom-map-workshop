### A three-step guide to separate XCOM saves

The [short guide](../../tools/lab/SEPARATE-SAVES.md) and [Play.cmd](../../tools/lab/Play.cmd)
give each extra copy of Enemy Within its own saves and settings. The launcher finds the game
beside it and passes `-nohomedir`. The [README](../../README.md#the-guide) links both the quick
setup and the existing guide to simultaneous play.

- Checked the launcher with a stand-in executable in three temporary game folders, including
  spaces and punctuation. Each launch used its own working folder, Steam IDs, DPI setting and
  game arguments. A misplaced launcher showed where to put it. The repo and ledger tests passed.
- Checked the standalone HTML and the ZIP's guide at desktop and phone widths. Both supplied
  the same launcher. The game was not started for this change. The [lab baseline](../../research/experiments/EXP-00-baseline.md#isolation-result-1805)
  records the in-game profile check with Steam Cloud off.
- These are instructions and a launcher for players outside the editor. The installed editor,
  agent commands and discovery paths are unchanged.
