### A material's normal is its own, not the camera's reflection: a model's live light no longer turns with the camera (KB-123 fixed)

- **What was wrong.** In the Game look's live light (the asset view's Stage and As in map, and a placement drawn live in
  the map view or the prefab builder), a model's faces that the sun strikes at a slant drew black or nearly so, and
  their light changed as the camera turned. A Bake preview of the model turned with the camera too, less plainly, and
  so did a game prop on the same masters in the map view.
- **The cause** (F-632). The slice of a material's compiled shaders took for its `normal` the first register the
  lightmap pass dots with the lightmap's basis. PROP_Objects' pass (every model slot's control) first dots the
  camera's reflection about the normal there, for the highlight it takes from the lightmap, and the normal only after.
  The page lit each face by that reflection. Read across the install's shaders, 606 of the 741 normals the old rule gave
  turned with the camera. The same picture at 04ea9931, 8f605b7b and f1db2224 gave the same pixels: the fault came with
  the program's normal, not with stage L1d or the light stage.
- **The fix.** [`shader_slice.normal_end`](../../tools/viewer/shader_slice.py) passes over a dotted register worked
  out from the camera vector (`made_from_camera`; a bump offset's texture read is still followed) and takes the normal
  the pass dots after it. Where only the reflection is dotted, the normal is refused and the page keeps the mesh's own.
  - **Versions raised**, so programs sliced the old way are not drawn again: program version 2,
    [export 64](../../tools/viewer/export.py) (each map is prepared again when it opens) and
    [piece version 16](../../tools/viewer/library_assets.py) (the library's pieces are read again when asked). The
    asset page slices a slot's program as it serves the model, so a restarted server draws models rightly at once.
  - **Every base a slot is drawn on.** PROP_Objects and PROP_DifOpc_Nrm had the reflection and now have the normal
    map's normal. PROP_DifEms_Nrm and BLDG_Enterable are unchanged, and PROP_Glass has no normal.
  - **Readings** (F-633). A plain box's sun-facing faces, As in map, from the battle camera's turn 0, read 2.1 before
    and 157.8 to 171.5 after, the same from every turn. A Bake preview's read 145.9 to 169.0 after, where before the
    top read 32.1 from one turn and 186.5 from another. Placed plainly and mirrored in the map view, both read 153 to
    194.
- **Documents.** [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-123 taken out. The
  [findings register](../../research/findings-register.md): F-630 fixed, F-632 and F-633 added. The
  [contracts' section 9](../../research/editor-contracts.md): program version 2 and what the normal is.
- **Tests that would have caught it.**
  - [`test_shader_slice.py`](../../tools/viewer/tests/test_shader_slice.py): a made-up lightmap pass with the highlight's
    dots first and last gives the normal map's normal whatever the camera, and one with only the reflection refuses.
    With the install, PROP_Objects' normal is its normal map's, and no lightmap pass of the install gives a normal that
    turns with the camera. The old rule fails all of them.
  - [`material_program_test.mjs`](../../tools/viewer/tests/material_program_test.mjs): each case's normal is the same
    for other camera vectors, and the prop case reads no camera vector. Its
    [case file](../../tools/viewer/tests/material_program_cases.json), the
    [light functions' case file](../../tools/viewer/tests/light_function_cases.json) (its program version alone) and
    the [piece fingerprints](../../tools/viewer/tests/piece_fingerprints.json) were written again.
  - The browser check `asset-light` ([`browser_assets.py`](../../tools/viewer/tests/browser_assets.py)
    `check_live_light`) imports a plain box, puts the stage's sun behind the battle camera and reads the box's faces
    from the frame from turns 0 and 2. Each sun-facing face must read the same from both, well above a shaded face and
    near the Neutral look's. With an install it must also be near a Bake preview's. Against the unfixed code it fails
    at turn 0, where all three sun-facing faces read 0.
- **For agents.** No command, skill text or answer changes: the fix is in what the exporter and the asset page hand
  the page. An agent sees it in `mapmaker shots asset <id>`'s `game.png` and `game-close.png`, whose sun-facing faces
  are now lit as in `baked.png`, and in `mapmaker shots` of a project with a placed model.
- **Known gaps.** Not played in the game since the fix; EXP-197's run, played before it, found the game agreeing with
  the Bake preview. A face turned from the sun stays near black under live light in the Game look (no sky light for a
  live static piece, F-182), unchanged here.
- **Checked:** the `viewer` (1,291 tests), `node` (96 files) and `repo` suites; `upk`, `editor`, `mapmaking` and
  `bake` where they slice or read programs and placed models (`-k bases`, `material_facts`, `prefab_stage`,
  `bake_preview`, `asset`, `placed`, `material_control`, `model`). The browser check `asset-light` on a test server:
  it passes, and against the unfixed code it fails. `browser_smoke.py --all` on fresh test servers over a scratch cache
  exported at 64: the runs `builder` (3 checks), `models`, `assets`, `asset-light` and `materials` (2) passed, nothing
  skipped.
