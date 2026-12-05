### The EXALT missions plan's Part A reads and census

The plan's eight offline reads are answered in [exalt-missions-reads.md](../../research/exalt-missions-reads.md):
which landing plays on these kinds (every EXALT level's script removes what the map tags `deleteme`, which is how the
ten levels with a landing of their own replace the map's), how the landing and evac go on a map of several landings,
how many arrays the game switches on (two in the stock game, three under Long War, none below two), what the scripts
hold by name (the evac's three helpers, the trigger volumes, a data recovery's camera points), the twenty graphs
compared (one template a kind), Long War v3's side, and how a hold area counts its units (the pawns touching its
volume, its border from its brush's bounds). Findings F-328 to F-337 in the
[register](../../research/findings-register.md); two are bugs of today's builds, read and not played: F-330 (a clear
of the triggers stops a covert extraction's array reinforcements) and F-335 (a moved hold area leaves its camera and
reveal point behind). F-291 is marked fixed (KB-53's fix).

[audit_missions.py](../../tools/upk/audit_missions.py) reads record streams written with or without quotes (the
census of 14 November missed `URB_ResearchOutpost_CovExt`), and gains `--exalt` (the census of the two kinds' records
and levels) and `--intro` (every base map's own Kismet round the intro); their output is in
[research/evidence](../../research/evidence/README.md) (`exalt-missions-census.json`, `exalt-missions-census-intro.json`).

Checked: [test_audit_missions.py](../../tools/upk/tests/test_audit_missions.py) (new, Liquor Store's level from the
install among them); the upk and repo suites.
