### The time-of-day check presses the sun's marker in the view, not under clear-map's banner

The browser check `time-of-day` ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) `check_time_of_day`)
failed in the whole run at the marker's drag in the Lights view (`viewer.timeOfDay().dragging` false) on a run quick
enough. Its cause: `clear-map`, two checks earlier, unticks Plain EW on the last zone that has it, and the page says
why in the project banner for eight seconds (zones_wiring.js, since a82bb2ae on 28 November); `time-of-day` frames the
map before its drag (since 295ee92d, the same day), which puts the Bar's moon at the top of the view, under that
banner, so a run that came there within the eight seconds pressed the banner and not the view. A slower run found the
banner gone and passed, which is why the check failed on some runs and caches and not on others. The editor is right:
the banner is a passing message with its own ×.

Now `clear-map` closes the banner with its × once it has read it (and checks it is hidden), and `time-of-day` waits
for a drawn frame after framing (the marker drawn while the Map settings window was open stood where the last framing
had the sun until the next frame) and asserts that the point it presses is the view's own canvas, naming what covers
it otherwise, so a cover of the marker is said and not met as a drag that never began.

Checked on test servers with a scratch cache exported today: the run's checks up to and with `time-of-day` failed
(the banner found over the marker at the moment of the press), and pass with the change; with `clear-map`'s close
taken out again the check stops with "the marker at [876.9, 119.3] is under projectBanner, not the view".
