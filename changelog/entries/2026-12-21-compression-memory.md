### Bound work queued for package compression

The [package writer](../../tools/upk/package_edit.py) sends 96 blocks at a time to the same
worker pool. It keeps views of inherited data, releases the table scan before compression and
writes completed chunks without joining the entire file twice. The on-disk readback still
checks the complete package. This affects both build paths internally. Agent flags, results
and discovery remain the same through `mapmaker build`.

[Codec and writer tests](../../tools/upk/tests/test_package_edit.py) include serial and
parallel equivalence, a deliberately failed second batch, input guards and damaged outputs.
Repository checks passed. On one copied 85.94 MB input, the parent peak working set fell
from 622 to 488 MB with the same 58,019,488-byte output and digest. Times were 9.84 and
12.15 seconds under concurrent work. The memory reading excludes worker processes.
