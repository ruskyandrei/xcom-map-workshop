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
   - The answer names the workspace's instructions and skill. If your sandbox lets you write only in this folder,
     ask the user to open you in the workspace folder, or to let you write there.
2. In this same session, read the workspace's `AGENTS.md` and the `map-making` skill it names
   (`.claude\skills\map-making\SKILL.md` or `.agents\skills\map-making\SKILL.md` in the workspace), and follow them.
3. From then on run the workspace's own `mapmaker.cmd`, in the workspace folder.
