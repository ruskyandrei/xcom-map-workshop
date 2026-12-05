### A mission level's wave sets given the project's reinforcement points, and drop-in points added (Build)

The Build's side of the EXALT stages plan's Part D (`private/plans/todo/exalt-stages-plan.md`), ahead of the compiler's
lane and the page:
- **The point lists rewritten.** [wave_lists.py](../../tools/bake/wave_lists.py) (new) reads and rewrites a wave
  system's `m_arrAlienSets`: its sets' waves' groups' `SpawnPoints`, each a list of object references inside three
  levels of tagged structs. A changed list re-sizes every tag around it (the group's SpawnPoints, the wave's Groups,
  the set's Waves); everything else is kept byte for byte, so a rewrite with the lists unchanged gives the same bytes.
  A group that saves no SpawnPoints gets a tag before the first property the script declares after it (the name must
  be in the package's name table already); a group given no point keeps its tag with count 0. `share` and
  `stage_lists` give a stage's points to each wave's groups in turn (point k to group k mod the groups: D9), so a
  group may get none and bring nobody (F-340).
- **`--waves`** in [stream_copy.py](../../tools/bake/stream_copy.py): a JSON list of `{system, set, points}`, each point
  a drop-in point of the level or the `name` of one of the run's adds. Every wave of the set gets the points as above;
  the groups' origins (a walk-in group's, D10) and the other sets stay as they are. The system's property is written
  back with `native_lights.set_property`, which sizes its tag. The copy is read back with
  `mission_metadata.wave_sets` and refused where a rewritten group lists other points than asked. A point that is no
  drop-in point, is taken out of the level or is named twice, a set the system lacks and a set given twice are
  refused. The report has `waves: [{system, set, points, waves: [[name] per group] per wave}]`, a clone by its own name
  in the copy, and the printed line counts them.
- **Drop-in points added.** `--adds` takes an `XComSpawnPoint_Alien` beside the radar arrays, `{name, source,
  location, rotation}` with no values: cloned with its unit type as an array is (`native_copy.clone_actor`), placed and
  listed. It fills no tile.
- **Switches.** A copy whose waves alone change is the variant's for that mission, as one with moves or adds is, so
  its Switch String entries naming the base map name the variant (`--base`, `--variant`). Police Station's, Research
  Outpost's, Liquor Store's and the bomb's levels have none, so nothing changes there today.
- **The Build** ([build.py](../../tools/editor/build.py)) takes the native edit's `streamWaves` lane (`{stream: [{system,
  set, points}]}`) as it takes `streamAdds`: such a level is copied (the stream copies, the names checked before the
  build, whether the project has work), `stream-waves-<stream>.json` goes to stream_copy.py as `--waves` with the base
  map and the variant, and the manifest's `streamCopies` row gets `waves: [{system, set, points: <count>}]`. A set's
  points change none of the base map's tiles, so they add no `streamTiles`.

Checked: [test_stream_copy.py](../../tools/bake/tests/test_stream_copy.py) `WaveLists`: the round trip gives the same
bytes on Police Station's, Research Outpost's and Liquor Store's levels; Police Station's set 1 given two points and
set 2 one, read back (set 2's three groups: the first gets the point, the others none; origins, unit counts, the
system's other properties and the level's list unchanged); a drop-in point added to Research Outpost's level (its
class, place, turn, unit type, listed) and used by the array 4 set with one of the level's, the other sets unchanged
and no tile box; Liquor Store's walk-in set keeping its origins; a made-up value whose group saves no SpawnPoints (the
game's 108 mission levels read have none such); the sharing; the refusals.
[test_build.py](../../tools/editor/tests/test_build.py): a project's wave sets shipped in a copy of its level for that
mission alone, the waves file, `--base`/`--variant`, the manifest's row and no stream tiles. The bake suite's stream,
lane and native_lights tests (`-k stream -k Lanes -k lanes -k native_lights`, `-k StreamTileEdits -k CommandLine`) and
the editor suite's test_build.

Known gaps: the compiler's `streamWaves` lane and its move into the native edit (native_edit.native_split) come with
the compiler's part of the plan; until then the Build test moves the lane there itself. Not played in the game. A copy
whose only change is values (`--values`) still keeps the base map's name in its switches; no mission level has one.
