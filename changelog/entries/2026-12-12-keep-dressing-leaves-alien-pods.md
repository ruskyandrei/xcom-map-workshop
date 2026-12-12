### Keep dressing no longer keeps the gas station's alien pods in its EXALT mission

The EXALT cleanup's **Keep dressing** retagged every actor whose tag its EXALT level removes, and the Build reads an
actor that saves no tag as tagged with its class's name. The gas station's data recovery level
(`URB_GasStation_CNH`) also removes the map's own alien pods by their class, `XComAlienPod_Abduction`, so on
URB_GasStation with its own data recovery record kept and Keep dressing chosen, the Build tagged its four pod spawn
actors `MapWorkshopKept` and the mission no longer took them out. The page's preview never showed it (it lists pieces
and emitters only), and the Build before schema 20 never touched them.

- Keep dressing now protects, with no choice of the actor's own, only the dressing a level removes by a tag the map
  saves: `FogPod`, `deleteme` and Portent's `EXT_deleteme`, what the older keep path protected
  ([exalt_cleanup.py](../../tools/bake/exalt_cleanup.py) `DRESSING`, used in `choices`, with the reason beside it).
  What a level removes by class is left to the game. The cleanup's `tags` still list every tag a level removes, so
  the page's twin ([exalt_cleanup.js](../../tools/viewer/web/exalt_cleanup.js) `removedActors`, `DRESSING`) counts
  such an actor as removed under Keep dressing too. Game rules is unchanged.
- The shared cases ([exalt_cleanup_cases.json](../../tools/viewer/tests/exalt_cleanup_cases.json)) are sets now, each
  with its streams and tags: the EXP-139 set as before, and a gas station set (an untagged pod spawn actor, a fog pod,
  its vapour and a stain) whose pod spawn actor the Build changes in no case, Game rules and Keep dressing both.
  [test_exalt_cleanup.py](../../tools/bake/tests/test_exalt_cleanup.py) and
  [exalt_cleanup_test.mjs](../../tools/viewer/tests/exalt_cleanup_test.mjs) read them; the page's test also holds
  `cleanupTags` of each set's streams to its tags.
- The contract's `exaltCleanup` row ([editor-contracts.md](../../research/editor-contracts.md)) says what Keep
  dressing protects.

Checked: both tests failed before the change and pass after it (bake `test_exalt_cleanup` 2 tests with `XCOM_COOKED`
at the LWR v3 lab copy, node `exalt_cleanup_test.mjs`, editor `test_exalt_cleanup_keeps_the_landing_separate`). Read
over the lab copy's `URB_GasStation.upk` with no edits: Keep dressing comes to 84 tag changes (37 decals, 23 emitters
and 23 rigid bodies tagged `deleteme`, the fog pod), none of them a pod spawn actor (88 before, four of them the
pods); Game rules to the same 5 vapour emitters tagged `FogPod` as before.
