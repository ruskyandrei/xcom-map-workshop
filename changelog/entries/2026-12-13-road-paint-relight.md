### Relight thin strips of road paint when the sampling grid misses them

The [baker](../../tools/bake/relight.py) now samples bounced light at the texels an edit reaches
when the usual grid leaves no nearby samples. This removes KB-67 from the
[known bugs](../../KNOWN-BUGS.md). [F-359](../../research/findings-register.md) records the cause.

The [regression test](../../tools/bake/tests/test_faster_bake.py) covers two separated strips.
In [EXP-149](../../research/experiments/EXP-149-road-paint-relight.md), the affected component on
three atrium mall revisions and three complete Fast Food relights finished without failures. The
paint kept its bake in those edits. A test light changed all six reached texels on Fast Food.
Checked offline with the focused bake tests and the repo suite. No battle check.
