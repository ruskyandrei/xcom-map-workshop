### A saved look travels as a bundle with the materials it names

A saved look can now be passed on (asset library stage M6, item 5).

- **Export** on the Assets side's look card writes one bundle:
  - the look's record, as `looks/<id>/look.json`;
  - the materials from pictures it names, each once;
  - the game's materials only by name.
- A material the library can't give is named as left out.
- **Importing** the bundle on the Assets side, or with `mapmaker asset import`, checks it whole first. It judges the
  look by its content, with the materials it names pointed where they end up in this library:
  - a new look is added;
  - the same look, under its id or another, is left as it is;
  - one in conflict is kept both ways or replaces yours, which is kept as the revision before.
- The materials are written first and the look last, all together or none. A change cut short is settled by the next
  recovery.
- A material kept beside yours under a new id has the look's zones pointed at that id.
- A bundle holds one look, and never a look and a prefab together.
- A prefab or a project whose walls were given a look carries nothing of the look: each wall holds its own copy, and
  its bundle carries the materials those copies name.
- The code is:
  - [`asset_bundles.py`](../../tools/viewer/asset_bundles.py) `of_look`, `look_content`, `_look`, the kind `look`;
  - [`asset_exchange.py`](../../tools/viewer/asset_exchange.py) `_judge_looks`, `_remap_look`, `resolve`'s fourth
    answer, the export route `bundles/look`;
  - [`asset_store.py`](../../tools/viewer/asset_store.py) `commit_many(look=...)` and `_landed`;
  - the import window's rows in [`asset_exchange_words.js`](../../tools/viewer/web/asset_exchange_words.js);
  - [`asset_bundle_commands.py`](../../tools/mapmaking/asset_bundle_commands.py), which follows `resolve`.
- Its answers are in [research/editor-contracts.md sections 27e and 27j](../../research/editor-contracts.md).

**Checked:**

- [`test_look_bundles.py`](../../tools/viewer/tests/test_look_bundles.py) checks:
  - a look exported with its material, the same bytes again, nothing of this computer in it;
  - a clean second library taking it, then judging it the same, and another holding it under another id reusing it;
  - a material it does not carry named, the look still coming;
  - a conflict kept both ways, the kept material's new id taken by the look's zone, and a replace;
  - two looks, or a look with a prefab, refused;
  - an import failing between steps leaving the library as it was;
  - an import stopped before and after the look's write settled whole;
  - a prefab whose wall was given a look carrying nothing of it.
- [`test_asset_exchange.py`](../../tools/viewer/tests/test_asset_exchange.py) follows `resolve`'s new answer. Its
  unknown kind is now `sound`. [`test_asset_breaks.py`](../../tools/viewer/tests/test_asset_breaks.py)'s bundle tests
  follow it too.
- [`asset_exchange_words_test.mjs`](../../tools/viewer/tests/asset_exchange_words_test.mjs) checks a look's row,
  export and import words.

**How a user and an agent find it:**

- A user sees Export on a look's card, and the look's row in the Import a bundle window.
- An agent uses `mapmaker asset export <id> --type look` and `mapmaker asset import <bundle.zip>` (item 6).

**Known gaps:**

- None known.
