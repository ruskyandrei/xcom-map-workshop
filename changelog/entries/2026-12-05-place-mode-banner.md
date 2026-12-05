### A place mode shows as a banner that stays until the mode ends

While the next click places something, the hint line at the top of the view is a banner ([hints.js](../../tools/viewer/web/hints.js),
[style.css](../../tools/viewer/web/style.css) `.hint.place`).
- It is larger (14 pixels), with the kind's icon, what a click places and Esc to stop.
- It stays for as long as the mode lasts, where the spawn points' hint went after two and a half seconds.
- A notice meanwhile shows in a smaller line under it and goes, the banner staying. An example is the EXALT list's
  "Placed a point of Wave 1 (3 now)" while points of a stage are placed one click after another.
- It covers every place mode:
  - a piece (the Add panel's, a paste);
  - a spawn point and a radar array ([spawns_wiring.js](../../tools/viewer/web/spawns_wiring.js));
  - the EXALT list's hold area, operative's start and stage points ([exalt_wiring.js](../../tools/viewer/web/exalt_wiring.js));
  - a landing zone ([zones_wiring.js](../../tools/viewer/web/zones_wiring.js)).
- The words of a spawn point's or zone's mode are kept in `placeBanner` ([editor_state.js](../../tools/viewer/web/editor_state.js)).
- [UI-GUIDELINES.md](../../UI-GUIDELINES.md) says so under the hint line.

The box-select browser check now expects the bar's wording since the EXALT view ("1 inside: 1 piece"); the branch had
changed the words and left the check behind ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)).

Checked:
- headless on the Liquor Store: a stage's + shows the banner (14 pixels, the class `place`), still there after three
  seconds; a click places a point with the notice under it, which goes while the banner stays; Esc hides it; Add for a
  radar array shows its own banner;
- the browser checks api-names, spawns, adding, copy-drag, box-select and exalt;
- the node and repo suites.

same-controls stopped at the Farm map, whose export was older than 56 (the Prepare window); the parts before it,
landing zones' placing included, passed.
