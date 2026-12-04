### A mirrored copy keeps the size its original has now

Review finding 2 of the size tool review: Shift+Mirror of an added piece whose size had been reset took back the size
its source was made at. An added prop made at twice its width, then Reset size, then Shift+Mirror X gave a copy drawn
at its width but saved as `[-2, 1, 1]`, so it came back twice as wide when the project was reopened or built.

- [mirror.js](../../tools/viewer/web/mirror.js): the mirrored copy reads the size from the clip's state alone, as a
  paste does. A state with no size means 1 on each axis. The source's size is read only for an entry that has no
  state, which is a light or an effect.
- Checked with the `mirror` browser check ([browser_size.py](../../tools/viewer/tests/browser_size.py)
  `check_mirror`). It pastes the prop at `[2, 1, 1]`, resets its size and Shift+Mirrors it. The copy must be 1 on each
  axis with one axis negated, in the view and in its record, and its box must be the reset copy's box reflected. The
  check failed on the code before the fix with `[-2, 1, 1]`, and it passes after.
