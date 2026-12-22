# Working in this repository (for any coding agent: Codex, Claude Code)

- **Use subagents whenever possible.** Delegate independent implementation, investigation, review
  or testing work when the environment supports it. Cap every subagent's reasoning effort at
  **Extra High** (`xhigh`), including any further delegation. Assign clear ownership, coordinate
  shared files and test servers, and verify the integrated result.
- **Use [game-test](tools/skills/game-test/SKILL.md) for in-game verification.** When a Workshop
  change needs a battle check, use the marked lab copy and one hidden runner. Reuse existing
  authorization for lab testing. Keep the player's game, saves and installation untouched.
  Check the current run's evidence and restoration before reporting results. This is a developer
  workflow. Keep ordinary builds, offline suites and the installed mapmaker independent of it.
- **Keep the change ledger.** Each change adds one entry file to [changelog/entries](changelog/entries/README.md) in
  the same commit: `<YYYY-MM-DD>-<what>.md`, starting with a `### <title>` line. Say what changed, where (link the
  files, relative to the entry file: `../../tools/...`), how it was checked, and any known gaps. Never edit another
  entry's file or a month file for a new change; each release gathers the entries into the month's file
  ([CHANGELOG.md](CHANGELOG.md) is the index). Experiment results still go in `research/experiments/` and the
  findings register; the ledger records changes to the tools and documents.
- **Keep the known bug register.** A bug in the editor or its builds that is found and left unfixed (a failed game
  check, a report, a review) gets an entry in [KNOWN-BUGS.md](KNOWN-BUGS.md): what a user sees, since when, a
  workaround, the cause in a line and its finding. The commit that merges its fix takes it out, and says so in its
  ledger entry.
- **Commit whenever a piece of work is done**, without waiting to be asked: a fix, a feature or a stage of a plan,
  once its tests pass, on the branch it was done on, with its ledger entry in the same commit. Leave nothing finished
  lying uncommitted at the end of a turn. Push only when the user asks.
- **Move finished plans to done.** In the same turn that finishes implementing and checking a plan, move it
  from `private/plans/todo` to `private/plans/done`. Do the same when a plan is replaced, naming its successor.
  Move its supporting files with it and update links. Keep unfinished work in `todo`, including any follow-up
  split out of a finished plan. These files stay private and out of Git.
- **Clean up when work is merged.** In the turn that merges a branch into main, remove its worktree
  (`git worktree remove`) and delete the branch (`git branch -d`, which refuses a branch that is not merged). The
  same holds for the worktrees subagents make under `.claude/worktrees`: whoever merges an agent's branch removes
  that worktree and that branch, its resume checkpoint going with it. A worktree or branch stays only while its work
  is not merged, or when the user asks to keep it. Never force-delete a branch that is not merged without the
  user's word.
- Line endings are kept byte for byte (`.gitattributes`: `* -text`). Keep each file's existing endings; new files use
  LF. Python's `write_text` on Windows writes CRLF unless given `newline=""` or `newline="\n"`.
