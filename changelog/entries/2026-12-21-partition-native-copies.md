### Split copy batches in source order with one pass over the decisions

[The compiler's native split](../../tools/editor/native_edit.py) makes the default ladder list
once and collects the remaining patch indices as it visits each copy. Break groups are resolved
first. [New cases](../../tools/editor/tests/test_copy_partition.py) check the order on both sides,
sparse ladders, assemblies, original actors, wall groups, optional data and input preservation.

On the [isolated copy workload](../../research/experiments/EXP-228-editor-review.md), five warm
calls gave these median milliseconds before and after in the same session.

| Copies | Before | After |
| ---: | ---: | ---: |
| 500 | 0.85 | 0.28 |
| 1,000 | 2.66 | 0.57 |
| 2,000 | 8.77 | 1.15 |
| 4,000 | 32.64 | 2.23 |
| 8,000 | 121.27 | 5.03 |

First calls at 8,000 took 121.32 and 4.91 ms. The 4,000-copy ladder case went from
26.26 to 2.86 ms and the mixed group from 19.74 to 2.06 ms. The largest copy batch in
the standard inputs contained only 17 copies and took about 0.02 ms either way.

Passed 49 focused tests. All 2,424 calls in the [compiler recording](../../tools/editor/tests/compile_record.py)
matched across 847 tests with four fixture skips. The [Build recorder](../../tools/editor/tests/build_outputs.py)
matched all 16 named inputs in quick and simulated baked modes. It substitutes the lighting
pass and has no dedicated inputs for five newer lanes. Separate tests covered durability,
break assets, starter ground and Council missions. Agents still reach the same split through
`mapmaker build`. There is no new setting or command.
