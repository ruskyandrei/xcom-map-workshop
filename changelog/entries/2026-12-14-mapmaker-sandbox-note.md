### Map maker: what an agent's sandbox must allow

- [guide.html](../../tools/release/guide/guide.html), [GETTING-STARTED.md](../../tools/release/GETTING-STARTED.md)
  and the workspace's own [README](../../tools/mapmaking/templates/README.md): an agent that runs its commands in a
  sandbox (Codex does) must be allowed to write in the workspace's folder and to reach addresses on this computer,
  where the workspace's test server runs; in Codex, the workspace-write sandbox with network access on.

Checked: a Codex session made a whole map in a workspace under that sandbox; the `release`, `repo` and workspace
tests.
