### Require agent support and discovery for future editor changes

The [repository instructions](../../AGENTS.md), [contributor overview](../../README.md) and
[architecture checklist](../../ARCHITECTURE.md#6-a-checklist-for-a-change) now require every change,
fix and feature to preserve or provide a way to find, use and check the task from an installed editor.
The [UI checklist](../../UI-GUIDELINES.md) and [editor contracts](../../research/editor-contracts.md)
apply that rule to controls, records, page steps and results. The [ledger instructions](README.md)
and [release checklist](../../.claude/skills/release/SKILL.md) ask for evidence through the shipped interface.

Prepared a private implementation plan for the [nine review findings](2026-12-14-mapmaker-review.md),
installation discovery and editing existing maps. The findings remain open.

Checked local links, the repository and release suites and the map maker's skill text tests. These are
contributor instructions. The installed commands and skill are unchanged. Future reviews must still
verify that an agent can complete the task described by the help.
