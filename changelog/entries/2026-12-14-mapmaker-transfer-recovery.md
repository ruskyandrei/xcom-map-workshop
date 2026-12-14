### Map maker: a publish or put cut short is recovered from what the editor holds (KB-78, KB-84)

A write to the user's editor is now kept until it is read back as made, and finished or settled from what the
editor holds, never by sending the whole working copy again.

- [project_patch.py](../../tools/mapmaking/project_patch.py): publish and put keep a transfer record before their
  first request (`maps/<key>/published/pending.json`, a pointer replaced whole as each phase is read back, and
  `published/transfers/<operation>/` with the exact first and final documents, the picture, a put's baseline and the
  working copy it began from). Every lost or refused answer, the last retry's included, is followed by reading the
  project back; a read that fails leaves the outcome `unknown` (exit 4, `outcome: unknown`), never "nothing was
  published". Only a write read back as not made, or refused before anything of the transfer was made, closes it as
  not made. New command `mapmaker recover <key> --editor [<url>] [--apply | --abandon]` decides from the editor:
  the same create when the project is absent and nothing was verified, the picture and its naming save on the very
  revision of an exact first save, nothing but the baseline when the final save is there, and otherwise a stop with
  the difference, the user's save (`editor-<revision>.json`) and the transfer's copy kept apart. Fetch no longer
  gives an old working copy a newer baseline revision: with a transfer under way it points to recover when recover
  can finish it, else keeps the copy in the transfer's folder and takes the user's save as the fresh copy; a publish
  an older map maker cut short (`publishing` in `map.json`, no record of what it sent) is compared, never resumed.
  A working copy changed while a transfer was under way is kept and said (`copy-diverged`). Every next step names
  the editor the command worked on (`editor_arg`).
- [transfer_decisions.py](../../tools/mapmaking/transfer_decisions.py) (new, pure): the decision table above, from
  the transfer record and what was observed (store, document, drafts, picture kept by hash, current picture).
- [editor_client.py](../../tools/mapmaking/editor_client.py): conditional saves and uploads (`require`), and the
  conditions an editor checks in its identity.
- The editor ([projects.py](../../tools/viewer/projects.py), [pictures.py](../../tools/viewer/pictures.py),
  [viewer.py](../../tools/viewer/viewer.py)): a save may carry `require` and a picture's PUT `?require=`
  (`revision`, `picture`: the kept current picture, `drafts: "none"`), checked in the store's lock as it writes;
  a condition not met is a 409 with `failed` and `found`, an unknown one a 400, and the answer says back `required`.
  `GET /projects.json` lists `conditions`; the map maker writes nothing to an editor that lists none (`old-editor`).
  A page's save names none and behaves as before.
- Texts: the [skill](../../tools/mapmaking/skill/SKILL.md), [published-projects.md](../../tools/mapmaking/skill/references/published-projects.md),
  the workspace's [AGENTS.md](../../tools/mapmaking/templates/AGENTS.md) and
  [editor contracts](../../research/editor-contracts.md) section 23.
- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-78 and KB-84 taken out.

What failed before: with the review's sequences run against the code before this change, the old advice after a
refused picture (fetch the id into the key, then `put --picture --apply`) left revision 3 with the crate back at
(96, 192, 0) and the added mission gone; a create lost before delivery whose retry lost its answer after delivery
ended "nothing was published" (exit 4) while the editor held revision 1, and fetch then refused the copy as
untracked.

Checked: [test_transfer_recovery.py](../../tools/mapmaking/tests/test_transfer_recovery.py) (16 cases on two real
editor servers and a proxy that drops, refuses or holds requests; each asserts the destination's documents and
files, the requests that reached it and what the workspace keeps): both reviewed sequences; recover stopping on a
later save with the user's save and the candidate kept apart; recover setting the picture on the first save alone
(only `picture` differs between revisions 1 and 2) and then sending nothing; a draft between preview and apply; a
draft made as the picture goes in, refused by the editor itself; a user's save just before the last save; the
working copy changed during the upload; a lost final read finished by reading alone; an unknown creation finished
later with one creation in all; interruptions after each phase finished by recover in a new process; an update
whose outcome was unknown; a legacy pending record; an editor that does not check conditions. Pure decisions:
[test_transfer_decisions.py](../../tools/mapmaking/tests/test_transfer_decisions.py). The editor's side:
[test_write_conditions.py](../../tools/viewer/tests/test_write_conditions.py). No request reached the main editor's
port and no build was started; the mapmaking, viewer and repo suites passed.

Agent use: `mapmaker --help` lists `recover`, and `mapmaker recover --help` says what it decides; a publish or put
cut short ends with `next: mapmaker recover <key> --editor <url>` and `data.outcome` (`partial`, `unknown`,
`not-made`). The skill's [published-projects.md](../../tools/mapmaking/skill/references/published-projects.md) says
when to use it; test_transfer_recovery.py runs it through `mapmaker.main` as an agent does.

Known gaps: publish and put bind the write to the reviewed candidate only by reading the editor again at apply
time; the working copy is not bound to the preview by a reference. A transfer
record is per map folder; a project fetched into two workspaces has one in each.
