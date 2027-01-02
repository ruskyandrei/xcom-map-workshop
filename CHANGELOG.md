# Change ledger

What changed in the repository, added as each change goes in. Each entry says what changed, where, and how it was
checked. Experiment results stay in `research/experiments/` and the [findings register](research/findings-register.md);
this ledger records the tools and documents.

- **New entries** are one file each in [changelog/entries](changelog/entries/README.md), named
  `<YYYY-MM-DD>-<what>.md` and starting with a `### <title>` line, so two branches never edit the same lines.
- **Each release gathers them** into the month's file below, under their day, newest first
  ([gather_changelog.py](tools/release/gather_changelog.py)). The entries not gathered yet are the changes since the
  last release.

| Month | Days |
| --- | --- |
| [January 2027](changelog/2027-01.md) | 1 to 2 January. Linked lights and effects, switchable lamp shadows, floor and ceiling alignment, piece filters, Clear EXALT, build checks, map pack version reporting and the Friends in Low Places EVAC outline. Releases 1.1.0 to 1.1.2. |
| [December 2026](changelog/2026-12.md) | 1 to 31 December. Size and Mirror, EXALT missions, the Skyranger, imports, Long War patches, agent support, faster builds, Find, New map, Tactical Preview, paired Council missions, durability, Drop to surface, custom models, ground paint, asset packs, material previews, roof placement and mission triggers. Releases 0.9.0 to 1.0.1. |
| [November 2026](changelog/2026-11.md) | 5 to 30 November: from the first blank-map experiment to releases 0.6.0 to 0.8.3 |

Before 5 November 2026 the history is in Git and in the experiment notes.
