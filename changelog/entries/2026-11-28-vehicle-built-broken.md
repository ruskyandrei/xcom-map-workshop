### A car or van built broken takes its state whole

The broken props plan's D2 for assemblies (S21, decision 6), built on the car parts work (S22): a car or van given a
state is built in it whole, every part by its own looks.

- **The compiler** ([state_edits.py](../../tools/editor/state_edits.py)): the whole's state is its members' records'
  highest. A part with that state's look is built so; a part whose look is gone (a car's door, a light bar, a van's
  back door) is taken out: deleted where it stands, left out of a move with its original deleted, left out of a copy,
  as a part edited on its own is since S22; the glass is broken out when the whole is destroyed, so the car's core
  (its body and glass) stays whole and a van's building follows its cab. Where it stands, `assembly_in_place` and
  `finish_in_place` (once every record is read); moved, `moved_assembly` before the compiler's `assembly_overrides`;
  copied, `copied_assembly` before `assembly_added` ([compiler.py](../../tools/editor/compiler.py), three hooks). A
  note says what the whole became; a vehicle with no part that has the look is noted and built whole.
- **The Build** ([prop_state.py](../../tools/bake/prop_state.py)): `glass_out` paints every fragment of a car's glass
  out on its component (letting a component that keeps its fragments go of them), where it stands or on its clone;
  `built` picks it or `apply` by the piece's class, and `check` reads it back.
- The contract: [editor-contracts.md](../../research/editor-contracts.md), section 17.
- **Checked:** `editor`: [test_compiler_states.py](../../tools/editor/tests/test_compiler_states.py) (a car and a van
  built destroyed where they stand, a car moved and built destroyed moving as a car of the parts it keeps with no
  split warning, a copy of a car built destroyed without its gone part, a copy with no state whole); `bake`:
  [test_prop_state.py](../../tools/bake/tests/test_prop_state.py) (URB_Bar's sedan built destroyed with its glass:
  every fragment painted out, read back).
- **Known gaps:** the game run (the plan's D5) has the sedan and the van to look at.
