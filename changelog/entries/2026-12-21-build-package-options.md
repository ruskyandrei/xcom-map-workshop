### Choose smaller packages and an independent painted ground resolution

[Build](../../tools/editor/build.py), the [Build dialog](../../tools/viewer/web/build_options.js)
and [Project Manager](../../tools/viewer/web/manager.js) offer extra lossless compression on
final packages. It preserves the normal logical block data and reports additional savings.
[Shared intros](../../tools/viewer/manager.py) honour the option too. A separate, initially
unchecked choice limits [painted ground](../../tools/bake/baked_writer.py) to the existing
linked mip levels up to 256 pixels per side. It removes fine detail for that build only.
Normal builds keep their existing settings and image quality. The [queue](../../tools/viewer/buildqueue.py)
retains both choices through dispatch and recovery. [Result details](../../tools/viewer/builds.py)
include package size, extra compression savings and available receiver counts.

Find the choices through [mapmaker build --help](../../tools/mapmaking/map_runs.py) and
[the installed skill](../../tools/mapmaking/skill/SKILL.md). Use `--compact` for lossless
compression, adding `--paint-256` only for the detail tradeoff. The command checks the selected
options as part of each attempt’s proof. [Agent tests](../../tools/mapmaking/tests/test_map_runs.py)
check the queue, both options, a server ignoring a request and a changed manifest.

Checked the viewer, queue, manager, editor compression, paint, agent and Node tests and the
repository checks. An isolated Quick build reduced the installed set from 21.71 to 20.33 MB.
All 484 decoded blocks matched the ordinary build. The browser check used a scratch project
and dry play. No package was installed or checked in battle.
