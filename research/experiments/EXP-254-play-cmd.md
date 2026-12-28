# EXP-254 · Separate saves and settings with Play.cmd

28 December 2026 · Windows Enemy Within with Long War Rebalance 3.00.02 · T-58

The [quick guide](../../tools/lab/SEPARATE-SAVES.md) gives each extra installation a
[launcher](../../tools/lab/Play.cmd). The usual lab driver supplies the Steam identifiers
and `-nohomedir` itself. That would hide a missing switch or variable in the launcher.

## Launch

Used the ZIP's unchanged `Play.cmd` beside `XEW` in the parked LWR 3 lab copy.
Its bytes matched the repository file. A private version of the
[hidden test driver](../../tools/lab/GameRemote.cs) cleared the inherited Steam game
identifiers and DPI override, ran the batch file with no arguments, and identified
the new game by the parent process and full executable path. The ordinary lab launch
arguments were omitted. Steam was running.

The copy's fresh `XEW\XComGame\Logs\Launch.log` named that copy's binaries and
reported `-FROMLAUNCHER -nohomedir`. It reached the main menu and obtained Steam
user stats. A temporary F5 binding in the lab's `DefaultInput.ini` opened a battle
on the existing `URB_Bar` after login. This kept the launcher independent of the
[commands used for saving tests](EXP-57-enable-saving.md).

## Where the game wrote

At the main menu the game had created `XComGameCore.ini`, `XComInput.ini` and
`XComMaps.ini` in the lab copy's `XEW\XComGame\Config` and changed `XComContent.ini`.
The comparison used a snapshot taken **after** staging the F5 binding, so the edit
to `DefaultInput.ini` does not count as a game write.

On turn one, F10 created `XEW\XComGame\SaveData\save2` and the local profile changed.
The existing `save1` was unchanged. The new file (669,618 bytes) had a quicksave header
and [decompressed](../../tools/lab/save_tiles.py) to 4,530,247 bytes of battle data
for `URB_Bar`. The load menu first selected an older campaign. Switching tabs to
the new quicksave and loading it brought back the same map. The log recorded
checkpoint loads of 199 and 11 actors, followed by a successful load on turn one.
The squad, selected soldier and objective matched the picture from before the load.

## Other profiles

Compared file lists, SHA-256 hashes and last-write times under `SaveData` and
`Config` before launch, during the battle, with the quicksave on disk and after exit.

| Profile | SaveData files | Config files | Differences |
| --- | ---: | ---: | --- |
| `Documents\My Games\XCOM - Enemy Within\XComGame` | 6 | 24 | None |
| Other lab copy's `XEW\XComGame` | 24 | 56 | None |

After the hidden run closed, the test copy's configuration, saves and profile
matched their original contents. The temporary launcher, command files and DXVK
library were gone. The map packages and pack listings matched the pre-run snapshot.

This check covers local files and an in-session reload on a parked copy. It did
not test Steam Cloud sync, moving an installation or migrating a campaign.
