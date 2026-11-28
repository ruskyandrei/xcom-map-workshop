### The browser checks' --all reaches its end: the build-light check and --all's own printing

Two more faults stopped `browser_smoke.py --all` before its end, once the whole run passed `time-of-day`:

- **`build-light`** read the Build's light line in View options after choosing the Game look; since the look's switch
  moved to the bottom bar (27 November), that click closes View options, so the line was hidden and the check failed
  on the page's right text. [browser_build_light.py](../../tools/viewer/tests/browser_build_light.py) opens View
  options again to read it.
- **`--all` itself** stopped with a `UnicodeEncodeError` printing a failed run's last line into a file (Windows' code
  page lacks some characters a check's words hold). [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)
  `run_all` prints in UTF-8.
- **Checked:** `--only build-light` passes on a test server (it failed before); the whole run reached `build-light`
  with every check before it passing.
