# Making XCOM maps in this workspace

This is an XCOM Map Workshop workspace. Before the first command read the skill for the requested task.
Codex and Claude Code get the same texts.

- To make, change or check a map or prefab, read `.agents/skills/map-making/SKILL.md` (Codex) or
  `.claude/skills/map-making/SKILL.md` (Claude Code). Normal checks include a cover audit.
- Only for a requested map review or an accepted offer at handoff, read `.agents/skills/map-review/SKILL.md`
  or `.claude/skills/map-review/SKILL.md`. A request for a report alone leaves the map unchanged.

- Run the map maker from this folder with `.\mapmaker.cmd <command>` in PowerShell or `bash ./mapmaker.sh <command>` in Git Bash.
  `.\mapmaker.cmd --help` lists the commands and `.\mapmaker.cmd doctor` checks what they need. Where the doctor
  says a sandbox may be the cause, check this session's permissions before reinstalling anything.
- The launcher runs the editor's bundled Python even if the sandbox has no python on PATH.
  Use the launcher for generators too. The workspace chooses a free test port in 8790-8799 and
  skips any other editor already there. Read the workspace address from the server start result.
- A draft you stop at, unpublished, ends with how to open it again: `.\mapmaker.cmd open <key>` says it (the
  workspace, the project, the server to start, the address, when to stop it). Give that to the user.
- Everything is tried in this workspace's own stores and on its own test server. Nothing here reaches the user's
  editor, projects or game.
- Only `fetch`, `fetch-map`, `projects`, `project-folder`, `publish`, `put`, `recover`, `needs --editor`, `prefab list --editor`,
  `prefab fetch`, `prefab import`, `prefab recover`, `asset list --editor`, `asset fetch`, `asset import --editor` and
  `asset recover --editor` talk to the user's editor. Of those, `fetch`, `fetch-map`, `projects`, `needs --editor`,
  `prefab list --editor`, `prefab fetch`, `asset list --editor` and `asset fetch` only read there, copying what they
  take (if anything) into this workspace; the others write only with `--apply`, after the user has said so for that
  map, prefab, model or folder operation. Without that word, leave the editor unchanged.
- A project the user has opened in the editor is theirs too: fetch it before any change, patch a copy, and never
  write a generator's output over it. A map of this workspace is fetched again by its key
  (`.\mapmaker.cmd fetch --from-key <key> --editor`), any other project by its id (`.\mapmaker.cmd projects --editor`
  lists them), never a key in place of a project.
- A check in the workspace is not a check in the game. Say which of the three you did: a draft here, a project saved
  to the user's editor, a map played.
- What a map teaches goes into `LESSONS.md`, which is read before the next one.
