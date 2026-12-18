# EXP-146: A Blender model in the game, in its own textures

13 December 2026. A proof of concept on the branch `blender-import-poc`: one model made in Blender, read from its
`.glb` file, built into a prefab test map by the Build and looked at in one hidden run on the LWR v3 lab copy
(`--game lab3`). Finding [F-387](../findings-register.md).

It answers the question the material library plan left for its first game run: whether the game draws a material
instance and textures that our tools wrote, not the game's cook.

## What was built

- **The model.** A gun turret of 21,020 triangles in three parts (base, turret, gun), 4.9 by 6.3 m and 2.3 m high,
  with one baked texture set of 2048 pictures: base colour, normal, metallic and roughness, emission. Its `.glb` is
  glTF 2.0 as Blender exports it: positions, normals, one texture coordinate set, no tangents, no second set.
- **The reader** ([model_file.py](../../tools/bake/model_file.py)): the triangles with every node's transform applied,
  put in the game's frame (64 units a metre, z up, left-handed: the file's (x, y, z) is the game's (x, z, y)), and
  the islands of its unwrap (3,860).
- **The shape** (`made_shell_mesh.py`, removed in stage L1b, whose placed model is [made_model.py](../../tools/bake/made_model.py)): a made shape (kind `shell`) with one part
  of a new kind `mesh` that names the model. The model's own normals and texture coordinates are kept. Its lightmap
  has a chart for each island, sized by the island's area on the model. Its collision is a convex hull round each of
  the model's three parts.
- **The material** ([material_make.py](../../tools/bake/material_make.py)), asked for by the skin's `custom`:
  - three new textures with every mip inside the map (`NeverStream`), DXT1: colour 1024 (the base colour, with the
    emission's colour where the model glows), normal 1024 (green turned round, `UnpackMin` -1), a packed one 512
    (red the shine, green the glow mask);
  - a new material instance: a copy of URB_Bar's `ArcadeMachine.Materials.ArcadeMachine` (an instance of
    `PROP_Objects` with no shader permutation of its own) with its three texture parameters pointed at them.
- **The prefab**: the model at the middle of a 16 by 16 tile stage, and a copy of the game's own arcade machine five
  tiles east of it for comparison. Its generator is not in the repository; it writes the record below through a test
  server and asks for a prefab test.

```json
{"role": "structure", "light": {"density": 0.2},
 "skins": [{"look": {"mesh": "ArcadeMachine.Meshes.ArcadeMachineA", "material": "ArcadeMachine.Materials.ArcadeMachine",
                     "map": "URB_Bar"},
            "custom": {"model": "rail-bastion", "hash": "<the file's>"}}],
 "parts": [{"kind": "mesh", "model": "rail-bastion", "hash": "<the file's>", "scale": 1.0}]}
```

## Offline

- The record passes the compiler's check. The Build makes the shape as two meshes (44,906 and 18,060 vertices), with
  lightmaps of 168 by 552 and 48 by 652 texels, and three hulls of 16, 27 and 25 corners. Corrected on 18 December
  2026 (F-437): this note first said the model split because three vertices a triangle passed one mesh's 65,535,
  which the numbers do not bear out (62,966 vertices in all). The split came from how the shape is cut and budgeted:
  the part takes a cut every 2,500 triangles, and the made shape budgets each face's corners and one more against
  60,000, so six cuts (14,968 faces, 59,872 budgeted corners) filled the first mesh and the last three cuts made the
  second.
- A quick and a baked prefab test build both end with no issue. The baked map read back holds the three textures
  (699,618, 699,727 and 175,331 bytes), the instance (760 bytes, its parent `PROP_Objects`, its parameters the new
  textures) and both meshes' components with the instance as their one material. The textures' top mips decode to
  the pictures written: the Build's last step, which zeroes what nothing reads, leaves them alone.
- In the editor's page the shape is drawn whole, in the arcade machine's textures: the page draws a skin by its
  look and knows nothing of `custom` yet.

## What the game did

