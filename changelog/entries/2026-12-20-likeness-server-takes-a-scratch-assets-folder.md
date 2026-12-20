### The likeness measure's test server is given a scratch assets folder

[likeness.py](../../tools/lab/likeness.py)'s `editor` command starts a test server with scratch projects, prefabs,
builds and logs; it now passes a scratch `--assets` folder too, so a server of the asset library's editor never opens
the settings' assets folder (the one its Builds capture models from). Nothing else of the tool changed: the page's
look, floors, camera and `grabView` hooks it drives are the same names.

- **Checked:** the server's command line, read while the twelve Game look shots of the shot list were taken, named
  the scratch folder; the settings' assets folder, absent before the run, was still absent after it, and the
  settings, projects, prefabs, builds, imported maps and the cache's four maps were as before. The tool's `score`
  gave the recorded scores of the stages it scored before (e4, e5) exactly. The `repo` suite.
- **For agents:** none. A lab tool, not shipped; no `mapmaker` command or skill text names it.
