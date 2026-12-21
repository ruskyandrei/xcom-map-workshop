### Stop incomplete bakes before publication

The [lighting calculation](../../tools/bake/lightmap_encode.py) handles a band with no
inside-face samples. The [relight](../../tools/bake/relight.py) records successful pieces,
failures and ordinary exclusions separately. An unexpected receiver or shadow failure
stops the writer. [Build](../../tools/editor/build.py) checks the report even on a successful
tool exit and keeps the previous package available. A lighting failure cannot trigger
a second attempt with a named copy removed. Removed KB-223 from the
[bug register](../../KNOWN-BUGS.md) and updated [F-1033](../../research/findings-register.md#toolchain).
Build also passes the expected digest to the [decoded map keeper](../../tools/upk/decomp.py)
for installed and imported maps. A New map can deliberately change its prepared work copy.

An agent runs the usual `mapmaker build <key>`. The light stage reports `failed` and
`excluded` counts when the baker runs. The failed receiver names and reasons are in
`<work>/lit/<variant>.relight.json`. [Lighting tests](../../tools/bake/tests/test_relight.py)
compare both channels and masks with and without bands and inject a failed band or shadow
beside a successful piece. [Build tests](../../tools/editor/tests/test_build.py) exercise the
same publication path with a failing child, a reported failure on a zero exit and a changed
source during preparation. Passed 52 focused bake tests and 117 editor tests. Offline only.
