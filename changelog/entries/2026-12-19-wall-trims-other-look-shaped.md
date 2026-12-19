### A made wall of a named look takes another look's trims

A free-form wall whose look is named by its donor mesh, and one of whose faces takes another look's trims, was left
out of the compile with an error: the compiler shapes such a wall for its storeys, openings and cells
(`donor_shape` in [compiler_tables.py](../../tools/editor/compiler_tables.py)), and it gave that shape the looks its
faces show from the catalogue but not the looks their trims come from. It now reads both the same way
(`looks.resolved_faces` on `sides` and `trims`), so such a wall compiles and builds as its page draws it.

- **How it was found:** the stage's trial build (a CROWN wall with the Fast Food dining wall's trims on one face) was
  refused at its compile.
- **Checked:** a compiler test of such a wall with a window, its Build numbers keeping the trims and no look measured
  from its donor ([test_compiler_zones.py](../../tools/editor/tests/test_compiler_zones.py)
  `test_trims_of_another_look_on_a_wall_of_a_named_look_are_shaped`), failing before the change with the error the
  trial gave; the `editor` suite's trims tests.
- **For agents:** nothing new to find: `mapmaker check` and `mapmaker build` of a project holding such a wall now pass
  where they stopped at the compile; the test above holds it.
