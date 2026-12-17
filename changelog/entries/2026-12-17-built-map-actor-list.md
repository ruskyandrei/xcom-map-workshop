### Imported builds leave deleted pieces out of the scene

Build empties the level slots for removed actors but keeps their data in the package. Opening that package
used to draw old and new placements together. [Export 61](../../tools/viewer/export.py) now checks the
[level actor list](../../tools/viewer/scene_metadata.py) for pieces, lights, buildings and their floors,
cursor and rebuild volumes, landings, grounded ships and [decals](../../tools/viewer/decals.py). The editor
prepares older exports again on open. A readable empty list places nothing. If the list cannot be read,
the previous fallback still applies. The Effects view keeps its inspection markers but
[previews removed emitters only when picked](../../tools/viewer/web/effects_rules.js).

The [guide](../../tools/release/guide/guide.html#import-map) explains how the saved changes, original map and
mission records relate. A project opens on its base with an empty undo history. Importing a build starts
from the package and can keep the original map family and mission descriptions. This change leaves the
project format, loading order and generated mission records alone.

Agents can follow [the installed skill](../../tools/mapmaking/skill/references/published-projects.md) or
`mapmaker scene pieces --help`. Run `mapmaker prepare <map>` and `mapmaker scene pieces <map> --each` to
check the placements. [Scene study](../../tools/mapmaking/scene_study.py) and the
[spawn list](../../tools/mapmaking/map_doc.py) exclude records marked as absent from the level.
The [command test](../../tools/mapmaking/tests/test_scene_study.py) imported a package with cleared slots.
Before the fix it reported both crates and both lamps. Afterwards only the replacements appeared.

Checked a separate Office Paper build in a temporary library. The export went from 3,481 to 2,424 mesh
components and from 637 to 520 lights. Every remaining one was in the level, including 184 hidden
components. A headless editor matched all 2,424 pieces, 519 point and spot lights and one fixed sun.
No unlisted emitter drew particles. Targeted viewer, bake, mapmaker, page, guide and repository checks
passed. The report contained logs only for the affected map, so its exact build and a battle remain untested.
