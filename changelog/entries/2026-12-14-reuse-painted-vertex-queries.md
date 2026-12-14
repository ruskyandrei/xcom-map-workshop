### Group paint lookups on generated walls and reuse source settings

[Generated wall paint](../../tools/bake/frac_walls.py) searches per material slot. A spatial index resolves
unambiguous matches and the original donor order resolves ties, including coincident vertices. The quick
build reuses a source actor's median lighting sample. [Piece copies](../../tools/bake/native_copy.py) resolve
the source's flags once per package writer, applying each copy's specific flags separately.

Checked selected bake tests including [paint ties, missing slots and duplicate positions](../../tools/bake/tests/test_frac_walls.py)
and the native copy tests. Compared quick builds of two projects with many painted walls against their previous
packages. No game test. This operates behind the same agent and editor build commands.
