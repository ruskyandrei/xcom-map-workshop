### Play in game loads a mission kind's content, and an added EXALT kind keeps the map's terror dressing and fog pods

Seen in a play of a data recovery added to URB_FastFood on LWR v3: the hold areas had no border, none of the radar
arrays showed, and the map's fog pods were gone while their green smoke stayed.

- **The content of the kind** ([F-342](../../research/findings-register.md)). Play in game's `open` line now carries
  the options the campaign's travel line has for the kind: `?Meld=1` for abductions and UFOs,
  `?CapturePoints=1?RadarArrays=1` for a data recovery, `?RadarArrays=1` for a covert extraction
  ([missions.py](../../tools/viewer/missions.py) `LINES['options']`, now `works`).
  - Without them the map's loader never added CapturePointResources, RadarArrayResources or MeldResources. Those hold
    the hold area's border effect, the array's mesh, effects and materials, and the Meld canister. The play's log
    said so for each.
  - EXP-53 played with them, and the shell's own starts carry them.
- **What the donor level removes** ([F-343](../../research/findings-register.md)). Every EXALT level's script removes
  the world's actors tagged `deleteme` or `FogPod` as it loads.
  - Where an EXALT kind is added, the Build now tags the map's other actors so tagged `MapWorkshopKept`. These are its
    terror dressing and fog pods, Fast Food's 73 and Bar's 55, and the map's landings are left out. So they stand as
    the editor shows them.
  - The spec's `retag` gains `keep` ([stream_edits.py](../../tools/editor/stream_edits.py) `donors`,
    [native_spawns.py](../../tools/bake/native_spawns.py) `kept`, [native_copy.py](../../tools/bake/native_copy.py)).
    A note says so (`mission-donor-kept`).
  - A kept EXALT mission of the same variant keeps them too.

Checked:
- the viewer suite's play tests (the open line for each kind);
- the editor suite (the spec's `retag.keep`);
- the bake suite, with a new test on URB_Bar (55 retagged, the landing left `deleteme`);
- the log of the play that showed it, and the three packages read for the objects the log missed.

Not yet seen in the game: a play with the options and a build with the kept tags.
