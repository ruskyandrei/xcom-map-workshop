### The last "after its game test" words go, and a guard keeps them out

What the editor ships is usable (16 November 2026), but a few texts still said a thing waited for its game test or
was not verified in game. Most were dead: the light family has built for every project since 9 November.

- **Changed:**
  - [lights_wiring.js](../../tools/viewer/web/lights_wiring.js): `warnLights` (a banner that the Build "refuses the
    project" until a game test) and the chip "Builds after its game test" go, with their state; the Add panel's light
    rows lose their "Test" tag ([pieces.js](../../tools/viewer/web/pieces.js), its style in
    [style.css](../../tools/viewer/web/style.css)), and the rows no longer carry the family's gate.
  - [compiler_tables.py](../../tools/editor/compiler_tables.py): the light and building families' notes take the other
    families' form ("Lights are added, moved, changed and deleted where the light family builds").
  - [index.html](../../tools/viewer/web/index.html): the patch preview's chip reads "Patch preview" with a plain
    tooltip, and the help's sentence about pieces awaiting a build recipe goes.
  - [library.py](../../tools/viewer/library.py): a piece brought by a way the compiler still checks reads "Brought as
    any other piece." (the library shows its size line there).
  - A sound preview the browser could not play says "Could not play: …" in place of "Not played: …"
    ([effects_wiring.js](../../tools/viewer/web/effects_wiring.js), [map_settings.js](../../tools/viewer/web/map_settings.js)).
  - Comments that described the old gates, and [tools/viewer/README.md](../../tools/viewer/README.md)'s chip, Test tag
    and milestone lines, follow.
  - A guard in the `repo` suite, [test_page_words.py](../../tools/repo/tests/test_page_words.py): the page's scripts
    and index.html, comments taken out, hold none of "not built yet", "game test passes", "untried", "not verified
    in game", "not been tried".
- **Checked:** `repo` (the guard, and its comment stripping), `node`, `editor -k famil -k light`,
  `viewer -k library -k famil` ([test_library.py](../../tools/viewer/tests/test_library.py) reads the new reason).
- **Known gaps:** the effects', sounds' and flares' gates (`builds` off brings their refusal back) are a working switch
  and stay; their words say what is shown, not that anything is untried.
