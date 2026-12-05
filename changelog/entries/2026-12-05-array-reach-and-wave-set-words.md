### An array far from its reinforcements noted, and a wave set in words

The EXALT missions plan's D-3 and D-2, the compiler's side:

- [stream_edits.py](../../tools/editor/stream_edits.py) `array_reach`: a note (`mission-array-far`, with `tiles`) for a
  covert extraction's array, as the project leaves it (moved, renumbered or added), more than 22 tiles across the floor
  from every point of its reinforcement set (D5: the game's own 40 arrays stand within 21.18, F-329).
- [missions.py](../../tools/viewer/missions.py) `wave_set_words`: what starts a wave set in words ("By turns", "After
  the transmitter", "After the data relay", "Array N's reinforcements"), with the cases web/missions.js's twin passes
  too in [wave_set_cases.json](../../tools/viewer/tests/wave_set_cases.json).

Checked: [test_stream_edits.py](../../tools/editor/tests/test_stream_edits.py)
`test_an_array_far_from_its_reinforcements`, [test_wave_sets.py](../../tools/viewer/tests/test_wave_sets.py); the
editor suite. The page's twin comes with the page work.
