### The compile says when the EXALT cleanup changes a Build

A project of schema 20 on a map with its own EXALT records builds with the EXALT cleanup on Game rules by default, and
the Build then tags the alien vapour effects within two tiles of a fog pod `FogPod`, so they leave with the pod in the
EXALT missions, which the game's own map does not do. The compile's note `mission-cleanup` came only where an EXALT kind
was added, so a project that never touched EXALT, or an older one saved again, built differently without a word.
Design A's behaviour and default are kept; the compile now says it.

- [stream_edits.py](../../tools/editor/stream_edits.py) `cleanup_note`, a pass after `donors`: wherever the cleanup
  changes tags, a note (not a warning: nothing in it causes a game problem), `mission-cleanup` with
  `{mode, vapour, kept, removed}`. With Game rules: how many alien vapour effects follow their pods ("3 alien vapour
  effects within two tiles of a fog pod are tagged FogPod, so they go with their pods in the EXALT missions (the
  game's own map leaves them standing): to keep one, set In EXALT missions to Keep on it in the Effects view; to keep
  every pod with its vapour and the rest of the dressing, choose Keep dressing in the EXALT view"). With Keep
  dressing: that the dressing stands, and the vapour that follows a pod set to Remove. And the project's own choices
  ("the project's own choices keep 1"). None where nothing changes (Game rules, no vapour by a pod, no choice). The
  old sentence said with an added EXALT kind alone ("EXALT cleanup uses the map's tags ...") is gone.
- It counts as the Build decides: [exalt_choices.py](../../tools/bake/exalt_choices.py) `choices` over
  `cleanup_rows`, the compiler's twin of the Build's `exalt_cleanup.targets`: the map's fog pods and vapour where the
  project leaves them (moved, deleted), an effect carried by a piece moved, copied or deleted with it, one the clear of
  the effects takes left out, and the project's copies with their source's tag (the
  [compiler](../../tools/editor/compiler.py)'s copies carry `tag`, the
  [effects family](../../tools/editor/effect_edits.py) keeps each copy's source's system and tag in `copied_from`).
- The contract's `exaltCleanup` row ([editor-contracts.md](../../research/editor-contracts.md)) names the note.

Checked by [test_stream_edits.py](../../tools/editor/tests/test_stream_edits.py) `CleanupNote` (3 tests: an untouched
project's note with three of five vapour effects following, one at the reach and one past it, one already tagged
FogPod; no note without an EXALT mission; a Keep on an effect or on the pod, Keep dressing, a pod set to Remove; the
pod deleted, moved with an effect copied beside it, copied with the effect it carries, an effect moved away and one
deleted, the effects cleared), the editor suite, and `compile_record.py` over the editor suite before and after:
every compile's spec and native edit the same, the one report that differs
`test_exalt_cleanup_keeps_the_landing_separate`'s notes (the old sentence gone, Keep dressing's note). Over the
scratch exports of URB_LiquorStore, URB_Trainyard and URB_PoliceStation with every record kept, Game rules gives no
note (their vapour is tagged FogPod already, or there is none) and Keep dressing gives its note.

Known gap: an explicit choice is counted from the project's record as saved, whether or not the actor it names is
still on the map.
