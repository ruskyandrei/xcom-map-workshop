### Investigated missing cover on a raised interior floor

Recorded [KB-211](../../KNOWN-BUGS.md) and
[F-1020](../../research/findings-register.md#tiles-cover-and-placement).
[EXP-226](../../research/experiments/EXP-226-interior-cover.md) compares a quick
rebuild, the stock floor's stored heights and four offline cover trials. Checked
the tile rules, the police station road regression and the repository suite.
Battle confirmation remains open. This investigation changes no editor or agent
behaviour. The existing `mapmaker check cover` reads the saved build and can
still show cover where the report describes a loss in battle.
