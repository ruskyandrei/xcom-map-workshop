### Map-making skill: the reference pages

The map-making skill that ships with the map maker gets its reference pages, the lessons of the maps made so far
written for any agent and any install:

- [references](../../tools/mapmaking/skill/references): choosing and clearing a base map, pieces, placement,
  buildings, prefabs, ground, missions, light and weather, made shapes, the cover audit, the game checks, the
  checklist before a map is called done, and working on a project the user already has. Each page opens by saying
  when to read it; a lesson is a rule, why, and how to check it. Code samples carry an `api` mark so a test can hold
  them to the generator's real interface.
- [map_doc.py](../../tools/mapmaking/map_doc.py): `cover` takes a turn (`deg`) and writes an invisible floor
  (`'floor'`); `ladder` writes an invisible ladder.
- [game_scene.py](../../tools/mapmaking/game_scene.py): `scene buildings` reads a floor's level from its box where
  the floor has no stored bottom (it failed on such a map).

Checked: the `repo` suite (links, public rules). The pages' command examples are not yet held to the command's parser;
that test comes with the skill's main page.
