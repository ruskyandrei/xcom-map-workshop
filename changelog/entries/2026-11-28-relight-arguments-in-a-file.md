### A baked Build with hundreds of copied pieces starts its relight (KB-30 fixed)

A baked Build no longer stops with `[WinError 206] The filename or extension is too long` when it starts the relight
(KB-30, F-235; a report on Act1_IntroLevel that moved the map's two buildings whole, 589 copies). The relight named
every copy on its command line, which Windows holds to 32,767 characters. Every list of pieces a tool of the Build
takes now goes in a file that its command names as `@FILE` (argparse's own: one argument a line), however long it is.

- **The relight**: `relight_command` writes every per-piece argument (the copies of the map's own pieces, of other
  maps' and made from numbers, the pieces and lights taken out, the pieces moved in place) to
  `<variant>.relight-args.txt` beside the variant in the build's `lit` folder; the paths and the options stay on the
  line. `relight.py`'s parser is a function of its own, `arguments()`. The file past 100 hidden pieces and its two
  options (`--remove-caster-list`, `--remove-light-list`) are gone: one road for every Build.
- **The shell and the stream copies**: `shell.py`'s `--floor-off` (every piece whose Floor flag is off, on a grown or
  cleared grid) and `stream_copy.py`'s `--hide` go the same way, written by the Build to `shell-floor-off.txt` and
  `stream-hide-<stream>.txt` in its work folder.
- **A net**: a command past 32,000 characters stops the Build with a sentence that says so, in place of WinError 206
  (`procs.command_too_long`, asked by `Build._run` and before the relight starts).
- Where: [native_copy.py](../../tools/bake/native_copy.py), [relight.py](../../tools/bake/relight.py),
  [shell.py](../../tools/bake/shell.py), [stream_copy.py](../../tools/bake/stream_copy.py),
  [build.py](../../tools/editor/build.py), [procs.py](../../tools/viewer/procs.py);
  [KNOWN-BUGS.md](../../KNOWN-BUGS.md) (KB-30 taken out) and
  [findings-register.md](../../research/findings-register.md) (F-235 fixed).
- Checked: [test_native_copy.py](../../tools/bake/tests/test_native_copy.py): a made-up state of 5,000 copies, 3,000
  hidden pieces, 150 cleared lights and a moved landing gives a relight command under 4,000 characters (over 250,000
  before), and parsed back through `relight.arguments()` every list is as the state held it; the hidden sky dome's
  test and [test_native_spawns.py](../../tools/bake/tests/test_native_spawns.py) read the command the same way.
  [test_build.py](../../tools/editor/tests/test_build.py): the shell's floor-off names and the stream copy's hidden
  pieces read from their files; 2,000 pieces with Floor off keep the shell's command under 2,000 characters, read
  back by shell.py's own parser; a command past the limit stops with its reason. The full bake suite.
- Known gaps: the reported 589-copy project was not at hand; the made-up state stands in for it. The relight's log
  line no longer shows each copy: they are in the file it names, kept in the build's `lit` folder.
