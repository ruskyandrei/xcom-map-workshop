### The look picker's cards are whole again, not thin bars

- Since the Fog and colour section came into the Map settings window (27 Nov, before 0.8.0), the look picker (a made
  wall's, floor's or ground's Choose…, a room's looks) showed every card as a thin empty bar, a few pixels high, with
  no picture or name. The section's look swatches took the class name the picker's cards already had (`lookcard`), and
  its style hid their overflow: a grid item that hides its overflow may shrink to nothing, so the picker's grid, of a
  fixed height, squeezed all its rows (193 ground looks, 344 wall looks) into the panel's height. The other way round,
  the picker's style gave the fog and colour swatches its padding and background.
- The fog and colour swatches are now `fogcard`, their style and their code renamed:
  [style.css](../../tools/viewer/web/style.css), [atmosphere_settings.js](../../tools/viewer/web/atmosphere_settings.js),
  [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)'s fog and colour check.
- [browser_looks.py](../../tools/viewer/tests/browser_looks.py) now checks that the picker's first cards stand as tall
  as their 4:3 picture.
- Checked: `browser_smoke.py --only looks,map-settings` passes on a test server on the police station (the new height
  check: cards 289 pixels wide and 263 to 279 high, where they were about 14); the ground look picker and the Map
  settings window looked at in a browser (the fog and colour swatches drawn edge to edge, as designed).
- Known gap: the guide's fog-colour picture was taken with the clash, its swatches padded; it is retaken with the guide's
  next update.
