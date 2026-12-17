### Start a flat map in the browser and preview its identity in Map settings

[New map](../../tools/viewer/web/new_map.js) sits beside Import in the [map browser](../../tools/viewer/web/map_menu.js).
The form checks the project name, optional game title, dimensions and Abduction record before creating a
project. Back keeps the previous filter. Creation waits for the author's unsaved-work decision. The
[opening page](../../tools/viewer/web/app.js) can restore a missing local starter from the saved recipe.
The [mission picker](../../tools/viewer/web/clear_map.js) keeps the starter's single supported record.

[Map identity](../../tools/viewer/web/identity_settings.js) is folded into Map settings. Its preview shows
the family, old and new names, landing zones, source records and any blocked missions. Variants remain
the default for existing maps. [Project state](../../tools/viewer/web/project.js),
[save and recovery](../../tools/viewer/web/document_session.js) and [Reset all](../../tools/viewer/web/delete_reset.js)
keep the policy through edits, undo and copies. [Manage projects](../../tools/viewer/web/manager.js) shows
incompatible modes and warns before updating a pack whose identity changed.

The [overview](../../README.md) and [installed guide](../../tools/release/guide/guide.html) explain both workflows. Agents can discover
the same previews with `mapmaker blank --help` and `mapmaker settings identity --help`. Check the returned
family and mission records against Build. [Release tests](../../tools/release/tests/test_release.py) require
the command modules, page code and help. [EXP-172](../../research/experiments/EXP-172-independent-starter.md)
records the offline starter and lighting checks. [F-416](../../research/findings-register.md) remains open.

Checked the [New map browser flow](../../tools/viewer/tests/browser_new_map.py) on disposable data, including
Back, unsaved cancellation, record selection, actual creation, reset, undo, Save as and reopening. Also checked
title validation, Enter and Escape, lost-tab recovery, three window sizes, projects and output names, Clear map,
Map settings, Build lighting, [identity equality](../../tools/viewer/tests/project_identity_test.mjs), selected
Node and Python checks, repository and release checks. No game was launched. Real campaign use and the plain
Enemy Within starter still need testing.
