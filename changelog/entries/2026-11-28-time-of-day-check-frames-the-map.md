### The time-of-day browser check frames the map before it drags the sun's marker

The browser checks' whole run stopped at `time-of-day`, so every check after it in the table (the cover blocks,
Align, the lights and the rest) went unrun by `--all`. The check presses the sun's marker where it is drawn, and an
earlier check of the run (`clear-map`) leaves the camera where the marker projects off the view: the press met
nothing and the drag never began. Alone, or on a map just opened, the check passed. Nothing in the page was wrong.

- **Changed:** [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) `check_time_of_day` frames the map
  (`viewer.frame()`, as the map opens) when it shows the Lights view, and says so when the marker is off the view
  rather than failing on the drag.
- **Checked:** `--only clear-map,map-settings,time-of-day` on a test server passes (it failed at the drag before);
  `time-of-day` alone passes as before.
