### Play in game gives a compressed build's landing intro the play's map name (F-279)

A play of a build made since the Build compresses its packages could start with no landing flight and a Skyranger
left hanging over the middle of the map: the play installed the build's intro copy without giving it the play's map
name, so the intro found no landing for `<Map>_Play`.

- [tools/viewer/play_names.py](../../tools/viewer/play_names.py): `names_map` asks whether an intro copy names the
  build's map of the package's bytes as decoded, where it asked the file's raw bytes, which spell no name once the
  package is compressed; `renamed_intro` uses it. A file that is no package is still copied as it is, and a
  compressed package that can't be decoded is no play.
- [tools/viewer/tests/test_play_names.py](../../tools/viewer/tests/test_play_names.py): a compressed intro copy
  whose bytes do not spell its map's name is found and renamed; a whole play of a build with a compressed intro copy.
- [research/findings-register.md](../../research/findings-register.md): F-279, with the play's log and the cause.
- Checked: on the build that showed it, the play's copy now names the play's map in the intro's switch (read back
  with `tools/upk/kismet_links.py`); the `viewer` suite's play-name tests, the `repo` suite. Not played in the game.
- Known gap: a play started before this change needs starting again; nothing in a build changes.
