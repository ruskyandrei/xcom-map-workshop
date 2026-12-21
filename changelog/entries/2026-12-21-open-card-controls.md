### Share Open window card navigation and focus

The [Assets](../../tools/viewer/web/asset_library.js) and
[Prefabs](../../tools/viewer/web/prefab_browser.js) sides of Open now use the same
[dialog controls](../../tools/viewer/web/modal.js) for moving between cards, typing in
search, marking the selection, keeping Tab on the controls and returning focus on close.
Each side still owns its selection and file actions. Maps keeps its separate row and
confirmation behaviour.

[Token comparison](../../tools/repo/moved_code.py) matched the card lookup, movement and
close functions from both sides after substituting a live selection read and a callback
to clear the active action. The keyboard, Tab, buttons, highlight and opening focus
blocks also matched. [Control tests](../../tools/viewer/tests/modal_test.mjs) cover
arrow keys, Enter, search, Escape, Tab, side switching and a removed opener. Seven
targeted Node files and the page name check passed. Browser keyboard wiring has no
effect on installed agent commands or their discovery.
