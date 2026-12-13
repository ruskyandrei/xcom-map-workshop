### An added EXALT mission takes the map's landing from its own level alone, and the intro map's tiles keep their floors (KB-72, KB-73 fixed)

The two map-pack reports traced to the Build in
[EXP-142](../../research/experiments/EXP-142-pack-landings-and-air-spawns.md) are fixed, and both fixes were played on
the LWR v3 lab copy ([EXP-143](../../research/experiments/EXP-143-landing-tags-and-intro-sky-fixed.md)). Both come
out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md). Maps built before need building again.

- **KB-72, F-383: a council bomb, assault or other special mission beside an added data recovery or covert
  extraction lands its squad again.** The Build tagged the map's own landing `deleteme` for the EXALT level to
  remove, and 20 other mission levels remove `deleteme` too.
  - Each of the map's landings, with its grounded Skyranger, now gets a tag of its own that no level of the game
    removes: its soldier points' tag with `_MapWorkshopLanding` after it, so the game still tells the landings apart
    and numbers them in the same order. A landing the map already tags `deleteme` or `EXT_deleteme` keeps its tag
    ([stream_edits.py](../../tools/editor/stream_edits.py) `landing_tag`, `donors`; the spec's `retag` and new
    `streamRemoves`; [native_edit.py](../../tools/editor/native_edit.py)).
  - The variant's copy of the added kind's level removes those tags as it loads. A new
    [landing_removals.py](../../tools/bake/landing_removals.py) clones the level's own removal of `deleteme` once for
    each tag and chains the clones behind it, then reads them back.
    [stream_copy.py](../../tools/bake/stream_copy.py) runs it with `--removes`, and
    [build.py](../../tools/editor/build.py) copies the level for it.
  - [native_copy.py](../../tools/bake/native_copy.py) writes each landing's tag.
    [intro_chain.py](../../tools/bake/intro_chain.py)'s node cloning moved into a `Graph` class that both use.
  - The compiler's warning that a kept EXALT mission with no landing of its own would lose the map's is gone: the
    map's landing now stays for it.
- **KB-73, F-384: on Act1_IntroLevel, Long War's pods, Meld and bomb stand on floors again.** The Build's tile model
  counted the map's sky dome, which keeps Blocks walking on, as filling every tile. The game's own bake shows it
  doesn't.
  - [tile_world.py](../../tools/bake/tile_world.py) now leaves the sky's backdrop (every mesh from the Skybox
    package) out of the occupancy step.
  - [native_copy.py](../../tools/bake/native_copy.py) `touches_tiles` counts it as touching no tile.
  - Of the stock maps, only Act1_IntroLevel's dome was counted. The other sky pieces that keep the setting on (a
    second dome under that map, two maps' black ground planes) reach no tile.

Checked:
- The tests:
  - test_stream_edits.py `LandingTag` (the order the game numbers landings in, beside every tag the install's maps
    and levels give theirs) and `AddedExalt`.
  - test_stream_copy.py `LandingRemovals`, on both donor levels; a level that removes nothing as it loads is refused.
  - test_start_tiles.py `IntroSkyDome`, on the install's Act1_IntroLevel. Its floors fail with the rule off.
- The editor, bake and repo suites.
- Quick Builds of the two reported projects. The Slaughterhouse landing is tagged `Group0_MapWorkshopLanding` and its
  data recovery copy removes it. The intro variant stores 1,841 floor tiles, where it stored none.
- Three hidden sessions (EXP-143):
  - The Slaughterhouse variant's council bomb landed at Long War's line.
  - Its data recovery landed at the level's own landing, with the map's landing removed.
  - The intro variant's abduction placed every pod and Meld spot on a floor, with no failed search.

Known gap: a landing of the map and one a kept mission level brings that shared a tag were one group to the game.
They are two groups now. This happens only on a variant of an EXALT base map that keeps its EXALT mission and adds
the other kind, and either group is a landing.
