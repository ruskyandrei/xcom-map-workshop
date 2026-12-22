### Count real floors at EXALT holds and ladder ends

- Closed KB-55 and KB-59. [Flag planning](../../tools/editor/flag_edits.py) now checks support and
  collision on moved and added pieces even without a flag edit. The [floor checks](../../tools/editor/floor_edits.py)
  distinguish a solid ceiling from a decoration. [Hold checks](../../tools/editor/mission_edits.py) use exact
  heights where available. Unmodified pieces add no flag writes or requests.
- The [ladder inspector](../../tools/viewer/web/selection.js) and [EXALT view](../../tools/viewer/web/exalt_wiring.js)
  share [current floor rows](../../tools/viewer/web/ladders.js). The panel, drag count and highlight include
  new plates and drop removed floors. See the [guide](../../tools/release/guide/guide.html#invisible-ladder)
  and [agent checks](../../tools/mapmaking/skill/references/missions.md).
- Ran focused compiler flag, generated piece, ladder and mission tests, [shared floor cases](../../tools/viewer/tests/added_floor_cases.json),
  stream records, [CLI coverage](../../tools/mapmaking/tests/test_map_runs.py) and skill text tests. In a scratch
  workspace, `mapmaker features <key> exalt --json` located the edited Police Station hold. With only a Bar bush at
  the top of an invisible ladder, `mapmaker compile <key> --json` reported both missing floors. A plate cleared
  both warnings. The Quick package had a stop at (39, 10, 8) with predicted routes in both directions between
  it and the foot. The destinations and ladders check reported only the new ladder's missing stored links.
- Independent browser review compared the added-floor highlight and ladder ends before and after the fix.
  Checked the About fold by keyboard, scrolled to the last line at 800 by 520, and verified a face drag
  changed one tile to two, including undo, redo and reload. The [Police Station check](../../tools/viewer/tests/browser_exalt.py)
  and invisible ladder browser check passed. A legged imported deck now uses the [placed collision](../../tools/viewer/web/cover_wiring.js)
  under each tile centre. Independent browser review and [compiler tests](../../tools/editor/tests/test_compiler_model.py) found
  its top when aligned and turned 45 degrees, and dropped it with Floor off. Estimates can miss complex collision.
  Movement predictions do not establish a playable mission. No battle was run.
