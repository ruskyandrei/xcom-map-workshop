### Read verified donor files while preparing the base map

[Build](../../tools/editor/build.py) uses the scanned library's digests to prepare installed donor maps while
compiling and preparing the shell. [Staging](../../tools/bake/transplant.py) avoids starting workers for
images already in the [work folder](../../tools/upk/decomp.py). Its normal lookup, digest checks and ordering
remain authoritative. [LZO decoding](../../tools/upk/lzo1x.py) handles all match types in one loop.

Checked 132 editor and 68 package tests including [changed, absent and duplicate donors](../../tools/editor/tests/test_build.py).
Compared decoded bytes on a large package. No game test. This runs automatically through the existing
`mapmaker build` interface in both modes, with no change to help or agent actions.
