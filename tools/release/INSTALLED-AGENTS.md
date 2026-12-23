# XCOM Map Workshop, installed

This folder is the installed XCOM Map Workshop editor. To make or change XCOM maps with it, work in a workspace, a
folder of the user's outside this one. Write nothing inside this folder: an update of the editor replaces it.

1. Make or find the workspace with this folder's `mapmaker.cmd`, run by its whole path from anywhere (PowerShell:
   `& "<this folder>\mapmaker.cmd" init "<folder>"`):
   - `mapmaker.cmd init "<folder>"` for the folder the user names, or the one you were opened in if it is new,
     empty or a workspace already. A new or empty folder becomes a workspace; a workspace is found and brought up to
     date, with the user's own changes kept; a folder holding anything else, or one inside this folder, is refused.
   - `mapmaker.cmd init` with no folder makes or finds the default workspace, `XCOM map workspace` in the user's
     Documents.
   - The answer names the workspace's instructions and skills. If your sandbox lets you write only in this folder,
     ask the user to open you in the workspace folder, or to let you write there.
2. In this same session, read the workspace's `AGENTS.md` and the skill for the requested task.
   - For ordinary work read `.claude\skills\map-making\SKILL.md` or `.agents\skills\map-making\SKILL.md`.
   - Only for a requested review or an accepted offer at handoff read `.claude\skills\map-review\SKILL.md`
     or `.agents\skills\map-review\SKILL.md`.
3. From then on run the workspace's own `mapmaker.cmd`, in the workspace folder.
4. What you make stays in the workspace until the user says otherwise. A map, prefab or model reaches their editor
   only through the commands the skill names (`mapmaker publish <key> --editor`, `mapmaker put <key> --editor`,
   `mapmaker prefab import <prefab> --editor`, `mapmaker asset import <id> --editor --proposal`), each of which
   shows first what it would write and writes only with `--apply` on the user's yes. A map's models go to their
   asset library before the map. To share a pack, run
   `mapmaker asset export --select model/crate --select look/brick --preview` with the chosen IDs.
   Repeat without `--preview` and with `--stamp <stamp>` to write the reviewed ZIP. The user imports it in
   **Open > Assets > Import...**. A single asset or prefab can also travel by `mapmaker asset export <id>`
   or `mapmaker prefab export <prefab> --with-assets`. Preview an incoming workspace bundle with
   `mapmaker asset import <bundle.zip> --preview`, then import without the preview flag.
