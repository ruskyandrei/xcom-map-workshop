### Build damaged props under switchable lamps

A Quick Build could stop while checking a damaged mesh that received a new
local shadow. [The writer](../../tools/bake/native_copy.py) now gives
[the state check](../../tools/bake/prop_state.py) the exact shadows added
to that component. Its first detail level must contain the original swap
list followed by those verified maps in order. Package contents and the
independent light and texture checks stay unchanged.

The [regression](../../tools/bake/tests/test_prop_state.py) reproduced the
failure on a damaged window, then checked the finished package and rejected
missing, extra, reordered and wrong shadows. Targeted prop and lamp tests
passed. In a disposable workspace, the existing `mapmaker api group` and
`mapmaker build <key> --quick` route built a damaged window beside a lamp
linked to a prop. The lamp reached 38 components and the window retained
its swap list with one added shadow. A Quick Build of Museum Square that
had stopped at this check finished with all 1,310 copies included.
The Bar floor check still reported one error and nine cautions, matching
the original map's totals.
No new command, control or battle check was needed for this readback fix.
