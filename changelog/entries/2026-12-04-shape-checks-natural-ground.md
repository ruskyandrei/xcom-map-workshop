### Shape checks: natural ground (F6)

The last of stage S7's checks. Each made ground shape is measured the way the game's ground is measured
([kit_land.py](../../tools/shapes/kit_land.py) `measure`) and set beside a game piece's numbers.

- What it measures, per ground:
  - the longest straight run of its crest and foot;
  - its faces' slopes;
  - its roughness at each grain;
  - the slope bands of its drawn area;
  - how its paint came out: the share of steep faces painted toward the steep colour and of level ones toward the
    level colour ([belong.py](../../tools/shapes/belong.py) `paint_shares`).
- What is a finding, all to judge (`ground_findings`):
  - a crest or foot running straight for over three tiles, or one and a half times the game piece's;
  - given a game piece (`check.py --like`, the JSON of `kit_land.py land <map> <actor>`), faces' slopes spread under
    half the game's;
  - a roughness more than twice or under half the game's at a grain;
  - steep or level faces under half painted their colour.
- F4's list gains "made ground with long straight crests or feet, or even slopes".
- `kit_land.slopes` turns a mesh round when its faces, by area, look down. UE3 front faces, as `kit.Piece` reads them,
  had made a ground's whole top read as overhang.
- Checked:
  - tests `test_belong.NaturalGround`;
  - the S6 specimens' baked build against the game's RockPlateau_Piece10. F6 finds the specimen squares' straight
    edges, and the mound and plateau faces too even and too smooth at fine grains; the curved E10 rise passes;
  - the shapes suite.
- Known gap: what the game stands at a foot and crest (`land.dress`) is not set against a made ground yet.
