### Review every editor UI change before committing

[Contributor instructions](../../AGENTS.md) and the [change checklist](../../ARCHITECTURE.md#6-a-checklist-for-a-change)
now require a [visual and interaction review](../../UI-GUIDELINES.md#5-review-every-ui-change) for every affected
surface, including small fixes and shared controls. A separate reviewer checks the rendered task. The author
assesses findings, rechecks fixes and [records the result](README.md), including the reason if only a separate
self-review was possible. The existing design choice for larger changes still comes first.

The procedure was checked against a private design study covering 88 screens and 56 alternatives. Independent
review identified missing actions, split numeric values and selection state lost on resize. Revised examples
were exercised in a browser at widths from 800 to 1440 pixels. The repository checks passed. The study uses
illustrative controls, so it cannot verify editing or game behaviour. This change is contributor guidance only.
The installed editor, its commands, API, help and agent discovery are unchanged.
