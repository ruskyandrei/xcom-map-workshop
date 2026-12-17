### Planned faster project opening and independent map names

Prepared a private implementation plan and three offline layout options. The plan extends the
[import correction](../../tools/viewer/export.py) with a build, import and rebuild check.
It covers [opening saved projects](../../tools/viewer/web/document_session.js) without drawing
deleted originals first, retaining them for copies and Reset all, and measuring the first usable view.
It also proposes an optional game identity with a preview of the [mission records](../../tools/editor/build.py)
and checks for [campaign installs](../../tools/viewer/installs.py) and [map packs](../../tools/viewer/manager.py).

Checked project dependencies in a separate cleared layout, the example's current mission names using
the existing build logic, links, command parsing and test selections. Exercised the three mockups
at four window widths. The layout choice, speed measurements and game checks remain open.
Planning changes no installed behaviour. The plan includes discovery through
[mapmaker settings](../../tools/mapmaking/map_settings.py), the shipped skill and behaviour tests
with the future implementation.
