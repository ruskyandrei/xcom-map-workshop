### A browser check of materials made from pictures, and a saved material's zones drawn anew

The new `material-view` browser check ([browser_material_view.py](../../tools/viewer/tests/browser_material_view.py),
a run of its own in [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) `--all`, its server given the
fixture model and the settings' game install, read only) makes its pictures in the page and goes through stage L4b on
the Bar: a GIF refused with its remedy and nothing opened; a colour picture and an OpenGL normal map dropped on the
view opening a draft (each reading, the green guessed by name, changed and undone, a size chosen with its cost); the
repeat's dot dragged with Snap off (nothing rounded) and on (whole steps), undone; Close on the draft asking and saying
it is not kept; saved, and saved as new mapped Along; the Assets side's Materials and In this map; a made wall's face
given the first under Mine (drawn, one undo step, undone and redone) and its band the second (the band's texture
handles on the band, KB-142); the first saved again, the wall keeping revision 1 and its row offering "Update to
revision 2"; a ground on the Bar's floor look drawn in its donor's three materials and its top given the material
(KB-148); a model's slot bound under Choose… (Mine only), Reset, bound and saved; `mapmaker shots asset`'s page steps;
and a quick Build of the project set up only through the page, its map read back: the wall's face, the ground's top and
the model's slot each hold the material's instance.

The check found one defect, fixed here: a material saved again left the pieces naming it with their old zones answer,
so they drew the old revision and never offered the update. A save now asks every made piece naming it anew
([made_zone_wiring.js](../../tools/viewer/web/made_zone_wiring.js) `materialSaved`, from
[app.js](../../tools/viewer/web/app.js)). The `materials` run's check
([browser_material_pick.py](../../tools/viewer/tests/browser_material_pick.py)) reads Mine's new empty words.

Checked: the check passes on a test server (its quick Build read back: three components hold the instance, the wall's
fracturing one among them); the node suite.

Agent use: the check is how a change to the material view is proven; `python -B tools/viewer/tests/browser_smoke.py
--all --runs material-view` runs it on a fresh test server.
