### Recheck seven open bugs and reproduce older New map packages

[EXP-276](../../research/experiments/EXP-276-release-rechecks.md) records
the [release checks](../../research/findings-register.md#toolchain).
Two earlier internal build settings reproduced the original digests of
seven version 2 LWR starters. Updated [KB-224, KB-232 and KB-64](../../KNOWN-BUGS.md)
with the evidence. All seven issues remain open.

Checked temporary builds against their saved hashes, compared one with
1.0.1, and exercised the project store, diagnostic fixtures, fog calculations,
lighting sampler and placement matrices. The repository checks passed.
No battle or automated migration was tested. The installed editor and
agent commands are unchanged because these are research notes only.
