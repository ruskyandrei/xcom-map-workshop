### Build with Rope on maps that already use a fast-rope intro

The [compiler](../../tools/editor/skyranger_edits.py) used to refuse Rope on a map such as
EWI_ChryssalidHive, even when an added Abduction inherited a fast-rope intro. It now shares
[intro recognition](../../tools/viewer/outputnames.py) with [Build](../../tools/editor/build.py).
The [rope writer](../../tools/editor/rope_intro.py) routes the existing intro to the squad's
starts without changing the package name twice. [Mission levels](../../tools/editor/stream_edits.py)
keep their own scripted landings. When missions share that intro, or an older export lacks
EXALT landing data, the compile report explains the exception in `rope-mission-landing`.

The [Landing zones control](../../tools/viewer/web/index.html), its
[hint](../../tools/viewer/web/skyranger_wiring.js) and the [guide](../../tools/release/guide/guide.html)
describe the choice. Agents can find it in [mapmaker patch apply --help](../../tools/mapmaking/change_lists.py)
and the [editing](../../tools/mapmaking/skill/references/editing-a-project.md) and
[missions](../../tools/mapmaking/skill/references/missions.md) references. Apply
`{"op":"intro","kind":"rope"}`, run `mapmaker compile <key>` and check `skyranger.rope`,
`skyranger.chain` and the mission notes.

Reproduced the refusal and quick-built a scratch Abduction with two Inside zones, then read
both positions, turns, events and the evac check from the compressed cinematic. This check
omitted the project's floor edits. A second build with the stock landing had no warnings.
Checked [compiler selection](../../tools/editor/tests/test_skyranger_edits.py),
[written intros](../../tools/editor/tests/test_rope_intro.py),
[mission landings](../../tools/editor/tests/test_stream_edits.py),
[mapmaker edits](../../tools/mapmaking/tests/test_project_edit_missions.py), pack handling,
the guide, skill texts and repository checks. The reported revision and in-game playback
were not available for this check.
