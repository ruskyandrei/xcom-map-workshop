### A cleared alien base no longer says its closing line: the talk rule on the map's own level

A clear of the triggers took the map's own trigger volumes and every sight point by their class, and switched off
only the touch triggers' events: lines the map's script plays at a moment of the battle stayed on, such as the alien
bases' closing narration when the base is won (findings register F-165, set aside until now). The fixes batch plan's
stage C3, on the talk rule of C1 and C2.

- **What changes:** with the triggers part, the map's own level is taken by the same rule as a mission's level
  ([kismet_talk.py](../../tools/viewer/kismet_talk.py)): an event that only speaks is switched off, whatever starts it,
  and a sight point goes unless the remote events it fires start more than talk. Over the install's base maps: the
  alien bases' closing line and the Temple Ship's turn line and ten named lines are switched off; 216 of the 221 sight
  points still go, and five stay where what they start runs the mission (the Meld tutorial's three, the Chryssalid
  Hive's and one on the Temple Ship): before, the clear took those too and cut a piece of the mission. The hive's and
  the Temple Ship's turn-by-turn scripts stay.
- **Where:** [build.py](../../tools/editor/build.py) `compile` puts the talk plan of the map's own level
  (`Build.talk_plan`) in the clear's mark (`cleared.talk`: the events, the sight points that stay);
  [native_copy.py](../../tools/bake/native_copy.py) `clear_level(talk=)` switches the events off (`switch_off`) and
  keeps those sight points; its record gains `talkOff` and `sightKept`. Without a plan (the map's script unread) the
  clear takes what it took before.
- **Checked:** `bake`: [test_clear_level.py](../../tools/bake/tests/test_clear_level.py) (`ClearLevelTalk`:
  AlienBase01's victory event off and every other event byte for byte as it was, its eight sight points out, nothing
  off for a clear of the lights alone; the Meld tutorial's three sight points kept; Roadhouse taking what it took
  before; an event the map lacks refused; URB_Bar's and Roadhouse's earlier results unchanged). `editor`:
  [test_build.py](../../tools/editor/tests/test_build.py) (the plan in the clear's mark with the triggers part, none
  without).
- **Known gaps:** not seen in the game yet (a hidden run winning a cleared AlienBase01 is prepared).
