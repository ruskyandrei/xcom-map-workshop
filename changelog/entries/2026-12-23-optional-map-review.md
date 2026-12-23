### Offer a separate map review at handoff

[Map-making](../../tools/mapmaking/skill/SKILL.md) keeps its normal checks and offers one optional review
on delivery. A request or an accepted offer starts [map-review](../../tools/mapmaking/map-review/SKILL.md).
It reports findings by default. The [field checks](../../tools/mapmaking/map-review/references/field-checks.md)
cover believable use of space, access, directional cover, sight, mission objectives and atmosphere, with
independent review, post-fix comparisons and separate battle evidence where available.

An agent can find it through [launcher help](../../tools/mapmaking/mapmaker.py), the
[installed instructions](../../tools/release/INSTALLED-AGENTS.md) or the [guide](../../tools/release/guide/guide.html#agent-review).
[Workspace setup](../../tools/mapmaking/workspace.py) installs both skills for both clients. Existing workspaces
can preview `mapmaker skill update` and apply it with `--apply`. The [comparison command](../../tools/mapmaking/project_edits.py)
still compares project versions. No automatic review, game launch or change to editor write permissions was added.

Targeted tests covered a fresh workspace and an upgrade, preserved hand edits, restored files, command examples,
the release payload and the guide. The [play checks](../../tools/mapmaking/tests/test_play_checks_map.py) exercised
the skill's two-lane example with a narrower opening and a case beyond the threshold. The offline quick-build
test also caught deliberate faults. A separate reviewer tried the launcher, update and guide at three widths
with pointer and keyboard. That review clarified enemy-facing cover and the comparison help. An independent
image-only trial prompted a shorter reporting path. The offer is agent guidance. No battle was needed for this change.
