### Shape checks: a triangle with no area no longer stops G3

- [check.py](../../tools/shapes/check.py)'s open-edge check (G3, `edge_closure`) looks from each open edge into the
  half-space beyond it, by the edge's own triangle. A triangle with no area (three points on a line) gives no such
  direction, and the ray caster refuses a ray with no direction: the whole check run of a built map that held one
  such triangle ended with "a ray with no direction" and no findings. Such an edge now counts as closed (nothing of
  its triangle is drawn), and the rays of the other edges are cast as before.
- Met on a quick build of a generated map with made ground (a rise and a creek cut to outlines) on a cleared landed
  large scout map.
- Checked: a new test, `OpenEdges.test_a_triangle_with_no_area_is_passed_over`
  ([test_checks.py](../../tools/shapes/tests/test_checks.py)), fails without the change with that error and passes
  with it; the `shapes` suite's `test_checks` tests pass.
- Not done: which piece of that build holds the triangle was not looked for.
