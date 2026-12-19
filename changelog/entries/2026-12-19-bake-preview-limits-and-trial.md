### Bake preview's measured limits, its estimate, and a model's live light found dark (KB-123)

- **Guide notes: what a Bake preview can and cannot show,** measured in stage L3b's offline trial on a day map
  (URB_TruckStop_EWI):
  - **Time.** A 12-triangle box baked in 9 to 12 s. The 20,988-triangle specimen took 14 s at a density of 0.2 (one
    mesh) and 21 s as a copy cut into two meshes (1.5 times its size, density 0.6). A kept preview of the same inputs
    is found at once. The same map with both placements took a 93 s Build.
  - **One at a time.** It holds the build slot while it runs, so it waits for a Build or a prefab test and they wait
    for it.
  - **What it bakes.** The sun only, on the blank stage, which has no sky light. Its shaded sides are lit by what the
    floor and the model bounce, darker than a map with a sky gives. Under As in map it bakes the map's sun direction,
    colour and brightness: not the map's sky light, its scenery's shade and bounce, or its lamps.
  - **What it leaves live.** The stage's floor is drawn live under it, and the test light is baked in while the live
    one is off.
  - **What makes it stale.** A size, pivot, glow, collision, density or flags edit, a turn of the sun or the test
    light, a quarter turn, a save or a reimport. The view then lights the model live and says why.
- **The estimate** before a first bake ([`bake_preview.py`](../../tools/viewer/bake_preview.py)) is now 12 s plus
  0.5 s for each thousand triangles, from these times. It was 40 s plus 1.5 s, which said 71 s for the specimen's
  14 s. The [contracts' 27f](../../research/editor-contracts.md) say the same.
- **Found and left: KB-123** ([KNOWN-BUGS.md](../../KNOWN-BUGS.md), F-630 in the
  [findings register](../../research/findings-register.md)).
  - In the Game look, a model lit live draws faces turned to the sun black or nearly so, changing as the camera
    turns.
  - The sun's way is right: the floor's shadows fall the right way, and switching shadows off changes nothing. The
    mesh's normals were checked in the page and are right.
  - The Neutral look, the Source look and a Bake preview light the same faces.
  - The cause was not found. The suspect is the slot's own program reading the camera in the model's tangent frame.
- **The trial for EXP-197** (F-631) is built and pictured offline. Its notes and checks for the game test are kept
  privately with the trial.
- **Checked:** `viewer -k bake_preview` and `repo`.
