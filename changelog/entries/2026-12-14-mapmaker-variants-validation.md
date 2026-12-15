### Start with the original layout, fork variants and validate a saved map

Help now links to [Working with AI agents](../../tools/release/guide/guide.html#agent-maps)
from the [existing menu](../../tools/viewer/web/index.html). The [skill](../../tools/mapmaking/skill/SKILL.md)
shows how to keep the game layout with [new --keep-layout](../../tools/mapmaking/page_steps.py),
make an independent [variant](../../tools/mapmaking/map_generator.py) including existing edits,
and [validate](../../tools/mapmaking/map_validation.py) one save and its build. Use the parent
snapshot for comparisons. A UFO mission needs a matching layout and separately authored damage.

Checked with the mapmaking, release and repository tests and an intact Urban Bar project in a
scratch editor. The unchanged map correctly needed an edit to build. After a cover block was
added the quick build completed and validation reported skips and the existing sign on two
building floors. The report describes offline checks. No game or personal editor write.
