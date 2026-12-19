### The project menu's browser check follows the header and the Map menu as they are

[browser_projects.py](../../tools/viewer/tests/browser_projects.py)'s `project-menu` check still expected the Map
menu's two Open buttons and the Map button right after the Project button. The user's assets added a third button,
An asset…, and the asset view's own button stands between Project and Map, hidden unless a model is open. The check
now expects the three buttons and looks for the next button that is shown.

Checked: the `whole` browser run passes this check again (it then stops at `play-area`, which is looked into
separately). A test only: no agent behaviour changes.
