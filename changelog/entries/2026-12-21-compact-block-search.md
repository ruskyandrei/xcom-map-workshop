### Add a verified smaller encoding for final package blocks

The [LZO writer](../../tools/upk/lzo1x.py) can search each literal position, use short near
matches and defer a short match for a longer one. [Package editing](../../tools/upk/package_edit.py)
can apply that search after its usual block decisions, including to already compressed blocks.
It keeps ties, shares identical inputs, reports additional bytes saved and checks every changed
block against the logical bytes of the normal output. The default encoding stays identical for
source generation and all existing callers.

Exercised the [stream walker and boundaries](../../tools/upk/tests/test_lzo1x_compress.py) and
[package checks](../../tools/upk/tests/test_package_edit.py), including serial and parallel output,
repeated compression, incompressible data, unread spans and deliberately bad encodings. The
repository checks passed. This is a writer primitive with no new installed agent command until
the Build options are wired. No in-game loading check was run.
