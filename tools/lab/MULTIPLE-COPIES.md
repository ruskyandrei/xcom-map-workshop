# Run multiple copies of XCOM: Enemy Within on one PC

You can keep your current campaign in Steam, try another version of Long War Rebalance (LWR) in a
second folder, and even have both games open. This guide covers the Windows Steam edition of
**Enemy Within**. The examples use the same setup as the Workshop test lab.

| Goal | What to use |
| --- | --- |
| Game versions and mods | A full game folder for each version |
| Saves, profile, settings and logs | `-nohomedir` on **every** launch of each extra copy |
| Two games running at once | Launch the second copy with `XComSideBySide.exe` |

**Keep your usual Steam shortcut for your main game.** If it uses Documents, leave
`-nohomedir` out of its Steam launch options so it can still see your campaign.
For each extra copy, choose one launch method in step 2 and check where a test save lands.
You only need the optional lab setup to switch the version Steam launches.

## 1. Make a separate copy

1. Close XCOM and its launcher. Let Steam finish syncing and updating. Back up
   `Documents\My Games\XCOM - Enemy Within\XComGame` somewhere outside the game folders.
   If you already use `-nohomedir`, back up that copy's `XEW\XComGame\SaveData` too.
2. In Steam, right-click **XCOM: Enemy Unknown** and open **Properties → General**.
   We tested with [Steam Cloud](https://help.steampowered.com/en/faqs/view/68D2-35AB-09A9-7678)
   off for this game. To match that setup, note the current setting and switch it off.
   Keep your own backups of each local profile.
3. Use **Manage → Browse local files** in the game's Steam menu. Go up one level and copy
   the **whole** `XCom-Enemy-Unknown` folder to a new, empty, writable location, for example
   a folder named `XCOM Copies\LWR 3`. Allow about 25 GB per copy. Avoid hard links or
   junctions between the two folders. Edits to a shared file could affect both games.
4. Check that the new folder contains `XEW\Binaries\Win32\XComEW.exe`. We'll call that
   new top-level folder `<copy>`. A copy inherits the source's mods. Start from clean
   Enemy Within if the new mod requires it.
5. If the source already had local saves, the duplicate will have them too. For a fresh
   campaign, move only the duplicate's `XEW\XComGame\SaveData` to a backup outside the
   copy. Leave `Config` in place. Set aside any inherited `XComLab-copy.txt` from the
   duplicate unless you're deliberately using the lab layout below.
6. Install the desired mod version **into the duplicate**. Check the installer's destination
   before proceeding.

## 2. Choose how to start each extra copy

Keep Steam running and signed in to the account that owns Enemy Within. Both methods below
start the copy's own `XComEW.exe` directly. They supply Steam's game ID and pass
`-FROMLAUNCHER` to skip the game picker. **Steam launch options don't carry over.**

### A. One game at a time

In Notepad, paste these lines. Use **Save as → All files** and save as `Play.cmd` in
`<copy>`, alongside the `XEW` folder. Double-click it whenever you want that version.
You can put the same file in each extra copy and give its desktop shortcut a different name.

```bat
@echo off
setlocal
pushd "%~dp0XEW\Binaries\Win32" || exit /b 1
set "SteamAppId=200510"
set "SteamGameId=200510"
set "__COMPAT_LAYER=HIGHDPIAWARE"
".\XComEW.exe" -FROMLAUNCHER -nohomedir
popd
```

`%~dp0` means the folder holding this script. The Steam variables apply only to this launch.
The last setting keeps Windows display scaling from changing the game's resolution.

### B. Two games at once

Enemy Within normally creates a Windows lock called `UnrealEngine3_8`. A second ordinary
launch sees that lock and can quit before writing a log, even from another folder or desktop.
Our helper checks that it recognises the game code, then skips the lock in the **new
process's memory**. It leaves the installed executable and the game already running alone.
We verified one visible LWR 3 game alongside a hidden lab game. Two visible campaigns use
the same mechanism but haven't been tested together here.

**Build the helper once.** Save [XComSideBySide.cs](XComSideBySide.cs) from the
repository's `tools/lab` folder into a writable tools folder outside the games. On GitHub
use **Download raw file**. We'll call the tools folder `<tools>`. Open it in File Explorer,
type `cmd` in the address bar and press Enter. Run these lines in Command Prompt using
the .NET Framework 4 C# compiler. Keep `/platform:x86` even on 64-bit Windows.

```bat
if not exist bin mkdir bin
"%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x86 /out:bin\XComSideBySide.exe XComSideBySide.cs
```

**Make a shortcut for each extra copy.** Right-click the desktop and choose **New → Shortcut**.
Paste this as the location, replacing `<tools>` and `<copy>` with their full paths, including
the drive letter. Keep the quotes and the spaces around `--`. The whole target is one line.

```text
"<tools>\bin\XComSideBySide.exe" --exe "<copy>\XEW\Binaries\Win32\XComEW.exe" -- -FROMLAUNCHER -nohomedir
```

Name it for the version, such as **XCOM – LWR 3**. Everything after `--` goes to the game.
The helper handles the lock. **You must supply `-nohomedir` yourself.**

## 3. Check the saves before playing

Start the extra copy **on its own** using the new script or shortcut. Quit from the
main menu so the game finishes writing its log. Both games can have a `save1` because
they use different folders.

| How you launched | Profile folder |
| --- | --- |
| Usual Steam game without `-nohomedir` | `Documents\My Games\XCOM - Enemy Within\XComGame` |
| Extra copy with `-nohomedir` | `<copy>\XEW\XComGame` |

1. Open `<copy>\XEW\XComGame\Logs\Launch.log` and check its timestamp. **Base directory**
   should point at that copy's `XEW\Binaries\Win32` and **Command line** should include
   `-nohomedir`. If the log is missing, stale or wrong, fix the shortcut before continuing.
2. Relaunch and start a disposable non-Ironman campaign. Make a manual save and quit. Look for the new
   `save<number>` in that copy's `SaveData`, alongside `profile.bin`. The other copy's
   saves should be unchanged. Generated settings go in the local `Config` folder.
3. Relaunch the same way and reload the test save. Check the other game's **Load Game**
   list separately. The new save should appear only in the copy that made it.

## 4. Run both copies

Start the main game through Steam first, then open the second copy's
**method B** shortcut. Steam may refuse a second press of Play. For two isolated copies,
use a separate method B shortcut for each. Never run the same folder twice. To see both
windows, you can append `-windowed -ResX=1280 -ResY=720` to the game arguments.

## If something goes wrong

| Symptom | What to check |
| --- | --- |
| Old saves appear, or a campaign seems missing | Close without saving. Check the log and both profile folders. Changing `-nohomedir` changes where XCOM looks. It doesn't move saves. |
| The second game closes immediately with no new log | Check `<tools>\logs\side-by-side.log` for the right executable and `patched the one-instance check`. If the helper warned that the executable differs, it launched unchanged. Run one at a time on that build. |
| Even the first game exits at startup | Check Steam is signed in and the shortcut points to `XComEW.exe`. Move any stray `steam_appid*` file out of that copy's `XEW\Binaries\Win32`. Even `steam_appid.txt.off` caused an early exit in the lab. |
| A mod installer offers the Steam folder | Stop and select the intended copy. Steam's file verification can also overwrite mods in the active install. |

**To undo the fixed-folder setup**, close both games and back up each copy's local saves
before retiring it. Keep using the original Steam shortcut. Restore any Steam settings you
changed after checking your backups. The helper leaves no permanent change to undo in the
game executable.

## How the Workshop lab switches versions (optional)

We keep four folders under `<Steam common>` (the library's `steamapps\common`). Steam runs
the one currently named `XCom-Enemy-Unknown`. The others have the names below while parked.
Each marker is a plain text file called `XComLab-copy.txt` beside `XEW`.

| Copy | Parked folder | Marker | Saves |
| --- | --- | --- | --- |
| Original LWR campaign | `XCom-Enemy-Unknown.LWR` | No file | Documents |
| LWR 2.x tests | `XCom-Enemy-Unknown.Lab` | File without a `copy=` line | Local |
| LWR 3 campaign | `XCom-Enemy-Unknown.LWR3` | `copy=lwr3` | Local |
| LWR 3 tests | `XCom-Enemy-Unknown.Lab3` | `copy=lab3` | Local |

**Reserve the test markers for test copies.** A bare marker makes the folder eligible
for automated tests. XCOM itself ignores these files. The launchers below use them.

### A shortcut that follows the folder

An `--exe` shortcut always opens the same path. After a switch that path can hold a
different version. For the LWR 3 campaign we use this target, which finds the first
`XCom-Enemy-Unknown*` folder with the exact line `copy=lwr3`. Keep that line unique.

```text
"<tools>\bin\XComSideBySide.exe" --common "<Steam common>" --copy lwr3 -- -FROMLAUNCHER -nohomedir -forcelogflush -nostartupmovies
```

The helper uses the marker only to find the folder. The original lab's marker has no
`copy=` line, so use `--exe` with its current path. `-forcelogflush` writes log lines promptly
and `-nostartupmovies` skips the intro movies. Both are optional.

This is how we play a campaign beside **one** hidden test run. Start the visible game
with the helper and point the [test runner](hidden_game.py) at a different lab copy using
`--game lab` or `--game lab3`. A normal Steam launch holds the lock and blocks the runner.
The runner supplies its own `-nohomedir` and needs no folder switch.

### Keeping profiles separate when using Steam Play

For Steam launches we use [XComLabWrapper.cs](XComLabWrapper.cs). Save it in `<tools>`
and build it in the same Command Prompt after creating `bin` as in method B.

```bat
"%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x86 /out:bin\XComLabWrapper.exe XComLabWrapper.cs
```

Save your existing [Steam launch options](https://help.steampowered.com/en/faqs/view/7D01-D2DD-D75E-2955)
for **XCOM: Enemy Unknown**. Under **Properties → General → Launch Options**, enter this
line with your tools path. Keep `%command%` literal.

```text
"<tools>\bin\XComLabWrapper.exe" %command% -nostartupmovies
```

The wrapper passes Steam's command through for an unmarked game. For a marked game it
adds `-nohomedir` unless the marker says `nohomedir=false`. It also reads optional lines
such as `args=-forcelogflush`. Check `<tools>\logs\wrapper.log`. The wrapper alone still
allows only one ordinary game.

**To change which folder Steam runs**, follow the [lab setup, sections 4.2–4.4](../skills/game-test/SETUP.md#42-the-settings)
first. The [switch script](switch_install.ps1) uses the Workshop game and lab settings,
PowerShell 7, Python and a checksum list for the original install. With every game and launcher
closed and Steam idle, run from the Workshop repository root. Check status before and
after each switch.

```powershell
pwsh -File tools\lab\switch_install.ps1 status
pwsh -File tools\lab\switch_install.ps1 lwr3
```

The second command parks the active folder and makes LWR 3 active. Use `lwr` in place of
`lwr3` to restore and verify the original. Restore the original **before** removing the
wrapper from Steam's launch options. Fixed-folder shortcuts need none of these switches.

The [lab baseline](../../research/experiments/EXP-00-baseline.md#isolation-result-1805)
records the profile check. [Finding T-52](../../research/findings-register.md#t-52-the-game-allows-one-instance-per-windows-session-a-second-copys-game-quits-at-once)
records the simultaneous run of a visible LWR 3 game and a hidden lab game.
