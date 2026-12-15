### Draw visible Add pictures first

[This map and This prefab](../../tools/viewer/web/pieces.js) keep the text buttons in keyboard
order and allocate canvases only for visible rows and a short margin. [Placeholders](../../tools/viewer/web/style.css)
keep row and card dimensions. Scroll, resize, search and closing replace the queue synchronously.
This deliberately retains lightweight text rows for focus, accessibility and browser search.

[Browser checks](../../tools/viewer/tests/browser_smoke.py) verified bounded canvases at both ends
of Bar's list, drawing on return, filtering, placing, floor tiles and maximized cards. Previously
every entry received a canvas on open. There is no installed command change, as agents use catalogue
queries and rendered shots independently of the Add panel.
