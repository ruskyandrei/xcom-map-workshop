### Stop an LZO instruction before it exceeds the declared block size

[The LZO decoder](../../tools/upk/lzo1x.py) checks literals, repeats and their trailing
literals against the remaining output space before writing them. Previously, a 13-byte
stream that expanded to 293 bytes could allocate the entire repeat before reporting that
the block was supposed to contain seven bytes. The final length check still rejects short
output. The [regression test](../../tools/upk/tests/test_lzo1x_compress.py) intercepted an
oversized write in each of five small examples before the fix.

All 95 targeted package checks and 15 viewer checks for damaged data and material lookup
passed. Decoding every eighth block from Bar and Police Station gave the same bytes across
57 blocks. For those samples, first calls took 119 and 130 ms before, 133 and 152 ms after.
Medians of five warm runs rose from 116 to 132 ms and from 126 to 140 ms respectively.
These timings cover decoding alone. Cached images skip that work.

Agents use the same package readers through `mapmaker prepare` and `mapmaker build`.
There is no new option. The existing invalid-package response carries the decoder error.
No game run.
