### Save a made wall's look as your own, give it to other walls, and keep it on the Assets side

A made wall's look can now be saved as a look of the user's own and given to other walls with one card (asset library
stage M6, items 2, 3 and 4; mock 8A).

- **Save as look…** sits beside Plain in a made wall's Wall section. It opens a small window:
  - the look's name, offered from its first face's material and its base look;
  - a setting for the picker's filter;
  - what the look keeps, a tick a line, and what it leaves each wall, a dash a line;
  - a line on its materials: a material from pictures goes by reference and is exported with the look, and the game's
    go by name.
- A material from pictures the library does not hold is a warning, never a refusal. The look keeps the reference.
- **Yours** is a new group on the look picker's Looks side for a made wall, shown first. It is there on the Look row's
  Choose… and on a face's Choose…, with the chips All, Game and Mine, as the Materials side has. They are a group of
  their own (`lookchips`), so a check or a key that finds the Materials side's chips never finds these.
  - Each saved look is one card. Its picture is a wall three tiles long given the look, drawn in the Game look and kept
    by the look's content digest.
  - A card sets the whole wall, and the walls a look change takes with it, in one undo step.
  - What does not fit is said in the hint and given as near as it can be (a face too thin for its look).
  - Each wall keeps its own copy: renaming, changing or deleting the look changes none of them.
- **Looks** is a new chip on the Open window's Assets side. Each look is a card with its sample and the actions:
  - Open shows it read only, with its sample from each face;
  - Rename, Duplicate, Export, Delete and Restore, a star, the count;
  - In this map counts the walls that show the look as saved.
- The server answers the page through new routes, and the page keeps no rule of what a look keeps.
- The code is:
  - the routes: [`look_writes.py`](../../tools/viewer/look_writes.py), behind
    [`viewer.py`](../../tools/viewer/viewer.py) `handle_assets`, and
    [`asset_writes.py`](../../tools/viewer/asset_writes.py) `DELETED_KINDS`;
  - the window: [`look_window.js`](../../tools/viewer/web/look_window.js);
  - samples, giving and Yours: [`saved_look_wiring.js`](../../tools/viewer/web/saved_look_wiring.js);
  - the words: [`look_words.js`](../../tools/viewer/web/look_words.js);
  - the cards: [`look_picker.js`](../../tools/viewer/web/look_picker.js) `saved` and
    [`asset_library.js`](../../tools/viewer/web/asset_library.js) with [`asset_words.js`](../../tools/viewer/web/asset_words.js).
- [`made_looks_wiring.js`](../../tools/viewer/web/made_looks_wiring.js) `setMadeLook` now gives `reshape` the wall too.
- Its answers are in [research/editor-contracts.md section 27j](../../research/editor-contracts.md).

**Checked:**

- [`test_look_writes.py`](../../tools/viewer/tests/test_look_writes.py) runs a real server with a scratch library. It
  checks:
  - a draft, then a save with its missing material warned of;
  - the listing and one look;
  - a look given to two walls, with a thin face and an older form said;
  - a rename at its revision (409 otherwise), Duplicate, a star, Delete and Restore;
  - a page elsewhere refused.
- [`look_words_test.mjs`](../../tools/viewer/tests/look_words_test.mjs) checks the words and In this map's rule.
- [`asset_words_test.mjs`](../../tools/viewer/tests/asset_words_test.mjs) checks the Looks chip.
- The viewer API names were recorded again (`lookWindow`, `savedLooks`).
- On a test server, headless, these were tried: a wall saved as a look, the look given to a second wall from a face's
  picker (one undo step, its size and break pattern kept), and the Assets side's card opened. The `looks` browser run
  (item 8) holds them.

**How a user and an agent find it:**

- A user sees Save as look… in a made wall's Wall section, Yours in its look picker, and the Looks chip on the Assets
  side.
- An agent reads the same answers by HTTP (`GET /assets/looks.json`), and `mapmaker asset list --type look` (item 6).

**Known gaps:**

- The user guide does not show the window or the chip yet.
- A look is a wall's only.
