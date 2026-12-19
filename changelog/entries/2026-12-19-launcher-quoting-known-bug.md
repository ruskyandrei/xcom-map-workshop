### A known bug: the workspace's launcher from Git Bash with a quoted argument

Running the map maker's acceptance flow for game materials by name from a scratch workspace found that
`./mapmaker.cmd` called from Git Bash with a quoted argument holding a space (`new URB_Bar "Named walls"`) runs
nothing when the workspace's path has a space: cmd names the path up to its first space as no command. PowerShell
and cmd run the same line. Not fixed here (the launcher is not this stage's): [KNOWN-BUGS.md](../../KNOWN-BUGS.md)
KB-126, [F-655](../../research/findings-register.md).

Checked: the same command from Git Bash and from PowerShell in the scratch workspace.

Agent use: an agent in Git Bash runs the editor's Python on `tools/mapmaking/mapmaker.py --workspace <workspace>`, or
PowerShell, until it is fixed.
