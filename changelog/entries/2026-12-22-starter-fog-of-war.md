### Give new maps a visible fog of war

[New map](../../tools/viewer/new_map.py) now saves the Bar and Pier's blue for unexplored ground.
The multiplayer starter's default was black. The editable project setting leaves existing projects,
the shared source, previously explored colours and sight rules alone. [Command help](../../tools/mapmaking/blank_maps.py),
the [lighting guide](../../tools/mapmaking/skill/references/light-weather.md) and the
[completion checks](../../tools/mapmaking/skill/references/checklist.md) explain how to check
sky fill and the three visibility states. Agents can use `mapmaker blank --help` and
`mapmaker settings show <key>` to find the default and inspect the current choice.

[Creation tests](../../tools/viewer/tests/test_new_map.py) check the saved colour.
[Workspace tests](../../tools/mapmaking/tests/test_blank_workspace.py) check the command help,
generation, readback and clearing the override. A quick build and a lighting bake on an existing
night map with the same override confirmed the saved colour and its enable flag. Judge the
on-screen contrast in battle.
