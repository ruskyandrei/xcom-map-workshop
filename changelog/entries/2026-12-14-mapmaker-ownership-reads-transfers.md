### A publish the editor refused leaves a map the generator's, and the way on fetches by key

Where the map maker's transfer fixes and its ownership rule meet, in
[map_ownership.py](../../tools/mapmaking/map_ownership.py):

- A map's `published` folder that holds nothing but transfers which each ended with nothing made in the editor
  (`not-made`, `refused`) no longer makes the map the user's: `mapmaker generate`, `mapmaker new --replace` and the
  settings commands go on treating it as the generator's. A baseline, a transfer under way, one that made something,
  one whose end can't be read and an empty folder still make it the user's.
- The way on that a refusal names fetches a map tied to an editor by its key, with that editor's address
  (`mapmaker fetch --from-key <key> --editor <url>`), and one whose records name no editor by its project id as before.

Checked in [test_map_ownership.py](../../tools/mapmaking/tests/test_map_ownership.py) (each outcome of a transfer, a
record that can't be read, a transfer under way) and
[test_map_generator.py](../../tools/mapmaking/tests/test_map_generator.py) (the refusal's next step on a fetched
copy); the ownership, generate, page step and settings tests pass.

Agent use: the refusal an agent meets from `mapmaker generate <key>` on a fetched or published map names the fetch by
key as its next step; nothing new to find.
