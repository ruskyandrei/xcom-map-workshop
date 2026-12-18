### The piece a placed model is copied from, chosen by one rule

A model of the user's assets draws its own mesh, materials, collision and light, but the Build clones a piece of the
map for it, as it does for a made shape. Until now no code chose that piece: a generator named its shell's donor itself.
[model_donor.py](../../tools/viewer/model_donor.py) (`choose`) and its page twin
[model_donor.js](../../tools/viewer/web/model_donor.js) (`chooseDonor`) choose it from the map's export records: a piece
of the map's own level of a plain class (XComLevelActor, StaticMeshActor) with one mesh component, whose collision is on
and whose mesh has simple collision (KB-66 is what a donor with collision off does), at its own size with its mesh not
set off from its actor (KB-64 is what a sized donor does), shown and of no assembly; of those the one that brings least
to its copy (an XComLevelActor before a StaticMeshActor, which the Build retypes; fewer materials; no painted colours),
then the first by its path.

The record's `from` is only a hint: taken while it names such a piece of the map being built, replaced otherwise, so a
prefab placed on another map, or a project whose donor piece was changed, is never tied to the map it was placed on. A
map with no such piece is told why and what to do (`none_words`).

Checked: [model_donor_cases.json](../../tools/viewer/tests/model_donor_cases.json) on both sides
(`run_tests.py viewer -k test_model_donor`, the `node` suite's `shared_cases_test.mjs`): the lightest piece, a hint
that holds, a hint of another map, of a stream, of a piece gone or sized, collision off, no simple collision, an offset
mesh, hidden pieces, the sky, assemblies, two components, other classes, a New map's starter planes, the blank test
stage's plates and a map with none.

Agent use: none yet; the compiler asks it from this stage's next change, and an agent's placed model takes its donor
through it with no field of its own to set.
