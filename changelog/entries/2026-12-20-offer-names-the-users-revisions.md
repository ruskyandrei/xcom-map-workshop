### An offer names the user's revisions of the assets it refers to, and a fetch the workspace's (KB-184)

A workspace's model whose slots named revision 2 of a material, or whose wreck was revision 2 of a model, was refused
by the user's editor when that very material or wreck had arrived in their library as their revision 1, and offering
the material again said it was there already. Each library numbers its own revisions. An offer now sends each
`{asset, revision}` its record names (a slot's or a look zone's material, a model's wreck) as the user's revision
wherever their library's current revision is the very asset the workspace holds, matched by content digest and the
asset's own references read the same way (a note `reference-as-theirs` each; the proposal's record is what is sent).
The digest covers those revisions, so the one model has a digest on each side: every comparison of the two libraries
(the offer's `same`, `asset list --editor`'s `here`, `asset fetch`, publish's and put's library check, `needs
--editor`) takes both, and a link's `workspace.digest` says the workspace's copy is unchanged. A fetch does the way
back (`reference-as-ours`), so a model naming the user's revision 3 of a wreck the workspace holds as its revision 1
is kept instead of refused; a copy kept under `--as` takes the workspace's own references. Nothing on the editor's
side changed. [offer_references.py](../../tools/mapmaking/offer_references.py) (new: `references`,
`Translation.sent`, `received`, `same`, `unchanged_here`), [asset_transfers.py](../../tools/mapmaking/asset_transfers.py)
(`run_offer`, `judge_offer`, `review_of`, `carry_out_offer`, `carry_out_look`, `finish_offer`, `wreck_of_offer`, whose
`wreck-revision` warning it replaces, `run_fetch`, `recover_fetch`, `here_words`, `library_check`, `needs_rows`).
Finding F-921 in the [register](../../research/findings-register.md);
[ARCHITECTURE.md](../../ARCHITECTURE.md) names the module.

- **Checked:** the `mapmaking` suite `-k test_offer_fidelity` (new: a model bound to a material offered as the user's
  revision 1 of the workspace's revision 2; a model breaking into a wreck whose own slots name it, both at other
  revisions there; then offered again as the same, listed as the same, fetched as already there, needs with nothing to
  do and published; a fetch of a model naming the user's revision 3 of a wreck the workspace holds as revision 1; and
  the references found in a model and a look). Before the fix the wreck's offer was refused by the editor ("Its slot 1
  names revision 2 of the material ..., which is at revision 1") and the fetch was refused by the workspace's store.
  `-k transfers`, `-k needs`, `-k recover`, `-k asset`, `-k publish` and `-k exchange` passed. The two `--pre-release`
  cases of models and offers (`AcceptedOffer`, `BuiltEndToEnd`) now start their scratch servers on 8794 and 8795.
- **For agents:** the same commands; the preview's `reference-as-theirs` notes and its proposal file say what is sent,
  and a fetch's `reference-as-ours` notes what it kept. The skill's
  [models.md](../../tools/mapmaking/skill/references/models.md) says to offer a model's wreck and materials first and
  how each side's revisions are named; [the contracts](../../research/editor-contracts.md) (section 27c) give the
  records.
- **Known gaps:** a reference is matched to the other library's current revision only (not an older one it keeps),
  and a reference whose asset neither library holds alike is sent as it is, which the user's editor refuses past its
  revision as before.
