### The wall face check names each material from pictures by its id

`mapmaker check project`'s faces part said of a limewashed wall with a blue dado band at its foot, beside walls in the
limewash alone, that its face "shows a material from pictures+a material from pictures ... whose commonest is a
material from pictures": three alike, so the finding could not be read. It now names each by its id, "blue-dado (from
pictures)+limewash (from pictures) ... whose commonest is limewash (from pictures)", as it names a game material by its
name. [project_checks.py](../../tools/mapmaking/project_checks.py) (`picture_words`).

- **Checked:** the `mapmaking` suite `-k project_checks` (new: a wall with a dado band from pictures among walls in
  the limewash alone; it failed before with the old words). On the closing test map the yard's inside faces read so.
- **For agents:** the same finding (`wall-face`, to judge) of `mapmaker check project <key>`, in words an agent can act
  on; no command or option changes.
