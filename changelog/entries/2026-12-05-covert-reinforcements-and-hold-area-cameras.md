### A clear of the triggers keeps a covert extraction's array reinforcements; a hold area takes its camera point

- **F-330.** The talk rule ([kismet_talk.py](../../tools/viewer/kismet_talk.py)) took a covert extraction's four
  `Array<N>Proximity` listeners as talk: their chains fire `SpawnArray<N>Reinforcements`, which no listener hears, so
  a clear of the triggers switched them off and the arrays' reinforcements never came. A wave system starts and stops
  its sets by the firing action itself, so a fired remote event that a wave set of any loaded level names (its
  `EventName` or `DisableEvent`) now counts as doing more than speak. On Liquor Store's level the clear switches off 3
  events instead of 7; data recovery's levels are unchanged.
- **F-335.** A data recovery's hold area has a point its script's camera looks at and lifts the fog round
  (`pisTransmitter`, `pisDataRelay`). Export 54's capture group takes it ([mission_metadata.py](../../tools/viewer/mission_metadata.py),
  role `camera`), so a move of the group takes it along and the compiler's group check warns when it is left. The
  evac group takes every trigger volume of the level (Portent's reinforcements volume stands far from its marker:
  F-332), not those whose box holds the marker.

Checked: [test_kismet_talk.py](../../tools/viewer/tests/test_kismet_talk.py) `test_a_covert_extractions_arrays_keep_calling_their_reinforcements`
and the talk rule's checks over every base map (`--install`); [test_streams.py](../../tools/viewer/tests/test_streams.py)
(each hold area's group with its camera point); the bake stream copy and upk census tests. Neither fix played.
