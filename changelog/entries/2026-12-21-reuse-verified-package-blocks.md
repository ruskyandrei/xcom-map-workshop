### Verify fixed-size edits using unchanged source blocks

[The writer](../../tools/upk/package_edit.py) reads one snapshot and checks any supplied
packed bytes against it before a verified edit. For a flat source, conversion to the
compressed layout verifies the original logical bytes. The destination is read back from
disk. [The decoder](../../tools/upk/decomp.py) reuses a block only at the same logical
position with identical packed bytes and expanded size. The pristine image stays separate
from the edited expectation. Verification bypasses disk hints and process entries whose
blocks cannot be traced to a decode. The unverified intermediate used by the growing
writer retains its existing behavior.

Timed a five-byte change in one block, alternating the old and new writer on the same input
for six distinct outputs. All file bytes and reports matched. For Bar, the first write
took 1,528 ms before and 811 ms after. The next five with a warm source had medians of
805 and 81 ms. Read-back reused 223 blocks and decoded one. For a 20,565-byte synthetic
package, first writes took 4.7 and 6.0 ms and warm medians were 5.2 and 5.0 ms. Separate
whole decodes matched both. Repeating an already cached Bar output gave medians of 64 and
69 ms in a separate trial.

All 100 selected package and 20 bake checks passed. [Regression tests](../../tools/upk/tests/test_package_edit.py)
exercise forced and ordinary no-ops, cross-block edits, source replacement, stale packed
bytes, normalised input and damage to changed blocks, reused blocks and untouched header
bytes, including stale disk and process images. This is internal to the existing
`mapmaker build` path. Agent discovery and the package format are unchanged. No game run.
