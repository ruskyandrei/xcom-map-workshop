# EXP-196 · Cut-outs, glass, backs, recipes and a material from pictures, played in the game

19 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · one hidden run with saving ·
[F-740](../findings-register.md#a-models-slots-on-their-bases-the-asset-library-plan-stage-l1d) to
[F-749](../findings-register.md#a-models-slots-on-their-bases-the-asset-library-plan-stage-l1d)

The game run of the asset library's stage L1d trial (built offline in F-690 to F-701). Stage L1d writes a model's
material slot on bases other than the one played so far: cut-outs (`PROP_DifOpc_Nrm`, and `PROP_Objects` by its
packed mask), glass (`PROP_Glass`), a second opaque base (`PROP_DifEms_Nrm`), backs for double-sided surfaces, and
material instances written from names and values (the recipe) instead of copied from a game instance. It also put a
material made from two pictures on made walls, floors and ground. None of it had been drawn by the game; each base
is offered to users only once a run like this one shows it.

## What was built

- **One baked map**, `URB_CommercialStreet_L1d` (27.7 MB, compressed): 29 placements on the day-lit
  URB_CommercialStreet, its street flat at z -16, each case beside its control.
  - 1 to 4: the specimen model (about 21,000 triangles) four times at scale 0.6: copy and recipe at glow 1, copy and
    recipe at glow 3. The copy carries URB_Bar's parent lighting GUID, the recipe this map's (F-697).
  - 5 to 10: one-tile grilles (96 high, 5 thick): 5 opaque (control), 6 and 7 a hard mask cut at 0.33 and 0.5, 8 and
    9 a soft mask cut at 0.33 and 0.5 (all `PROP_DifOpc_Nrm`, recipe), 10 the hard 0.5 cut on `PROP_Objects` by its
    packed mask (copy).
  - 11 to 13: panes: 11 opaque (control), 12 glass tinted blue, 13 glass tinted amber (`PROP_Glass`, recipe).
  - 14: one model with an opaque post (`PROP_Objects`, copy) and a cut panel (`PROP_DifOpc_Nrm`, recipe).
  - 15, 16: a double-sided sheet facing north, backs off (control) and on.
  - 17, 18: a glowing lamp on `PROP_Objects` (copy) and on `PROP_DifEms_Nrm` (recipe).
  - 19, 20: a box with lightmap charts made by the Build and one with its own second unwrap.
  - 21 to 29: a made wall, floor slab and ground block, each three times: in a brick material made from two pictures
    on `PROP_Objects` (the control copied), the same on `BLDG_Enterable` (recipe), and the untouched twin.
- **Staged** with `lab_install.py install <package> --game lab3`. lab3's `LWRMapPacks\Billys_Fix_Pack_V2` was moved
  aside (a rename on the same drive) before the run and put back after it (both checked with a listing: 50 files).
- **The run**: `hidden_game.py --game lab3 --map URB_CommercialStreet_L1d --squad tools/viewer/tests/squad_default_lwr.txt
  --saving --no-aliens --out <out> --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone" --step "wait 50" --step
  "key 0x91" --serve 1800`; about 2,550 s, ended by `send <out> quit`. Pictures in daylight with the fog lifted
  (`console ToggleFOW`), from the play camera, near (`key T 2`), and at the farthest zoom, from both sides of the
  panels (`key E` / `key Q`, `SetCameraYaw`).

## What the game did

| # | Check | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Loads clean | passed | Turn 1 reached. The log, start to end and through a load, has no `DefaultMaterial`, `missing bUsedWith`, `Default Material will be used`, `Couldn't find Shader`, shader-map line or `XMW_` / `XMWTrial_` line (before the memory listings, which print the names). The map's pieces appear only in the convex cooking notes every made piece logs; the `Failed` lines are the kinds EXP-192's log had, plus the load screen's missing map picture. |
| 2 | Recipe against copy (1 to 4) | passed | All four dark grey with red trim and cyan canisters; 2 looks as 1, 4 as 3: colours, shine and glow alike. Glow 3 paler with a cyan halo over the body, glow 1 none: pixels brighter than 200 in the canisters near about twice as many. 1 and 3, the copy with URB_Bar's parent GUID, drawn and lit as the recipe beside them (F-740). |
| 3 | Cut-out grilles (5 to 10) | passed | 6 to 10 show the street through their gaps from both sides, near, at play distance and at the farthest zoom; 5 solid. Clean bar edges, no fringe of another colour. 8's bars clearly wider than 9's in one frame (9 the nearer). At the farthest zoom 9 still a thin grille, not solid and not faded; 10 the same holes as 7 (F-741). |
| 4 | Glass (11 to 13) | unclear | From the sunlit south: 12 see-through with a faint cold blue, 13 see-through with a pinkish tan (amber washed out, more veiled than 12), the street's stones and shadows through both, neither black nor white; 11 solid. From the shaded north, in three pictures (play camera, near, farthest zoom): 12 and 13 draw almost nothing, only thin light lines at their edges, while 11 shows plainly (F-742). |
| 5 | Two materials (14) | passed | The post solid brown, the panel cut as 7, from the north and the south (F-741). |
| 6 | Backs (15, 16) | passed | From the north both dark green, alike; from the south 16 shows a sunlit green back with no black or flicker, 15 is gone (only its shadow on the street) (F-743). |
| 7 | Lamps (17, 18) | passed | Both glow warm yellow-white with a soft halo from both sides; bright pixels (254, 248, 179) and (254, 250, 185) from the south; 18 no darker or flatter (F-744). |
| 8 | Lightmap UVs (19, 20) | 19 passed, 20 failed | 19 even on every face from both sides. 20 in the same sun: soft dark smudges at its edges and corners, one over the top face's corner spilling from the shaded side, one along a sunlit face's far edge, one at a top corner from the north; a closer second picture shows them plainly (F-745, KB-139). |
| 9 | Made pieces from pictures (21 to 29) | passed | Walls, slabs and ground blocks in red-brown brick with light grey mortar, about 0.4 tiles a brick, lit in sun and shade as the twins beside them; 22, 25, 28 (BLDG_Enterable, recipe) look as 21, 24, 27 (PROP_Objects, copy). Both walls broke to blasts: the remaining wall, both faces, turned to the donor's destroyed look (21 a weathered darker brick, its lower half blown out; 22 brick above and wooden boarding below, a hole in its lower middle, the hole's inner faces flat dark as in EXP-193); no checker or default material anywhere. A soldier stands on slab 25 (z 56, the street's soldiers 51); both slabs whole after the blasts (F-746). |
| 10 | Cover and walking | passed | Beside wall 22: in cover, 50, flags 0x101; a path from its south side to its north runs along the wall to its end. Grille 7: its tile takes no move ("did not move"); beside it no cover (0, flags 0), the same as beside the opaque grille 5 (F-747). |
| 11 | Save and reload | passed | The quicksave loaded (`LoadMap` in the log), units where they were saved. After it 2 (with its row), 6 and 12, 16 and 18, and the broken 22 and 21 look as before; the fog came back and was lifted again. |
| 12 | Memory | read | The models' 23 textures 1,676 KB (1,716,224 bytes, none streamed; the bastion's three once, used four times), the brick's three 86 KB; the 20 model meshes 5,542,600 bytes, the made pieces' three 72,420. The manifest's `assetWeight`: textures 1,739,898, meshes with body setups 5,594,627: the game's figures 1.4 % and 0.9 % under. The placements' light was not told apart (F-748). |

Glass, second take: the north side was looked at once more, closer (the play camera's near zoom centred on the
panes): the same thin edge lines and no face. Box 20, second take: a closer picture from the south showed the
smudges plainly. Blast at 21: the first, `ExplodeIt 192 0 1000`, gave four fracture damage lines but its pictures
looked along the wall; a second, EXP-193's `ExplodeIt 192 1 35`, at the same tile; the wall was broken after the two,
which of them broke it is not told apart.

## Seen in passing

- The grilles' shadows on the street are soft dark patches with no bars in them; the street's light may be too coarse
  for 10-unit bars, so this says nothing yet about whether the baked shadow honours the cut.
- The soft grille 9's thin side edge shows as a dotted light line.
- The twin ground block 29 is a grey asphalt-like block in the game; the page drew it pink.
- The log's sequence warnings name the map's patch level `patch_commercialstreet2_terror` about 3,000 times
  (`Accessed None 'VolumeName'`).
- Hidden-run traps (F-749): `aim` with a `ViewLocation` look-at still up refused with "84 tiles away"; and `aim` at a
  target two tiles off frames so close that a path picture shows little.

## What it means

- **The recipe draws as the copy** on `PROP_Objects`, glow 1 and 3; the copy with URB_Bar's parent lighting GUID
  draws right on another map too.
- **Cut-outs work** on `PROP_DifOpc_Nrm` by the recipe and on `PROP_Objects` by its packed mask: the cut where the file
  says, crisp, the soft cut's width as the file's alpha, and the mips keep the bars at the farthest zoom. A cut-out
  model closes its tile and gives the cover of its solid twin (none at this size).
- **Backs work**, and **`PROP_DifEms_Nrm`** glows as `PROP_Objects`.
- **Glass** is see-through and tinted from its lit side; from its shaded side it nearly vanishes. Whether that is the
  master's own look in shade is open.
- **A model's own second unwrap** gives blotched light at its edges; the Build's own charts do not (KB-139).
- **A material from pictures** draws on made walls, floors and ground on both bases, and a wall's break goes to its
  donor's destroyed materials as EXP-193 found for named materials; save and load keep everything.

## Left open

- Glass from its shaded side against the game's own glass in shade (the map's shop windows from inside, or a pane
  turned to face away from the sun).
- Box 20's smudges: the second unwrap's charts against its lightmap's texels and gutters.
- Whether the mortar's relief moves with the light (not judged).
- The placements' share of the light textures in memory (a control run).
- Plain Enemy Within and the quick build were not played.

The run's pictures and logs stay in the lab folder; none is kept in the repository.