- **One main viewer/editor server, on port 8768.** It serves the whole cache library
  (`python tools/viewer/viewer.py serve`, the cache setting's folder, 8768 being the default port), and it is the one the
  user keeps open. [xcom_editor.cmd](xcom_editor.cmd) starts it, or restarts it if it is running
  (`xcom_editor.cmd restart` does the same; `xcom_editor.cmd start` leaves a running one alone), and
  `xcom_editor.cmd status` reports what holds the port.
  Deploy updates there and nowhere else:
  - web changes (`tools/viewer/web/`) show after a browser reload;
  - a re-export, new map or server change needs that server restarted, because it picks its exports when it starts.
    If it is the user's own process and you can't restart it, ask them to run `xcom_editor.cmd` again.

  Never start a second server on 8768, and leave no other long-running viewer servers behind.
- **Test servers** use ports 8790–8799. Start one for a check, point it at what you are testing (including scratch
  caches), and stop it when the check is done.
- **The editor's Snap setting governs movement, sizing and rotation on every axis**, including vertical edits.
  With Snap off, placement, drag handles, gizmos and numeric edits must allow continuous values. With Snap on,
  they use the selected linear or angular step. Apply the same rule to map and prefab editing. A tool may offer
  an explicit alignment command or preset. Never silently round an edit to a unit, tile, storey or quarter turn.
  If the game cannot represent an edit, explain the specific limitation and preserve the authored value.
  A thing the game keeps per tile (a spawn point, a diagonal cover mark) moves by whole tiles, and the Snap button
  shows that step while it is picked.
- **Never commit absolute paths from a local machine.** Code takes folders from the settings
  (`Documents\XCOM Map Workshop\settings.json`: `python tools/viewer/viewer.py settings`), from arguments, or relative
  to the repository; docs and usage lines write placeholders such as `<LWR install>`, `<cache>`, `<udk>` or `<lab>`.
  Experiment notes, the findings register and the change ledger write placeholders too.
- **Keep conversations private.** Never quote the user directly in tracked files or commit messages.
  Summarize the decision or finding in your own words. Check pasted logs and screenshots for both quotes
  and local paths before staging. Keep Codex and Claude folders local, including attachments and worktrees.
  Shared developer guides live in [tools/skills](tools/skills).
- **This repository is public.** Nothing that identifies a person or a computer goes into it: no name, account,
  folder, hardware or anyone's Discord name. What cannot be public lives in `private/`, which Git ignores: our diff
  of the unlicensed XComGame stubs, copies of other projects' source files, the Discord feedback list, the plans,
  and every picture of an experiment or check (`private/shots/`, where `mark_shots.py` writes). A note says in words
  what a picture showed. The `repo` suite checks this; run it before a commit that adds notes or documents.
- **Use targeted tests during development.** Run the full suite only when the user explicitly requests it or
  immediately before merging a large feature branch. Use [tools/run_tests.py](tools/run_tests.py) with suite
  names and `-k` to select the relevant tests. It prints
  each failure with its traceback and keeps the full logs, so a failure never needs a second run to be found. Run a
  test file on its own only through it or `unittest discover`: some test files import their neighbours.
- **New code follows [ARCHITECTURE.md](ARCHITECTURE.md):** where it goes, the rules, the guideline sizes. Read its
  checklist (section 6) before a commit that adds a module, a long function, or a reader or writer of a format. The
  `repo` suite's structure test holds the rules a test can (the page's and the release's imports, the import path,
  the compiler's families); sizes are guidance, listed by `python -B tools/repo/tests/test_structure.py --sizes`.
- **Review every change to what the editor's user sees or does**, including small fixes, text and shared styles.
  Follow [UI-GUIDELINES.md](UI-GUIDELINES.md). For larger changes, show a few mock designs first and build the
  one the user chooses (section 4). Keep the 3D view clear, use the common controls (section 2) and make each
  view's gizmo with `view_gizmo.js`. Before committing, have a separate agent inspect and try every affected
  surface. If none is available, follow the fallback in the [review procedure](UI-GUIDELINES.md#5-review-every-ui-change).
  Act on the findings, recheck the fixes and record the outcome in the ledger.
- **Every change, fix and new feature must work for agents and be discoverable from the installed editor.**
  Apply [the agent checklist](ARCHITECTURE.md#6-a-checklist-for-a-change) when planning and before committing.
  Deliver the affected `mapmaker` command or API, help, shipped skill guidance and behaviour tests with the change.
  A shared fix can use the existing interface. Prove the corrected behaviour through it. Record how an agent
  finds and verifies the result in the ledger. If no agent behaviour or discovery changes, say why there.
  Keep editor writes subject to the user's permission and game actions under the user's control.
- **The map-making skill has one source, [tools/mapmaking/skill](tools/mapmaking/skill/SKILL.md),** which ships with
  the editor; a workspace's copies of it (`.agents/skills/map-making`, `.claude/skills/map-making`) are made and
  updated by `mapmaker skill update`, never edited. A lesson that holds for any user's map goes into the tracked
  skill with the check that would have caught it, in words that are true on any computer; a lesson about one user's
  maps or setup goes into that workspace's `LESSONS.md`. Every `mapmaker ...` line and every code sample marked `api`
  in the skill, the workspace's starter texts and the examples is held to the real command by
  `tools/mapmaking/tests/test_skill_texts.py`: change the command and its texts together. A generator is a user's
  script: nothing the editor ships imports one, and no command runs one but `mapmaker generate`.
- See [README.md](README.md) for the layout and the setup this depends on.
