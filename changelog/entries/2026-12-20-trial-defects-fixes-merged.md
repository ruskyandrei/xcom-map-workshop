### The four defects the trial builds showed are fixed, and two entries leave the known bugs

Stage R8's fixes are merged, and [Known bugs](../../KNOWN-BUGS.md) no longer lists KB-204 (a platform drawn with its
legs in one model got no cursor floors, and `check project` called a top on thin posts floating) and KB-205
(`mapmaker doctor` failed while the workspace's own server ran). With them: the advice of `check build` and
`check cover` names the call that made the piece (F-982), and a compile warns of a flat model left off the list of a
building the project adds. Each has its own entry beside this one, with the tests that failed before it. No test
carries an expected-failure mark any more.

What changes for a map: a platform model's cursor floors now break under each tile it is a floor on, worked out once
by the compile and read by the Build, the cursor floors and the ladder check alike; they cover those tiles, not the
model's whole box. A project that places no such model builds the same bytes as before (held on the recorded inputs).

Not covered: none of it has been seen in the game yet. A deck's cursor floor is cut to its collision, so it stops a
unit short of the plate's edge where the plate runs a unit into the next tile; what the game does there is not known.

**Checks.** The staged tree matched the tested R8 tip. Its logs report passing runs of `repo`, `node`,
`viewer`, `editor`, `upk`, `release`, `mapmaking` and `bake`, with optional checks skipped. The browser's
`whole` run passed 50 checks and skipped six. The rebuilt trial's three decks had cursor floors in the package
and the closing map matched the played package byte for byte. The repeat run on the merge has no complete
browser report. The game check is still pending.

**For agents.** `mapmaker check project`, `check build`, `check cover` and `doctor` are the same commands; their
answers changed as above, and the compile's new `model-deck` note and `building-floor` warning are read from
`mapmaker compile`. The advice texts are held to the generator's real calls by `test_skill_texts`.
