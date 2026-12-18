### A placed model's baked light: staleness, the prefab boundary, the browser check, and a donor with a lightmap

Stage L3a's fourth step: what keeps a placed model's baked light on the page from ever being an older or another
geometry's, where prefabs stand, and the `models` browser check carrying it; and a fix it found in the Build.

- A model is copied from a piece of the map (its donor), and a baked Build gives it a lightmap of its own only where
  that piece has a texture lightmap. The donor rule did not look, and on the Bar its first choice has none, so a
  model placed there without a hint had no baked light (F-572). [model_donor.py](../../tools/viewer/model_donor.py)
  and its twin [model_donor.js](../../tools/viewer/web/model_donor.js) now take a piece with a texture lightmap first
  and replace a hint without one where a piece with one lends; three cases in
  [model_donor_cases.json](../../tools/viewer/tests/model_donor_cases.json). A model built before says "Live light:
  the last Build baked no lightmap on it, only the sun's shadow" until it is built again
  ([model_light_rules.js](../../tools/viewer/web/model_light_rules.js) `no-lightmap`; contracts
  [26.6](../../research/editor-contracts.md#266-a-placed-models-baked-light-part-by-part-asset-library-stage-l3a)), and
  is drawn live, as any added piece without a lightmap is.
- Staleness, held by tests: an edit to the asset (its content a new digest: `asset-changed`), its scale or mirror
  (`sized`), a move or turn (`moved`), a delete (no state, no bind), undo and redo (decided again after each), the
  project opened again (decided again from the Build's light), a later quick build (`quick`), and a late layout answer
  (kept by the content and scale it was asked for, so it lights only a placement still of those).
- Prefabs: the prefab builder draws live light for every piece and says so for a model (`builder`); a prefab's test
  build is not drawn there. A prefab placed in a map becomes the map project's own added records, so its models are
  placements like any other and take the map's Build's light.
- [browser_models.py](../../tools/viewer/tests/browser_models.py) `check_light`: two placements on the Bar (one sized
  and mirrored), each on a donor with a lightmap, saved; live and why before any Build; a made-up baked Build of the project
  (its light layouts the server's own) draws both baked, marked 5 to 7, a move and a size each make one live at once
  and say why, and Undo brings the Build's light back; with a game install on the server, a real baked Build draws both
  baked and a quick one after it leaves both live, saying so (skipped without an install). `check_builder` reads the
  builder's line.
- Findings [F-570 to F-572](../../research/findings-register.md) (the trial and its numbers; an added record naming
  another component than its template's opens changed since its Build; the donor's lightmap).

Checked: `node` (`model_light_rules_test.mjs`, `model_light_test.mjs`, `shared_cases_test.mjs`); `viewer -k
model_donor` and `-k model`; `editor -k model -k prefab_stage`; `mapmaking -k model -k placed`; `repo`; the `models`
browser check on test servers, with a game install set, the real baked and quick Builds included.

Known gaps: whether the game draws those lightmaps on the same faces is the game test's (the trial's notes are
private). Each placement drawn baked adds 44 bytes a vertex of its own (F-570); one table of each mesh's numbers in
the shader in place of numbers a vertex would make that a few bytes a placement, a change to the shared shader left
for later.

Agent use: an agent reads a Build's model light from `manifest.json`'s `modelLight` or `build-light.json`'s `models`;
`mapmaker` writes each added record's component from the map's export already (its `project_checks` hold it), so
F-571 needs no lesson in the skill. A model's donor is the same rule for an agent (`model_assets.py` asks
`model_donor.choose`), so `mapmaker`'s models take a donor with a lightmap too, and its build line's "its lightmap
... texels of its own" in the Build's log says so.
