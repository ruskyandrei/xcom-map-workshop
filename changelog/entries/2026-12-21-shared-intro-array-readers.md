### Share the landing intro's array readers

[Flight chains](../../tools/bake/intro_chain.py) and [intro copies](../../tools/bake/intro_copy.py)
now share the [native copy tool's](../../tools/bake/native_copy.py) array lookup and struct
element walk. Lookup still requires an array of the requested name. The intro keeps its
own wording for an array length mismatch.

[Synthetic checks](../../tools/bake/tests/test_intro_copy.py) cover a name shared by two
kinds of property, grown names, nested links, empty arrays, offsets and truncated records.
The move check verified the lookup and the native walker with its error text parameter.
All 49 selected bake checks and four editor checks passed, including landing changes,
pack copies, Kismet links and written map reads. Both copy tools opened their help.
This is internal to the existing Build path used by `mapmaker build`. Commands and agent
discovery are unchanged. No game run.
