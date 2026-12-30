### Include project messages in the Import notes total and copied text

Messages added while a project opens used to raise the badge alone. The
[document reader](../../tools/viewer/web/document_state.js) now gives them to the
[Import notes panel](../../tools/viewer/web/scene_start.js). Its total follows the badge,
and Copy notes includes these messages even when the scene had no import warnings.
Folded messages still copy with their full source names.

The [focused page tests](../../tools/viewer/tests/scene_notes_test.mjs) cover grouped and
project-only notes, preview duplicates, display failures and a prefab message. The browser
check used disposable projects and intercepted clipboard writes within the page. Before and
after captures showed the corrected total. At widths of 1280, 1024 and 800 pixels the panel
stayed inside the window and scrolled at short heights. Pointer and keyboard opening, focus,
copying, Escape, Save and reopening were checked. An independent reviewer inspected the
captures and reran the mixed case. All five notes counted, both project messages copied,
and there was no clipping or browser error. The system clipboard was left untouched.

This changes only the browser's display and copy action. Project data and the installed
mapmaker commands and agent guidance are unchanged.
