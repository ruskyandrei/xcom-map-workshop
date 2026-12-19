### Models that break: the offline trial for the game run EXP-194, and what it showed

The last part of stage B0 of the asset library plan (models that break). A private trial (not in the repository: it
uses a model of the owner's own library) built two cleared URB_Bar maps with flat ground, baked: 22 placements of a
model of about 21,000 triangles in three parts, each standing alone, that break at 1, 90, 300 HP or never, leaving
nothing or a wreck (a second model made from it), sized and mirrored, in groups that break together with a copy of the
game's trash can, cut into two meshes, with the effect presets (dust, sparks, fire, metal) and car-like blasts with a
prop, a made wall and a soldier's tile in their reach, one burning a turn first, and one of the map's own cars as the
reference.

- **Findings** (the [register](../../research/findings-register.md)): F-616, what the Build writes and keeps; F-617,
  a model of several cuts breaks as one through the break groups, and its limit; F-618, an effect or sound the map
  lacks brought by the transplant.
- **Checked offline:** every case read back from its built map with a fresh reader (its class, archetype, toughness,
  events and actions, the destroyed record); the tiles the Build stored round each equal the model's forecast; the
  wreck's forecast at each place recorded for the game run to compare after the break; the two sounds the map lacked
  brought from their maps. Build times 211 s and 45 s; the wreck adds 0.41 MB on disk and 0.84 MB in memory a map.
- **Known gaps:** nothing is played yet: EXP-194 runs next, by its brief. The wreck is not baked where it stands.
- **Agent use:** nothing an agent uses changed: the trial is private and stage B1 brings the commands.
