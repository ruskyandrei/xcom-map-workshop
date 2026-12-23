# A map-making workspace for XCOM Map Workshop

This folder is where an AI agent (Codex, Claude Code) makes maps for you with XCOM Map Workshop. Open the agent in
this folder and describe the place and the mission in a few lines, for example:

> Make a small freight yard at dusk with a workshop and a loading apron.
> Give the squad a sheltered route through the building and a faster exposed route outside.
> Show me the view from the landing and both approaches before you publish anything.

The agent works in this folder's own stores and on its own test server. It shows you pictures and a report, and
saves a project into your editor only when you tell it to. From then on the project is yours: edit it in the editor,
and ask the agent for changes whenever you like; it fetches your saved project first and keeps what you changed.

At handoff the agent can offer an optional `map-review`. You can ask for one on any existing map, too.
Try "Review Freight Yard for blocked routes, believable cover and useful rooms. Report only."
The review runs only when requested. Ask for fixes separately or include them in your request.

- In Git Bash run `bash ./mapmaker.sh --help`. Use this launcher for commands with quoted arguments and spaces.
- `AGENTS.md`, `CLAUDE.md`, `mapmaker.cmd`, `mapmaker.sh` and the skill folders (`.agents`, `.claude`) are the editor's: after an
  editor upgrade run `.\mapmaker.cmd skill update` to see what would change, and again with `--apply`.
- `LESSONS.md` and everything under `maps` are yours.
- To look at a map of this folder again, a draft above all: `.\mapmaker.cmd open <key>` says how (the command that
  starts this folder's test server, the address of the project on it, and `.\mapmaker.cmd server stop` after).
- If the editor was moved or installed again elsewhere, run the new editor's `mapmaker.cmd init "<this folder>"`:
  it finds this workspace and keeps what you changed.
- An agent that runs its commands in a sandbox (Codex does) must be allowed to write in this folder and to reach
  addresses on this computer, where the workspace's test server runs: in Codex, the workspace-write sandbox with
  network access on.
- If the agent does not find the skill by itself, tell it: "Read AGENTS.md in this folder and follow the map-making
  skill it names."
