### Verified separate saves and settings from the packaged launcher

[EXP-254](../../research/experiments/EXP-254-play-cmd.md) and
[T-58](../../research/findings-register.md#t-58--playcmd-keeps-saves-and-settings-in-the-selected-game-folder)
record a real LWR 3.00.02 run using the ZIP's unchanged [Play.cmd](../../tools/lab/Play.cmd).
Checked the launch arguments, generated settings, a new quicksave and its in-game reload.
All 110 save and config files in Documents and the other lab copy matched before and after.
The test copy's saves, settings and temporary files were restored. The repo and ledger
checks passed. The check covered local storage only. This research changes no launcher,
editor behaviour, agent commands or discovery paths.
