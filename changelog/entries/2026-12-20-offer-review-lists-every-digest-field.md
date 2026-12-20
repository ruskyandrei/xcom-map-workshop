### An offer's review lists every change its content digest covers (KB-166)

`mapmaker asset import <id> --editor --proposal` compared a model's record by a fixed list of fields, so a change to
how it breaks (`breaks`: hit points, blast, wreck) changed its content digest and its preview still said "0 change(s)
to theirs", and the saved proposal had no `breaks`; a material's `roughness` (its shine picture read as roughness) was
left out the same way. The fields a review compares and its proposal keeps now come from what the digest covers:
those that name the asset (name, tags, licence, credits, a look's setting) and every field of either record that
`asset_store.content_digest` takes, so a field a later record gains is said without a list to keep up.
[asset_transfers.py](../../tools/mapmaking/asset_transfers.py) (`review_fields`, `NAMING`; `FIELDS`,
`MATERIAL_FIELDS` and `LOOK_FIELDS` gone).

- **Checked:** the `mapmaking` suite `-k test_offer_fidelity` (new, on its own ports: a fetched model given
  `--breaks nothing --hit-points 60` and a material offered then given `roughness`, each previewed over the user's
  revision, and a unit case changing `breaks`, `roughness`, a field no list names and `size`); both previews listed
  nothing before. `-k transfers` passed.
- **For agents:** the same preview, `data.differs` and the proposal file under
  `.mapmaker/asset-transfers/<kind>-<id>/proposals/`; the skill's
  [models.md](../../tools/mapmaking/skill/references/models.md) says what `data.differs` covers, and
  [the contracts](../../research/editor-contracts.md) (section 27c) the proposal's fields.
