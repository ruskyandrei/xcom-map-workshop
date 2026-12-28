# Play different versions of XCOM with separate saves

**Enemy Within · Windows + Steam · One game at a time**

Keep your usual game in Steam. Each extra version gets its own folder, saves and settings.

## 1. Copy the game

Close XCOM and back up your saves. In Steam, right-click **XCOM: Enemy Unknown**
and choose **Manage → Browse local files**.

Press **Alt + ↑** to go up one folder. **Copy** the whole `XCom-Enemy-Unknown` folder.
Paste it into a new `XCOM Copies` folder outside Steam and rename the copy to something
like `LWR 3`. Allow about 25 GB per copy.

## 2. Add the launcher

If you're using a mod, install it in **the new copy**. Start with an unmodded game
if the mod requires it.

Download [Play.cmd](Play.cmd) using **Download raw file** on GitHub. Put it **next to
the XEW folder** in your copy. There's nothing to edit.

```text
LWR 3
├── XEW
└── Play.cmd
```

## 3. Play

Keep Steam open and signed in. Close XCOM before switching versions.

- **Original game** — Start it through Steam as usual.
- **Extra copies** — Always double-click `Play.cmd` inside the one you want.
  Windows may show it as **Play**.

For another version, repeat with a fresh copy of the original and the same `Play.cmd`.

**Quick check** — Make a test save. It should appear only in that version's **Load Game**
list. Each extra copy stores saves in `XEW\XComGame\SaveData` and settings in
`XEW\XComGame\Config`. Back up its saves before deleting a copy.
