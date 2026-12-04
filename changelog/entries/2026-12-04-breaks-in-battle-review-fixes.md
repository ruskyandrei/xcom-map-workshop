### Breaks in battle: three fixes from a review of the holding floors branch

An outside review (Codex) of the holding floors branch found three faults in the made floors' Breaks in battle:

- **An older floor's tick** ([piece_records.js](../../tools/viewer/web/piece_records.js) `slabBreaks`, used by
  [made_breaking.js](../../tools/viewer/web/made_breaking.js) and [made_panel.js](../../tools/viewer/web/made_panel.js)):
  a made floor saved with `breaksFurther` and no blasts showed Breaks in battle ticked, while the compiler drops that
  field and the floor holds. The tick and the panel's note now read `breaksFurther` only with blasts, as the
  compiler does.
- **A bad value hidden** ([made_edits.py](../../tools/editor/made_edits.py) `battle_breaks`): a floor with blasts,
  `breaksFurther: true` and `breaksInBattle: false` compiled as breaking; the value is now checked before
  `breaksFurther` is read as it, and the record is left out as malformed, as the prefab reader already refused it.
- **A large floor's note** ([made_edits.py](../../tools/editor/made_edits.py) `split_made`, made_panel.js): a floor cut
  into slabs that holds was said to pass breaks between its pieces ("they break as one"); it now says it holds.
- **Checked:** the editor suite's `BlastTests` (the bad value, the large floor's note both ways), the node test
  `piece_records_test.mjs` (`slabBreaks`), the page's `made-break` check.
