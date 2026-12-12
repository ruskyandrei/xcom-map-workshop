### What an EXALT mission removes: not drawn, or drawn as ghosts (a View options tick)

With a data recovery or a covert extraction as the header's mission, the pieces and effects the mission takes out of
the map are not drawn, as before. The EXALT view's **Show removed objects** tick, which drew them whole until the
mission was switched, is replaced by a tick in View options, **EXALT removals as ghosts**, kept by the browser and
shown on a map that has an EXALT mission:

- **Pieces** the mission removes are drawn as faint ghosts (one flat pale colour at a fifth of full, their cut-outs
  kept, casting no shadow, cut as the cutaway cuts the map) and are picked as any piece, so the piece panel's In EXALT
  missions row can keep them: [cutaway.js](../../tools/viewer/web/cutaway.js) `ghostly`. A ghost's saved floor tiles
  are left out of the tile grid.
- **Effects** the mission removes keep a faint marker in the Effects view, picked as any marker, and no likeness:
  [effects_wiring.js](../../tools/viewer/web/effects_wiring.js) `refreshEffects`,
  [effects_view.js](../../tools/viewer/web/effects_view.js) `paintEffectMarker`'s `ghost`.
- The tick's wiring and the row's showing are [exalt_cleanup_wiring.js](../../tools/viewer/web/exalt_cleanup_wiring.js)'s
  (`cleanupGhostly`, the edit hub's `scene` and `mission` runs); the shared state is `cleanupGhosts`
  ([editor_state.js](../../tools/viewer/web/editor_state.js)). A mission switch or a project opened no longer resets
  it ([clear_map.js](../../tools/viewer/web/clear_map.js), [document_state.js](../../tools/viewer/web/document_state.js)).
- The EXALT view's count of what is removed says in its tip where the tick is.

The guide's View options and What disappears in EXALT missions say it, with the picture taken again
([guide.html](../../tools/release/guide/guide.html), [take_shots.py](../../tools/release/guide/take_shots.py)
`exalt_cleanup`: the Liquor Store's covert extraction, a fog pod and the bodies round it as ghosts).

Checked: the browser check `exalt` ([browser_exalt.py](../../tools/viewer/tests/browser_exalt.py)
`cleanup_choices`: the tick off, neither the Bar's fog pod nor its vapour drawn; on, the pod faint and shadowless
and the vapour's marker a ghost; the ghost picked and kept, solid again with its vapour; the vapour set to Remove, a
ghost marker still picked; undone; the project unchanged by the tick) and `same-controls` on a headless test server;
the node suite (the edit hub's list), the viewer suite's guide tests, the repo and release suites; the picture looked
at.

Known gap: a removed effect's particles are not drawn as a ghost, only its marker.
