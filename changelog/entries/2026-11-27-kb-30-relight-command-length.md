### KB-30: a baked Build of about 580 copies or more stops when it starts the relight

A third build report on Act1_IntroLevel (0.7.2) stopped in `native_copy.py` with `[WinError 206] The filename or
extension is too long`. The cause is registered, not fixed: the relight's command line names every copy the Build
makes in the map, about 53 characters each, and the project's 589 copies (its two buildings moved whole) take it past
Windows' 32,767 characters. The finding names the other per-item argument lists that can grow the same way and what
a fix needs.

- Where: [KNOWN-BUGS.md](../../KNOWN-BUGS.md) (KB-30 added) and
  [findings-register.md](../../research/findings-register.md) (F-235).
- Checked: the reported project built again on main stops the same way (its relight command 33,160 characters
  here); its earlier revision, 574 copies, built with a 32,367-character command; the reported project builds with
  `build.py --quick`; the logged command's arguments counted by kind.
- Known gaps: no fix; the other per-item lists (`--moved-in-place`, `shell.py --floor-off`, `stream_copy.py
  --hide`) are read from the code, not run.