The run's map is `pt_4e0dccbad722`, the model's origin at (384, 336, 0). A soldier on the stage reads z 67.

1. **Drawn in its own textures.** Dark grey armour panels with their panel lines and vents, red-orange chevrons on
   the base's four corner buttresses and bands on the turret, light blue tubes and gun rails. Not the default
   material, not the arcade machine's picture. The pipes on the turret's side are on the side they are on in
   Blender: the model is not mirrored.
2. **It glows.** The four tubes are white-blue with a bloom round them, far brighter than the armour, and the gun
   rails' windows and the small slots on the turret are bright blue. At the base instance's `EmsValue` of 3 the
   tubes are burnt out to white.
3. **Lit.** Tops lighter, sides and undersides darker; neither black nor flat. The arcade machine beside it is
   drawn as in its own map. The stage draws no ground, so no shadow on the ground was there to judge.
4. **Clean far off.** With the camera pulled back the model reads cleanly: no noise, no black.
5. **It blocks walking.** A move ordered onto the base's middle did not happen; the cursor there rested on top of
   the turret (z 208).
6. **Cover.** A soldier on the tile north of the base, against the tubes, read `m_bInCover` True, cover value 50,
   flags 8194, and crouched with a half shield. One on the tile at x 143, a whole tile west of the base's side
   (which stops inside the next tile), read no cover, as a game piece standing off a tile line gives none.
7. **Sight.** A Sectoid dropped east of the base was not offered as a target to a soldier west of it, the line
   passing through the turret.
8. **A blast beside it** (radius 300, world damage 35) left it whole and in its material; the game went on.
9. **The log.** No line about the new textures or the instance, no missing or incomplete shader map. Each of the
   two meshes logs the convex cooking note every made shape and the arcade machine log.

## What it means

- A static model made in Blender can be put into a built map without the UDK or the game's cook, with textures of
  its own, and the game draws, lights and collides with it as it does its own pieces.
- The material is an instance of a game material, as the material library plan has it. The game's shader decides
  the look: base colour, normal, a shine mask and a glow mask. Metals and rough surfaces are told apart only by the
  shine mask; the model's emission colour has to be in its colour texture.

## Left open

- The editor's page shows the base material's textures on the model, and has no way to bring a model in: the
  model's file was put in a folder by hand (`XCOM_MODELS`).
- Vertices are not joined where triangles meet, which costs three times the vertices. (Joining them alone would not
  have made one mesh: the split is made before assembly, by the cuts and the corner budget above.)
- Collision is one hull a part of the model. A model with an inside to walk in, or with cover that should follow
  its shape more closely, needs collision made for it (given in the file, or cut automatically).
- The glow's strength is the base instance's unless the skin gives one (`glow`); not tried.
- Not tried: saving and loading a battle with the model, a model with see-through or cut-out parts, several
  materials on one model, a model that breaks, plain Enemy Within.
- Each model's textures stay in memory for the whole battle (1.6 MB here at 1024).

## Timed again (18 December 2026)

On the asset library branch (main with the proof merged), offline, one PC, the median of three runs of the model
above (21,020 triangles; four pictures made into three textures). No time of the first run was recorded here; the server's log of its baked
test gave the light stage 18.0 s.

| Step | Time |
| --- | --- |
| Making the shape (`made_shell.build_all`; its check 0.1 s more) | 3.2 s |
| Reading and sizing the pictures (`material_make.pictures`) | 0.43 s |
| Encoding the three textures' DXT1 mips as the proof does (`material_make.mip_chain`, one thread) | 2.25 s |
| The same mips through main's `dxt1.encode_mips` with a pool of 32 threads (the same bytes) | 1.08 s |
| The baked test's light stage (`native_copy.py --bake` on its staged inputs, a fresh piece cache) | 14.6 to 14.9 s |
| of which the made meshes with their material | 4.6 s |
| of which the relight | 5.3 s |

The proof's material still encodes on one thread: `encode_mips` is not used by it. Finding F-437.

The run's pictures and log stay in the lab folder; none is kept in the repository.
