### Ctrl+S saves the name being typed, and a text field keeps its clipboard keys

Fixes KB-189. In the material view and the model view, a name typed and Ctrl+S pressed before leaving the field was
not part of the save: the view's key handler saved before the field's change committed it, so a draft material was
saved under its proposed name, and a saved material or a model said there was nothing to save. The same handlers
also took Ctrl with C, V, X and A from a text field.

- [view_keys.js](../../tools/viewer/web/view_keys.js), a new pure module both handlers ask: which Ctrl keys in a text
  field are the field's own (undo, redo, cut, copy, paste, select all), and `commitTyping`, which commits the field
  being typed in before a save as leaving it does (a tag being typed is added as Enter adds it).
- [material_view.js](../../tools/viewer/web/material_view.js) and the keyboard handler of
  [asset_view.js](../../tools/viewer/web/asset_view.js): Ctrl+S commits the field first, then saves; the field's own
  Ctrl keys go to it; Ctrl+O and the map's other keys are still refused there while a document is open. The
  contracts' section 27i and ARCHITECTURE.md's material view row name the module.

Checked first in a headless browser on the unfixed page (a scratch server on a test port): a draft's typed name and
Ctrl+S saved it as its proposed name; a saved material's typed name and Ctrl+S left it at revision 1 under its old
name; a model's left it unsaved; a keydown of Ctrl with C, V, X or A in the name field was prevented. The
`material-view` browser check now types each name and saves by Ctrl+S (the draft, the material saved as new, a copy
of the fixture model in the model view), reading the saved records back, and presses the clipboard keys in the name
fields, which those parts failed before the fix. `view_keys_test.mjs` holds the module's rules; `web_names.py` is
clean over the changed page modules.

Agent use: the keys are the page's alone; no `mapmaker` command or API goes through a view's key handler, so no agent
behaviour changes.
