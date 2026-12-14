### Reviewed creating a map, handing it over and editing it across sessions

Recorded KB-92 to KB-96 in [Known bugs](../../KNOWN-BUGS.md) and F-401 to F-405 in
[the findings register](../../research/findings-register.md). [EXP-158](../../research/experiments/EXP-158-mapmaker-review.md)
gives the reproductions and the checks a fix should pass. The most serious case needs two different
copies of the same project at the same revision. After a fetch, a put can undo the user's edits.

Checked the [installed entry instructions](../../tools/release/INSTALLED-AGENTS.md), the
[workspace skill](../../tools/mapmaking/skill/SKILL.md), both [examples](../../tools/mapmaking/examples)
and the [guide](../../tools/release/guide/guide.html#agent-maps) against the command help.
The guide still counts four commands that reach the editor. The workspace instructions list six
read operations and five that can write with `--apply`, including recovery. The guide shows how to
request a new map but omits the existing-project example in `examples/depot-gate`.

Used a fresh workspace for `init`, `doctor` and `maps`, two disposable editors for transfer and
draft checks, and synthetic maps for the route and reporting checks. The mapmaking suite passed
with all five real-map checks across two runs. The second covered the cases skipped while the
clean checkout lacked the local renderer. The release and repo checks passed, including the
structure tests run separately. The five findings came from additional review cases.

No game launch, personal project changes or release publication. This review changes the records
only. The commands, agent discovery and installed guidance are unchanged. All five findings remain open.
