### Map maker: a prefab's replacement is bound to the revision reviewed, and its preview is repaired alone (KB-79)

A prefab sent to the user's library is now written only as it was reviewed, and an import cut short is finished
without ever sending the prefab again.

- [project_patch.py](../../tools/mapmaking/project_patch.py): `prefab import` previews a proposal (what is sent, and
  what the library holds: the prefab of that id, its revision, its preview's hash, its unsaved drafts, the prefabs of
  its name) and names it by a reference; `--apply` now needs `--proposal <reference>` and writes only while the
  library is still as reviewed, saying what changed otherwise (`changed-since-review`: saved again, renamed,
  deleted, another preview, a draft, a prefab of its name). The import keeps a transfer record
  (`.mapmaker/published-prefabs/<id>/pending.json`, `transfers/<operation>/`), records the verified revision before
  it sends the preview, and reads back after every lost or refused answer. New `mapmaker prefab recover <prefab>
  --editor [<url>] [--apply]`: sends the preview alone on the very revision the import made, records an import whose
  preview is already there without writing, says an import that was never made, and stops on a newer prefab, a
  draft, another preview or a deleted prefab, asking for a new review. It never posts `/prefabs/import`. `Transfer`
  takes a home folder, so maps and prefabs keep theirs the same way.
- [transfer_decisions.py](../../tools/mapmaking/transfer_decisions.py): `decide_prefab` and `same_prefab`.
- The editor ([prefabs.py](../../tools/viewer/prefabs.py), [viewer.py](../../tools/viewer/viewer.py)):
  `POST /prefabs/import` takes `require` and a preview's `PUT` takes `?require=` (revision, preview, drafts),
  checked in the store's lock; a replace that requires a prefab which went is refused instead of making it anew.
  `GET /prefabs.json` lists `conditions`. The page's import, replace, copy and picture name none and behave as before.
- Texts: [published-projects.md](../../tools/mapmaking/skill/references/published-projects.md), the
  [skill](../../tools/mapmaking/skill/SKILL.md), the workspace's [AGENTS.md](../../tools/mapmaking/templates/AGENTS.md),
  [editor contracts](../../research/editor-contracts.md) section 23.
- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-79 taken out.

What failed before: with the review's sequence against the import as it was (preview refused after the prefab was
stored, the prefab renamed in the editor, then the suggested `prefab import <id> --replace --apply`), the library held
revision 3 with the original name: the rename at revision 2 was overwritten.

Checked: [test_prefab_transfers.py](../../tools/mapmaking/tests/test_prefab_transfers.py) on two real editor servers
and a proxy: that sequence (the rename stands at revision 2, the store's files unchanged); a preview retry that sends
one request, the preview, and adds one file, changing no prefab document and leaving the revision; recover after a
rename stopping with nothing written; no stale replacement (a rename, a new preview, the prefab deleted, a draft, a
prefab of its name, each between preview and apply) writing a document; the editor itself refusing a replace whose
prefab was deleted as it was sent; a replacement as reviewed written on its revision; a lost import reply and a lost
preview reply read back with one write each; a preview already kept recorded without writing; a draft made as the
preview goes in refused by the editor. Pure decisions in
[test_transfer_decisions.py](../../tools/mapmaking/tests/test_transfer_decisions.py); the editor's conditions in
[test_write_conditions.py](../../tools/viewer/tests/test_write_conditions.py). The mapmaking, viewer and repo suites
passed.

Agent use: `mapmaker prefab import --help` and `mapmaker prefab recover --help` say the review and the repair; a
preview's next step is the exact `--proposal <reference> --apply` line, and an import cut short ends with
`next: mapmaker prefab recover <id> --editor <url>`. The skill's
[published-projects.md](../../tools/mapmaking/skill/references/published-projects.md) says both; the tests run them
through `mapmaker.main` as an agent does.

Known gaps: an add is bound to its proposal as a replace is, so an agent that used `--apply` straight after a preview
must now pass the reference the preview named.
