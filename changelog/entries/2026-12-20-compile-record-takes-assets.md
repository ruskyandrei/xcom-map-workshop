### The compile recorder takes the captured assets and materials

[compile_record.py](../../tools/editor/tests/compile_record.py) wraps `compiler.compile_project` to record every
compile the editor suite makes. Its wrapper still had the signature from before the asset library: no `assets`, no
`materials`. So each of the 80 tests that compile a placed model or a material from pictures raised `TypeError`
under it, and `record` called the record of the suite one of a failing suite. That held on this stage's base too.

The wrapper now passes both through. It records the captured assets by their table (`asset_pins.Pins.table`: rows,
digest and tool versions, never their folder) and the captured materials whole. Each goes into the call's inputs only
where a test gives it, so a call without them hashes as it did before.

Checked: `record` on this stage's base, with this wrapper, and on its head both ran the editor suite whole with no
failure (821 and 824 tests). `compare` found the two the same in every call that places no deck model.

Agent use: none. This is a tool of the change gate, run by hand (`compile_record.py record --out <file>`); no
`mapmaker` command, help or skill text names it.
